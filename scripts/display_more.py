#!/usr/bin/env python3
"""Runs one module of scripts/display/more/ (see its docstring), or every one that keeps itself up to date.

    python3 -I scripts/display_more.py MODULE [words ...] --shard 0/1 --store STORE --out OUT
    python3 -I scripts/display_more.py daily --store STORE --out OUT

daily runs each module's daily(ctx), where it has one, one after another: a fault in one is said and never stops the rest.
"""
import argparse
import importlib
import json
import os
import pkgutil
import re
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from display import build, more  # noqa: E402


def context(mod, args, shard, store, out, bucket=None, aemo=None):
    if aemo is None:
        from aemo import r2
        aemo = r2.R2Bucket(os.environ["R2_ACCESS_KEY_ID"], os.environ["R2_SECRET_ACCESS_KEY"]) if os.environ.get("R2_ACCESS_KEY_ID") else None
    if bucket is None:
        bucket = build.site_bucket(*build.site_keys())
    return more.Context(args, shard, store, out, aemo, more.Site(bucket, mod.PREFIX))


def names() -> list[str]:
    return sorted(m.name for m in pkgutil.iter_modules(more.__path__))


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("module")
    p.add_argument("words", nargs="*")
    p.add_argument("--shard", default="0/1")
    p.add_argument("--store", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    if not re.fullmatch(r"\d{1,2}/\d{1,2}", a.shard):
        raise SystemExit("--shard is i/n, from 0")
    shard = tuple(int(x) for x in a.shard.split("/"))
    if a.module == "daily":
        bucket, bad = build.site_bucket(*build.site_keys()), 0
        for n in names():
            mod = importlib.import_module(f"display.more.{n}")
            if not hasattr(mod, "daily"):
                continue
            ctx = context(mod, [], (0, 1), os.path.join(a.store, n), a.out, bucket)
            try:
                said = mod.daily(ctx)
                print(f"{n}: {said or 'done'}; {ctx.site.files} files, {ctx.site.bytes / 1e6:.2f} MB written", flush=True)
            except Exception:  # noqa: BLE001
                bad += 1
                print(f"::error::{n} failed\n{traceback.format_exc()}", flush=True)
        return 1 if bad else 0
    if a.module not in names():
        raise SystemExit(f"module: one of {', '.join(names()) or 'none yet'}, or daily")
    mod = importlib.import_module(f"display.more.{a.module}")
    ctx = context(mod, a.words, shard, a.store, a.out)
    said = mod.run(ctx)
    print(f"{a.module}: {said or 'done'}; {ctx.site.files} files, {ctx.site.bytes / 1e6:.2f} MB written", flush=True)
    with open(os.path.join(a.out, f"{a.module}-{shard[0]}.json"), "w") as fh:
        json.dump({"module": a.module, "words": a.words, "shard": a.shard, "files": ctx.site.files, "bytes": ctx.site.bytes, "said": said}, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
