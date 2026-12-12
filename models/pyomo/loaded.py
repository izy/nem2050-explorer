"""A loaded model: build and compile once, then change assumptions by swapping numbers only.

The website's custom runs change cost assumptions (capital costs, fuel prices, operating costs).
In SEM these are mutable Params that appear only in the objective, so a change needs only the
objective's coefficients again, not the whole model: Pyomo's linear walker on the objective alone
takes about 4 s for Renewable 70% (591,632 terms), where compiling the whole model takes about
80 s. A, the row bounds and the column bounds stay as compiled. check() confirms that for a given
change by compiling the whole changed model and comparing every array.

A change is a list of {"param": name, "index": key or list of keys or "*", "scale": x} or
{..., "value": x}. Keys are as Pyomo holds them: a string for a one-dimensional Param, a tuple for
more. "*" means every key the Param has.
"""
import time

import numpy as np


class LoadedModel:
    def __init__(self, instance, sf):
        from pyomo.environ import Objective
        self.instance = instance
        self.sf = sf
        # Column of each variable. For arrays compiled here, from the column objects; for arrays
        # loaded from a file (a cached build), by name, for the objective's variables only, on the
        # first objective() call.
        self.col = {id(v): j for j, v in enumerate(sf.columns)} if sf.columns is not None else None
        objs = list(instance.component_data_objects(Objective, active=True))
        if len(objs) != 1:
            raise ValueError(f"expected one active objective, found {len(objs)}")
        self.obj = objs[0]
        self.base = {}  # (param, key) -> value before any change, so changes can be undone

    def objective(self):
        """The objective's coefficients and constant, from the Params as they stand now."""
        from pyomo.core.expr import value
        from pyomo.repn.linear import LinearRepnVisitor
        from pyomo.repn.util import VarRecorder
        t = time.time()
        var_map = {}
        repn = LinearRepnVisitor({}, var_recorder=VarRecorder(var_map, None)).walk_expression(self.obj.expr)
        if repn.nonlinear is not None:
            raise ValueError("the objective is not linear")
        if self.col is None:
            import standard_form
            by_name = {n: j for j, n in enumerate(self.sf.col_names())}
            self.col = {k: by_name[standard_form._gams(var_map[k].name)] for k in repn.linear}
        c = np.zeros(self.sf.shape[1])
        n = len(repn.linear)
        idx = np.fromiter((self.col[k] for k in repn.linear), dtype=np.int64, count=n)
        c[idx] = np.fromiter(repn.linear.values(), dtype=float, count=n)
        if self.obj.sense != 1:  # standard form minimises
            c = -c
        return c, float(value(repn.constant)), round(time.time() - t, 3)

    def apply(self, changes: list) -> int:
        """Set the Params a change names; returns how many values were set."""
        from pyomo.core.expr import value
        n = 0
        for ch in changes:
            p = getattr(self.instance, ch["param"])
            keys = ch.get("index", "*")
            keys = list(p.keys()) if keys == "*" else (keys if isinstance(keys, list) else [keys])
            for k in keys:
                k = tuple(k) if isinstance(k, list) else k
                self.base.setdefault((ch["param"], k), value(p[k]))
                if "value" in ch:
                    p[k] = float(ch["value"])
                else:
                    p[k] = value(p[k]) * float(ch["scale"])
                n += 1
        return n

    def reset(self) -> None:
        """Every Param back to its value before the first change."""
        for (name, k), v in self.base.items():
            getattr(self.instance, name)[k] = v
        self.base = {}

    def check(self, c: np.ndarray) -> dict:
        """Compile the whole changed model and compare: c must equal it, and nothing else may move."""
        import standard_form
        t = time.time()
        full = standard_form.compile_instance(self.instance)
        sf = self.sf
        return {"seconds": round(time.time() - t, 1),
                "c_equal": bool(np.array_equal(c, full.c)),
                "c_max_abs_diff": float(np.abs(c - full.c).max()),
                "A_unchanged": bool((full.A != sf.A).nnz == 0),
                "row_bounds_unchanged": bool(np.array_equal(full.row_lo, sf.row_lo) and np.array_equal(full.row_hi, sf.row_hi)),
                "col_bounds_unchanged": bool(np.array_equal(full.col_lo, sf.col_lo) and np.array_equal(full.col_hi, sf.col_hi))}
