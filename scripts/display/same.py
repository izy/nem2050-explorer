"""Whether production holds what development held when it was checked: every file of the bids folder for some months, in both buckets,
the same but for when it was built. Run after a release that builds past months again in production. Reads only.

    NEMDATA_TARGET=development python3 -I scripts/display_bids.py --same --months 2021-03..2024-08 --store s --out o
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

BUILT = ("built_at", "credit")   # when it was built, and the credit line's year


def wanted(key: str, months: list[str]) -> bool:
    """bids/unit/<unit>/<month>.json, bids/price/<region>/<month>.json, bids/stack/<region>/<day>.json, bids/stats/<month>.json."""
    return key.endswith(".json") and key.rsplit("/", 1)[-1][:7] in months


def compare(prod, dev, months: list[str], threads: int = 32) -> dict:
    """{folder: {both, same, only_production, only_development, differing: [key, fields], ...}}"""
    a, b = prod.list("bids/"), dev.list("bids/")
    ka, kb = ({k for k in x if wanted(k, months)} for x in (a, b))
    out: dict[str, dict] = {}
    at = lambda k: out.setdefault("/".join(k.split("/")[:2]), {"both": 0, "same": 0, "only_production": [], "only_development": [], "differing": []})  # noqa: E731
    for k in sorted(ka - kb):
        at(k)["only_production"].append(k)
    for k in sorted(kb - ka):
        at(k)["only_development"].append(k)

    def one(k: str):
        x, y = json.loads(prod.get_bytes(k)), json.loads(dev.get_bytes(k))
        return k, [f for f in sorted({*x, *y}) if f not in BUILT and x.get(f) != y.get(f)]

    with ThreadPoolExecutor(threads) as pool:
        for k, fields in pool.map(one, sorted(ka & kb)):
            o = at(k)
            o["both"] += 1
            if fields:
                o["differing"].append([k, fields])
            else:
                o["same"] += 1
    return out


def words(rec: dict) -> list[str]:
    return [f"{f}: {o['both']:,} files in both, {o['same']:,} the same; {len(o['only_production']):,} only in production, {len(o['only_development']):,} only in development"
            + "".join(f"; e.g. {n} {o[k][:3]}" for n, k in (("only in production", "only_production"), ("only in development", "only_development"), ("differing", "differing")) if o[k])
            for f, o in sorted(rec.items())]
