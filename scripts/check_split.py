#!/usr/bin/env python3
"""Check that the split formulation of a scenario's LP, with or without a both-ways test case, is
exactly the linopy LP once undone.

run_sem.py --split-dense writes the split formulation (models/linopy/speed_variants.py): each dense
column gets a copy per block of periods, tied to it by a row x - x_k = 0, and each dense row gets a
partial sum per block and sign, defined by its own row (sum - sgn*s = 0) and entered in the original
row as sgn*s. This script builds the linopy model, splits it as run_sem.py does, then undoes the
split: each copy's entries go back to its column, each partial-sum row's entries go back to the row
its sum enters, and the link and partial-sum columns and rows are dropped. The result must equal
the linopy LP entry for entry (same values, no arithmetic is done on them), with the same costs,
column bounds, row bounds and objective offset, and the added columns and rows must be what the
reformulation says (zero cost, link rows x - x_k with both bounds 0, partial sums >= 0).

    python3 scripts/check_split.py --gdx DataUpLoad2050.gdx --scenario Ren70 [--test C19 --case build_cap]
        [--block 60] [--threshold 1000] [--json out.json]

Exits 1 if anything differs.
"""
from __future__ import annotations

import argparse
import json
import resource
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "models" / "pyomo"), str(ROOT / "models" / "linopy")]


def coo(lp):
    a = lp.a_matrix_
    st = np.asarray(a.start_)
    col = np.repeat(np.arange(lp.num_col_), np.diff(st))
    return np.asarray(a.index_), col, np.asarray(a.value_)


