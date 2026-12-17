"""The daily update: fetch the daily NEMWEB files not yet in the store, convert, check.

Sources (data/aemo/catalog.json, daily_sources): the day bundles of DispatchIS and Dispatch SCADA
in Reports/Archive (one zip per day, about two days behind), and the next-day files for unit
dispatch and final bids in Reports/Current (published about 4:15 and 5:00 am). Until a day's
bundles arrive, its price, demand and unit output come early from AEMO's next-morning daily report
(published about 4:10 am), as provisional day files the bundles replace (provisional.py). Each
file not in the manifest is fetched once, oldest first, within a time budget, so a missed day fills
itself on the next run. Days already replaced by AEMO's monthly archive are left alone. Older gaps are the
monthly job's (monthly.py).

Exit codes: 0 all good; 2 a check failed (a gap older than 3 days, rows or units down, a schema
surprise); 3 NEMWEB refused a download (stopped at once); 1 anything else.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from datetime import date, datetime, timedelta

from . import aemocsv, checks, nemweb, provisional, schema, store


def sources_for(names: list[str] | None = None) -> dict[str, dict]:
    cat = schema.catalog()
    out = {}
    for name, src in cat["daily_sources"].items():
        if names and name not in names:
            continue
        tables = [t for t, d in cat["tables"].items() if d.get("daily") == name]
        out[name] = {**src, "tables": tables}  # a provisional source's own list is for reference only
    return out


def open_from(store_dir: str, tables: list[str]) -> date | None:
    """The first day after the newest month AEMO's archive has given us for every one of these tables.
    Daily files from before it are not needed (the day before is still fetched: its file runs into
    the first day of the open month)."""
    latest = []
    for t in tables:
        months = sorted({f.split("month=")[1].split(os.sep)[0].split("/")[0] for f in store.table_files(store_dir, t, kind="month")})
        if not months:
            return None
        latest.append(months[-1])
    m = min(latest)
    y, mo = int(m[:4]), int(m[5:7])
    return date(y + (mo == 12), mo % 12 + 1, 1)


def run(args, fetch=nemweb.get, today: date | None = None) -> int:
    started = time.monotonic()
    today = today or store.today_market()
    since = today - timedelta(days=args.days)
    done = {(m.get("source"), m.get("file")) for m in store.manifest(args.store)}
    record = {"kind": "aemo-daily", "market_date": today.isoformat(), "since": since.isoformat(),
              "sources": {}, "tables": {}, "surprises": [], "refused": None, "budget_reached": False,
              "environment": schema.environment_note()}
    code = 0
    for name, src in sources_for(args.sources.split(",") if args.sources else None).items():
        if src.get("provisional"):
            continue  # fetched after the archive sources (below), only for the days they don't have
        info = {"listed": 0, "new": 0, "fetched": 0, "bytes": 0, "skipped_month_closed": 0, "errors": []}
        record["sources"][name] = info
        first = open_from(args.store, src["tables"])
        start_day = max(since, first - timedelta(days=1)) if first else since
        info["from"] = start_day.isoformat()
        folder = nemweb.HOST + src["folder"]
        try:
            listing = nemweb.list_folder(folder, fetch)
        except nemweb.Refused as e:
            record["refused"] = {"url": e.url, "code": e.code}
            code = 3
            break
        pat = re.compile(src["pattern"], re.I)
        todo = []
        for f in listing:
            m = pat.match(f.name)
            if not m or f.size is None:
                continue
            day = datetime.strptime(m.group("day"), "%Y%m%d").date()
            if day < start_day:
                continue
            info["listed"] += 1
            if (name, f.name) not in done:
                todo.append((day, f))
        todo.sort(key=lambda x: (x[0], x[1].name))
        info["new"] = len(todo)
        if args.max_files:
            todo = todo[: args.max_files]
        want = {tuple(schema.catalog()["tables"][t]["irow"]) for t in src["tables"]}
        for day, f in todo:
            if time.monotonic() - started > args.budget_seconds:
                record["budget_reached"] = True
                break
            try:
                data = fetch(f.url)
            except nemweb.Refused as e:
                record["refused"] = {"url": e.url, "code": e.code}
                code = 3
                break
            except Exception as e:  # noqa: BLE001 - a 404 or network failure: try again next run
                info["errors"].append(f"{f.name}: {str(e)[:160]}")
                continue
            info["fetched"] += 1
            info["bytes"] += len(data)
            written = process_file(args.store, name, f.name, data, want, record)
            store.add_manifest(args.store, {"source": name, "file": f.name, "url": f.url, "day": day.isoformat(),
                                            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                                            "listed_at": f.when.isoformat(), "mode": "daily", "written": written})
        if code == 3:
            break
    if code != 3 and (not args.sources or provisional.SOURCE in args.sources.split(",")):
        code = provisional.run(args, fetch, record, started, today)
    store.refresh_coverage(args.store)
    # Checks: every daily table, from the window's start to three days ago (tomorrow's run may still fill nearer days).
    tables = [t for s in sources_for().values() for t in s["tables"]]
    # The window's first day is skipped: its early hours belong to the trading day before the window.
    problems, summary = checks.check_store(args.store, tables, since + timedelta(days=1), today - timedelta(days=3))
    record["checks"] = summary
    record["problems"] = problems
    record["freshness"] = {t: s["last_day"] for t, s in summary.items()}
    if (problems or record["surprises"]) and code == 0:
        code = 2
    if any(s["errors"] for s in record["sources"].values()) and code == 0:
        code = 1
    for t in record["tables"].values():
        t["days"] = sorted(t["days"])
    record["seconds"] = round(time.monotonic() - started, 1)
    record["exit_code"] = code
    record["summary"] = summary_line(record)
    if args.record:
        os.makedirs(os.path.dirname(os.path.abspath(args.record)), exist_ok=True)
        with open(args.record, "w") as fh:
            json.dump(record, fh, indent=1, default=str)
    print(record["summary"])
    return code


def process_file(store_dir: str, source: str, file_name: str, data: bytes, want: set, record: dict) -> list[dict]:
    """Split one source file and write its tables as daily partitions (skipping closed months)."""
    written = []
    source_id = re.sub(r"[^A-Za-z0-9_]", "", os.path.splitext(file_name)[0])[-60:]
    with tempfile.TemporaryDirectory() as tmp:
        parts = aemocsv.split([(file_name, data)], tmp, want=want)
        for (report, subtype, version, _cols), part in parts.items():
            table = schema.table_for_irow(report, subtype)
            out = store.write_table(store_dir, table, version, part.path, part.columns, mode="daily", source_id=source_id)
            # A month AEMO's archive already covers keeps the archive's rows: remove what we just wrote there.
            for f in list(out["files"]):
                month = f.split("month=")[1].split(os.sep)[0].split("/")[0]
                if store.month_closed(store_dir, table, month):
                    os.remove(os.path.join(store_dir, f))
                    out["files"].remove(f)
                    record["sources"][source]["skipped_month_closed"] += 1
            record["surprises"] += out["surprises"]
            if out.get("new_version") and not out["new_version"].get("inferred"):  # live data in a version we haven't listed: a chat looks the same day
                record["surprises"].append(f"{table} version {version} is not in schemas.json (columns known from other versions)")
                record.setdefault("new_versions", []).append(out["new_version"])
            # An early (provisional) copy of a day this file now gives: compare it, then remove it.
            for day in out["days"]:
                provisional.replace(store_dir, table, day, record)
            t = record["tables"].setdefault(table, {"rows": 0, "days": set()})
            t["rows"] += out["rows"]
            t["days"] |= set(out["days"])
            written.append({"table": table, "version": version, "rows": out["rows"], "files": out["files"]})
    return written


def summary_line(r: dict) -> str:
    if r["refused"]:
        return f"NEMWEB refused a download (HTTP {r['refused']['code']}); stopped"
    fetched = sum(s["fetched"] for s in r["sources"].values())
    fresh = [d for d in r["freshness"].values() if d]
    msg = f"Fetched {fetched} files; data to {min(fresh) if fresh else 'none'}"
    if r["problems"]:
        msg += f"; {len(r['problems'])} check problems"
    if r["surprises"]:
        msg += f"; {len(r['surprises'])} schema surprises"
    if r["budget_reached"]:
        msg += "; time budget reached, the rest next run"
    p = r.get("provisional")
    if p:
        kept = sorted(d for d, t in p["kept"].items() if len(t) == 3 and all(v["complete"] for v in t.values()))
        if p.get("held"):
            msg += f"; early figures held ({p['held']})"
        elif kept:
            msg += f"; early figures for {', '.join(kept)}"
        if p["replaced"]:
            msg += f"; {len(p['replaced'])} early table-days replaced by the archive"
    return msg


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--store", required=True, help="the store folder (local; R2 is synced in and out by the workflow)")
    p.add_argument("--days", type=int, default=60, help="look this many days back for files not yet fetched")
    p.add_argument("--sources", default="", help="comma-separated daily sources (default all)")
    p.add_argument("--max-files", type=int, default=0, help="at most this many new files per source")
    p.add_argument("--budget-seconds", type=int, default=3000)
    p.add_argument("--provisional-overlap", type=int, default=0,
                   help="also fetch this many daily reports the archive already covers, to compare (0 to 5)")
    p.add_argument("--provisional-test", action="store_true",
                   help="fetch and compare the daily reports but keep nothing (and record nothing in the manifest)")
    p.add_argument("--record", default="", help="write the run record JSON here")
    a = p.parse_args(argv)
    if not 0 <= a.provisional_overlap <= 5:
        p.error("--provisional-overlap: 0 to 5")
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
