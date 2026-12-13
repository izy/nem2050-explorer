#!/usr/bin/env python3
"""List a sweep's cases, for a workflow or a person (data/sweeps/<name>.json).

    python3 scripts/sweep.py data/sweeps/sweep-1.json              # every batch, with holds
    python3 scripts/sweep.py data/sweeps/sweep-1.json --batch B    # batch B's cases, one "TEST CASE" a line
    python3 scripts/sweep.py data/sweeps/sweep-1.json --batch B --format csv   # "C05:low,C05:high,..."

"base" (no test applied) is listed as "base". A held batch is listed only with --include-held.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def load(path: Path | str) -> dict:
    return json.loads(Path(path).read_text())


def entries(sweep: dict, batch: str | None = None, include_held: bool = False) -> list[tuple[str, str | None]]:
    out = []
    names = [b["name"] for b in sweep["batches"]]
    if batch is not None and batch not in names:
        raise SystemExit(f"no batch {batch!r}: {', '.join(names)}")
    for b in sweep["batches"]:
        if batch is not None and b["name"] != batch:
            continue
        if b.get("hold") and not include_held and batch is None:
            continue
        for e in b["cases"]:
            t, _, c = e.partition(" ")
            out.append((t, c or None))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sweep", type=Path)
    ap.add_argument("--batch")
    ap.add_argument("--include-held", action="store_true")
    ap.add_argument("--format", choices=["lines", "csv"], default="lines")
    a = ap.parse_args()
    sw = load(a.sweep)
    if a.batch is None and a.format == "lines":
        for b in sw["batches"]:
            hold = f"  (held: {b['hold']})" if b.get("hold") else ""
            print(f"{b['name']}: {len(b['cases'])} cases{hold}")
            for e in b["cases"]:
                print(f"  {e}")
        return 0
    es = entries(sw, a.batch, a.include_held)
    if a.format == "csv":
        print(",".join(t if c is None else f"{t}:{c}" for t, c in es))
    else:
        for t, c in es:
            print(t if c is None else f"{t} {c}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
