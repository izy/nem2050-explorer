"""Checks for models/linopy/speed_variants.py on small models (no GDX needed).

The split reformulation must not change the answer: a small LP with a dense column (a capacity in
every period's row) and a dense row (an annual sum) is solved before and after splitting, and the
objective and every original column must agree. The full-size check is the speed-lab runs (ops
repository), which compare each split solve with the GAMS reference objective.

Run with: python3 -m unittest discover -s tests
"""
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "linopy"))
sys.path.insert(0, str(ROOT / "models" / "pyomo"))

try:
    import highspy
    import linopy
    import pandas as pd
    import xarray as xr
    import speed_variants as sv
except ImportError as e:  # pragma: no cover
    sv = None
    MISSING = str(e)

H = 24  # periods in the small model


def small_model():
    """A one-plant, one-store toy with SEM's shape: capacity columns in every period's row, an
    annual energy cap (a dense row with negative and positive entries) and a store's balance."""
    h = pd.Index(range(1, H + 1), name="h")
    g = pd.Index(["WindOn", "OCGTgas"], name="GenTech")
    prof = xr.DataArray(np.array([[0.2 + 0.6 * abs(np.sin(i / 3)) for i in range(H)], [1.0] * H]).T,
                        coords=[h, g])
    demand = xr.DataArray(100 + 30 * np.cos(np.arange(H) / 4), coords=[h])
    m = linopy.Model()
    cap = m.add_variables(lower=0, coords=[g], name="ElecConvCap")
    gen = m.add_variables(lower=0, coords=[h, g], name="ElecEnergyProd")
    soc = m.add_variables(lower=0, coords=[h], name="ElecStateofCharge")
    sto = m.add_variables(lower=0, upper=60, name="ElecStoCap")
    ch = m.add_variables(lower=0, coords=[h], name="ElecChar")
    dis = m.add_variables(lower=0, coords=[h], name="ElecDischar")
    m.add_constraints(gen - prof * cap <= 0, name="ConMaxGen")
    m.add_constraints(gen.sum("GenTech") + dis - ch >= demand, name="ConDemand")
    m.add_constraints(soc - 4 * sto <= 0, name="ConMaxSoC")
    m.add_constraints(ch - sto <= 0, name="ConMaxChar")
    m.add_constraints(dis - sto <= 0, name="ConMaxDischar")
    with warnings.catch_warnings():  # the last period's absent slot is cut off by the isel below
        warnings.simplefilter("ignore", linopy.LinopySemanticsWarning)
        nxt = soc.shift(h=-1)
        m.add_constraints(
            (nxt - soc - 0.9 * ch + dis).isel(h=slice(0, H - 1)) == 0, name="ConSoC")
    # Annual gas cap, written with both signs so the split makes a partial sum for each.
    m.add_constraints(gen.sel(GenTech="OCGTgas", drop=True).sum("h") - 0.1 * gen.sel(GenTech="WindOn", drop=True).sum("h") <= 300,
                      name="ConMaxAnnGas")
    m.add_objective(1000 * cap.sel(GenTech="WindOn", drop=True) + 400 * cap.sel(GenTech="OCGTgas", drop=True) + 50 * sto
                    + 90 * gen.sel(GenTech="OCGTgas", drop=True).sum("h") + 1 * gen.sel(GenTech="WindOn", drop=True).sum("h"))
    return m


def solve(lp):
    hs = highspy.Highs()
    hs.setOptionValue("output_flag", False)
    hs.passModel(lp)
    hs.run()
    assert hs.getModelStatus() == highspy.HighsModelStatus.kOptimal, hs.modelStatusToString(hs.getModelStatus())
    return hs.getInfo().objective_function_value, np.asarray(hs.getSolution().col_value)


