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
                 row_names=rn, row_names_offsets=ro, col_names=cn, col_names_offsets=co)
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
                 col_names_blob=(z["col_names"], z["col_names_offsets"]) if names else None)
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
    return StandardForm(A=A, c=c, c_offset=c_offset, row_lo=row_lo, row_hi=row_hi, col_lo=col_lo, col_hi=col_hi,
                        rows=rows, columns=list(info.columns), families=families, row_family=row_family,
                        col_families=col_families, col_family=col_family, seconds=seconds)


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
