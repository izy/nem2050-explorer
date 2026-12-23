"""The prices of the ten frequency services in each region, every 5 minutes from July 2009, for the MCP server's frequency_prices tool.

AEMO's dispatch prices (DISPATCHPRICE) hold a price for each service as well as for energy: raise and lower, each 6 second,
60 second, 5 minute and regulation, and 1 second from August 2024 (that market began in October 2023). The rows are chosen as for the energy
price (scripts/display/build.py): AEMO's pricing run (INTERVENTION 0) and the newest copy of a row. The early copy of a day
from AEMO's next-morning report has no prices for the services, so it isn't read: a day waits for AEMO's full record.

  frequency/<region>/<month>.json   prices: ten lists, a price for each 5 minutes of the month, the first ending 00:05 on the 1st;
                                    null where AEMO's records have none. A month still going stops at its newest day held
  frequency/<region>/<year>.json    each day's average and highest price of each service, and how many prices they are of

    run(ctx): build [from] [to]     every month from July 2009, or a range (YYYY-MM); the work is shared out by year
    daily(ctx)                      this month and last
"""
from __future__ import annotations

import os
import shutil
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from .. import build
from .curtailed import held, month_days, next_month

PREFIX = ("frequency/",)
TABLE = "DISPATCHPRICE"
FIRST_MONTH = "2009-07"
PER_DAY = 288
# As the live files name them (nemdata/src/recent.js SERVICE_KEYS), in the same order.
SERVICES = {f"{way}_{name}": f"{way.upper()}{col}RRP" for way in ("raise", "lower")
            for name, col in (("1_second", "1SEC"), ("6_second", "6SEC"), ("60_second", "60SEC"), ("5_minute", "5MIN"), ("regulation", "REG"))}
ONE_SECOND_FROM = date(2023, 10, 9)   # the 1 second services' first day: a figure before it isn't a price
SOURCE = "AEMO NEMWEB: DISPATCHPRICE (regional prices of the frequency services)"
UNITS = "$/MW for an hour of the service, each 5 minutes"
METHOD = ("Each region's price for each frequency service as AEMO's dispatch set it, from its pricing run. null: AEMO's records have no price. "
          "The 1 second services began on 9 October 2023, and AEMO's monthly records have their prices from August 2024. Averages are plain averages of the 5-minute prices held.")


def rows_sql(root: str, m: str) -> str:
    """One row per region and interval: the ten prices, from the pricing run's newest copy."""
    cols = build.columns(root, TABLE)
    price = lambda c: f"CAST({c} AS DOUBLE)" if c in cols else "CAST(NULL AS DOUBLE)"  # noqa: E731
    return f"""SELECT SETTLEMENTDATE AS t, REGIONID AS region, {', '.join(f'{price(c)} AS {k}' for k, c in SERVICES.items())}
        FROM read_parquet('{root}/parquet/{TABLE}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true)
        WHERE INTERVENTION = 0 QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID {build.newest(root, TABLE)}) = 1"""


def tidy(v):
    """AEMO's figure, without the noise of binary fractions."""
    return None if v is None else round(v, 5)


