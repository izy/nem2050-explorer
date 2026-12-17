"""AEMO's price-setter files: fetching them politely from NEMWEB's NEMDE archive.

AEMO publishes, in its NEMDE archive, one zip a day (NemPriceSetter_YYYYMMDD_xml.zip) holding an XML
file for each 5-minute interval, naming the offers its dispatch engine records as setting each
region's price. A month is about 10 to 13 MB, published 2 to 6 weeks after the month ends. The same
folders hold the dispatch engine's full outputs (150 to 180 MB a day), which are never fetched.

The fetching side uses the standard library only, for a small machine without DuckDB or boto3:
  - the same User-Agent as every other job (nemweb.USER_AGENT);
  - downloads held to an average rate (default 250 kB/s), 2 s between files;
  - the first refusal (HTTP 401, 403 or 429) stops everything; nothing retries it;
  - before each file, the clock: no request in the fetching machine's quiet hours (from 00:45 to 03:45
    Brisbane) or around the daily AEMO update (06:30 to 07:30); and before each month, `busy()`: no
    request while any other job that talks to AEMO is running. Either stops the run cleanly, and a
    later run carries on from the months already done.

    months = list_months(get)                  # every month folder AEMO still publishes
    fetch_month("2026-11", out_dir, ...)       # that month's price-setter zips, with a manifest
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone

from . import handoff, nemweb

NEMDE = nemweb.HOST + "Data_Archive/Wholesale_Electricity/NEMDE/"
FILE = re.compile(r"^NemPriceSetter_(\d{8})_xml\.zip$", re.I)
YEAR = re.compile(r"^(\d{4})$")
MONTH_DIR = re.compile(r"^NEMDE_(\d{4})_(\d{2})$", re.I)
MARKET = handoff.MARKET
# Brisbane clock windows with no request: the fetching machine's quiet hours (its own start at 00:55,
# with 10 minutes' margin), and around the daily AEMO update's 6:41 am start.
NO_REQUESTS = (((0, 45), (3, 45)), ((6, 30), (7, 30)))


class Stop(Exception):
    """Stop the run cleanly (a quiet window, or another AEMO job running); a later run carries on."""


def month_folder(month: str) -> str:
    y, m = month[:4], month[5:7]
    return f"{NEMDE}{y}/NEMDE_{y}_{m}/NEMDE_Market_Data/NEMDE_Files/"


def window(now: datetime) -> str | None:
    t = now.astimezone(MARKET)
    hm = (t.hour, t.minute)
    for start, end in NO_REQUESTS:
        if start <= hm < end:
            return f"no requests from {start[0]:02d}:{start[1]:02d} to {end[0]:02d}:{end[1]:02d} Brisbane"
    return None


def list_months(get=nemweb.get, pause: float = 2.0, sleep=time.sleep) -> list[str]:
    """Every month folder in the NEMDE archive, oldest first (one listing per year, plus the root, with
    a pause between listings as between files)."""
    years = sorted(f.name.strip("/") for f in nemweb.list_folder(NEMDE, get) if YEAR.match(f.name.strip("/")))
    out = []
    for y in years:
        sleep(pause)
        for f in nemweb.list_folder(f"{NEMDE}{y}/", get):
            m = MONTH_DIR.match(f.name.strip("/"))
            if m:
                out.append(f"{m.group(1)}-{m.group(2)}")
    return sorted(set(out))


def list_month(month: str, get=nemweb.get) -> list[nemweb.Listed]:
    return sorted((f for f in nemweb.list_folder(month_folder(month), get) if FILE.match(f.name)), key=lambda f: f.name)


def fetch_month(month: str, out_dir: str, *, get=nemweb.get, fetch_file=handoff.download, rate: float = 250_000,
                pause: float = 2.0, throttle: handoff.Throttle | None = None, now=lambda: datetime.now(timezone.utc),
                sleep=time.sleep, busy=lambda: None) -> dict:
    """One month's price-setter zips into out_dir/<month>/, with manifest.json (name, AEMO's listed size and
    date, bytes, SHA-256). Files already there at their listed size are kept. Returns the month's record."""
    dest = os.path.join(out_dir, month)
    os.makedirs(dest, exist_ok=True)
    down = throttle or handoff.Throttle(rate)
    rec = {"month": month, "folder": month_folder(month), "user_agent": nemweb.USER_AGENT, "files": [],
           "refused": None, "stopped": None, "complete": False}
    try:
        why = window(now()) or busy()
        if why:
            raise Stop(why)
        listed = list_month(month, get)
        rec["listed"] = len(listed)
        for i, f in enumerate(listed):
            path = os.path.join(dest, f.name)
            entry = {"name": f.name, "day": FILE.match(f.name).group(1), "listed_bytes": f.size,
                     "aemo_time": f.when.isoformat() if f.when else None}
            if os.path.exists(path) and os.path.getsize(path) == f.size:
                with open(path, "rb") as fh:
                    entry.update(status="already here", bytes=f.size, sha256=hashlib.sha256(fh.read()).hexdigest())
                rec["files"].append(entry)
                continue
            why = window(now())
            if why:
                raise Stop(why)
            if i:
                sleep(pause)
            size, sha = fetch_file(f.url, path, down)
            if f.size is not None and size != f.size:
                raise RuntimeError(f"{f.name}: {size} bytes, listed {f.size}")
            entry.update(status="fetched", bytes=size, sha256=sha)
            rec["files"].append(entry)
        rec["complete"] = True
    except nemweb.Refused as e:
        rec["refused"] = {"url": e.url, "code": e.code, "at": now().isoformat(timespec="seconds")}
    except Stop as e:
        rec["stopped"] = str(e)
    rec["bytes"] = sum(f.get("bytes", 0) for f in rec["files"])
    with open(os.path.join(dest, "manifest.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
    return rec


def fetch(months: list[str], out_dir: str, *, deadline: datetime | None = None, **kw) -> dict:
    """Months in turn, until one is refused (everything stops), a window or another AEMO job stops the
    run, or the deadline passes. Returns the run record."""
    now = kw.get("now", lambda: datetime.now(timezone.utc))
    throttle = kw.pop("throttle", None) or handoff.Throttle(kw.pop("rate", 250_000))
    run = {"months": {}, "refused": None, "stopped": None, "started": now().isoformat(timespec="seconds")}
    for month in months:
        if deadline and now() >= deadline:
            run["stopped"] = "deadline"
            break
        rec = fetch_month(month, out_dir, throttle=throttle, **kw)
        run["months"][month] = {k: rec[k] for k in ("complete", "refused", "stopped", "bytes")} | {"files": len(rec["files"])}
        if rec["refused"]:
            run["refused"] = {"month": month, **rec["refused"]}
            break
        if rec["stopped"]:
            run["stopped"] = rec["stopped"]
            break
    run["finished"] = now().isoformat(timespec="seconds")
    run["bytes_down"] = throttle.total
    return run
