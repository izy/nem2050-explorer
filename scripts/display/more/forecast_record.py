"""AEMO's past pre-dispatch forecasts of price and demand beside what happened, by region and month.

    look 2026-11    lists the month's folders in AEMO's monthly archive and prints the names and sizes of the pre-dispatch
                    files, nothing else

The private bucket doesn't have pre-dispatch, so this reads AEMO's monthly archive on NEMWEB: one request at a time, 2 s
apart, with the project's User-Agent. The first refusal (401, 403 or 429) stops the run, and nothing is tried twice. No
request is made in the project's quiet hours. Run it as one job, never split over several.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, time as clock, timedelta, timezone

from aemo import nemweb, schema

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


def run(ctx, archive: Archive | None = None) -> str:
    if ctx.shard[1] != 1:
        raise SystemExit("run this as one job (shards: 1): one request to AEMO at a time")
    archive = archive or Archive()
    if len(ctx.args) == 2 and ctx.args[0] == "look" and MONTH.match(ctx.args[1]):
        return look(archive, ctx.args[1])
    raise SystemExit("words: look YYYY-MM")
