"""Solve the scenario's arrays (standard_form.py) with HPR-LP on a GPU, in memory.

HPR-LP (PolyU-IOR, MIT licence; the Python version, HPR-LP-Python, on PyTorch) is a Halpern
Peaceman-Rachford method. Its Model.from_arrays takes the constraint matrix as a SciPy sparse matrix
with row and column bounds, so the arrays go to the GPU as they are. A diagnostic solver for speed
tests, not one any published result uses. It is not a pip package: NEM_HPRLP_DIR names a checkout of
its repository (the folder holding src/).

Tolerance: --tol sets HPR-LP's stoptol (its relative KKT stopping tolerance).
"""
from __future__ import annotations

import os
import sys
import time

import numpy as np

STATUS = {"OPTIMAL": "Optimal", "TIME_LIMIT": "TimeLimit", "MAX_ITER": "IterationLimit", "ERROR": "Error"}


def solve(sf, tol: float, time_limit: float = 3600.0, extra: dict | None = None) -> dict:
    root = os.environ.get("NEM_HPRLP_DIR")
    if not root:
        raise SystemExit("NEM_HPRLP_DIR is not set: it names a checkout of HPR-LP-Python")
    sys.path.insert(0, root)
    from src.model_api import Model, Parameters

    params = {"stoptol": tol, "time_limit": float(time_limit), "device_number": 0}
    params.update(extra or {})
    t = time.time()
    m = Model.from_arrays(sf.A.tocsr(), sf.row_lo, sf.row_hi, sf.col_lo, sf.col_hi, sf.c, c0=sf.c_offset)
    p = Parameters()
    for k, v in params.items():
        if not hasattr(p, k):
            raise SystemExit(f"HPR-LP has no parameter {k}")
        setattr(p, k, type(getattr(p, k))(v))
    handover = time.time() - t
    t = time.time()
    res = m.solve(p)
    wall = time.time() - t
    x = np.asarray(res.x, dtype=np.float64) if res.x is not None else np.zeros(len(sf.c))
    if len(x) != len(sf.c):
        raise SystemExit(f"HPR-LP returned {len(x)} values for {len(sf.c)} columns")
    y = np.asarray(res.y, dtype=np.float64) if res.y is not None else None
    if y is not None and len(y) != len(sf.row_lo):
        y = None
    status = STATUS.get(str(res.output_type).upper(), str(res.output_type) or "Unknown")
    stats = {k: (float(v) if isinstance(v, float) else v) for k, v in
             (("iter", res.iter), ("iter_4", res.iter_4), ("iter_6", res.iter_6), ("iter_8", res.iter_8),
              ("time", res.time), ("time_4", res.time_4), ("time_6", res.time_6), ("time_8", res.time_8),
              ("power_time", res.power_time), ("residuals", res.residuals), ("gap", res.gap),
              ("reported_primal_obj", res.primal_obj))}
    return {
        "x": x,
        "y": y,
        "warm_start": None,
        "status": status,
        "status_reason": str(res.output_type),
        # The objective from the arrays themselves, so its sign convention can't be misread.
        "objective": float(sf.c @ x + sf.c_offset),
        "dual_objective": None,
        "solver_seconds": float(res.time) if res.time == res.time else wall,
        "wall_seconds": round(wall, 2),
        "handover_seconds": round(handover, 2),
        "solved_by": "HPR-LP",
        "stats": stats,
        "params": params,
        "version": os.environ.get("NEM_HPRLP_COMMIT"),
    }
