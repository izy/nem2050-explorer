"""Coal units that went from a good output to nothing within ten minutes, year by year, for the MCP server's sudden_stops.

AEMO publishes no list of trips. Its reading of each unit every 5 minutes shows them: a coal unit coming off as planned runs down
over an hour or more first, to its lowest steady output. One that was at 60% or more of its year's highest output and at nought within two readings, and stayed
there for half an hour, is listed. Only coal: gas, hydro and batteries go from full to nothing in minutes as a matter of course.

  stops/<year>.json   {stops: [[unit, station, region, last reading before, MW then, % of its highest, minutes to nought, first reading
                      above nought after (null: not yet), hours off], ...] by time, highest: {unit: MW}, units, first_day, last_day}

    run(ctx): build [from] [to]     years, from 2010 (readings begin on 1 November 2010)
    daily(ctx)                      this year, and last year in January
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from .. import build

PREFIX = ("stops/",)
FIRST_DAY = date(2010, 11, 1)
STATES = ("nsw", "qld", "sa", "vic")      # Tasmania has no coal
PER_DAY, SHARE, LEAST, OFF, STAY = 288, 0.6, 50, 1, 6
AFTER = 45      # days of the next year read as well, for when a unit came back
SOURCE = "AEMO NEMWEB: DISPATCH_UNIT_SCADA; registration: DUDETAILSUMMARY, DUALLOC, GENUNITS, STATION"
METHOD = ("From AEMO's reading of each coal unit's output every 5 minutes: a unit at 60% or more of its highest output of the year (and at least 50 MW, which leaves out a coal station's own small gas turbine) that was at 1 MW or less within ten minutes, "
          "and stayed there for half an hour. A planned stop runs down over an hour or more first, to the least the unit can run at. AEMO doesn't publish a list of trips, and the readings don't say why a unit stopped.")


def find(v: list, top: float) -> list[tuple[int, int, int | None]]:
    """(last reading before, readings to nought, first reading above nought after) for each sudden stop."""
    out, i, n = [], 0, len(v)
    low = lambda x: x is not None and x <= OFF  # noqa: E731
    high = lambda x: x is not None and x >= max(LEAST, SHARE * top)  # noqa: E731
    while i < n - STAY - 1:       # the last high reading is the one that counts: from two back only if the one between was on the way down
        k = next((k for k in (1, 2) if all(low(x) for x in v[i + k:i + k + STAY]) and (k == 1 or not high(v[i + 1]))), None) if high(v[i]) else None
        if k is None:
            i += 1
            continue
        j = i + k
        while j < n and (v[j] is None or v[j] <= OFF):
            j += 1
        out.append((i, k, j if j < n else None))
        i = j
    return out


def year(ctx, y: int, now: datetime) -> int:
    today = build.market_today(now)
    first, end = max(date(y, 1, 1), FIRST_DAY), min(date(y, 12, 31), today - timedelta(days=1))
    last = min(end + timedelta(days=AFTER), today - timedelta(days=1))
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    if not days:
        return 0
    units: dict[str, dict] = {}

    def one(job):
        s, i, d = job
        return s, i, ctx.site.get(f"units/output/{s}/{d.isoformat()}.json")
    with ThreadPoolExecutor(16) as pool:
        for s, i, doc in pool.map(one, [(s, i, d) for i, d in enumerate(days) for s in STATES]):
            for u, about in ((doc or {}).get("about") or {}).items():
                if about.get("fuel") == "coal" and u in doc["units"]:
                    g = units.setdefault(u, {"region": s, "station": about.get("station"), "v": [None] * (len(days) * PER_DAY)})
                    g["v"][i * PER_DAY:(i + 1) * PER_DAY] = (doc["units"][u] + [None] * PER_DAY)[:PER_DAY]
                    g["station"] = about.get("station") or g["station"]
    own = ((end - first).days + 1) * PER_DAY
    at = lambda i: (datetime.combine(first, datetime.min.time()) + timedelta(minutes=5 * (i + 1))).strftime("%Y-%m-%d %H:%M")  # noqa: E731
    rows, highest = [], {}
    for u, g in units.items():
        top = max((x for x in g["v"][:own] if x is not None), default=0)
        if top < LEAST:
            continue
        highest[u] = top
        rows += [[u, g["station"], g["region"], at(i), g["v"][i], round(100 * g["v"][i] / top), 5 * k, None if j is None else at(j), None if j is None else round((j - i - k) / 12, 1)]
                 for i, k, j in find(g["v"], top) if i < own]
    rows.sort(key=lambda r: (r[3], r[0]))
    ctx.site.put(f"stops/{y}.json", {
        "year": y, "time": build.TIME_NOTE, "columns": ["unit", "station", "region", "last_reading_before", "mw_before", "pct_of_highest", "minutes_to_nought", "back_at", "hours_off"], "stops": rows,
        "highest": dict(sorted(highest.items())), "units": len(highest), "first_day": first.isoformat(), "last_day": end.isoformat(), "source": SOURCE, "method": METHOD, "credit": build.credit(now.year),
        "licence": "Calculations: CC BY 4.0", "built_at": now.isoformat(timespec="seconds")})
    return len(rows)


def make(ctx, years: list[int]) -> str:
    now = datetime.now(timezone.utc)
    done = [(y, year(ctx, y, now)) for y in years]
    return ", ".join(f"{y}: {n} stops" for y, n in done) or "nothing for this job"


def run(ctx) -> str:
    word, rest = (ctx.args or [""])[0], (ctx.args or [""])[1:]
    if word != "build" or any(not (x.isdigit() and len(x) == 4) for x in rest):
        raise SystemExit("words: build [from] [to], years as YYYY")
    a, b = int(rest[0]) if rest else FIRST_DAY.year, int(rest[-1]) if rest else build.market_today().year
    return make(ctx, ctx.mine(list(range(b, a - 1, -1))))


def daily(ctx) -> str:
    today = build.market_today()
    return make(ctx, sorted({(today - timedelta(days=AFTER)).year, (today - timedelta(days=1)).year}))
