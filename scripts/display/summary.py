"""Daily summaries for "Make a chart": one file per region and year, so a chart over months or years fetches a
file a year instead of hundreds of day files. Built from the data site's own files, so they match its charts:

  summary/<region>/<year>.json, one column per figure, a value per day (dates in "dates"):
    * from price/<region>/<month>.json (from July 2009): price_avg, the plain average of the day's 5-minute prices;
      price_weighted, the day's price weighted by native demand, as the AER and AEMO weight it (as on the prices page: each 5-minute
      price by that interval's demand, before 1 October 2021 too); price_high and price_low, its highest and lowest 5-minute prices; price_energy, the
      demand energy (MWh) the weighting uses, so a period's weighted price is the sum of price_weighted times
      price_energy over the sum of price_energy;
    * from day/<region>/<day>.json (complete days, from November 2010): demand_avg and demand_max (MW) and
      demand_mwh; intervals, below_0, above_300 and at_cap (how many 5-minute prices were below $0, above
      $300, or at the market price cap in force, AEMO's MARKET_PRICE_THRESHOLDS); output_intervals, the
      intervals with output figures, and mwh: the energy from each fuel over those intervals, charging
      (batteries charging and pumped hydro pumping, as a positive number) and net_imports (below zero: sent
      out); rooftop, rooftop solar's energy where AEMO's estimate covers the whole day. rooftop_first_published lists the
      days whose estimate is as AEMO first published it, until its monthly archive has them.
  summary/revenue/<region>/<year>.json, a value per day from the day files: each fuel's market revenue (its output over each
    interval, the average of the readings at its start and end, times the price the market settled at) and the energy it came with, and what charging and pumping paid.
  summary/link/<interconnector>/<year>.json, a value per day from link/<interconnector>/<day>.json (from July 2009),
    counted as the MCP server's power_flows counts a day: the intervals with power flowing each way and with none,
    the energy and largest flow each way, and the intervals at a limit or held by one, each way.
  A day with only one of the two sources has nulls for the other's figures. "caps" lists the market price cap from each
  date it took effect, so a page can count prices at the cap in any part of a day.

A year is rebuilt whole from its files.

    rec = run(read_bucket, site_bucket, store_dir, out_dir, years)   # years None: every year on hand
"""
from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from . import ask, build

HIGH = ask.HIGH
SOURCE = ("AEMO NEMWEB: DISPATCHPRICE, DISPATCHREGIONSUM, DISPATCH_UNIT_SCADA, ROOFTOP_PV_ACTUAL, MARKET_PRICE_THRESHOLDS; "
          "registration: DUDETAILSUMMARY, DUALLOC, GENUNITS")
LICENCE = ask.LICENCE
METHOD = (
    "A value per day, from the data site's price files (from July 2009) and day files (complete days, from November 2010). "
    "price_avg: the plain average of the day's 5-minute prices; price_weighted: the day's price weighted by demand, as on the "
    "prices page (each 5-minute price by that interval's demand, as the AER weights it, before 1 October 2021 too); price_high, price_low: the highest and lowest 5-minute "
    "prices; price_energy: the demand energy (MWh) that weighting uses, so a period's weighted price is the sum of "
    "price_weighted times price_energy over the sum of price_energy. demand_avg, demand_max: AEMO's dispatch demand (which leaves out rooftop solar), MW; demand_mwh: its energy. "
    "intervals: 5-minute intervals with a price; below_0 and at_or_below_0: those with a price below $0 and at or below $0 "
    "(AEMO's QED counts the second), from the price files, counted before rounding; above_300, at_cap: those above $300, and "
    "at the market price cap in force. output_intervals: intervals with output figures; mwh: energy from each fuel and "
    "charging (batteries charging and pumped hydro pumping, positive) over those intervals, net_imports (below zero: sent "
    "out) over every interval, and rooftop (rooftop solar) over the half-hours with AEMO's estimate; for the days in rooftop_first_published it is the "
    "estimate as AEMO first published it, which its monthly archive replaces about three weeks after the month ends. On a day with gaps in "
    "AEMO's records each figure counts the intervals it has (the MCP server's day_on_the_grid does the same; the grid page's "
    "shares are of the intervals with both unit output and rooftop solar); AEMO's gaps are listed in index.json. Output is AEMO's "
    "reading at the start of each 5-minute interval. Null: no "
    "figure for that day.")
