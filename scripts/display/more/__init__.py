"""Data files for the MCP server's tools in nemdata/src/more/, one module each.

A module gives:
    PREFIX   the folder (or folders) of the public bucket it writes, for example ("weather/",)
    run(ctx) builds its files

ctx (Context, below) holds: args, the words after the module's name; shard, (i, n), this job's share when the work is split;
store, a scratch folder; out, a folder for the run's record; aemo, the private bucket of AEMO's records, read only
(list, download, get_bytes); site, the public bucket: list, get_bytes, and put(key, doc), which writes JSON and refuses any
key outside PREFIX. The log is public: counts, months and sizes, never AEMO's figures.
"""
from __future__ import annotations

import json
import os


class Site:
    """The public bucket, writing only what the module may."""

    def __init__(self, bucket, prefixes: tuple[str, ...]):
        self.bucket, self.prefixes, self.files, self.bytes = bucket, tuple(prefixes), 0, 0

    def list(self, prefix: str = "") -> dict[str, int]:
        return self.bucket.list(prefix)

    def get_bytes(self, key: str) -> bytes:
        return self.bucket.get_bytes(key)

    def get(self, key: str):
        """A file as parsed JSON, or None where there is none."""
        try:
            return json.loads(self.bucket.get_bytes(key))
        except Exception as e:  # noqa: BLE001
            from display import build
            if build._missing(e):
                return None
            raise

    def put(self, key: str, doc) -> int:
        from display import build
        if not key.startswith(self.prefixes) or not build.SITE_KEYS.match(key):
            raise SystemExit(f"{key}: not a file this module may write")
        data = doc if isinstance(doc, bytes) else (json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n").encode()
        self.bucket.put_bytes(key, data)
        self.files += 1
        self.bytes += len(data)
        return len(data)


class Context:
    def __init__(self, args: list[str], shard: tuple[int, int], store: str, out: str, aemo, site: Site):
        self.args, self.shard, self.store, self.out, self.aemo, self.site = args, shard, store, out, aemo, site
        os.makedirs(store, exist_ok=True)
        os.makedirs(out, exist_ok=True)

    def mine(self, items: list) -> list:
        """This job's share of a list, dealt out in turn."""
        i, n = self.shard
        return [x for k, x in enumerate(items) if k % n == i]
