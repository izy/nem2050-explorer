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
    polite [--out F]             before a history month: wait until 30 minutes after the last refusal any
                                 job recorded, and print the pause between files (longer for 6 hours after one)
    refused --store S --month M  record a refusal in the store (copied up by the next push) for the other jobs
    recheck --store S --tables T1,T2 --months M1,M2 [--out F]
                                 recompute those tables' day statistics from the files in the bucket (no
                                 AEMO downloads), check each month, and copy the new coverage up
    held-elsewhere --store S --candidates F
                                 write raw/manifest/held-in-ops-release.csv: the saved reports the bucket
                                 lacks, kept only in the ops repo's private release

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
                  prefixes=("coverage/", "manifest/", "raw/manifest/"), data=not a.no_data,
                  always=tuple(a.also or ()), data_tables=tuple(a.data_table or ()),
                  snapshot_tables=tuple(a.snapshot_table or ()))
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
    loaded, missing, detail = 0, [], {}
    for m in months:
        need = [t for t in monthly.tables_for_month(m) if (t, m) not in gaps]
        absent = [t for t in need if t not in have.get(m, set())]
        if not absent:
            loaded += 1
        else:
            missing.append(m)
            if len(detail) < 6:
                detail[m] = absent
    return {"first": first, "through": through, "loaded": loaded, "total": len(months), "missing": missing[:24],
            "missing_count": len(missing), "missing_tables": detail}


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


REFUSALS = "runs/backfill/refusals/"
WAIT_AFTER_REFUSAL = timedelta(minutes=30)
SLOW_FOR = timedelta(hours=6)
PAUSE, SLOW_PAUSE = 2.0, 8.0


def polite_plan(keys: list[str], now) -> tuple[float, float]:
    """(seconds to wait, pause between files) from the refusal markers in the bucket. On any refusal (403
    or 429): stop that month, wait at least 30 minutes, then carry on more slowly."""
    from datetime import datetime, timezone
    times = []
    for k in keys:
        name = k.rsplit("/", 1)[-1]
        try:
            times.append(datetime.strptime(name[:16], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc))
        except ValueError:
            continue
    if not times:
        return 0.0, PAUSE
    last = max(times)
    wait = max(0.0, (last + WAIT_AFTER_REFUSAL - now).total_seconds())
    return wait, SLOW_PAUSE if now - last < SLOW_FOR else PAUSE


def cmd_polite(a) -> int:
    import time
    from datetime import datetime, timezone
    keys = list(env_bucket("R2").list(REFUSALS))
    wait, pause = polite_plan(keys, datetime.now(timezone.utc))
    if wait:
        print(f"NEMWEB refused a job {int(WAIT_AFTER_REFUSAL.total_seconds() // 60)} minutes ago or less: waiting {wait / 60:.1f} minutes", file=sys.stderr)
        time.sleep(wait + 5)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        json.dump({"refusals_seen": len(keys), "waited_seconds": round(wait), "pause_seconds": pause}, open(a.out, "w"))
    print(pause)
    return 0


