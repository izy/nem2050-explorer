#!/usr/bin/env python3
"""Command line for the private R2 bucket (scripts/aemo/r2.py). Keys come from the environment, set by
the workflows from GitHub secrets; nothing here prints them.

    check                        prove the keys: write, read back, read key refused writing, clean up
                                 (needs R2_WRITE_ACCESS_KEY_ID/_SECRET_ACCESS_KEY and R2_READ_...)
    pull  --store S --months M1,M2 | --window-days N | --all-months [--no-data]
                                 mirror the bucket: data placeholders, coverage and manifests for those months
    push  --store S [--reserve-gb G] [--dry-run] [--out F]
                                 copy what the run wrote back up, behind the 60 GB guard
    summary [--out F]            the bucket's size by folder
    stage-raw --from O --store S move a perishable run's zips and manifest into the store's raw/ folder

pull, push and summary use R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY. Exit codes: 0 done; 4 the guard
or a push rule refused; 1 anything else.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import checks, monthly, r2, schema, store  # noqa: E402

FIRST_MONTH = "2009-07"


def env_bucket(prefix: str) -> r2.R2Bucket:
    key, secret = os.environ.get(f"{prefix}_ACCESS_KEY_ID", ""), os.environ.get(f"{prefix}_SECRET_ACCESS_KEY", "")
    if not key or not secret:
        raise SystemExit(f"{prefix}_ACCESS_KEY_ID and {prefix}_SECRET_ACCESS_KEY must be set (from GitHub secrets)")
    return r2.R2Bucket(key, secret)


def write_out(path: str, data: dict) -> None:
    if path:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w") as fh:
            json.dump(data, fh, indent=1)
    print(json.dumps(data, indent=1)[:4000])


def cmd_check(a) -> int:
    out = r2.key_check(env_bucket("R2_WRITE"), env_bucket("R2_READ"), a.run_id)
    out["bucket"] = r2.bucket_summary(env_bucket("R2_WRITE"))
    write_out(a.out, out)
    return 0 if out["ok"] else 1


def months_for(a) -> set[str] | None:
    if a.all_months:
        return None
    if a.months:
        return set(a.months.split(","))
    today = store.today_market()
    return set(checks.months_between(today - timedelta(days=a.window_days + 35), today))


def cmd_pull(a) -> int:
    os.makedirs(a.store, exist_ok=True)
    months = months_for(a)
    got = r2.pull(env_bucket("R2"), a.store, months,
                  prefixes=("coverage/", "manifest/", "raw/manifest/"), data=not a.no_data)
    write_out(a.out, {"objects": len(got.listing), "bytes": sum(got.listing.values()), "placeholders": got.placeholders,
                      "downloaded": len(got.downloaded), "months": sorted(months) if months else "all"})
    return 0


def cmd_push(a) -> int:
    store.refresh_coverage(a.store)
    try:
        out = r2.push(env_bucket("R2"), a.store, reserve=int(a.reserve_gb * 1e9), dry_run=a.dry_run)
    except (r2.GuardError, r2.PushRefused) as e:
        write_out(a.out, {"refused": f"{type(e).__name__}: {e}"})
        return 4
    write_out(a.out, out)
    return 0


def history(listing: dict[str, int], through: str, first: str = FIRST_MONTH) -> dict:
    """How many months from `first` to `through` are fully stored: every table the month should have
    (catalogue start and end months, less known gaps) has its month file or snapshot."""
    have: dict[str, set[str]] = {}
    for key in listing:
        parts = key.split("/")
        if len(parts) >= 5 and parts[0] == "parquet":
            part = parts[3]
            if (part.startswith("month=") and parts[-1].startswith("month__")) or part.startswith("snapshot="):
                have.setdefault(part.split("=", 1)[1], set()).add(parts[1])
    gaps = checks.known_gaps()
    months = checks.months_between(date.fromisoformat(first + "-01"), date.fromisoformat(through + "-01"))
    loaded, missing = 0, []
    for m in months:
        need = [t for t in monthly.tables_for_month(m) if (t, m) not in gaps]
        if all(t in have.get(m, set()) for t in need):
            loaded += 1
        else:
            missing.append(m)
    return {"first": first, "through": through, "loaded": loaded, "total": len(months), "missing": missing[:24],
            "missing_count": len(missing)}


def cmd_summary(a) -> int:
    bucket = env_bucket("R2")
    listing = bucket.list("")
    out = r2.bucket_summary(bucket, listing)
    if a.through:
        out["history"] = history(listing, monthly.latest_month() if a.through == "latest" else a.through)
    write_out(a.out, out)
    return 0


def cmd_stage_raw(a) -> int:
    """raw/<source>/<YYYY-MM>/<zip> and raw/manifest/<YYYY-MM>.csv, from a perishable run's output."""
    rec_path = os.path.join(a.from_dir, "run-record.json")
    man_path = os.path.join(a.from_dir, "manifest.csv")
    if not os.path.exists(rec_path) or not os.path.exists(man_path):
        print("no perishable output to stage")
        return 0
    month = json.load(open(rec_path))["release_month"]
    with open(man_path, newline="") as fh:
        rows = list(csv.DictReader(fh))
        fields = list(rows[0].keys()) if rows else None
    moved = 0
    for r in rows:
        asset = r.get("asset", "")
        if asset and "/" not in asset:
            src = os.path.join(a.from_dir, asset)
            key = f"raw/{r['source']}/{month}/{asset}"
            dest = os.path.join(a.store, *key.split("/"))
            if os.path.exists(src):
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.move(src, dest)
                moved += 1
            if os.path.exists(dest):
                r["asset"] = key
    if fields:
        out = os.path.join(a.store, "raw", "manifest", f"{month}.csv")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    print(f"staged {moved} zips and {len(rows)} manifest rows for {month}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--run-id", default="local")
    c.add_argument("--out", default="")
    c = sub.add_parser("pull")
    c.add_argument("--store", required=True)
    c.add_argument("--months", default="")
    c.add_argument("--window-days", type=int, default=60)
    c.add_argument("--all-months", action="store_true")
    c.add_argument("--no-data", action="store_true", help="no data placeholders (the perishable step)")
    c.add_argument("--out", default="")
    c = sub.add_parser("push")
    c.add_argument("--store", required=True)
    c.add_argument("--reserve-gb", type=float, default=0.0)
    c.add_argument("--dry-run", action="store_true")
    c.add_argument("--out", default="")
    c = sub.add_parser("summary")
    c.add_argument("--through", default="", help="also count history months loaded up to YYYY-MM (or 'latest')")
    c.add_argument("--out", default="")
    c = sub.add_parser("stage-raw")
    c.add_argument("--from", dest="from_dir", required=True)
    c.add_argument("--store", required=True)
    a = p.parse_args(argv)
    return {"check": cmd_check, "pull": cmd_pull, "push": cmd_push, "summary": cmd_summary,
            "stage-raw": cmd_stage_raw}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
