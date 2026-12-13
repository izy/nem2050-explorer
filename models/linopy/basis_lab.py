#!/usr/bin/env python3
"""Speed list items 9, 10 and 11: reuse a solved run's basis for a nearby run.

    python3 models/linopy/basis_lab.py --lp <scenario.mps[.gz]> [--neighbour <other.mps[.gz]> ...]
        [--cost-edit 'ElecConvCap(WindOn,*)=1.1' ...] [--threads 6] [--tolerance 1e-4]
        [--cold] [--time-limit 1800] [--out record.json]

1. Solve the LP with HiPO and crossover on, to get an optimal basis (the "library run").
2. Item 11, parametric sensitivity: HiGHS's cost ranging on the solved basis. For every
   capacity column (ElecConvCap, ElecStoCap, TxCap), the range its cost can move with the basis,
   and so the build, unchanged. Timed.
3. Item 10, basis reuse after a cost edit: each --cost-edit multiplies the cost of the matching
   columns (fnmatch on GAMS names) by a factor. The old basis stays primal feasible, so primal
   simplex starts from it; dual simplex from the same basis is timed as well.
4. Item 9, warm start from the nearest library run: each --neighbour is another scenario's LP
   from the same builder (same rows and columns; the scenarios differ only in row bounds, such as
   ConMinFossil and ConMaxFossil). The old basis stays dual feasible, so dual simplex starts from it.

--cold also solves each edited or neighbour LP from scratch with HiPO (no crossover), for the
time to beat and to check the objective. Every reuse solve is exact (simplex to optimality); the
record has its time, iterations, objective and status.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import resource
import sys
import time
from pathlib import Path

import numpy as np

CAPACITY = ("ElecConvCap(", "ElecStoCap(", "TxCap(")


def peak_mb() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024


def new_highs(threads: int, quiet: bool = True):
    import highspy
    h = highspy.Highs()
    h.setOptionValue("output_flag", not quiet)
    h.setOptionValue("threads", threads)
    return h


def read(path: Path, threads: int):
    h = new_highs(threads)
    t = time.time()
    h.readModel(str(path))
    return h, round(time.time() - t, 2)


def status(h) -> str:
    return h.modelStatusToString(h.getModelStatus())


def solve(h, opts: dict, time_limit: float) -> dict:
    for k, v in opts.items():
        h.setOptionValue(k, v)
    # HiGHS's run clock keeps counting across runs on one instance, so the limit is set past its reading now.
    h.setOptionValue("time_limit", h.getRunTime() + float(time_limit))
    t = time.time()
    h.run()
    secs = time.time() - t
    info = h.getInfo()
    return {"seconds": round(secs, 2), "status": status(h), "objective": h.getInfo().objective_function_value,
            "simplex_iterations": info.simplex_iteration_count, "ipm_iterations": info.ipm_iteration_count,
            "crossover_iterations": info.crossover_iteration_count,
            "primal_infeasibility": info.max_primal_infeasibility, "dual_infeasibility": info.max_dual_infeasibility}


def simplex_from(h, basis, strategy: int, time_limit: float) -> dict:
    """strategy 1: dual simplex; 4: primal simplex. Starts from basis."""
    h.setBasis(basis)
    return solve(h, {"solver": "simplex", "simplex_strategy": strategy, "presolve": "off"}, time_limit)


def hipo_cold(path: Path, threads: int, tol: float, time_limit: float, crossover: bool, extra: dict) -> tuple:
    h, _ = read(path, threads)
    opts = {"solver": "hipo", "run_crossover": "on" if crossover else "off",
            "ipm_optimality_tolerance": tol, **extra}
    return h, solve(h, opts, time_limit)


def parse_edit(s: str) -> tuple[str, float]:
    pat, _, f = s.rpartition("=")
    if not pat:
        raise SystemExit(f"--cost-edit {s!r}: expected 'pattern=factor'")
    return pat, float(f)


def ranging_summary(h, names: list[str], cost: np.ndarray, col_value: np.ndarray) -> dict:
    t = time.time()
    status_, rg = h.getRanging()
    secs = round(time.time() - t, 2)
    out = {"seconds": secs, "status": str(status_), "columns": []}
    lo = np.array(rg.col_cost_dn.value_)
    hi = np.array(rg.col_cost_up.value_)
    for j, n in enumerate(names):
        if not n.startswith(CAPACITY):
            continue
        c = cost[j]
        rel = lambda v: None if not np.isfinite(v) or c == 0 else round(100 * (v - c) / abs(c), 3)
        out["columns"].append({"name": n, "value": float(col_value[j]), "cost": float(c),
                               "cost_down_pct": rel(lo[j]), "cost_up_pct": rel(hi[j])})
    built = [r for r in out["columns"] if r["value"] > 1e-6]
    widths = [min(abs(r["cost_down_pct"] or np.inf), abs(r["cost_up_pct"] or np.inf)) for r in built]
    if widths:
        out["built_columns"] = len(built)
        out["built_min_pct_move_to_change_basis"] = float(np.min(widths))
        out["built_median_pct_move_to_change_basis"] = float(np.median(widths))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lp", required=True, type=Path)
    ap.add_argument("--neighbour", action="append", default=[], type=Path)
    ap.add_argument("--cost-edit", action="append", default=[], metavar="PATTERN=FACTOR")
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--tolerance", type=float, default=1e-4, help="HiPO ipm_optimality_tolerance")
    ap.add_argument("--option", action="append", default=[], metavar="'name value'",
                    help="extra HiGHS option for the HiPO solves (repeatable), e.g. 'presolve_rule_off 4096'")
    ap.add_argument("--cold", action="store_true", help="also solve each edited or neighbour LP from scratch")
    ap.add_argument("--time-limit", type=float, default=1800)
    ap.add_argument("--reuse-limit", type=float, help="time limit for each simplex start from the old basis "
                    "(default: --time-limit)")
    ap.add_argument("--no-ranging", action="store_true", help="skip item 11's ranging")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    extra = {}
    for o in a.option:
        k, v = o.split(None, 1)
        extra[k] = int(v) if v.lstrip("-").isdigit() else v
    import highspy
    rec = {"lp": a.lp.name, "threads": a.threads, "tolerance": a.tolerance, "options": extra,
           "highspy": highspy.Highs().version() if hasattr(highspy.Highs(), "version") else None}

    def save():
        rec["peak_mem_mb"] = peak_mb()
        if a.out:
            a.out.write_text(json.dumps(rec, indent=1) + "\n")
        print(json.dumps(rec), flush=True)

    # 1. The library run: HiPO with crossover, for a basis.
    h, rec["read_seconds"] = read(a.lp, a.threads)
    lp = h.getLp()
    names = list(lp.col_names_)
    cost0 = np.array(lp.col_cost_)
    rec["rows"], rec["columns"] = lp.num_row_, lp.num_col_
    rec["library_solve"] = solve(h, {"solver": "hipo", "run_crossover": "on",
                                     "ipm_optimality_tolerance": a.tolerance, **extra}, a.time_limit)
    rec["solve_seconds"] = rec["library_solve"]["seconds"]
    basis = h.getBasis()
    if not basis.valid:
        rec["error"] = "no valid basis after crossover"
        save()
        return 1
    col_value = np.array(h.getSolution().col_value)
    save()

    # 2. Item 11: ranging.
    if not a.no_ranging:
        rec["ranging"] = ranging_summary(h, names, cost0, col_value)
        save()
    reuse = a.reuse_limit or a.time_limit

    # 3. Item 10: cost edits from the library basis.
    rec["cost_edits"] = []
    for e in a.cost_edit:
        pat, f = parse_edit(e)
        idx = np.array([j for j, n in enumerate(names) if fnmatch.fnmatchcase(n, pat)], dtype=np.int32)
        r = {"edit": e, "columns": int(len(idx))}
        if len(idx):
            new = cost0[idx] * f
            for strategy, label in ((4, "primal_simplex"), (1, "dual_simplex")):
                h.changeColsCost(len(idx), idx, new)
                r[label] = simplex_from(h, basis, strategy, reuse)
                h.changeColsCost(len(idx), idx, cost0[idx])
            if a.cold:
                hc, _ = read(a.lp, a.threads)
                hc.changeColsCost(len(idx), idx, new)
                r["cold_hipo"] = solve(hc, {"solver": "hipo", "run_crossover": "off",
                                            "ipm_optimality_tolerance": a.tolerance, **extra}, a.time_limit)
                del hc
        rec["cost_edits"].append(r)
        save()

    # 4. Item 9: neighbouring scenarios from the library basis.
    rec["neighbours"] = []
    del h
    for nb in a.neighbour:
        hn, rs = read(nb, a.threads)
        lpn = hn.getLp()
        r = {"lp": nb.name, "read_seconds": rs}
        if (lpn.num_row_, lpn.num_col_) != (rec["rows"], rec["columns"]) or list(lpn.col_names_[:50]) != names[:50]:
            r["error"] = "not the same rows and columns"
        else:
            r["row_bounds_changed"] = int(np.sum(~np.isclose(lpn.row_lower_, lp.row_lower_, equal_nan=True))
                                          + np.sum(~np.isclose(lpn.row_upper_, lp.row_upper_, equal_nan=True)))
            r["costs_changed"] = int(np.sum(~np.isclose(lpn.col_cost_, cost0)))
            r["dual_simplex"] = simplex_from(hn, basis, 1, reuse)
            r["primal_simplex"] = simplex_from(hn, basis, 4, reuse)
            if a.cold:
                _, r["cold_hipo"] = hipo_cold(nb, a.threads, a.tolerance, a.time_limit, False, extra)
        del hn
        rec["neighbours"].append(r)
        save()
    save()
    return 0


if __name__ == "__main__":
    sys.exit(main())
