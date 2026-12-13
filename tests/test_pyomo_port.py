"""Small checks for the Pyomo port's helpers. The full-size check is scripts/compare_lp.py
against the GAMS reference LP (see models/pyomo/README.md).

Run with: python3 -m unittest discover -s tests
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
sys.path.insert(0, str(ROOT / "scripts"))


class Names(unittest.TestCase):
    def test_pyomo_labels_to_gams(self):
        from names import gams_name
        self.assertEqual(gams_name("ElecEnergyProd(USCBlack_NQ_1)"), "ElecEnergyProd(USCBlack,NQ,1)")
        self.assertEqual(gams_name("c_u_ConMaxElecTx(NQ_CQ_7)_"), "ConMaxElecTx(NQ,CQ,7)")
        self.assertEqual(gams_name("c_e_ConMaxPHES159_"), "ConMaxPHES159")
        self.assertEqual(gams_name("c_l_ConMinFossil_"), "ConMinFossil")
        self.assertEqual(gams_name("ConMaxFuelElecProd(USCBlack,NQ,1)"), "ConMaxFuelElecProd(USCBlack,NQ,1)")


class Scenarios(unittest.TestCase):
    def test_scenario_assignment_follows_gams(self):
        import SEModel2050GenCost_pyomo as sem
        regions = sem.Region_list
        pdata = {
            "MaxAvailability": {"USCBlack": 0.9, "CCGTgas": 0.9, "OCGTgas": 0.35},
            "PHESProjCap": {("HydPump10", "NQ"): 2000.0, ("HydPump24", "NQ"): 5.0},
            "ExistingCustBatt": {("BattStor02", "NQ"): 10.0, ("BattStor08", "NQ"): 20.0},
            "Duration_Hrs": {"BattStor02": 2.0, "BattStor04": 4.0, "BattStor08": 8.0},
            "FuelAllowed_int": {("USCBlack", "NQ"): 1, ("NucLarge", "NQ"): 1, ("USCBlackCCS", "NQ"): 1},
            "RenCapMax": {("WindOn", "NQ"): 100.0, ("WindOffFix", "NQ"): 50.0},
            "FOAKProjCap": {("NucLarge", "CNSW"): 1000.0},
            "OperatingReserve": {"NSW": 705.0},
            "FuelPrice": {"USCBlack": 3.68667, "CCGTgas": 13.39},
            "DdProf2050": {("2011", "NQ", "1"): 100.0, ("2012", "NQ", "1"): 999.0},
            "RezProf2050": {("2011", "WindOn", "NQ", "1"): 0.5},
            "PeakDemandW": {("2011", "NQ"): 3000.0},
            "HydroInflow": {("2011", "TAS", "2"): 7.0},
        }
        ren70 = sem.scenario_param_data(pdata, "Ren70")
        ren90 = sem.scenario_param_data(pdata, "Ren90")
        self.assertEqual(ren70["MaxAvailability"]["USCBlack"], 0.64)
        self.assertEqual(ren70["MaxAvailability"]["CCGTgas"], 0.47)
        self.assertEqual(ren70["MaxAvailability"]["OCGTgas"], 0.35)
        self.assertEqual(ren70["FuelPrice"]["USCBlack"], 4.4)       # Ren70 is in SF
        self.assertEqual(ren90["FuelPrice"]["USCBlack"], 3.68667)   # Ren90 is not
        self.assertEqual(pdata["FuelPrice"]["USCBlack"], 3.68667)   # input unchanged
        self.assertEqual(ren70["FuelAllowed_int"][("NucLarge", "NQ")], 0.0)
        self.assertEqual(ren70["FuelAllowed_int"][("USCBlackCCS", "NQ")], 0.0)
        self.assertEqual(ren70["FuelAllowed_int"][("USCBlack", "NQ")], 1.0)
        self.assertEqual(ren70["RenCapMax"][("WindOffFix", "NQ")], 0.0)
        self.assertEqual(ren70["FOAKProjCap"][("NucLarge", "CNSW")], 0.0)
        self.assertEqual(ren70["ElecConvCapExisting"][("NucLarge", "CNSW")], 0.0)
        # Customer batteries are 2 and 4 hours in 2026-27: the 8-hour record is not counted
        self.assertEqual(ren70["ElecStoCapExisting"], {("HydPump10", "NQ"): 2000.0, ("BattStor02", "NQ"): 20.0})
        self.assertEqual(ren70["ElecDemand"], {("NQ", 1): 100.0})
        self.assertEqual(ren70["VREprofile"], {("WindOn", "NQ", 1): 0.5})
        self.assertEqual(ren70["PeakDemand"]["NQ"], 3000.0)
        self.assertEqual(ren70["HydroChar"][("TAS", 2)], 7.0)
        self.assertEqual(len(ren70["HydroChar"]), len(regions) * 4380)
        self.assertNotIn("DdProf2050", ren70)
        with self.assertRaises(ValueError):
            sem.scenario_param_data(pdata, "NOAKStageTech")


class CompareLp(unittest.TestCase):
    def write(self, path, text):
        Path(path).write_text(text)

    def test_same_lp_with_flipped_rows_matches_and_a_changed_coefficient_does_not(self):
        gams = """NAME
