"""Hand-off of a month's archive files: fetched on one machine, converted and checked on another.

Used once, for archive months whose folders refused GitHub's runners (HTTP 403) but not other
machines. The fetching machine has 700 MB of memory, too little to convert the biggest tables, so it
only downloads AEMO's files for the month, exactly those the monthly job would read (the folder
listing, then every part of every catalogued table for that month), and copies them into the bucket
under handoff/mmsdm/<month>/ with a manifest. A GitHub job then runs the same monthly job on them
(aemo_monthly.py --from-handoff), with the same tables and checks as the history load, and never
contacts AEMO.

The fetching side uses the standard library only (no boto3 or DuckDB):
  - the same User-Agent as every other job (nemweb.USER_AGENT);
  - downloads and uploads each held to an average rate (default 250 kB/s per direction), with a
    pause between files;
  - the first refusal (HTTP 401, 403 or 429) stops it at once, writes the same refusal marker as the
    other jobs (runs/backfill/refusals/), and nothing retries it;
  - no request in quiet hours (00:50 to 03:45 Brisbane): it stops, and a later run carries on from the
    files already in the bucket;
  - uploads are signed with AWS Signature Version 4, as boto3 signs them for R2 (checked in the tests).
"""
from __future__ import annotations

import hashlib
import hmac
import http.client
import json
import os
import re
import time
import urllib.error
import urllib.parse
from datetime import datetime, timedelta, timezone

from . import nemweb

MARKET = timezone(timedelta(hours=10))  # Brisbane: no daylight saving
QUIET = ((0, 50), (3, 45))  # no request from 00:50 to 03:45 Brisbane (the machine's quiet hours start 00:55)
PREFIX = "handoff/mmsdm/"
REFUSALS = "runs/backfill/refusals/"
EMPTY_SHA = hashlib.sha256(b"").hexdigest()


class QuietHours(Exception):
    """It is the fetching machine's quiet hours: stop, and carry on later."""


def in_quiet_hours(now: datetime) -> bool:
    t = now.astimezone(MARKET)
    return QUIET[0] <= (t.hour, t.minute) < QUIET[1]


def tables_for_month(catalog: dict, month: str) -> list[str]:
    """The tables the monthly job keeps for a month (as monthly.tables_for_month, without DuckDB)."""
    out = []
    for name, t in catalog["tables"].items():
        if t.get("derived"):  # built here from other tables (BIDREVISIONS), never fetched
            continue
        if t.get("from") and month < t["from"]:
            continue
        if t.get("until") and month > t["until"]:
            continue
        out.append(name)
    return out


class Throttle:
    """Holds a stream of bytes to an average rate: after each chunk, sleep until the total is on pace.
    Time spent idle (say, uploading between downloads) earns at most `burst` seconds of catching up,
    so a transfer never runs much above the rate after a pause."""

    def __init__(self, rate: float, clock=time.monotonic, sleep=time.sleep, burst: float = 2.0):
        self.rate, self.clock, self.sleep, self.burst = rate, clock, sleep, burst
        self.start, self.total = None, 0

    def add(self, n: int) -> None:
        now = self.clock()
        if self.start is None:
            self.start = now
        # Forget idle time beyond the burst allowance.
        self.start = max(self.start, now - self.total / self.rate - self.burst)
        self.total += n
        ahead = self.total / self.rate - (now - self.start)
        if ahead > 0:
            self.sleep(ahead)


