#!/usr/bin/env python3
"""Item 14 (speed list): how well a surrogate trained on library runs predicts a run it never saw.

    python3 scripts/surrogate_loo.py [--targets data/targets/gencost-2026-27-draft-slcoe.csv]
        [--out data/surrogate/loo-1.json] [--summary data/surrogate/loo-1.md]

The library today is the thirteen published 2050 scenarios (the GenCost 2026-27 draft SLCOE
tables), which differ in one input only: the renewable share target. The surrogate takes that
share and returns every number in the annual cost, average cost, generation and capacity
tables. Each method is scored by leave-one-out: drop one scenario, fit on the other twelve,
predict the dropped one, compare with the published number. Fossil97 and Ren97 are the ends
of the range, so leaving them out means extrapolating; they are scored apart from the
eleven interior scenarios.

Methods: piecewise linear interpolation, PCHIP (shape-preserving cubic) and least-squares
polynomials of degree 2 and 3 in the share. Every method predicts in microseconds.

What this does not test: inputs other than the renewable share (costs, weather years, build
limits). The library has no runs that vary those yet; sweep 1 (data/sweeps/sweep-1.json) is
the first. Until its results exist, a surrogate for those inputs has nothing to learn from.
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

ROOT = Path(__file__).resolve().parent.parent
TARGETS = ROOT / "data/targets/gencost-2026-27-draft-slcoe.csv"

# Renewable share target (%) each scenario is named for. FossilNN means NN% fossil, so 100-NN%
# renewable; Even is 50%. This is the input a visitor would choose.
SHARE = {
    "Fossil97": 3, "Fossil95": 5, "Fossil90": 10, "Fossil80": 20, "Fossil70": 30,
    "Fossil60": 40, "Even": 50, "Ren60": 60, "Ren70": 70, "Ren80": 80, "Ren90": 90,
    "Ren95": 95, "Ren97": 97,
}
TABLES = ("annual_cost", "average_cost", "generation", "capacity")


def load(path: Path) -> dict[tuple[str, str], dict[str, float]]:
    out: dict[tuple[str, str], dict[str, float]] = defaultdict(dict)
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["table"] in TABLES:
                out[(r["table"], r["item"])][r["scenario"]] = float(r["value"])
    return out


def fit_predict(method: str, x: np.ndarray, y: np.ndarray, xq: float) -> float:
    if method == "linear":
        # np.interp clamps outside the range; extrapolate linearly from the end pair instead.
        if xq < x[0]:
            return float(y[0] + (y[1] - y[0]) * (xq - x[0]) / (x[1] - x[0]))
        if xq > x[-1]:
            return float(y[-1] + (y[-1] - y[-2]) * (xq - x[-1]) / (x[-1] - x[-2]))
        return float(np.interp(xq, x, y))
    if method == "pchip":
        return float(PchipInterpolator(x, y, extrapolate=True)(xq))
    if method.startswith("poly"):
        deg = int(method[4:])
        return float(np.polyval(np.polyfit(x, y, deg), xq))
    raise ValueError(method)


METHODS = ("linear", "pchip", "poly2", "poly3")


def loo(data, methods=METHODS):
    scen = sorted(SHARE, key=SHARE.get)
    ends = {scen[0], scen[-1]}
    rows = []
    t0 = time.perf_counter()
    n_pred = 0
    for (table, item), vals in data.items():
        if set(vals) != set(SHARE):
            continue
        for m in methods:
            for s in scen:
                train = [t for t in scen if t != s]
                x = np.array([SHARE[t] for t in train], float)
                y = np.array([vals[t] for t in train], float)
                p = fit_predict(m, x, y, SHARE[s])
                n_pred += 1
                rows.append({"table": table, "item": item, "method": m, "scenario": s,
                             "end": s in ends, "published": vals[s], "predicted": p})
    secs = time.perf_counter() - t0
    return rows, secs / max(n_pred, 1)


def summarise(rows, data):
    """Errors that matter to a visitor: total annual cost and average cost (%), and the
    generation mix (each technology's share of total generation, in percentage points)."""
    out = {}
    by = defaultdict(list)
    for r in rows:
        by[(r["method"], r["table"], r["item"])].append(r)
    gen_tot = data[("generation", "Total")]
    for m in METHODS:
        res = {}
        for key, label in ((("annual_cost", "Total"), "total_annual_cost_pct"),
                           (("average_cost", "Total"), "average_cost_pct")):
            rs = by[(m,) + key]
            for part, sel in (("interior", [r for r in rs if not r["end"]]),
                              ("ends", [r for r in rs if r["end"]])):
                e = [100 * (r["predicted"] - r["published"]) / r["published"] for r in sel]
                res[f"{label}_{part}"] = {
                    "mean_abs": round(float(np.mean(np.abs(e))), 2),
                    "max_abs": round(float(np.max(np.abs(e))), 2),
                    "worst": max(sel, key=lambda r: abs(r["predicted"] - r["published"]))["scenario"],
                }
        # Generation mix: predicted GWh over published total, against published share.
        mix_err = defaultdict(list)
        for (mm, table, item), rs in by.items():
            if mm != m or table != "generation" or item == "Total":
                continue
            for r in rs:
                tot = gen_tot[r["scenario"]]
                pp = 100 * (r["predicted"] - r["published"]) / tot
                mix_err["ends" if r["end"] else "interior"].append((abs(pp), item, r["scenario"]))
        for part, errs in mix_err.items():
            worst = max(errs)
            res[f"generation_mix_pp_{part}"] = {
                "mean_abs": round(float(np.mean([e[0] for e in errs])), 2),
                "max_abs": round(worst[0], 2), "worst": f"{worst[1]} in {worst[2]}"}
        out[m] = res
    return out


def to_markdown(summary, per_pred_s, targets: Path) -> str:
    lines = [
        "# Surrogate leave-one-out test (speed list item 14)",
        "",
        f"Library: the thirteen published 2050 scenarios in `{targets.relative_to(ROOT)}`, "
        "one input (renewable share target). Each scenario is left out in turn and predicted "
        "from the other twelve. Fossil97 and Ren97 are the ends of the range, so leaving them "
        "out means extrapolating; they are scored separately.",
        "",
        f"Prediction time: {per_pred_s * 1e6:.0f} microseconds a number (fit included).",
        "",
        "| Method | Total cost, interior: mean / max % | Total cost, ends: max % "
        "| Average cost, interior: mean / max % | Generation mix, interior: mean / max pp "
        "| Generation mix, ends: max pp |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for m, r in summary.items():
        tc, te = r["total_annual_cost_pct_interior"], r["total_annual_cost_pct_ends"]
        ac = r["average_cost_pct_interior"]
        gi, ge = r["generation_mix_pp_interior"], r["generation_mix_pp_ends"]
        lines.append(
            f"| {m} | {tc['mean_abs']} / {tc['max_abs']} ({tc['worst']}) | {te['max_abs']} ({te['worst']}) "
            f"| {ac['mean_abs']} / {ac['max_abs']} ({ac['worst']}) "
            f"| {gi['mean_abs']} / {gi['max_abs']} ({gi['worst']}) | {ge['max_abs']} ({ge['worst']}) |")
    lines += [
        "",
        "pp: percentage points of total generation.",
        "",
        "Limits: this covers the renewable share only. The library has no runs that vary other "
        "inputs, so a surrogate for those can't be trained or tested until sweep results exist. "
        "Leaving one scenario out doubles the gap between neighbours, so a share between two "
        "library runs is likely predicted better than this, though that is not tested here.",
        "",
        "Source: GenCost 2026-27 consultation draft, © CSIRO, CC BY 4.0.",
    ]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--targets", type=Path, default=TARGETS)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--summary", type=Path)
    a = ap.parse_args(argv)
    data = load(a.targets)
    rows, per_pred = loo(data)
    summary = summarise(rows, data)
    rec = {"item": 14, "library": a.targets.resolve().relative_to(ROOT).as_posix(),
           "input": "renewable share target (%)", "share": SHARE, "methods": list(METHODS),
           "seconds_per_prediction": per_pred, "summary": summary}
    md = to_markdown(summary, per_pred, a.targets.resolve())
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(rec, indent=1) + "\n")
    if a.summary:
        a.summary.parent.mkdir(parents=True, exist_ok=True)
        a.summary.write_text(md)
    print(md)
    return rec


if __name__ == "__main__":
    main()