MWH_KEYS = (*build.GROUPS, "charging", "net_imports", "rooftop")
ROOF_FIRST = "rooftop_first_published"   # the days whose rooftop solar is AEMO's estimate as first published
LINK_SOURCE = "AEMO NEMWEB: DISPATCHINTERCONNECTORRES, DISPATCHPRICE"
LINK_METHOD = (
    "A value per day for each interconnector, from the data site's link files (from July 2009), counted as the MCP server's "
    "power_flows counts a day. intervals: 5-minute intervals with a flow figure (AEMO's dispatch target, intervention runs left "
    "out); to_intervals and from_intervals: those with power flowing from the first region to the second (above zero) and back "
    "(below zero); still_intervals: a flow of exactly zero, counted only there. mwh_to, mwh_from: the energy each way (a twelfth of "
    "an hour an interval), to a tenth of a MWh. max_to, max_from: the largest flow each way, MW (0 when none). at_limit_to, "
    "at_limit_from: intervals with power flowing that way within 1 MW of the most AEMO's dispatch allowed that way, or past it. "
    "held_to, held_from: intervals when a limit sat on the far side of zero, so AEMO's dispatch required power to flow that way, "
    "and the flow sat at it. Null: no figure for that day (the limits: none in that day's file).")
LINK_COLS = ("intervals", "to_intervals", "from_intervals", "still_intervals", "mwh_to", "mwh_from", "max_to", "max_from",
             "at_limit_to", "at_limit_from", "held_to", "held_from")


def link_day(d: dict) -> dict:
    """One link file's day, counted as the MCP server's power_flows counts it (nemdata/src/mcp.js)."""
    f = d.get("flow") or []
    e, m = d.get("export_limit"), d.get("import_limit")
    vals = [v for v in f if v is not None]
    fwd, back = [v for v in vals if v > 0], [v for v in vals if v < 0]
    lim = {"at_limit_to": 0, "at_limit_from": 0, "held_to": 0, "held_from": 0}
    if e:
        for i, v in enumerate(f):
            if v is None or v == 0:  # no flow at all counts once, as no flow
                continue
            ei = e[i] if i < len(e) else None
            mi = m[i] if m and i < len(m) else None
            if ei is not None and v >= ei - 1:
                lim["at_limit_to" if ei >= 0 else "held_from"] += 1
            elif mi is not None and v <= mi + 1:
                lim["at_limit_from" if mi <= 0 else "held_to"] += 1
    return {"intervals": len(vals), "to_intervals": len(fwd), "from_intervals": len(back), "still_intervals": len(vals) - len(fwd) - len(back),
            "mwh_to": js_round(sum(fwd) / 12, 1), "mwh_from": js_round(-sum(back) / 12, 1),
            "max_to": max(fwd) if fwd else 0, "max_from": -min(back) if back else 0,
            **{k: (v if e else None) for k, v in lim.items()}}


def link_year(days: dict[str, dict]) -> dict:
    dates = sorted(days)
    rows = [link_day(days[d]) for d in dates]
    first = days[dates[0]]
    return {"from": first.get("from"), "to": first.get("to"), "dates": dates, **{c: [r[c] for r in rows] for c in LINK_COLS}}


MONTHLY_METHOD = ("From the price files, a month at a time: days, the days with prices; weighted, the price weighted by native demand "
                  "(AEMO's INITIALSUPPLY plus TOTALINTERMITTENTGENERATION) over the days that have it, and energy, that native demand; "
                  "average, the plain average of the days' plain averages of 5-minute prices; highest and lowest, the month's highest and "
                  "lowest 5-minute price; below_0 and at_or_below_0, 5-minute intervals below $0 and at or below $0 (before rounding), "
                  "counted on counted_days; pending, days with prices whose weighted price waits for AEMO's native demand figures. "
                  "exact: the same sums as whole numbers, from the daily figures as published (weighted to the cent, energy to a "
                  "tenth of a MWh, average to the cent): weighted_energy, the sum of each day's weighted price in cents times its "
                  "energy in tenths of a MWh; energy, in tenths of a MWh; average, the sum of the days' averages in cents. Any run "
                  "of months adds up exactly as its days do: weighted = weighted_energy / energy / 100, average = average / days / "
                  "100. Days after the newest complete day are left out, as everywhere on the site. Rewritten by every build, from "
                  "every price file; the daily audit recomputes each month and requires an exact match.")


