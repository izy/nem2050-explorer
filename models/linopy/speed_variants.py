#!/usr/bin/env python3
"""Speed variants of the SEM 2026-27 LP, for the speed tests (ops workflow speed-lab).

Each variant starts from the linopy port (sem_linopy.build) and writes one LP file with a small JSON
record beside it. Only the shape of the problem changes; CSIRO's equations and data stay as they are,
except in the coarse variants, which say so.

  base      the LP as sem_linopy builds it (the same LP as GAMS and the Pyomo port).
  split     exact reformulation, same optimum. Ren80's LP has 287 dense columns (capacities, each in
            every period's rows: up to 13,142 entries) and 137 dense rows (annual sums: the fuel caps,
            4,381 entries, and the two fossil-share rows, 394,200 each). In HiPO's factorisation they
            make one front 5,188 wide that does 87% of the work, serially. Here each dense column gets a
            copy per block of B periods, carrying that block's entries, tied to the original by a row
            x - x_k = 0; each dense row gets a partial sum per block and coefficient sign (so every
            partial sum is >= 0, as every SEM column is), defined by its own row, and the original row
            then holds the partial sums. Every original column keeps its value at the optimum.
  coarseN   approximate: N of CSIRO's two-hour periods merged into one (N = 2 gives four-hour steps).
            Demand, VRE profiles and hydro inflow are averaged over each group, dt becomes 2N hours,
            and storage and hydro balances run on the longer step. A stand-in for the coarse stage of
            a coarse-to-fine solve; its cost differs from CSIRO's model and the record says by how much.
            coarseN-split applies split to the coarse LP.
  fixN      coarse-to-fine, stage 2: CSIRO's two-hour model with the capacities (ElecConvCap,
            ElecStoCap, TxCap) fixed at their values in a stage-1 solve of coarseN-split (solved here
            with --highs-binary, its time in the record as stage1_seconds), dense rows split. The
            peaking plant's ElecConvCap (PEAKING) stays free: with every capacity fixed, the coarse
            capacities leave no room for two-hour peaks and the LP is infeasible (speed-lab #2). Its
            cost is an upper bound on the full model's when it solves, and its gap to the reference
            is the coarse stage's error; it can be infeasible where the coarse capacities miss a
            two-hour peak, and the record says so.
  weeksK    approximate (item 8): K representative weeks of two-hour periods (choose_weeks: the peak
            week, and K - 1 medoids of a k-means clustering of the weeks' demand, wind and solar),
            laid end to end as multiyear.py's years, so storage and hydro run week by week and each
            week ends with the storage it started with. It is made annual: operating costs, the fossil
            share rows and one fleet availability cap for the year weighted by the number of weeks each
            chosen week represents (weight_weeks, annual_fuel_cap). weeksK-split splits it.
  fixwK     fixN with a weeksK-split stage 1.

    python3 models/linopy/speed_variants.py --gdx DataUpLoad2050.gdx --scenario Ren80 --variant split \\
        --out-dir out/lp/0

With --gams-names the original columns and rows carry GAMS's names (ElecConvCap(USCBlack,NQ)), as
in gams-reference's exported LPs, and the split's added ones are Split*(i). A HiGHS raw solution of
such a split LP becomes one of the original LP (to load into GAMS, ops gams-loadpoint) with

    python3 models/linopy/speed_variants.py --unsplit split.sol.gz original.sol.gz

Writes <out-dir>/<scenario>-<variant>.mps.gz and <out-dir>/lp.json (file, sha256, scenario, label,
variant, sizes, build/transform/write seconds, peak memory, the HiGHS options the variant needs).

Source: Graham, Paul; Foster, James; Mediwaththe, Chathurika; Green, David; & Brinsmead, Thomas
(2025): Simple Electricity Model. v5. CSIRO. Data Collection. https://doi.org/10.25919/kqv8-7m04.
Licensed under CC BY 4.0. Changed by the nem2050-explorer project; not endorsed by CSIRO.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import resource
import shutil
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "pyomo"), str(HERE)]
import inputs  # noqa: E402
import SEModel2050GenCost_pyomo as sem  # noqa: E402
import sem_linopy  # noqa: E402

TIME_PARAMS = ("ElecDemand", "VREprofile", "HydroChar")  # the only parameters indexed by period
CAPACITY = ("ElecConvCap", "ElecStoCap", "TxCap")  # the investment columns, fixed by fixN


def peak_mb() -> int:
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)


def label_period(coll) -> np.ndarray:
    """Label -> period h for a linopy variables or constraints collection; -1 where a family has no h."""
    n = max(int(np.asarray(coll[f].labels.values).max()) for f in coll) + 1
    out = np.full(n, -1, dtype=np.int64)
    for f in coll:
        lab = coll[f].labels
        if "h" not in lab.dims:
            continue
        hv = lab.coords["h"].values
        hb = np.broadcast_to(hv.reshape([-1 if d == "h" else 1 for d in lab.dims]), lab.shape)
        v = np.asarray(lab.values)
        ok = v >= 0
        out[v[ok]] = hb[ok]
    return out


def coarse_data(pd_: dict, n: int) -> dict:
    """Merge each n consecutive periods into one: time-indexed parameters averaged over the group."""
    out = dict(pd_)
    for name in TIME_PARAMS:
        acc: dict = {}
        for key, v in pd_.get(name, {}).items():
            *rest, h = key
            k2 = (*rest, (int(h) - 1) // n + 1)
            acc[k2] = acc.get(k2, 0.0) + float(v) / n
        out[name] = acc
    return out


WEEK = 84  # two-hour periods in a week; 52 whole weeks (4,368 periods) make the year, the last 12 periods are left out


def choose_weeks(full: dict, k: int, seed: int = 1) -> tuple[list[int], list[float]]:
    """Item 8: k representative weeks of the 52 and their weights in weeks (summing to 4,380 periods / 84).
    The week with the highest peak of demand less wind and solar is always kept, as its own cluster of one;
    the other k - 1 are the medoids of a k-means clustering of the weeks' regional demand, wind and solar
    profiles (each period's value, standardised), each weighted by its cluster's size."""
    from scipy.cluster.vq import kmeans2
    n_weeks = 52
    series = {}
    for name in TIME_PARAMS[:2]:  # ElecDemand, VREprofile: what the weeks must represent
        for key, v in full.get(name, {}).items():
            *rest, h = key
            series.setdefault((name, *rest), np.zeros(n_weeks * WEEK))
            if int(h) <= n_weeks * WEEK:
                series[(name, *rest)][int(h) - 1] = float(v)
    keys = sorted(series, key=str)
    mat = np.stack([series[k_] for k_ in keys])  # series x periods
    feats = mat.reshape(len(keys), n_weeks, WEEK).transpose(1, 0, 2).reshape(n_weeks, -1)
    sd = feats.std(axis=0)
    z = (feats - feats.mean(axis=0)) / np.where(sd > 0, sd, 1.0)
    demand = sum(series[k_] for k_ in keys if k_[0] == "ElecDemand")
    peak_week = int(np.argmax(demand.reshape(n_weeks, WEEK).max(axis=1)))
    rest = [w for w in range(n_weeks) if w != peak_week]
    chosen, sizes = [peak_week], [1]
    if k > 1:
        cent, lab = kmeans2(z[rest], k - 1, seed=seed, minit="++")
        for c in range(k - 1):
            members = [rest[i] for i in np.nonzero(lab == c)[0]]
            if not members:
                continue
            d = ((z[members] - cent[c]) ** 2).sum(axis=1)
            chosen.append(members[int(np.argmin(d))])
            sizes.append(len(members))
    total_weeks = 4380 / WEEK  # the year's 4,380 periods, so annual sums keep their scale
    weights = [s_ * total_weeks / n_weeks for s_ in sizes]
    order = np.argsort(chosen)
    return [chosen[i] for i in order], [weights[i] for i in order]


def weeks_data(full: dict, weeks: list[int]) -> dict:
    """The chosen weeks' periods laid end to end (multiyear.py's layout: block b is periods b*84+1 .. b*84+84)."""
    out = dict(full)
    for name in TIME_PARAMS:
        acc = {}
        for key, v in full.get(name, {}).items():
            *rest, h = key
            w, j = divmod(int(h) - 1, WEEK)
            if w in weeks:
                acc[(*rest, weeks.index(w) * WEEK + j + 1)] = v
        out[name] = acc
    return out


def annual_fuel_cap(m, pd_w: dict, weights: list[float], dt: float) -> None:
    """The fleet availability cap (ConMaxAnnFuelElecProd) over the weighted year, in place of multiyear.py's
    cap in each block: a cap in each week would stop plant running harder in some weeks than others, as it
    can over a year (measured on Ren80, 12 weeks: +11.7% against the reference with weekly caps, +1.7% with
    none)."""
    import xarray as xr
    n = len(weights) * WEEK
    d = sem_linopy.Data(pd_w, list(range(1, n + 1)))
    F = sem.FuelGenTech_list
    wh = xr.DataArray([weights[(int(h) - 1) // WEEK] for h in d.H], coords=[d.H])
    eep, ecc = m.variables["ElecEnergyProd"], m.variables["ElecConvCap"]
    avail = d.par("MaxAvailability", d.G).sel(GenTech=F)
    exist = d.par("ElecConvCapExisting", d.G, d.R).sel(GenTech=F)
    m.remove_constraints("ConMaxAnnFuelElecProdYear")
    m.add_constraints((eep.sel(GenTech=F) * (wh * dt)).sum("h") - avail * 8760 * ecc.sel(GenTech=F)
                      <= avail * 8760 * exist, name="ConMaxAnnFuelElecProdWeeks")


def rows_of(m, families: list[str], lp) -> np.ndarray:
    """Mask of the LP's rows (named c<label>) in the named constraint families."""
    labels = set()
    for f in families:
        if f in m.constraints:
            v = np.asarray(m.constraints[f].labels.values).ravel()
            labels.update(v[v >= 0].tolist())
    return np.array([int(n[1:]) in labels for n in lp.row_names_], dtype=bool)