class Bucket:
    """The few S3 calls the fetching side needs (HEAD and PUT), signed with Signature Version 4."""

    def __init__(self, key_id: str, secret: str, host: str, bucket: str, region: str = "auto"):
        self.key_id, self.secret, self.host, self.bucket, self.region = key_id, secret, host, bucket, region
        self.connect = lambda timeout: http.client.HTTPSConnection(self.host, timeout=timeout)

    @classmethod
    def from_env(cls, account_id: str, bucket: str) -> "Bucket":
        return cls(os.environ["R2_ACCESS_KEY_ID"], os.environ["R2_SECRET_ACCESS_KEY"],
                   f"{account_id}.r2.cloudflarestorage.com", bucket)

    def path(self, key: str) -> str:
        return "/" + self.bucket + "/" + urllib.parse.quote(key, safe="/-_.~")

    def sign(self, method: str, key: str, payload_sha: str, amz_date: str, headers: dict | None = None) -> dict:
        headers = {k.lower(): str(v).strip() for k, v in (headers or {}).items()}
        headers.update({"host": self.host, "x-amz-content-sha256": payload_sha, "x-amz-date": amz_date})
        names = sorted(headers)
        canonical = "\n".join([method, self.path(key), "", "".join(f"{n}:{headers[n]}\n" for n in names),
                               ";".join(names), payload_sha])
        scope = f"{amz_date[:8]}/{self.region}/s3/aws4_request"
        to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope, hashlib.sha256(canonical.encode()).hexdigest()])
        k = ("AWS4" + self.secret).encode()
        for part in (amz_date[:8], self.region, "s3", "aws4_request"):
            k = hmac.new(k, part.encode(), hashlib.sha256).digest()
        sig = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()
        out = {n: headers[n] for n in names if n != "host"}
        out["Authorization"] = (f"AWS4-HMAC-SHA256 Credential={self.key_id}/{scope}, "
                                f"SignedHeaders={';'.join(names)}, Signature={sig}")
        return out

    def _request(self, method: str, key: str, payload_sha: str, body=None, headers: dict | None = None):
        amz = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        signed = self.sign(method, key, payload_sha, amz, headers)
        conn = self.connect(300)
        try:
            conn.request(method, self.path(key), body=body, headers=signed, encode_chunked=False)
            resp = conn.getresponse()
            data = resp.read()
            return resp.status, data
        finally:
            conn.close()

    def size(self, key: str) -> int | None:
        """The object's size, or None if it isn't there."""
        amz = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        conn = self.connect(60)
        try:
            conn.request("HEAD", self.path(key), headers=self.sign("HEAD", key, EMPTY_SHA, amz))
            resp = conn.getresponse()
            resp.read()
            if resp.status == 404:
                return None
            if resp.status != 200:
                raise RuntimeError(f"HEAD {key}: HTTP {resp.status}")
            return int(resp.getheader("Content-Length"))
        finally:
            conn.close()

    def get(self, key: str) -> bytes | None:
        """A small object's bytes, or None if it isn't there."""
        status, data = self._request("GET", key, EMPTY_SHA)
        if status == 404:
            return None
        if status != 200:
            raise RuntimeError(f"GET {key}: HTTP {status}")
        return data

    def put(self, key: str, path: str, sha256: str, throttle: Throttle | None = None) -> None:
        size = os.path.getsize(path)

        def chunks():
            with open(path, "rb") as fh:
                for chunk in iter(lambda: fh.read(64 * 1024), b""):
                    yield chunk
                    if throttle:
                        throttle.add(len(chunk))
        status, data = self._request("PUT", key, sha256, body=chunks(), headers={"Content-Length": size})
        if status != 200:
            raise RuntimeError(f"PUT {key}: HTTP {status} {data[:200]!r}")

    def put_bytes(self, key: str, data: bytes) -> None:
        status, out = self._request("PUT", key, hashlib.sha256(data).hexdigest(), body=data,
                                    headers={"Content-Length": len(data)})
        if status != 200:
            raise RuntimeError(f"PUT {key}: HTTP {status} {out[:200]!r}")


def download(url: str, path: str, throttle: Throttle | None, tries: int = 3) -> tuple[int, str]:
    """Stream a NEMWEB file to disk at the throttle's pace; returns (bytes, sha256). Refusals raise at once."""
    last = None
    for attempt in range(tries):
        h = hashlib.sha256()
        try:
            with nemweb._open(nemweb.quote_path(url)) as resp, open(path, "wb") as out:
                for chunk in iter(lambda: resp.read(64 * 1024), b""):
                    out.write(chunk)
                    h.update(chunk)
                    if throttle:
                        throttle.add(len(chunk))
                return out.tell(), h.hexdigest()
        except urllib.error.HTTPError as e:
            if e.code in nemweb.REFUSED:
                raise nemweb.Refused(url, e.code) from None
            if e.code == 404:
                raise
            last = e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"could not fetch {url}: {last}")


def wanted_files(catalog: dict, month: str, listing: list) -> list[dict]:
    """The listed files the monthly job would read for this month: every part of every kept table."""
    keep = set(tables_for_month(catalog, month))
    out = []
    for f in listing:
        tp = nemweb.mmsdm_table_of(f.name)
        if f.size is not None and tp and tp[0] in keep:
            out.append({"name": f.name, "url": f.url, "listed_bytes": f.size, "table": tp[0], "part": tp[1]})
    return sorted(out, key=lambda x: (x["table"], x["part"]))


