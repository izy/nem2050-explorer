"""AEMO's past pre-dispatch forecasts of price and demand beside what happened, by region and month.

    look 2026-11                lists the month's folders in AEMO's monthly archive and prints the names and sizes of the
                                pre-dispatch files, nothing else
    months 2025-12..2026-11     each month's forecasts/<region>/<month>.json: for every half hour, the actual price and demand,
                                and AEMO's forecast of each at 1, 4, 12 and 24 hours ahead

A month's file ends with what its last forecasts said about the first hours of the next month (next_month), so the next month
can be built without reading this one's archive files again. Where the month before the first one asked for has no file, its
archive files are read for those hours alone.

The private bucket doesn't have pre-dispatch, so this reads AEMO's monthly archive on NEMWEB: one request at a time, 2 s
apart, with the project's User-Agent. The first refusal (401, 403 or 429) stops the run, and nothing is tried twice. No
request is made in the project's quiet hours. Run it as one job, never split over several.
"""
from __future__ import annotations

import csv
import io
import os
import re
import time
from datetime import datetime, time as clock, timedelta, timezone
from urllib.error import HTTPError

from aemo import aemocsv, nemweb, schema

from .. import build

PREFIX = ("forecasts/",)
MONTH = re.compile(r"^20\d{2}-(0[1-9]|1[0-2])$")
BRISBANE = timezone(timedelta(hours=10))
PAUSE = 2.0
# Brisbane time. Each starts 15 minutes early, so a download that has begun is over before the quiet time itself (00:45 to
# 03:45, and 06:30 to 07:30 while the daily update reads AEMO).
QUIET = ((clock(0, 30), clock(3, 45)), (clock(6, 15), clock(7, 30)))


class Stopped(SystemExit):
    """The run ends here and nothing more is asked of AEMO."""


class Archive:
    """AEMO's monthly archive, asked politely."""

    def __init__(self, get=None, download=None, now=None, sleep=time.sleep):
        self._get = get or (lambda url: nemweb.get(url, tries=1))
        self._download = download or (lambda url, path: nemweb.download(url, path, tries=1))
        self.now, self.sleep, self.asked = now or (lambda: datetime.now(BRISBANE)), sleep, 0

    def _ask(self, what, *args):
        t = self.now().time()
        if any(a <= t < b for a, b in QUIET):
            raise Stopped(f"quiet hours: no request to AEMO at {t:%H:%M} Brisbane time; run it again later")
        if self.asked:
            self.sleep(PAUSE)
        self.asked += 1
        try:
            return what(*args)
        except nemweb.Refused as e:
            raise Stopped(f"AEMO refused a request (HTTP {e.code}): stopped") from None
        except (HTTPError, RuntimeError) as e:
            raise Stopped(f"a request to AEMO failed, not tried again: {e}") from None

    def list(self, url: str) -> list[nemweb.Listed]:
        return nemweb.list_folder(url, lambda u: self._ask(self._get, u))

    def download(self, url: str, path: str) -> int:
        return self._ask(self._download, nemweb.quote_path(url), path)


def folders(archive: Archive, month: str) -> list[nemweb.Listed]:
    """The month's folders that could hold pre-dispatch: the main one, and any named for pre-dispatch."""
    y, m = int(month[:4]), int(month[5:])
    parent = nemweb.mmsdm_month_url(schema.catalog()["mmsdm"]["base"], y, m)[: -len("DATA/")]
    return [f for f in archive.list(parent) if f.size is None and (f.name.strip("/").upper() == "DATA" or "PREDISP" in f.name.upper())]


def folder_url(f: nemweb.Listed) -> str:
    return f.url if f.url.endswith("/") else f.url + "/"


def look(archive: Archive, month: str) -> str:
    found = folders(archive, month)
    print(f"{month}: folders {', '.join(f.name for f in found) or 'none found'}")
    n = 0
    for folder in found:
        files = [f for f in archive.list(folder_url(folder)) if f.size is not None]
        match = sorted((f for f in files if "PREDISP" in f.name.upper()), key=lambda f: f.name)
        n += len(match)
        print(f"{folder.name}: {len(files)} files, {len(match)} of pre-dispatch")
        for f in match:
            print(f"  {f.name}  {f.size:,} bytes")
    return f"{n} files of pre-dispatch listed, {archive.asked} requests"