@unittest.skipIf(sv is None, f"needs highspy, linopy and the model: {'' if sv else MISSING}")
class Split(unittest.TestCase):
    def setUp(self):
        self.m = small_model()
        self.lp = self.m.to_highspy(set_names=True).getLp()
        self.vh = sv.label_period(self.m.variables)
        self.ch = sv.label_period(self.m.constraints)

    def test_label_period(self):
        gen = self.m.variables["ElecEnergyProd"].labels
        self.assertEqual(self.vh[int(gen.sel(h=7, GenTech="WindOn"))], 7)
        self.assertEqual(self.vh[int(self.m.variables["ElecConvCap"].labels.sel(GenTech="WindOn", drop=True))], -1)
        self.assertEqual(self.ch[int(self.m.constraints["ConDemand"].labels.sel(h=24))], 24)
        self.assertEqual(self.ch[int(self.m.constraints["ConMaxAnnGas"].labels)], -1)

    def test_same_optimum(self):
        new, st = sv.split_dense(self.lp, self.vh, self.ch, block=5, threshold=10)
        self.assertEqual(st["blocks"], 5)
        self.assertEqual(st["dense_columns"], 3)  # both capacities and the store
        self.assertEqual(st["dense_rows"], 1)  # the annual gas cap
        self.assertLess(st["max_column_nnz_after"], st["max_column_nnz_before"])
        self.assertLess(st["max_row_nnz_after"], st["max_row_nnz_before"])
        obj0, x0 = solve(self.lp)
        obj1, x1 = solve(new)
        self.assertAlmostEqual(obj0, obj1, delta=1e-6 * abs(obj0))
        n = self.lp.num_col_
        caps = [i for i, nm in enumerate(self.lp.col_names_) if self.vh[int(nm[1:])] < 0]
        np.testing.assert_allclose(x1[caps], x0[caps], rtol=1e-6, atol=1e-6)
        # The original columns of the split solution satisfy the original rows.
        A = self.lp.a_matrix_
        st_, idx, val = np.asarray(A.start_), np.asarray(A.index_), np.asarray(A.value_)
        act = np.zeros(self.lp.num_row_)
        np.add.at(act, idx, val * np.repeat(x1[:n], np.diff(st_)))
        self.assertTrue(np.all(act >= np.asarray(self.lp.row_lower_) - 1e-6))
        self.assertTrue(np.all(act <= np.asarray(self.lp.row_upper_) + 1e-6))
        # Block copies and partial sums are new columns, all bounded below by 0, as every SEM column is.
        self.assertGreater(new.num_col_, n)
        self.assertTrue(np.all(np.asarray(new.col_lower_)[n:] >= 0))

    def test_fixed_columns_are_not_split(self):
        lo = np.asarray(self.lp.col_lower_).copy()
        hi = np.asarray(self.lp.col_upper_).copy()
        i = int(self.m.variables["ElecConvCap"].labels.sel(GenTech="WindOn", drop=True))
        j = list(self.lp.col_names_).index(f"x{i}")
        lo[j] = hi[j] = 150.0
        self.lp.col_lower_, self.lp.col_upper_ = lo, hi
        _, st = sv.split_dense(self.lp, self.vh, self.ch, block=5, threshold=10)
        self.assertEqual(st["dense_columns"], 2)

    def test_one_block_changes_nothing_but_the_names(self):
        new, st = sv.split_dense(self.lp, self.vh, self.ch, block=H, threshold=10)
        self.assertEqual(st["blocks"], 1)
        self.assertAlmostEqual(solve(new)[0], solve(self.lp)[0], delta=1e-6)


