"""What each unit was enabled for in the ten frequency services, and about what it earned, for the MCP server's frequency_earnings
and batteries tools. Runs after frequency.py, whose prices it uses.

AEMO's dispatch records (DISPATCHLOAD) hold, for every unit and 5 minutes, the MW of each service it was enabled for. A provider is
paid that MW times the region's price for the service, for the 5 minutes: a twelfth of the price, which is for an hour.

  services/<year>.json                    each unit's months: average MW enabled and estimated earnings, by service
  services/days/<region>/<year>.json      each unit's estimated earnings a day, all services together

    run(ctx): build [from] [to]     every month from July 2009, or a range (YYYY-MM); the work is shared out by year
    daily(ctx)                      this month and last
"""
from __future__ import annotations

import os
import shutil
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from .. import bids, build
from .curtailed import fetch, held, next_month
from .frequency import FIRST_MONTH, PER_DAY, SERVICES
from .past_rebids import standing

PREFIX = ("services/",)
TABLE = "DISPATCHLOAD"
COLUMN = {k: c.removesuffix("RRP") for k, c in SERVICES.items()}   # raise_6_second: RAISE6SEC, the MW enabled
SOURCE = "AEMO NEMWEB: DISPATCHLOAD (MW enabled for each service), DISPATCHPRICE (prices); registration: DUDETAILSUMMARY, STATION, PARTICIPANT, DUALLOC, GENUNITS"
METHOD = ("Estimated: the MW each unit was enabled for in each frequency service, every 5 minutes, times the region's price for the service (in $ for each MW for an hour), "
          "divided by 12. It is what was paid for standing ready, before each company's share of what the services cost, penalties and fees. The 1 second services began on "
          "9 October 2023, but AEMO's monthly records have their prices only from August 2024, so no earnings are given for them before then.")


def pay_sql(root: str, m: str) -> str:
    """One row a unit, day and service with any MW enabled: the MW added up, the $, and the intervals enabled without a price. The run used is the
    one that stood (bids.one_target), so a unit's MW here go with its dispatch targets elsewhere."""
    have = build.columns(root, TABLE)
    cols = {k: c for k, c in COLUMN.items() if c in have}
    s, e = f"{m}-01", f"{next_month(m)}-01"
    return f"""WITH dl AS (
  SELECT DUID, SETTLEMENTDATE AS t, {', '.join(f'CAST({c} AS DOUBLE) AS {k}' for k, c in cols.items())}
  FROM read_parquet('{root}/parquet/{TABLE}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true)
  WHERE INTERVENTION IN (0, 1) AND SETTLEMENTDATE > TIMESTAMP '{s}' AND SETTLEMENTDATE <= TIMESTAMP '{e}'
  QUALIFY row_number() OVER (PARTITION BY DUID, SETTLEMENTDATE {bids.one_target(root)}) = 1),
long AS (UNPIVOT dl ON {', '.join(cols)} INTO NAME service VALUE mw)
SELECT l.DUID, CAST(l.t - INTERVAL 5 MINUTE AS DATE) AS day, l.service, sum(l.mw) AS mw, sum(l.mw * p.price) / 12 AS paid, count(*) FILTER (WHERE p.price IS NULL) AS unpriced
FROM long l JOIN unit u ON u.duid = l.DUID LEFT JOIN price p ON p.region = u.region AND p.service = l.service AND p.t = l.t
WHERE l.mw > 0 GROUP BY 1, 2, 3"""


def load_units(con, root: str, m: str) -> dict[str, dict]:
    """Who each unit was at the end of the month: the table unit (duid, region), and its station, company and fuel."""
    con.execute(f"""CREATE OR REPLACE TEMP TABLE bidders AS SELECT DISTINCT DUID
        FROM read_parquet('{root}/parquet/{TABLE}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true)""")
    out = {}
    for duid, reg, kind, station, _pid, company, fuel in con.execute(bids.units_sql(
            root, m, "LASTCHANGED" in build.columns(root, "STATION"), "LASTCHANGED" in build.columns(root, "PARTICIPANT"),
            build.fuel_case("mode(nullif(trim(g.CO2E_ENERGY_SOURCE), ''))"))).fetchall():
        if reg in build.REGIONS:
            out[duid] = {"region": reg, "station": station, "company": company, "fuel": fuel, "type": (kind or "GENERATOR").upper()}
    con.execute("CREATE OR REPLACE TEMP TABLE unit (duid VARCHAR, region VARCHAR)")
    con.executemany("INSERT INTO unit VALUES (?, ?)", [(d, u["region"]) for d, u in out.items()])
    return out


