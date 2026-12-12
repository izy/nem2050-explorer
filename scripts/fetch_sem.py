#!/usr/bin/env python3
"""Download a version of CSIRO's Simple Electricity Model (SEM) collection.

The files come from the CSIRO Data Access Portal's public API. No account or
licence click-through is needed: the collection is public under CC BY 4.0.

Each run writes manifest.json beside the files, recording the collection
version, DOI, file sizes and SHA-256 checksums, so that every model run can
name exactly which inputs it used.

Examples:
    python scripts/fetch_sem.py --list
    python scripts/fetch_sem.py --dest data/sem/raw/v5 --include "GenCost2026-27_Model/*"
    python scripts/fetch_sem.py --version 4 --dest data/sem/raw/v4
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path, PurePosixPath

API = "https://data.csiro.au/dap/ws/v2/collections"
COLLECTION = "csiro:71289"  # Simple Electricity Model, all versions
USER_AGENT = "nem2050-explorer-fetch-sem/1.0"
CHUNK = 1 << 20


def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def version_collection(version: int | None) -> dict:
    """Return the collection record for one SEM version (latest if None)."""
    latest = get_json(f"{API}/{COLLECTION}")
    if version is None or version == latest["versionNumber"]:
        return latest
    versions = get_json(latest["versions"])["versions"]
    for v in versions:
        if v["versionNumber"] == version:
            return get_json(v["self"])
    known = sorted(v["versionNumber"] for v in versions)
    sys.exit(f"SEM version {version} not found; published versions: {known}")


def safe_relpath(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"unsafe file name in collection: {name!r}")
    return path


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def download(url: str, target: Path, size: int, attempts: int = 4) -> None:
    part = target.with_name(target.name + ".part")
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as resp, part.open("wb") as out:
                while block := resp.read(CHUNK):
                    out.write(block)
            got = part.stat().st_size
            if got != size:
                raise OSError(f"size mismatch: expected {size}, got {got}")
            part.replace(target)
            return
        except OSError as exc:
            if attempt == attempts:
                raise
            wait = 2 ** attempt
            print(f"  retry {attempt}/{attempts - 1} in {wait}s: {exc}", file=sys.stderr)
            time.sleep(wait)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", type=int, help="SEM collection version (default: latest)")
    ap.add_argument("--dest", type=Path, help="folder to download into")
    ap.add_argument("--include", action="append", default=[], help="glob on file paths; repeatable (default: all)")
    ap.add_argument("--list", action="store_true", help="list files and sizes, download nothing")
    args = ap.parse_args()

    coll = version_collection(args.version)
    files = get_json(coll["data"])["file"]
    if args.include:
        files = [f for f in files if any(fnmatch.fnmatch(f["filename"], g) for g in args.include)]
    files.sort(key=lambda f: f["filename"])
    total = sum(f["fileSize"] for f in files)

    print(f"SEM v{coll['versionNumber']}, published {coll['published']}, DOI {coll['doi']}")
    print(f"{len(files)} files, {total / 1e9:.2f} GB")
    if args.list:
        for f in files:
            print(f"{f['fileSize']:>14,}  {f['filename']}")
        return
    if args.dest is None:
        sys.exit("--dest is required unless --list is given")

    records = []
    for f in files:
        rel = safe_relpath(f["filename"])
        target = args.dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.stat().st_size == f["fileSize"]:
            print(f"have  {rel}")
        else:
            print(f"fetch {rel} ({f['fileSize'] / 1e6:.1f} MB)")
            # Presigned links expire, so take a fresh one for each file.
            fresh = get_json(coll["data"])["file"]
            url = next(x["presignedLink"]["href"] for x in fresh if x["id"] == f["id"])
            download(url, target, f["fileSize"])
        records.append({
            "path": str(rel),
            "size": f["fileSize"],
            "sha256": sha256_of(target),
            "last_updated": f["lastUpdated"],
        })

    manifest = {
        "collection": COLLECTION,
        "version": coll["versionNumber"],
        "published": coll["published"],
        "doi": coll["doi"],
        "licence": coll["licence"],
        "attribution": coll["attributionStatement"],
        "retrieved": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "include": args.include or ["*"],
        "files": records,
    }
    (args.dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"wrote {args.dest / 'manifest.json'}")


if __name__ == "__main__":
    main()
