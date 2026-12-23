"""Every unit's measured output on past days, every 5 minutes, for the MCP server's unit_output tool.

From DISPATCH_UNIT_SCADA, which begins in November 2010: AEMO's reading of each unit's output at the start of each 5 minutes. A
reading is stamped with the end of its 5 minutes, so the one stamped 00:05 is the first of a day (slot 0) and the one stamped
midnight is the last of the day before (slot 287), as in the live files (nemdata/src/collect.js, nemdata/src/recent.js) and the
day files (scripts/display/build.py). AEMO's records can hold a reading more than once: the newest copy counts. A unit with no
reading for an interval is null there, never zero, and a unit with none all day is left out of the day.

Each unit's region, fuel and kind are those of the site's own unit list (live/units.json), as in the live files, and its station
is the unit list of the bids (bids/units.json), where it is there. A unit in neither is counted in the log and left out.

  units/output/<region>/<day>.json          a day: 288 readings a unit, MW to one decimal
  units/output/month/<region>/<month>.json  each unit's MWh, highest and lowest reading, day by day, added up from the days' files

A day from AEMO's next-morning report is marked provisional, as in the day files, until AEMO's full records replace it.

    run(ctx): build [from] [to]    every month from November 2010, or a range (YYYY-MM); the months are dealt out over the shards
              daily                as each morning
    daily(ctx)                     the last 45 days: those the site lacks, and those AEMO's records have changed since
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from .. import build

PREFIX = ("units/output/",)
TABLE = "DISPATCH_UNIT_SCADA"
FIRST_MONTH = "2010-11"
PER_DAY = 288
DAYS_BACK = 45
SETTLED = 4      # days after which a day short of intervals is written as it is: until then the rest may still come
AT_ONCE = 16     # uploads side by side
KIND = {"G": "generator", "L": "load", "B": "bidirectional"}
SOURCE = "AEMO NEMWEB: DISPATCH_UNIT_SCADA; registration: DUDETAILSUMMARY, DUALLOC, GENUNITS, STATION"
LABEL = "AEMO's records of each unit's measured output"
EARLY = "From AEMO's next-morning report, which leaves out some smaller units. AEMO's full records replace it about two days after the day."
EARLY_WHOLE = "As AEMO published every unit's output through the day. AEMO's full records replace it about two days after the day."
UNITS_ARE = ("MW: each unit's output as AEMO read it at the start of the 5 minutes; below zero, a battery charging; a load's figure is what it used; "
             "null, no reading")
METHOD = ("Added up from the day files' readings, each counted for 5 minutes. out_mwh: generated or discharged; used_mwh: used, by a load or a battery charging, or a generator's readings below zero; "
          "highest_mw and lowest_mw: the day's highest and lowest reading; readings: how many of the day's 288 AEMO's records hold. Null: a day with none.")
COLUMNS = ("out_mwh", "used_mwh", "highest_mw", "lowest_mw", "readings")


def next_month(m: str) -> str:
    y, k = int(m[:4]), int(m[5:7])
    return f"{y + k // 12}-{k % 12 + 1:02d}"


def month_days(m: str) -> list[str]:
    first = date.fromisoformat(f"{m}-01")
    return [d.isoformat() for d in (first + timedelta(days=k) for k in range(31)) if d.isoformat()[:7] == m]


def num(v):
    """One decimal, a whole number without its point (the files are large and mostly zeros)."""
    if v is None:
        return None
    v = round(v, 1)
    return int(v) if v == int(v) else v


# ------------------------------------------------------------------ what AEMO's records hold

def on_hand(ctx) -> dict[str, dict[str, int]]:
    """{month: {file: bytes}} of the table."""
    out: dict[str, dict[str, int]] = defaultdict(dict)
    for k, size in ctx.aemo.list(f"parquet/{TABLE}/").items():
        p = k.split("/")
        if len(p) == 5 and p[3].startswith("month=") and k.endswith(".parquet") and size:
            out[p[3].removeprefix("month=")][k] = size
    return dict(out)


def day_of(key: str) -> str | None:
    """The day a daily file is for; None for a month's file."""
    name = key.split("/")[-1]
    return name[4:14] if name.startswith("day-") else None


