"""Planned outages: what each generator has told AEMO it can run at, day by day for the next three years, for the MCP server's
planned_outages.

Generators give AEMO this for its medium-term projected assessment of system adequacy (MT PASA), and AEMO publishes it unit by unit
in MTPASA_DUIDAVAILABILITY: one zip of about 3 MB at about 9:20 am, 12:20, 3:20 and 6:20 pm, every day but Sunday, kept in
Reports/Current since August 2020. The newest one has all the days ahead, so one a day is enough.

  outages/planned.json   {published, first_day, last_day, units: {unit: {station, region, fuel, type, capacity_mw, spans: [[first day, MW
                         available, AEMO's unit state, recall time in days, kind], ...], each to the day before the next one's; since: [day, whether
                         that is when it began], for a unit out or cut back on the first day}}, changes: [[seen, unit, first and last day it was to
                         be out, first and last day it is now], ...], the last CHANGE_DAYS days' (null: not listed)}

kind is out (available at 0 MW), reduced (cut back by SHARE of its registered capacity or more), retired, or null for neither. A unit
whose generator gives AEMO's state for no reduction isn't cut back, however low its figure: that state takes in hot-weather ratings.

AEMO: a listing of the folder (about 1.6 MB, as it holds years of files) and the newest file, once a day, PAUSE seconds apart, neither tried twice. A
refusal (401, 403 or 429) ends the day's try, and REFUSALS days of them running end the tries until someone runs it by hand.
Nothing is asked while the live panel or the collectors are off, or AEMO has refused either.

    run(ctx): build        now, whether or not it has been read today
    daily(ctx)             once a day; it fails where the newest file held is more than STALE_DAYS days old
"""
from __future__ import annotations

import csv
import io
import os
import re
import time
from datetime import date, datetime, timedelta, timezone
from urllib.error import HTTPError

from aemo import aemocsv, nemweb

from .. import build, record
from ..ask import standing
from ..rooftop_fill import held_back

PREFIX = ("outages/",)
KEY = "outages/planned.json"
FOLDER = nemweb.HOST + "Reports/Current/MTPASA_DUIDAvailability/"
NAME = re.compile(r"PUBLIC_MTPASADUIDAVAILABILITY_(\d{12})_(\d+)\.zip$", re.I)
PAUSE, MOST_BYTES, REFUSALS, STALE_DAYS = 2.0, 30e6, 3, 5
SHARE = 0.2
CHANGE_DAYS, NEAR = 14, 45      # days: how long a change is kept; how far an outage can move and still be the same one
NEEDED = ("DAY", "DUID", "PASAAVAILABILITY")
USED = NEEDED + ("PUBLISH_DATETIME", "PASAUNITSTATE", "PASARECALLTIME")
FUEL = {"black_coal": "coal", "brown_coal": "coal"}
SOURCE = "AEMO NEMWEB: MTPASA_DUIDAVAILABILITY; registration: DUDETAIL, DUDETAILSUMMARY, DUALLOC, GENUNITS, STATION"
METHOD = ("The MW each generator has told AEMO its unit can give on each day ahead (PASA availability, which counts what could be had with 24 hours' notice), with the unit state and recall time it gave. "
          f"Out: 0 MW. Reduced: at least {SHARE:.0%} of the unit's registered capacity isn't available, unless the generator gives the state for no reduction, which takes in hot-weather ratings. "
          "Where AEMO's newest file starts after today, the days until then are from the one before. These are plans, and they change. Loads and units AEMO's registration on hand doesn't have are left out.")


class Stopped(Exception):
    """Nothing more is asked of AEMO in this run, and the file held stays."""


class Unreadable(Exception):
    """AEMO's file isn't as its documents describe, so the file held stays."""


def newest(listing: str) -> nemweb.Listed | None:
    """The newest file in the folder, by the time in its name: one put up again later keeps the time it had."""
    found = [(m[1], f.when, m[2], f) for f in nemweb.parse_listing(listing, FOLDER) if (m := NAME.match(f.name))]
    return max(found, key=lambda x: x[:3])[3] if found else None