def load_prices(con, ctx, m: str) -> str | None:
    """The table price (region, service, t, price) from frequency.py's month files. Gives the last day every region has prices for."""
    import csv

    first, lasts, path = datetime.fromisoformat(f"{m}-01"), [], os.path.join(ctx.store, "prices.csv")
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        for reg, short in build.REGIONS.items():
            doc = ctx.site.get(f"frequency/{short}/{m}.json")
            if not doc:
                return None
            for k, v in doc["prices"].items():
                w.writerows((reg, k, (first + timedelta(minutes=5 * (i + 1))).isoformat(), x) for i, x in enumerate(v) if x is not None)
            lasts.append((first + timedelta(days=doc["days"] - 1)).date().isoformat())
    con.execute(f"CREATE OR REPLACE TEMP TABLE price AS SELECT * FROM read_csv('{path}', header=false, columns={{'region': 'VARCHAR', 'service': 'VARCHAR', 't': 'TIMESTAMP', 'price': 'DOUBLE'}})")
    os.remove(path)
    return min(lasts)


def tidy(v, nd=2):
    v = round(float(v), nd)
    return int(v) if v == int(v) else v


def one_month(ctx, con, root: str, m: str, keys: list[str]) -> dict | None:
    """{days, units: {duid: who, mw: {service: average MW}, paid: {service: $ or None}, by_day: {day: $}}}"""
    last = load_prices(con, ctx, m)
    if not last:
        return None
    shutil.rmtree(os.path.join(root, "parquet", TABLE), ignore_errors=True)
    fetch(ctx, root, TABLE, keys)
    who = load_units(con, root, m)
    seen = {str(d) for (d,) in con.execute(f"""SELECT DISTINCT CAST(SETTLEMENTDATE - INTERVAL 5 MINUTE AS DATE)
        FROM read_parquet('{root}/parquet/{TABLE}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true)""").fetchall()}
    days = sorted(d for d in seen if d[:7] == m and d <= last)
    out = {d: {**w, "mw": defaultdict(float), "paid": defaultdict(float), "unpriced": set(), "by_day": defaultdict(float)} for d, w in who.items()}
    for duid, day, service, mw, paid, unpriced in con.execute(pay_sql(root, m)).fetchall():
        if str(day) not in days:
            continue
        u = out[duid]
        u["mw"][service] += mw
        if unpriced * 20 > PER_DAY:   # more than 5% of the day has no price: no figure is better than a low one
            u["unpriced"].add(service)
        u["paid"][service] += paid or 0
        u["by_day"][str(day)] += paid or 0
    shutil.rmtree(os.path.join(root, "parquet", TABLE), ignore_errors=True)
    units = {}
    for duid, u in out.items():
        if u["mw"]:
            units[duid] = {**{k: u[k] for k in ("region", "station", "company", "fuel", "type")},
                           "mw": {k: tidy(v / (len(days) * PER_DAY)) for k, v in u["mw"].items()},
                           "paid": {k: None if k in u["unpriced"] else round(u["paid"][k]) for k in u["mw"]}, "by_day": {d: round(v) for d, v in u["by_day"].items() if round(v)}}
    total = sum(v or 0 for u in units.values() for v in u["paid"].values())
    print(f"  {m}: {len(days)} days, {len(units)} units, ${total:,.0f}; batteries ${sum(v or 0 for u in units.values() if u['fuel'] == 'battery' for v in u['paid'].values()):,.0f}", flush=True)
    return {"days": days, "units": units}


