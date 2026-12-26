"""The private R2 bucket: copying the store down to a runner and back up, behind a 60 GB size guard.

The bucket holds the same layout as a local store (store.py):

    parquet/<TABLE>/version=<v>/month=<YYYY-MM>/...   the data
    coverage/<TABLE>/<YYYY-MM>.json                    per-file day statistics (checks read these, not the data)
    manifest/<YYYY-MM>.jsonl                           source files used, by the month their data is about
    raw/<source>/<YYYY-MM>/<bundle>.zip                reports AEMO deletes, as saved
    raw/manifest/<YYYY-MM>.csv                         what is in those bundles
    runs/<job>/<YYYY-MM>/<run>.json                    run records

A job never holds the whole store. `pull` writes a zero-byte placeholder for every data file in
the bucket (so the store's own file functions see what exists without downloading it) and fetches
only the small coverage and manifest files for the months asked for. The job then runs on the
local store as usual. `push` uploads what the job wrote and deletes what it removed:

- uploads first, deletions last, so a failure part way leaves extra files, never missing ones;
- only daily data files (day-*.parquet) may ever be deleted; anything else refuses the push;
- a zero-byte file is never uploaded (a placeholder must never overwrite data);
- before anything is written, the bucket's total plus the new bytes minus the deleted bytes must
  stay under the guard (60 GB, about US$0.93 a month at US$0.0185 per GB-month). Raising it is a
  spend-cap change, so it needs the project owner's decision.

Keys stay in GitHub secrets: the workflows pass them in as R2_ACCESS_KEY_ID and
R2_SECRET_ACCESS_KEY. Nothing here prints them.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import re
import shutil
from dataclasses import dataclass, field

ACCOUNT_ID = "732e03784574ac9dc6ee07b3d0b380a4"
BUCKET = "nem2050-aemo"
GUARD_BYTES = 60 * 10**9
DELETABLE = "parquet/*/version=*/month=*/day-*.parquet"
STATE_FILE = ".r2-state.json"


class GuardError(Exception):
    """A write that would take the bucket past the size guard."""


class PushRefused(Exception):
    """A push that would delete something other than daily data files, or overwrite data with nothing."""


class LocalBucket:
    """A folder standing in for the bucket (tests and dry runs)."""

    def __init__(self, root: str):
        self.root = root
        os.makedirs(root, exist_ok=True)

    def _path(self, key: str) -> str:
        if key.startswith("/") or ".." in key.split("/"):
            raise ValueError(key)
        return os.path.join(self.root, *key.split("/"))

    def list(self, prefix: str = "") -> dict[str, int]:
        out = {}
        for dirpath, _, names in os.walk(self.root):
            for n in names:
                p = os.path.join(dirpath, n)
                k = os.path.relpath(p, self.root).replace(os.sep, "/")
                if k.startswith(prefix):
                    out[k] = os.path.getsize(p)
        return out

    def download(self, key: str, path: str) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        shutil.copyfile(self._path(key), path)

    def upload(self, path: str, key: str) -> None:
        dest = self._path(key)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(path, dest)

    def put_bytes(self, key: str, data: bytes) -> None:
        dest = self._path(key)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as fh:
            fh.write(data)

    def get_bytes(self, key: str) -> bytes:
        with open(self._path(key), "rb") as fh:
            return fh.read()

    def delete(self, keys: list[str]) -> None:
        for k in keys:
            try:
                os.remove(self._path(k))
            except FileNotFoundError:
                pass


class R2Bucket:
    """The real bucket, through R2's S3-compatible API."""

    def __init__(self, access_key: str, secret_key: str, account_id: str = ACCOUNT_ID, bucket: str = BUCKET):
        import boto3
        from boto3.s3.transfer import TransferConfig
        from botocore.config import Config

        self.bucket = bucket
        self.client = boto3.client(
            "s3", endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
            aws_access_key_id=access_key, aws_secret_access_key=secret_key,
            config=Config(signature_version="s3v4", region_name="auto",
                          retries={"max_attempts": 6, "mode": "standard"},
                          request_checksum_calculation="when_required",
                          response_checksum_validation="when_required"))
        self.transfer = TransferConfig(multipart_threshold=64 * 2**20, multipart_chunksize=64 * 2**20,
                                       max_concurrency=4)

    @classmethod
    def from_env(cls) -> "R2Bucket":
        key, secret = os.environ.get("R2_ACCESS_KEY_ID", ""), os.environ.get("R2_SECRET_ACCESS_KEY", "")
        if not key or not secret:
            raise SystemExit("R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY must be set (from GitHub secrets)")
        return cls(key, secret, os.environ.get("R2_ACCOUNT_ID", ACCOUNT_ID), os.environ.get("R2_BUCKET", BUCKET))

    def list(self, prefix: str = "") -> dict[str, int]:
        out = {}
        for page in self.client.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=prefix):
            for o in page.get("Contents", []):
                out[o["Key"]] = o["Size"]
        return out

    def written(self) -> dict:
        """When each file was last written."""
        pages = self.client.get_paginator("list_objects_v2").paginate(Bucket=self.bucket)
        return {o["Key"]: o["LastModified"] for page in pages for o in page.get("Contents", [])}

    def download(self, key: str, path: str) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".part"
        self.client.download_file(self.bucket, key, tmp, Config=self.transfer)
        os.replace(tmp, path)

    def upload(self, path: str, key: str) -> None:
        self.client.upload_file(path, self.bucket, key, Config=self.transfer)

    def put_bytes(self, key: str, data: bytes) -> None:
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data)

    def get_bytes(self, key: str) -> bytes:
        return self.client.get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def delete(self, keys: list[str]) -> None:
        for i in range(0, len(keys), 1000):
            chunk = [{"Key": k} for k in keys[i:i + 1000]]
            resp = self.client.delete_objects(Bucket=self.bucket, Delete={"Objects": chunk, "Quiet": True})
            if resp.get("Errors"):
                raise RuntimeError(f"R2 refused {len(resp['Errors'])} deletions: {resp['Errors'][0]}")


