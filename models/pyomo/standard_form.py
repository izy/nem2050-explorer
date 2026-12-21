"""The scenario's linear program as arrays, in memory: no LP or MPS file.

Pyomo's LinearStandardFormCompiler turns the concrete model into a sparse constraint matrix,
objective, row bounds and column bounds. The arrays are what a solver's own API takes directly
(cuOpt's DataModel, HiGHS's passModel), so the model never goes through a file.

    sf = compile_instance(instance)
    sf.A           scipy.sparse.csr_array, rows x columns
    sf.c           objective coefficients (already divided by ObjScale, as the Pyomo objective is)
    sf.row_lo/hi   row bounds (-inf / +inf where open)
    sf.col_lo/hi   column bounds
    sf.row_family  equation name of each row, as an index into sf.families
    sf.row_name(i), sf.col_name(j)   names in GAMS's form, e.g. ConMaxElecTx(NQ,CQ,7)
    sf.row_period, sf.col_period     each row's and column's period h (-1 where its family has no h),
                                     for split_dense; None in arrays saved before they were kept
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field

import numpy as np


def _gams(name: str) -> str:
    # Pyomo: ElecEnergyProd[USCBlack,NQ,1]  GAMS: ElecEnergyProd(USCBlack,NQ,1)
    return name.replace("[", "(").replace("]", ")").replace("'", "")


@dataclass
class StandardForm:
    A: object
    c: np.ndarray
    c_offset: float
    row_lo: np.ndarray
    row_hi: np.ndarray
    col_lo: np.ndarray
    col_hi: np.ndarray
    rows: list
    columns: list
    families: list
    row_family: np.ndarray
    col_families: list
    col_family: np.ndarray
    seconds: dict = field(default_factory=dict)
    # A form loaded from a file (load) has no Pyomo objects: its names come from these blobs.
    row_names_blob: tuple | None = None
    col_names_blob: tuple | None = None
    # Each row's and column's period h, or -1 where its family is not indexed by h (split_dense).
    row_period: np.ndarray | None = None
    col_period: np.ndarray | None = None

    @property
    def shape(self):
        return self.A.shape

    @staticmethod
    def _blob_name(blob, i):
        data, off = blob
        return bytes(data[off[i]:off[i + 1]]).decode()

    def row_name(self, i: int) -> str:
        if self.rows is None:
            return self._blob_name(self.row_names_blob, i)
        return _gams(self.rows[i].name)

    def col_name(self, j: int) -> str:
        if self.columns is None:
            return self._blob_name(self.col_names_blob, j)
        return _gams(self.columns[j].name)

    def col_names(self) -> list[str]:
        if self.columns is None:
            return [self.col_name(j) for j in range(self.shape[1])]
        return [_gams(v.name) for v in self.columns]

    def save(self, path) -> dict:
        """Write the arrays and names to one .npz file (uncompressed, so a solver reads it fast).
        Returns the file's size and how long the write took."""
        t = time.time()

        def blob(names):
            enc = [n.encode() for n in names]
            off = np.zeros(len(enc) + 1, dtype=np.int64)
            np.cumsum([len(e) for e in enc], out=off[1:])
            return np.frombuffer(b"".join(enc), dtype=np.uint8), off

        rn, ro = blob(self.row_name(i) for i in range(self.shape[0])) if self.rows is not None else self.row_names_blob
        cn, co = blob(self.col_names()) if self.columns is not None else self.col_names_blob
        A = self.A
        tmp = f"{path}.tmp.npz"
        np.savez(tmp, A_data=A.data, A_indices=A.indices, A_indptr=A.indptr, A_shape=np.array(A.shape),
                 c=self.c, c_offset=np.array([self.c_offset]), row_lo=self.row_lo, row_hi=self.row_hi,
                 col_lo=self.col_lo, col_hi=self.col_hi, row_family=self.row_family, col_family=self.col_family,
                 families=np.array(self.families), col_families=np.array(self.col_families),
                 row_names=rn, row_names_offsets=ro, col_names=cn, col_names_offsets=co,
                 **({"row_period": self.row_period, "col_period": self.col_period}
                    if self.row_period is not None and self.col_period is not None else {}))
        os.replace(tmp, path)
        return {"bytes": os.path.getsize(path), "seconds": round(time.time() - t, 2)}

    @classmethod
    def load(cls, path, names: bool = True) -> "StandardForm":
        """Read a file written by save. With names=False the name blobs are not read (a solver
        does not need them)."""
        import scipy.sparse as sp
        t = time.time()
        z = np.load(path)
        A = sp.csr_array((z["A_data"], z["A_indices"], z["A_indptr"]), shape=tuple(int(v) for v in z["A_shape"]))
        sf = cls(A=A, c=z["c"], c_offset=float(z["c_offset"][0]), row_lo=z["row_lo"], row_hi=z["row_hi"],
                 col_lo=z["col_lo"], col_hi=z["col_hi"], rows=None, columns=None,
                 families=[str(f) for f in z["families"]], row_family=z["row_family"],
                 col_families=[str(f) for f in z["col_families"]], col_family=z["col_family"],
                 row_names_blob=(z["row_names"], z["row_names_offsets"]) if names else None,
                 col_names_blob=(z["col_names"], z["col_names_offsets"]) if names else None,
                 row_period=z["row_period"] if "row_period" in z.files else None,
                 col_period=z["col_period"] if "col_period" in z.files else None)
        sf.seconds = {"load": round(time.time() - t, 2)}
        return sf