def number(v: str) -> int | float | None:
    if not v.strip():
        return None
    x = float(v)
    return int(x) if x == int(x) else x


def read_file(data: bytes, name: str) -> dict:
    """{table, lacking, published, units: {unit: {day: (MW, unit state, recall time)}}} from AEMO's file. The table is known by its columns,
    whatever the file calls it; a column that isn't needed may be missing, and is named in lacking."""
    units: dict[str, dict] = {}
    days: dict[str, str] = {}
    table, lacking, published, nearest = None, [], "", list(NEEDED)
    for _member, stream in aemocsv.iter_members(data, name):
        at, tag = None, None
        for row in csv.reader(io.TextIOWrapper(stream, encoding="latin-1", newline="")):
            if row[:1] == ["I"]:
                cols = {c.strip().upper(): k for k, c in enumerate(row) if k > 3}
                missing = [c for c in NEEDED if c not in cols]
                nearest = min(nearest, missing, key=len)
                at, tag = None if missing else [cols.get(c) for c in USED], row[1:4]
                if at:
                    table, lacking = ",".join(tag), [c for c in USED if c not in cols]
            elif at and row[:1] == ["D"] and row[1:4] == tag:
                d, unit, mw, when, state, recall = ("" if k is None or k >= len(row) else row[k].strip() for k in at)
                if d not in days:
                    try:
                        days[d] = datetime.strptime(d[:10], "%Y/%m/%d").date().isoformat()
                    except ValueError:
                        raise Unreadable("a day in AEMO's file isn't written as YYYY/MM/DD") from None
                held = units.setdefault(unit, {})
                if days[d] not in held or held[days[d]][3] <= when:      # the newest, if the file has a day twice
                    held[days[d]] = (number(mw), state or None, number(recall), when)
                    published = max(published, when)
    if not units:
        raise Unreadable(f"AEMO's file has no table with the columns needed: missing {', '.join(nearest)}" if nearest else "AEMO's file has no rows")
    return {"table": table, "lacking": lacking, "published": published[:16].replace("/", "-") or None, "units": {u: {d: x[:3] for d, x in v.items()} for u, v in units.items()}}


def day_after(d: str, n: int = 1) -> str:
    return (date.fromisoformat(d) + timedelta(days=n)).isoformat()


def kind_of(mw: float | None, state: str | None, capacity: float | None) -> str | None:
    s = (state or "").upper()
    if mw is None:
        return None
    if mw <= 0:
        return "retired" if s == "RETIRED" else "out"
    return "reduced" if capacity and capacity - mw >= SHARE * capacity and not s.startswith("NODERATING") else None


def spans(days: dict[str, tuple], first: str, last: str, capacity: float | None) -> list[list]:
    """[[first day, MW, unit state, recall time, kind], ...]: a new one wherever any of them changes."""
    out: list[list] = []
    d = first
    while d <= last:
        mw, state, recall = days.get(d, (None, None, None))
        now = [mw, state, recall, kind_of(mw, state, capacity)]
        if not out or out[-1][1:] != now:
            out.append([d, *now])
        d = day_after(d)
    return out


def runs(unit: dict, last: str) -> list[tuple[str, str, str]]:
    """(first day, last day, kind) for each run of days a unit is out, reduced or retired."""
    out: list[list] = []
    got = unit["spans"]
    for i, s in enumerate(got):
        end = day_after(got[i + 1][0], -1) if i + 1 < len(got) else last
        if s[4] and out and out[-1][2] == s[4] and day_after(out[-1][1]) == s[0]:
            out[-1][1] = end
        elif s[4]:
            out.append([s[0], end, s[4]])
    return [tuple(x) for x in out]


def began(unit: dict, first: str, old: dict | None, was: dict) -> list | None:
    """For a unit already out or cut back on the first day: [the day it began, true], or [the first day it was seen, false]."""
    kind = unit["spans"][0][4]
    if kind not in ("out", "reduced"):
        return None
    if old:
        for a, b, k in runs(old, was["last_day"]):
            if k == kind and a <= first and b >= day_after(first, -1):
                return old["since"] if a == was["first_day"] and old.get("since") else [a, a > was["first_day"]]
        if was["first_day"] < first:      # the last file had it running the day before
            return [first, True]
    return [first, False]


