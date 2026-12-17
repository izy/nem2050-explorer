"""The Parquet store: layout, writing with DuckDB, the manifest, and views for queries.

    <store>/parquet/<TABLE>/version=<v>/month=<YYYY-MM>/day-<YYYY-MM-DD>__<source>.parquet  daily files
    <store>/parquet/<TABLE>/version=<v>/month=<YYYY-MM>/month__<source>.parquet              a month from the archive
    <store>/parquet/<TABLE>/version=<v>/snapshot=<YYYY-MM>/data.parquet                     standing data, one per month
    <store>/coverage/<TABLE>/<YYYY-MM>.json  per data file: its size and its day statistics (checks read these)
    <store>/manifest/<YYYY-MM>.jsonl  one line per source file used, by the month its data is about
    <store>/raw/...                files AEMO deletes (r2.py; the ops release keeps a second copy)

On a runner the store is a partial mirror of the R2 bucket (r2.py): data files not needed by the run
are zero-byte placeholders, so functions that list files see what exists, and the checks read the
coverage files instead of the data.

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


def resolve_types(table: str, version: int, csv_path: str, columns: list[str]) -> tuple[dict, list[str], dict | None]:
    """Types for this file's columns, any surprises, and a new version's schema if this version isn't
    listed but every one of its columns is known from the table's other versions (as old versions are)."""
    known = schema.known_types(table, version)
    if known is None:
        by_name = schema.types_by_name(table)
        if by_name and all(c in by_name for c in columns):
            types = {c: by_name[c] for c in columns}
            return types, [], {"table": table, "version": version, "columns": types}
        inferred = schema.infer_types(csv_path, columns)
        types = {c: by_name.get(c, inferred[c]) for c in columns}
        new = [c for c in columns if c not in by_name]
        return types, [f"{table} version {version} is not in schemas.json (new columns {new})"], \
            {"table": table, "version": version, "columns": types, "inferred": new}
    missing = [c for c in columns if c not in known]
    if missing:
        inferred = schema.infer_types(csv_path, columns)
        return {c: known.get(c, inferred[c]) for c in columns}, [f"{table} v{version}: new columns {missing}"], None
    return {c: known[c] for c in columns}, [], None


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
    types, surprises, new_version = resolve_types(table, version, csv_path, columns)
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
           "rows": 0, "files": [], "days": {}, "surprises": surprises, "outside_month": 0,
           "new_version": new_version}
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
    parts = ["__day", "count(*) AS rows"]
    if time:
        key = f"{schema.ident(per)} || '|' || CAST({time} AS VARCHAR)" if per else f"CAST({time} AS VARCHAR)"
        # Every interval counts whatever its INTERVENTION flag: on intervention days AEMO's case results
        # carry only the intervention run's row (found in the history load, Sep 2017).
        parts.append(f"count(DISTINCT {key}) AS intervals")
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


class MissingCoverage(Exception):
    """A placeholder data file with no coverage entry, and no way to fetch the file."""


# Set by a job that has the bucket (r2.py): fetch(relpath, local_path) replaces a placeholder with the file.
FETCH = None


def _month_of_file(rel: str) -> str:
    return rel.split("month=")[1].split("/")[0]


def coverage_path(store: str, table: str, month: str) -> str:
    return os.path.join(store, "coverage", table, f"{month}.json")


def _file_stats(table: str, path: str) -> dict[str, dict]:
    con = duckdb.connect()
    con.execute(f"CREATE TEMP VIEW t AS SELECT *, {day_expr(table)} AS __day FROM "
                f"read_parquet({schema.quote(path)}, hive_partitioning=false)")
    out = day_stats(con, table, "t")
    con.close()
    return out


def month_coverage(store: str, table: str, month: str) -> dict[str, dict]:
    """{relpath: {"bytes", "days"}} for every data file of a table-month, computing (and saving) the
    statistics of real files not yet listed and dropping entries for files that are gone."""
    path = coverage_path(store, table, month)
    try:
        with open(path) as fh:
            cov = json.load(fh)
    except FileNotFoundError:
        cov = {}
    changed = False
    files = {os.path.relpath(f, store).replace(os.sep, "/"): f for f in table_files(store, table, month)}
    for rel, f in files.items():
        size = os.path.getsize(f)
        entry = cov.get(rel)
        if size == 0:  # a placeholder for a file in the bucket
            if entry is None:
                if FETCH is None:
                    raise MissingCoverage(f"{rel}: no coverage entry and no bucket to fetch it from")
                FETCH(rel, f)
                size = os.path.getsize(f)
            else:
                continue
        if entry is None or entry.get("bytes") != size:
            cov[rel] = {"bytes": size, "days": _file_stats(table, f)}
            changed = True
    for rel in [r for r in cov if r not in files]:
        del cov[rel]
        changed = True
    if changed:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if cov:
            with open(path + ".tmp", "w") as fh:
                json.dump(cov, fh, sort_keys=True)
            os.replace(path + ".tmp", path)
        elif os.path.exists(path):
            os.remove(path)
    return cov


def combine(parts: list[dict]) -> dict:
    """One day's statistics from the files holding parts of it (a day can span two source files, each
    holding different intervals): rows, intervals and totals add; units and regions take the largest."""
    out: dict = {}
    for p in parts:
        for k, v in p.items():
            if v is None:
                out.setdefault(k, None)
            elif k in ("units", "keys"):
                out[k] = max(out.get(k) or 0, v)
            else:
                out[k] = (out.get(k) or 0) + v
    if out.get("total") is not None:
        out["total"] = round(float(out["total"]), 6)
    return out


def stored_day_stats(store: str, table: str, month: str | None = None, months: list[str] | None = None) -> dict[str, dict]:
    """Day statistics over what is stored for a table: one month, a list of months, or all of them."""
    if month:
        wanted = [month]
    elif months is not None:
        wanted = months
    else:
        wanted = sorted({_month_of_file(os.path.relpath(f, store).replace(os.sep, "/")) for f in table_files(store, table)})
    by_day: dict[str, list[dict]] = {}
    for m in wanted:
        for entry in month_coverage(store, table, m).values():
            for day, st in entry["days"].items():
                by_day.setdefault(day, []).append(st)
    return {d: combine(parts) for d, parts in sorted(by_day.items())}


def refresh_coverage(store: str) -> int:
    """Bring the coverage files up to date for every table-month that has a real (non-placeholder)
    data file; run before copying a store back up. Returns the number of table-months touched."""
    touched = set()
    for f in glob.glob(os.path.join(parquet_root(store), "*", "version=*", "month=*", "*.parquet")):
        if os.path.getsize(f) > 0:
            rel = os.path.relpath(f, store).replace(os.sep, "/")
            touched.add((rel.split("/")[1], _month_of_file(rel)))
    for table, month in sorted(touched):
        if schema.catalog()["tables"].get(table, {}).get("kind") == "interval":
            month_coverage(store, table, month)
    return len(touched)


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


def manifest_path(store: str, month: str) -> str:
    return os.path.join(store, "manifest", f"{month}.jsonl")


def manifest(store: str) -> list[dict]:
    """Every manifest line in the store's (pulled) manifest files."""
    out = []
    for p in sorted(glob.glob(os.path.join(store, "manifest", "*.jsonl"))):
        with open(p) as fh:
            out += [json.loads(line) for line in fh if line.strip()]
    return out


def add_manifest(store: str, entry: dict) -> None:
    """Add a line to the manifest of the month the entry's data is about (its day, or its month)."""
    month = (entry.get("day") or entry.get("month") or datetime.now(timezone.utc).strftime("%Y-%m"))[:7]
    p = manifest_path(store, month)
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
