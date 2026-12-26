"""Coal units that went from a good output to nothing within ten minutes, year by year, for the MCP server's sudden_stops.

AEMO publishes no list of trips. Its reading of each unit every 5 minutes shows them: a coal unit coming off as planned runs down
over an hour or more first, to its lowest steady output. One that was at 60% or more of its year's highest output and at nought within two readings, and stayed
there for half an hour, is listed. A unit that is off can still read a few MW, so nought is anything under 5% of its highest: no coal unit can run that low. Only coal: gas, hydro and batteries go from full to nothing in minutes as a matter of course.

A unit is followed until it runs again, however many years that takes: past the first weeks of the next year from the months of each
unit's daily highs (units/output/month/), so only the day it came back is read in full.

  stops/<year>.json   {stops: [[unit, station, region, last reading before, MW then, % of its highest, minutes to nought, first reading
                      above nought after (null: still off at the end of looked_to), hours off], ...] by time, highest: {unit: MW},
                      ran: {unit: [station, region, first day, last day it ran]}, units, first_day, last_day, looked_to}
                      A reading at midnight is the last of the day it ends: 24:00.

    run(ctx): build [from] [to]     years, from 2010 (readings begin on 1 November 2010)
    daily(ctx)                      this year, last year in January, and any year with a unit still off
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from .. import build

PREFIX = ("stops/",)
FIRST_DAY = date(2010, 11, 1)
STATES = ("nsw", "qld", "sa", "vic")      # Tasmania has no coal
PER_DAY, SHARE, LEAST, OFF, STAY = 288, 0.6, 50, 0.05, 6
AFTER = 45      # days of the next year read in full as well, for when a unit came back
SOURCE = "AEMO NEMWEB: DISPATCH_UNIT_SCADA; registration: DUDETAILSUMMARY, DUALLOC, GENUNITS, STATION"
METHOD = ("From AEMO's reading of each coal unit's output every 5 minutes: a unit at 60% or more of its highest output of the year (and at least 50 MW, which leaves out a coal station's own small gas turbine) that was at nothing, or next to it (under 5% of its highest), within ten minutes, "
          "and stayed there for half an hour. Each is followed until the unit was at 5% again, however long that took. A planned stop runs down over an hour or more first, to the least the unit can run at. AEMO doesn't publish a list of trips, and the readings don't say why a unit stopped.")


def find(v: list, top: float) -> list[tuple[int, int, int | None]]:
    """(last reading before, readings to nought, first reading above nought after) for each sudden stop."""
    out, i, n = [], 0, len(v)
    off = OFF * top
    low = lambda x: x is not None and x < off  # noqa: E731
    high = lambda x: x is not None and x >= max(LEAST, SHARE * top)  # noqa: E731
    while i < n - STAY - 1:       # the last high reading is the one that counts: from two back only if the one between was on the way down
        k = next((k for k in (1, 2) if all(low(x) for x in v[i + k:i + k + STAY]) and (k == 1 or not high(v[i + 1]))), None) if high(v[i]) else None
        if k is None:
            i += 1
            continue
        j = i + k
        while j < n and (v[j] is None or v[j] < off):
            j += 1
        out.append((i, k, j if j < n else None))
        i = j
    return out


def back_from(ctx, region: str, unit: str, off: float, first: date, last: date, months: dict) -> tuple[date, int] | None:
    """The day and reading a unit was next running at, off being the MW under which it isn't, from first to last: the months of daily highs say which day to read, and a day
    they don't have yet is read itself. months keeps the ones read."""
    d = first
    while d <= last:
        m = d.isoformat()[:7]
        if (region, m) not in months:
            months[region, m] = ctx.site.get(f"units/output/month/{region}/{m}.json") or {}
        doc = months[region, m]
        highs = dict(zip(doc.get("dates") or [], ((doc.get("units") or {}).get(unit) or {}).get("highest_mw") or []))
        held = set(doc.get("days_held") or [])
        while d <= last and d.isoformat()[:7] == m:
            day = d.isoformat()
            if day not in held or (highs.get(day) or 0) >= off:
                v = ((ctx.site.get(f"units/output/{region}/{day}.json") or {}).get("units") or {}).get(unit) or []
                k = next((k for k, x in enumerate(v[:PER_DAY]) if x is not None and x >= off), None)
                if k is not None:
                    return d, k
            d += timedelta(days=1)
    return None