def moved(old: dict, new: dict, was: dict, now: dict) -> list[list]:
    """[[first and last day a unit was to be out, first and last day it is now], ...] for each outage that isn't as it was. Only the days
    both files cover are compared."""
    lo, hi = max(was["first_day"], now["first_day"]), min(was["last_day"], now["last_day"])

    def outs(unit, doc):
        got = [(a, b) for a, b, k in runs(unit, doc["last_day"]) if k == "out" and b >= lo and a <= hi]
        return {(max(a, lo), min(b, hi)): [unit["since"][0] if a == doc["first_day"] and unit.get("since") else a, b] for a, b in got}
    before, after = outs(old, was), outs(new, now)
    left = [k for k in sorted(after) if k not in before]
    out = []
    for k in sorted(k for k in before if k not in after):
        gap = lambda n, k=k: 0 if n[0] <= k[1] and n[1] >= k[0] else abs((date.fromisoformat(n[0]) - date.fromisoformat(k[0])).days)  # noqa: E731
        same = min(left, key=gap, default=None)
        if same and gap(same) <= NEAR:
            left.remove(same)
            out.append([*before[k], *after[same]])
        else:
            out.append([*before[k], None, None])
    return out + [[None, None, *after[k]] for k in left]


def earlier_days(units: dict, was: dict, today: str) -> None:
    """Where AEMO's newest file starts after today, the days from today until then as the file before it had them."""
    first = min(d for v in units.values() for d in v)
    for u, v in units.items() if was and was["first_day"] <= today < first else ():
        got = was["units"].get(u, {}).get("spans", [])
        d = today
        while d < first:
            s = next((s for s in reversed(got) if s[0] <= d), None)
            if s:
                v[d] = tuple(s[1:4])
            d = day_after(d)


def document(got: dict, units: dict, was: dict, now: datetime) -> dict:
    """The file: AEMO's days as spans, beside each unit's registration, and what changed since the file held before."""
    kept = {u: v for u, v in got["units"].items() if u in units and units[u]["type"] != "LOAD" and units[u]["region"] in build.REGIONS and not u.startswith(tuple(p for p, _ in build.AEMO_UNITS))}
    if not kept:
        raise Unreadable("no unit in AEMO's file is in its registration")
    earlier_days(kept, was, build.market_today(now).isoformat())
    every = sorted({d for v in kept.values() for d in v})
    doc = {"published": got["published"], "first_day": every[0], "last_day": every[-1], "reduced_from_pct": round(100 * SHARE), "units": {}}
    old_units, changes = was.get("units") or {}, []
    for u, v in sorted(kept.items()):
        x, most = units[u], max((mw for mw, _, _ in v.values() if mw is not None), default=None)
        capacity = x["capacity_mw"] or most
        one = {"station": x["station"], "region": build.REGIONS[x["region"]], "fuel": FUEL.get(x["kind"], x["kind"]), "type": x["type"], "capacity_mw": capacity,
               "spans": spans(v, doc["first_day"], doc["last_day"], capacity)}
        old = old_units.get(u)
        since = began(one, doc["first_day"], old, was)
        doc["units"][u] = {**one, **({"since": since} if since else {})}
        if old:
            changes += [[doc["published"], u, *c] for c in moved(old, doc["units"][u], was, doc)]
    oldest = day_after(doc["published"][:10], -CHANGE_DAYS)
    doc["changes"] = sorted(changes + [c for c in was.get("changes") or [] if c[0][:10] >= oldest], key=lambda c: c[0], reverse=True)
    doc["changes_since"] = max((was.get("changes_since") or was["published"])[:10], oldest) if old_units else None
    return {**doc, "states_given": "PASAUNITSTATE" not in got["lacking"], "left_out": len(got["units"]) - len(kept), "time": build.TIME_NOTE,
            "columns": {"spans": ["first_day", "available_mw", "unit_state", "recall_days", "kind"], "changes": ["seen", "unit", "was_from", "was_to", "now_from", "now_to"]},
            "source": SOURCE, "method": METHOD, "credit": build.credit(now.year), "licence": "Availability, unit states and recall times are AEMO's figures as published. Calculations: CC BY 4.0",
            "built_at": now.isoformat(timespec="seconds")}