# ---------- copying a store down and up ----------

def _md5(path: str) -> str:
    h = hashlib.md5()  # noqa: S324 - change detection only
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _month_of(key: str) -> str | None:
    m = re.search(r"(\d{4}-\d{2})(?:\.json|\.jsonl|\.csv)$", key)
    return m.group(1) if m else None


@dataclass
class Pulled:
    listing: dict[str, int]
    downloaded: list[str] = field(default_factory=list)
    placeholders: int = 0


DATA_KEY = re.compile(r"^parquet/([A-Z0-9_]+)/version=\d+/month=(\d{4}-\d{2})/")


def pull(bucket, store: str, months: set[str] | None = None, prefixes: tuple[str, ...] = ("coverage/", "manifest/"),
         data: bool = True, always: tuple[str, ...] = (), data_tables: tuple[str, ...] = (), snapshot_tables: tuple[str, ...] = ()) -> Pulled:
    """Mirror the bucket into `store`: placeholders for data files (real copies for the tables in
    `data_tables`, for `months`, and the newest snapshot of those in `snapshot_tables`), real copies of the small files in `prefixes` for `months` (None: every
    month) and of every file under `always`. Records what was there so `push` can tell what changed."""
    listing = bucket.list("")
    got = Pulled(listing)
    hashes = {}
    snaps: dict[str, str] = {}
    for key in listing:
        p = key.split("/")
        if len(p) == 5 and p[0] == "parquet" and p[1] in snapshot_tables and p[3].startswith("snapshot="):
            snaps[p[1]] = max(snaps.get(p[1], ""), p[3])
    for key, size in sorted(listing.items()):
        local = os.path.join(store, *key.split("/"))
        dk = DATA_KEY.match(key) if data_tables else None
        if (dk and dk.group(1) in data_tables and (months is None or dk.group(2) in months)
                or snaps and key.startswith("parquet/") and snaps.get(key.split("/")[1]) == key.split("/")[3]):
            if not os.path.exists(local) or os.path.getsize(local) != size:
                os.makedirs(os.path.dirname(local), exist_ok=True)
                bucket.download(key, local)
                got.downloaded.append(key)
        elif key.startswith("parquet/"):
            if data and not os.path.exists(local):
                os.makedirs(os.path.dirname(local), exist_ok=True)
                open(local, "wb").close()
                got.placeholders += 1
        elif (key.startswith(prefixes) and (months is None or _month_of(key) in months)) or (always and key.startswith(always)):
            bucket.download(key, local)
            got.downloaded.append(key)
            hashes[key] = _md5(local)
    with open(os.path.join(store, STATE_FILE), "w") as fh:
        json.dump({"listing": listing, "hashes": hashes}, fh)
    return got