def undo(lp2, nr: int, nc: int, row_period: np.ndarray) -> tuple[dict, list[str]]:
    """The original rows' and columns' entries of a split LP with the added ones folded back.
    row_period gives each original row's period (-1 for a row with none, such as an annual sum): an
    added column in period rows is a block copy of a dense column; one in a row with no period is a
    partial sum of that (dense) row."""
    bad: list[str] = []
    r, c, v = coo(lp2)
    nr2, nc2 = lp2.num_row_, lp2.num_col_
    extra_r = r >= nr
    extra_c = c >= nc
    rp = np.full(nr2, -2, dtype=np.int64)
    rp[:nr] = row_period[np.array([int(n[1:]) for n in lp2.row_names_[:nr]])]
    a = extra_c & ~extra_r  # added columns' entries in original rows
    in_period = np.zeros(nc2, dtype=bool)
    in_none = np.zeros(nc2, dtype=bool)
    in_period[c[a & (rp[r] >= 0)]] = True
    in_none[c[a & (rp[r] < 0)]] = True
    added = np.arange(nc2) >= nc
    if np.any(added & in_period & in_none) or np.any(added & ~in_period & ~in_none):
        bad.append("an added column is in both period rows and rows with no period, or in no original row")
    copy = added & in_period
    psum = added & in_none
    # Link rows: the added rows holding a copy. Each must be x - x_k = 0.
    is_link = np.zeros(nr2, dtype=bool)
    is_link[r[extra_r & copy[c]]] = True
    sel = is_link[r]
    lr, lc, lv = r[sel], c[sel], v[sel]
    o = np.lexsort((lc, lr))
    lr, lc, lv = lr[o], lc[o], lv[o]
    src = np.full(nc2, -1, dtype=np.int64)  # copy column -> its original column
    if len(lr) % 2 or not np.array_equal(lr[0::2], lr[1::2]):
        bad.append("a link row does not hold exactly two entries")
        return {}, bad
    xo, xk, vo, vk = lc[0::2], lc[1::2], lv[0::2], lv[1::2]
    if (xo >= nc).any() or not copy[xk].all() or not (np.all(vo == 1.0) and np.all(vk == -1.0)):
        bad.append("a link row is not x - x_k = 0")
    if np.bincount(xk, minlength=nc2)[copy].max(initial=1) != 1 or (np.bincount(xk, minlength=nc2)[copy] == 0).any():
        bad.append("a copy is not in exactly one link row")
    src[xk] = xo
    # Partial sums: +sgn in the one original row they enter, -sgn in the one added row defining them.
    sel = psum[c]
    pr, pc, pv = r[sel], c[sel], v[sel]
    defs = pr >= nr
    if np.bincount(pc[defs], minlength=nc2)[psum].max(initial=1) != 1 or \
       np.bincount(pc[~defs], minlength=nc2)[psum].max(initial=1) != 1 or \
       (np.bincount(pc[defs], minlength=nc2)[psum] == 0).any():
        bad.append("a partial sum is not in exactly one defining row and one original row")
    into = np.full(nc2, -1, dtype=np.int64)
    into[pc[~defs]] = pr[~defs]
    sg = np.zeros(nc2)
    sg[pc[~defs]] = pv[~defs]
    if np.any(np.abs(sg[psum]) != 1.0) or np.any(pv[defs] != -sg[pc[defs]]):
        bad.append("a partial sum's signs do not match (+sgn in its row, -sgn in its definition)")
    if np.any(np.asarray(lp2.col_lower_)[psum] != 0) or np.any(np.isfinite(np.asarray(lp2.col_upper_)[psum]) & (np.asarray(lp2.col_upper_)[psum] < 1e30)):
        bad.append("a partial sum is not a free non-negative column")
    dest = np.full(nr2, -1, dtype=np.int64)  # partial-sum row -> the original row it enters
    dest[pr[defs]] = into[pc[defs]]
    if not np.all(is_link[r[extra_r]] | (dest[r[extra_r]] >= 0)):
        bad.append("an added row is neither a link row nor a partial-sum row")
    if (extra_r & ~is_link[r] & copy[c]).any():
        bad.append("a copy column appears in a partial-sum row")
    # Fold back: original x original stays; copies -> their column; partial-sum rows -> their row.
    R, C = r.copy(), c.copy()
    m1 = ~extra_r & ~extra_c
    m2 = ~extra_r & copy[c]
    C[m2] = src[c[m2]]
    m3 = extra_r & ~is_link[r] & ~extra_c
    R[m3] = dest[r[m3]]
    keep = m1 | m2 | m3
    R, C, V = R[keep], C[keep], v[keep]
    o = np.lexsort((R, C))
    return {"row": R[o], "col": C[o], "val": V[o]}, bad


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gdx", required=True)
    ap.add_argument("--scenario", default="Ren70")
    ap.add_argument("--test")
    ap.add_argument("--case")
    ap.add_argument("--tests-file", type=Path)
    ap.add_argument("--block", type=int, default=60)
    ap.add_argument("--threshold", type=int, default=1000)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    if (a.test is None) != (a.case is None):
        raise SystemExit("--test and --case go together")
    import inputs
    import overrides
    import sem_linopy
    import speed_variants

    t0 = time.time()
    sv, param_data, _ = inputs.load_gdx(a.gdx)
    case = None
    if a.test:
        case = overrides.get_case(overrides.load(a.tests_file), a.test, a.case)
        if not overrides.run_ready(case):
            raise SystemExit(f"{a.test} {a.case} is not run-ready")
        sv = overrides.apply_scalars(case, sv)
    m, _ = sem_linopy.build(sv, param_data, a.scenario, case=case)
    lp = m.to_highspy(set_names=True).getLp()
    ch = speed_variants.label_period(m.constraints)
    lp2, stats = speed_variants.split_dense(lp, speed_variants.label_period(m.variables), ch, a.block, a.threshold)
    nr, nc = lp.num_row_, lp.num_col_
    bad: list[str] = []
    got, b = undo(lp2, nr, nc, ch)
    bad += b
    r, c, v = coo(lp)
    o = np.lexsort((r, c))
    if got:
        for k, ref in (("row", r[o]), ("col", c[o]), ("val", v[o])):
            if not np.array_equal(got[k], ref):
                bad.append(f"matrix differs once undone ({k}: {len(got[k])} entries against {len(ref)})")
                break
    f = lambda x: np.asarray(x)  # noqa: E731
    checks = {
        "column costs": np.array_equal(f(lp2.col_cost_)[:nc], f(lp.col_cost_)),
        "column bounds": np.array_equal(f(lp2.col_lower_)[:nc], f(lp.col_lower_))
                         and np.array_equal(f(lp2.col_upper_)[:nc], f(lp.col_upper_)),
        "row bounds": np.array_equal(f(lp2.row_lower_)[:nr], f(lp.row_lower_))
                      and np.array_equal(f(lp2.row_upper_)[:nr], f(lp.row_upper_)),
        "added columns cost nothing": not np.any(f(lp2.col_cost_)[nc:]),
        "added rows are equalities at 0": not np.any(f(lp2.row_lower_)[nr:]) and not np.any(f(lp2.row_upper_)[nr:]),
        "objective offset": lp2.offset_ == lp.offset_ and lp2.sense_ == lp.sense_,
        "original names kept": list(lp2.col_names_[:nc]) == list(lp.col_names_)
                               and list(lp2.row_names_[:nr]) == list(lp.row_names_),
    }
    bad += [k for k, ok in checks.items() if not ok]
    out = {"scenario": a.scenario, "test": a.test, "case": a.case, "split": stats,
           "rows": [nr, lp2.num_row_], "columns": [nc, lp2.num_col_],
           "entries": [len(v), len(lp2.a_matrix_.value_)], "checks": {k: bool(x) for k, x in checks.items()},
           "result": "pass" if not bad else "fail", "problems": bad,
           "seconds": round(time.time() - t0, 1),
           "peak_mem_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)}
    print(json.dumps(out, indent=1))
    if a.json:
        a.json.write_text(json.dumps(out, indent=1) + "\n")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
