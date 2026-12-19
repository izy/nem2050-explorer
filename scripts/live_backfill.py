#!/usr/bin/env python3
"""Fill gaps in the live panel's "today so far" files (live/day/<region>/<date>.json, and each interconnector's
live/link/<link>/<date>.json, in the public bucket) from AEMO's current 5-minute files, for example after the
panel starts mid-day or after an outage. One dispatch file gives an interval's prices, demand and every link.
Started by live-backfill.yml; rerunnable: it only ever fills empty slots and never changes a reading.

    python3 -I scripts/live_backfill.py prepare WORK_DIR [DATE]   # what to fetch: need.json, units.json
    node scripts/live_backfill.mjs WORK_DIR [PACE]                # fetch and read AEMO's files: readings.json
    python3 -I scripts/live_backfill.py merge WORK_DIR            # fill, then check after the panel's next run

The Worker rewrites a region's file every 5 minutes, so merge writes straight after one of its runs (when
live/status.json changes), checks again after the next run, and fills anything lost once more. It also
compares a few intervals the panel read itself with the same intervals read here. Nothing runs while the
panel is switched off or held after a refusal from AEMO. Logs give counts and times, never AEMO's figures.
"""
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import r2  # noqa: E402

REGIONS = {"nsw": "NSW1", "qld": "QLD1", "sa": "SA1", "tas": "TAS1", "vic": "VIC1"}
GROUPS = ["coal", "gas", "hydro", "wind", "solar", "battery", "other"]  # as nemdata/src/live.js
SLOTS = 288
TIME_NOTE = "NEM time (AEST, no daylight saving)"
LABEL = "AEMO's dispatch figures, without rooftop solar"
SOURCE = "AEMO NEMWEB current reports: DispatchIS (prices, demand), Dispatch SCADA (unit output)"
CREDIT = ("Source data: Australian Energy Market Operator (AEMO), NEMWEB. © AEMO, used under AEMO's copyright "
          "permission. Calculations: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by AEMO.")
NEM = timezone(timedelta(hours=10))
WAIT_FOR_RUN = 7 * 60  # seconds to wait for the panel's next run


def key(region: str, date: str) -> str:
    return f"live/day/{region}/{date}.json"


def lkey(link: str, date: str) -> str:
    return f"live/link/{link}/{date}.json"


LINK_FIELDS = ("flow", "export_limit", "import_limit", "price_from", "price_to")
LINK_SOURCE = "AEMO NEMWEB current reports: DispatchIS (interconnector flows and limits, prices)"
LINK_LABEL = ("AEMO's 5-minute dispatch figures as first published, replaced by AEMO's final figures once the daily update "
              "brings the day in")
LINK_NOTE = ("Flow is AEMO's dispatch target for the interval: positive from the first region to the second. The export limit "
             "caps flow towards the second region and the import limit (below zero) caps flow back. Prices are each region's "
             "5-minute price.")


def blank_link(link: str, ends: dict, date: str) -> dict:
    """The same empty day as the Worker's blankLink (nemdata/src/live.js)."""
    empty = lambda: [None] * SLOTS  # noqa: E731
    return {"link": ends.get("id") or link.upper(), "from": ends.get("from"), "to": ends.get("to"), "date": date, "time": TIME_NOTE,
            "interval_minutes": 5, "first_interval_end": f"{date}T00:05", **{f: empty() for f in LINK_FIELDS},
            "notes": [LINK_NOTE], "label": LINK_LABEL, "live": True, "units": "MW, except prices in $/MWh"}


def link_ends(bucket) -> dict:
    """Each interconnector's ends, from the daily build's index.json."""
    return {k: {"id": v.get("id"), "from": v.get("from"), "to": v.get("to")} for k, v in ((read_json(bucket, "index.json") or {}).get("links") or {}).items()}


def blank_day(region: str, date: str) -> dict:
    """The same empty day as the Worker's blankDay (nemdata/src/live.js)."""
    empty = lambda: [None] * SLOTS  # noqa: E731
    return {"region": REGIONS[region], "date": date, "time": TIME_NOTE, "interval_minutes": 5,
            "first_interval_end": f"{date}T00:05", "price": empty(), "demand": empty(), "net_imports": empty(),
            "output": {g: empty() for g in GROUPS}, "charging": empty(), "label": LABEL,
            "units": "MW, except price in $/MWh"}


def read_json(bucket, k: str):
    try:
        return json.loads(bucket.get_bytes(k))
    except Exception:  # noqa: BLE001 - a missing file reads as None, whatever the bucket's error type
        return None


def held(bucket) -> str | None:
    """Why the panel is not to ask AEMO for anything now, if it isn't."""
    if read_json(bucket, "live/off.json") is not None:
        return "the live panel is switched off (live/off.json)"
    st = read_json(bucket, "live/status.json") or {}
    if st.get("paused"):
        return f"the live panel is paused: {st['paused']}"
    if (read_json(bucket, "status.json") or {}).get("aemo_refusal"):
        return "the daily update recorded a refusal from AEMO"
    return None