def mark(files: dict[str, int], day: str) -> str | None:
    """A short mark of the files a day comes from: it changes when AEMO's full records replace the early ones. None: no file."""
    mine = sorted((k.split("/")[-1], v) for k, v in files.items() if day_of(k) in (None, day))
    return hashlib.sha256(json.dumps(mine).encode()).hexdigest()[:10] if mine else None


def fetch(ctx, root: str, keys: list[str]) -> None:
    shutil.rmtree(os.path.join(root, "parquet", TABLE), ignore_errors=True)
    for k in keys:
        ctx.aemo.download(k, os.path.join(root, *k.split("/")))
    build.whole_units(root, ctx.site)   # an early day's smaller units, from the readings the data site collected, as in the day files


def readings(con, root: str, m: str) -> tuple[dict[str, dict[str, list]], Counter, dict[str, int]]:
    """{day: {unit: 288 readings}}, counts, and how many intervals each day has any reading for."""
    src = f"read_parquet('{root}/parquet/{TABLE}/*/month={m}/*.parquet', hive_partitioning=true, union_by_name=true)"
    con.execute(f"""CREATE OR REPLACE TEMP TABLE r AS SELECT duid, CAST(began AS DATE) AS day, CAST(date_diff('minute', date_trunc('day', began), began) / 5 AS INTEGER) AS slot, mw, off
        FROM (SELECT trim(DUID) AS duid, mw, time_bucket(INTERVAL 5 MINUTE, t + INTERVAL 150 SECOND) - INTERVAL 5 MINUTE AS began,
                     t <> time_bucket(INTERVAL 5 MINUTE, t) AS off
              FROM (SELECT DUID, CAST(SETTLEMENTDATE AS TIMESTAMP) AS t, CAST(SCADAVALUE AS DOUBLE) AS mw FROM {src}
                    QUALIFY row_number() OVER (PARTITION BY SETTLEMENTDATE, DUID {build.newest(root, TABLE)}) = 1))
        WHERE mw IS NOT NULL AND isfinite(mw)""")
    n, off = con.execute("SELECT count(*), count(*) FILTER (WHERE off) FROM r").fetchone()
    rows = con.execute(f"SELECT count(*) FROM {src}").fetchone()[0]
    out: dict[str, dict[str, list]] = defaultdict(dict)
    for duid, day, slots, mw in con.execute("SELECT duid, day, list(slot ORDER BY slot, off DESC), list(mw ORDER BY slot, off DESC) FROM r GROUP BY duid, day ORDER BY day, duid").fetchall():
        a = [None] * PER_DAY
        for i, v in zip(slots, mw):
            a[i] = num(v)
        out[day.isoformat()][duid] = a
    held = {d.isoformat(): k for d, k in con.execute("SELECT day, count(DISTINCT slot) FROM r GROUP BY day").fetchall()}
    return dict(out), Counter({"readings": n, "repeated_or_empty": rows - n, "off_the_5_minutes": off}), held


# ------------------------------------------------------------------ the files

class Units:
    """The site's own unit lists: each unit's region, fuel, kind and, where the bids name it, station."""

    def __init__(self, site):
        listed = (site.get("live/units.json") or {}).get("units")
        if not listed:
            raise SystemExit("the site has no unit list (live/units.json)")
        stations = {u["duid"]: u.get("station") for u in ((site.get("bids/units.json") or {}).get("units") or {}).values()}
        self.about = {d: (reg, {"fuel": fuel, "kind": KIND.get(kind), **({"station": stations[d]} if stations.get(d) else {})})
                      for d, (reg, fuel, kind) in listed.items()}


def adds_up(kind: str | None, a: list) -> list:
    """[out_mwh, used_mwh, highest_mw, lowest_mw, readings] of a day."""
    v = [x for x in a if x is not None]
    if not v:
        return [None, None, None, None, 0]
    up, down = sum(x for x in v if x > 0) / 12, -sum(x for x in v if x < 0) / 12
    out, used = (0, up) if kind == "load" else (up, down)
    return [num(out), num(used), max(v), min(v), len(v)]