def _families(objs):
    names, index, codes = [], {}, np.empty(len(objs), dtype=np.int32)
    for k, o in enumerate(objs):
        p = o.parent_component()
        i = index.get(id(p))
        if i is None:
            i = index[id(p)] = len(names)
            names.append(p.name)
        codes[k] = i
    return names, codes


def compile_instance(instance) -> StandardForm:
    from pyomo.repn.plugins.standard_form import BoundType, LinearStandardFormCompiler, StandardFormFormat

    t = time.time()
    info = LinearStandardFormCompiler().write(instance, format=StandardFormFormat.EXTENDED_MIXED_STANDARD_FORM)
    seconds = {"compile": round(time.time() - t, 2)}

    t = time.time()
    A = info.A.tocsr()
    A.sort_indices()
    m, n = A.shape
    if info.c.shape[0] != 1:
        raise ValueError(f"expected one objective, found {info.c.shape[0]}")
    c = np.asarray(info.c.todense()).ravel().astype(float)
    c_offset = float(np.asarray(info.c_offset).ravel()[0]) if np.size(info.c_offset) else 0.0
    rhs = np.asarray(info.rhs, dtype=float)
    kinds = np.fromiter((int(bt) for _, bt in info.rows), dtype=np.int8, count=m)
    row_lo = np.full(m, -np.inf)
    row_hi = np.full(m, np.inf)
    # In the extended mixed form: UPPER a <= rhs, LOWER a >= rhs, EQUALITY a == rhs,
    # RANGE rhs - rhs_range <= a <= rhs.
    up = kinds == int(BoundType.UPPER)
    lo = kinds == int(BoundType.LOWER)
    eq = kinds == int(BoundType.EQUALITY)
    rg = kinds == int(BoundType.RANGE)
    row_hi[up | eq | rg] = rhs[up | eq | rg]
    row_lo[lo | eq] = rhs[lo | eq]
    if rg.any():
        row_lo[rg] = rhs[rg] - np.asarray(info.rhs_range)[rg]
    col_lo = np.fromiter((-np.inf if v.lb is None else float(v.lb) for v in info.columns), dtype=float, count=n)
    col_hi = np.fromiter((np.inf if v.ub is None else float(v.ub) for v in info.columns), dtype=float, count=n)
    rows = [con for con, _ in info.rows]
    families, row_family = _families(rows)
    col_families, col_family = _families(info.columns)
    seconds["arrays"] = round(time.time() - t, 2)
    if info.eliminated_vars:
        raise ValueError("variables were eliminated; expected none without nonnegative_vars")
    t = time.time()
    row_period = _periods(rows, instance)
    col_period = _periods(info.columns, instance)
    seconds["periods"] = round(time.time() - t, 2)
    return StandardForm(A=A, c=c, c_offset=c_offset, row_lo=row_lo, row_hi=row_hi, col_lo=col_lo, col_hi=col_hi,
                        rows=rows, columns=list(info.columns), families=families, row_family=row_family,
                        col_families=col_families, col_family=col_family, seconds=seconds,
                        row_period=row_period, col_period=col_period)


def _periods(objs, instance) -> np.ndarray:
    """Each row's or column's period h: the last index of a component whose last index set is the
    model's h (every period-indexed SEM component has h last), else -1. linopy's counterpart is
    models/linopy/speed_variants.py label_period, which reads the h dimension."""
    out = np.full(len(objs), -1, dtype=np.int64)
    h_set = instance.h
    last_is_h = {}
    for k, o in enumerate(objs):
        p = o.parent_component()
        flag = last_is_h.get(id(p))
        if flag is None:
            flag = False
            if p.is_indexed():
                subsets = list(p.index_set().subsets(expand_all_set_operators=True))
                flag = bool(subsets) and subsets[-1] is h_set
            last_is_h[id(p)] = flag
        if flag:
            idx = o.index()
            out[k] = int(idx[-1] if isinstance(idx, tuple) else idx)
    return out


