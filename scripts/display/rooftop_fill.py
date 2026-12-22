"""Rooftop solar for days that ended before the data site's collectors began keeping it: a one-off job, started by hand.

It fills the collectors' own day files (_collect/rooftop/<date>.json, nemdata/src/today.js), which the builds read
(build.collected_rooftop) until AEMO's monthly archive has the days. First AEMO's weekly bundles (a week of measurement-based
half-hour files, zips in a zip), then the half-hour files still in its folder, newest first; the satellite estimate only for a
half hour where the measurement-based one has a blank. It fills blanks and never changes a figure that is there.

AEMO: one file at a time, a pause between, the project's own user-agent. A refusal (401, 403 or 429) stops it for good; a file
that fails is left and counted, not asked for again. It does nothing while the live panel or the collectors are switched off, or
AEMO has refused anything. The log gives counts, days and times, never AEMO's figures.

    rec = run(site_bucket, "2026-12-01", "2026-12-22")
"""
from __future__ import annotations

import csv
import io
import json
import re
import time
from datetime import date, datetime, timedelta, timezone

from aemo import aemocsv, nemweb

from . import build

FOLDER, WEEKS = nemweb.HOST + "Reports/Current/ROOFTOP_PV/ACTUAL/", nemweb.HOST + "Reports/Archive/ROOFTOP_PV/ACTUAL/"
HALVES, KINDS, SHORTS = 48, ("measurement", "satellite"), tuple(build.REGIONS.values())
NAME = re.compile(r"PUBLIC_ROOFTOP_PV_ACTUAL_(MEASUREMENT|SATELLITE)_(\d{12})\d{2}_\d+\.zip$", re.I)
WEEK = re.compile(r"PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_(\d{8})(?:_\d+)?\.zip$", re.I)
# The collectors run from 3 minutes 47 seconds past each 5-minute mark, for up to about a minute and a half, and read and write the same
# files: this job writes only between these seconds past a mark.
SAFE = (45, 205)
FAILURES = 5   # in a row: stop


def key(day: date) -> str:
    return f"{build.COLLECTED}rooftop/{day.isoformat()}.json"


def blank(day: date) -> dict:
    return {"date": day.isoformat(), **{k: {r: [None] * HALVES for r in SHORTS} for k in KINDS}}


def slot(end: datetime) -> tuple[date, int]:
    """The day a half hour belongs to and its place in it (0 to 47), from its end."""
    start = end - timedelta(minutes=30)
    return start.date(), start.hour * 2 + start.minute // 30


def read_file(data: bytes, name: str) -> list[tuple[str, date, int, dict[str, float]]]:
    """[(kind, day, half hour, {region: MW})] from a half-hour file, or from every one in a weekly bundle."""
    out = []
    for _member, stream in aemocsv.iter_members(data, name):
        at, got = {}, {}
        for row in csv.reader(io.TextIOWrapper(stream, encoding="latin-1", newline="")):
            if row[:3] == ["I", "ROOFTOP", "ACTUAL"]:
                at = {c.strip().upper(): k for k, c in enumerate(row)}
            elif row[:3] == ["D", "ROOFTOP", "ACTUAL"] and at and row[at["REGIONID"]] in build.REGIONS:
                k = (row[at["TYPE"]].strip().lower(), *slot(datetime.strptime(row[at["INTERVAL_DATETIME"]], "%Y/%m/%d %H:%M:%S")))
                mw = got.setdefault(k, {})
                if row[at["POWER"]].strip() != "":
                    mw[build.REGIONS[row[at["REGIONID"]]]] = float(row[at["POWER"]])
        out += [(*k, mw) for k, mw in got.items() if k[0] in KINDS]
    return out


def lacking(doc: dict, i: int) -> bool:
    return any(doc["measurement"][r][i] is None and doc["satellite"][r][i] is None for r in SHORTS)