def newest_day(ctx, regions, yesterday: date) -> date:
    """The newest day these states' readings are in for: a day that comes late is looked at once it's there."""
    for n in range(10):
        d = yesterday - timedelta(days=n)
        if all(ctx.site.get(f"units/output/{r}/{d.isoformat()}.json") for r in regions):
            return d
    return yesterday - timedelta(days=10)


def moment(day: date, k: int) -> str:
    """The end of the day's reading k."""
    return f"{day.isoformat()} {(k + 1) * 5 // 60:02d}:{(k + 1) * 5 % 60:02d}"


def hours_between(day: date, k: int, day2: date, k2: int) -> float:
    return round(((day2 - day).days * PER_DAY + k2 - k) / 12, 1)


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
    at = lambda i: moment(first + timedelta(days=i // PER_DAY), i % PER_DAY)  # noqa: E731
    rows, highest, ran, months, newest = [], {}, {}, {}, newest_day(ctx, {g["region"] for g in units.values()}, today - timedelta(days=1))
    for u, g in units.items():
        top = max((x for x in g["v"][:own] if x is not None), default=0)
        if top < LEAST:
            continue
        highest[u] = top
        on = [i // PER_DAY for i, x in enumerate(g["v"][:own]) if x is not None and x >= OFF * top]
        ran[u] = [g["station"], g["region"], *((first + timedelta(days=n)).isoformat() for n in (on[0], on[-1]))]
        for i, k, j in find(g["v"], top):
            if i >= own:
                continue
            back = None if j is None else (at(j), round((j - i - k) / 12, 1))
            if j is None and last < newest:
                found = back_from(ctx, g["region"], u, OFF * top, last + timedelta(days=1), newest, months)
                back = found and (moment(*found), hours_between(first + timedelta(days=(i + k) // PER_DAY), (i + k) % PER_DAY, *found))
            rows.append([u, g["station"], g["region"], at(i), g["v"][i], round(100 * g["v"][i] / top), 5 * k, *(back or (None, None))])
    rows.sort(key=lambda r: (r[3], r[0]))
    ctx.site.put(f"stops/{y}.json", {
        "year": y, "time": build.TIME_NOTE, "columns": ["unit", "station", "region", "last_reading_before", "mw_before", "pct_of_highest", "minutes_to_nought", "back_at", "hours_off"], "stops": rows,
        "highest": dict(sorted(highest.items())), "ran": dict(sorted(ran.items())), "units": len(highest), "first_day": first.isoformat(), "last_day": end.isoformat(), "looked_to": newest.isoformat(), "source": SOURCE, "method": METHOD, "credit": build.credit(now.year),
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


def still_off(ctx, y: int, now: datetime) -> int:
    """Looks on, over the days since the year's file was last looked at, for each unit that was still off then; gives how many are back."""
    doc = ctx.site.get(f"stops/{y}.json") or {}
    waiting = [r for r in doc.get("stops", []) if r[7] is None]
    if not waiting:
        return 0
    newest, looked, months, n = newest_day(ctx, {r[2] for r in waiting}, build.market_today(now) - timedelta(days=1)), date.fromisoformat(doc.get("looked_to") or doc["last_day"]), {}, 0
    for r in waiting:
        found = back_from(ctx, r[2], r[0], OFF * doc["highest"][r[0]], looked + timedelta(days=1), newest, months)
        if found:
            at_nought = (int(r[3][11:13]) * 60 + int(r[3][14:16]) + r[6]) // 5 - 1     # counted in readings from the start of the day in the row
            r[7], r[8], n = moment(*found), hours_between(date.fromisoformat(r[3][:10]), at_nought, *found), n + 1
    if newest > looked:
        ctx.site.put(f"stops/{y}.json", {**doc, "looked_to": newest.isoformat(), "built_at": now.isoformat(timespec="seconds")})
    return n


def daily(ctx) -> str:
    now, today = datetime.now(timezone.utc), build.market_today()
    fresh = sorted({(today - timedelta(days=AFTER)).year, (today - timedelta(days=1)).year})
    back = sum(still_off(ctx, y, now) for y in range(FIRST_DAY.year, fresh[0]))
    return make(ctx, fresh) + (f"; {back} back from earlier years" if back else "")
