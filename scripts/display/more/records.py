"""Highs and lows for each state and the whole NEM, when each was set and the one before it, for the MCP server's records tool.

  records/<region>.json   the state's records; records/nsw.json also holds the whole NEM's (the five states added up)

Two kinds. A day's figures (energy by fuel, the average price, the renewable share, power brought in) come from the data
site's yearly files, read afresh each time, so a corrected day counts at once. Figures for one 5-minute interval (demand, the
most output from each fuel) come from its day files: `build` reads every one, about 30,000, and keeps each time a record was
broken; after that the last 45 days are read again and folded in. A day still on AEMO's next-morning report, which leaves out
some smaller generators, doesn't count for output until AEMO's full records are in.

    run(ctx): build     from every day file
    daily(ctx)          the yearly files, and the last 45 days' day files
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from .. import build

PREFIX = ("records/",)
REGIONS = tuple(build.REGIONS.values())
FIRST_YEAR, FIRST_DAY = 2009, "2010-11-01"   # the first yearly file (prices from July 2009), and the first day file
PER_DAY = 288
AGAIN = 45        # days read again each morning: AEMO's records for a day can change for some weeks
FUELS = ("wind", "solar", "battery", "hydro", "gas")          # the most of each, in a day and in 5 minutes
MADE = ("coal", "gas", "hydro", "wind", "solar", "other", "rooftop")   # all generation: batteries only give back what they took
RENEWABLE = ("hydro", "wind", "solar", "rooftop")
SOURCE = "The data site's yearly files (/data/summary/<region>/<year>.json) and day files (/data/day/<region>/<day>.json), from AEMO NEMWEB"
METHOD = ("Each record is the highest or lowest figure in the data site's files, over the days counted (since, to). A day's energy counts only "
          "where AEMO's records have all 288 of its 5-minute intervals. Renewable share: hydro, wind farms, solar farms and rooftop solar over all "
          "generation, rooftop solar included; batteries are left out. The NEM's figures are the five states' added up, for demand and output in "
          "one interval, interval by interval.")

# A day's figures. key: (1 for the highest or -1 for the lowest, what to take from a row of the yearly files). Output counts whole days only.
whole = lambda r, k: r[k] if r["output_intervals"] == PER_DAY else None  # noqa: E731


def renewable(r) -> float | None:
    got = [whole(r, k) for k in MADE]
    return None if any(v is None for v in got) or not sum(got) else round(100 * sum(r[k] for k in RENEWABLE) / sum(got), 1)


DAY = {
    "price_day_highest": (1, lambda r: r["price_weighted"]), "price_day_lowest": (-1, lambda r: r["price_weighted"]),
    "price_highest": (1, lambda r: r["price_high"]), "price_lowest": (-1, lambda r: r["price_low"]),
    "below_0_most": (1, lambda r: r["below_0"]),
    **{f"{f}_day": (1, lambda r, f=f: whole(r, f)) for f in ("wind", "solar", "rooftop", "battery", "hydro", "gas")},
    **{f"{f}_day_least": (-1, lambda r, f=f: whole(r, f)) for f in ("coal", "gas")},
    "renewable_share_day": (1, renewable),
    "imports_day": (1, lambda r: r["net_imports"]), "exports_day": (-1, lambda r: r["net_imports"]),
}
NEM_DAY = ("wind_day", "solar_day", "rooftop_day", "battery_day", "hydro_day", "gas_day", "coal_day_least", "gas_day_least", "renewable_share_day")
INTERVAL = {"demand_highest": 1, "demand_lowest": -1, **{f"{f}_interval": 1 for f in FUELS}, "rooftop_half_hour": 1}


def days_after(d: str, n: int) -> str:
    return (date.fromisoformat(d) + timedelta(days=n)).isoformat()


def fold(steps: list, sign: int, day: str, value, at: str | None = None) -> None:
    """steps: each time the record was broken, [value, day, time], oldest first."""
    if value is not None and (not steps or sign * value > sign * steps[-1][0]):
        steps.append([value, day, at])


def told(steps: list, since: str, to: str, years: list[str]) -> dict:
    """A record as the file gives it: the newest step, the one before, and the days it was broken on in each year (the first
    day counted breaks nothing)."""
    one = lambda s: {"value": s[0], "date": s[1], **({"time": s[2]} if s[2] else {})}  # noqa: E731
    return {**one(steps[-1]), "since": since, "to": to, "previous": one(steps[-2]) if len(steps) > 1 else None,
            "broken": {y: sum(1 for s in steps[1:] if s[1][:4] == y) for y in years}}


# ---- a day's figures, from the yearly files ----

def yearly(ctx, pool, newest: str) -> dict[str, dict[str, dict]]:
    """{region: {day: row}} from every yearly file, to the newest whole day."""
    last_year = int(newest[:4])
    keys = [(r, y) for r in REGIONS for y in range(FIRST_YEAR, last_year + 1)]
    out: dict[str, dict[str, dict]] = {r: {} for r in REGIONS}
    for (r, y), doc in zip(keys, pool.map(lambda k: ctx.site.get(f"summary/{k[0]}/{k[1]}.json"), keys)):
        if not doc:
            if y < last_year:   # a new year's file comes with its first whole day
                raise SystemExit(f"no summary/{r}/{y}.json")
            continue
        for i, d in ((i, d) for i, d in enumerate(doc["dates"]) if d <= newest):
            out[r][d] = {**{k: doc[k][i] for k in ("price_weighted", "price_high", "price_low", "below_0", "output_intervals")}, **{k: v[i] for k, v in doc["mwh"].items()}}
    return out


def together(rows: dict[str, dict[str, dict]]) -> dict[str, dict]:
    """The five states' days added up, where all five have the figure."""
    out = {}
    for d in rows[REGIONS[0]]:
        five = [rows[r].get(d) for r in REGIONS]
        if all(five):
            out[d] = {"output_intervals": min(x["output_intervals"] or 0 for x in five),
                      **{k: None if any(x[k] is None for x in five) else sum(x[k] for x in five) for k in MADE + ("battery",)}}
    return out