def day_figures(d: dict, caps: list) -> dict:
    """One day file's figures."""
    start = datetime.fromisoformat(d["first_interval_end"])
    missing = set(d.get("output_missing") or [])
    out, charging = d["output"], d.get("charging") or []
    n = neg = high = at_cap = nout = 0
    mwh = {k: 0.0 for k in (*build.GROUPS, "charging", "net_imports")}
    for i, p in enumerate(d["price"]):
        if p is None:
            continue
        n += 1
        neg += p < 0
        high += p > HIGH
        cap = ask.cap_at(caps, start + timedelta(minutes=5 * i))
        at_cap += cap is not None and p >= cap - 0.005
    for i in range(len(d["price"])):
        if i in missing or any(out[g][i] is None for g in build.GROUPS):
            continue
        nout += 1
        for g in build.GROUPS:
            mwh[g] += out[g][i] / 12
        c = charging[i] if i < len(charging) else None
        mwh["charging"] += -c / 12 if c is not None else 0.0
    # Net imports come from AEMO's regional figures, not unit output: every interval that has them.
    nets = [v for v in d["net_imports"] if v is not None]
    dem = [v for v in d["demand"] if v is not None]
    rf = d.get("rooftop_solar")
    # As first published, half hour by half hour, until AEMO's monthly archive has the month: only a day with all 48 of them.
    halves = [v for v in (rf.get("mw") or []) if v is not None] if rf else []
    early = bool(rf and rf.get("first_published"))
    if early and len(halves) < 48:
        halves = []
    roof = sum(halves) / 2 if halves else None  # the half-hours with AEMO's estimate (all 48 but on a listed gap day)
    return {"demand_avg": round(sum(dem) / len(dem), 1) if dem else None, "demand_max": round(max(dem), 1) if dem else None,
            "demand_mwh": round(sum(dem) / 12) if dem else None, "intervals": n, "_below_0_day": neg, "above_300": high, "at_cap": at_cap,
            "output_intervals": nout, **{f"mwh.{k}": (round(v) if nout else None) for k, v in mwh.items() if k != "net_imports"},
            "mwh.net_imports": round(sum(nets) / 12) if nets else None,
            "mwh.rooftop": round(roof) if roof is not None else None, "_roof_first": early and roof is not None}


SPIKE_METHOD = ("Every day of the year with a 5-minute price above $300/MWh, from the region's day files (AEMO's pricing run, as the "
                "day view shows it): the day's highest 5-minute price and every interval above $300 as [index, price], index 0 being "
                "the 5 minutes ending 00:05 (NEM time). Rewritten by every build for the years it touches.")


def spike_days(days: dict[str, dict]) -> dict:
    """{dates, highest, intervals}: the days with a 5-minute price above HIGH, from a year's day files ({date: file})."""
    out = {"dates": [], "highest": [], "intervals": []}
    for day in sorted(days):
        price = days[day].get("price") or []
        above = [[i, p] for i, p in enumerate(price) if p is not None and p > HIGH]
        if above:
            out["dates"].append(day)
            out["highest"].append(max(p for p in price if p is not None))
            out["intervals"].append(above)
    return out


FIVE_MINUTE_SETTLEMENT = "2021-10-01"   # settled on each 5-minute price from this day, on the half-hour's average before it
REVENUE_METHOD = ("Each fuel's output over each 5-minute interval (the average of AEMO's readings of each unit at its start and its end, added up by "
                  "fuel; the reading at its start alone where the next one is missing) times the region's price for it, added up over the day: the 5-minute price from 1 October 2021; before then the average of the half-hour's six 5-minute "
                  "prices, which is the price the market settled at. charging: what batteries charging and pumped hydro pumping paid, worked out "
                  "the same way (below zero when they were paid to take power). An estimate, for the energy market only: before contracts, loss factors, fees "
                  "and frequency-service payments, and counting all a station generates, though the part it uses itself isn't sold. Intervals without output or a price are left out of both the revenue and the energy.")


def settled(price: list, day: str) -> list:
    """The price each 5-minute interval's energy settled at."""
    if day >= FIVE_MINUTE_SETTLEMENT:
        return price
    out = []
    for h in range(0, len(price), 6):
        six = price[h:h + 6]
        out += [sum(six) / 6 if len(six) == 6 and None not in six else None] * len(six)
    return out