@unittest.skipIf(sv is None, "needs highspy, linopy and the model")
class GamsNamesAndUnsplit(unittest.TestCase):
    """--gams-names and --unsplit: a split LP's solution, written by HiGHS and unsplit, must be the
    original LP's solution under GAMS's names (what gams-loadpoint loads)."""

    def solve_file(self, lp, d, name):
        mps = Path(d) / f"{name}.mps"
        hs = highspy.Highs()
        hs.setOptionValue("output_flag", False)
        hs.passModel(lp)
        hs.writeModel(str(mps))
        rd = highspy.Highs()  # read back, as the HiGHS executable does
        rd.setOptionValue("output_flag", False)
        rd.readModel(str(mps))
        rd.setOptionValue("solver", "ipm")
        rd.setOptionValue("run_crossover", "on")
        rd.run()
        sol = Path(d) / f"{name}.sol"
        rd.setOptionValue("write_solution_style", 0)
        rd.writeSolution(str(sol), 0)
        return rd, sol

    def test_names_and_unsplit(self):
        m = small_model()
        vh, ch = sv.label_period(m.variables), sv.label_period(m.constraints)
        base = m.to_highspy(set_names=True).getLp()
        split, _ = sv.split_dense(base, vh, ch, block=5, threshold=10)
        sv.gams_names(m, base)
        sv.gams_names(m, split)
        self.assertIn("ElecConvCap(WindOn)", base.col_names_)
        self.assertIn("ConDemand(7)", base.row_names_)
        self.assertIn("ElecEnergyProd(3,OCGTgas)", base.col_names_)
        self.assertEqual(list(split.col_names_[:base.num_col_]), list(base.col_names_))
        self.assertTrue(all(n.startswith("Split") for n in split.col_names_[base.num_col_:]))
        self.assertTrue(all(n.startswith("Split") for n in split.row_names_[base.num_row_:]))
        with tempfile.TemporaryDirectory() as d:
            rb, sol_b = self.solve_file(base, d, "base")
            rs, sol_s = self.solve_file(split, d, "split")
            self.assertEqual(list(rs.getLp().col_names_), list(split.col_names_))  # names survive the MPS
            out = Path(d) / "unsplit.sol.gz"
            counts = sv.unsplit_solution(sol_s, out)
            self.assertEqual(counts["kept"], {"columns": base.num_col_, "rows": base.num_row_})
            self.assertEqual(counts["dropped"], {"columns": split.num_col_ - base.num_col_,
                                                 "rows": split.num_row_ - base.num_row_})
            got = parse_raw(out)
            want = parse_raw(sol_b)
        self.assertEqual(got["status"], "Optimal")
        self.assertAlmostEqual(got["objective"], want["objective"], delta=1e-6 * abs(want["objective"]))
        for sec in ("primal_columns", "primal_rows", "dual_rows"):
            self.assertEqual(list(got[sec]), list(want[sec]), sec)
        caps = [n for n in want["primal_columns"] if n.startswith(("ElecConvCap", "ElecStoCap"))]
        for n in caps:
            self.assertAlmostEqual(got["primal_columns"][n], want["primal_columns"][n], delta=1e-4)
        # Demand-balance duals (the marginals SEM's reporting reads) carry over.
        for n, v in want["dual_rows"].items():
            if n.startswith("ConDemand"):
                self.assertAlmostEqual(got["dual_rows"][n], v, delta=1e-4 * max(1.0, abs(v)))


def parse_raw(path):
    """Sections of a HiGHS raw solution by name (gzip by suffix)."""
    import gzip
    op = gzip.open if str(path).endswith(".gz") else open
    out = {"status": None, "objective": None}
    sec = "primal"
    with op(path, "rt") as f:
        lines = iter(f.read().splitlines())
    for line in lines:
        if line == "Model status":
            out["status"] = next(lines).strip()
        elif line.startswith("# Dual"):
            sec = "dual"
        elif line.startswith("# Basis"):
            break
        elif line.startswith("Objective "):
            out["objective"] = float(line.split()[1])
        elif line.startswith(("# Columns ", "# Rows ")):
            kind = "columns" if "Columns" in line else "rows"
            d = out.setdefault(f"{sec}_{kind}", {})
            for _ in range(int(line.split()[2])):
                name, val = next(lines).rsplit(" ", 1)
                d[name] = float(val)
    return out