def missing(d: dict, kind: str, i: int) -> bool:
    if kind == "price_demand":
        return d["price"][i] is None
    return any(d["output"][g][i] is None for g in GROUPS)


def prepare(bucket, work: str, date: str | None = None, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    why = held(bucket)
    if why:
        raise SystemExit(f"not filling: {why}")
    date = date or (now.astimezone(NEM) - timedelta(minutes=5)).date().isoformat()
    days = {r: read_json(bucket, key(r, date)) or blank_day(r, date) for r in REGIONS}
    last = max([i for d in days.values() for i, v in enumerate(d["price"]) if v is not None], default=-1)
    if last < 0:  # nothing kept yet: up to the interval that ended at least 5 minutes ago
        mins = int((now.astimezone(NEM) - datetime.fromisoformat(date + "T00:00:00+10:00")).total_seconds() // 60)
        last = min(SLOTS - 1, mins // 5 - 2)
    need = {"date": date, "price": [], "mix": [], "check_price": [], "check_mix": [], "link": []}
    for kind, name in (("price_demand", "price"), ("mix", "mix")):
        for i in range(last + 1):
            if any(missing(d, kind, i) for d in days.values()):
                need[name].append(i)
        full = [i for i in range(last + 1) if i not in set(need[name])]
        need["check_" + name] = full[-3:] if kind == "price_demand" else full[-2:]
    # Interconnectors: an interval no link has a flow for (one dispatch file gives every link).
    ends = link_ends(bucket)
    links = {k: read_json(bucket, lkey(k, date)) or blank_link(k, e, date) for k, e in ends.items()}
    if links:
        need["link"] = [i for i in range(last + 1) if all(lk["flow"][i] is None for lk in links.values())]
    need["ends"] = ends
    os.makedirs(work, exist_ok=True)
    with open(os.path.join(work, "need.json"), "w") as fh:
        json.dump(need, fh)
    with open(os.path.join(work, "units.json"), "w") as fh:
        json.dump(read_json(bucket, "live/units.json") or {"units": {}}, fh)
    print(f"{date}: up to slot {last}; to fill: {len(need['price'])} intervals of price and demand, "
          f"{len(need['mix'])} of output by fuel, {len(need['link'])} of interconnectors; checks: {len(need['check_price'])} and {len(need['check_mix'])}")
    return need


def fill(days: dict, readings: list) -> dict:
    """Fills empty slots only; returns {region: [(kind, slot), ...]} of what it filled."""
    filled = {r: [] for r in days}
    for rd in readings:
        kind, i = rd["kind"], rd["slot"]
        for r, d in days.items():
            v = (rd.get("regions") or {}).get(r)
            if not v or not missing(d, kind, i):
                continue
            if kind == "price_demand":
                if v.get("price") is None:
                    continue
                d["price"][i], d["demand"][i], d["net_imports"][i] = v.get("price"), v.get("demand"), v.get("net_imports")
            else:
                if any(v.get(g) is None for g in GROUPS):
                    continue
                for g in GROUPS:
                    d["output"][g][i] = v.get(g)
                d["charging"][i] = v.get("charging")
            filled[r].append((kind, i))
    return filled


def fill_links(links: dict, readings: list) -> dict:
    """Fills each link's empty slots from the readings' link figures; returns {link: [slot, ...]}."""
    filled = {k: [] for k in links}
    for rd in readings:
        i = rd["slot"]
        for k, v in (rd.get("links") or {}).items():
            lk = links.get(k)
            if lk is None or lk["flow"][i] is not None or v.get("flow") is None:
                continue
            for f in LINK_FIELDS:
                lk[f][i] = v.get(f)
            filled[k].append(i)
    return filled


def write_filled(bucket, date: str, readings: list, now: datetime, ends: dict | None = None) -> dict:
    days = {r: read_json(bucket, key(r, date)) or blank_day(r, date) for r in REGIONS}
    filled = fill(days, readings)
    for r, d in days.items():
        if filled[r]:
            d["updated_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
            d["source"], d["credit"] = SOURCE, CREDIT
            bucket.put_bytes(key(r, date), (json.dumps(d, separators=(",", ":")) + "\n").encode())
    links = {k: read_json(bucket, lkey(k, date)) or blank_link(k, e, date) for k, e in (ends or {}).items()}
    for k, slots in fill_links(links, readings).items():
        if slots:
            lk = links[k]
            lk["updated_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
            lk["source"], lk["credit"] = LINK_SOURCE, CREDIT
            bucket.put_bytes(lkey(k, date), (json.dumps(lk, separators=(",", ":")) + "\n").encode())
            filled[f"link:{k}"] = [("link", i) for i in slots]
    return filled


def lost(bucket, date: str, filled: dict) -> list:
    """The filled slots that are empty again (a panel run wrote over them)."""
    out = []
    for r, slots in filled.items():
        if r.startswith("link:"):
            lk = read_json(bucket, lkey(r[5:], date)) or {"flow": [None] * SLOTS}
            out += [(r, kind, i) for kind, i in slots if lk["flow"][i] is None]
            continue
        d = read_json(bucket, key(r, date)) or blank_day(r, date)
        out += [(r, kind, i) for kind, i in slots if missing(d, kind, i)]
    return out


def compare(bucket, date: str, checks: list) -> list:
    """Intervals the panel read itself, read again here: every figure must be the same."""
    diffs = []
    for rd in checks:
        for r, v in (rd.get("regions") or {}).items():
            if r not in REGIONS:
                continue
            d = read_json(bucket, key(r, date)) or blank_day(r, date)
            i = rd["slot"]
            pairs = ([(f, d[f][i], v.get(f)) for f in ("price", "demand", "net_imports")] if rd["kind"] == "price_demand"
                     else [(g, d["output"][g][i], v.get(g)) for g in GROUPS] + [("charging", d["charging"][i], v.get("charging"))])
            diffs += [{"region": r, "slot": i, "field": f} for f, a, b in pairs if a is not None and a != b]
    return diffs


def wait_for_run(bucket, since: str | None, sleep=time.sleep, clock=time.monotonic) -> str | None:
    """Waits for the panel's next run to finish (live/status.json's checked_at changes)."""
    start = clock()
    while clock() - start < WAIT_FOR_RUN:
        at = (read_json(bucket, "live/status.json") or {}).get("checked_at")
        if at and at != since:
            sleep(5)  # its files are written before its status, but leave a moment
            return at
        sleep(5)
    return None


def merge(bucket, work: str, sleep=time.sleep, clock=time.monotonic, now=lambda: datetime.now(timezone.utc)) -> dict:
    with open(os.path.join(work, "need.json")) as fh:
        need = json.load(fh)
    with open(os.path.join(work, "readings.json")) as fh:
        got = json.load(fh)
    date, readings = need["date"], got.get("readings", [])
    rec = {"date": date, "readings": len(readings), "requests": got.get("requests"), "missing_from_aemo": len(got.get("missing", [])),
           "errors": len(got.get("errors", [])), "refused": got.get("refused"), "rounds": []}
    if readings:
        since = (read_json(bucket, "live/status.json") or {}).get("checked_at")
        run = wait_for_run(bucket, since, sleep, clock)  # write straight after a panel run
        for attempt in range(3):
            filled = write_filled(bucket, date, readings, now(), need.get("ends") or {})
            n = sum(len(v) for v in filled.values())
            after = wait_for_run(bucket, run, sleep, clock)  # and look again after its next run
            gone = lost(bucket, date, filled)
            rec["rounds"].append({"after_run": run, "filled": n, "checked_after_run": after, "lost": len(gone)})
            print(f"round {attempt + 1}: filled {n} region-intervals after the panel's run at {run}; "
                  f"after its next run ({after}) {len(gone)} were empty again")
            if not gone:
                break
            run = after  # just after a run again: fill what was lost straight away
    rec["check_differences"] = compare(bucket, date, got.get("checks", []))
    print(f"checked {len(got.get('checks', []))} intervals the panel read itself: {len(rec['check_differences'])} figures differ")
    upto = max(need["price"] + need["mix"] + need["check_price"] + need["check_mix"] + need.get("link", []) + [0])
    days = {r: read_json(bucket, key(r, date)) or blank_day(r, date) for r in REGIONS}
    rec["empty_now"] = {r: {"price": sum(d["price"][i] is None for i in range(upto + 1)),
                            "mix": sum(missing(d, "mix", i) for i in range(upto + 1))} for r, d in days.items()}
    print(f"empty slots up to slot {upto} now: " + ", ".join(f"{r} {v['price']} and {v['mix']}" for r, v in rec["empty_now"].items()))
    with open(os.path.join(work, "record.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    rounds_ok = not rec["rounds"] or rec["rounds"][-1]["lost"] == 0
    if not rounds_ok or rec["check_differences"]:
        raise SystemExit("the fill didn't hold, or figures differ from the panel's own: see record.json")
    return rec


def site_bucket():
    k, s = os.environ.get("R2_SITE_ACCESS_KEY_ID", ""), os.environ.get("R2_SITE_SECRET_ACCESS_KEY", "")
    if not k or not s:
        raise SystemExit("R2_SITE_ACCESS_KEY_ID and R2_SITE_SECRET_ACCESS_KEY must be set (from GitHub secrets)")
    return r2.R2Bucket(k, s, bucket="nemdata-site")


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) < 2 or argv[0] not in ("prepare", "merge"):
        raise SystemExit(__doc__)
    if argv[0] == "prepare":
        prepare(site_bucket(), argv[1], argv[2] if len(argv) > 2 and argv[2] else None)
    else:
        merge(site_bucket(), argv[1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
