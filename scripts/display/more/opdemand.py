"""AEMO's operational demand, every half hour, for the MCP server's interval_stats.

Operational demand is what AEMO means by a record low or a record high: all the power the grid's own generators sent out, wind and
solar farms and small non-scheduled ones included, and rooftop solar not. AEMO's monthly records hold it from August 2024, and a
month arrives about the middle of the next.

  opdemand/<region>/<year>.json   {values: MW, the average of each half hour, from 00:30 on 1 January; days, a_day: 48}; region is
                                  nsw, qld, sa, tas, vic, or nem for the five together

    run(ctx): build
    daily(ctx)             the same, when AEMO's records have a month the files don't
"""
from __future__ import annotations

import os
import shutil
from datetime import date, datetime, timedelta, timezone

from .. import build
from .curtailed import fetch, held

PREFIX = ("opdemand/",)
TABLE, HALVES = "DEMANDOPERATIONALACTUAL", 48
STATES = ("nsw", "qld", "sa", "tas", "vic")
SOURCE = "AEMO NEMWEB: DEMANDOPERATIONALACTUAL"
METHOD = ("AEMO's operational demand: the average over each half hour of what was sent out to meet demand by all the grid's generators, wind and solar farms and significant non-scheduled ones "
          "included. Rooftop solar isn't in it, so it lowers it. The NEM's is the five states' added up.")


def make(ctx) -> str:
    import duckdb

    now, root = datetime.now(timezone.utc), os.path.abspath(ctx.store)
    parts = held(ctx.aemo, TABLE)
    if not parts:
        raise RuntimeError(f"no {TABLE} in the bucket")   # said by the daily run, which goes on to the next
    shutil.rmtree(os.path.join(root, "parquet", TABLE), ignore_errors=True)
    fetch(ctx, root, TABLE, [k for keys in parts.values() for k in keys])
    src = f"read_parquet('{root}/parquet/{TABLE}/*/*/*.parquet', hive_partitioning=true, union_by_name=true)"
    rows = duckdb.connect().execute(f"""SELECT REGIONID, CAST(INTERVAL_DATETIME AS TIMESTAMP) AS t, CAST(OPERATIONAL_DEMAND AS DOUBLE) FROM {src}
        WHERE OPERATIONAL_DEMAND IS NOT NULL QUALIFY row_number() OVER (PARTITION BY REGIONID, INTERVAL_DATETIME {build.newest(root, TABLE)}) = 1""").fetchall()
    got: dict = {}
    for region, t, mw in rows:
        if region in build.REGIONS:
            begins = t - timedelta(minutes=30)      # the half hour ending at midnight is the day before's last
            v = got.setdefault(begins.year, {}).setdefault(build.REGIONS[region], {})
            v[(begins.date() - date(begins.year, 1, 1)).days * HALVES + (begins.hour * 2 + begins.minute // 30)] = mw
    n = 0
    for y, states in sorted(got.items()):
        size = (max(max(v) for v in states.values()) // HALVES + 1) * HALVES
        full = {s: [states.get(s, {}).get(i) for i in range(size)] for s in STATES}
        full["nem"] = [None if any(x is None for x in r) else sum(r) for r in zip(*(full[s] for s in STATES))]
        for s, v in full.items():
            if any(x is not None for x in v):
                ctx.site.put(f"opdemand/{s}/{y}.json", {"region": s, "series": "operational_demand", "year": y, "first_day": f"{y}-01-01", "days": size // HALVES, "a_day": HALVES, "units": "MW",
                                                        "values": [None if x is None else round(x, 1) for x in v], "last_month": max(parts), "source": SOURCE, "method": METHOD, "time": build.TIME_NOTE,
                                                        "credit": build.credit(now.year), "licence": "Calculations: CC BY 4.0", "built_at": now.isoformat(timespec="seconds")})
                n += 1
    return f"{n} files, months {min(parts)} to {max(parts)}"


def run(ctx) -> str:
    if ctx.args != ["build"]:
        raise SystemExit("words: build")
    return make(ctx)


def daily(ctx) -> str:
    newest = max(held(ctx.aemo, TABLE), default=None)
    was = ctx.site.get(f"opdemand/nem/{newest[:4]}.json") if newest else None
    return "nothing newer" if was and was.get("last_month") == newest else make(ctx)