@unittest.skipIf(sv is None, "needs highspy, linopy and the model")
class PruneAndRescale(unittest.TestCase):
    """Items 1 and 2 of the speed list: pruning and unit rescaling must keep the optimum."""

    def lp(self):
        m = small_model()
        lp = m.to_highspy(set_names=True).getLp()
        # Add what pruning removes: a fixed column, a column that can only hurt, a singleton row.
        import scipy.sparse as sp
        A = sp.csc_matrix((np.asarray(lp.a_matrix_.value_), np.asarray(lp.a_matrix_.index_),
                           np.asarray(lp.a_matrix_.start_)), shape=(lp.num_row_, lp.num_col_)).tolil()
        nr, nc = lp.num_row_, lp.num_col_
        A.resize((nr + 1, nc + 2))
        r0 = list(lp.row_names_).index(next(n for n in lp.row_names_ if n.startswith("c")))
        A[r0, nc] = 2.0      # fixed at 3: its entry moves into the row bound
        A[nr, nc + 1] = 1.0  # singleton row x <= 5, and x only hurts (cost 7, no other entry helps)
        A = A.tocsc()
        new = highspy.HighsLp()
        new.num_col_, new.num_row_ = nc + 2, nr + 1
        new.col_cost_ = np.r_[np.asarray(lp.col_cost_), 1.0, 7.0]
        new.col_lower_ = np.r_[np.asarray(lp.col_lower_), 3.0, 0.0]
        new.col_upper_ = np.r_[np.asarray(lp.col_upper_), 3.0, highspy.kHighsInf]
        new.row_lower_ = np.r_[np.asarray(lp.row_lower_), -highspy.kHighsInf]
        new.row_upper_ = np.r_[np.asarray(lp.row_upper_), 5.0]
        new.offset_, new.sense_ = lp.offset_, lp.sense_
        new.a_matrix_.format_ = highspy.MatrixFormat.kColwise
        new.a_matrix_.start_, new.a_matrix_.index_, new.a_matrix_.value_ = A.indptr, A.indices, A.data
        new.a_matrix_.num_col_, new.a_matrix_.num_row_ = nc + 2, nr + 1
        new.col_names_ = list(lp.col_names_) + ["xfix", "xhurt"]
        new.row_names_ = list(lp.row_names_) + ["csingle"]
        return new

    def test_prune_keeps_the_optimum(self):
        lp = self.lp()
        pruned, st = sv.prune(lp)
        self.assertGreaterEqual(st["fixed_columns"], 1)
        self.assertGreaterEqual(st["singleton_rows"], 1)
        self.assertLess(pruned.num_col_, lp.num_col_)
        self.assertLess(pruned.num_row_, lp.num_row_)
        self.assertNotIn("xfix", pruned.col_names_)
        obj0, x0 = solve(lp)
        obj1, x1 = solve(pruned)
        self.assertAlmostEqual(obj0, obj1, delta=1e-7 * abs(obj0))
        names0 = list(lp.col_names_)
        for i, nm in enumerate(pruned.col_names_):
            if nm.startswith("x") and self.lp_cap(nm):
                self.assertAlmostEqual(x1[i], x0[names0.index(nm)], delta=1e-5)

    def lp_cap(self, nm):
        return nm in self.caps

    def setUp(self):
        m = small_model()
        self.caps = {f"x{int(v)}" for v in np.ravel(m.variables["ElecConvCap"].labels.values)}

    def test_gw_scales_the_objective_by_1000(self):
        lp = self.lp()
        obj0, _ = solve(lp)
        sv.to_gw(lp)
        obj1, _ = solve(lp)
        self.assertAlmostEqual(obj1 * 1000.0, obj0, delta=1e-7 * abs(obj0))

    def test_expand_coarse_solution(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d) / "c.sol", Path(d) / "f.sol.gz"
            src.write_text("Model status\nOptimal\n\n# Primal solution values\nFeasible\nObjective 1.5\n"
                           "# Columns 2\nElecConvCap(WindOn,NQ) 10\nElecEnergyProd(WindOn,NQ,2) 4\n"
                           "# Rows 1\nConElecDemandSupplyBalance(NQ,2) -4\n\n# Dual solution values\nFeasible\n"
                           "# Columns 2\nElecConvCap(WindOn,NQ) 0\nElecEnergyProd(WindOn,NQ,2) 0\n"
                           "# Rows 1\nConElecDemandSupplyBalance(NQ,2) -0.6\n\n# Basis\nHiGHS v1\n")
            counts = sv.expand_coarse_solution(src, dst, 3)
            got = parse_raw(dst)
        self.assertEqual(counts, {"expanded_by": 3, "columns": 4, "rows": 3})
        self.assertEqual(got["primal_columns"], {"ElecConvCap(WindOn,NQ)": 10, "ElecEnergyProd(WindOn,NQ,4)": 4,
                                                 "ElecEnergyProd(WindOn,NQ,5)": 4, "ElecEnergyProd(WindOn,NQ,6)": 4})
        self.assertAlmostEqual(got["dual_rows"]["ConElecDemandSupplyBalance(NQ,5)"], -0.2)