def fetch_month(month: str, catalog: dict, bucket, work: str, *, rate: float = 250_000, pause: float = 8.0,
                get=nemweb.get, fetch_file=download, now=lambda: datetime.now(timezone.utc),
                sleep=time.sleep, throttles: tuple | None = None) -> dict:
    """Fetch one archive month into the bucket's hand-off folder. Returns the run record."""
    cat = catalog["mmsdm"]
    if month < cat["per_table_from"]:
        raise ValueError("hand-off covers per-table archive months (from January 2015) only")
    y, m = int(month[:4]), int(month[5:7])
    folder = nemweb.mmsdm_month_url(cat["base"], y, m)
    base = f"{PREFIX}{month}/"
    down, up = throttles or (Throttle(rate), Throttle(rate))
    rec = {"kind": "aemo-handoff-fetch", "month": month, "folder": folder, "user_agent": nemweb.USER_AGENT,
           "rate_bytes_per_second": rate, "started": now().isoformat(timespec="seconds"), "files": [],
           "refused": None, "stopped": None, "complete": False}
    os.makedirs(work, exist_ok=True)

    def check_quiet():
        if in_quiet_hours(now()):
            raise QuietHours()

    try:
        check_quiet()
        html = get(folder)
        down.add(len(html))
        listing = nemweb.parse_listing(html.decode("utf-8", "replace"), folder)
        bucket.put_bytes(base + "listing.html", html)
        files = wanted_files(catalog, month, listing)
        earlier = {}  # what an earlier run of this month already put in the bucket
        old = bucket.get(base + "manifest.json")
        if old:
            earlier = {f["name"]: f for f in json.loads(old).get("files", []) if f.get("sha256")}
        rec["tables"] = sorted({f["table"] for f in files})
        rec["missing_tables"] = sorted(set(tables_for_month(catalog, month)) - set(rec["tables"]))
        for i, f in enumerate(files):
            key = base + f["name"]
            entry = dict(f)
            have = bucket.size(key)
            if have == f["listed_bytes"] and f["name"] in earlier:
                e = earlier[f["name"]]
                entry.update(status="already in the bucket", bytes=e["bytes"], sha256=e["sha256"], fetched_at=e.get("fetched_at"))
                rec["files"].append(entry)
                continue
            check_quiet()
            if i:
                sleep(pause)
            path = os.path.join(work, re.sub(r"[^A-Za-z0-9_.]", "_", f["name"]))
            size, sha = fetch_file(f["url"], path, down)
            if size != f["listed_bytes"]:
                raise RuntimeError(f"{f['name']}: {size} bytes, listed {f['listed_bytes']}")
            bucket.put(key, path, sha, up)
            os.remove(path)
            entry.update(status="fetched", bytes=size, sha256=sha, fetched_at=now().isoformat(timespec="seconds"))
            rec["files"].append(entry)
            write_manifest(bucket, base, rec, now)
        rec["complete"] = True
    except nemweb.Refused as e:
        rec["refused"] = {"url": e.url, "code": e.code}
        at = now()
        marker = {"month": month, "at": at.isoformat(timespec="seconds"), "run": "handoff-fetch",
                  "refused": rec["refused"]}
        bucket.put_bytes(f"{REFUSALS}{at:%Y%m%dT%H%M%SZ}-{month}.json", json.dumps(marker).encode())
    except QuietHours:
        rec["stopped"] = "quiet hours: run again after 3:45 am Brisbane to carry on"
    rec["finished"] = now().isoformat(timespec="seconds")
    rec["bytes_down"], rec["bytes_up"] = down.total, up.total
    write_manifest(bucket, base, rec, now)
    return rec


def write_manifest(bucket, base: str, rec: dict, now) -> None:
    manifest = {k: rec.get(k) for k in ("month", "folder", "user_agent", "files", "complete", "refused", "stopped")}
    manifest["written"] = now().isoformat(timespec="seconds")
    bucket.put_bytes(base + "manifest.json", json.dumps(manifest, indent=1).encode())


class HandoffFetch:
    """Serves a month's handed-off files in place of NEMWEB: the saved folder listing and the files, from a
    local copy of the hand-off folder. Anything else is not there; NEMWEB is never contacted."""

    def __init__(self, local_dir: str, catalog: dict, month: str):
        self.dir = local_dir
        with open(os.path.join(local_dir, "manifest.json")) as fh:
            self.manifest = json.load(fh)
        if not self.manifest.get("complete") or self.manifest.get("month") != month:
            raise ValueError(f"hand-off for {month} is not complete: {self.manifest.get('stopped') or self.manifest.get('refused')}")
        cat = catalog["mmsdm"]
        self.folder = nemweb.mmsdm_month_url(cat["base"], int(month[:4]), int(month[5:7]))
        self.by_url = {}
        for f in self.manifest["files"]:
            path = os.path.join(local_dir, f["name"])
            if not os.path.exists(path) or os.path.getsize(path) != f["listed_bytes"]:
                raise ValueError(f"hand-off file missing or the wrong size: {f['name']}")
            if f.get("sha256"):
                h = hashlib.sha256()
                with open(path, "rb") as fh:
                    for chunk in iter(lambda: fh.read(1 << 20), b""):
                        h.update(chunk)
                if h.hexdigest() != f["sha256"]:
                    raise ValueError(f"hand-off file changed since it was fetched: {f['name']}")
            self.by_url[f["url"]] = path

    def __call__(self, url: str, headers: dict | None = None) -> bytes:
        if url == self.folder:
            with open(os.path.join(self.dir, "listing.html"), "rb") as fh:
                return fh.read()
        path = self.local_path(url)
        with open(path, "rb") as fh:
            return fh.read()

    def local_path(self, url: str) -> str:
        if url not in self.by_url:
            raise FileNotFoundError(f"not in the hand-off: {url}")
        return self.by_url[url]
