"""How much wind and solar farm output was curtailed, state by state, every 5 minutes, for the MCP server's curtailment tool.

The same reckoning as record/curtailment.json (scripts/display/curtail.py), farm by farm: what each semi-scheduled wind and
solar farm could have produced (AEMO's forecast for it, or the availability it offered where that was lower) less its
dispatch target, where the target was lower. AEMO's dispatch records (DISPATCHLOAD) hold the lower of the two as a farm's
AVAILABILITY; the forecast itself (UIGF) is there as well only from August 2023. Each month is set against AEMO's own totals
for each state (DISPATCHREGIONSUM: the SS_WIND_ and SS_SOLAR_ columns, from 2020, and wind and solar together, in every
year), and the log says how often they agree.

The files begin in June 2014. From then on the dispatch targets add up to AEMO's state totals in at least 99.95% of intervals
every month, and what the farms could have made is never above AEMO's forecast for the state in more than 0.01%. In every
month from July 2009 to May 2014 it was above the forecast in some intervals (up to 20% of them), so an availability then
isn't always the lower of the two and can't be used the same way. AEMO dispatched 3 to 18 such farms in those years.

  curtailed/<region>/<month>.json   MW available and MW curtailed, wind farms and solar farms, every 5 minutes
  curtailed/<region>/<year>.json    each day's MWh, and each month's by hour of the day
  farms/<month>.json                each farm's days: MWh it could have made, MWh curtailed, and how much of that was while its state's
                                    price was below zero

    run(ctx): look [months]          which columns each year's records have, and how often the two tables agree (counts only)
              build [from] [to]      the files, for every month from June 2014 or a range (YYYY-MM); the work is shared out by year
    daily(ctx)                       this month and last
"""
from __future__ import annotations

import json
import os
import shutil
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from .. import bids, build, record
from ..ask import standing

PREFIX = ("curtailed/", "farms/")
UNITS, STATES = "DISPATCHLOAD", "DISPATCHREGIONSUM"
KINDS = ("wind", "solar")
PER_DAY = 288
FIRST_MONTH = "2014-06"   # see the note above
LOOK = [f"{y}-11" for y in range(2009, 2027)]
STATE_COLUMNS = tuple(f"SS_{k}_{c}" for k in ("WIND", "SOLAR") for c in ("UIGF", "AVAILABILITY", "CLEAREDMW")) + (
    "UIGF", "SEMISCHEDULE_CLEAREDMW", "TOTALINTERMITTENTGENERATION")
SOURCE = "AEMO NEMWEB: DISPATCHLOAD (AVAILABILITY, UIGF, TOTALCLEARED); registration: DUALLOC, GENUNITS, DUDETAILSUMMARY, STATION"
METHOD = ("Available: what each semi-scheduled wind and solar farm could have produced, added up: AEMO's forecast for the farm, or the "
          "availability the farm offered where that was lower, so output a farm didn't offer (for example with part of it out of service) "
          "isn't counted. Curtailed: that less AEMO's dispatch target for the farm, where the target was lower, added up. It covers "
          "limits on the network and the farms' own offers (for example when prices are below zero) together, as AEMO's records don't "
          "separate them. Farms AEMO doesn't forecast and dispatch (non-scheduled: mostly small or older ones) aren't in it; farms says how many "
          "are. Where AEMO ran an intervention, the figures are its physical run's. Figures begin in June 2014: before then, the availability in "
          "AEMO's records is at times above its forecast, so what the farms could have made isn't certain.")


def next_month(m: str) -> str:
    y, mo = int(m[:4]), int(m[5:7])
    return f"{y + (mo == 12)}-{1 if mo == 12 else mo + 1:02d}"


def month_days(m: str) -> int:
    return (date.fromisoformat(next_month(m) + "-01") - date.fromisoformat(m + "-01")).days


def held(aemo, table: str) -> dict[str, list[str]]:
    """{month: the table's files}."""
    out: dict[str, list[str]] = defaultdict(list)
    for k, size in aemo.list(f"parquet/{table}/").items():
        p = k.split("/")
        if len(p) == 5 and p[3].startswith("month=") and k.endswith(".parquet") and size:
            out[p[3].removeprefix("month=")].append(k)
    return out