def weight_weeks(lp, m, col_h: np.ndarray, weights: list[float], demand_by_week: list[float]) -> dict:
    """Make the k-week LP an annual model with the weeks' weights (after build(weeks=...), which lays the
    weeks out as multiyear.py's years and puts in one annual fleet availability cap, annual_fuel_cap):
    operating costs weighted by week (multiyear takes their mean) and the fossil share rows on weighted
    generation and demand. Changes lp in place."""
    k = len(weights)
    w = np.asarray(weights)
    r = w / w.mean()  # relative weights, mean 1
    col_h = col_h[np.array([int(n[1:]) for n in lp.col_names_])]  # label -> period, as LP columns (x<label>)
    blk_c = np.where(col_h > 0, (col_h - 1) // WEEK, -1)
    cost = np.asarray(lp.col_cost_, dtype=float)
    timed = blk_c >= 0
    cost[timed] = cost[timed] * k * w[blk_c[timed]]
    lp.col_cost_ = cost
    a = lp.a_matrix_
    import highspy
    if a.format_ != highspy.MatrixFormat.kColwise:
        raise SystemExit("weight_weeks needs a column-wise matrix")
    start = np.asarray(a.start_)
    idx = np.asarray(a.index_)
    val = np.asarray(a.value_, dtype=float)
    col_of = np.repeat(np.arange(lp.num_col_), np.diff(start))
    fossil = rows_of(m, ["ConMaxFossil", "ConMinFossil"], lp)
    ent_t = blk_c[col_of] >= 0
    sel = fossil[idx] & ent_t
    val[sel] *= r[blk_c[col_of[sel]]]
    a.value_ = val
    lp.a_matrix_ = a
    d = np.asarray(demand_by_week)
    f = float((r * d).sum() / d.sum())
    lo, up = np.asarray(lp.row_lower_, float), np.asarray(lp.row_upper_, float)
    for i in np.nonzero(fossil)[0]:
        lo[i] = lo[i] * f if np.isfinite(lo[i]) else lo[i]
        up[i] = up[i] * f if np.isfinite(up[i]) else up[i]
    lp.row_lower_, lp.row_upper_ = lo, up
    return {"weeks": k, "fossil_rows": int(fossil.sum()), "fossil_rhs_factor": f}


def build(gdx: str, scen: str, coarse: int = 1, weeks: int = 0):
    """The scenario's linopy model; with coarse > 1, on merged periods (see coarse_data). sem_linopy
    takes its period set from dt (1 .. 8760/dt, change T3), so only the data is swapped in here.
    weeks > 0 (item 8): that many representative weeks (choose_weeks), built as multiyear.py's years of
    84 periods each; weight_weeks then makes it annual. The chosen weeks and weights go in sv."""
    sv, param_data, prov = inputs.load_gdx(gdx)
    if weeks:
        full = sem.scenario_param_data(param_data, scen, sem.WEATHER_YEAR, sv=sv)
        chosen, wts = choose_weeks(full, weeks)
        pd_w = weeks_data(full, chosen)
        home_loss = float(sv["HomeElecTxLossFactor"])
        dem = [sum(float(v) for (r_, h), v in pd_w["ElecDemand"].items() if (int(h) - 1) // WEEK == b) / (1 - home_loss)
               for b in range(len(chosen))]
        sv = dict(sv)
        sv["WeatherYearCount"] = len(chosen)
        sv["_weeks"], sv["_week_weights"], sv["_week_demand"] = chosen, wts, dem
        saved = sem.scenario_param_data, sem.periods
        try:
            sem.scenario_param_data = lambda *a, **k: pd_w
            sem.periods = lambda dt: list(range(1, WEEK + 1))
            m, _ = sem_linopy.build(sv, param_data, scen, case={})
        finally:
            sem.scenario_param_data, sem.periods = saved
        annual_fuel_cap(m, pd_w, wts, float(sv["dt"]))
        return m, prov, sv
    if coarse == 1:
        m, _ = sem_linopy.build(sv, param_data, scen)
        return m, prov, sv
    n_per = len(sem.periods(float(sv["dt"])))
    if n_per % coarse:
        raise SystemExit(f"coarse {coarse} does not divide {n_per} periods")
    full = sem.scenario_param_data(param_data, scen, sem.WEATHER_YEAR, sv=sv)
    pd_c = coarse_data(full, coarse)
    sv = dict(sv)
    sv["dt"] = float(sv["dt"]) * coarse
    saved = sem.scenario_param_data
    try:
        sem.scenario_param_data = lambda *a, **k: pd_c
        m, _ = sem_linopy.build(sv, param_data, scen)
    finally:
        sem.scenario_param_data = saved
    return m, prov, sv


def split_dense(lp, vh: np.ndarray, ch: np.ndarray, block: int, threshold: int = 1000):
    """The split reformulation (module docstring) of a highspy HighsLp whose columns and rows are
    named x<label> and c<label>; vh and ch give each label's period. Returns (new HighsLp, stats)."""
    import highspy
    vlab = np.array([int(s[1:]) for s in lp.col_names_])
    clab = np.array([int(s[1:]) for s in lp.row_names_])
    cb = np.where(vh[vlab] > 0, (vh[vlab] - 1) // block, -1)
    rb = np.where(ch[clab] > 0, (ch[clab] - 1) // block, -1)
    K = int(max(cb.max(), rb.max())) + 1
    A = lp.a_matrix_
    st = np.asarray(A.start_)
    nr, nc = lp.num_row_, lp.num_col_
    col = np.repeat(np.arange(nc), np.diff(st))
    row = np.asarray(A.index_)
    val = np.asarray(A.value_)
    colnnz = np.diff(st)
    rownnz = np.bincount(row, minlength=nr)
    fixed = np.asarray(lp.col_lower_) == np.asarray(lp.col_upper_)
    dcol = (cb < 0) & (colnnz > threshold) & ~fixed  # a fixed column leaves in presolve
    drow = (rb < 0) & (rownnz > threshold)
    # Dense columns: each block row's entry moves to that block's copy.
    sel = dcol[col] & (rb[row] >= 0)
    ukey, inv = np.unique(col[sel] * K + rb[row[sel]], return_inverse=True)
    copy_id = nc + np.arange(len(ukey))
    nc2 = nc + len(ukey)
    c2 = col.copy()
    c2[sel] = copy_id[inv]
    # Dense rows: each block column's entry moves to that block's (and sign's) partial-sum row.
    sel2 = drow[row] & (cb[col] >= 0)
    neg = (val[sel2] < 0).astype(np.int64)
    ukey2, inv2 = np.unique((row[sel2] * K + cb[col[sel2]]) * 2 + neg, return_inverse=True)
    prow = nr + np.arange(len(ukey2))
    nr2 = nr + len(ukey2)
    r2 = row.copy()
    r2[sel2] = prow[inv2]
    link = nr2 + np.arange(len(ukey))  # x - x_k = 0
    nr3 = nr2 + len(ukey)
    srcol = ukey // K
    scol = nc2 + np.arange(len(ukey2))
    nc3 = nc2 + len(ukey2)
    orow = ukey2 // 2 // K
    sgn = np.where(ukey2 % 2 == 1, -1.0, 1.0)
    R = np.concatenate([r2, link, link, prow, orow])
    C = np.concatenate([c2, srcol, copy_id, scol, scol])
    V = np.concatenate([val, np.ones(len(ukey)), -np.ones(len(ukey)), -sgn, sgn])
    order = np.lexsort((R, C))
    R, C, V = R[order], C[order], V[order]
    new = highspy.HighsLp()
    new.num_col_, new.num_row_ = nc3, nr3
    new.col_cost_ = np.concatenate([np.asarray(lp.col_cost_), np.zeros(nc3 - nc)])
    lb, ub = np.asarray(lp.col_lower_), np.asarray(lp.col_upper_)
    new.col_lower_ = np.concatenate([lb, lb[srcol], np.zeros(len(ukey2))])
    new.col_upper_ = np.concatenate([ub, ub[srcol], np.full(len(ukey2), highspy.kHighsInf)])
    z = np.zeros(nr3 - nr)
    new.row_lower_ = np.concatenate([np.asarray(lp.row_lower_), z])
    new.row_upper_ = np.concatenate([np.asarray(lp.row_upper_), z])
    new.offset_ = lp.offset_
    new.sense_ = lp.sense_
    new.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    new.a_matrix_.start_ = np.searchsorted(C, np.arange(nc3 + 1))
    new.a_matrix_.index_ = R
    new.a_matrix_.value_ = V
    new.a_matrix_.num_col_, new.a_matrix_.num_row_ = nc3, nr3
    # Added columns and rows are named Split<kind>(i), one family each, so a solution's residuals
    # group them and unsplit_solution can drop them by name.
    new.col_names_ = (list(lp.col_names_) + [f"SplitCopy({i})" for i in range(len(ukey))]
                      + [f"SplitPart({i})" for i in range(len(ukey2))])
    new.row_names_ = (list(lp.row_names_) + [f"SplitPartDef({i})" for i in range(len(ukey2))]
                      + [f"SplitLink({i})" for i in range(len(ukey))])
    stats = {"block_periods": block, "blocks": K, "threshold": threshold,
             "dense_columns": int(dcol.sum()), "dense_rows": int(drow.sum()),
             "max_column_nnz_before": int(colnnz.max()), "max_row_nnz_before": int(rownnz.max()),
             "max_column_nnz_after": int(np.diff(np.asarray(new.a_matrix_.start_)).max()),
             "max_row_nnz_after": int(np.bincount(R).max())}
    return new, stats


def prune(lp, passes: int = 4):
    """Exact LP-level pruning, the "prune the model" idea, before HiGHS's own presolve sees it.
    Each pass removes: explicit zero entries; fixed columns (lb = ub, moved into the row bounds
    and the objective offset); columns that can only hurt (lower bound 0, cost >= 0, and every
    entry makes its row harder: >= 0 in a row with only an upper bound, <= 0 in a row with only a
    lower bound; no equality rows), which are 0 at an optimum, so disallowed tech-region pairs and
    zero-capacity options go; empty columns at their cheaper bound; empty rows; and singleton rows,
    turned into column bounds. The optimum and every kept column's value are unchanged.
    Returns (new HighsLp, stats)."""
    import highspy
    import scipy.sparse as sp
    inf = highspy.kHighsInf
    nr, nc = lp.num_row_, lp.num_col_
    A = sp.csc_matrix((np.asarray(lp.a_matrix_.value_, dtype=float), np.asarray(lp.a_matrix_.index_),
                       np.asarray(lp.a_matrix_.start_)), shape=(nr, nc))
    c = np.asarray(lp.col_cost_, dtype=float).copy()
    cl, cu = np.asarray(lp.col_lower_, dtype=float).copy(), np.asarray(lp.col_upper_, dtype=float).copy()
    rl, ru = np.asarray(lp.row_lower_, dtype=float).copy(), np.asarray(lp.row_upper_, dtype=float).copy()
    offset = float(lp.offset_)
    keep_c, keep_r = np.ones(nc, bool), np.ones(nr, bool)
    stats = {"zeros": int((A.data == 0).sum()), "fixed_columns": 0, "dominated_columns": 0, "empty_columns": 0,
             "empty_rows": 0, "singleton_rows": 0}
    A.data[A.data == 0] = 0.0
    A.eliminate_zeros()
    for _ in range(passes):
        # Fixed columns.
        fixed = keep_c & (cl == cu) & np.isfinite(cl)
        if fixed.any():
            v = np.where(fixed, cl, 0.0)
            act = A @ v
            rl = np.where(np.isfinite(rl), rl - act, rl)
            ru = np.where(np.isfinite(ru), ru - act, ru)
            offset += float(c @ v)
            keep_c &= ~fixed
            A = A @ sp.diags((~fixed).astype(float))
            A.eliminate_zeros()
            stats["fixed_columns"] += int(fixed.sum())
        R = A.tocsr()
        # Columns that can only hurt: fix at 0.
        only_up = keep_r & np.isfinite(ru) & ~np.isfinite(rl)
        only_lo = keep_r & np.isfinite(rl) & ~np.isfinite(ru)
        free_row = keep_r & ~np.isfinite(rl) & ~np.isfinite(ru)
        Acoo = A.tocoo()
        bad = np.zeros(nc, bool)  # an entry that could help, or sits in an equality or ranged row
        e_help = ~(free_row[Acoo.row] | (only_up[Acoo.row] & (Acoo.data > 0)) | (only_lo[Acoo.row] & (Acoo.data < 0)))
        e_help &= keep_r[Acoo.row]
        np.logical_or.at(bad, Acoo.col[e_help], True)
        dom = keep_c & ~bad & (cl == 0) & (c >= 0) & (np.diff(A.indptr) > 0)
        if dom.any():
            keep_c &= ~dom
            A = A @ sp.diags((~dom).astype(float))
            A.eliminate_zeros()
            stats["dominated_columns"] += int(dom.sum())
        # Empty columns at their cheaper bound.
        empty_c = keep_c & (np.diff(A.indptr) == 0)
        at = np.where(c >= 0, cl, cu)
        ok = empty_c & np.isfinite(at)
        if ok.any():
            offset += float(c[ok] @ at[ok])
            keep_c &= ~ok
            stats["empty_columns"] += int(ok.sum())
        R = A.tocsr()
        rn = np.diff(R.indptr)
        # Empty rows.
        er = keep_r & (rn == 0)
        if er.any():
            if np.any((rl[er] > 1e-9) | (ru[er] < -1e-9)):
                raise SystemExit("prune: an empty row is infeasible")
            keep_r &= ~er
            stats["empty_rows"] += int(er.sum())
        # Singleton rows to column bounds.
        sg = keep_r & (rn == 1)
        if sg.any():
            rows = np.nonzero(sg)[0]
            cols = R.indices[R.indptr[rows]]
            a = R.data[R.indptr[rows]]
            lo = np.where(a > 0, rl[rows] / a, ru[rows] / a)
            hi = np.where(a > 0, ru[rows] / a, rl[rows] / a)
            lo = np.where(np.isnan(lo), -inf, lo)
            hi = np.where(np.isnan(hi), inf, hi)
            np.maximum.at(cl, cols, lo)
            np.minimum.at(cu, cols, hi)
            keep_r &= ~sg
            A = sp.diags(keep_r.astype(float)) @ A
            A = A.tocsc()
            A.eliminate_zeros()
            stats["singleton_rows"] += int(sg.sum())
        if not (fixed.any() or dom.any() or ok.any() or er.any() or sg.any()):
            break
    if np.any(cl > cu + 1e-9):
        raise SystemExit("prune: crossing column bounds")
    A = A[keep_r][:, keep_c].tocsc()
    new = highspy.HighsLp()
    new.num_col_, new.num_row_ = int(keep_c.sum()), int(keep_r.sum())
    new.col_cost_, new.col_lower_, new.col_upper_ = c[keep_c], cl[keep_c], cu[keep_c]
    new.row_lower_, new.row_upper_ = rl[keep_r], ru[keep_r]
    new.offset_, new.sense_ = offset, lp.sense_
    new.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    new.a_matrix_.start_, new.a_matrix_.index_, new.a_matrix_.value_ = A.indptr, A.indices, A.data
    new.a_matrix_.num_col_, new.a_matrix_.num_row_ = new.num_col_, new.num_row_
    names_c, names_r = list(lp.col_names_), list(lp.row_names_)
    new.col_names_ = [n for n, k in zip(names_c, keep_c) if k]
    new.row_names_ = [n for n, k in zip(names_r, keep_r) if k]
    stats.update(rows_before=nr, columns_before=nc, rows_after=new.num_row_, columns_after=new.num_col_)
    return new, stats


def to_gw(lp) -> None:
    """Unit rescaling, in place: every quantity from MW and MWh to GW and GWh (column bounds and row
    bounds divided by 1,000; the matrix, whose rows and columns are all MW or MWh, is unchanged),
    so the objective, in the same cost unit per MW, falls by 1,000 (and its offset with it): the
    run record's objective times 1,000 is the original LP's."""
    import highspy
    inf = highspy.kHighsInf
    for attr in ("col_lower_", "col_upper_", "row_lower_", "row_upper_"):
        v = np.asarray(getattr(lp, attr), dtype=float)
        setattr(lp, attr, np.where(np.abs(v) >= inf, v, v / 1000.0))
    lp.col_cost_ = np.asarray(lp.col_cost_, dtype=float)
    lp.offset_ = float(lp.offset_) / 1000.0


SPLIT_PREFIX = "Split"  # the added columns and rows (split_dense); no SEM variable or equation starts so


def gams_names(m, lp) -> None:
    """Rename the LP's original columns and rows (linopy's x<label> and c<label>, the first ones in
    a split LP) to GAMS's names, ElecConvCap(USCBlack,NQ), as gams-reference's exported MPS has
    them (sem_linopy.label_names), so a solution loads into GAMS (ops gams-loadpoint) and its
    residuals group by equation. Added Split* names stay."""
    def table(coll, kind):
        n = max(int(np.asarray(coll[f].labels.values).max()) for f in coll) + 1
        out = np.empty(n, dtype=object)
        for lp_name, gams in sem_linopy.label_names(m, kind):
            out[int(lp_name[1:])] = gams
        return out
    for attr, coll, kind, prefix in (("col_names_", m.variables, "var", "x"), ("row_names_", m.constraints, "con", "c")):
        names = list(getattr(lp, attr))
        tab = table(coll, kind)
        for i, nm in enumerate(names):
            if nm.startswith(SPLIT_PREFIX):
                continue
            if not nm.startswith(prefix):
                raise SystemExit(f"gams_names: unexpected name {nm!r}")
            names[i] = tab[int(nm[1:])]
        del tab
        setattr(lp, attr, names)


def unsplit_solution(src: Path, dst: Path) -> dict:
    """A HiGHS raw solution (write_solution_style 0) of a split LP, as one of the original LP: the
    Split* columns and rows dropped (every original column keeps its value, and each original row's
    dual is its dual in the original LP), the section counts rewritten, the basis left out. Streams;
    gzip by file name. Returns the counts kept and dropped."""
    import gzip as gz

    def opener(path, mode):
        return gz.open(path, mode + "t", compresslevel=1) if str(path).endswith(".gz") else open(path, mode)
    lines_in = opener(src, "r")
    out = opener(dst, "w")
    kept = {"columns": 0, "rows": 0}
    dropped = {"columns": 0, "rows": 0}
    try:
        it = iter(lines_in)
        for line in it:
            s = line.strip()
            if s.startswith("# Basis"):
                break
            if s.startswith("# Columns ") or s.startswith("# Rows "):
                kind = "columns" if s.startswith("# Columns") else "rows"
                n = int(s.split()[2])
                body = []
                for _ in range(n):
                    entry = next(it)
                    if not entry.startswith(SPLIT_PREFIX):
                        body.append(entry)
                out.write(f"# {kind.capitalize()} {len(body)}\n")
                out.writelines(body)
                kept[kind], dropped[kind] = len(body), n - len(body)  # the same in each section
                continue
            out.write(line)
    finally:
        lines_in.close()
        out.close()
    return {"kept": kept, "dropped": dropped}


def expand_coarse_solution(src: Path, dst: Path, n: int) -> dict:
    """A HiGHS raw solution of a coarseN LP under GAMS names (periods of 2N hours), written as one of
    CSIRO's two-hour model, for loading into GAMS (item 13's check of a coarse answer). A column or
    row whose last index is a period (all digits) is repeated for the N two-hour periods it covers:
    dispatch, flows and storage state keep their coarse value (state of charge: the coarse period's
    value for each of its two-hour periods); capacities, which have no period, stay as they are. Row
    duals of period rows are divided by N, since a coarse period's marginal covers N two-hour
    periods. The objective line is the coarse LP's. Streams; gzip by file name."""
    import gzip as gz

    def opener(path, mode):
        return gz.open(path, mode + "t", compresslevel=1) if str(path).endswith(".gz") else open(path, mode)

    def expand(entry: str, dual_row: bool) -> list[str]:
        name, _, val = entry.rstrip("\n").rpartition(" ")
        i = name.rfind(",")
        j = name.find("(")
        cut = i if i > j else j
        last = name[cut + 1:-1] if name.endswith(")") and cut > 0 else ""
        if not last.isdigit():
            return [entry]
        p = int(last)
        v = float(val) / n if dual_row else val
        return [f"{name[:cut + 1]}{n * (p - 1) + k}) {v}\n" for k in range(1, n + 1)]

    counts = {"columns": 0, "rows": 0}
    with opener(src, "r") as fi, opener(dst, "w") as fo:
        it = iter(fi)
        section = "primal"
        for line in it:
            s_ = line.strip()
            if s_.startswith("# Basis"):
                break
            if s_ == "# Dual solution values":
                section = "dual"
            if s_.startswith("# Columns ") or s_.startswith("# Rows "):
                kind = "columns" if s_.startswith("# Columns") else "rows"
                body = []
                for _ in range(int(s_.split()[2])):
                    body += expand(next(it), section == "dual" and kind == "rows")
                fo.write(f"# {kind.capitalize()} {len(body)}\n")
                fo.writelines(body)
                counts[kind] = len(body)
                continue
            fo.write(line)
    return {"expanded_by": n, **counts}


def read_raw_solution(path: Path) -> dict:
    """Primal column values by name from a HiGHS raw solution file (write_solution_style 0)."""
    vals, left, on = {}, 0, False
    with open(path) as f:
        for line in f:
            s = line.strip()
            if s.startswith("# Columns "):
                if vals:  # the second "# Columns" holds reduced costs
                    break
                left, on = int(s.split()[2]), True
                continue
            if on and left > 0:
                name, v = s.split()[:2]
                vals[name] = float(v)
                left -= 1
                if left == 0:
                    break
    return vals


def stage1(gdx: str, scen: str, coarse: int, block: int, threshold: int, binary: Path, work: Path,
           options: list[str], weeks: int = 0) -> tuple[dict, dict]:
    """Solve coarseN-split (or, with weeks, weeksK-split) with the HiGHS executable; return capacity values
    by (family, coords) and a record."""
    import subprocess
    import highspy
    rec = {"stage1_variant": f"weeks{weeks}-split" if weeks else f"coarse{coarse}-split"}
    t = time.time()
    m, _, sv1 = build(gdx, scen, 1 if weeks else coarse, weeks)
    lp = m.to_highspy(set_names=True).getLp()
    if weeks:
        rec["stage1_weeks"] = {"chosen": [int(w) + 1 for w in sv1["_weeks"]],
                               "weights": [round(x, 4) for x in sv1["_week_weights"]]}
        weight_weeks(lp, m, label_period(m.variables), sv1["_week_weights"], sv1["_week_demand"])
    lp, _ = split_dense(lp, label_period(m.variables), label_period(m.constraints), block, threshold)
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.passModel(lp)
    work.mkdir(parents=True, exist_ok=True)
    mps, sol, opt = work / "stage1.mps", work / "stage1.sol", work / "stage1.opt"
    h.writeModel(str(mps))
    rec["stage1_prepare_seconds"] = round(time.time() - t, 2)
    opt.write_text("\n".join(["solver = hipo", "run_crossover = off", "write_solution_to_file = true",
                              f"solution_file = {sol}", "write_solution_style = 0", *options]) + "\n")
    t = time.time()
    with open(work / "stage1.log", "w") as log:
        rc = subprocess.run([str(binary), "--options_file", str(opt), str(mps)], stdout=log, stderr=subprocess.STDOUT).returncode
    rec["stage1_seconds"] = round(time.time() - t, 2)
    text = (work / "stage1.log").read_text()
    st = re.search(r"Model status\s*:\s*(.+)", text)
    ob = re.search(r"Objective value\s*:\s*(\S+)", text)
    it = re.findall(r"^\s*(\d+)\s+[-+0-9.e]+\s+[-+0-9.e]+\s+", text, re.M)
    rec.update(stage1_exit_code=rc, stage1_status=st.group(1).strip() if st else None,
               stage1_objective=float(ob.group(1)) if ob else None, stage1_iterations=int(it[-1]) if it else None)
    mps.unlink(missing_ok=True)
    if not sol.exists():
        raise SystemExit(f"stage 1 wrote no solution: {rec}")
    vals = read_raw_solution(sol)
    caps = {}
    for fam in CAPACITY:
        lab = m.variables[fam].labels
        coords = [[str(c) for c in lab.coords[d].values] for d in lab.dims]
        v = np.asarray(lab.values)
        for pos in zip(*np.nonzero(v >= 0)):
            caps[(fam, tuple(coords[k][i] for k, i in enumerate(pos)))] = max(0.0, vals[f"x{v[pos]}"])
    rec["stage1_capacity_mw_total"] = round(sum(x for (f, _), x in caps.items() if f == "ElecConvCap"), 1)
    return caps, rec


PEAKING = tuple(sem.PeakingGenTech_list)  # OCGTgas, RecipGas, RecipH2: left free by fixN


def tidy_capacities(caps: dict, pd_: dict) -> dict:
    """Make stage 1's interior-point values exactly feasible for the capacity-only rows: values under
    1e-3 MW to 0, TxCap symmetric (ConTxSymmetry, the mean of the two directions), ElecConvCap within
    RenCapMax (ConMaxRen) and ElecStoCap(HydPump159, SNSW) at 0 (ConMaxPHES159)."""
    small = {k: (0.0 if v < 1e-3 else v) for k, v in caps.items()}
    out = dict(small)
    for (fam, key), v in small.items():
        if fam == "TxCap":
            a, b = key
            out[(fam, key)] = (v + small.get((fam, (b, a)), v)) / 2
        elif fam == "ElecConvCap" and key[0] in sem.VREGenTech_list:
            cap = pd_.get("RenCapMax", {}).get(key)
            if cap is not None:
                out[(fam, key)] = min(v, float(cap))
    out[("ElecStoCap", ("HydPump159", "SNSW"))] = 0.0
    return out


def fix_capacities(m, caps: dict, free: tuple = ()) -> dict:
    """Fix the full model's capacity columns at caps, except ElecConvCap of the techs in free,
    which keep their own bounds (lower bound 0)."""
    n = {"fixed": 0, "free": 0}
    for fam in CAPACITY:
        var = m.variables[fam]
        lab = var.labels
        coords = [[str(c) for c in lab.coords[d].values] for d in lab.dims]
        lo = np.zeros(lab.shape)
        hi = np.full(lab.shape, np.inf)
        v = np.asarray(lab.values)
        for pos in zip(*np.nonzero(v >= 0)):
            key = tuple(coords[k][i] for k, i in enumerate(pos))
            if fam == "ElecConvCap" and key[0] in free:
                n["free"] += 1
                continue
            lo[pos] = hi[pos] = caps[(fam, key)]
            n["fixed"] += 1
        if hasattr(var, "update"):  # linopy 0.10
            var.update(lower=lab.copy(data=lo), upper=lab.copy(data=hi))
        else:
            var.lower, var.upper = lab.copy(data=lo), lab.copy(data=hi)
    return n


def highs_options_for(mods: list[str]) -> str:
    """The HiGHS options a variant's modifiers ask for (items 3 and 5), which the solve appends after its
    own (ops highs/solve_lp.sh): -ipx and -dual replace HiPO, -xover turns crossover on."""
    if "ipx" in mods and "dual" in mods:
        raise SystemExit("-ipx and -dual are two different solvers")
    hopts = {"ipx": ["solver ipx"], "dual": ["solver simplex", "simplex_strategy 1"], "xover": ["run_crossover on"]}
    return ";".join(o for k in ("ipx", "dual", "xover") if k in mods for o in hopts[k])


def main() -> int:
    if sys.argv[1:2] == ["--expand"]:
        if len(sys.argv) != 5:
            raise SystemExit("usage: speed_variants.py --expand N <coarseN solution[.gz]> <out[.gz]>")
        print(json.dumps(expand_coarse_solution(Path(sys.argv[3]), Path(sys.argv[4]), int(sys.argv[2]))))
        return 0
    if sys.argv[1:2] == ["--unsplit"]:
        if len(sys.argv) != 4:
            raise SystemExit("usage: speed_variants.py --unsplit <split solution[.gz]> <out[.gz]>")
        print(json.dumps(unsplit_solution(Path(sys.argv[2]), Path(sys.argv[3]))))
        return 0
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gdx", required=True)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--variant", required=True, help="base, split, coarseN, coarseN-split, fixN (N = periods merged), weeksK, weeksK-split or fixwK "
                    "(K representative weeks); base and split take "
                    "modifiers -gw (unit rescaling), -prune, -xover (crossover on), -ipx (IPX instead of HiPO) and "
                    "-dual (dual simplex instead of HiPO), e.g. split-gw-prune")
    ap.add_argument("--block", type=int, default=60, help="split: periods per block (default 60, 73 blocks)")
    ap.add_argument("--threshold", type=int, default=1000, help="split: a row or column with more entries is dense")
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--highs-binary", type=Path, help="fixN: the HiGHS executable for stage 1")
    ap.add_argument("--gams-names", action="store_true",
                    help="name the LP's original columns and rows as GAMS does (gams_names), so its solution can be "
                    "loaded into GAMS; with split, unsplit the solution first (--unsplit)")
    ap.add_argument("--stage1-option", action="append", default=[], metavar="'name = value'",
                    help="fixN: a HiGHS option for stage 1 (repeatable)")
    a = ap.parse_args()
    mods = []
    m_ = re.fullmatch(r"(base|split)((?:-(?:gw|prune|xover|ipx|dual))+)", a.variant)
    base_variant = a.variant
    if m_:
        base_variant, mods = m_.group(1), m_.group(2).strip("-").split("-")
    highs_options_for(mods)  # refuses -ipx with -dual before anything is built
    mt = re.fullmatch(r"(base|split|coarse([0-9]+)(-split)?|fix(w?)([0-9]+)|weeks([0-9]+)(-split)?)", base_variant)
    if not mt:
        raise SystemExit(f"unknown variant {a.variant!r}")
    fix_weeks = int(mt.group(5)) if mt.group(4) else 0  # fixwK: stage 1 is weeksK-split
    fix = int(mt.group(5) or 0)
    coarse = int(mt.group(2) or 1)
    weeks = int(mt.group(6) or 0)
    if (mt.group(6) and not 1 <= weeks <= 52) or (mt.group(4) and not 1 <= fix_weeks <= 52):
        raise SystemExit("weeksK and fixwK take 1 to 52 weeks")
    split = base_variant == "split" or bool(mt.group(3)) or fix > 0 or bool(mt.group(7))
    if fix and not a.highs_binary:
        raise SystemExit("fixN needs --highs-binary for its stage-1 solve")
    import highspy
    rec = {"scenario": a.scenario, "variant": a.variant, "label": f"{a.scenario}-{a.variant}",
           "coarse_periods_merged": coarse, "exact": coarse == 1 and not fix and not weeks}
    if fix:
        caps, r1 = stage1(a.gdx, a.scenario, 1 if fix_weeks else fix, a.block, a.threshold, a.highs_binary,
                          a.out_dir.parent / f"{a.out_dir.name}-stage1", a.stage1_option, weeks=fix_weeks)
        rec.update(r1)
        rec["coarse_periods_merged"] = 1 if fix_weeks else fix
    t = time.time()
    m, prov, sv = build(a.gdx, a.scenario, coarse, weeks)
    if fix:
        pd_ = sem.scenario_param_data(inputs.load_gdx(a.gdx)[1], a.scenario, sem.WEATHER_YEAR, sv=sv)
        rec["capacity_columns"] = fix_capacities(m, tidy_capacities(caps, pd_), free=PEAKING)
        rec["left_free"] = f"ElecConvCap of {', '.join(PEAKING)}"
    rec["inputs"] = prov
    rec["dt_hours"] = float(sv["dt"])
    rec["build_seconds"] = round(time.time() - t, 2)
    t = time.time()
    h = m.to_highspy(set_names=True)
    lp = h.getLp()
    rec["to_highs_seconds"] = round(time.time() - t, 2)
    rec["rows_before"], rec["columns_before"], rec["nnz_before"] = lp.num_row_, lp.num_col_, len(lp.a_matrix_.index_)
    if weeks:
        rec["weeks"] = {"chosen": [int(w) + 1 for w in sv["_weeks"]], "weights": [round(x, 4) for x in sv["_week_weights"]]}
        rec["weeks"].update(weight_weeks(lp, m, label_period(m.variables), sv["_week_weights"], sv["_week_demand"]))
    if "prune" in mods:
        t = time.time()
        lp, rec["prune"] = prune(lp)
        rec["prune_seconds"] = round(time.time() - t, 2)
    if split:
        t = time.time()
        lp, rec["split"] = split_dense(lp, label_period(m.variables), label_period(m.constraints), a.block, a.threshold)
        rec["transform_seconds"] = round(time.time() - t, 2)
    if a.gams_names:
        t = time.time()
        gams_names(m, lp)
        rec["names"] = "gams"
        rec["names_seconds"] = round(time.time() - t, 2)
        # sem_linopy's objective is TotalCost / 1e3, as gams-reference's exported LPs (P6).
        rec["objective_scaled_by"] = "1/1e3"
    if "gw" in mods:
        to_gw(lp)
        rec["units"] = "GW, GWh; objective in $m"
        rec["objective_factor"] = 1000.0  # the record's objective times this is the original LP's
    if split or a.gams_names or mods or weeks:
        h = highspy.Highs()
        h.setOptionValue("output_flag", False)
        h.passModel(lp)
    rec["rows"], rec["columns"], rec["nnz"] = lp.num_row_, lp.num_col_, len(lp.a_matrix_.index_)
    # split: HiGHS's doubleton-equation and free-column rules are left on (only the aggregator, 4096,
    # is off, as for every reference run); measured locally, the split LP keeps its small fronts.
    rec["highs_options"] = highs_options_for(mods)
    rec["modifiers"] = mods
    a.out_dir.mkdir(parents=True, exist_ok=True)
    mps = a.out_dir / f"{rec['label']}.mps"
    t = time.time()
    h.setOptionValue("output_flag", False)
    h.writeModel(str(mps))
    with open(mps, "rb") as fi, gzip.open(f"{mps}.gz", "wb", compresslevel=1) as fo:
        shutil.copyfileobj(fi, fo, 1 << 22)
    mps.unlink()
    gz = Path(f"{mps}.gz")
    rec["write_seconds"] = round(time.time() - t, 2)
    rec["file"] = gz.name
    rec["bytes"] = gz.stat().st_size
    rec["sha256"] = hashlib.sha256(gz.read_bytes()).hexdigest()
    rec["peak_mem_mb"] = peak_mb()
    (a.out_dir / "lp.json").write_text(json.dumps(rec, indent=2))
    print(json.dumps(rec, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
