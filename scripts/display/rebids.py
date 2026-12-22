"""AEMO's file of every rebid of the trading day just ended (Next_Day_Offer_Energy_SPARSE), kept each morning by the data site's
collectors as it came (_collect/rebids/<date>.zip, nemdata/src/collect.js).

    look(site_bucket, day, work)    what one holds: each table's columns and rows, its trading days, bid types and units, and how
                                    the rows of its tables go together. Counts and names only, never AEMO's figures or its words.
"""
from __future__ import annotations

import os

from . import build

FOLDER = build.COLLECTED + "rebids/"
DAY_COLUMNS, TIME_COLUMNS = ("SETTLEMENTDATE", "TRADINGDATE", "BIDSETTLEMENTDATE"), ("OFFERDATE", "OFFERDATETIME", "BIDOFFERDATE")


def look(site_bucket, day: str, work: str) -> dict:
    import duckdb

    from aemo import aemocsv

    os.makedirs(work, exist_ok=True)
    path = os.path.join(work, f"{day}.zip")
    site_bucket.download(f"{FOLDER}{day}.zip", path)
    out, con, keys = {"day": day, "bytes": os.path.getsize(path), "tables": []}, duckdb.connect(), {}
    with open(path, "rb") as fh:
        parts = aemocsv.split([(os.path.basename(path), fh)], os.path.join(work, "tables"))
    for n, part in enumerate(parts.values()):
        rel = f"t{n}"
        con.execute(f"CREATE TABLE {rel} AS SELECT * FROM read_csv(?, header=true, all_varchar=true, quote='\"', escape='\"')", [part.path])
        cols, one = part.columns, lambda q: con.execute(q).fetchone()[0]
        t = {"report": part.report, "subtype": part.subtype, "version": part.version, "columns": cols, "rows": part.rows}
        for c in ("DUID", "BIDTYPE", "DIRECTION", "PERIODID", "VERSIONNO", "ENTRYTYPE"):
            if c in cols:
                t[f"distinct_{c.lower()}"] = one(f"SELECT count(DISTINCT {c}) FROM {rel}")
        for c in ("BIDTYPE", "DIRECTION", "ENTRYTYPE"):
            if c in cols:
                t[c.lower()] = {str(a): b for a, b in con.execute(f"SELECT {c}, count(*) FROM {rel} GROUP BY 1 ORDER BY 2 DESC LIMIT 14").fetchall()}
        d, o = next((c for c in DAY_COLUMNS if c in cols), None), next((c for c in TIME_COLUMNS if c in cols), None)
        if d:
            t["trading_days"] = {str(a)[:10]: b for a, b in con.execute(f"SELECT {d}, count(*) FROM {rel} GROUP BY 1 ORDER BY 1").fetchall()}
        if o:
            t["offers_from"], t["offers_to"] = (str(x) for x in con.execute(f"SELECT min({o}), max({o}) FROM {rel}").fetchone())
        if d and o and "DUID" in cols:
            k = [c for c in ("DUID", "BIDTYPE", "DIRECTION") if c in cols]
            keys[f"{part.report},{part.subtype}"] = (rel, [*k, d, o])
            t["offers"] = one(f"SELECT count(*) FROM (SELECT DISTINCT {', '.join([*k, d, o])} FROM {rel})")
        t["blank"] = [c for c in cols if one(f"SELECT count({c}) FROM {rel}") == 0]
        out["tables"].append(t)
    # How many of one table's offers another has too.
    names = list(keys)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            (ra, ka), (rb, kb) = keys[a], keys[b]
            same = [c for c in ka if c in kb or c in (ka[-1], ka[-2])]
            pair = lambda c: kb[ka.index(c)] if ka.index(c) >= len(ka) - 2 and len(ka) == len(kb) else c  # noqa: B023,E731
            if len(ka) == len(kb):
                on = " AND ".join(f"a.{c} IS NOT DISTINCT FROM b.{pair(c)}" for c in same)
                out.setdefault("offers_in_both", {})[f"{a} and {b}"] = con.execute(
                    f"SELECT count(*) FROM (SELECT DISTINCT {', '.join(ka)} FROM {ra}) a WHERE EXISTS (SELECT 1 FROM {rb} b WHERE {on})").fetchone()[0]
    con.close()
    return out