def fetch(ctx, root: str, table: str, keys: list[str]) -> None:
    shutil.rmtree(os.path.join(root, "parquet", table), ignore_errors=True)
    for k in keys:
        ctx.aemo.download(k, os.path.join(root, *k.split("/")))


def ready(ctx, root: str):
    """A connection with the farms: table farm(duid, region, kind), and semi_when(duid, a, b), when each was semi-scheduled."""
    import duckdb

    for t in record.STANDING:
        if not standing(ctx.aemo, root, t):
            raise SystemExit(f"no {t} snapshot in the bucket")
    con = duckdb.connect()
    units = record.registration(con, root)
    con.execute("CREATE TABLE farm (duid VARCHAR, region VARCHAR, kind VARCHAR)")
    con.executemany("INSERT INTO farm VALUES (?, ?, ?)", [(d, u["region"], u["kind"]) for d, u in units.items() if u["kind"] in KINDS and u["region"] in build.REGIONS])
    con.execute("CREATE TABLE about (duid VARCHAR, station VARCHAR, capacity DOUBLE)")
    con.executemany("INSERT INTO about VALUES (?, ?, ?)", [(d, u["station"], u["capacity_mw"]) for d, u in units.items() if u["kind"] in KINDS and u["region"] in build.REGIONS])
    con.execute(f"""CREATE TABLE semi_when AS SELECT DISTINCT DUID AS duid, START_DATE AS a, END_DATE AS b
        FROM read_parquet('{root}/parquet/DUDETAILSUMMARY/*/*/*.parquet', hive_partitioning=true, union_by_name=true)
        WHERE upper(trim(SCHEDULE_TYPE)) LIKE 'SEMI%'""")
    return con


def farms_sql(root: str, m: str) -> str:
    """One row per farm and interval: forecast, availability and target, from the physical run's newest copy. Some rows of February to
    June 2022 are in AEMO's file more than once, alike but for their figures: the one the bid files use (bids.one_target)."""
    cols = build.columns(root, UNITS)
    num = lambda c: f"CAST(l.{c} AS DOUBLE)" if c in cols else "CAST(NULL AS DOUBLE)"  # noqa: E731
    order = bids.one_target(root) + ", AVAILABILITY DESC NULLS LAST"
    return f"""
SELECT l.SETTLEMENTDATE AS t, l.DUID AS duid, f.region, f.kind, {num('UIGF')} AS uigf, {num('AVAILABILITY')} AS avail, {num('TOTALCLEARED')} AS target
FROM read_parquet('{root}/parquet/{UNITS}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true) l JOIN farm f ON f.duid = l.DUID
WHERE l.INTERVENTION IN (0, 1) QUALIFY row_number() OVER (PARTITION BY l.SETTLEMENTDATE, l.DUID {order}) = 1"""


def load_farms(con, root: str, m: str) -> None:
    """Table u: farms_sql's rows for the month, only the times each farm was semi-scheduled (AEMO's forecast for it says so too)."""
    con.execute(f"""CREATE OR REPLACE TABLE u AS SELECT *, least(coalesce(uigf, avail), coalesce(avail, uigf)) AS cap FROM ({farms_sql(root, m)}) x
        WHERE target IS NOT NULL AND coalesce(uigf, avail) IS NOT NULL
          AND (uigf IS NOT NULL OR EXISTS (SELECT 1 FROM semi_when s WHERE s.duid = x.duid AND x.t > s.a AND x.t <= s.b))""")


ADDED = """SELECT region, kind, t, sum(greatest(cap, 0)) AS available, sum(greatest(cap - target, 0)) AS curtailed, sum(target) AS target, count(*) AS farms
FROM u GROUP BY ALL"""


