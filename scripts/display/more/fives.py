"""A year of 5-minute figures in one file, for the MCP server's interval_stats: averages, totals and counts over any hours, days
or months need every interval, and the day files are far too many to read for that.

  fives/<region>/<series>/<year>.json   a figure each 5 minutes from 00:05 on 1 January (rooftop solar each half hour); region is
                                        nsw, qld, sa, tas, vic, or nem for the five together
  fives/link/<interconnector>/<year>.json   flow, and whether it was at its limit: 1 towards `to`, -1 towards `from`, 2 or -2 where a
                                        limit sat on the far side of zero, so power had to flow that way, and 0 otherwise
  fives/unit/<unit>/<month>.json        a unit's measured output, each 5 minutes of a month

Everything comes from the site's own day files (day/, link/, units/output/) and its months of emissions and curtailment, so the
figures are the ones the other tools give. A missing figure is null, never zero.

    run(ctx): build grid [from] [to]      years (YYYY), from 2010
              build units [from] [to]     months (YYYY-MM), from 2010-11
    daily(ctx)                            this year's newest days, and this month's units
"""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from .. import build

PREFIX = ("fives/",)
STATES = ("nsw", "qld", "sa", "tas", "vic")
FUELS = ("coal", "gas", "hydro", "wind", "solar", "battery", "other")
DAY = ("price", "demand", "net_imports", "charging") + FUELS + ("rooftop", "generation")
MONTHLY = ("emissions", "sent_out", "wind_curtailed", "solar_curtailed")
PER_DAY, HALVES = 288, 48
FIRST_DAY = "2010-11-01"
ROOFTOP_FROM = "2016-08-05"   # AEMO's rooftop solar estimates begin; before then generation leaves it out
AGAIN = 6      # the newest days are read again each morning, as AEMO's final figures replace its first ones
UNITS = {"price": "$/MWh", "emissions": "tonnes of CO2-e an hour"}
METHOD = ("The figures of the site's day files, put end to end. generation is every fuel's output added up, batteries selling and rooftop "
          "solar included (each half hour's estimate stands for its six intervals; before 5 August 2016 there is none, and it is left out); it is null where any of them is missing. For the "
          "whole NEM, prices are the five states' weighted by their demand, and everything else is their sum.")


def spread(halves) -> list:
    """A day's half hours as 288 5-minute figures."""
    return [v for v in halves for _ in range(6)]


def fit(v, n: int) -> list:
    v = list(v or [])[:n]
    return v + [None] * (n - len(v))


def day_series(doc: dict | None, day: str = ROOFTOP_FROM) -> dict[str, list]:
    """A day file's series, each 288 long (rooftop: 48)."""
    if not doc:
        return {}
    out = {k: fit(doc.get(k), PER_DAY) for k in ("price", "demand", "net_imports", "charging")}
    out.update({f: fit((doc.get("output") or {}).get(f), PER_DAY) for f in FUELS})
    if any(x is not None for f in FUELS for x in out[f]):   # a fuel the state has none of is written as null all day: here it's nought
        seen = [any(out[f][i] is not None for f in FUELS) for i in range(PER_DAY)]
        for k in FUELS + ("charging",):
            if all(x is None for x in out[k]):
                out[k] = [0 if x else None for x in seen]
    roof = doc.get("rooftop_solar") or {}
    out["rooftop"] = fit(roof.get("mw"), HALVES)
    fine = spread(out["rooftop"])
    parts = [out[f] for f in FUELS]
    out["generation"] = [None if (r is None and day >= ROOFTOP_FROM) or any(p[i] is None for p in parts) else round(sum(p[i] for p in parts) + (r or 0), 1) for i, r in enumerate(fine)]
    return out


def whole(states: dict[str, dict[str, list]]) -> dict[str, list]:
    """The NEM's series for a day, from the five states'."""
    if any(not states.get(s) for s in STATES):
        return {}
    out = {}
    for k in DAY:
        if k == "net_imports":
            continue
        rows = list(zip(*(states[s][k] for s in STATES)))
        if k == "price":
            dem = list(zip(*(states[s]["demand"] for s in STATES)))
            out[k] = [None if any(x is None for x in p + d) or sum(d) <= 0 else round(sum(a * b for a, b in zip(p, d)) / sum(d), 2) for p, d in zip(rows, dem)]
        else:
            out[k] = [None if any(x is None for x in r) else round(sum(r), 1) for r in rows]
    return out