def day_records(rows: dict[str, dict], keys, early: set[str], years: list[str]) -> dict[str, dict]:
    out, order = {}, sorted(rows)
    for key in keys:
        sign, take = DAY[key]
        output = not key.startswith(("price", "below", "imports", "exports"))
        got = [(d, v) for d in order if not (output and d in early) for v in (take(rows[d]),) if v is not None]
        if not got or (output and max(v for _, v in got) <= 0):
            continue   # a state without the fuel
        if key.endswith("_least") and not any(v for _, v in got[-365:]):
            continue   # none left (South Australia's coal): the lowest is no record
        steps: list = []
        for d, v in got:
            fold(steps, sign, d, v)
        r = out[key] = told(steps, got[0][0], got[-1][0], years)
        same = sum(1 for _, v in got if v == r["value"])
        if same > 1:
            r["days_at_it"] = same
    return out


# ---- one interval's figures, from the day files ----

def ending(i: int, minutes: int = 5) -> str:
    t = (i + 1) * minutes
    return "24:00" if t >= 1440 else f"{t // 60:02d}:{t % 60:02d}"


def early(doc: dict) -> bool:
    """A day whose output is still from AEMO's next-morning report alone."""
    return bool(doc.get("provisional")) and doc.get("provisional_note") != build.WHOLE_UNITS_NOTE


def series(doc: dict) -> dict[str, list]:
    """A day file's lists: demand, and output unless it is early."""
    out = {"demand": doc["demand"]}
    if not early(doc):
        out.update({f: doc["output"][f] for f in FUELS})
        out["rooftop"] = (doc.get("rooftop_solar") or {}).get("mw")
    return out


def best(values: list | None, sign: int):
    """(the highest or lowest value, its place), or (None, None)."""
    got = [(sign * v, -i) for i, v in enumerate(values or []) if v is not None]
    return (sign * max(got)[0], -max(got)[1]) if got else (None, None)


def add_day(steps: dict[str, list], day: str, lists: dict[str, list | None], last: dict[str, str]) -> None:
    for key, sign in INTERVAL.items():
        name = key.split("_")[0]
        v, i = best(lists.get(name), sign)
        if v is not None:
            fold(steps.setdefault(key, []), sign, day, v, ending(i, 30 if name == "rooftop" else 5))
            last[key] = day


def five_together(docs: list[dict]) -> dict[str, list | None]:
    """The five states' lists added up, interval by interval, where all five have the figure."""
    lists, out = [series(d) for d in docs], {}
    for name in ("demand", "rooftop", *FUELS):
        got = [x.get(name) for x in lists]
        out[name] = None if any(g is None for g in got) else [None if any(v is None for v in at) else round(sum(at), 1) for at in zip(*got)]
    return out