@dataclass
class Plan:
    uploads: list[tuple[str, str, int]]  # local path, key, bytes
    deletes: list[str]
    total_before: int
    total_after: int


def plan_push(store: str, prefixes: tuple[str, ...] = ("parquet/", "coverage/", "manifest/", "raw/", "runs/")) -> Plan:
    """What `push` would do, from the state `pull` recorded and the files in `store` now."""
    try:
        with open(os.path.join(store, STATE_FILE)) as fh:
            state = json.load(fh)
    except FileNotFoundError:
        state = {"listing": {}, "hashes": {}}
    listing, hashes = state["listing"], state["hashes"]
    uploads, present = [], set()
    for dirpath, _, names in os.walk(store):
        for n in names:
            path = os.path.join(dirpath, n)
            key = os.path.relpath(path, store).replace(os.sep, "/")
            if not key.startswith(prefixes) or n.endswith((".tmp", ".part")):
                continue
            present.add(key)
            size = os.path.getsize(path)
            if size == 0:
                if key not in listing:
                    raise PushRefused(f"{key} is empty and not in the bucket")
                continue  # a placeholder: unchanged
            if key not in listing:
                uploads.append((path, key, size))
            elif key in hashes:
                if hashes[key] != _md5(path):
                    uploads.append((path, key, size))  # changed since it was copied down or up
            elif size != listing[key]:
                uploads.append((path, key, size))  # a data file rewritten in this run (placeholders are empty)
    deletes = []
    for key in listing:
        if key.startswith("parquet/") and key not in present:
            if not fnmatch.fnmatch(key, DELETABLE):
                raise PushRefused(f"would delete {key}: only daily data files may be deleted")
            deletes.append(key)
    before = sum(listing.values())
    replaced = sum(listing.get(k, 0) for _, k, _ in uploads)
    after = before - replaced - sum(listing[k] for k in deletes) + sum(s for _, _, s in uploads)
    uploads.sort(key=lambda u: (not u[1].startswith(("parquet/", "raw/")) or u[1].startswith("raw/manifest/"), u[1]))
    return Plan(uploads, sorted(deletes), before, after)


def check_guard(plan: Plan, limit: int = GUARD_BYTES, reserve: int = 0, current_total: int | None = None) -> None:
    """Refuse a push that would take the bucket past `limit` (less `reserve`, room kept for jobs running
    at the same time). `current_total` is the bucket's size listed just before the push, if newer."""
    before = plan.total_before if current_total is None else current_total
    growth = plan.total_after - plan.total_before
    if growth > 0 and before + growth > limit - reserve:
        raise GuardError(f"this write would take the bucket from {before / 1e9:.2f} GB to "
                         f"{(before + growth) / 1e9:.2f} GB, past the {limit / 1e9:.0f} GB guard"
                         + (f" less {reserve / 1e9:.0f} GB kept for parallel jobs" if reserve else ""))