def flow_day(doc: dict | None) -> dict[str, list]:
    if not doc:
        return {}
    flow, most, least = (fit(doc.get(k), PER_DAY) for k in ("flow", "export_limit", "import_limit"))

    def held(f, e, m):   # counted as summary/link's at_limit_to, at_limit_from, held_from and held_to
        if f is None:
            return None
        if f and e is not None and f >= e - 1:
            return 1 if e >= 0 else -2
        if f and m is not None and f <= m + 1:
            return -1 if m <= 0 else 2
        return 0
    return {"flow": flow, "at_limit": [held(*x) for x in zip(flow, most, least)]}


def year_days(y: int, today: date) -> list[str]:
    first, last = max(date(y, 1, 1), date.fromisoformat(FIRST_DAY)), min(date(y, 12, 31), today - timedelta(days=1))
    return [(first + timedelta(days=i)).isoformat() for i in range((last - first).days + 1)]


def at_day(d: str) -> int:
    return (date.fromisoformat(d) - date(int(d[:4]), 1, 1)).days


def lay(old: dict | None, field: str, per: int, got: dict[str, list]) -> list:
    """The year so far with these days laid over it, no longer than its newest day with a figure."""
    v = list((old or {}).get(field) or [])
    for d, x in sorted(got.items()):
        i = at_day(d) * per
        v += [None] * (i + per - len(v))
        if x:
            v[i:i + per] = x
    n = len(v)
    while n and all(x is None for x in v[n - per:n]):
        n -= per
    return v[:n]


def foot(now: datetime) -> dict:
    return {"time": build.TIME_NOTE, "source": build.SOURCE, "method": METHOD, "credit": build.credit(now.year), "licence": "Calculations: CC BY 4.0", "built_at": now.isoformat(timespec="seconds")}


def links(ctx) -> list[str]:
    return sorted((ctx.site.get("index.json") or {}).get("links") or {})


def month_rows(ctx, y: int, today: date) -> dict[str, dict[str, dict[str, list]]]:
    """{region: {series: {day: 288 figures}}} from the months of emissions and curtailment."""
    out: dict = {s: {k: {} for k in MONTHLY} for s in STATES}
    months = sorted({d[:7] for d in year_days(y, today)})

    def one(job):
        s, m = job
        return s, m, ctx.site.get(f"emissions/{s}/{m}.json"), ctx.site.get(f"curtailed/{s}/{m}.json")
    with ThreadPoolExecutor(12) as pool:
        for s, m, e, c in pool.map(one, [(s, m) for s in STATES for m in months]):
            have = {}
            if e:
                parts = [e[k] for k in ("coal", "gas", "other") if e.get(k)]
                have["sent_out"] = e.get("sent_out_mw") or []
                have["emissions"] = [None if any(x is None for x in r) else round(sum(r), 1) for r in zip(*parts)] if parts else []
            if c:
                have.update({k: c.get(k) or [] for k in ("wind_curtailed", "solar_curtailed")})
            for k, v in have.items():
                for i in range(0, len(v) - PER_DAY + 1, PER_DAY):
                    out[s][k][f"{m}-{i // PER_DAY + 1:02d}"] = v[i:i + PER_DAY]
    return out


def grid(ctx, y: int, days: list[str], now: datetime, whole_year: bool) -> int:
    """Writes the year's files, or lays these days over what they hold."""
    today = build.market_today(now)
    names = links(ctx)
    got: dict = {s: {k: {} for k in DAY} for s in STATES + ("nem",)}
    flows: dict = {n: {"flow": {}, "at_limit": {}} for n in names}

    def one(d):
        docs = {s: day_series(ctx.site.get(f"day/{s}/{d}.json"), d) for s in STATES}
        return d, {**docs, "nem": whole(docs)}, {n: flow_day(ctx.site.get(f"link/{n}/{d}.json")) for n in names}
    with ThreadPoolExecutor(12) as pool:
        for d, regions, lk in pool.map(one, days):
            for s, series in regions.items():
                for k, v in series.items():
                    got[s][k][d] = v
            for n, series in lk.items():
                for k, v in series.items():
                    flows[n][k][d] = v
    more = month_rows(ctx, y, today)
    for s in STATES:
        got[s].update(more[s])
    got["nem"].update({k: {d: [None if any(x is None for x in r) else round(sum(r), 1) for r in zip(*(more[s][k][d] for s in STATES if d in more[s][k]))]
                           for d in more["nsw"][k] if k in ("wind_curtailed", "solar_curtailed") or all(d in more[s][k] for s in STATES)} for k in MONTHLY})
    end = foot(now)
    jobs = [(f"fives/{s}/{k}/{y}.json", k, HALVES if k == "rooftop" else PER_DAY, v) for s in got for k, v in got[s].items() if v]

    def put(job):
        key, k, per, v = job
        values = lay(None if whole_year else ctx.site.get(key), "values", per, v)
        if any(x is not None for x in values):
            ctx.site.put(key, {"region": key.split("/")[1], "series": k, "year": y, "first_day": f"{y}-01-01", "days": len(values) // per, "a_day": per,
                               "units": UNITS.get(k, "MW"), "values": values, **end})

    def put_link(n):
        if not flows[n]["flow"]:
            return
        key = f"fives/link/{n}/{y}.json"
        old, doc = (None if whole_year else ctx.site.get(key)), (ctx.site.get(f"link/{n}/{max(flows[n]['flow'])}.json") or {})
        flow = lay(old, "flow", PER_DAY, flows[n]["flow"])
        ctx.site.put(key, {"link": n, "from": build.REGIONS.get(doc.get("from"), doc.get("from")), "to": build.REGIONS.get(doc.get("to"), doc.get("to")), "year": y, "first_day": f"{y}-01-01",
                           "days": len(flow) // PER_DAY, "a_day": PER_DAY, "units": "MW, above zero from the first region to the second", "flow": flow,
                           "at_limit": lay(old, "at_limit", PER_DAY, flows[n]["at_limit"]), **end})
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(put, jobs))
        list(pool.map(put_link, names))
    return len(days)


