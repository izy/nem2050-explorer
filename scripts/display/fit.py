"""Whether a unit's published offers fit what it was dispatched to do: in how many of the intervals a unit ran, or charged or
pumped, was its target above the megawatts on offer in that direction. AEMO can't dispatch a unit above its offer except in a few
cases (ramping, direction by AEMO, a unit following its own output), so a month where many don't fit holds the wrong offers. It
uses nothing the build uses to choose an offer, so it catches a wrong choice that a rebuild by the same rule would repeat.

    count(file)                       {"GEN": [running, above], "LOAD": [...]} of one bids/unit file
    run(site_bucket, months, ...)     every load and battery of each month, and some generators
"""
from __future__ import annotations

import json
import random
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

MW, LIMIT_PCT, LEAST = 0.5, 3.0, 300   # above by more than this counts; a month's loads above this share, on this many intervals, is a fault


def count(f: dict) -> dict[str, list[int]]:
    out = {"GEN": [0, 0], "LOAD": [0, 0]}
    sides = {d: (b or {}).get("runs") or [] for d, b in (f.get("bids") or {}).items()}
    at, cur = {d: 0 for d in sides}, {d: None for d in sides}
    whole = f.get("type") == "LOAD" and not f.get("demand_response")
    for i, t in enumerate(f.get("target") or []):
        for d, runs in sides.items():
            while at[d] < len(runs) and runs[at[d]][0] <= i:
                cur[d] = runs[at[d]][1]
                at[d] += 1
        if t is None or abs(t) <= MW:
            continue
        d = "LOAD" if t < 0 or whole else "GEN"
        if d in sides:
            out[d][0] += 1
            out[d][1] += cur[d] is None or abs(t) > cur[d] + MW
    return out


def share(n: list[int]) -> float:
    return round(100 * n[1] / n[0], 2) if n[0] else 0.0


def faults(by_month: dict[str, dict]) -> list[str]:
    """The months whose loads' and batteries' offers don't fit."""
    return [m for m, r in sorted(by_month.items()) if r["LOAD"][0] >= LEAST and share(r["LOAD"]) > LIMIT_PCT]


def run(site_bucket, months: list[str] | None, generators: int = 25, seed: int = 0, threads: int = 32) -> dict[str, dict]:
    units = json.loads(site_bucket.get_bytes("bids/units.json"))["units"]
    listing = [k for k in site_bucket.list("bids/unit/") if k.endswith(".json")]
    by: dict[str, list[str]] = defaultdict(list)
    for k in listing:
        by[k.rsplit("/", 1)[-1][:7]].append(k)
    rng, out = random.Random(seed), {}
    kind = lambda k: (units.get(k.split("/")[2]) or {}).get("type")  # noqa: E731
    with ThreadPoolExecutor(threads) as pool:
        for m in sorted(by):
            if months is not None and m not in months:
                continue
            two = [k for k in by[m] if kind(k) in ("LOAD", "BIDIRECTIONAL")]
            gens = sorted(set(by[m]) - set(two))
            r = out[m] = {"GEN": [0, 0], "LOAD": [0, 0], "units": {}}
            for k, c in pool.map(lambda k: (k, count(json.loads(site_bucket.get_bytes(k)))), two + rng.sample(gens, min(generators, len(gens)))):
                for d in ("GEN", "LOAD"):
                    r[d] = [a + b for a, b in zip(r[d], c[d])]
                    if c[d][0] >= 50 and share(c[d]) > 10:
                        r["units"][f"{k.split('/')[2]} {d}"] = share(c[d])
            print(f"fit {m}: generating {r['GEN'][0]:,} intervals, {share(r['GEN'])}% above the offer; charging or pumping {r['LOAD'][0]:,}, {share(r['LOAD'])}%"
                  + (f"; {len(r['units'])} units over 10%: {dict(sorted(r['units'].items(), key=lambda x: -x[1])[:6])}" if r["units"] else ""), flush=True)
    return out