def registered(ctx) -> dict[str, dict]:
    import duckdb

    root = os.path.abspath(ctx.store)
    for t in record.STANDING:
        if not standing(ctx.aemo, root, t):
            raise Stopped(f"no {t} snapshot in the bucket")
    return record.registration(duckdb.connect(), root)


def fresh(doc: dict, now: datetime) -> None:
    """A file that has stopped being replaced fails the run, so that it is seen."""
    at = doc.get("published")
    if at and (build.market_today(now) - date.fromisoformat(at[:10])).days > STALE_DAYS:
        raise Stopped(f"the newest file held is from {at[:10]}")


def make(ctx, by_hand: bool = False, get=None, sleep=time.sleep, now: datetime | None = None) -> str:
    get, now = get or (lambda url: nemweb.get(url, tries=1)), now or datetime.now(timezone.utc)
    today, was = build.market_today(now).isoformat(), ctx.site.get(KEY) or {}
    refusals = was.get("refusals") or []
    if not by_hand and was.get("asked") == today:
        return "already read today"
    if not by_hand and len(refusals) >= REFUSALS:
        raise Stopped(f"AEMO refused {len(refusals)} days running: not asked again until it is run by hand")
    why = held_back(ctx.site)
    if why:
        fresh(was, now)
        return f"AEMO not asked: {why}"
    asked = []

    def ask(url: str) -> bytes:
        if asked:
            sleep(PAUSE)
        asked.append(url)
        try:
            return get(url)
        except nemweb.Refused as e:
            ctx.site.put(KEY, {**was, "asked": today, "refusals": [*refusals, {"day": today, "code": e.code}]})
            raise Stopped(f"AEMO refused a request (HTTP {e.code})") from None
        except (HTTPError, RuntimeError) as e:
            raise Stopped(f"a request to AEMO failed, not tried again: {e}") from None

    f = newest(ask(FOLDER).decode("utf-8", "replace"))
    if not f:
        raise Stopped("no such files in AEMO's folder")
    if f.size and f.size > MOST_BYTES:
        raise Stopped(f"the newest file is {f.size / 1e6:.0f} MB, many times its usual size: left")
    if f.name == was.get("file"):
        doc = {**was, "asked": today, "refusals": []}
        ctx.site.put(KEY, doc)
        fresh(doc, now)
        return f"nothing newer than {was['published']}"
    got = read_file(ask(f.url), f.name)
    t = NAME.match(f.name)[1]
    got["published"] = got["published"] or f"{t[:4]}-{t[4:6]}-{t[6:8]} {t[8:10]}:{t[10:12]}"
    doc = {**document(got, registered(ctx), was if was.get("units") else {}, now), "file": f.name, "asked": today, "refusals": []}
    ctx.site.put(KEY, doc)
    fresh(doc, now)
    # The log says how AEMO lays the file out (its table, what it lacks, its words for a unit's state), so a change of AEMO's shows.
    states = sorted({s[2] or "none" for u in doc["units"].values() for s in u["spans"]})
    return (f"{len(doc['units'])} units, {doc['first_day']} to {doc['last_day']}, published {doc['published']}; {doc['left_out']} units left out; {len(asked)} requests to AEMO; "
            f"table {got['table']}; columns missing: {', '.join(got['lacking']) or 'none'}; unit states: {', '.join(states)}")


def run(ctx) -> str:
    if ctx.args != ["build"]:
        raise SystemExit("words: build")
    return make(ctx, by_hand=True)


def daily(ctx) -> str:
    return make(ctx)
