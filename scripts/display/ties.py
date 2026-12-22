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


def bids(con, root: str, m: str) -> dict:
    """The same for a month's energy bids, as the bid build reads them (bids.py with_dir): for each table, how many readings have
    more than one copy in the same direction and with the same LASTCHANGED, how many of those differ, which units, and what
    DIRECTION AEMO's own rows gave."""
    from . import bids as b
    from . import build

    con.execute("CREATE OR REPLACE TEMP TABLE loads AS " + b.loads_sql(root, m, "DISPATCHSUBTYPE" in build.columns(root, "DUDETAILSUMMARY")))
    out = {}
    for table, time, used in (("BIDPEROFFER_D", "INTERVAL_DATETIME", ("MAXAVAIL", *(f"BANDAVAIL{k}" for k in range(1, 11)))),
                              ("BIDDAYOFFER_D", "SETTLEMENTDATE", tuple(f"PRICEBAND{k}" for k in range(1, 11)))):
        cols = build.columns(root, table)
        given = "coalesce(CAST(DIRECTION AS VARCHAR), 'none')" if "DIRECTION" in cols else "'none'"
        q = f"""CREATE OR REPLACE TEMP TABLE t AS SELECT DUID, dir, {time} AS t, LASTCHANGED, count(*) AS n, count(DISTINCT [{', '.join(used)}]) AS v,
            string_agg(DISTINCT {given}, '+' ORDER BY {given}) AS given{''.join(f", count(DISTINCT {c}) AS d_{c}" for c in ("OFFERDATE", "VERSIONNO", "ENTRYTYPE") if c in cols)}
            FROM {b.with_dir(root, table, "DIRECTION" in cols)} WHERE BIDTYPE = 'ENERGY' GROUP BY DUID, dir, {time}, LASTCHANGED HAVING count(*) > 1"""
        con.execute(q)
        ties, real = con.execute("SELECT count(*), count(*) FILTER (v > 1) FROM t").fetchone()
        out[table] = {"ties": ties, "ties_that_differ": real,
                      "units": [list(map(str, r)) for r in con.execute("SELECT DUID, dir, given, count(*), min(t), max(t) FROM t WHERE v > 1 GROUP BY ALL ORDER BY 4 DESC LIMIT 12").fetchall()],
                      "settled_by": {c: con.execute(f"SELECT count(*) FILTER (d_{c} = n) FROM t WHERE v > 1").fetchone()[0] for c in ("OFFERDATE", "VERSIONNO", "ENTRYTYPE") if c in cols}}
    return out


def run_bids(read_bucket, store_dir: str, months: list[str]) -> dict:
    import duckdb

    from . import bids as b

    con, out = duckdb.connect(), {}
    listing = {}
    for t in (*b.BID_TABLES, "DUDETAILSUMMARY"):
        listing.update(read_bucket.list(f"parquet/{t}/"))
    snaps = [k for k in listing if k.split("/")[1] == "DUDETAILSUMMARY" and k.endswith(".parquet") and listing[k]]
    newest = max(k.split("/")[3] for k in snaps)
    root = os.path.abspath(store_dir)
    get = lambda k: (os.makedirs(os.path.dirname(os.path.join(root, *k.split("/"))), exist_ok=True), read_bucket.download(k, os.path.join(root, *k.split("/"))))  # noqa: E731
    for k in snaps:
        if k.split("/")[3] == newest:
            get(k)
    for m in months:
        for t in b.BID_TABLES:
            shutil.rmtree(os.path.join(root, "parquet", t), ignore_errors=True)
        for k, size in listing.items():
            if k.split("/")[1] in b.BID_TABLES and k.split("/")[3].removeprefix("month=")[:7] == m and k.endswith(".parquet") and size:
                get(k)
        out[m] = bids(con, root, m)
        print(f"bids {m}: {out[m]}", flush=True)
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