def write_year(ctx, y: str, got: dict[str, dict], foot: dict) -> None:
    """The year's files: these months, and the other months as they were."""
    was = ctx.site.get(f"services/{y}.json") or {"months": [], "days": [], "units": {}}
    months = sorted(set(was["months"]) | set(got))
    counted = dict(zip(was["months"], was["days"])) | {m: len(x["days"]) for m, x in got.items()}
    to = max([x["days"][-1] for x in got.values() if x["days"]] + [was.get("to") or ""])
    units: dict[str, dict] = {}
    for d, u in was["units"].items():
        at = {m: i for i, m in enumerate(was["months"])}
        units[d] = {**{k: v for k, v in u.items() if k not in ("mw", "paid")}, **{w: {k: {m: v[at[m]] for m in at if m not in got and v[at[m]] is not None} for k, v in u[w].items()} for w in ("mw", "paid")}}
    for m in sorted(got):
        for d, u in got[m]["units"].items():
            x = units.setdefault(d, {"mw": {}, "paid": {}})
            x.update({k: u[k] for k in ("region", "station", "company", "fuel", "type")})
            for w in ("mw", "paid"):
                for k, v in u[w].items():
                    x[w].setdefault(k, {})[m] = v
    doc = {}
    for d, u in sorted(units.items()):
        keep = [k for k in SERVICES if u["mw"].get(k)]
        if keep:
            doc[d] = {**{k: u[k] for k in ("region", "station", "company", "fuel", "type")}, **{w: {k: [u[w].get(k, {}).get(m) for m in months] for k in keep} for w in ("mw", "paid")}}
    ctx.site.put(f"services/{y}.json", {"year": int(y), "time": build.TIME_NOTE, "units_of": "mw: average MW enabled over the month; paid: estimated $", "months": months,
                                        "days": [counted[m] for m in months], "to": to, "units": doc, **foot})
    for reg, short in build.REGIONS.items():
        key = f"services/days/{short}/{y}.json"
        old = ctx.site.get(key) or {"dates": [], "units": {}}
        dates = sorted({x for x in old["dates"] if x[:7] not in got} | {x for g in got.values() for x in g["days"]})
        paid: dict[str, dict[str, int]] = {d: {x: v for x, v in zip(old["dates"], vs) if x[:7] not in got and v} for d, vs in old["units"].items()}
        for g in got.values():
            for d, u in g["units"].items():
                if u["region"] == reg:
                    paid.setdefault(d, {}).update(u["by_day"])
        rows = {d: [vs.get(x, 0) for x in dates] for d, vs in sorted(paid.items()) if vs}
        if dates:
            ctx.site.put(key, {"region": reg, "year": int(y), "time": build.TIME_NOTE, "units_of": "estimated $ a day, all ten services with a price", "dates": dates, "units": rows, **foot})


def make(ctx, months: list[str], now: datetime | None = None) -> str:
    import duckdb

    now = now or datetime.now(timezone.utc)
    root = os.path.abspath(ctx.store)
    os.makedirs(root, exist_ok=True)
    parts = held(ctx.aemo, TABLE)
    if not standing(ctx):
        raise SystemExit("AEMO's registration tables aren't on hand")
    foot = {"source": SOURCE, "method": METHOD, "credit": build.credit(now.year), "licence": "Calculations: CC BY 4.0", "built_at": now.isoformat(timespec="seconds")}
    con, done = duckdb.connect(), 0
    for y in sorted({m[:4] for m in months}):
        got = {}
        for m in (x for x in months if x[:4] == y and parts.get(x)):
            x = one_month(ctx, con, root, m, parts[m])
            if x and x["days"]:
                got[m] = x
                done += 1
        if got:
            write_year(ctx, y, got, foot)
    return f"{done} months"


def run(ctx) -> str:
    word, rest = (ctx.args or [""])[0], (ctx.args or [""])[1:]
    if word != "build" or len(rest) > 2 or any(not build.MONTH.match(m) for m in rest):
        raise SystemExit("words: build [from] [to], months as YYYY-MM")
    first, last = (rest[0], rest[-1]) if rest else (FIRST_MONTH, build.market_today().isoformat()[:7])
    months, m = [], max(first, FIRST_MONTH)
    while m <= last:
        months.append(m)
        m = next_month(m)
    mine = ctx.mine(sorted({m[:4] for m in months}, reverse=True))   # a year stays with one job, which writes its files
    return make(ctx, [m for m in months if m[:4] in mine])


def daily(ctx) -> str:
    today = build.market_today()
    return make(ctx, sorted({today.isoformat()[:7], (today.replace(day=1) - timedelta(days=1)).isoformat()[:7]}))
