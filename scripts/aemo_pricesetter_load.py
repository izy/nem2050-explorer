"""Load price-setter months from the hand-over bucket into a store (a GitHub runner, with DuckDB).

The fetching machine leaves each month's zips and manifest in the hand-over bucket
(scripts/aemo/pricesetter.py). This copies a month down, checks every file against the manifest,
reads, checks and writes it (pricesetter.load_month), copies any refusal marker the fetcher left into
this store's runs/backfill/refusals/, where every job's politeness rule sees it, and the fetcher's run
records and key checks into runs/pricesetter/fetch/. Copying the
store up is aemo_r2.py push, as for every other job. Never contacts AEMO.

Exit codes: 0 loaded and clean, 2 a check or a format surprise to review (clean months still load), 1 other.

    python3 -I scripts/aemo_pricesetter_load.py --store STORE --months ready --record record.json
"""
import argparse
import glob
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import pricesetter, r2  # noqa: E402


def stored(store_dir: str, month: str) -> bool:
    return bool(glob.glob(os.path.join(store_dir, "parquet", pricesetter.TABLE, "version=*", f"month={month}", "*.parquet")))


def run(a, inbox) -> int:
    listing = inbox.list(a.prefix)
    ready = sorted({k[len(a.prefix):].split("/")[0] for k in listing if k.endswith("/manifest.json")
                    and k[len(a.prefix):].split("/")[0][:2] == "20"})
    months = [m for m in ready if not stored(a.store, m)] if a.months == "ready" else a.months.split(",")
    rec = {"kind": "aemo-pricesetter-load", "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "bucket": a.inbox_bucket, "prefix": a.prefix, "ready": len(ready), "months": {}, "markers": []}
    code = 0
    for key in sorted(k for k in listing if k.startswith(a.prefix + "refusals/")):
        dest = os.path.join(a.store, "runs", "backfill", "refusals", key.rsplit("/", 1)[1])
        if not os.path.exists(dest):
            inbox.download(key, dest)
            rec["markers"].append(key.rsplit("/", 1)[1])
    # The fetching machine's run records and key checks, kept with the other run records.
    rec["fetch_records"] = []
    for key in sorted(k for k in listing if k.startswith(a.prefix + "runs/")):
        dest = os.path.join(a.store, "runs", "pricesetter", "fetch", key.rsplit("/", 1)[1])
        if not os.path.exists(dest):
            inbox.download(key, dest)
            rec["fetch_records"].append(key.rsplit("/", 1)[1])
    for month in months:
        with tempfile.TemporaryDirectory() as tmp:
            for key in sorted(k for k in listing if k.startswith(f"{a.prefix}{month}/")):
                inbox.download(key, os.path.join(tmp, month, key.rsplit("/", 1)[1]))
            try:
                m = pricesetter.load_month(month, tmp, a.store)
            except (ValueError, RuntimeError, FileNotFoundError) as e:
                m = {"error": str(e)[:300]}
        rec["months"][month] = m
        if m.get("error") or m.get("problems") or m.get("surprises"):
            code = 2
        print(f"{month}: " + (m["error"] if m.get("error") else
              f"{m['stored_rows']} rows, {m['stored_bytes'] / 1e6:.1f} MB; {len(m['problems'])} problems; "
              f"{m['info']['energy_without_setter']['count']} interval-regions with no energy setter"))
    os.makedirs(os.path.join(a.store, "runs", "pricesetter"), exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    with open(os.path.join(a.store, "runs", "pricesetter", f"{stamp}.json"), "w") as fh:
        json.dump(rec, fh, indent=1, default=str)
    if a.record:
        os.makedirs(os.path.dirname(os.path.abspath(a.record)), exist_ok=True)
        with open(a.record, "w") as fh:
            json.dump(rec, fh, indent=1, default=str)
    return code


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--store", required=True)
    p.add_argument("--months", default="ready", help="'ready' (every complete month not yet stored) or YYYY-MM,...")
    p.add_argument("--inbox-bucket", default=os.environ.get("INBOX_BUCKET", "nem2050-aemo-inbox"))
    p.add_argument("--prefix", default=pricesetter.INBOX_PREFIX)
    p.add_argument("--record", default="")
    a = p.parse_args(argv)
    inbox = r2.R2Bucket(os.environ["R2_ACCESS_KEY_ID"], os.environ["R2_SECRET_ACCESS_KEY"], bucket=a.inbox_bucket)
    return run(a, inbox)


if __name__ == "__main__":
    sys.exit(main())