def day_files(day: str, units: dict[str, list], who: Units, early: str | None, note: str | None, built_at: str) -> tuple[dict[str, dict], set]:
    """The day's file for each region, and the units left out for want of a region."""
    files, lost = {}, set()
    by: dict[str, dict] = defaultdict(dict)
    for duid, a in units.items():
        (by[who.about[duid][0]].__setitem__(duid, a) if duid in who.about else lost.add(duid))
    names = {v: k for k, v in build.REGIONS.items()}
    for region, mine in sorted(by.items()):
        notes = [x for x in (early, note) if x]
        files[f"units/output/{region}/{day}.json"] = {
            "region": names[region], "date": day, "time": build.TIME_NOTE, "interval_minutes": 5, "first_interval_end": f"{day}T00:05", "label": LABEL,
            **({"provisional": True} if early else {}), **({"note": " ".join(notes)} if notes else {}), "about": {d: who.about[d][1] for d in mine}, "units": mine,
            "units_are": UNITS_ARE, "source": SOURCE, "credit": build.CREDIT, "built_at": built_at}
    return files, lost


def month_file(region: str, m: str, was: dict | None, days: dict[str, dict], marks: dict[str, str], built_at: str) -> dict:
    """A region's month, day by day. was: the month's file as it is, whose other days stay. days: {day: its file}."""
    dates = month_days(m)
    rows: dict[str, dict] = {}

    def row(duid: str, about: dict) -> dict:
        r = rows.setdefault(duid, {**about, **{c: [None] * len(dates) for c in COLUMNS}})
        r.update(about)
        return r
    if was:
        for duid, u in was["units"].items():
            r = row(duid, {k: v for k, v in u.items() if k not in COLUMNS})
            for i, d in enumerate(was["dates"]):
                if d not in days:
                    for c in COLUMNS:
                        r[c][i] = u[c][i]
    for d, doc in days.items():
        for duid, a in doc["units"].items():
            r = row(duid, doc["about"][duid])
            for c, v in zip(COLUMNS, adds_up(r["kind"], a)):
                r[c][dates.index(d)] = v
    units = {k: r for k, r in sorted(rows.items()) if any(r["readings"])}
    made = {**((was or {}).get("made_from") or {}), **marks}
    first = {d for d in (was or {}).get("provisional_days") or [] if d not in days} | {d for d, doc in days.items() if doc.get("provisional")}
    return {"region": {v: k for k, v in build.REGIONS.items()}[region], "month": m, "time": build.TIME_NOTE, "dates": dates,
            "days_held": [d for d in dates if d in made], "provisional_days": sorted(first), "units": units, "units_are": "MWh and MW, a value for each of dates", "method": METHOD,
            "made_from": dict(sorted(made.items())), "source": SOURCE, "credit": build.CREDIT, "built_at": built_at}


def make_month(ctx, con, root: str, m: str, files: dict[str, int], who: Units, built_at: str, only: set[str] | None = None, today: date | None = None) -> tuple[Counter, set]:
    """Writes a month's files, or only some of its days (only; the month's other days stay as they are). Counts, and units left out."""
    keys = [k for k in files if only is None or day_of(k) is None or day_of(k) in only]
    fetch(ctx, root, sorted(keys))
    by_day, rec, held = readings(con, root, m)
    whole_days = build.whole_unit_days(root)
    early = {d: EARLY_WHOLE if d in whole_days else EARLY for d in build.provisional_days(root)}
    shutil.rmtree(os.path.join(root, "parquet", TABLE), ignore_errors=True)
    gaps, away = build.unit_output_gaps(), build.withheld()
    whole: dict[str, dict[str, dict]] = defaultdict(dict)   # region -> day -> its file
    marks, lost, odd = {}, set(), []
    for day, units in sorted(by_day.items()):
        if day[:7] != m or (only is not None and day not in only):
            odd += [] if day[:7] == m else [day]
            continue
        if held[day] < PER_DAY:
            rec["days_short_of_intervals"] += 1
            if today and (today - date.fromisoformat(day)).days < SETTLED:
                rec["days_left_for_later"] += 1
                continue
        docs, out = day_files(day, units, who, early.get(day), gaps.get(day), built_at)
        lost |= out
        marks[day] = mark(files, day)
        for k, doc in docs.items():
            if k not in away:
                whole[k.split("/")[2]][day] = doc
    if odd:
        print(f"::warning::{m}: readings of {len(odd)} other days in the month's files, left out", flush=True)
    done = {f"units/output/{r}/{d}.json": doc for r, days in whole.items() for d, doc in days.items()}
    with ThreadPoolExecutor(AT_ONCE) as pool:
        sizes = list(pool.map(lambda kv: ctx.site.put(*kv), done.items()))
    # The month's own files last: a run that stops part way leaves them as they were, so the next morning makes the days again.
    for r in sorted(build.REGIONS.values()) if marks else []:
        days = whole.get(r, {})
        k = f"units/output/month/{r}/{m}.json"
        sizes.append(ctx.site.put(k, month_file(r, m, ctx.site.get(k) if only is not None else None, days, marks, built_at)))
        rec["month_files_bytes"] += sizes[-1]
    rec.update({"days": len(marks), "early_days": len(set(early) & set(marks)), "files": len(sizes), "bytes": sum(sizes), "units": len({u for us in by_day.values() for u in us}), "units_not_listed": len(lost)})
    rec["largest"] = max([0, *sizes])
    return rec, lost