def states_sql(root: str, m: str) -> str:
    """AEMO's own totals: one row per region, kind and interval."""
    cols = build.columns(root, STATES)
    num = lambda c: f"CAST({c} AS DOUBLE)" if c in cols else "CAST(NULL AS DOUBLE)"  # noqa: E731
    src = f"read_parquet('{root}/parquet/{STATES}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true)"
    one = f"(SELECT * FROM {src} WHERE INTERVENTION IN (0, 1) QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, REGIONID {build.physical(root, STATES)}) = 1)"
    return " UNION ALL ".join(f"""SELECT SETTLEMENTDATE AS t, REGIONID AS region, '{k}' AS kind, {num(f'SS_{k.upper()}_UIGF')} AS s_uigf,
        {num(f'SS_{k.upper()}_AVAILABILITY')} AS s_avail, {num(f'SS_{k.upper()}_CLEAREDMW')} AS s_target,
        {num('UIGF')} AS all_uigf, {num('SEMISCHEDULE_CLEAREDMW')} AS all_target FROM {one}""" for k in KINDS)


AGREE = """SELECT count(*) AS n,
  count(*) FILTER (WHERE abs(target - s_target) <= 1), count(s_target),
  count(*) FILTER (WHERE abs(available - s_avail) <= 1), count(s_avail),
  count(*) FILTER (WHERE abs(available - s_uigf) <= 1), count(s_uigf), count(*) FILTER (WHERE available > s_uigf + 1)
FROM a JOIN s USING (region, kind, t)"""
# Wind and solar together, against the state's totals AEMO's records hold in every year.
AGREE_ALL = """SELECT count(*) FILTER (WHERE abs(x.target - y.all_target) <= 1), count(y.all_target),
  count(*) FILTER (WHERE abs(x.available - y.all_uigf) <= 1), count(y.all_uigf), count(*) FILTER (WHERE x.available > y.all_uigf + 1)
FROM (SELECT region, t, sum(available) AS available, sum(target) AS target FROM a GROUP BY ALL) x
JOIN (SELECT region, t, any_value(all_uigf) AS all_uigf, any_value(all_target) AS all_target FROM s GROUP BY ALL) y USING (region, t)"""


def share(k, n) -> str:
    return f"{100 * k / n:.2f}%" if n else "none held"


def against(con, root: str, m: str) -> dict:
    """How often the farms added up agree with AEMO's totals for the state, to 1 MW. Needs table a (ADDED)."""
    con.execute(f"CREATE OR REPLACE TABLE s AS {states_sql(root, m)}")
    n, t, tn, v, vn, f, fn, over = con.execute(AGREE).fetchone()
    at, atn, af, afn, aover = con.execute(AGREE_ALL).fetchone()
    return {"intervals": n, "targets": share(t, tn), "availability": share(v, vn), "forecast": share(f, fn), "above_forecast": share(over, fn),
            "wind_and_solar_targets": share(at, atn), "wind_and_solar_forecast": share(af, afn), "wind_and_solar_above_forecast": share(aover, afn)}