def over_interval(starts: list, after=None) -> list:
    """Average output over each interval from readings at each interval's start: the mean of its own reading and the next
    interval's (after: the next day's first), or its own alone where there is no next one."""
    ends = [*starts[1:], after]
    return [a if a is None or b is None else (a + b) / 2 for a, b in zip(starts, ends)]


def revenue_days(days: dict[str, dict], after: dict | None = None) -> dict:
    """{dates, revenue: {fuel: [$ per day]}, energy_mwh: {fuel: [...]}, charging_paid, charging_mwh, intervals}, from a year's
    day files ({date: file}). after: the day file of the 1 January after them, for the last interval of 31 December."""
    out = {"dates": [], "revenue": {g: [] for g in build.GROUPS}, "energy_mwh": {g: [] for g in build.GROUPS}, "charging_paid": [], "charging_mwh": [], "intervals": []}
    for day in sorted(days):
        d, then = days[day], date.fromisoformat(day) + timedelta(days=1)
        nxt = days.get(then.isoformat()) or (after if then.year > int(day[:4]) else None) or {}
        first = lambda vals: vals[0] if vals else None  # noqa: E731
        price = settled(d["price"], day)
        gen = {g: over_interval(d["output"][g], first((nxt.get("output") or {}).get(g))) for g in build.GROUPS}
        charging = over_interval(d.get("charging") or [], first(nxt.get("charging")))
        missing = set(d.get("output_missing") or [])
        rows = [i for i, p in enumerate(price) if p is not None and i not in missing and all(gen[g][i] is not None for g in build.GROUPS)]
        if not rows:
            continue
        out["dates"].append(day)
        out["intervals"].append(len(rows))
        for g in build.GROUPS:
            out["revenue"][g].append(round(sum(gen[g][i] * price[i] for i in rows) / 12))
            out["energy_mwh"][g].append(round(sum(gen[g][i] for i in rows) / 12, 1))
        took = [(-charging[i], price[i]) for i in rows if i < len(charging) and charging[i] is not None]
        out["charging_paid"].append(round(sum(m * p for m, p in took) / 12))
        out["charging_mwh"].append(round(sum(m for m, _ in took) / 12, 1))
    return out


PRICE_COLS = (("price_avg", "avg5"), ("price_weighted", "weighted"), ("price_high", "max5"), ("price_low", "min5"), ("price_energy", "energy"),
              ("below_0", "below_0"), ("at_or_below_0", "at_or_below_0"))
DAY_COLS = ("demand_avg", "demand_max", "demand_mwh", "intervals", "below_0", "at_or_below_0", "above_300", "at_cap", "output_intervals")
COUNT_COLS = {"below_0", "at_or_below_0", "price_energy"}


def region_year(days: dict[str, dict], prices: dict[str, dict], caps: list) -> dict:
    """{dates, column: [value per date], mwh: {key: [...]}} from a year's day files ({date: file}) and price files ({month: file})."""
    by: dict[str, dict] = {}
    first: list[str] = []   # days whose rooftop solar is as first published
    for m, pf in prices.items():
        start = date.fromisoformat(pf["first_day"])
        for i in range(pf.get("days") or len(pf.get("avg5") or [])):
            row = by.setdefault((start + timedelta(days=i)).isoformat(), {})
            for col, key in PRICE_COLS:
                vals = pf.get(key) or []
                v = vals[i] if i < len(vals) else None
                row[col] = (round(v) if col in COUNT_COLS else round(v, 2)) if v is not None else None
    for day, d in days.items():
        row = by.setdefault(day, {})
        row.update(day_figures(d, caps))
        # Below $0 from the price files (counted on prices before rounding); from the day file only where a price
        # file predates that count.
        day_count = row.pop("_below_0_day")
        if row.pop("_roof_first"):
            first.append(day)
        if row.get("below_0") is None:
            row["below_0"] = day_count
    dates = sorted(d for d, row in by.items() if any(v is not None for v in row.values()))
    col = lambda k: [by[d].get(k) for d in dates]  # noqa: E731
    return {"dates": dates, **{c: col(c) for c, _ in PRICE_COLS}, **{c: col(c) for c in DAY_COLS},
            "mwh": {k: col(f"mwh.{k}") for k in MWH_KEYS}, ROOF_FIRST: sorted(first)}


def cents(v: float) -> int:
    """A figure published to the cent (or to a tenth, times 10) as a whole number, exactly."""
    return int(round(v * 100))