# ---- the forecasts ----
AHEAD = (1, 4, 12, 24)      # hours
TABLES = {"price": ("PREDISPATCHPRICE", "RRP", 2), "demand": ("PREDISPATCHREGIONSUM", "TOTALDEMAND", 1)}   # table, column, decimals
HALF = 1800
EPOCH = datetime(2000, 1, 1)
MOST_MONTHS = 14
METHOD = ("AEMO runs its pre-dispatch forecast every half hour, on the half hour, and publishes it a few minutes later. Each run gives a price and a "
          "demand for every half hour from its own start to 4 am at the end of the last trading day it covers. A forecast N hours ahead is from the run "
          "that started N hours before the half hour began or, where AEMO's archive lacks that run, from the newest one before it (older_run_used "
          "counts those). Null: no run that old covers the half hour. Runs reach 16 to 40 hours ahead, so 24 hours ahead there are none for half "
          "hours from 4 am to about midday. Actual: the average of the six 5-minute figures in the half hour; null where any of the six is missing.")
SOURCE = "AEMO NEMWEB, monthly archive: PREDISPATCHPRICE, PREDISPATCHREGIONSUM (every run); DISPATCHPRICE, DISPATCHREGIONSUM"
LICENCE = "Forecasts are AEMO's figures as published. Actual figures are our half-hour averages of AEMO's 5-minute figures, under CC BY 4.0."


def shift(month: str, n: int) -> str:
    k = int(month[:4]) * 12 + int(month[5:]) - 1 + n
    return f"{k // 12}-{k % 12 + 1:02d}"


def month_range(words: str) -> list[str]:
    a, _, b = words.partition("..")
    if not (MONTH.match(a) and MONTH.match(b)) or b < a:
        raise SystemExit("months: YYYY-MM..YYYY-MM")
    out = [a]
    while out[-1] < b:
        out.append(shift(out[-1], 1))
    if len(out) > MOST_MONTHS:
        raise SystemExit(f"at most {MOST_MONTHS} months a run")
    return out


def half_hour(t: datetime) -> int:
    """A time on the half hour as a whole number."""
    s = int((t - EPOCH).total_seconds())
    if s % HALF:
        raise SystemExit("a pre-dispatch time that isn't on the half hour")
    return s // HALF


def first_of(month: str) -> int:
    return half_hour(datetime.strptime(month, "%Y-%m"))


def run_start(seq: str) -> int:
    """When a run started, from AEMO's number for it: the trading day (from 4 am), then which half hour of it, 01 to 48."""
    return half_hour(datetime.strptime(seq[:8], "%Y%m%d")) + 8 + int(seq[8:10]) - 1


def rows(path: str, name: str, column: str):
    """(run, attempt, region, half hour's end, value) for each row of a table, read a line at a time."""
    ends: dict[str, int] = {}
    starts: dict[str, int] = {}
    with open(path, "rb") as fh:
        for _, stream in aemocsv.iter_members(fh, name):
            at = None
            for row in csv.reader(io.TextIOWrapper(stream, encoding="latin-1", newline="")):
                if not row:
                    continue
                if row[0] == "I":
                    names = [c.strip().upper() for c in row]
                    need = ("PREDISPATCHSEQNO", "RUNNO", "REGIONID", "INTERVENTION", "DATETIME", column)
                    at = [names.index(c) for c in need] if all(c in names for c in need) else None
                elif row[0] == "D" and at:
                    seq, attempt, region, intervention, end, value = (row[i] for i in at)
                    if region not in build.REGIONS or intervention.strip() not in ("0", "0.0") or value == "":
                        continue
                    if seq not in starts:
                        starts[seq] = run_start(seq)
                    if end not in ends:
                        ends[end] = half_hour(datetime.strptime(end, "%Y/%m/%d %H:%M:%S"))
                    yield starts[seq], int(float(attempt or 0)), build.REGIONS[region], ends[end], float(value)


