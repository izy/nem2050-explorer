"""Each unit's marginal loss factors, year by year, for the MCP server's loss_factors.

AEMO sets them each financial year for the power lines between a unit and its region's reference point; a unit is paid the
region's price times its factors. They are in its registration (DUDETAILSUMMARY), with the dates each set applied.

  losses/factors.json   {units: {unit: {station, region, fuel, type, years: {"2026-27": [loss factor, distribution loss factor], ...}}}}
                        the ones in force on 1 July, or when the unit began, if that was later in the year

    run(ctx): build
    daily(ctx)             the same: AEMO's registration is read again
"""
from __future__ import annotations

import os
from datetime import date, datetime, timezone

from .. import build, record
from ..ask import standing

PREFIX = ("losses/",)
SOURCE = "AEMO NEMWEB: DUDETAILSUMMARY (TRANSMISSIONLOSSFACTOR, DISTRIBUTIONLOSSFACTOR); registration: DUALLOC, GENUNITS, STATION"
METHOD = ("The marginal loss factor (transmission) and distribution loss factor in AEMO's registration of each unit, for each financial year from 1 July: the ones in force on 1 July, or on the "
          "unit's first day if that was later in the year. A unit is paid its region's price times both. AEMO's list of factors, published before each year begins, is the official one.")


def by_year(rows: list[tuple], today: date) -> dict[str, dict[str, list]]:
    """{unit: {"2026-27": [transmission, distribution]}} from (unit, from, to, transmission, distribution) rows, `to` not included."""
    spans: dict[str, list] = {}
    for unit, a, b, t, d in rows:
        if t is not None:
            spans.setdefault(unit, []).append((a, b, t, d))
    out: dict[str, dict] = {}
    for unit, got in spans.items():
        got.sort(key=lambda x: x[0])
        for y in range(max(2009, got[0][0].year - 1), today.year + 1):
            a, b = date(y, 7, 1), date(y + 1, 7, 1)
            if a > today:
                continue
            on = [x for x in got if x[0] < b and x[1] > a]
            if on:
                x = on[0]      # the first that applied in the year: the one in force on 1 July, if there was one
                out.setdefault(unit, {})[f"{y}-{(y + 1) % 100:02d}"] = [round(x[2], 4), None if x[3] is None else round(x[3], 4)]
    return out


def day_of(v) -> date:
    return v.date() if isinstance(v, datetime) else v


def make(ctx) -> str:
    import duckdb

    now, root = datetime.now(timezone.utc), os.path.abspath(ctx.store)
    for t in record.STANDING:
        if not standing(ctx.aemo, root, t):
            raise SystemExit(f"no {t} snapshot in the bucket")
    con = duckdb.connect()
    units = record.registration(con, root)
    rows = con.execute(f"""SELECT DUID, START_DATE, END_DATE, CAST(TRANSMISSIONLOSSFACTOR AS DOUBLE), CAST(DISTRIBUTIONLOSSFACTOR AS DOUBLE)
        FROM read_parquet('{root}/parquet/DUDETAILSUMMARY/*/*/*.parquet', hive_partitioning=true, union_by_name=true)""").fetchall()
    years = by_year([(u, day_of(a), day_of(b), t, d) for u, a, b, t, d in rows], build.market_today(now))
    out = {u: {"station": units[u]["station"], "region": build.REGIONS[units[u]["region"]], "fuel": units[u]["kind"], "type": units[u]["type"], "capacity_mw": units[u]["capacity_mw"], "years": dict(sorted(y.items()))}
           for u, y in sorted(years.items()) if u in units and units[u]["region"] in build.REGIONS}
    if not out:
        raise SystemExit("no loss factors in AEMO's registration")
    ctx.site.put("losses/factors.json", {"units": out, "newest_year": max(y for u in out.values() for y in u["years"]), "source": SOURCE, "method": METHOD, "credit": build.credit(now.year),
                                         "licence": "Calculations: CC BY 4.0", "built_at": now.isoformat(timespec="seconds")})
    return f"{len(out)} units, {sum(len(u['years']) for u in out.values())} years of factors"


def run(ctx) -> str:
    if ctx.args != ["build"]:
        raise SystemExit("words: build")
    return make(ctx)


def daily(ctx) -> str:
    return make(ctx)
