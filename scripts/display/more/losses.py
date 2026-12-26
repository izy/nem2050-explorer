"""Each unit's marginal loss factors, year by year, for the MCP server's loss_factors.

AEMO sets them each financial year for the power lines between a unit and its region's reference point; a unit is paid the
region's price times its factors. They are in its registration (DUDETAILSUMMARY), with the dates each set applied. A two-way
unit, as batteries are now, has two: TRANSMISSIONLOSSFACTOR for what it draws and SECONDARY_TLF for what it sends out. A few
registered as generators have had two as well (Tumut 3 and Shoalhaven, which pump), the other way round: the first is for what
they send out, and the second is their pumps' own. That was before two-way units began on 3 June 2024: since then a generator with
two has them in the two-way order (Muggalg 1 and 2 beside their own batteries). AEMO can change a factor during a year, so a year's is the last that applied in it, which is also what
AEMO's next list sets the new year's beside.

  losses/factors.json   {units: {unit: {station, region, fuel, type, years: {"2026-27": [loss factor, distribution loss factor, loss
                        factor for charging], ...}, changed: {"2025-26": [[from, loss factor, for charging], ...]}}}, columns}
                        the third only where AEMO gives two; the first is null where its records don't say it (a two-way unit,
                        from a copy of the registration without SECONDARY_TLF); changed only for years with more than one

    run(ctx): build
    daily(ctx)             the same: AEMO's registration is read again
"""
from __future__ import annotations

import os
from datetime import date, datetime, timezone

from .. import build, record
from ..ask import standing

PREFIX = ("losses/",)
COLUMNS = ["loss_factor", "distribution_loss_factor", "loss_factor_for_charging"]
SOURCE = "AEMO NEMWEB: DUDETAILSUMMARY (TRANSMISSIONLOSSFACTOR, SECONDARY_TLF, DISTRIBUTIONLOSSFACTOR); registration: DUALLOC, GENUNITS, STATION"
METHOD = ("The marginal loss factor (transmission) and distribution loss factor in AEMO's registration of each unit, for each financial year from 1 July: the last that applied in the year "
          "(for this year, the ones in force now). Where AEMO gives a unit two marginal loss factors, as for batteries, one is for what it sends out and the other for what it draws. A unit is paid "
          "its region's price times its marginal and distribution loss factors. AEMO's list of factors, published before each year begins, is the official one.")


def by_year(rows: list[tuple], today: date) -> tuple[dict[str, dict[str, list]], dict[str, dict[str, list]]]:
    """({unit: {"2026-27": [factor, distribution factor, charging factor]}}, {unit: {"2026-27": [[from, factor, charging factor], ...]}}) from
    (unit, from, to, TRANSMISSIONLOSSFACTOR, DISTRIBUTIONLOSSFACTOR, SECONDARY_TLF, whether it's a two-way unit) rows, `to` not included. The
    factor is the one for what a unit sells, with the one for what it draws third in the list: a two-way unit's second and first, any
    other's first and second. A year's are the last that applied in it. The second dictionary has the years with more than one, each with the day it began."""
    spans: dict[str, list] = {}
    for unit, a, b, t, d, second, two_way in rows:
        if t is not None:
            spans.setdefault(unit, []).append((a, b, d, *((t, second) if second is None or not two_way else (second, t))))
    out: dict[str, dict] = {}
    changed: dict[str, dict] = {}
    for unit, got in spans.items():
        got.sort(key=lambda x: x[0])
        for y in range(max(2009, got[0][0].year - 1), today.year + 1):
            a, b, name = date(y, 7, 1), date(y + 1, 7, 1), f"{y}-{(y + 1) % 100:02d}"
            on = [x for x in got if x[0] < b and x[1] > a and x[0] <= today]
            if a > today or not on:
                continue
            _, _, d, sells, draws = on[-1]
            r4 = lambda v: None if v is None else round(v, 4)  # noqa: E731
            out.setdefault(unit, {})[name] = [r4(sells), r4(d)] + ([] if draws is None else [r4(draws)])
            each: list[list] = []
            for x in on:
                pair = [r4(x[3])] + ([] if x[4] is None else [r4(x[4])])
                if not each or each[-1][1:] != pair:
                    each.append([max(x[0], a).isoformat(), *pair])
            if len(each) > 1:
                changed.setdefault(unit, {})[name] = each
    return out, changed


def day_of(v) -> date:
    return v.date() if isinstance(v, datetime) else v


def make(ctx) -> str:
    import duckdb

    now, root = datetime.now(timezone.utc), os.path.abspath(ctx.store)
    for t in record.STANDING:
        if not standing(ctx.aemo, root, t):
            raise RuntimeError(f"no {t} snapshot in the bucket")   # said by the daily run, which goes on to the next
    con = duckdb.connect()
    units = record.registration(con, root)
    both = "SECONDARY_TLF" in build.columns(root, "DUDETAILSUMMARY")     # a copy of the registration from before AEMO added it doesn't say a battery's factor for selling
    rows = con.execute(f"""SELECT DUID, START_DATE, END_DATE, CAST(TRANSMISSIONLOSSFACTOR AS DOUBLE), CAST(DISTRIBUTIONLOSSFACTOR AS DOUBLE), {"CAST(SECONDARY_TLF AS DOUBLE)" if both else "NULL"}, upper(coalesce(DISPATCHTYPE, '')) = 'BIDIRECTIONAL' OR START_DATE >= TIMESTAMP '2024-06-03'
        FROM read_parquet('{root}/parquet/DUDETAILSUMMARY/*/*/*.parquet', hive_partitioning=true, union_by_name=true)""").fetchall()
    years, changed = by_year([(u, day_of(a), day_of(b), *rest) for u, a, b, *rest in rows], build.market_today(now))
    if not both:
        for u in [u for u in years if units.get(u, {}).get("type") == "BIDIRECTIONAL"]:
            years[u] = {y: [None, d, t] for y, (t, d) in years[u].items()}
            changed.pop(u, None)
    out = {u: {"station": units[u]["station"], "region": build.REGIONS[units[u]["region"]], "fuel": units[u]["kind"], "type": units[u]["type"], "capacity_mw": units[u]["capacity_mw"], "years": dict(sorted(y.items())),
               **({"changed": changed[u]} if u in changed else {})}
           for u, y in sorted(years.items()) if u in units and units[u]["region"] in build.REGIONS}
    if not out:
        raise RuntimeError("no loss factors in AEMO's registration")
    ctx.site.put("losses/factors.json", {"units": out, "columns": COLUMNS, "newest_year": max(y for u in out.values() for y in u["years"]), "source": SOURCE, "method": METHOD, "credit": build.credit(now.year),
                                         "licence": "Calculations: CC BY 4.0", "built_at": now.isoformat(timespec="seconds")})
    return f"{len(out)} units, {sum(len(u['years']) for u in out.values())} years of factors, {sum(any(len(v) > 2 for v in u['years'].values()) for u in out.values())} with one for charging as well"


def run(ctx) -> str:
    if ctx.args != ["build"]:
        raise SystemExit("words: build")
    return make(ctx)


def daily(ctx) -> str:
    return make(ctx)