class Newest:
    """For each region, distance ahead and half hour (by its end): the newest run old enough, and what it said."""

    def __init__(self, decimals: int):
        self.best: dict[tuple[str, int], dict[int, tuple[int, int, float]]] = {(r, h): {} for r in build.REGIONS.values() for h in AHEAD}
        self.firsts: dict[int, int] = {}
        self.decimals, self.rows = decimals, 0

    def add(self, start: int, attempt: int, region: str, end: int, value: float) -> None:
        self.rows += 1
        if end < self.firsts.get(start, end + 1):
            self.firsts[start] = end
        for h in AHEAD:
            if end - 1 - start < 2 * h:
                break
            held = self.best[(region, h)]
            old = held.get(end)
            if old is None or (start, attempt) > old[:2]:
                held[end] = (start, attempt, round(value, self.decimals))

    def check(self) -> None:
        """A run's first half hour begins when the run does: if not, its number has been read wrongly."""
        fits = sum(1 for s, e in self.firsts.items() if e == s + 1)
        if not self.firsts or any(e <= s for s, e in self.firsts.items()) or fits < 0.9 * len(self.firsts):
            raise SystemExit(f"the runs' numbers don't fit their times: {fits} of {len(self.firsts)} do")

    def carry(self, region: str, first: int) -> dict:
        """What the runs so far said about the half hours from `first` on: {ahead: [[value, hours ahead it was] or null, ...]}."""
        out = {}
        for h in AHEAD:
            held = self.best[(region, h)]
            last = max((e for e in held if e > first), default=first)
            out[str(h)] = [[held[e][2], (e - 1 - held[e][0]) / 2] if e in held else None for e in range(first + 1, last + 1)]
        return out

    def take(self, region: str, first: int, carried: dict) -> None:
        """What the month before said, wherever this month has no newer run."""
        for h in AHEAD:
            held = self.best[(region, h)]
            for e, x in enumerate(carried.get(str(h)) or [], first + 1):
                if x and (e not in held or held[e][0] < e - 1 - round(2 * x[1])):
                    held[e] = (e - 1 - round(2 * x[1]), 0, x[0])


def archive_files(archive: Archive, month: str) -> dict[str, list[nemweb.Listed]]:
    """The month's files of every run, for price and for demand (in parts, where AEMO splits them)."""
    y, m = int(month[:4]), int(month[5:])
    folder = nemweb.mmsdm_month_url(schema.catalog()["mmsdm"]["base"], y, m)[: -len("DATA/")] + "PREDISP_ALL_DATA/"
    out: dict[str, list[nemweb.Listed]] = {k: [] for k in TABLES}
    for f in archive.list(folder):
        table = nemweb.mmsdm_table_of(f.name)
        for k, (want, _, _) in TABLES.items():
            if f.size is not None and table and table[0] in (want, f"{want}#ALL"):
                out[k].append(f)
    for k, files in out.items():
        if not files:
            raise SystemExit(f"{month}: no {TABLES[k][0]} file in the archive's folder of every run")
        files.sort(key=lambda f: f.name)
    return out


def read_month(ctx, archive: Archive, month: str) -> dict[str, Newest]:
    out = {}
    for k, files in archive_files(archive, month).items():
        _, column, decimals = TABLES[k]
        got = out[k] = Newest(decimals)
        size = 0
        for f in files:
            path = os.path.join(ctx.store, "archive.zip")
            size += archive.download(f.url, path)
            try:
                for row in rows(path, f.name, column):
                    got.add(*row)
            finally:
                os.remove(path)
        got.check()
        print(f"{month} {k}: {len(files)} file(s), {size / 1e6:.1f} MB, {got.rows} rows, {len(got.firsts)} runs", flush=True)
    return out


