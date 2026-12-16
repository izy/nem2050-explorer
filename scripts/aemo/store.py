"""The Parquet store: layout, writing with DuckDB, the manifest, and views for queries.

    <store>/parquet/<TABLE>/version=<v>/month=<YYYY-MM>/day-<YYYY-MM-DD>__<source>.parquet  daily files
    <store>/parquet/<TABLE>/version=<v>/month=<YYYY-MM>/month__<source>.parquet              a month from the archive
    <store>/parquet/<TABLE>/version=<v>/snapshot=<YYYY-MM>/data.parquet                     standing data, one per month
    <store>/manifest/files.jsonl   one line per source file used: what was written from it
    <store>/raw/...                files AEMO deletes (phase 1b; the ops release holds them until then)

A day is the market day of an interval: the date of (interval end - 1 minute), so 00:05 to 24:00;
bids use their trading day as AEMO gives it. Rows are sorted by the table's keys, so a question
about one unit or region reads a small part of each file.
"""
from __future__ import annotations

import glob
import json
import os
import shutil
from datetime import date, datetime, timezone

import duckdb

from . import schema


class SchemaSurprise(Exception):
    """A table version or column list that schemas.json doesn't know: stored anyway, reported."""


def parquet_root(store: str) -> str:
    return os.path.join(store, "parquet")


def day_expr(table: str) -> str:
    t = schema.catalog()["tables"][table]
    col = schema.ident(t.get("day_column", t["time"]))
    if t["day_rule"] == "trading_day":
        return f"CAST({col} AS DATE)"
    return f"CAST({col} - INTERVAL 1 MINUTE AS DATE)"


def resolve_types(table: str, version: int, csv_path: str, columns: list[str]) -> tuple[dict, list[str]]:
    """Types for this file's columns, and any surprises (unknown version or columns)."""
    known = schema.known_types(table, version)
    if known is None:
        return schema.infer_types(csv_path, columns), [f"{table} version {version} is not in schemas.json"]
    missing = [c for c in columns if c not in known]
    if missing:
        inferred = schema.infer_types(csv_path, columns)
        return {c: known.get(c, inferred[c]) for c in columns}, [f"{table} v{version}: new columns {missing}"]
    return {c: known[c] for c in columns}, []


def _copy(con, select_sql: str, path: str) -> None:
    tmp = path + ".tmp"
    con.execute(f"COPY ({select_sql}) TO {schema.quote(tmp)} "
                "(FORMAT parquet, COMPRESSION zstd, COMPRESSION_LEVEL 9, ROW_GROUP_SIZE 500000)")
    os.replace(tmp, path)  # a killed run leaves no half-written file in place


def write_table(store: str, table: str, version: int, csv_path: str, columns: list[str], *,
                mode: str, source_id: str, month: str | None = None, con=None) -> dict:
    """Write one split CSV of a table into the store.

    mode 'daily': one file per market day found in the rows.
    mode 'monthly': one file for `month` (rows outside it are counted, not written).
    mode 'standing': one snapshot for `month`.
    Returns what was written: rows, files, days, and any schema surprises.
    """
    own = con is None
    con = con or duckdb.connect()
    t = schema.catalog()["tables"][table]
    types, surprises = resolve_types(table, version, csv_path, columns)
    src = schema.read_sql(csv_path, types)
    try:
        con.execute(f"CREATE OR REPLACE TEMP TABLE staged AS SELECT * FROM {src}")
    except duckdb.ConversionException as e:
        # A value that doesn't fit the listed type: store this file with inferred types and report it.
        types = schema.infer_types(csv_path, columns)
        con.execute(f"CREATE OR REPLACE TEMP TABLE staged AS SELECT * FROM {schema.read_sql(csv_path, types)}")
        surprises.append(f"{table} v{version}: values don't fit schemas.json ({str(e).splitlines()[0][:160]})")
    where = f"WHERE {t['filter']}" if t.get("filter") else ""
    order = ", ".join(schema.ident(c) for c in t["sort"] if c in types)
    order_by = f"ORDER BY {order}" if order else ""
    base = os.path.join(parquet_root(store), table, f"version={version}")
    out = {"table": table, "version": version, "rows_in": con.execute("SELECT count(*) FROM staged").fetchone()[0],
           "rows": 0, "files": [], "days": {}, "surprises": surprises, "outside_month": 0}
    if mode == "standing":
        d = os.path.join(base, f"snapshot={month}")
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, "data.parquet")
        _copy(con, f"SELECT * FROM staged {where} {order_by}", path)
        out["rows"] = out["rows_in"]
        out["files"].append(os.path.relpath(path, store))
    else:
        dx = day_expr(table)
        con.execute(f"CREATE OR REPLACE TEMP TABLE kept AS SELECT *, {dx} AS __day FROM staged {where}")
        days = [r[0] for r in con.execute("SELECT DISTINCT __day FROM kept WHERE __day IS NOT NULL ORDER BY 1").fetchall()]
        if mode == "daily":
            for d in days:
                folder = os.path.join(base, f"month={d:%Y-%m}")
                os.makedirs(folder, exist_ok=True)
                path = os.path.join(folder, f"day-{d:%Y-%m-%d}__{source_id}.parquet")
                _copy(con, f"SELECT * EXCLUDE (__day) FROM kept WHERE __day = DATE '{d}' {order_by}", path)
                out["files"].append(os.path.relpath(path, store))
        elif mode == "monthly":
            folder = os.path.join(base, f"month={month}")
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, f"month__{source_id}.parquet")
            _copy(con, f"SELECT * EXCLUDE (__day) FROM kept WHERE strftime(__day, '%Y-%m') = {schema.quote(month)} {order_by}", path)
            out["files"].append(os.path.relpath(path, store))
            out["outside_month"] = con.execute(
                f"SELECT count(*) FROM kept WHERE strftime(__day, '%Y-%m') <> {schema.quote(month)}").fetchone()[0]
        else:
            raise ValueError(mode)
        out["days"] = day_stats(con, table, "kept")
        out["rows"] = sum(v["rows"] for k, v in out["days"].items() if mode == "daily" or k.startswith(month or ""))
    if own:
        con.close()
    return out