def tenths(v: float) -> int:
    return int(round(v * 10))


def monthly(prices: dict[str, dict], newest: str | None = None) -> dict:
    """Each month's price figures for one region, from its price files ({YYYY-MM: file}), for questions over many
    months (one file instead of one a month): the days with prices; the price weighted by native demand over the days
    that have it, with that energy; the plain average of the daily averages; the highest and lowest 5-minute price;
    intervals below $0 and at or below $0, and the days those were counted on. Days without prices (not yet in) are
    left out; days with prices but not yet native demand are listed as pending."""
    keys = ("months", "days", "weighted", "energy", "average", "highest", "lowest", "below_0", "at_or_below_0", "counted_days")
    out = {k: [] for k in keys}
    exact = {"weighted_energy": [], "energy": [], "average": []}
    pending = {}
    for m in sorted(prices):
        f = prices[m]
        n = f.get("days") or 0
        first = date.fromisoformat(f["first_day"])
        have = [i for i in range(n) if f["avg5"][i] is not None
                and not (newest and (first + timedelta(days=i)).isoformat() > newest)]  # after the newest complete day: left out
        if not have:
            continue
        w = [i for i in have if f["weighted"][i] is not None and f["energy"][i]]
        we = sum(cents(f["weighted"][i]) * tenths(f["energy"][i]) for i in w)
        e10 = sum(tenths(f["energy"][i]) for i in w)
        a100 = sum(cents(f["avg5"][i]) for i in have)
        counted = [i for i in have if (f.get("below_0") or [None] * n)[i] is not None]
        out["months"].append(m)
        out["days"].append(len(have))
        out["weighted"].append(js_round(we / e10 / 100, 2) if e10 else None)
        out["energy"].append(js_round(e10 / 10, 1) if e10 else None)
        out["average"].append(js_round(a100 / len(have) / 100, 2))
        exact["weighted_energy"].append(we)
        exact["energy"].append(e10)
        exact["average"].append(a100)
        out["highest"].append(max(f["max5"][i] for i in have))
        out["lowest"].append(min(f["min5"][i] for i in have))
        out["below_0"].append(sum(f["below_0"][i] for i in counted) if counted else None)
        out["at_or_below_0"].append(sum(f["at_or_below_0"][i] for i in counted) if counted and f.get("at_or_below_0") else None)
        out["counted_days"].append(len(counted))
        late = [i for i in have if i not in set(w)]
        if late:
            pending[m] = [(first + timedelta(days=i)).isoformat() for i in late]
    out["pending"] = pending
    out["exact"] = exact
    return out


def js_round(v: float, places: int) -> float:
    """Rounding as the MCP server rounds (JavaScript's Math.round: halves up), so the two never differ by a cent."""
    import math
    k = 10 ** places
    return math.floor(v * k + 0.5) / k


MONTHLY_FIELDS = ("months", "days", "weighted", "energy", "average", "highest", "lowest", "below_0", "at_or_below_0",
                  "counted_days", "pending", "exact")


def monthly_doc(region_id: str, prices: dict[str, dict], newest: str | None, built_at: str, year: int) -> dict:
    return {"region": region_id, "time": build.TIME_NOTE, "newest_complete_day": newest,
            "units": "$/MWh for prices, MWh for energy, counts of 5-minute intervals; exact: cents and tenths of a MWh",
            **monthly(prices, newest), "method": MONTHLY_METHOD, "source": SOURCE, "credit": build.credit(year),
            "licence": LICENCE, "built_at": built_at}