@unittest.skipIf(sv is None, "needs highspy, linopy and the model")
class Helpers(unittest.TestCase):
    def test_solver_modifiers(self):
        self.assertEqual(sv.highs_options_for([]), "")
        self.assertEqual(sv.highs_options_for(["xover"]), "run_crossover on")
        self.assertEqual(sv.highs_options_for(["gw", "ipx"]), "solver ipx")
        self.assertEqual(sv.highs_options_for(["dual", "prune"]), "solver simplex;simplex_strategy 1")
        self.assertEqual(sv.highs_options_for(["xover", "ipx"]), "solver ipx;run_crossover on")
        with self.assertRaises(SystemExit):
            sv.highs_options_for(["ipx", "dual"])

    def test_coarse_data_averages_each_group(self):
        pd_ = {"ElecDemand": {("NQ", 1): 10.0, ("NQ", 2): 20.0, ("NQ", 3): 30.0, ("NQ", 4): 50.0},
               "VREprofile": {("WindOn", "NQ", 1): 0.2, ("WindOn", "NQ", 2): 0.4},
               "FuelPrice": {"CCGTgas": 13.39}}
        out = sv.coarse_data(pd_, 2)
        self.assertEqual(out["ElecDemand"], {("NQ", 1): 15.0, ("NQ", 2): 40.0})
        self.assertAlmostEqual(out["VREprofile"][("WindOn", "NQ", 1)], 0.3)
        self.assertIs(out["FuelPrice"], pd_["FuelPrice"])  # untouched
        self.assertEqual(len(pd_["ElecDemand"]), 4)  # the input is not changed

    def test_tidy_capacities(self):
        caps = {("TxCap", ("NQ", "CQ")): 100.0, ("TxCap", ("CQ", "NQ")): 102.0,
                ("ElecConvCap", ("WindOn", "NQ")): 500.0004, ("ElecConvCap", ("CCGTgas", "NQ")): 4e-4,
                ("ElecStoCap", ("HydPump159", "SNSW")): 0.3}
        out = sv.tidy_capacities(caps, {"RenCapMax": {("WindOn", "NQ"): 500.0}})
        self.assertEqual(out[("TxCap", ("NQ", "CQ"))], out[("TxCap", ("CQ", "NQ"))])
        self.assertEqual(out[("ElecConvCap", ("WindOn", "NQ"))], 500.0)
        self.assertEqual(out[("ElecConvCap", ("CCGTgas", "NQ"))], 0.0)
        self.assertEqual(out[("ElecStoCap", ("HydPump159", "SNSW"))], 0.0)

    def test_fix_capacities_leaves_peakers_free(self):
        m = linopy.Model()
        g = pd.Index(["WindOn", "OCGTgas"], name="GenTech")
        r = pd.Index(["NQ"], name="Region")
        st_ = pd.Index(["BattStor02"], name="ElecStoTech")
        ra = pd.Index(["CQ"], name="Region_al")
        m.add_variables(lower=0, coords=[g, r], name="ElecConvCap")
        m.add_variables(lower=0, coords=[st_, r], name="ElecStoCap")
        m.add_variables(lower=0, coords=[r, ra], name="TxCap")
        caps = {("ElecConvCap", ("WindOn", "NQ")): 7.0, ("ElecConvCap", ("OCGTgas", "NQ")): 3.0,
                ("ElecStoCap", ("BattStor02", "NQ")): 2.0, ("TxCap", ("NQ", "CQ")): 1.0}
        n = sv.fix_capacities(m, caps, free=("OCGTgas",))
        self.assertEqual(n, {"fixed": 3, "free": 1})
        ecc = m.variables["ElecConvCap"]
        self.assertEqual(float(ecc.lower.sel(GenTech="WindOn", Region="NQ")), 7.0)
        self.assertEqual(float(ecc.upper.sel(GenTech="WindOn", Region="NQ")), 7.0)
        self.assertEqual(float(ecc.lower.sel(GenTech="OCGTgas", Region="NQ")), 0.0)
        self.assertTrue(np.isinf(float(ecc.upper.sel(GenTech="OCGTgas", Region="NQ"))))

    def test_read_raw_solution(self):
        m = small_model()
        hs = m.to_highspy(set_names=True)
        hs.setOptionValue("output_flag", False)
        hs.run()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "s.sol"
            hs.setOptionValue("write_solution_style", 0)
            hs.writeSolution(str(path), 0)
            vals = sv.read_raw_solution(path)
        x = np.asarray(hs.getSolution().col_value)
        names = list(hs.getLp().col_names_)
        self.assertEqual(len(vals), len(names))
        for i in (0, 5, len(names) - 1):
            self.assertAlmostEqual(vals[names[i]], x[i], places=6)


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(sv is None, "needs highspy, linopy and the model")
class Weeks(unittest.TestCase):
    """Item 8: representative weeks."""

    def full_data(self):
        n = 4380
        rng = np.random.default_rng(0)
        hrs = np.arange(1, n + 1)
        dem = 1000 + 200 * np.sin(hrs / 700) + 50 * rng.standard_normal(n)
        dem[84 * 30 + 10] = 5000  # week 31 holds the peak
        return {"ElecDemand": {("NQ", int(h)): float(v) for h, v in zip(hrs, dem)},
                "VREprofile": {("WindOn", "NQ", int(h)): float(abs(np.sin(h / 50))) for h in hrs},
                "HydroChar": {("TAS", int(h)): 1.0 for h in hrs}, "Other": {"a": 1}}

    def test_choose_weeks(self):
        full = self.full_data()
        weeks, wts = sv.choose_weeks(full, 6)
        self.assertEqual(len(weeks), 6)
        self.assertEqual(weeks, sorted(weeks))
        self.assertIn(30, weeks)
        self.assertAlmostEqual(sum(wts), 4380 / 84)
        self.assertAlmostEqual(wts[weeks.index(30)], 4380 / 84 / 52)

    def test_weeks_data_lays_weeks_end_to_end(self):
        full = self.full_data()
        out = sv.weeks_data(full, [2, 30])
        self.assertEqual(len(out["ElecDemand"]), 168)
        self.assertEqual(out["ElecDemand"][("NQ", 1)], full["ElecDemand"][("NQ", 2 * 84 + 1)])
        self.assertEqual(out["ElecDemand"][("NQ", 85)], full["ElecDemand"][("NQ", 30 * 84 + 1)])
        self.assertEqual(out["VREprofile"][("WindOn", "NQ", 168)], full["VREprofile"][("WindOn", "NQ", 30 * 84 + 84)])
        self.assertEqual(out["Other"], {"a": 1})

    def test_weight_weeks(self):
        h = pd.Index(range(1, 169), name="h")
        m = linopy.Model()
        x = m.add_variables(lower=0, coords=[h], name="ElecEnergyProd")
        cap = m.add_variables(lower=0, name="ElecConvCap")
        m.add_constraints(x >= 1, name="ConElecDemandSupplyBalance")
        starts = xr.DataArray([1, 85], coords=[pd.Index([1, 85], name="h")])
        year_of = xr.DataArray([1 if i <= 84 else 85 for i in h], coords=[h], name="h")
        m.add_constraints(x.groupby(year_of).sum() - 8760 * cap <= 0, name="ConMaxAnnFuelElecProdYear")
        m.add_constraints(x.sum() <= 1000, name="ConMaxFossil")
        m.add_objective((2.0 * x).sum() + 5.0 * cap)
        lp = m.to_highspy(set_names=True).getLp()
        cost0 = np.array(lp.col_cost_)
        a0 = np.array(lp.a_matrix_.value_)
        info = sv.weight_weeks(lp, m, sv.label_period(m.variables), [10.0, 42.142857], [1.0, 3.0])
        cost = np.array(lp.col_cost_)
        names = list(lp.col_names_)
        lab = {int(n[1:]): j for j, n in enumerate(names)}
        xl = np.asarray(x.labels.values)
        self.assertAlmostEqual(cost[lab[xl[0]]], 2.0 * 2 * 10.0)
        self.assertAlmostEqual(cost[lab[xl[100]]], 2.0 * 2 * 42.142857)
        self.assertAlmostEqual(cost[lab[int(cap.labels.values)]], 5.0)  # capacity costs unchanged
        self.assertEqual((info["fuel_rows"], info["fossil_rows"]), (2, 1))
        w = np.array([10.0, 42.142857])
        r = w / w.mean()
        self.assertAlmostEqual(info["fossil_rhs_factor"], (r[0] * 1 + r[1] * 3) / 4)
        ups = np.array(lp.row_upper_)
        self.assertAlmostEqual(ups[np.isfinite(ups)].max(), 1000 * info["fossil_rhs_factor"])
        self.assertEqual(len(np.array(lp.a_matrix_.value_)), len(a0))