def day_stats(con, table: str, relation: str) -> dict[str, dict]:
    """Per market day: rows, distinct intervals (per region where the table is regional), units, and the
    sum of the table's check column. Used by the coverage check and the monthly comparison."""
    t = schema.catalog()["tables"][table]
    cols = {r[0] for r in con.execute(f"DESCRIBE {relation}").fetchall()}
    time = schema.ident(t["time"]) if t.get("time") in cols else None
    per = t.get("per") if t.get("per") in cols else None
    live = "INTERVENTION = 0" if "INTERVENTION" in cols else "TRUE"
    parts = ["__day", "count(*) AS rows"]
    if time:
        key = f"{schema.ident(per)} || '|' || CAST({time} AS VARCHAR)" if per else f"CAST({time} AS VARCHAR)"
        parts.append(f"count(DISTINCT {key}) FILTER (WHERE {live}) AS intervals")
        if per:
            parts.append(f"count(DISTINCT {schema.ident(per)}) AS keys")
    units = t.get("units")
    if units and units in cols:
        parts.append(f"count(DISTINCT {schema.ident(units)}) AS units")
    if t.get("sum") and t["sum"] in cols:
        parts.append(f"sum({schema.ident(t['sum'])}) AS total")
    rows = con.execute(f"SELECT {', '.join(parts)} FROM {relation} GROUP BY __day ORDER BY __day").fetchall()
    names = [d[0] for d in con.description]
    out = {}
    for r in rows:
        rec = dict(zip(names, r))
        d = rec.pop("__day")
        if d is None:
            continue
        if rec.get("total") is not None:
            rec["total"] = round(float(rec["total"]), 6)
        out[d.isoformat()] = rec
    return out


def stored_day_stats(store: str, table: str, month: str | None = None) -> dict[str, dict]:
    """day_stats over everything stored for a table (optionally one month)."""
    files = table_files(store, table, month)
    if not files:
        return {}
    con = duckdb.connect()
    con.execute(f"CREATE TEMP VIEW t AS SELECT *, {day_expr(table)} AS __day FROM "
                f"read_parquet({json.dumps(files)}, union_by_name=true, hive_partitioning=false)")
    out = day_stats(con, table, "t")
    con.close()
    return out


def table_files(store: str, table: str, month: str | None = None, kind: str = "*") -> list[str]:
    pattern = os.path.join(parquet_root(store), table, "version=*", f"month={month or '*'}",
                           {"*": "*.parquet", "day": "day-*.parquet", "month": "month__*.parquet"}[kind])
    return sorted(glob.glob(pattern))


def month_closed(store: str, table: str, month: str) -> bool:
    return bool(table_files(store, table, month, "month"))


def drop_daily(store: str, table: str, month: str) -> int:
    files = table_files(store, table, month, "day")
    for f in files:
        os.remove(f)
    return len(files)


def manifest_path(store: str) -> str:
    return os.path.join(store, "manifest", "files.jsonl")


def manifest(store: str) -> list[dict]:
    p = manifest_path(store)
    if not os.path.exists(p):
        return []
    with open(p) as fh:
        return [json.loads(line) for line in fh if line.strip()]


def add_manifest(store: str, entry: dict) -> None:
    p = manifest_path(store)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    entry = {"recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **entry}
    with open(p, "a") as fh:
        fh.write(json.dumps(entry, default=str) + "\n")


def views_sql(root: str) -> str:
    """DuckDB views over a store at `root` (a local folder now; an r2:// path once the bucket exists)."""
    lines = ["-- Views over the AEMO Parquet store. Interval tables: every version and month together;",
             "-- standing tables: the latest monthly snapshot."]
    for table, t in schema.catalog()["tables"].items():
        name = table.lower()
        if t["kind"] == "standing":
            glob_ = f"{root}/parquet/{table}/*/*/*.parquet"
            lines.append(
                f"CREATE OR REPLACE VIEW {name} AS SELECT * EXCLUDE (version, snapshot) FROM read_parquet('{glob_}', "
                f"hive_partitioning=true, union_by_name=true) WHERE snapshot = (SELECT max(snapshot) FROM "
                f"read_parquet('{glob_}', hive_partitioning=true, union_by_name=true));")
        else:
            lines.append(f"CREATE OR REPLACE VIEW {name} AS SELECT * FROM read_parquet('{root}/parquet/{table}/*/*/*.parquet', "
                         "hive_partitioning=true, union_by_name=true);")
    return "\n".join(lines) + "\n"


def create_views(con, store: str) -> list[str]:
    """Create the views for the tables that exist in a local store; returns their names."""
    made = []
    for stmt in views_sql(store.rstrip("/")).splitlines():
        if not stmt.startswith("CREATE"):
            continue
        table = stmt.split("parquet/")[1].split("/")[0]
        if glob.glob(os.path.join(parquet_root(store), table, "*", "*", "*.parquet")):
            con.execute(stmt)
            made.append(table.lower())
    return made


def today_market() -> date:
    from datetime import timedelta
    return (datetime.now(timezone.utc) + timedelta(hours=10)).date()


def clear(store: str) -> None:
    shutil.rmtree(store, ignore_errors=True)