def write_monthly(site_bucket, newest: str | None, now: datetime | None = None) -> dict:
    """Each region's monthly/<region>.json, from every price file on hand. Every build calls this after it writes price
    files (any day changed: a correction, AEMO's late figures, a pending day filling in), so a long period always adds
    up to the days it covers. A file is rewritten only when its figures changed. If anything fails, the monthly files are
    removed (the MCP server then answers long periods from the price files: slower, never different) and the error
    is raised for the build to report."""
    now = now or datetime.now(timezone.utc)
    rec = {"written": 0, "unchanged": 0, "regions": 0}
    pool = ThreadPoolExecutor(16)
    try:
        keys = sorted(k for k in site_bucket.list("price/") if build.SITE_KEYS.match(k))
        for region_id, short in build.REGIONS.items():
            pk = [k for k in keys if k.startswith(f"price/{short}/")]
            prices = {k.split("/")[2][:-5]: p for k, p in zip(pk, pool.map(lambda k: ask.get_json(site_bucket, k), pk)) if p}
            if len(prices) != len(pk):
                raise RuntimeError(f"{short}: {len(pk) - len(prices)} price file(s) could not be read")
            if not prices:
                continue
            rec["regions"] += 1
            key = f"monthly/{short}.json"
            old = ask.get_json(site_bucket, key)
            doc = monthly_doc(region_id, prices, newest, now.isoformat(timespec="seconds"), now.year)
            if old and all(old.get(k) == doc.get(k) for k in (*MONTHLY_FIELDS, "newest_complete_day", "method")):
                rec["unchanged"] += 1
                continue
            site_bucket.put_bytes(key, (json.dumps(doc, separators=(",", ":")) + "\n").encode())
            rec["written"] += 1
    except Exception:
        stale = [k for k in site_bucket.list("monthly/")]
        if stale:
            site_bucket.delete(stale)
        raise
    finally:
        pool.shutdown()
    return rec


def years_for(months: list[str]) -> list[int]:
    return sorted({int(m[:4]) for m in months})


def replace_days(old: dict | None, new: dict, days: set[str]) -> dict:
    """A year's file with `days` replaced: every list that runs along `dates` loses those days and takes them from `new`
    (the same shape, for those days alone), in date order; everything else comes from `new`."""
    if not old:
        return new
    if ROOF_FIRST in new:   # its own list of days, not one that runs along dates
        firsts = sorted({d for d in old.get(ROOF_FIRST) or [] if d not in days} | set(new[ROOF_FIRST]))
        return {**replace_days({k: v for k, v in old.items() if k != ROOF_FIRST}, {k: v for k, v in new.items() if k != ROOF_FIRST}, days), ROOF_FIRST: firsts}
    keep = [i for i, d in enumerate(old["dates"]) if d not in days]
    rows = sorted([(old["dates"][i], 0, i) for i in keep] + [(d, 1, i) for i, d in enumerate(new["dates"])])

    def merge(a, b):
        if isinstance(b, dict):
            return {k: merge(a.get(k) if isinstance(a, dict) else None, v) for k, v in b.items()}
        if isinstance(b, list) and len(b) == len(new["dates"]) and isinstance(a, list) and len(a) == len(old["dates"]):
            return [(b if which else a)[i] for _, which, i in rows]
        return b
    along = {k for k, v in new.items() if isinstance(v, dict) and k in ("mwh", "revenue", "energy_mwh")} | {
        k for k, v in new.items() if isinstance(v, list) and k != "caps"}
    return {k: merge(old.get(k), v) if k in along else v for k, v in new.items()}