ROWS
 N  Obj
 L  ConA(NQ)
 G  ConB(NQ)
 E  ConC(NQ)
COLUMNS
    x(NQ)  Obj  1.5  ConA(NQ)  2
    x(NQ)  ConB(NQ)  1  ConC(NQ)  1
    y(NQ)  ConA(NQ)  1  ConC(NQ)  -1
RHS
    RHS  ConA(NQ)  4  ConB(NQ)  1
ENDATA
"""
        ours = """minimize
Obj: 1.5 x(NQ)
subject to
c_u_ConA(NQ)_: 2 x(NQ) + y(NQ) <= 4
c_u_ConB(NQ)_: - x(NQ) <= -1
c_e_ConC(NQ)_: - x(NQ) + y(NQ) = 0
end
"""
        with tempfile.TemporaryDirectory() as d:
            g, o = f"{d}/g.mps", f"{d}/o.lp"
            self.write(g, gams)
            self.write(o, ours)
            run = lambda: subprocess.run([sys.executable, str(ROOT / "scripts/compare_lp.py"), g, o, "--append-index", "none=0"],
                                         capture_output=True, text=True)
            self.assertEqual(run().returncode, 0, run().stdout)
            self.write(o, ours.replace("2 x(NQ) + y(NQ) <= 4", "2.001 x(NQ) + y(NQ) <= 4"))
            self.assertEqual(run().returncode, 1)


class StandardForm(unittest.TestCase):
    def test_arrays_bounds_names_and_residuals(self):
        import numpy as np
        from pyomo.environ import ConcreteModel, Constraint, NonNegativeReals, Objective, Set, Var

        import standard_form
        m = ConcreteModel()
        m.R = Set(initialize=["NQ", "CQ"])
        m.Gen = Var(m.R, domain=NonNegativeReals, bounds=(0, 5))
        m.Flow = Var(bounds=(-2, None))
        m.Obj = Objective(expr=2 * m.Gen["NQ"] + 3 * m.Gen["CQ"])
        m.ConBal = Constraint(m.R, rule=lambda m, r: m.Gen[r] + (m.Flow if r == "NQ" else -m.Flow) >= 1)
        m.ConCap = Constraint(expr=m.Gen["NQ"] + m.Gen["CQ"] <= 8)
        m.ConEq = Constraint(expr=m.Gen["NQ"] - m.Gen["CQ"] == 0.5)
        m.ConRange = Constraint(expr=(0, m.Flow, 1))
        sf = standard_form.compile_instance(m)
        self.assertEqual(sf.shape, (5, 3))
        names = {sf.row_name(i): i for i in range(sf.shape[0])}
        self.assertEqual(set(names), {"ConBal(NQ)", "ConBal(CQ)", "ConCap", "ConEq", "ConRange"})
        i = names["ConBal(NQ)"]
        self.assertEqual((sf.row_lo[i], sf.row_hi[i]), (1.0, np.inf))
        i = names["ConCap"]
        self.assertEqual((sf.row_lo[i], sf.row_hi[i]), (-np.inf, 8.0))
        i = names["ConEq"]
        self.assertEqual((sf.row_lo[i], sf.row_hi[i]), (0.5, 0.5))
        i = names["ConRange"]
        self.assertEqual((sf.row_lo[i], sf.row_hi[i]), (0.0, 1.0))
        cols = {n: j for j, n in enumerate(sf.col_names())}
        self.assertEqual((sf.col_lo[cols["Flow"]], sf.col_hi[cols["Flow"]]), (-2.0, np.inf))
        self.assertEqual(sf.c[cols["Gen(CQ)"]], 3.0)
        x = np.zeros(3)
        x[cols["Gen(NQ)"]], x[cols["Gen(CQ)"]], x[cols["Flow"]] = 1.5, 1.0, 1.5
        res = standard_form.residuals(sf, x, "test")
        self.assertAlmostEqual(res["objective_from_arrays"], 6.0)
        # ConBal(CQ): 1.0 - 1.5 = -0.5 against >= 1, so 1.5 short; ConRange: 1.5 against <= 1
        self.assertAlmostEqual(res["rows_by_equation"]["ConBal"]["max_abs"], 1.5)
        self.assertEqual(res["rows_by_equation"]["ConBal"]["at"], "ConBal(CQ)")
        self.assertEqual(res["rows_by_equation"]["ConBal"]["over_1"], 1)
        self.assertAlmostEqual(res["rows_by_equation"]["ConRange"]["max_abs"], 0.5)
        self.assertEqual(res["rows_by_equation"]["ConEq"]["max_abs"], 0.0)
        self.assertEqual(res["columns_by_variable"]["Gen"]["max_abs"], 0.0)
        # Written and read back (as between the build and solve stages): same arrays, names and residuals
        with tempfile.TemporaryDirectory() as d:
            sf.save(f"{d}/arrays.npz")
            back = standard_form.StandardForm.load(f"{d}/arrays.npz")
            self.assertEqual((back.A != sf.A).nnz, 0)
            for a in ("c", "row_lo", "row_hi", "col_lo", "col_hi", "row_family", "col_family"):
                np.testing.assert_array_equal(getattr(back, a), getattr(sf, a))
            self.assertEqual([back.row_name(i) for i in range(5)], [sf.row_name(i) for i in range(5)])
            self.assertEqual(back.col_names(), sf.col_names())
            self.assertEqual(standard_form.residuals(back, x, "test"), res)
            light = standard_form.StandardForm.load(f"{d}/arrays.npz", names=False)
            self.assertIsNone(light.row_names_blob)


class Loaded(unittest.TestCase):
    def test_a_cost_change_updates_only_the_objective_and_matches_a_full_compile(self):
        import numpy as np
        from pyomo.environ import ConcreteModel, Constraint, NonNegativeReals, Objective, Param, Set, Var

        import loaded
        import standard_form
        m = ConcreteModel()
        m.T = Set(initialize=["Sol", "Gas"])
        m.Cap = Param(m.T, mutable=True, initialize={"Sol": 10.0, "Gas": 4.0})
        m.Fuel = Param(mutable=True, initialize=2.0)
        m.X = Var(m.T, domain=NonNegativeReals)
        m.G = Var(domain=NonNegativeReals)
        m.Obj = Objective(expr=sum(m.Cap[t] * m.X[t] for t in m.T) + m.Fuel * 3 * m.G + 7)
        m.Dem = Constraint(expr=m.X["Sol"] + m.X["Gas"] + m.G >= 5)
        sf = standard_form.compile_instance(m)
        lm = loaded.LoadedModel(m, sf)
        c, off, _ = lm.objective()
        np.testing.assert_array_equal(c, sf.c)
        self.assertEqual(off, 7.0)
        self.assertEqual(lm.apply([{"param": "Cap", "index": "Sol", "scale": 1.5}, {"param": "Fuel", "value": 4.0}]), 2)
        c2, _, _ = lm.objective()
        cols = {n: j for j, n in enumerate(sf.col_names())}
        self.assertEqual(c2[cols["X(Sol)"]], 15.0)
        self.assertEqual(c2[cols["G"]], 12.0)
        chk = lm.check(c2)
        self.assertTrue(chk["c_equal"] and chk["A_unchanged"] and chk["row_bounds_unchanged"] and chk["col_bounds_unchanged"])
        lm.reset()
        np.testing.assert_array_equal(lm.objective()[0], sf.c)
        # Arrays from a file (a cached build): columns found by name
        with tempfile.TemporaryDirectory() as d:
            sf.save(f"{d}/arrays.npz")
            back = standard_form.StandardForm.load(f"{d}/arrays.npz")
            lm2 = loaded.LoadedModel(m, back)
            lm2.apply([{"param": "Cap", "index": "Sol", "scale": 1.5}, {"param": "Fuel", "value": 4.0}])
            np.testing.assert_array_equal(lm2.objective()[0], c2)


class RawSolution(unittest.TestCase):
    """--highs-binary reads the solution back from HiGHS's raw solution file (write_solution_style 0)."""

    def test_read_raw_solution(self):
        import run_sem
        text = ("Model status\nOptimal\n\n# Primal solution values\nFeasible\nObjective 8\n# Columns 2\n"
                "ElecEnergyProd(USCBlack_NQ_1) 4\nTxCap(NQ_CQ) 0\n# Rows 1\nc1 4\n\n# Dual solution values\n"
                "Feasible\n# Columns 2\nElecEnergyProd(USCBlack_NQ_1) 0\nTxCap(NQ_CQ) 1\n")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.sol"
            p.write_text(text)
            status, obj, names, values = run_sem.read_raw_solution(p)
        self.assertEqual(status, "Optimal")
        self.assertEqual(obj, 8.0)
        self.assertEqual(names, ["ElecEnergyProd(USCBlack_NQ_1)", "TxCap(NQ_CQ)"])
        self.assertEqual(values, [4.0, 0.0])