def run(ctx) -> str:
    import duckdb

    if ctx.args == ["daily"]:
        return daily(ctx)
    if not ctx.args or ctx.args[0] != "build":
        raise SystemExit("give: daily, or build, or build and a first and last month, for example build 2010-11 2026-12")
    words = ctx.args[1:] or [FIRST_MONTH, "9999-12"]
    a, b = words[0], words[-1]
    if len(words) > 2 or not (build.MONTH.match(a) and build.MONTH.match(b) and a <= b):
        raise SystemExit("months are YYYY-MM, the first no later than the last")
    now = datetime.now(timezone.utc)
    root, held, built_at = os.path.abspath(ctx.store), on_hand(ctx), now.isoformat(timespec="seconds")
    months = ctx.mine([m for m in sorted(held) if max(a, FIRST_MONTH) <= m <= b])
    size = sum(ctx.site.list("").values())
    print(f"{len(held)} months of readings on hand, {min(held)} to {max(held)}, {sum(sum(f.values()) for f in held.values()) / 1e6:.0f} MB; {len(months)} for this job; "
          f"the public bucket holds {size / 1e9:.2f} GB of its {build.SITE_GUARD_BYTES / 1e9:.0f} GB guard", flush=True)
    who, total, lost, short, largest, con = Units(ctx.site), Counter(), Counter(), [], 0, duckdb.connect()
    for m in months:
        if size + ctx.site.bytes * ctx.shard[1] > build.SITE_GUARD_BYTES:   # every shard adds about as much
            raise SystemExit(f"{m}: the public bucket would pass its {build.SITE_GUARD_BYTES / 1e9:.0f} GB guard; nothing more written")
        rec, out = make_month(ctx, con, root, m, held[m], who, built_at, today=build.market_today(now))
        lost.update(out)
        largest = max(largest, rec.pop("largest"))
        whole = sum(d < build.market_today(now).isoformat() for d in month_days(m))
        if rec["days"] < whole or rec["days_short_of_intervals"]:
            short.append(m)
        print(f"  {m}: {json.dumps(dict(rec))}", flush=True)
        total.update(rec)
    con.close()
    if lost:
        print(f"units not in the site's unit list, left out ({len(lost)}): {', '.join(sorted(lost))}", flush=True)
    for k in ("units", "units_not_listed"):
        total.pop(k, None)
    return json.dumps({"months": len(months), **total, "largest": largest, "months_short_of_days_or_intervals": short})


def daily(ctx, now: datetime | None = None) -> str:
    import duckdb

    now = now or datetime.now(timezone.utc)
    today = build.market_today(now)
    root, held, built_at = os.path.abspath(ctx.store), on_hand(ctx), now.isoformat(timespec="seconds")
    days = [(today - timedelta(days=n)).isoformat() for n in range(DAYS_BACK, 0, -1)]
    todo: dict[str, set] = defaultdict(set)
    for m in sorted({d[:7] for d in days}):
        have = [((ctx.site.get(f"units/output/month/{r}/{m}.json") or {}).get("made_from") or {}) for r in sorted(build.REGIONS.values())]
        for d in days:
            new = mark(held.get(m, {}), d) if d[:7] == m else None
            if new and any(h.get(d) != new for h in have):
                todo[m].add(d)
    who, total, con = Units(ctx.site), Counter(), duckdb.connect()
    for m, only in sorted(todo.items()):
        rec, _ = make_month(ctx, con, root, m, held[m], who, built_at, only, today)
        total.update({k: rec[k] for k in ("days", "early_days", "days_left_for_later", "units_not_listed")})
    con.close()
    return f"{total['days']} days made ({total['early_days']} early), {total['days_left_for_later']} not whole yet, {total['units_not_listed']} units not in the list"