def look(ctx, months: list[str]) -> str:
    root = os.path.abspath(ctx.store)
    con = ready(ctx, root)
    parts = {t: held(ctx.aemo, t) for t in (UNITS, STATES)}
    said = []
    for t in parts:
        print(f"{t}: {len(parts[t])} months, {min(parts[t])} to {max(parts[t])}", flush=True)
    for m in ctx.mine(months):
        rec: dict = {"month": m}
        for t in (UNITS, STATES):
            fetch(ctx, root, t, parts[t].get(m, []))
            rec[t] = sorted({k.split("/")[2] for k in parts[t].get(m, [])})
        if rec[STATES]:
            cols = build.columns(root, STATES)
            have = [c for c in STATE_COLUMNS if c in cols]
            src = f"read_parquet('{root}/parquet/{STATES}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true)"
            got = con.execute(f"SELECT count(*){''.join(f', count(*) FILTER (WHERE {c} IS NOT NULL AND {c} <> 0)' for c in have)} FROM {src}").fetchone()
            rec["state_rows"], rec["state_columns"] = got[0], {c: (dict(zip(have, got[1:])).get(c, "no column")) for c in STATE_COLUMNS}
        if rec[UNITS]:
            cols = build.columns(root, UNITS)
            rec["unit_columns"] = {c: c in cols for c in ("AVAILABILITY", "UIGF", "TOTALCLEARED", "SEMIDISPATCHCAP", "INTERVENTION")}
            load_farms(con, root, m)
            rec["farm_rows"], rec["farms"], rec["with_forecast"], rec["availability_above_forecast"] = con.execute(
                "SELECT count(*), count(DISTINCT duid), count(uigf), count(*) FILTER (WHERE avail > uigf + 0.001) FROM u").fetchone()
            rec["wind_solar_units_not_semi_scheduled"] = con.execute(f"SELECT count(DISTINCT duid) FROM ({farms_sql(root, m)}) WHERE duid NOT IN (SELECT duid FROM u)").fetchone()[0]
            con.execute(f"CREATE OR REPLACE TABLE a AS {ADDED}")
            if rec[STATES]:
                rec["agree"] = against(con, root, m)
                # The share curtailed three ways, as differences in percentage points from the farm-by-farm one.
                rec["points_from_farm_by_farm"] = {k: {"with_state_forecast": f, "with_state_availability": v} for k, f, v in con.execute("""
                    SELECT kind, round(100 * sum(greatest(s_uigf - s_target, 0)) / nullif(sum(s_uigf), 0) - 100 * sum(curtailed) / nullif(sum(available), 0), 2),
                           round(100 * sum(greatest(s_avail - s_target, 0)) / nullif(sum(s_avail), 0) - 100 * sum(curtailed) / nullif(sum(available), 0), 2)
                    FROM a JOIN s USING (region, kind, t) GROUP BY kind ORDER BY kind DESC""").fetchall()}
        said.append(rec)
        print(json.dumps(rec), flush=True)
        for t in (UNITS, STATES):
            shutil.rmtree(os.path.join(root, "parquet", t), ignore_errors=True)
    with open(os.path.join(ctx.out, f"curtailed-look-{ctx.shard[0]}.json"), "w") as fh:
        json.dump(said, fh, indent=1)
    return f"{len(said)} months looked at"


def r1(v):
    return None if v is None else round(v, 1)