class WarmStart(unittest.TestCase):
    """--warm-start: the earlier run's primal and dual go to cuOpt's DataModel; wrong sizes are refused."""

    def _fake_cuopt(self, calls):
        import types

        import numpy as np

        class DataModel:
            def __getattr__(self, name):
                return lambda *a: calls.setdefault(name, a)

        class Settings:
            def set_parameter(self, k, v):
                pass

        class Sol:
            def get_primal_solution(self):
                return np.array([1.0, 2.0])

            def get_dual_solution(self):
                return np.array([0.5])

            def get_lp_stats(self):
                return {"nb_iterations": 3}

            def get_termination_status(self):
                return "Optimal"

            def get_primal_objective(self):
                return 3.0

            get_dual_objective = get_primal_objective

            def get_solve_time(self):
                return 0.1

        lp = types.SimpleNamespace(DataModel=DataModel, SolverSettings=Settings, Solve=lambda dm, st: Sol())
        params = types.SimpleNamespace(get_solver_parameter_names=lambda: [
            "method", "time_limit", "relative_primal_tolerance", "relative_dual_tolerance",
            "relative_gap_tolerance", "log_to_console"])
        mods = {"cuopt": types.ModuleType("cuopt"), "cuopt.linear_programming": lp,
                "cuopt.linear_programming.solver": types.ModuleType("s"),
                "cuopt.linear_programming.solver.solver_parameters": params}
        mods["cuopt"].linear_programming = lp
        return mods

    def _sf(self):
        import types

        import numpy as np
        import scipy.sparse as sp
        return types.SimpleNamespace(A=sp.csr_matrix(np.array([[1.0, 1.0]])), row_lo=np.array([3.0]),
                                     row_hi=np.array([3.0]), col_lo=np.zeros(2), col_hi=np.full(2, 10.0),
                                     c=np.array([1.0, 1.0]), c_offset=0.0)

    def test_initial_values_reach_cuopt_and_the_dual_comes_back(self):
        from unittest import mock

        import numpy as np

        import cuopt_solve
        calls = {}
        with mock.patch.dict(sys.modules, self._fake_cuopt(calls)):
            res = cuopt_solve.solve(self._sf(), 1e-6, initial=(np.array([1.0, 2.0]), np.array([0.5])))
            np.testing.assert_array_equal(calls["set_initial_primal_solution"][0], [1.0, 2.0])
            np.testing.assert_array_equal(calls["set_initial_dual_solution"][0], [0.5])
            self.assertEqual(res["warm_start"], {"primal_values": 2, "dual_values": 1})
            np.testing.assert_array_equal(res["y"], [0.5])
            with self.assertRaises(SystemExit):
                cuopt_solve.solve(self._sf(), 1e-6, initial=(np.array([1.0]), None))

    def test_load_warm_checks_sizes(self):
        import types

        import numpy as np

        import run_sem
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "warm.npz"
            np.savez(p, x=np.array([1.0, 2.0]), y=np.array([0.5]))
            (x0, y0), info = run_sem._load_warm(types.SimpleNamespace(warm_start=p), self._sf())
            self.assertEqual((info["primal_values"], info["dual_values"]), (2, 1))
            np.savez(p, x=np.array([1.0, 2.0, 3.0]), y=np.array([0.5]))
            with self.assertRaises(SystemExit):
                run_sem._load_warm(types.SimpleNamespace(warm_start=p), self._sf())


