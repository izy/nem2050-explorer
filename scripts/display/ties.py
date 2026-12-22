"""Rows a build can't tell apart: more than one copy of the same reading in AEMO's records, with the same INTERVENTION and the
same LASTCHANGED, so "the newest" would be left to chance. Counts for each table and month, which columns differ between the
copies, and which column could settle it. Reads only; says counts, columns, times and unit codes, never AEMO's figures.

    python3 -I scripts/display_bids.py --ties --months 2022-02 --store s --out o
"""
from __future__ import annotations

import os
import shutil


KEYS = {"DISPATCHLOAD": ("DUID",), "DISPATCHPRICE": ("REGIONID",), "DISPATCHREGIONSUM": ("REGIONID",), "DISPATCHINTERCONNECTORRES": ("INTERCONNECTORID",),
        "TRADINGPRICE": ("REGIONID",), "TRADINGREGIONSUM": ("REGIONID",), "DISPATCH_UNIT_SCADA": ("DUID",), "DISPATCHCONSTRAINT": ("CONSTRAINTID",)}
USED = {"DISPATCHLOAD": ("TOTALCLEARED", "AVAILABILITY"), "DISPATCHPRICE": ("RRP",), "DISPATCHREGIONSUM": ("TOTALDEMAND", "NETINTERCHANGE"),
        "DISPATCHINTERCONNECTORRES": ("MWFLOW", "EXPORTLIMIT", "IMPORTLIMIT"), "TRADINGPRICE": ("RRP",), "TRADINGREGIONSUM": ("TOTALDEMAND",),
        "DISPATCH_UNIT_SCADA": ("SCADAVALUE",), "DISPATCHCONSTRAINT": ("RHS", "MARGINALVALUE", "VIOLATIONDEGREE")}


def count(con, files: list[str], table: str) -> dict:
    src = f"read_parquet({files!r}, union_by_name=true, filename=true)"
    cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall() if r[0] != "filename"]
    key = ["SETTLEMENTDATE", *KEYS[table], *(c for c in ("INTERVENTION", "LASTCHANGED") if c in cols)]
    used = [c for c in USED[table] if c in cols]
    rest = [c for c in cols if c not in key]
    q = f"""SELECT {', '.join(key)}, count(*) AS n, count(DISTINCT filename) AS files, {', '.join(f'count(DISTINCT coalesce(CAST({c} AS VARCHAR), ?)) AS d{i}' for i, c in enumerate(rest))}
        FROM {src} GROUP BY ALL HAVING count(*) > 1"""
    con.execute(f"CREATE OR REPLACE TEMP TABLE t AS {q}", ["none"] * len(rest))
    d = {c: f"d{i}" for i, c in enumerate(rest)}
    differ = " OR ".join(f"{d[c]} > 1" for c in used) or "false"
    rows = con.execute(f"SELECT count(*) FROM {src}").fetchone()[0]
    ties, real, apart = con.execute(f"SELECT count(*), count(*) FILTER ({differ}), count(*) FILTER (files > 1) FROM t").fetchone()
    out = {"rows": rows, "ties": ties, "ties_that_differ": real, "from_two_files": apart, "lastchanged": "LASTCHANGED" in cols}
    if real:
        out["columns_differing"] = {c: n for c in rest if (n := con.execute(f"SELECT count(*) FILTER ({d[c]} > 1) FROM t WHERE {differ}").fetchone()[0])}
        out["settled_by"] = {c: con.execute(f"SELECT count(*) FILTER ({d[c]} = n) FROM t WHERE {differ}").fetchone()[0] for c in ("RUNNO", "DISPATCHINTERVAL", "PERIODID") if c in d}
        out["blank_lastchanged"] = con.execute(f"SELECT count(*) FROM t WHERE ({differ}) AND LASTCHANGED IS NULL").fetchone()[0] if "LASTCHANGED" in cols else None
        out["times"] = con.execute(f"SELECT count(DISTINCT SETTLEMENTDATE) FROM t WHERE {differ}").fetchone()[0]
        out["first"] = [[str(a), b] for a, b in con.execute(f"SELECT SETTLEMENTDATE, {KEYS[table][0]} FROM t WHERE {differ} ORDER BY ALL LIMIT 4").fetchall()]
    return out


def run(read_bucket, store_dir: str, months: list[str] | None, tables=tuple(KEYS)) -> dict:
    import duckdb

    con, out = duckdb.connect(), {}
    for t in tables:
        by: dict[str, list[str]] = {}
        for k, size in read_bucket.list(f"parquet/{t}/").items():
            m = k.split("/")[3].removeprefix("month=")[:7]
            if k.endswith(".parquet") and size and (months is None or m in months):
                by.setdefault(m, []).append(k)
        for m, keys in sorted(by.items()):
            paths = [os.path.join(store_dir, *k.split("/")) for k in keys]
            for k, p in zip(keys, paths):
                os.makedirs(os.path.dirname(p), exist_ok=True)
                read_bucket.download(k, p)
            r = out.setdefault(t, {})[m] = count(con, paths, t)
            shutil.rmtree(os.path.join(store_dir, "parquet", t), ignore_errors=True)
            if r["ties"]:
                print(f"{t} {m}: {r}", flush=True)
        print(f"{t}: {len(by)} months read, {sum(r['ties_that_differ'] for r in out.get(t, {}).values()):,} readings with two copies that differ, in "
              f"{sum(1 for r in out.get(t, {}).values() if r['ties_that_differ'])} months", flush=True)
    return out
