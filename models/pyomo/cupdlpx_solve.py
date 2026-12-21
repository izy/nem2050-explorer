"""Solve the scenario's arrays (standard_form.py) with cuPDLPx on a GPU, in memory.

cuPDLPx (MIT-Lu-Lab, Apache-2.0; pip package cupdlpx) is a restarted Halpern PDHG solver. Its
Python Model takes the constraint matrix as a SciPy sparse matrix with row and column bounds, so
the arrays go to the GPU as they are, as with cuopt_solve.py. A diagnostic solver for speed tests,
not one any published result uses.

Tolerances: --tol sets cuPDLPx's relative optimality and feasibility tolerances (eps_optimal_relative
and eps_feasible_relative); --cuopt name=value passes any other cuPDLPx parameter by its own name.
"""
from __future__ import annotations

import time

import numpy as np

# cuPDLPx's status codes (cupdlpx.PDLP), named as cuOpt's are in the run record.
STATUS = {0: "Optimal", 1: "PrimalInfeasible", 2: "DualInfeasible", 3: "TimeLimit", 4: "IterationLimit",
          5: "InfeasibleOrUnbounded", 6: "FeasPolishSuccess", -1: "Unspecified"}


def solve(sf, tol: float, time_limit: float = 3600.0, extra: dict | None = None) -> dict:
    import cupdlpx
    from cupdlpx import Model, PDLP

    params = {"eps_optimal_relative": tol, "eps_feasible_relative": tol, "time_sec_limit": float(time_limit),
              "verbose": True}
    params.update(extra or {})
    t = time.time()
    m = Model(objective_vector=sf.c, constraint_matrix=sf.A, constraint_lower_bound=sf.row_lo,
              constraint_upper_bound=sf.row_hi, variable_lower_bound=sf.col_lo, variable_upper_bound=sf.col_hi,
              objective_constant=sf.c_offset)
    m.ModelSense = PDLP.MINIMIZE
    for k, v in params.items():
        m.setParam(k, v)
    handover = time.time() - t
    t = time.time()
    m.optimize()
    wall = time.time() - t
    code = m.Status
    status = STATUS.get(code, f"code {code}")
    x = np.asarray(m.X, dtype=np.float64) if m.X is not None else np.zeros(len(sf.c))
    y = np.asarray(m.Pi, dtype=np.float64) if getattr(m, "Pi", None) is not None else None
    if y is not None and len(y) != len(sf.row_lo):
        y = None
    stats = {}
    for k in ("IterCount", "Runtime", "RescalingTime", "Gap", "RelGap", "RelPrimalResidual", "RelDualResidual"):
        try:
            v = getattr(m, k)
        except Exception:
            continue
        if v is not None:
            stats[k] = float(v) if not isinstance(v, (int, np.integer)) else int(v)
    return {
        "x": x,
        "y": y,
        "warm_start": None,
        "status": status,
        "status_reason": m.StatusName,
        "objective": float(m.ObjVal) if m.ObjVal is not None else float(sf.c @ x + sf.c_offset),
        "dual_objective": float(m.DualObj) if getattr(m, "DualObj", None) is not None else None,
        "solver_seconds": float(stats.get("Runtime", wall)),
        "wall_seconds": round(wall, 2),
        "handover_seconds": round(handover, 2),
        "solved_by": "cuPDLPx",
        "stats": stats,
        "params": params,
        "version": getattr(cupdlpx, "__version__", None),
    }