def one_month(ctx, con, root: str, m: str, parts: dict, foot: dict, today: date) -> dict[str, dict]:
    """Writes the month's file for each region; gives {region: {"days": {day: figures}, "hours": {...}, "farms": {...}}}."""
    fetch(ctx, root, UNITS, parts[UNITS][m])
    load_farms(con, root, m)
    con.execute(f"CREATE OR REPLACE TABLE a AS {ADDED}")
    said = ""
    if parts[STATES].get(m):
        fetch(ctx, root, STATES, parts[STATES][m])
        g = against(con, root, m)
        said = (f"; agrees with AEMO's state totals to 1 MW: targets {g['targets']}, availability {g['availability']}, forecast {g['forecast']}; wind and solar "
                f"together: targets {g['wind_and_solar_targets']}, forecast {g['wind_and_solar_forecast']}, above it {g['wind_and_solar_above_forecast']}")
    first, days = datetime.fromisoformat(f"{m}-01"), month_days(m)
    n = min(days, (today - first.date()).days) * PER_DAY   # whole days only: today is left out
    rows = con.execute("SELECT region, kind, t, available, curtailed FROM a").fetchall()
    farms = dict(((r, k), c) for r, k, c in con.execute("SELECT region, kind, count(DISTINCT duid) FROM u GROUP BY ALL").fetchall())
    # An interval where AEMO's records hold only a few of the farms has no figure, never a low one.
    seen = con.execute("SELECT CAST(t - INTERVAL 5 MINUTE AS DATE), t, count(*) FROM u GROUP BY ALL").fetchall()
    few = {t for ts in build.thin_intervals(seen, ["day", "t", "nem_units"]).values() for t in ts}
    whole = {t for _, t, _ in seen if t not in few}
    grid: dict[str, dict[str, list]] = {}
    at = lambda t: round((t - first).total_seconds() / 300) - 1  # noqa: E731
    for region, kind, t, available, curtailed in rows:
        i = at(t)
        if t in few or not 0 <= i < n:
            continue
        g = grid.setdefault(region, {}).setdefault(kind, {"available": [None] * n, "curtailed": [None] * n})
        g["available"][i], g["curtailed"][i] = available, curtailed
    out = {}
    for region, kinds in sorted(grid.items()):
        short = build.REGIONS[region]
        count = {k: farms.get((region, k), 0) for k in KINDS}
        ctx.site.put(f"curtailed/{short}/{m}.json", {
            "region": region, "month": m, "time": build.TIME_NOTE, "interval_minutes": 5, "first_interval_ending": "00:05", "units": "MW", "farms": count,
            **{f"{k}_{w}": [r1(v) for v in kinds[k][w]] for k in KINDS if k in kinds for w in ("available", "curtailed")}, **foot})
        got = out[short] = {"days": {}, "farms": count, "hours": {"days": 0, **{f"{k}_{w}": [0.0] * 24 for k in KINDS if k in kinds for w in ("available", "curtailed")}}}
        for d in range(n // PER_DAY):
            day = (first + timedelta(days=d)).date()
            span = range(d * PER_DAY, (d + 1) * PER_DAY)
            have = sum(1 for i in span if first + timedelta(minutes=5 * (i + 1)) in whole)
            if not have:
                continue
            f = {"intervals": have}
            for k in kinds:
                for w in ("available", "curtailed"):
                    v = kinds[k][w][d * PER_DAY:(d + 1) * PER_DAY]
                    f[f"{k}_{w}"] = sum(x for x in v if x is not None) / 12 if any(x is not None for x in v) else None
                    if have == PER_DAY:   # the average day is of whole days
                        for h in range(24):
                            got["hours"][f"{k}_{w}"][h] += sum(x or 0 for x in v[h * 12:(h + 1) * 12]) / 12
            got["hours"]["days"] += have == PER_DAY
            got["days"][day.isoformat()] = f
    write_farms(ctx, con, m, n // PER_DAY, few, foot)
    for t in (UNITS, STATES):
        shutil.rmtree(os.path.join(root, "parquet", t), ignore_errors=True)
    print(f"  {m}: {sum(farms.values())} farms, {len(few)} intervals with few of them left out{said}", flush=True)
    return out


def write_farms(ctx, con, m: str, days: int, few: set, foot: dict) -> None:
    """Each farm's days, over the same intervals as the state's figures."""
    if not days:
        return
    first = datetime.fromisoformat(f"{m}-01")
    dates = [(first + timedelta(days=d)).date().isoformat() for d in range(days)]
    with ThreadPoolExecutor(12) as pool:
        got = pool.map(lambda x: (*x, (ctx.site.get(f"day/{build.REGIONS[x[0]]}/{x[1]}.json") or {}).get("price")), [(r, d) for r in build.REGIONS for d in dates])
        priced = {(r, d): p for r, d, p in got if p and any(v is not None for v in p)}
    con.execute("CREATE OR REPLACE TABLE left_out (t TIMESTAMP)")
    if few:
        con.executemany("INSERT INTO left_out VALUES (?)", [(t,) for t in few])
    con.execute("CREATE OR REPLACE TABLE below (region VARCHAR, t TIMESTAMP)")
    below = [(r, datetime.fromisoformat(d) + timedelta(minutes=5 * (i + 1))) for (r, d), p in priced.items() for i, v in enumerate(p) if v is not None and v < 0]
    if below:
        con.executemany("INSERT INTO below VALUES (?, ?)", below)
    rows = con.execute("""SELECT u.duid, u.region, u.kind, any_value(a.station), any_value(a.capacity), CAST(u.t - INTERVAL 5 MINUTE AS DATE) AS day, count(*),
        sum(greatest(cap, 0)) / 12, sum(greatest(cap - target, 0)) / 12, coalesce(sum(greatest(cap - target, 0)) FILTER (WHERE b.t IS NOT NULL), 0) / 12
        FROM u LEFT JOIN about a USING (duid) LEFT JOIN below b ON b.region = u.region AND b.t = u.t
        WHERE u.t NOT IN (SELECT t FROM left_out) GROUP BY u.duid, u.region, u.kind, day ORDER BY u.duid, day""").fetchall()
    farms: dict[str, dict] = {}
    for duid, region, kind, station, cap, day, held, could, lost, below0 in rows:
        d = (day - first.date()).days
        if not 0 <= d < days:
            continue
        f = farms.setdefault(duid, {"station": station, "region": build.REGIONS[region], "fuel": kind, "capacity_mw": cap, **{k: [None] * days for k in ("intervals", "available", "curtailed", "curtailed_below_0")}})
        f["intervals"][d], f["available"][d], f["curtailed"][d] = held, r1(could), r1(lost)
        f["curtailed_below_0"][d] = r1(below0) if (region, day.isoformat()) in priced else None
    ctx.site.put(f"farms/{m}.json", {"month": m, "first_day": dates[0], "days": days, "time": build.TIME_NOTE, "units": "MWh a day", "farms": farms, **foot})


def write_year(ctx, short: str, y: str, months: dict[str, dict], foot: dict) -> None:
    """The year's file: these months, and the other months as they were (none before FIRST_MONTH)."""
    key = f"curtailed/{short}/{y}.json"
    was = ctx.site.get(key) or {}
    figures = [f"{k}_{w}" for k in KINDS for w in ("available", "curtailed")]
    days = {d: {"intervals": was["intervals"][i], **{f: was[f"{f}_mwh"][i] for f in figures}} for i, d in enumerate(was.get("dates", [])) if d[:7] not in months and d[:7] >= FIRST_MONTH}
    hours = {m: h for m, h in was.get("by_hour_mwh", {}).items() if m not in months and m >= FIRST_MONTH}
    farms = {m: f for m, f in was.get("farms", {}).items() if m not in months and m >= FIRST_MONTH}
    for m, got in months.items():
        days.update({d: {**f, **{k: r1(f.get(k)) for k in figures}} for d, f in got["days"].items()})
        hours[m] = {k: v if k == "days" else [round(x, 1) for x in v] for k, v in got["hours"].items()}
        farms[m] = got["farms"]
    order = sorted(days)
    if order:
        ctx.site.put(key, {"region": short, "year": int(y), "time": build.TIME_NOTE, "units": "MWh", "dates": order, "intervals": [days[d]["intervals"] for d in order],
                           **{f"{k}_mwh": [days[d].get(k) for d in order] for k in figures}, "farms": dict(sorted(farms.items())), "by_hour_mwh": dict(sorted(hours.items())), **foot})


def make(ctx, months: list[str], now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    root = os.path.abspath(ctx.store)
    con = ready(ctx, root)
    parts = {t: held(ctx.aemo, t) for t in (UNITS, STATES)}
    todo = [m for m in months if parts[UNITS].get(m)]
    foot = {"source": SOURCE, "method": METHOD, "credit": build.credit(now.year), "licence": "Calculations: CC BY 4.0", "built_at": now.isoformat(timespec="seconds")}
    today, done = build.market_today(now), 0
    for y in sorted({m[:4] for m in todo}):
        per: dict[str, dict[str, dict]] = defaultdict(dict)
        for m in (x for x in todo if x[:4] == y):
            for short, got in one_month(ctx, con, root, m, parts, foot, today).items():
                per[short][m] = got
            done += 1
        for short, got in sorted(per.items()):
            write_year(ctx, short, y, got, foot)
    return f"{done} months"


def run(ctx) -> str:
    word, rest = (ctx.args or [""])[0], (ctx.args or [""])[1:]
    if any(not build.MONTH.match(m) for m in rest) or word not in ("look", "build"):
        raise SystemExit("words: look [months], or build [from] [to], months as YYYY-MM")
    if word == "look":
        return look(ctx, rest or LOOK)
    if not rest:
        rest = [FIRST_MONTH, build.market_today().isoformat()[:7]]
    first, last = max(rest[0], FIRST_MONTH), rest[-1]
    months, m = [], first
    while m <= last:
        months.append(m)
        m = next_month(m)
    mine = ctx.mine(sorted({m[:4] for m in months}, reverse=True))   # a year stays with one job, which writes its file
    return make(ctx, [m for m in months if m[:4] in mine])


def daily(ctx) -> str:
    today = build.market_today()
    return make(ctx, sorted({today.isoformat()[:7], (today.replace(day=1) - timedelta(days=1)).isoformat()[:7]}))