def split_dense(sf: StandardForm, block: int, threshold: int = 1000) -> tuple[StandardForm, dict]:
    """The split reformulation of models/linopy/speed_variants.py split_dense, on these arrays: an
    exact reformulation with the same optimum, in which every original column keeps its value.

    A dense column (more than `threshold` entries, no period, not fixed) gets a copy per block of
    `block` periods carrying that block's entries, tied to the original by a row x - x_k = 0. A dense
    row (more than `threshold` entries, no period) gets a partial sum per block and coefficient sign,
    defined by its own row, and the original row then holds the partial sums. The same rules and
    the same order of new columns and rows as the linopy version (copies, then partial sums; partial
    sum rows, then links), so the counts and sizes match its record. The original columns and rows
    come first, so a solution's first n values (and first m duals) are the original LP's."""
    import scipy.sparse as sp
    if sf.row_period is None or sf.col_period is None:
        raise SystemExit("split_dense needs the arrays' periods (arrays built before they were kept: rebuild them)")
    A = sf.A.tocsc()
    A.sort_indices()
    nr, nc = A.shape
    st = A.indptr
    col = np.repeat(np.arange(nc), np.diff(st))
    row = np.asarray(A.indices, dtype=np.int64)
    val = np.asarray(A.data, dtype=float)
    vh, ch = np.asarray(sf.col_period), np.asarray(sf.row_period)
    cb = np.where(vh > 0, (vh - 1) // block, -1)
    rb = np.where(ch > 0, (ch - 1) // block, -1)
    K = int(max(cb.max(), rb.max())) + 1
    colnnz = np.diff(st)
    rownnz = np.bincount(row, minlength=nr)
    fixed = sf.col_lo == sf.col_hi
    dcol = (cb < 0) & (colnnz > threshold) & ~fixed  # a fixed column leaves in presolve
    drow = (rb < 0) & (rownnz > threshold)
    sel = dcol[col] & (rb[row] >= 0)
    ukey, inv = np.unique(col[sel] * K + rb[row[sel]], return_inverse=True)
    copy_id = nc + np.arange(len(ukey))
    nc2 = nc + len(ukey)
    c2 = col.copy()
    c2[sel] = copy_id[inv]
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
    A2 = sp.csr_array((V, (R, C)), shape=(nr3, nc3))
    A2.sum_duplicates()
    A2.sort_indices()
    z = np.zeros(nr3 - nr)
    fam_copy, fam_part = len(sf.col_families), len(sf.col_families) + 1
    fam_def, fam_link = len(sf.families), len(sf.families) + 1
    new = StandardForm(
        A=A2, c=np.concatenate([sf.c, np.zeros(nc3 - nc)]), c_offset=sf.c_offset,
        row_lo=np.concatenate([sf.row_lo, z]), row_hi=np.concatenate([sf.row_hi, z]),
        col_lo=np.concatenate([sf.col_lo, sf.col_lo[srcol], np.zeros(len(ukey2))]),
        col_hi=np.concatenate([sf.col_hi, sf.col_hi[srcol], np.full(len(ukey2), np.inf)]),
        rows=None, columns=None,
        families=list(sf.families) + ["SplitPartDef", "SplitLink"],
        row_family=np.concatenate([sf.row_family, np.full(len(ukey2), fam_def, dtype=sf.row_family.dtype),
                                   np.full(len(ukey), fam_link, dtype=sf.row_family.dtype)]),
        col_families=list(sf.col_families) + ["SplitCopy", "SplitPart"],
        col_family=np.concatenate([sf.col_family, np.full(len(ukey), fam_copy, dtype=sf.col_family.dtype),
                                   np.full(len(ukey2), fam_part, dtype=sf.col_family.dtype)]))
    rows_after = np.diff(A2.indptr)
    stats = {"block_periods": block, "blocks": K, "threshold": threshold,
             "dense_columns": int(dcol.sum()), "dense_rows": int(drow.sum()),
             "max_column_nnz_before": int(colnnz.max()), "max_row_nnz_before": int(rownnz.max()),
             "max_column_nnz_after": int(np.bincount(A2.indices, minlength=nc3).max()),
             "max_row_nnz_after": int(rows_after.max()),
             "before": {"rows": int(nr), "columns": int(nc), "nnz": int(A.nnz)},
             "after": {"rows": int(nr3), "columns": int(nc3), "nnz": int(A2.nnz)},
             "original": {"rows": int(nr), "columns": int(nc)}}
    return new, stats


# Rows over each level are counted, as in the ops repository's gpu/residuals.py, so that
# scripts/check_feasibility.py reads both the same way.
LEVELS = {"1e-6": 1e-6, "1e-3": 1e-3, "0.01": 0.01, "0.1": 0.1, "1": 1.0, "10": 10.0, "100": 100.0, "1000": 1000.0}


def _by_family(viol, fam, names, name_of, bound_lo, bound_hi, value):
    out = {}
    for k, fname in enumerate(names):
        idx = np.flatnonzero(fam == k)
        if idx.size == 0:
            continue
        v = viol[idx]
        w = int(idx[np.argmax(v)])
        d = {"rows": int(idx.size), "max_abs": float(viol[w]), "at": None, "bound": None, "value": None}
        if viol[w] > 0:
            d.update(at=name_of(w), bound=float(bound_lo[w] if value[w] < bound_lo[w] else bound_hi[w]),
                     value=float(value[w]))
        for key, level in LEVELS.items():
            d[f"over_{key}"] = int(np.count_nonzero(v > level))
        out[fname] = d
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["max_abs"]))