def push(bucket, store: str, limit: int = GUARD_BYTES, reserve: int = 0, dry_run: bool = False) -> dict:
    plan = plan_push(store)
    current = sum(bucket.list("").values())
    check_guard(plan, limit, reserve, current)
    out = {"uploaded": 0, "uploaded_bytes": 0, "deleted": 0, "bucket_bytes_before": current,
           "bucket_bytes_after": current + plan.total_after - plan.total_before}
    if dry_run:
        out.update(would_upload=len(plan.uploads), would_delete=len(plan.deletes))
        return out
    state_path = os.path.join(store, STATE_FILE)
    try:
        with open(state_path) as fh:
            state = json.load(fh)
    except FileNotFoundError:
        state = {"listing": {}, "hashes": {}}
    for path, key, size in plan.uploads:
        bucket.upload(path, key)
        out["uploaded"] += 1
        out["uploaded_bytes"] += size
        state["listing"][key] = size
        state["hashes"][key] = _md5(path)
    if plan.deletes:
        bucket.delete(plan.deletes)
        out["deleted"] = len(plan.deletes)
        for k in plan.deletes:
            state["listing"].pop(k, None)
            state["hashes"].pop(k, None)
    with open(state_path, "w") as fh:  # a second push in the same run sends only what changed since
        json.dump(state, fh)
    return out


def bucket_summary(bucket, listing: dict[str, int] | None = None) -> dict:
    """Size by top-level folder, for run records and the watchdog."""
    by: dict[str, list[int]] = {}
    for key, size in (bucket.list("") if listing is None else listing).items():
        top = key.split("/")[0]
        c = by.setdefault(top, [0, 0])
        c[0] += 1
        c[1] += size
    total = sum(v[1] for v in by.values())
    return {"total_bytes": total, "guard_bytes": GUARD_BYTES, "folders": {k: {"files": v[0], "bytes": v[1]} for k, v in by.items()}}


# ---------- proving the keys ----------

def key_check(write, read, run_id: str = "local") -> dict:
    """Write a small object with the write key, read it back with the read key, check the read key can
    neither write nor delete, then remove it. Returns the steps and whether each went as expected."""
    key = f"checks/key-check-{run_id}.txt"
    body = f"nem2050-explorer key check, run {run_id}\n".encode()
    steps = []

    def step(name, fn, expect_ok=True):
        try:
            result = fn()
            ok = expect_ok
            detail = "done" if result is None else result
        except Exception as e:  # noqa: BLE001 - the expected refusals land here
            ok = not expect_ok
            detail = type(e).__name__ + (": " + _code(e) if _code(e) else "")
        steps.append({"step": name, "as_expected": ok, "detail": detail})
        return ok

    step("write key writes a test object", lambda: write.put_bytes(key, body))
    step("write key lists it", lambda: None if key in write.list("checks/") else (_ for _ in ()).throw(KeyError(key)))
    step("read key reads it back unchanged", lambda: None if read.get_bytes(key) == body else (_ for _ in ()).throw(ValueError("different bytes")))
    step("read key cannot write", lambda: read.put_bytes(f"checks/read-key-must-not-write-{run_id}.txt", b"x"), expect_ok=False)
    step("read key cannot delete", lambda: _delete_one(read, key), expect_ok=False)
    step("write key deletes the test object", lambda: write.delete([key]))
    step("it is gone", lambda: None if key not in write.list("checks/") else (_ for _ in ()).throw(KeyError("still there")))
    stray = [k for k in write.list("checks/") if "read-key-must-not-write" in k]
    if stray:  # the read key wrote after all: clean up and fail loudly
        write.delete(stray)
        steps.append({"step": "no stray object from the read key", "as_expected": False, "detail": stray})
    return {"ok": all(s["as_expected"] for s in steps), "steps": steps}


def _delete_one(bucket, key):
    if isinstance(bucket, R2Bucket):
        bucket.client.delete_object(Bucket=bucket.bucket, Key=key)
        # R2 answers a forbidden delete with an error; a "success" here means the key could delete.
        return "deleted"
    bucket.delete([key])
    return "deleted"


def _code(e) -> str:
    resp = getattr(e, "response", None)
    if isinstance(resp, dict):
        err = resp.get("Error", {})
        return f"{err.get('Code', '')} (HTTP {resp.get('ResponseMetadata', {}).get('HTTPStatusCode', '?')})"
    return ""