def slug(unit: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", unit.lower()).strip("-")


def units(ctx, m: str, now: datetime) -> int:
    """Every unit's file for a month."""
    today = build.market_today(now)
    days = [d for d in year_days(int(m[:4]), today) if d.startswith(m)]
    got: dict[str, dict] = {}

    def one(job):
        s, d = job
        return s, d, ctx.site.get(f"units/output/{s}/{d}.json")
    with ThreadPoolExecutor(12) as pool:
        for s, d, doc in pool.map(one, [(s, d) for d in days for s in STATES]):
            for u, v in ((doc or {}).get("units") or {}).items():
                g = got.setdefault(u, {"region": s, "about": {}, "values": [None] * (len(days) * PER_DAY)})
                i = (int(d[8:]) - int(days[0][8:])) * PER_DAY
                g["values"][i:i + PER_DAY] = fit(v, PER_DAY)
                g["about"] = (doc.get("about") or {}).get(u) or g["about"]
    end = foot(now)

    def put(u):
        g = got[u]
        ctx.site.put(f"fives/unit/{slug(u)}/{m}.json", {"unit": u, "region": g["region"], **g["about"], "month": m, "first_day": days[0], "days": len(days), "a_day": PER_DAY,
                                                       "units": "MW as AEMO read it at the start of each 5 minutes; below zero, a battery charging; a load's figure is what it used", "values": g["values"], **end})
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(put, [u for u in got if any(x is not None for x in got[u]["values"])]))
    return len(got)


def months(a: str, b: str) -> list[str]:
    out, m = [], a
    while m <= b:
        out.append(m)
        m = f"{int(m[:4]) + (m[5:] == '12')}-{1 if m[5:] == '12' else int(m[5:]) + 1:02d}"
    return out


def run(ctx) -> str:
    now, today = datetime.now(timezone.utc), build.market_today()
    what, rest = (ctx.args + ["", ""])[1], ctx.args[2:]
    if (ctx.args or [""])[0] != "build" or what not in ("grid", "units"):
        raise SystemExit("words: build grid [from] [to] with years, or build units [from] [to] with months")
    if what == "grid":
        a, b = int(rest[0]) if rest else 2010, int(rest[-1]) if rest else today.year
        done = [(y, grid(ctx, y, year_days(y, today), now, True)) for y in ctx.mine(list(range(b, a - 1, -1)))]
        return ", ".join(f"{y}: {n} days" for y, n in done) or "nothing for this job"
    a, b = rest[0] if rest else FIRST_DAY[:7], rest[-1] if rest else today.isoformat()[:7]
    if not (build.MONTH.match(a) and build.MONTH.match(b)):
        raise SystemExit("months as YYYY-MM")
    done = [(m, units(ctx, m, now)) for m in ctx.mine(months(a, b)[::-1])]
    return ", ".join(f"{m}: {n} units" for m, n in done) or "nothing for this job"


def daily(ctx) -> str:
    now, today = datetime.now(timezone.utc), build.market_today()
    fresh = [(today - timedelta(days=i)).isoformat() for i in range(1, AGAIN + 1)]
    n = sum(grid(ctx, y, sorted(d for d in fresh if int(d[:4]) == y), now, False) for y in sorted({int(d[:4]) for d in fresh}))
    u = [units(ctx, m, now) for m in sorted({d[:7] for d in fresh})]
    return f"{n} days laid over the year's files, {sum(u)} units' months"


if __name__ == "__main__":
    print(json.dumps(PREFIX))
