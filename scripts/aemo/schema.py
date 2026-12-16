"""The tables we keep (data/aemo/catalog.json) and their column types (data/aemo/schemas.json).

A table version's types come from schemas.json when it is listed there. A version we haven't seen
gets types inferred from its own rows by the same rules, is still stored (in its own version
folder), and is reported as a schema surprise so a chat reviews it the same day; nothing is dropped.

Type rules (also used to build schemas.json from a full month of AEMO's data):
  - identifiers and codes (DUID, REGIONID, ...) are text, even when they look like numbers;
  - columns named ...DATE or ...DATETIME, and LASTCHANGED, are timestamps in AEMO's
    "YYYY/MM/DD HH:MM:SS" form (market time, AEST);
  - a few counters (RUNNO, INTERVENTION, PERIODID, VERSIONNO, ...) are whole numbers;
  - any other column whose every value is a number is DOUBLE, else text.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "data" / "aemo" / "catalog.json"
SCHEMAS = ROOT / "data" / "aemo" / "schemas.json"
TIME_FORMAT = "%Y/%m/%d %H:%M:%S"

ALWAYS_TEXT = {
    "DUID", "REGIONID", "INTERCONNECTORID", "CONSTRAINTID", "GENCONID", "CONNECTIONPOINTID", "PARTICIPANTID",
    "STATIONID", "GENSETID", "POSTCODE", "ACN", "VOLTLEVEL", "BIDTYPE", "DIRECTION", "EMSMEASURAND", "ADG_ID",
    "SSM_GROUPID", "SSM_REGIONID", "CASESUBTYPE", "SPDVERSION", "EXPORTGENCONID", "IMPORTGENCONID", "TYPE",
    "PARTICIPANTCLASSID", "REGIONFROM", "REGIONTO", "RSOID", "ENTRYTYPE", "PRICE_STATUS", "UNIT_GROUPING_LABEL",
}
WHOLE_NUMBERS = {"RUNNO", "INTERVENTION", "PERIODID", "VERSIONNO", "DISPATCHINTERVAL", "GENCONID_VERSIONNO"}


def is_time_name(col: str) -> bool:
    return col.endswith("DATE") or col.endswith("DATETIME") or col == "LASTCHANGED"


@lru_cache(maxsize=1)
def catalog() -> dict:
    return json.loads(CATALOG.read_text())


@lru_cache(maxsize=1)
def schemas() -> dict:
    return json.loads(SCHEMAS.read_text()) if SCHEMAS.exists() else {}


def table_for_irow(report: str, subtype: str) -> str | None:
    """The catalogue table (AEMO's archive table name) for an information row, or None if not kept."""
    for name, t in catalog()["tables"].items():
        if (report.upper(), subtype.upper()) == tuple(t["irow"]):
            return name
    return None


def wanted_irows(tables: list[str] | None = None) -> set[tuple[str, str]]:
    tabs = catalog()["tables"]
    return {tuple(tabs[t]["irow"]) for t in (tables or tabs)}


def schema_key(table: str, version: int) -> str:
    return f"{table}/v{version}"


def known_types(table: str, version: int) -> dict[str, str] | None:
    s = schemas().get(schema_key(table, version))
    return dict(s["columns"]) if s else None


def types_by_name(table: str) -> dict[str, str]:
    """Every column name schemas.json knows for a table, across its versions (a later version wins).
    An older version AEMO used before our samples mostly shares these names and types."""
    out: dict[str, str] = {}
    versions = sorted((int(k.split("/v")[1]), v) for k, v in schemas().items() if k.split("/v")[0] == table)
    for _, s in versions:
        out.update(s["columns"])
    return out


def infer_types(csv_path: str, columns: list[str]) -> dict[str, str]:
    """Infer each column's type from every value in a split CSV (see the module's rules)."""
    con = duckdb.connect()
    cols = {c: "VARCHAR" for c in columns}
    src = f"read_csv({_q(csv_path)}, header=true, columns={_struct(cols)}, quote='\"', escape='\"', auto_detect=false)"
    out = {}
    checks = []
    for c in columns:
        qc = _ident(c)
        if c in ALWAYS_TEXT:
            continue
        if is_time_name(c):
            checks.append(f"count(*) FILTER (WHERE {qc} IS NOT NULL AND {qc} <> '' AND "
                          f"try_strptime({qc}, '{TIME_FORMAT}') IS NULL) AS {_ident(c + '__bad')}")
        else:
            checks.append(f"count(*) FILTER (WHERE {qc} IS NOT NULL AND {qc} <> '' AND "
                          f"TRY_CAST({qc} AS DOUBLE) IS NULL) AS {_ident(c + '__bad')}")
            if c in WHOLE_NUMBERS:
                checks.append(f"count(*) FILTER (WHERE {qc} IS NOT NULL AND {qc} <> '' AND "
                              f"TRY_CAST({qc} AS BIGINT) IS NULL) AS {_ident(c + '__notint')}")
    bad = {}
    if checks:
        row = con.execute(f"SELECT {', '.join(checks)} FROM {src}").fetchone()
        names = [d[0] for d in con.description]
        bad = dict(zip(names, row))
    for c in columns:
        if c in ALWAYS_TEXT:
            out[c] = "VARCHAR"
        elif is_time_name(c):
            out[c] = "TIMESTAMP" if bad.get(c + "__bad", 0) == 0 else "VARCHAR"
        elif bad.get(c + "__bad", 0) == 0:
            out[c] = "BIGINT" if c in WHOLE_NUMBERS and bad.get(c + "__notint", 0) == 0 else "DOUBLE"
        else:
            out[c] = "VARCHAR"
    con.close()
    return out


def _q(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def _ident(s: str) -> str:
    return '"' + s.replace('"', '""') + '"'


def _struct(cols: dict[str, str]) -> str:
    return "{" + ", ".join(f"{_q(k)}: {_q(v)}" for k, v in cols.items()) + "}"


def read_sql(csv_path: str, types: dict[str, str]) -> str:
    """A DuckDB expression that reads a split CSV with these types (timestamps in AEMO's format)."""
    return (f"read_csv({_q(csv_path)}, header=true, columns={_struct(types)}, quote='\"', escape='\"', "
            f"auto_detect=false, timestampformat='{TIME_FORMAT}')")


def ident(s: str) -> str:
    return _ident(s)


def quote(s: str) -> str:
    return _q(s)


def save_schemas(new: dict) -> None:
    """Write schemas.json sorted, for scripts/aemo_schemas.py."""
    SCHEMAS.parent.mkdir(parents=True, exist_ok=True)
    SCHEMAS.write_text(json.dumps(dict(sorted(new.items())), indent=1) + "\n")
    schemas.cache_clear()


def environment_note() -> str:
    return f"duckdb {duckdb.__version__}, {os.cpu_count()} cpus"