def one_month(ctx, con, root: str, m: str, keys: list[str], foot: dict) -> dict[str, dict[str, dict]]:
    """Write each region's month and give {region: {day: {service: (average, highest, prices held)}}}."""
    folder = os.path.join(root, "parquet", TABLE)
    shutil.rmtree(folder, ignore_errors=True)
    for k in keys:
        ctx.aemo.download(k, os.path.join(root, *k.split("/")))
    first, whole = datetime.fromisoformat(f"{m}-01"), month_days(m) * PER_DAY
    names = list(SERVICES)
    grid = {short: {k: [None] * whole for k in names} for short in build.REGIONS.values()}
    rows = con.execute(rows_sql(root, m)).fetchall()
    early = kept = 0
    for t, region, *prices in rows:
        i = round((t - first).total_seconds() / 300) - 1
        if region not in build.REGIONS or not 0 <= i < whole:
            continue
        before = (first + timedelta(minutes=5 * i)).date() < ONE_SECOND_FROM
        for k, v in zip(names, prices):
            if before and k.endswith("1_second"):
                early += v is not None
                continue
            grid[build.REGIONS[region]][k][i] = tidy(v)
        kept += 1
    shutil.rmtree(folder, ignore_errors=True)
    out: dict[str, dict[str, dict]] = {}
    count = dict.fromkeys(names, 0)
    for short, prices in grid.items():
        last = max((i for v in prices.values() for i, x in enumerate(v) if x is not None), default=-1)
        if last < 0:
            continue
        n = (last // PER_DAY + 1) * PER_DAY
        ctx.site.put(f"frequency/{short}/{m}.json", {
            "region": next(r for r, s in build.REGIONS.items() if s == short), "month": m, "first_day": f"{m}-01", "days": n // PER_DAY, "time": build.TIME_NOTE,
            "interval_minutes": 5, "first_interval_ending": "00:05", "units": UNITS, "prices": {k: v[:n] for k, v in prices.items()}, **foot})
        days = out[short] = {}
        for d in range(n // PER_DAY):
            got = {k: [x for x in v[d * PER_DAY:(d + 1) * PER_DAY] if x is not None] for k, v in prices.items()}
            for k, v in got.items():
                count[k] += len(v)
            if any(got.values()):
                days[(first + timedelta(days=d)).date().isoformat()] = {k: (round(sum(v) / len(v), 5), max(v), len(v)) if v else (None, None, 0) for k, v in got.items()}
    print(f"  {m}: {len(rows)} rows, {kept} used, of {whole * len(build.REGIONS)} in a whole month; prices held: "
          + ", ".join(f"{k} {v}" for k, v in count.items()) + (f"; {early} 1 second figures from before the services began left out" if early else ""), flush=True)
    return out


def write_year(ctx, short: str, y: str, months: dict[str, dict[str, dict]], foot: dict) -> None:
    """The year's file: these months, and the other months as they were."""
    key = f"frequency/{short}/{y}.json"
    was = ctx.site.get(key) or {}
    days = {d: {k: (was["average"][k][i], was["highest"][k][i], was["held"][k][i]) for k in SERVICES} for i, d in enumerate(was.get("dates", [])) if d[:7] not in months}
    for got in months.values():
        days.update(got)
    order = sorted(days)
    if order:
        ctx.site.put(key, {"region": next(r for r, s in build.REGIONS.items() if s == short), "year": int(y), "time": build.TIME_NOTE, "units": UNITS, "dates": order,
                           **{w: {k: [days[d][k][i] for d in order] for k in SERVICES} for i, w in enumerate(("average", "highest", "held"))}, **foot})


def make(ctx, months: list[str], now: datetime | None = None) -> str:
    import duckdb

    now = now or datetime.now(timezone.utc)
    root = os.path.abspath(ctx.store)
    parts = {m: [k for k in keys if "__provisional__" not in k] for m, keys in held(ctx.aemo, TABLE).items()}
    foot = {"source": SOURCE, "method": METHOD, "credit": build.credit(now.year), "licence": "Prices are AEMO's figures as published; averages: CC BY 4.0",
            "built_at": now.isoformat(timespec="seconds")}
    con, done = duckdb.connect(), 0
    for y in sorted({m[:4] for m in months}):
        per: dict[str, dict[str, dict]] = defaultdict(dict)
        for m in (x for x in months if x[:4] == y and parts.get(x)):
            for short, got in one_month(ctx, con, root, m, parts[m], foot).items():
                per[short][m] = got
            done += 1
        for short, got in sorted(per.items()):
            write_year(ctx, short, y, got, foot)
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
    mine = ctx.mine(sorted({m[:4] for m in months}, reverse=True))   # a year stays with one job, which writes its file
    return make(ctx, [m for m in months if m[:4] in mine])


def daily(ctx) -> str:
    today = build.market_today()
    return make(ctx, sorted({today.isoformat()[:7], (today.replace(day=1) - timedelta(days=1)).isoformat()[:7]}))
