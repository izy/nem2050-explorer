#!/usr/bin/env python3
"""Download AEMO's 2026 ISP sub-regional demand traces and check each file's SHA-256.

The files come from AEMO's public website. They are not stored in this repository: AEMO data is
used under AEMO's copyright permission
(https://www.aemo.com.au/privacy-and-legal-notices/copyright-permissions), with attribution to
AEMO as its author. What the repository keeps is the list of files to fetch,
data/aemo/isp2026-traces.csv: one row per zip with its file name, size in bytes, SHA-256 and
AEMO's public URL. A download counts only when its size and SHA-256 match that list.

Each run writes manifest.json beside the files (the list's own SHA-256, and every file held with
its size and SHA-256), so a model run can name exactly which traces it used. A file already
recorded in the manifest with the same size, SHA-256 and modification time is not hashed again,
so a batch run only reads what it fetched.

AEMO's site refuses downloads from scripts (HTTP 403), so the zips can also come from a GitHub
release that holds copies of them (--github-release OWNER/REPO TAG). The release's assets are
matched to the list by name (GitHub turns spaces into dots) and kept only if their SHA-256 matches
the list, as for AEMO's own URLs. A private repository's release needs a read token in GH_TOKEN.

Exit codes: 0 done; 1 a file failed its size or SHA-256 check, or another error; 3 AEMO refused
the download (HTTP 401, 403 or 429), so a script cannot fetch it as things stand.

Examples:
    python scripts/fetch_aemo_traces.py --list
    python scripts/fetch_aemo_traces.py --dest /srv/nem2050/data/aemo/isp2026/traces --max-files 1
    python scripts/fetch_aemo_traces.py --dest ... --include "*QLD*" --max-files 5
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "data" / "aemo" / "isp2026-traces.csv"
USER_AGENT = "nem2050-explorer-fetch-aemo-traces/1.0"
GITHUB_API = "https://api.github.com"
CHUNK = 1 << 20
REFUSED = {401, 403, 429}
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.()+-]*\.zip$")


class Refused(Exception):
    """AEMO answered with a refusal (401, 403 or 429)."""


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def read_list(path: Path) -> list[dict]:
    """The rows of the list, checked: a safe file name, a size, a SHA-256 and an https URL each."""
    rows = []
    with path.open(newline="") as f:
        for i, row in enumerate(csv.DictReader(f), start=2):
            name, url = row["file"].strip(), row["url"].strip()
            sha, size = row["sha256"].strip().lower(), row["size"].strip()
            if not NAME.match(name):
                raise ValueError(f"{path}:{i}: unsafe or non-zip file name {name!r}")
            if not re.fullmatch(r"[0-9a-f]{64}", sha):
                raise ValueError(f"{path}:{i}: sha256 must be 64 hex characters")
            if not size.isdigit():
                raise ValueError(f"{path}:{i}: size must be a whole number of bytes")
            if not url.startswith("https://"):
                raise ValueError(f"{path}:{i}: url must be https")
            rows.append({"file": name, "size": int(size), "sha256": sha, "url": url})
    names = [r["file"] for r in rows]
    if len(set(names)) != len(names):
        raise ValueError(f"{path}: a file name appears twice")
    return rows


def asset_key(name: str) -> str:
    """A file name as GitHub stores a release asset's name: runs of other characters become dots."""
    return re.sub(r"[^A-Za-z0-9_.+-]+", ".", name).lower()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def release_assets(repo: str, tag: str, token: str | None) -> dict[str, str]:
    """Asset API URLs of a GitHub release, by asset_key of their names."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"{GITHUB_API}/repos/{repo}/releases/tags/{urllib.parse.quote(tag)}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as resp:
        rel = json.load(resp)
    assets, page = {}, 1
    while True:
        u = f"{GITHUB_API}/repos/{repo}/releases/{rel['id']}/assets?per_page=100&page={page}"
        with urllib.request.urlopen(urllib.request.Request(u, headers=headers), timeout=60) as resp:
            batch = json.load(resp)
        for a in batch:
            assets[asset_key(a["name"])] = a["url"]
        if len(batch) < 100:
            return assets
        page += 1


def asset_location(api_url: str, token: str | None) -> str:
    """The short-lived download link of a release asset. The token goes to GitHub's API only,
    never to the storage host it redirects to."""
    headers = {"Accept": "application/octet-stream", "User-Agent": USER_AGENT}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(urllib.request.Request(api_url, headers=headers), timeout=60) as resp:
            raise OSError(f"{api_url}: expected a redirect, got HTTP {resp.status}")
    except urllib.error.HTTPError as exc:
        if exc.code in (301, 302, 303, 307, 308) and exc.headers.get("Location"):
            return exc.headers["Location"]
        raise


def download(url, part: Path, size: int, attempts: int = 4) -> None:
    """Fetch url into part, resuming a partial file where the server allows ranges. url may be a
    function returning a fresh link for each attempt."""
    for attempt in range(1, attempts + 1):
        have = part.stat().st_size if part.exists() else 0
        if have > size:
            part.unlink()
            have = 0
        if have == size:
            return
        headers = {"User-Agent": USER_AGENT}
        if have:
            headers["Range"] = f"bytes={have}-"
        try:
            link = url() if callable(url) else url
            req = urllib.request.Request(link, headers=headers)
            with urllib.request.urlopen(req, timeout=120) as resp:
                mode = "ab" if have and resp.status == 206 else "wb"
                with part.open(mode) as out:
                    shutil.copyfileobj(resp, out, CHUNK)
            got = part.stat().st_size
            if got != size:
                raise OSError(f"size {got}, want {size}")
            return
        except urllib.error.HTTPError as exc:
            if exc.code in REFUSED:
                raise Refused(f"HTTP {exc.code} from {link.split('?')[0]}") from exc
            if exc.code == 416:  # range not satisfiable: start again
                part.unlink(missing_ok=True)
            err: Exception = exc
        except OSError as exc:
            err = exc
        if attempt == attempts:
            raise OSError(f"{link.split('?')[0]}: {err}")
        wait = 2 ** attempt
        print(f"  retry {attempt}/{attempts - 1} in {wait}s: {err}", file=sys.stderr)
        time.sleep(wait)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list-file", type=Path, default=LIST, help="the list of files (default: %(default)s)")
    ap.add_argument("--dest", type=Path, help="folder to download into")
    ap.add_argument("--include", action="append", default=[], help="glob on file names; repeatable (default: all)")
    ap.add_argument("--max-files", type=int, default=0, help="fetch at most this many missing files (0: no limit)")
    ap.add_argument("--list", action="store_true", help="list the files and sizes, download nothing")
    ap.add_argument("--github-release", nargs=2, metavar=("OWNER/REPO", "TAG"),
                    help="take the zips from this GitHub release's assets instead of AEMO's URLs (token: GH_TOKEN)")
    args = ap.parse_args(argv)

    rows = read_list(args.list_file)
    if args.include:
        rows = [r for r in rows if any(fnmatch.fnmatch(r["file"], g) for g in args.include)]
    total = sum(r["size"] for r in rows)
    print(f"{len(rows)} files, {total / 1e9:.2f} GB, from {args.list_file.name}")
    if args.list:
        for r in rows:
            print(f"{r['size']:>14,}  {r['file']}")
        return 0
    if args.dest is None:
        ap.error("--dest is required unless --list is given")

    source = "AEMO's public URLs"
    if args.github_release:
        repo, tag = args.github_release
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
            ap.error("--github-release takes OWNER/REPO TAG")
        token = os.environ.get("GH_TOKEN") or None
        assets = release_assets(repo, tag, token)
        source = f"GitHub release {repo}@{tag}"
        for r in rows:
            api = assets.get(asset_key(r["file"]))
            r["url"] = (lambda api=api: asset_location(api, token)) if api else None
        print(f"{sum(1 for r in rows if r['url'])} of {len(rows)} files are in {source}")

    args.dest.mkdir(parents=True, exist_ok=True)
    manifest_path = args.dest / "manifest.json"
    old = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    known = {f["file"]: f for f in old.get("files", [])}

    held, fetched, failed, refused = {}, [], [], None
    budget = args.max_files or len(rows)
    for r in rows:
        target = args.dest / r["file"]
        k = known.get(r["file"])
        if target.exists() and k and k["sha256"] == r["sha256"] and k["size"] == target.stat().st_size \
                and k.get("mtime_ns") == target.stat().st_mtime_ns:
            held[r["file"]] = k
            continue
        if target.exists() and target.stat().st_size == r["size"] and sha256_of(target) == r["sha256"]:
            print(f"have  {r['file']}")
        else:
            if refused or budget == 0 or r["url"] is None:
                continue
            budget -= 1
            part = target.with_name(target.name + ".part")
            print(f"fetch {r['file']} ({r['size'] / 1e6:.1f} MB)", flush=True)
            t0 = time.time()
            try:
                download(r["url"], part, r["size"])
            except Refused as exc:
                refused = str(exc)
                print(f"REFUSED {r['file']}: {exc}", file=sys.stderr)
                continue
            except OSError as exc:
                failed.append({"file": r["file"], "reason": str(exc)})
                print(f"FAILED {r['file']}: {exc}", file=sys.stderr)
                continue
            got = sha256_of(part)
            if got != r["sha256"]:
                part.unlink()
                failed.append({"file": r["file"], "reason": f"sha256 {got}, want {r['sha256']}"})
                print(f"FAILED {r['file']}: SHA-256 mismatch", file=sys.stderr)
                continue
            part.replace(target)
            secs = time.time() - t0
            fetched.append({"file": r["file"], "seconds": round(secs, 1), "mb_per_s": round(r["size"] / 1e6 / max(secs, 1e-3), 1)})
            print(f"  ok in {secs:.0f} s")
        st = target.stat()
        held[r["file"]] = {"file": r["file"], "size": st.st_size, "sha256": r["sha256"], "mtime_ns": st.st_mtime_ns}

    # Keep entries for files outside this run's --include that are still on disk.
    for name, k in known.items():
        if name not in held and (args.dest / name).exists():
            held[name] = k
    all_rows = read_list(args.list_file)
    manifest = {
        "source": "AEMO 2026 Integrated System Plan, sub-regional demand traces",
        "fetched_from": source,
        "attribution": "Australian Energy Market Operator (AEMO), used under AEMO's copyright permission",
        "list": args.list_file.name,
        "list_sha256": sha256_of(args.list_file),
        "retrieved": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "files_listed": len(all_rows),
        "bytes_listed": sum(r["size"] for r in all_rows),
        "files_held": len(held),
        "bytes_held": sum(k["size"] for k in held.values()),
        "complete": len(held) == len(all_rows),
        "files": sorted(held.values(), key=lambda k: k["file"]),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    run = {"fetched": fetched, "failed": failed, "refused": refused,
           "files_held": manifest["files_held"], "files_listed": manifest["files_listed"],
           "bytes_held": manifest["bytes_held"], "complete": manifest["complete"]}
    (args.dest / "last-run.json").write_text(json.dumps(run, indent=2) + "\n")
    print(f"held {manifest['files_held']} of {manifest['files_listed']} files "
          f"({manifest['bytes_held'] / 1e9:.2f} of {manifest['bytes_listed'] / 1e9:.2f} GB); "
          f"fetched {len(fetched)}, failed {len(failed)}")
    if refused:
        print(f"AEMO refused the download: {refused}", file=sys.stderr)
        return 3
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