class Fill:
    def __init__(self, bucket, first: date, last: date, fetch, pace: float, sleep, now):
        self.bucket, self.fetch, self.pace, self.sleep, self.now = bucket, fetch, pace, sleep, now
        self.days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
        self.held = {d: self.load(d) for d in self.days}     # what the bucket has
        self.new: dict[date, list] = {}                      # read and not written yet: day -> [(kind, half hour, {region: MW})]
        self.rec = {"days": [first.isoformat(), last.isoformat()], "requests": 0, "bundles": 0, "files": 0, "failed": [], "refused": None, "stopped": None,
                    "filled": 0, "same_as_held": 0, "differ_from_held": 0, "missing_before": sum(lacking(self.held[d], i) for d in self.days for i in range(HALVES))}
        self.in_a_row = 0

    def load(self, day: date) -> dict:
        try:
            doc = json.loads(self.bucket.get_bytes(key(day)))
        except Exception:  # noqa: BLE001 - none yet
            return blank(day)
        base = blank(day)
        return {**doc, **{k: {r: (doc.get(k) or {}).get(r) or base[k][r] for r in SHORTS} for k in KINDS}}

    def ask(self, url: str) -> bytes | None:
        if self.rec["requests"]:
            self.sleep(self.pace)
        self.rec["requests"] += 1
        try:
            data = self.fetch(url)
        except nemweb.Refused as e:
            self.rec["refused"] = {"url": url, "code": e.code}
            raise
        except Exception as e:  # noqa: BLE001 - left, and counted
            self.rec["failed"].append([url.rsplit("/", 1)[-1] or "listing", type(e).__name__])
            self.in_a_row += 1
            return None
        self.in_a_row = 0
        return data

    def take(self, rows) -> None:
        """Into self.held, where there is no figure; noted for the bucket."""
        for kind, day, i, mw in rows:
            if day not in self.held:
                continue
            for r, v in mw.items():
                was = self.held[day][kind][r][i]
                if was is None:
                    self.held[day][kind][r][i] = v
                    self.new.setdefault(day, []).append((kind, i, r, v))
                else:
                    self.rec["same_as_held" if abs(was - v) < 0.001 else "differ_from_held"] += 1

    def safe(self) -> float:
        """Seconds to wait before writing: 0 inside SAFE."""
        t = self.now().timestamp() % 300
        return 0 if SAFE[0] <= t <= SAFE[1] else (SAFE[0] - t) % 300

    def write(self, wait: bool) -> None:
        for day in sorted(self.new):
            if self.safe():
                if not wait:
                    return
                self.sleep(self.safe())
            doc = self.load(day)   # as it is now: the collectors may have added to it
            for kind, i, r, v in self.new.pop(day):
                if doc[kind][r][i] is None:
                    doc[kind][r][i] = v
                    self.rec["filled"] += 1
            doc["updated_at"] = self.now().astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            self.bucket.put_bytes(key(day), (json.dumps(doc, separators=(",", ":")) + "\n").encode())

    def run(self, most: int | None) -> None:
        room = lambda: (most is None or self.rec["requests"] < most) and self.in_a_row < FAILURES  # noqa: E731
        todo = lambda: [(d, i) for d in reversed(self.days) for i in reversed(range(HALVES)) if lacking(self.held[d], i)]  # noqa: E731
        listing = self.ask(WEEKS)
        for f in sorted(nemweb.parse_listing(listing.decode("utf-8", "replace"), WEEKS), key=lambda f: f.name) if listing else []:
            m = WEEK.match(f.name)
            start = m and datetime.strptime(m[1], "%Y%m%d").date()
            if start and room() and any(start - timedelta(days=1) <= d <= start + timedelta(days=6) for d, _ in todo()):
                data = self.ask(f.url)
                if data:
                    self.rec["bundles"] += 1
                    self.take(read_file(data, f.name))
        print(f"{self.rec['bundles']} weekly bundles; {len(todo())} half hours to go", flush=True)
        self.write(wait=True)
        listing = self.ask(FOLDER) if todo() else None
        names: dict[tuple[str, date, int], tuple[str, str]] = {}
        for f in nemweb.parse_listing(listing.decode("utf-8", "replace"), FOLDER) if listing else []:
            m = NAME.match(f.name)
            if m:   # the time in a name is 30 minutes after the end of the half hour inside
                k = (m[1].lower(), *slot(datetime.strptime(m[2], "%Y%m%d%H%M") - timedelta(minutes=30)))
                names[k] = max(names.get(k, ("", "")), (f.name, f.url))
        for day, i in todo():
            for kind in KINDS:
                if not lacking(self.held[day], i) or (kind, day, i) not in names or not room():
                    continue
                name, url = names[(kind, day, i)]
                data = self.ask(url)
                if not data:
                    break   # not the satellite one in its place: that is for a blank in this one
                self.rec["files"] += 1
                self.take([x for x in read_file(data, name) if x[:3] == (kind, day, i)])
            if self.rec["files"] % 50 == 49:
                print(f"{self.rec['files']} files; {len(todo())} half hours to go", flush=True)
            self.write(wait=False)
            if not room():
                self.rec["stopped"] = "after failures in a row" if self.in_a_row >= FAILURES else "at the number of requests allowed"
                break


def held_back(bucket) -> str | None:
    """Why AEMO mustn't be asked now, or None."""
    def doc(k):
        try:
            return json.loads(bucket.get_bytes(k))
        except Exception:  # noqa: BLE001 - not there
            return {}
    live, ours = doc("live/status.json"), doc(f"{build.COLLECTED}status.json")
    if doc("live/off.json") or doc(f"{build.COLLECTED}off.json") or live.get("off"):
        return "the live panel or the collectors are switched off"
    if live.get("paused") or ours.get("stopped") or doc("status.json").get("aemo_refusal"):
        return "AEMO has refused a request"
    return None


def run(bucket, first: str, last: str, fetch=None, pace: float = 2.0, most: int | None = None, sleep=time.sleep, now=lambda: datetime.now(timezone.utc)) -> dict:
    why = held_back(bucket)
    if why:
        return {"stopped": why, "requests": 0, "refused": None}
    if pace < 1:
        raise SystemExit("at least a second between requests")
    f = Fill(bucket, date.fromisoformat(first), date.fromisoformat(last), fetch or (lambda url: nemweb.get(url, tries=1)), pace, sleep, now)
    try:
        f.run(most)
    except nemweb.Refused:
        f.rec["stopped"] = "AEMO refused a request"
    finally:
        f.write(wait=True)
    after = {d: Fill.load(f, d) for d in f.days}
    f.rec["missing_after"] = sum(lacking(after[d], i) for d in f.days for i in range(HALVES))
    f.rec["whole_days"] = [d.isoformat() for d in f.days if not any(lacking(after[d], i) for i in range(HALVES))]
    return f.rec
