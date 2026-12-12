"""Solve the scenario's arrays (standard_form.py) with NVIDIA cuOpt on a GPU, in memory.

cuOpt (Apache-2.0) takes the constraint matrix in CSR form with row and column bounds through
its Python DataModel, so the model goes from Pyomo to the GPU without an MPS or LP file. Needs a
CUDA GPU and the cuopt-cu12 package; nothing here needs a licence.

Tolerances: --tol sets cuOpt's relative primal, dual and gap tolerances, as the ops repository's
gpu-pdlp runs set them through cuopt_cli; the absolute tolerances keep cuOpt's defaults unless
--cuopt name=value sets them.
"""
from __future__ import annotations

import time

import numpy as np

METHODS = {"concurrent": 0, "pdlp": 1, "dual-simplex": 2, "barrier": 3}


def solve(sf, tol: float, method: str = "pdlp", time_limit: float = 3600.0, extra: dict | None = None) -> dict:
    from cuopt import linear_programming as lp
    from cuopt.linear_programming.solver.solver_parameters import get_solver_parameter_names

    known = set(get_solver_parameter_names())
    params = {"method": METHODS[method], "time_limit": float(time_limit),
              "relative_primal_tolerance": tol, "relative_dual_tolerance": tol, "relative_gap_tolerance": tol,
              "log_to_console": True}
    params.update(extra or {})
    unknown = sorted(set(params) - known)
    if unknown:
        raise SystemExit(f"cuOpt does not know these parameters: {unknown}. It knows: {sorted(known)}")

    t = time.time()
    A = sf.A
    dm = lp.DataModel()
    dm.set_csr_constraint_matrix(A.data.astype(np.float64), A.indices.astype(np.int32), A.indptr.astype(np.int32))
    dm.set_constraint_lower_bounds(sf.row_lo)
    dm.set_constraint_upper_bounds(sf.row_hi)
    dm.set_variable_lower_bounds(sf.col_lo)
    dm.set_variable_upper_bounds(sf.col_hi)
    dm.set_objective_coefficients(sf.c)
    if sf.c_offset:
        dm.set_objective_offset(sf.c_offset)
    dm.set_maximize(False)
    settings = lp.SolverSettings()
    for k, v in params.items():
        settings.set_parameter(k, v)
    handover = time.time() - t

    t = time.time()
    sol = lp.Solve(dm, settings)
    wall = time.time() - t
    x = np.asarray(sol.get_primal_solution(), dtype=np.float64)
    stats = {}
    try:
        stats = {k: (v.item() if hasattr(v, "item") else v) for k, v in (sol.get_lp_stats() or {}).items()}
    except Exception as e:  # stats are a nice-to-have
        stats = {"error": str(e)}
    status = sol.get_termination_status()
    return {
        "x": x,
        "status": getattr(status, "name", str(status)),
        "status_reason": str(sol.get_termination_reason()) if hasattr(sol, "get_termination_reason") else None,
        "objective": float(sol.get_primal_objective()),
        "dual_objective": float(sol.get_dual_objective()),
        "solver_seconds": float(sol.get_solve_time()),
        "wall_seconds": round(wall, 2),
        "handover_seconds": round(handover, 2),
        "solved_by": str(sol.get_solved_by()) if hasattr(sol, "get_solved_by") else None,
        "stats": stats,
        "params": params,
    }