def residuals(sf: StandardForm, x: np.ndarray, label: str = "") -> dict:
    """Every row's violation of its bounds and every column's of its own, by equation family, in
    the model's own units (only the objective is scaled). The layout is gpu/residuals.py's (ops
    repository), which scripts/check_feasibility.py reads."""
    act = sf.A @ x
    rviol = np.maximum(np.maximum(sf.row_lo - act, act - sf.row_hi), 0.0)
    cviol = np.maximum(np.maximum(sf.col_lo - x, x - sf.col_hi), 0.0)
    rows = _by_family(rviol, sf.row_family, sf.families, sf.row_name, sf.row_lo, sf.row_hi, act)
    cols = _by_family(cviol, sf.col_family, sf.col_families, sf.col_name, sf.col_lo, sf.col_hi, x)
    worst = max(rows.items(), key=lambda kv: kv[1]["max_abs"])
    worst_c = max(cols.items(), key=lambda kv: kv[1]["max_abs"])
    pick = ("max_abs", "at", "bound", "value")
    return {"solution": label, "source": "in memory (models/pyomo/standard_form.py)",
            "objective_from_arrays": float(sf.c @ x + sf.c_offset),
            "rows": int(sf.shape[0]), "columns_in_mps": int(sf.shape[1]), "columns_in_solution": int(x.size),
            "largest_row_violation": {"family": worst[0], **{k: worst[1][k] for k in pick}},
            "largest_column_bound_violation": {"family": worst_c[0], **{k: worst_c[1][k] for k in pick}},
            "rows_by_equation": rows, "columns_by_variable": cols}


def solve_highs(sf: StandardForm, options: dict, log_file: str | None = None) -> dict:
    """Solve the arrays with HiGHS in memory (passModel): the CPU counterpart of cuopt_solve.solve."""
    import highspy

    t = time.time()
    inf = highspy.kHighsInf
    lp = highspy.HighsLp()
    m, n = sf.shape
    lp.num_col_, lp.num_row_ = n, m
    lp.col_cost_ = sf.c
    lp.offset_ = sf.c_offset
    lp.col_lower_ = np.where(np.isinf(sf.col_lo), -inf, sf.col_lo)
    lp.col_upper_ = np.where(np.isinf(sf.col_hi), inf, sf.col_hi)
    lp.row_lower_ = np.where(np.isinf(sf.row_lo), -inf, sf.row_lo)
    lp.row_upper_ = np.where(np.isinf(sf.row_hi), inf, sf.row_hi)
    A = sf.A
    lp.a_matrix_.format_ = highspy.MatrixFormat.kRowwise
    lp.a_matrix_.start_ = A.indptr
    lp.a_matrix_.index_ = A.indices
    lp.a_matrix_.value_ = A.data
    h = highspy.Highs()
    if log_file:
        h.setOptionValue("log_file", log_file)
    for k, v in options.items():
        if h.setOptionValue(k, v) != highspy.HighsStatus.kOk:
            raise SystemExit(f"HiGHS refused option {k}={v}")
    if h.passModel(lp) != highspy.HighsStatus.kOk:
        raise SystemExit("HiGHS refused the model")
    del lp
    handover = time.time() - t
    t = time.time()
    h.run()
    wall = time.time() - t
    info = h.getInfo()
    x = np.array(h.getSolution().col_value, dtype=np.float64)
    return {"x": x, "status": h.modelStatusToString(h.getModelStatus()), "objective": info.objective_function_value,
            "dual_objective": None, "wall_seconds": round(wall, 2), "handover_seconds": round(handover, 2),
            "ipm_iterations": info.ipm_iteration_count, "params": options}
