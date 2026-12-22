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


def settle(read_bucket, store_dir: str, months: list[str]) -> dict:
    """Which copy to keep of a dispatch target AEMO's file holds twice (DISPATCHLOAD, everything that names a row the same): in each
    interval and region with such a pair, the units' targets added up with the first copy in the file, the last, the larger and the
    smaller, against AEMO's own total for the region in the same run (DISPATCHREGIONSUM DISPATCHABLEGENERATION). Counts only."""
    import duckdb

    con, out, root = duckdb.connect(), {}, os.path.abspath(store_dir)
    listing = {}
    for t in ("DISPATCHLOAD", "DISPATCHREGIONSUM", "DUDETAILSUMMARY"):
        listing.update(read_bucket.list(f"parquet/{t}/"))
    snaps = sorted(k for k in listing if k.split("/")[1] == "DUDETAILSUMMARY" and k.endswith(".parquet") and listing[k])
    keep = [k for k in snaps if k.split("/")[3] == snaps[-1].split("/")[3]]

    def get(k: str) -> str:
        p = os.path.join(root, *k.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        read_bucket.download(k, p)
        return p

    dds = [get(k) for k in keep]
    con.execute(f"""CREATE TABLE who AS SELECT DUID, REGIONID, upper(DISPATCHTYPE) AS kind, START_DATE, END_DATE FROM read_parquet({dds!r}, union_by_name=true)""")
    for m in months:
        f = {t: [get(k) for k in listing if k.split("/")[1] == t and k.split("/")[3].removeprefix("month=")[:7] == m and k.endswith(".parquet") and listing[k]]
             for t in ("DISPATCHLOAD", "DISPATCHREGIONSUM")}
        con.execute(f"""CREATE OR REPLACE TEMP TABLE d AS SELECT SETTLEMENTDATE AS t, DUID, INTERVENTION AS iv, LASTCHANGED AS lc, TOTALCLEARED AS mw, filename AS fn, file_row_number AS n
            FROM read_parquet({f['DISPATCHLOAD']!r}, union_by_name=true, filename=true, file_row_number=true)""")
        con.execute("CREATE OR REPLACE TEMP TABLE pairs AS SELECT t, DUID, iv, lc, count(*) AS c, count(DISTINCT mw) AS v FROM d GROUP BY ALL HAVING count(*) > 1")
        con.execute("CREATE OR REPLACE TEMP TABLE times AS SELECT DISTINCT t, iv FROM pairs WHERE v > 1")
        con.execute("""CREATE OR REPLACE TEMP TABLE pick AS SELECT t, iv, DUID, arg_min(mw, (fn, n)) AS first, arg_max(mw, (fn, n)) AS last, max(mw) AS larger, min(mw) AS smaller, count(*) AS c
            FROM (SELECT * FROM d WHERE (t, iv) IN (SELECT t, iv FROM times) QUALIFY lc = max(lc) OVER (PARTITION BY t, iv, DUID)) GROUP BY ALL""")
        con.execute(f"""CREATE OR REPLACE TEMP TABLE want AS SELECT SETTLEMENTDATE AS t, INTERVENTION AS iv, REGIONID, max(DISPATCHABLEGENERATION) AS mw, max(DISPATCHABLELOAD) AS ld
            FROM read_parquet({f['DISPATCHREGIONSUM']!r}, union_by_name=true) WHERE (SETTLEMENTDATE, INTERVENTION) IN (SELECT t, iv FROM times) GROUP BY ALL""")
        rules = ("first", "last", "larger", "smaller")
        q = f"""WITH s AS (SELECT p.t, p.iv, w.REGIONID, {', '.join(f'sum({r}) AS {r}' for r in rules)}, count(*) FILTER (first <> last) AS moved
                FROM pick p JOIN who w ON w.DUID = p.DUID AND p.t > w.START_DATE AND p.t <= w.END_DATE WHERE w.kind = 'GENERATOR' GROUP BY ALL)
            SELECT count(*), {', '.join(f'count(*) FILTER (abs({r} - mw) <= 0.5), round(median(abs({r} - mw)), 2), round(max(abs({r} - mw)), 1)' for r in rules)},
                   count(*) FILTER (abs(first - last) <= 0.5)
            FROM s JOIN want USING (t, iv, REGIONID) WHERE moved > 0"""
        r = con.execute(q).fetchone()
        o = out[m] = {"times": con.execute("SELECT count(*) FROM times").fetchone()[0], "regions_compared": r[0],
                      **{k: {"within_half_a_MW": r[1 + 3 * i], "median_gap": r[2 + 3 * i], "largest_gap": r[3 + 3 * i]} for i, k in enumerate(rules)}, "first_and_last_give_the_same_total": r[-1],
                      "copies_side_by_side": con.execute("""SELECT count(*) FILTER (g = 1), count(*) FROM (SELECT max(n) - min(n) AS g FROM d JOIN (SELECT * FROM pairs WHERE v > 1) p USING (t, DUID, iv, lc) GROUP BY t, DUID, iv, lc)""").fetchone(),
                      "copies_per_interval": con.execute("SELECT min(c), max(c), round(avg(c), 2) FROM pick").fetchone()}
        print(f"settle {m}: {o}", flush=True)
        for t in ("DISPATCHLOAD", "DISPATCHREGIONSUM"):
            shutil.rmtree(os.path.join(root, "parquet", t), ignore_errors=True)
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