def update_days(read_bucket, site_bucket, store_dir: str, days: list[str], now: datetime | None = None) -> dict:
    """The yearly files with only the days given rebuilt (run() rebuilds every day of a year), from the day, price and link
    files just written. The same files as run() gives: tests/test_display_one_day.py. The price columns are refreshed for the
    whole month, as a price file is rewritten whole; what the day before's last interval earned is redone too, since it ends
    at this day's first reading."""
    import duckdb

    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    root = os.path.abspath(store_dir)
    caps = ask.price_caps(duckdb.connect(), root) if ask.standing(read_bucket, root, ask.THRESHOLDS) else []
    read = lambda k: ask.get_json(site_bucket, k)  # noqa: E731
    step = lambda d, n: (date.fromisoformat(d) + timedelta(days=n)).isoformat()  # noqa: E731
    foot = {"credit": build.credit(now.year), "licence": LICENCE, "built_at": built_at}
    rec = {"files": 0}

    def put(key: str, doc: dict) -> None:
        site_bucket.put_bytes(key, (json.dumps(doc, separators=(",", ":")) + "\n").encode())
        rec["files"] += 1

    def region(item) -> None:
        region_id, short = item
        for y in sorted({d[:4] for d in days} | {step(d, -1)[:4] for d in days}):
            mine = [d for d in days if d[:4] == y]
            files = {d: f for d in mine if (f := read(f"day/{short}/{d}.json"))}
            head = {"region": region_id, "year": int(y), "time": build.TIME_NOTE}
            if mine:
                prices = {m: p for m in sorted({d[:7] for d in mine}) if (p := read(f"price/{short}/{m}.json"))}
                key = f"summary/{short}/{y}.json"
                old, new = read(key), region_year(files, prices, caps)
                if old:   # the other days of the month: prices again, everything else as it was
                    at = {d: i for i, d in enumerate(old["dates"])}
                    for i, d in enumerate(new["dates"]):
                        if d in mine or d not in at:
                            continue
                        for c in DAY_COLS:
                            if c not in ("below_0", "at_or_below_0") or new[c][i] is None:
                                new[c][i] = old[c][at[d]]
                        for k in MWH_KEYS:
                            new["mwh"][k][i] = old["mwh"][k][at[d]]
                        if d in (old.get(ROOF_FIRST) or []):
                            new[ROOF_FIRST].append(d)
                        elif new["mwh"]["rooftop"][i] is None and d >= build.ROOFTOP_FROM and (f := read(f"day/{short}/{d}.json")):
                            got = day_figures(f, caps)   # its estimate has come since
                            new["mwh"]["rooftop"][i] = got["mwh.rooftop"]
                            new[ROOF_FIRST] += [d] if got["_roof_first"] else []
                    new[ROOF_FIRST].sort()
                put(key, {**head, "caps": [[c.date().isoformat(), v] for c, v in caps],
                          "units": "$/MWh for prices, MW for demand, MWh for energy, counts of 5-minute intervals",
                          **replace_days(old, new, set(new["dates"])), "method": METHOD, "source": SOURCE, **foot})
                key = f"summary/spikes/{short}/{y}.json"
                put(key, {**head, "level": HIGH, "units": "$/MWh; an interval is its index in the day, 0 for the 5 minutes ending 00:05",
                          **replace_days(read(key), spike_days(files), set(mine)), "method": SPIKE_METHOD, "source": SOURCE, **foot})
            again = sorted({d for x in days for d in (step(x, -1), x) if d[:4] == y})
            around = {d: f for d in sorted({n for x in again for n in (x, step(x, 1))}) if (f := files.get(d) or read(f"day/{short}/{d}.json"))}
            if any(d in around for d in again):
                rev = revenue_days({d: f for d, f in around.items() if d[:4] == y}, around.get(f"{int(y) + 1}-01-01"))
                pick = [i for i, d in enumerate(rev["dates"]) if d in again]
                rev = {k: {g: [v[i] for i in pick] for g, v in x.items()} if isinstance(x, dict) else [x[i] for i in pick] for k, x in rev.items()}
                key = f"summary/revenue/{short}/{y}.json"
                put(key, {**head, "units": "$ for revenue and what charging paid; MWh for energy", **replace_days(read(key), rev, set(again)),
                          "method": REVENUE_METHOD, "source": SOURCE, **foot})

    def link(lk: str) -> None:
        for y in sorted({d[:4] for d in days}):
            files = {d: f for d in days if d[:4] == y and (f := read(f"link/{lk}/{d}.json")) and f.get("flow")}
            if files:
                key = f"summary/link/{lk}/{y}.json"
                put(key, {"link": lk, "year": int(y), "time": build.TIME_NOTE, "units": "counts of 5-minute intervals, MWh and MW",
                          **replace_days(read(key), link_year(files), set(files)), "method": LINK_METHOD, "source": LINK_SOURCE, **foot})

    with ThreadPoolExecutor(12) as pool:
        list(pool.map(region, build.REGIONS.items()))
        list(pool.map(link, sorted((read("index.json") or {}).get("links") or {})))
    return rec


