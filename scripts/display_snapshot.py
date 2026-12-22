#!/usr/bin/env python3
"""Production's file list, before and after a development build (.github/workflows/display-dev.yml), to show the build
changed nothing there. Read with the read-only key for production's bucket (R2_SITE_READ_*), so it can't write either.

    python3 -I scripts/display_snapshot.py take OUT.json
    python3 -I scripts/display_snapshot.py compare BEFORE.json AFTER.json [--record OUT.json]

compare prints what was added, removed or changed outside live/ and _collect/ (the live panel's and the collectors' files, written
every 5 minutes by the data site itself) with each file's time, and exits 0 either way: the daily build may also run while a development
build does, so a change is shown with its time, for whoever checks, rather than taken as a failure. File names only,
never contents (this repository is public).
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SITE_BUCKET = "nemdata-site"
SKIP = ("live/", "_collect/")


def take(lister=None) -> dict:
    """{key: [etag, size, last modified]} for every file in production's bucket."""
    if lister is None:
        from aemo import r2
        key, secret = os.environ.get("R2_SITE_READ_ACCESS_KEY_ID", ""), os.environ.get("R2_SITE_READ_SECRET_ACCESS_KEY", "")
        if not key or not secret:
            raise SystemExit("R2_SITE_READ_ACCESS_KEY_ID and R2_SITE_READ_SECRET_ACCESS_KEY must be set (from GitHub secrets)")
        client = r2.R2Bucket(key, secret, bucket=SITE_BUCKET).client

        def lister():
            for page in client.get_paginator("list_objects_v2").paginate(Bucket=SITE_BUCKET):
                for o in page.get("Contents", []):
                    yield o["Key"], o["ETag"].strip('"'), o["Size"], o["LastModified"].isoformat()
    return {k: [etag, size, when] for k, etag, size, when in lister()}


def compare(before: dict, after: dict) -> dict:
    keep = lambda d: {k: v for k, v in d.items() if not k.startswith(SKIP)}  # noqa: E731
    b, a = keep(before), keep(after)
    added = sorted(set(a) - set(b))
    removed = sorted(set(b) - set(a))
    changed = sorted(k for k in set(a) & set(b) if a[k][0] != b[k][0] or a[k][1] != b[k][1])
    return {"files_before": len(b), "files_after": len(a), "left_out": list(SKIP),
            "added": [[k, a[k][2]] for k in added], "removed": removed, "changed": [[k, a[k][2]] for k in changed],
            "unchanged": not (added or removed or changed)}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="what", required=True)
    t = sub.add_parser("take")
    t.add_argument("out")
    c = sub.add_parser("compare")
    c.add_argument("before")
    c.add_argument("after")
    c.add_argument("--record")
    a = p.parse_args(argv)
    if a.what == "take":
        snap = take()
        Path(a.out).write_text(json.dumps(snap, separators=(",", ":")))
        print(f"production: {len(snap)} files listed")
        return 0
    rec = compare(json.loads(Path(a.before).read_text()), json.loads(Path(a.after).read_text()))
    if a.record:
        Path(a.record).write_text(json.dumps(rec, indent=1))
    if rec["unchanged"]:
        print(f"production unchanged: {rec['files_after']} files, the same before and after (live/ and _collect/ left out)")
    else:
        print(f"::warning::production changed during the run (live/ and _collect/ left out): {len(rec['added'])} added, {len(rec['removed'])} removed, {len(rec['changed'])} changed")
        for k, when in rec["added"][:50] + rec["changed"][:50]:
            print(f"  {when}  {k}")
        for k in rec["removed"][:50]:
            print(f"  removed  {k}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