class LinopyNames(unittest.TestCase):
    """The linopy port's x<label>/c<label> names map back to GAMS's form."""

    def test_label_names_and_levels(self):
        import linopy
        import pandas as pd

        sys.path.insert(0, str(ROOT / "models" / "linopy"))
        import run_sem
        import sem_linopy
        m = linopy.Model()
        x = m.add_variables(lower=0, coords=[pd.Index(["USCBlack", "WindOn"], name="GenTech"),
                                             pd.Index([1, 2], name="h")], name="ElecEnergyProd")
        y = m.add_variables(lower=0, coords=[pd.Index(["NQ", "CQ"], name="Region"),
                                             pd.Index(["NQ", "CQ"], name="Region_al")], name="TxCap",
                            mask=pd.DataFrame([[False, True], [True, False]]).values)
        m.add_constraints(x.sum("h") <= 1, name="ConMax")
        m.add_constraints(y.sum() >= 0, name="ConOne")
        cols = dict(sem_linopy.label_names(m, "var"))
        rows = dict(sem_linopy.label_names(m, "con"))
        self.assertEqual(cols["x0"], "ElecEnergyProd(USCBlack,1)")
        self.assertEqual(cols["x3"], "ElecEnergyProd(WindOn,2)")
        self.assertEqual(sorted(v for v in cols.values() if v.startswith("TxCap")), ["TxCap(CQ,NQ)", "TxCap(NQ,CQ)"])
        self.assertEqual(rows["c1"], "ConMax(WindOn)")
        self.assertEqual(rows["c2"], "ConOne")
        levels = run_sem._levels(["x0", "x3", "x9"], [1.5, 2.5, 3.5], cols)
        self.assertEqual(levels, {"ElecEnergyProd(USCBlack,1)": 1.5, "ElecEnergyProd(WindOn,2)": 2.5})


if __name__ == "__main__":
    unittest.main()