def run(read_bucket, site_bucket, store_dir: str, out_dir: str | None = None, years: list[int] | None = None,
        now: datetime | None = None) -> dict:
    import duckdb

    now = now or datetime.now(timezone.utc)
    built_at = now.isoformat(timespec="seconds")
    root = os.path.abspath(store_dir)
    caps = ask.price_caps(duckdb.connect(), root) if ask.standing(read_bucket, root, ask.THRESHOLDS) else []
    listing = site_bucket.list("")
    day_keys = sorted(k for k in listing if k.startswith("day/") and build.SITE_KEYS.match(k))
    price_keys = sorted(k for k in listing if k.startswith("price/") and build.SITE_KEYS.match(k))
    link_listed = [k for k in listing if k.startswith("link/") and build.SITE_KEYS.match(k)]
    on_hand = sorted({int(k.split("/")[2][:4]) for k in day_keys + price_keys + link_listed})
    todo = [y for y in on_hand if years is None or y in years]
    rec = {"built_at": built_at, "years": todo, "files": 0, "bytes_written": 0, "caps": len(caps)}
    pool = ThreadPoolExecutor(32)
    for region_id, short in build.REGIONS.items():
        for y in todo:
            dk = [k for k in day_keys if k.startswith(f"day/{short}/{y}-")]
            pk = [k for k in price_keys if k.startswith(f"price/{short}/{y}-")]
            days = {k.split("/")[2][:-5]: d for k, d in zip(dk, pool.map(lambda k: ask.get_json(site_bucket, k), dk)) if d}
            prices = {k.split("/")[2][:-5]: p for k, p in zip(pk, pool.map(lambda k: ask.get_json(site_bucket, k), pk)) if p}
            if not days and not prices:
                continue
            body = region_year(days, prices, caps)
            doc = {"region": region_id, "year": y, "time": build.TIME_NOTE,
                   "caps": [[c.date().isoformat(), v] for c, v in caps],
                   "units": "$/MWh for prices, MW for demand, MWh for energy, counts of 5-minute intervals",
                   **body, "method": METHOD, "source": SOURCE, "credit": build.credit(now.year), "licence": LICENCE, "built_at": built_at}
            blob = (json.dumps(doc, separators=(",", ":")) + "\n").encode()
            site_bucket.put_bytes(f"summary/{short}/{y}.json", blob)
            rec["files"] += 1
            rec["bytes_written"] += len(blob)
            sdoc = {"region": region_id, "year": y, "time": build.TIME_NOTE, "level": HIGH,
                    "units": "$/MWh; an interval is its index in the day, 0 for the 5 minutes ending 00:05",
                    **spike_days(days), "method": SPIKE_METHOD, "source": SOURCE, "credit": build.credit(now.year),
                    "licence": LICENCE, "built_at": built_at}
            blob = (json.dumps(sdoc, separators=(",", ":")) + "\n").encode()
            site_bucket.put_bytes(f"summary/spikes/{short}/{y}.json", blob)
            rec["files"] += 1
            rec["spike_files"] = rec.get("spike_files", 0) + 1
            rec["bytes_written"] += len(blob)
            if days:
                vdoc = {"region": region_id, "year": y, "time": build.TIME_NOTE, "units": "$ for revenue and what charging paid; MWh for energy",
                        **revenue_days(days, ask.get_json(site_bucket, f"day/{short}/{y + 1}-01-01.json")
                                       if f"day/{short}/{y + 1}-01-01.json" in listing else None), "method": REVENUE_METHOD, "source": SOURCE, "credit": build.credit(now.year),
                        "licence": LICENCE, "built_at": built_at}
                blob = (json.dumps(vdoc, separators=(",", ":")) + "\n").encode()
                site_bucket.put_bytes(f"summary/revenue/{short}/{y}.json", blob)
                rec["files"] += 1
                rec["revenue_files"] = rec.get("revenue_files", 0) + 1
                rec["bytes_written"] += len(blob)
        print(f"  {short}: {len(todo)} years", flush=True)
    # Each interconnector's year, from its link files.
    link_keys = sorted(k for k in listing if k.startswith("link/") and build.SITE_KEYS.match(k))
    rec["link_files"] = 0
    for lk in sorted({k.split("/")[1] for k in link_keys}):
        for y in todo:
            ks = [k for k in link_keys if k.startswith(f"link/{lk}/{y}-")]
            days = {k.split("/")[2][:-5]: d for k, d in zip(ks, pool.map(lambda k: ask.get_json(site_bucket, k), ks)) if d and d.get("flow")}
            if not days:
                continue
            doc = {"link": lk, "year": y, "time": build.TIME_NOTE, "units": "counts of 5-minute intervals, MWh and MW",
                   **link_year(days), "method": LINK_METHOD, "source": LINK_SOURCE, "credit": build.credit(now.year), "licence": LICENCE,
                   "built_at": built_at}
            blob = (json.dumps(doc, separators=(",", ":")) + "\n").encode()
            site_bucket.put_bytes(f"summary/link/{lk}/{y}.json", blob)
            rec["files"] += 1
            rec["link_files"] += 1
            rec["bytes_written"] += len(blob)
        print(f"  {lk}: {len(todo)} years", flush=True)
    pool.shutdown()
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "summary-record.json"), "w") as fh:
            json.dump(rec, fh, indent=1)
    return rec
