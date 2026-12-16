"""Save AEMO's perishable NEMWEB reports before AEMO deletes them (the first step of aemo-daily).

Some public NEMWEB reports are kept only for days or weeks and are not in AEMO's monthly
archive (MMSDM): market notices (about 60 days; the archive stopped carrying them after July
2024), network outage snapshots (7 days), metered generation (about 13 months), the rolling
12-month file of 5-minute operational demand (1 day), CDEII emissions files and others. This
script lists each source folder, downloads the files not already saved (according to the
manifests of earlier runs) and writes one zip per source for this run, plus an updated
manifest. aemo-daily copies them to the private R2 bucket as raw/<source>/<YYYY-MM>/<zip> and
raw/manifest/<YYYY-MM>.csv. The ops repo's own copy of this script keeps a second, independent
copy in a private release there (the plan's backup).

Standard library only. One run is safe to kill and repeat: nothing is uploaded until the
workflow's upload step, and a repeat run fetches only what is still missing.

If NEMWEB refuses a download (HTTP 401, 403 or 429) the script stops at once, keeps what it
already has and exits 3. It never tries to get round a refusal.

    python3 -I scripts/aemo_perishable.py --state STATE_DIR --out OUT_DIR [--budget-seconds 600]
        [--only market_notice,network] [--max-files N] [--dry-run]

STATE_DIR holds earlier manifests (any number of *.csv files: the bucket's raw/manifest/ for the
last three months). OUT_DIR receives <source>_<stamp>.zip files, manifest.csv (this month's
manifest: earlier rows of this month plus this run's) and run-record.json.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

BASE = "https://nemweb.com.au/Reports/Current/"
USER_AGENT = "nem2050-explorer/aemo-perishable (+https://github.com/izy/nem2050-explorer)"
MARKET_TZ = timezone(timedelta(hours=10))  # AEST, no daylight saving: NEMWEB's own clock
REFUSED = {401, 403, 429}
MANIFEST_FIELDS = ["source", "file_name", "listed_bytes", "listed_at", "bytes", "sha256", "asset", "saved_at"]


@dataclass(frozen=True)
class Source:
    """One NEMWEB folder to save, and which of its files to keep."""

    name: str
    folder: str
    pattern: str  # regex on the file name
    keep: str = "all"  # all | first_per_6h | first_per_week | recent_60d
    why: str = ""


# Order matters: the most perishable first, so a time budget or a refusal loses the least.
SOURCES = [
    Source("market_notice", "Market_Notice/", r"^NEMITWEB1_MKTNOTICE_\d{8}\.R\d+$", "all",
           "Market notices: about 60 days on NEMWEB; not in the monthly archive since July 2024."),
    Source("network", "Network/", r"^PUBLIC_NETWORK_\d{14}_\d+\.zip$", "first_per_6h",
           "Network outage snapshots: 7 days on NEMWEB. Four a day kept (the archive has the monthly table)."),
    Source("actual_gen", "Next_Day_Actual_Gen/", r"^PUBLIC_NEXT_DAY_ACTUAL_GEN_\d{8}_\d+\.zip$", "all",
           "Metered generation: about 13 months on NEMWEB; not in the monthly archive."),
    Source("op_demand_5min", "Operational_Demand/ACTUAL_5MIN/", r"^PUBLIC_ACTUAL_OPERATIONAL_DEMAND_5MIN_\d{12}_\d{14}\.zip$",
           "first_per_week",
           "5-minute operational demand: each file holds the last 12 months; files kept 1 day. One a week kept."),
    Source("cdeii", "CDEII/", r"^CO2EII_.*\.CSV$", "all",
           "Emissions intensity and each unit's fuel and emission factor: only the latest files are kept."),
    Source("hist_demand", "HistDemand/", r"^PUBLIC_HISTDEMAND_\d{8}_\d+\.zip$", "all",
           "Historical demand summary: about 60 days on NEMWEB."),
    Source("high_impact_outages", "HighImpactOutages/", r"^.*High_Impact_Outages.*\.(csv|CSV|xlsx)$", "recent_60d",
           "High-impact transmission outage lists: new files only (NEMWEB still holds them back to 2017)."),
]

LISTING_ROW = re.compile(
    r"(\w+day, \w+ \d+, \d{4})\s+(\d+:\d+\s*[AP]M)\s+(&lt;dir&gt;|<dir>|\d+)\s+<A HREF=\"([^\"]+)\">([^<]+)</A>",
    re.I,
)


@dataclass(frozen=True)
class Listed:
    name: str
    href: str
    size: int
    when: datetime  # market time, naive


class Refused(Exception):
    def __init__(self, url: str, code: int):
        super().__init__(f"NEMWEB refused {url} (HTTP {code})")
        self.url, self.code = url, code


def http_get(url: str, timeout: int = 60, tries: int = 3) -> bytes:
    """GET with a named User-Agent. Refusals raise Refused at once; network errors retry twice."""
    last = None
    for attempt in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code in REFUSED:
                raise Refused(url, e.code) from None
            last = e
            if e.code == 404:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"could not fetch {url}: {last}")


def parse_listing(html: str, base_url: str) -> list[Listed]:
    out = []
    for day, clock, size, href, name in LISTING_ROW.findall(html):
        if not size.isdigit():
            continue  # a folder
        when = datetime.strptime(f"{day} {clock}", "%A, %B %d, %Y %I:%M %p")
        url = href if href.startswith("http") else "https://nemweb.com.au" + href if href.startswith("/") else base_url + href
        out.append(Listed(name.strip(), url, int(size), when))
    return out


def name_time(src: Source, f: Listed) -> datetime:
    """The time a file is about, from its name where it has one, else its listing time."""
    m = re.search(r"_(\d{12,14})(?:_|\.)", f.name)
    if m:
        digits = m.group(1)
        return datetime.strptime(digits[:12], "%Y%m%d%H%M")
    m = re.search(r"_(\d{8})(?:_|\.)", f.name)
    if m:
        return datetime.strptime(m.group(1), "%Y%m%d")
    return f.when


def select(src: Source, files: list[Listed], now: datetime) -> list[Listed]:
    files = [f for f in files if re.match(src.pattern, f.name)]
    files.sort(key=lambda f: (name_time(src, f), f.name))
    if src.keep == "all":
        return files
    if src.keep == "recent_60d":
        return [f for f in files if f.when >= now - timedelta(days=60)]
    if src.keep in ("first_per_6h", "first_per_week"):
        seen, keep = set(), []
        for f in files:
            t = name_time(src, f)
            slot = (t.date(), t.hour // 6) if src.keep == "first_per_6h" else tuple(t.isocalendar()[:2])
            if slot not in seen:
                seen.add(slot)
                keep.append(f)
        return keep
    raise ValueError(src.keep)


def key(source: str, name: str, size: int | str, when: datetime | str) -> str:
    when_s = when.strftime("%Y-%m-%dT%H:%M") if isinstance(when, datetime) else when
    return f"{source}|{name}|{size}|{when_s}"


def load_manifests(state_dir: str) -> tuple[set[str], list[dict]]:
    """All keys saved before, and the rows of every manifest found (for this month's copy)."""
    keys, rows = set(), []
    if not state_dir or not os.path.isdir(state_dir):
        return keys, rows
    for root, _, names in os.walk(state_dir):
        for n in sorted(names):
            if not n.endswith(".csv"):
                continue
            with open(os.path.join(root, n), newline="") as fh:
                for r in csv.DictReader(fh):
                    keys.add(key(r["source"], r["file_name"], r["listed_bytes"], r["listed_at"]))
                    rows.append(r)
    return keys, rows


def run(args: argparse.Namespace, fetch=http_get, clock=None) -> int:
    started = time.monotonic()
    now = (clock or (lambda: datetime.now(MARKET_TZ).replace(tzinfo=None)))()
    stamp = now.strftime("%Y-%m-%dT%H%M")
    month = now.strftime("%Y-%m")
    os.makedirs(args.out, exist_ok=True)
    saved_keys, old_rows = load_manifests(args.state)
    this_month_rows = [r for r in old_rows if r.get("saved_at", "").startswith(month)]
    only = set(args.only.split(",")) if args.only else None
    record = {"started_market_time": now.isoformat(timespec="minutes"), "release_month": month, "sources": {},
              "refused": None, "budget_reached": False}
    new_rows: list[dict] = []
    exit_code = 0
    for src in SOURCES:
        if only and src.name not in only:
            continue
        info = {"listed": 0, "selected": 0, "already_saved": 0, "saved": 0, "bytes": 0, "left_for_next_run": 0,
                "asset": None, "oldest": None, "newest": None}
        record["sources"][src.name] = info
        try:
            html = fetch(BASE + src.folder).decode("utf-8", "replace")
        except Refused as e:
            record["refused"] = {"url": e.url, "code": e.code}
            exit_code = 3
            break
        listed = parse_listing(html, BASE + src.folder)
        chosen = select(src, listed, now)
        todo = [f for f in chosen if key(src.name, f.name, f.size, f.when) not in saved_keys]
        info.update(listed=len(listed), selected=len(chosen), already_saved=len(chosen) - len(todo))
        if args.max_files:
            info["left_for_next_run"] += max(0, len(todo) - args.max_files)
            todo = todo[: args.max_files]
        if not todo:
            continue
        asset = f"{src.name}_{stamp}.zip"
        got: dict[str, bytes] = {}
        refused = None
        stop = []  # set once NEMWEB refuses: no new downloads start

        def one(f: Listed):
            if stop or time.monotonic() - started > args.budget_seconds:
                return f, None
            time.sleep(0.25)
            return f, fetch(f.href)

        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(one, f) for f in todo]
            for fut in futures:
                try:
                    f, data = fut.result()
                except Refused as e:
                    refused = refused or e
                    stop.append(True)
                    continue
                except urllib.error.HTTPError:  # 404: listed, then deleted before we got it
                    info["vanished"] = info.get("vanished", 0) + 1
                    continue
                except RuntimeError as e:
                    info.setdefault("errors", []).append(str(e)[:200])
                    exit_code = exit_code or 1
                    continue
                if data is None:
                    if not stop:
                        record["budget_reached"] = True
                    info["left_for_next_run"] += 1
                    continue
                got[f.name] = data
        if got and not args.dry_run:
            with zipfile.ZipFile(os.path.join(args.out, asset), "w") as zf:
                for f in todo:
                    if f.name not in got:
                        continue
                    data = got[f.name]
                    method = zipfile.ZIP_STORED if f.name.lower().endswith(".zip") else zipfile.ZIP_DEFLATED
                    zi = zipfile.ZipInfo(f.name, date_time=f.when.timetuple()[:6])
                    zi.compress_type = method
                    zf.writestr(zi, data)
        for f in todo:
            if f.name not in got:
                continue
            data = got[f.name]
            new_rows.append({
                "source": src.name, "file_name": f.name, "listed_bytes": f.size,
                "listed_at": f.when.strftime("%Y-%m-%dT%H:%M"), "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(), "asset": asset if not args.dry_run else "",
                "saved_at": now.strftime("%Y-%m-%dT%H:%M"),
            })
            info["saved"] += 1
            info["bytes"] += len(data)
        if got:
            info["asset"] = asset if not args.dry_run else None
            times = [name_time(src, f) for f in todo if f.name in got]
            info["oldest"], info["newest"] = min(times).isoformat(), max(times).isoformat()
        if refused:
            record["refused"] = {"url": refused.url, "code": refused.code}
            exit_code = 3
            break
    rows = this_month_rows + new_rows
    with open(os.path.join(args.out, "manifest.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    total = sum(s["saved"] for s in record["sources"].values())
    parts = [f"{n} {s['saved']}" for n, s in record["sources"].items() if s["saved"]]
    record["files_saved"] = total
    record["bytes_saved"] = sum(s["bytes"] for s in record["sources"].values())
    record["seconds"] = round(time.monotonic() - started, 1)
    if record["refused"]:
        record["summary"] = f"NEMWEB refused (HTTP {record['refused']['code']}); stopped. Saved {total} files"
    else:
        record["summary"] = f"Saved {total} new files" + (f": {', '.join(parts)}" if parts else "") + \
            (" (time budget reached; the rest next run)" if record["budget_reached"] else "")
    with open(os.path.join(args.out, "run-record.json"), "w") as fh:
        json.dump(record, fh, indent=1)
    # The workflow uploads in this order: the most perishable first.
    with open(os.path.join(args.out, "upload-order.txt"), "w") as fh:
        for n, s in record["sources"].items():
            if s["asset"]:
                fh.write(s["asset"] + "\n")
    print(record["summary"])
    return exit_code


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--state", default="", help="folder of earlier manifests")
    p.add_argument("--out", required=True)
    p.add_argument("--budget-seconds", type=int, default=600, help="stop starting downloads after this long")
    p.add_argument("--workers", type=int, default=1, help="downloads at once: one, as the plan's good-neighbour rule says")
    p.add_argument("--only", default="", help="comma-separated source names")
    p.add_argument("--max-files", type=int, default=0, help="at most this many new files per source (0: no limit)")
    p.add_argument("--dry-run", action="store_true", help="download and count, write no zips")
    args = p.parse_args(argv)
    if not 1 <= args.workers <= 4:
        p.error("--workers must be 1 to 4")
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