def interval_steps(ctx, pool, first: str, last: str, steps: dict[str, dict[str, list]]) -> tuple[set[str], dict, int]:
    """Folds the days from first to last into steps ({region or "nem": {key: steps}}); gives the early days, each one's last day
    counted, and how many files were read."""
    first_figures, counted, read, d = set(), {n: {} for n in steps}, 0, first
    while d <= last:
        days = [x for x in (days_after(d, k) for k in range(30)) if x <= last]
        keys = [(x, r) for x in days for r in REGIONS]
        docs = dict(zip(keys, pool.map(lambda k: ctx.site.get(f"day/{k[1]}/{k[0]}.json"), keys)))
        for x in days:
            have = {r: docs[(x, r)] for r in REGIONS if docs[(x, r)]}
            read += len(have)
            for r, doc in have.items():
                if early(doc):
                    first_figures.add(x)
                add_day(steps[r], x, series(doc), counted[r])
            if len(have) == len(REGIONS):
                add_day(steps["nem"], x, five_together(list(have.values())), counted["nem"])
        d = days_after(d, 30)
    return first_figures, counted, read


def when(ctx, r: str, day: str, value: float) -> str | None:
    """The first interval of the day with this price."""
    doc = ctx.site.get(f"day/{r}/{day}.json")
    prices = doc["price"] if doc else None
    if prices is None:   # before November 2010
        doc = ctx.site.get(f"bids/price/{r}/{day[:7]}.json") or {}
        at = (date.fromisoformat(day) - date.fromisoformat(doc.get("first_day", day))).days * PER_DAY
        prices = (doc.get("price") or [])[at:at + PER_DAY]
    return next((ending(i) for i, p in enumerate(prices) if p is not None and abs(p - value) < 0.006), None)


def make(ctx, full: bool, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    status = ctx.site.get("status.json")
    newest = status["latest_day"]
    years = [str(int(newest[:4]) - k) for k in (2, 1, 0)]
    was = {r: ctx.site.get(f"records/{r}.json") for r in REGIONS}
    if not full and not all(was.values()):
        print("  no records yet: reading every day file", flush=True)
        full = True
    names = (*REGIONS, "nem")
    if full:
        steps: dict[str, dict[str, list]] = {n: {} for n in names}
        start = FIRST_DAY
    else:
        keep = days_after(min(newest, was[REGIONS[0]]["to"]), -AGAIN)
        kept = lambda st: {k: [s for s in v if s[1] <= keep] for k, v in st.items()}  # noqa: E731
        steps = {**{r: kept(was[r]["steps"]) for r in REGIONS}, "nem": kept(was[REGIONS[0]]["nem_steps"])}
        start = days_after(keep, 1)
    foot = {"source": SOURCE, "method": METHOD, "credit": build.credit(now.year), "licence": "Calculations: CC BY 4.0", "built_at": now.isoformat(timespec="seconds")}
    with ThreadPoolExecutor(10) as pool:
        rows = yearly(ctx, pool, newest)
        first_figures, counted, read = interval_steps(ctx, pool, start, newest, steps)
    records = {}
    for n in names:
        found = day_records(together(rows) if n == "nem" else rows[n], NEM_DAY if n == "nem" else DAY, first_figures, years)
        for key in ("price_highest", "price_lowest"):
            for one in (found[key], found[key]["previous"]) if n != "nem" and key in found else ():
                at = one and when(ctx, n, one["date"], one["value"])
                if at:
                    one["time"] = at
        for key, st in steps[n].items():
            if st and (key.startswith("demand") or st[-1][0] > 0):
                found[key] = told(st, st[0][1], counted[n].get(key, start), years)
        records[n] = found
    for r in REGIONS:
        ctx.site.put(f"records/{r}.json", {"region": r, "time": build.TIME_NOTE, "to": newest, "years": years, "records": records[r],
                                           **({"nem": records["nem"], "nem_steps": steps["nem"]} if r == REGIONS[0] else {}), "steps": steps[r], **foot})
    return f"{sum(len(v) for v in records.values())} records to {newest}{f"; not output on {len(first_figures)} early days" if first_figures else ""}, {read} day files read"


def run(ctx) -> str:
    if ctx.args != ["build"]:
        raise SystemExit("words: build")
    return make(ctx, True)


def daily(ctx) -> str:
    return make(ctx, False)