def happened(ctx, region: str, month: str) -> dict[str, list]:
    """Each half hour's average price and demand, from the site's day files."""
    out: dict[str, list] = {k: [] for k in TABLES}
    d = datetime.strptime(month, "%Y-%m")
    while f"{d:%Y-%m}" == month:
        doc = ctx.site.get(f"day/{region}/{d:%Y-%m-%d}.json") or {}
        for k, (_, _, decimals) in TABLES.items():
            v = doc.get(k) or []
            for i in range(48):
                six = v[i * 6:i * 6 + 6]
                out[k].append(round(sum(six) / 6, decimals) if len(six) == 6 and None not in six else None)
        d += timedelta(days=1)
    return out


def document(ctx, region: str, month: str, got: dict[str, Newest], now: datetime) -> dict:
    first, end = first_of(month), first_of(shift(month, 1))
    actual = happened(ctx, region, month)
    doc = {"region": next(a for a, r in build.REGIONS.items() if r == region), "month": month, "time": build.TIME_NOTE, "interval_minutes": 30,
           "first_interval_end": f"{month}-01T00:30", "half_hours": end - first, "hours_ahead": list(AHEAD)}
    older = {}
    for k in TABLES:
        held = {h: got[k].best[(region, h)] for h in AHEAD}
        doc[k] = {"actual": actual[k], "forecast": {str(h): [held[h][e][2] if e in held[h] else None for e in range(first + 1, end + 1)] for h in AHEAD}}
        older[k] = {str(h): sum(1 for e in range(first + 1, end + 1) if e in held[h] and e - 1 - held[h][e][0] > 2 * h) for h in AHEAD}
    return {**doc, "older_run_used": older, "next_month": {k: got[k].carry(region, end) for k in TABLES},
            "units": "$/MWh for price, MW for demand (AEMO's scheduled demand)", "method": METHOD, "source": SOURCE, "credit": build.CREDIT,
            "licence": LICENCE, "built_at": f"{now.astimezone(timezone.utc):%Y-%m-%dT%H:%M:%S+00:00}"}


def months(ctx, archive: Archive, wanted: list[str]) -> str:
    regions, before = list(build.REGIONS.values()), shift(wanted[0], -1)
    carried = {r: (ctx.site.get(f"forecasts/{r}/{before}.json") or {}).get("next_month") for r in regions}
    if not all(carried.values()):
        got = read_month(ctx, archive, before)
        carried = {r: {k: got[k].carry(r, first_of(wanted[0])) for k in TABLES} for r in regions}
    for month in wanted:
        got = read_month(ctx, archive, month)
        for r in regions:
            for k in TABLES:
                got[k].take(r, first_of(month), carried[r][k])
        docs = {r: document(ctx, r, month, got, archive.now()) for r in regions}
        for r, doc in docs.items():
            if all(v is None for v in doc["price"]["actual"]) or all(v is None for v in doc["price"]["forecast"]["1"]):
                raise SystemExit(f"{month} {r}: nothing to compare, so the month isn't written")
        for r, doc in docs.items():
            ctx.site.put(f"forecasts/{r}/{month}.json", doc)
        carried = {r: docs[r]["next_month"] for r in regions}
        gaps = {k: [sum(d[k]["actual"].count(None) for d in docs.values())] + [sum(d[k]["forecast"][str(h)].count(None) for d in docs.values()) for h in AHEAD] for k in TABLES}
        older = {k: [sum(d["older_run_used"][k][str(h)] for d in docs.values()) for h in AHEAD] for k in TABLES}
        print(f"{month}: written; half hours with no figure (actual, then {', '.join(map(str, AHEAD))} h ahead): {gaps}; from an older run: {older}", flush=True)
    return f"{len(wanted)} months, {archive.asked} requests to AEMO"


def run(ctx, archive: Archive | None = None) -> str:
    if ctx.shard[1] != 1:
        raise SystemExit("run this as one job (shards: 1): one request to AEMO at a time")
    archive = archive or Archive()
    if len(ctx.args) == 2 and ctx.args[0] == "look" and MONTH.match(ctx.args[1]):
        return look(archive, ctx.args[1])
    if len(ctx.args) == 2 and ctx.args[0] == "months":
        return months(ctx, archive, month_range(ctx.args[1]))
    raise SystemExit("words: look YYYY-MM, or months YYYY-MM..YYYY-MM")
