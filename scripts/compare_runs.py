#!/usr/bin/env python3
"""Compare two runs' results.csv files (from scripts/sem_results.py) row by row.

Used to check our Pyomo or linopy model against a GAMS reference run of the same scenario.
Each row (table, item, scenario, view) is compared; "both" counts as either view.

    python3 scripts/compare_runs.py <reference results.csv> <our results.csv> [--rel 1e-4] [--abs 1e-3] [--md out.md]

A row passes when |ours - reference| <= max(abs, rel * |reference|). The defaults are far
tighter than the match tolerances against CSIRO's rounded figures: two solves of the same LP
to an interior point tolerance of 1e-4 should agree on totals to about that, while a capacity
split between near-equal options can move more. Exit status 0 when every row passes.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


def load(path: str) -> dict[tuple, float]:
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            views = ("solved", "csiro_reporting") if r.get("view", "both") == "both" else (r["view"],)
            for v in views:
                out[(r["table"], r["item"], r["unit"], r["scenario"], v)] = float(r["value"])
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reference")
    ap.add_argument("ours")
    ap.add_argument("--rel", type=float, default=1e-4)
    ap.add_argument("--abs", type=float, default=1e-3)
    ap.add_argument("--md")
    a = ap.parse_args()
    ref, ours = load(a.reference), load(a.ours)
    rows, bad = [], 0
    for k in sorted(set(ref) | set(ours)):
        r, o = ref.get(k), ours.get(k)
        if r is None or o is None:
            status, d = "missing", None
        else:
            d = o - r
            status = "pass" if abs(d) <= max(a.abs, a.rel * abs(r)) else "differs"
        bad += status != "pass"
        rows.append((k, r, o, d, status))
    worst = max((abs(d) / abs(r) for (_k, r, _o, d, _s) in rows if d is not None and r), default=0.0)
    lines = [f"Rows: {len(rows)}, passed {len(rows) - bad}, differ or missing {bad} "
             f"(rel {a.rel:g}, abs {a.abs:g}). Largest relative difference: {worst:.2e}.", "",
             "| Table | Item | Unit | Scenario | View | Reference | Ours | Difference | Status |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for (t, i, u, s, v), r, o, d, st in rows:
        if st != "pass" or i == "Total":
            lines.append(f"| {t} | {i} | {u} | {s} | {v} | {r} | {o} | {'' if d is None else f'{d:+.6g}'} | {st} |")
    text = "\n".join(lines)
    print(text)
    if a.md:
        Path(a.md).write_text(text + "\n")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
