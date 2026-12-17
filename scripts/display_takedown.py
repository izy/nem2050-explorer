#!/usr/bin/env python3
"""Take one file off the data site: delete it from the public bucket, then check it's gone.

    python3 -I scripts/display_takedown.py --key day/nsw/2026-11-30.json

Only names the build makes can be taken down. To keep a file down, list it in data/display/withheld.txt.
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aemo import r2  # noqa: E402
from display import build  # noqa: E402


def takedown(site, key: str) -> None:
    if not build.SITE_KEYS.match(key):
        raise SystemExit(f"{key!r} isn't a file the data site's build makes")
    if key not in site.list(key):
        raise SystemExit(f"{key} isn't in the public bucket")
    site.delete([key])
    if key in site.list(key):
        raise SystemExit(f"{key} is still there")
    print(f"took down {key}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--key", required=True)
    a = p.parse_args(argv)
    k, s = os.environ.get("R2_SITE_ACCESS_KEY_ID", ""), os.environ.get("R2_SITE_SECRET_ACCESS_KEY", "")
    if not k or not s:
        raise SystemExit("R2_SITE_ACCESS_KEY_ID and R2_SITE_SECRET_ACCESS_KEY must be set (from GitHub secrets)")
    takedown(r2.R2Bucket(k, s, bucket=build.SITE_BUCKET), a.key.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