def cmd_refused(a) -> int:
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    path = os.path.join(a.store, *REFUSALS.rstrip("/").split("/"), f"{now:%Y%m%dT%H%M%SZ}-{a.month}.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rec = {"month": a.month, "at": now.isoformat(timespec="seconds"), "run": os.environ.get("GITHUB_RUN_ID", "")}
    try:
        rec["refused"] = json.load(open(a.record)).get("refused") if a.record else None
    except (OSError, ValueError):
        pass
    json.dump(rec, open(path, "w"))
    print(f"recorded a refusal for {a.month}")
    return 0


def handoff_pull(bucket, month: str, out: str) -> dict:
    """Copy a month's hand-off folder (handoff/mmsdm/<month>/: listing, manifest and AEMO's files) down."""
    from aemo import handoff
    prefix = f"{handoff.PREFIX}{month}/"
    got = bucket.list(prefix)
    if prefix + "manifest.json" not in got:
        raise SystemExit(f"no hand-off for {month} in the bucket")
    for key in sorted(got):
        bucket.download(key, os.path.join(out, key[len(prefix):]))
    return {"month": month, "files": len(got), "bytes": sum(got.values())}


def cmd_handoff_pull(a) -> int:
    write_out(a.out_record, handoff_pull(env_bucket("R2"), a.month, a.out))
    return 0


def cmd_recheck(a) -> int:
    out = recheck(env_bucket("R2"), a.store, a.tables.split(","), a.months.split(","))
    write_out(a.out, out)
    return 0


def recheck(bucket, store_dir: str, tables: list[str], months: list[str]) -> dict:
    import glob as _glob

    class A:  # the names the steps below use
        store = store_dir
    a = A()
    prev = set()
    for m in months:
        start = date.fromisoformat(m + "-01")
        prev.update(checks.months_between(start - timedelta(days=35), start))
    r2.pull(bucket, a.store, set(months) | prev, prefixes=("coverage/",))
    for t in tables:  # forget the old statistics, so they are worked out again from the files
        for m in months:
            p = store.coverage_path(a.store, t, m)
            if os.path.exists(p):
                os.remove(p)
    store.FETCH = lambda rel, path: bucket.download(rel, path)
    out = {"tables": tables, "months": {}}
    for m in months:
        start = date.fromisoformat(m + "-01")
        end = (start.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        problems, summary = checks.check_store(a.store, tables, start, end)
        for p in problems:  # name the intervals a day lacks, from the files fetched for the recheck
            if p["kind"] == "intervals":
                p["missing"] = checks.missing_intervals(a.store, p["table"], p["day"])
        out["months"][m] = {"problems": problems, "checks": summary}
    for f in _glob.glob(os.path.join(a.store, "parquet", "**", "*.parquet"), recursive=True):
        if os.path.getsize(f) > 0:  # fetched only to recompute: never copied up again
            os.truncate(f, 0)
    out["push"] = r2.push(bucket, a.store)
    out["summary"] = f"rechecked {len(tables)} tables in {len(months)} months: " + \
        f"{sum(len(v['problems']) for v in out['months'].values())} problems"
    store.FETCH = None
    return out


def held_elsewhere(candidates: list[dict], bucket_rows: list[dict]) -> list[dict]:
    """The candidate files the bucket's raw manifests don't hold (by name and SHA-256), each with the
    oldest newer file of the same source in the bucket, which for rolling or repeating reports holds
    much of the same data."""
    have = {(r.get("file_name"), r.get("sha256")) for r in bucket_rows}
    by_source: dict[str, list[str]] = {}
    for r in bucket_rows:
        by_source.setdefault(r.get("source", ""), []).append(r.get("file_name", ""))
    out = []
    for c in candidates:
        if (c["file_name"], c["sha256"]) in have:
            continue
        newer = sorted(n for n in by_source.get(c["source"], []) if n > c["file_name"])
        out.append({**c, "newer_in_bucket": newer[0] if newer and c["source"] in ("network", "op_demand_5min") else ""})
    return out


def cmd_held_elsewhere(a) -> int:
    import glob as _glob
    rows = []
    for p in sorted(_glob.glob(os.path.join(a.store, "raw", "manifest", "????-??.csv"))):
        with open(p, newline="") as fh:
            rows += list(csv.DictReader(fh))
    with open(a.candidates, newline="") as fh:
        cands = list(csv.DictReader(fh))
    keep = held_elsewhere(cands, rows)
    path = os.path.join(a.store, "raw", "manifest", "held-in-ops-release.csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fields = list(cands[0].keys()) + ["newer_in_bucket"] if cands else ["file_name"]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(keep)
    print(f"{len(keep)} of {len(cands)} listed reports are held only in the ops release: "
          + ", ".join(r["file_name"] for r in keep))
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
    c.add_argument("--also", action="append", help="also copy down every file under this prefix (the bid gap's carry); repeatable")
    c.add_argument("--snapshot-table", action="append", help="a real copy of this standing table's newest snapshot; repeatable")
    c.add_argument("--data-table", action="append", help="real copies of this table's data files for the months pulled; repeatable")
    c.add_argument("--out", default="")
    c = sub.add_parser("push")
    c.add_argument("--store", required=True)
    c.add_argument("--reserve-gb", type=float, default=0.0)
    c.add_argument("--dry-run", action="store_true")
    c.add_argument("--out", default="")
    c = sub.add_parser("summary")
    c.add_argument("--through", default="", help="also count history months loaded up to YYYY-MM (or 'latest')")
    c.add_argument("--out", default="")
    c = sub.add_parser("polite")
    c.add_argument("--out", default="")
    c = sub.add_parser("refused")
    c.add_argument("--store", required=True)
    c.add_argument("--month", required=True)
    c.add_argument("--record", default="")
    c = sub.add_parser("recheck")
    c.add_argument("--store", required=True)
    c.add_argument("--tables", required=True)
    c.add_argument("--months", required=True)
    c.add_argument("--out", default="")
    c = sub.add_parser("handoff-pull")
    c.add_argument("--month", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--out-record", default="")
    c = sub.add_parser("held-elsewhere")
    c.add_argument("--store", required=True)
    c.add_argument("--candidates", required=True)
    c = sub.add_parser("stage-raw")
    c.add_argument("--from", dest="from_dir", required=True)
    c.add_argument("--store", required=True)
    a = p.parse_args(argv)
    return {"check": cmd_check, "pull": cmd_pull, "push": cmd_push, "summary": cmd_summary,
            "stage-raw": cmd_stage_raw, "polite": cmd_polite, "refused": cmd_refused,
            "held-elsewhere": cmd_held_elsewhere, "recheck": cmd_recheck, "handoff-pull": cmd_handoff_pull}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
