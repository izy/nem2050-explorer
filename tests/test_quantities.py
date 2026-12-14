"""quantities.csv: built from a small linopy model with SEM's variable names, solved by HiGHS from its
LP file, and read back through run_sem.py's own naming path (x<label> to GAMS names), then written by
run_sem.finish() beside results.csv. Checks each kind of row against the known optimum, the units in
the header, that no cost column is written, and that the totals agree with the report (report.compute)."""
import csv
import importlib.util
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
sys.path.insert(0, str(ROOT / "models" / "linopy"))

DT = 2.0  # hours per period, so generation is level * 2


def small_solved_model():
    """A three-period, two-region model whose optimum is known: generation and hydro fixed by their
    bounds, capacity at least each period's generation, 400 MWh of 4-hour batteries in NQ and 30 MW
    of new NQ-CQ transmission; minimise the capacity built. Returns (names, values, rename)."""
    import highspy
    import linopy
    import numpy as np
    import pandas as pd
    import xarray as xr
    import sem_linopy
    spec = importlib.util.spec_from_file_location("run_sem", ROOT / "models" / "pyomo" / "run_sem.py")
    rs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rs)

    regions = pd.Index(["NQ", "CQ"], name="Region")
    techs = pd.Index(["WindOn", "SolLargePV"], name="GenTech")
    h = pd.Index([1, 2, 3], name="h")
    prod_fixed = {("WindOn", "NQ"): [100, 300, 200], ("WindOn", "CQ"): [10, 20, 30],
                  ("SolLargePV", "NQ"): [0, 50, 0], ("SolLargePV", "CQ"): [0, 0, 0]}
    arr = np.array([[prod_fixed[(t, r)] for r in regions] for t in techs], dtype=float)
    da = xr.DataArray(arr, coords=[techs, regions, h])
    m = linopy.Model()
    cap = m.add_variables(lower=0, coords=[techs, regions], name="ElecConvCap")
    prod = m.add_variables(lower=da, upper=da, name="ElecEnergyProd")
    sto = m.add_variables(lower=0, coords=[pd.Index(["BattStor04"], name="ElecStoTech"), regions], name="ElecStoCap")
    tx = m.add_variables(lower=0, coords=[pd.Index(["NQ"], name="Region"), pd.Index(["CQ"], name="Region_al")],
                         name="TxCap")
    hyd = m.add_variables(lower=xr.DataArray([[5, 5, 5], [0, 7, 0]], coords=[regions, h]),
                          upper=xr.DataArray([[5, 5, 5], [0, 7, 0]], coords=[regions, h]), name="HydroDischar")
    m.add_constraints(cap - prod >= 0, name="ConCap")
    m.add_constraints(sto.sel(Region="NQ") >= 400, name="ConSto")
    m.add_constraints(tx >= 30, name="ConTx")
    m.add_constraints(hyd >= 0, name="ConHyd")
    m.add_objective(cap.sum() + sto.sum() + tx.sum())
    with tempfile.TemporaryDirectory() as d:
        lp = Path(d) / "small.lp"
        sem_linopy.write_lp(m, lp)
        hs = highspy.Highs()
        hs.setOptionValue("output_flag", False)
        hs.readModel(str(lp))
        hs.run()
        assert hs.modelStatusToString(hs.getModelStatus()) == "Optimal"
        names = list(hs.getLp().col_names_)
        values = list(hs.getSolution().col_value)
    rename = dict(sem_linopy.label_names(m, "var", rs.WANTED_FAMILIES))
    return rs, names, values, rename


def small_inputs():
    regions = ["NQ", "CQ", "SQ", "TAS"]
    pd_ = {
        "ElecConvCapExisting": {("WindOn", "CQ"): 15.0},
        "ElecStoCapExisting": {("BattStor04", "CQ"): 80.0},
        "FOAKProjCap": {},
        "HydroCap": {"NQ": 50.0, "CQ": 20.0},
        "Duration_Hrs": {"BattStor02": 2, "BattStor04": 4, "BattStor08": 8, "HydPump10": 10, "HydPump24": 24,
                         "HydPump48": 48, "HydPump159": 159},
        "TxCapCost": {("NQ", "CQ"): 1000.0, ("CQ", "NQ"): 1000.0},
        "TxCapExisting": {("NQ", "CQ"): 20.0, ("CQ", "SQ"): 5.0},
        "ElecDemand": {(r, h): 100.0 for r in regions for h in (1, 2, 3)},
        "FuelEfficiency": {t: 1.0 for t in ("USCBlack", "USCBlackCCS", "CCGTgas", "OCGTgas", "CCGTgasCCS",
                                             "RecipGas", "RecipH2", "NucSMR", "NucLarge")},
    }
    sv = {"dt": DT, "GJperMWh": 3.6, "HomeElecTxLossFactor": 0.0, "TxCapCostConversion": 1.0}
    param_data = {"HydroCap": pd_["HydroCap"], "FuelPrice": {"USCBlack": 4.0}, "FuelEfficiency": pd_["FuelEfficiency"]}
    return pd_, sv, param_data


class Quantities(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import highspy  # noqa: F401
            import linopy  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("linopy or highspy not installed")
        cls.rs, names, values, rename = small_solved_model()
        cls.levels = cls.rs._levels(names, values, rename)
        cls.pd_, cls.sv, cls.param_data = small_inputs()
        import report
        cls.report = report
        cls.rows = report.quantities(cls.levels, cls.pd_, cls.sv)
        cls.by = {(r["kind"], r["technology"], r["region"], r["link"]): r for r in cls.rows}

    def row(self, kind, tech="", region="", link=""):
        return self.by[(kind, tech, region, link)]

    def test_generation_rows(self):
        r = self.row("generation", "WindOn", "NQ")
        self.assertAlmostEqual(r["new_capacity_mw"], 300.0, places=4)
        self.assertAlmostEqual(r["capacity_mw"], 300.0, places=4)
        self.assertAlmostEqual(r["generation_gwh"], 600 * DT / 1e3, places=6)
        r = self.row("generation", "WindOn", "CQ")  # 15 MW existing plus 30 MW built
        self.assertAlmostEqual(r["new_capacity_mw"], 30.0, places=4)
        self.assertAlmostEqual(r["capacity_mw"], 45.0, places=4)
        self.assertAlmostEqual(r["generation_gwh"], 60 * DT / 1e3, places=6)
        self.assertAlmostEqual(self.row("generation", "SolLargePV", "NQ")["capacity_mw"], 50.0, places=4)
        # Every technology and region has a row, built or not.
        self.assertEqual(self.row("generation", "NucLarge", "TAS")["capacity_mw"], 0.0)

    def test_hydro_rows(self):
        r = self.row("hydro", "Hydro", "CQ")
        self.assertEqual(r["capacity_mw"], 20.0)
        self.assertAlmostEqual(r["generation_gwh"], 7 * DT / 1e3, places=6)
        self.assertAlmostEqual(self.row("hydro", "Hydro", "NQ")["generation_gwh"], 15 * DT / 1e3, places=6)

    def test_storage_power_and_energy(self):
        r = self.row("storage", "BattStor04", "NQ")
        self.assertAlmostEqual(r["storage_energy_mwh"], 400.0, places=4)
        self.assertAlmostEqual(r["capacity_mw"], 100.0, places=4)  # 400 MWh over 4 hours
        r = self.row("storage", "BattStor04", "CQ")  # existing only
        self.assertAlmostEqual(r["storage_energy_mwh"], 80.0, places=4)
        self.assertAlmostEqual(r["new_storage_energy_mwh"], 0.0, places=4)
        self.assertAlmostEqual(r["capacity_mw"], 20.0, places=4)

    def test_transmission_by_link(self):
        r = self.row("transmission", link="NQ-CQ")
        self.assertAlmostEqual(r["new_capacity_mw"], 30.0, places=4)
        self.assertAlmostEqual(r["capacity_mw"], 50.0, places=4)
        self.assertAlmostEqual(self.row("transmission", link="CQ-NQ")["capacity_mw"], 0.0, places=4)
        self.assertAlmostEqual(self.row("transmission", link="CQ-SQ")["capacity_mw"], 5.0, places=4)
        self.assertEqual(len([r for r in self.rows if r["kind"] == "transmission"]), 3)

    def test_totals_agree_with_the_report(self):
        rep = self.report.compute("Ren70", self.levels, self.pd_, self.sv)
        gen = [r for r in self.rows if r["kind"] in ("generation", "hydro")]
        self.assertAlmostEqual(sum(r["generation_gwh"] for r in gen) * 1e3, rep["TotalGeneration"][("Ren70",)], places=3)
        self.assertAlmostEqual(sum(r["capacity_mw"] for r in self.rows if r["kind"] == "generation"),
                               sum(rep["RElecConvCapAll"].values()), places=3)
        self.assertAlmostEqual(sum(r["storage_energy_mwh"] for r in self.rows if r["kind"] == "storage"),
                               sum(rep["RElecStoCapAll"].values()), places=3)

    def test_finish_writes_it_beside_results_csv(self):
        with tempfile.TemporaryDirectory() as d:
            tmp, out = Path(d) / "run.tmp", Path(d) / "run"
            tmp.mkdir()
            record = {"result": {}, "stages": {}, "_t0": time.time()}
            self.rs.finish(SimpleNamespace(scenario="Ren70"), record, tmp, out, self.levels, self.pd_, self.sv,
                           self.param_data, True)
            self.assertTrue((out / "results.csv").exists())
            with open(out / "quantities.csv", newline="") as f:
                rd = csv.DictReader(f)
                header = rd.fieldnames
                rows = list(rd)
        self.assertEqual(header, self.report.QUANTITY_FIELDS)
        # Units in the header; no costs.
        for col in header[4:]:
            self.assertTrue(col.endswith(("_mw", "_mwh", "_gwh")), col)
        self.assertFalse(any("cost" in c or "$" in c for c in header))
        self.assertEqual(len(rows), len(self.rows))
        nq = next(r for r in rows if r["kind"] == "storage" and r["technology"] == "BattStor04" and r["region"] == "NQ")
        self.assertAlmostEqual(float(nq["capacity_mw"]), 100.0, places=4)
        self.assertEqual(nq["generation_gwh"], "")

    def test_no_file_without_an_answer(self):
        with tempfile.TemporaryDirectory() as d:
            tmp, out = Path(d) / "run.tmp", Path(d) / "run"
            tmp.mkdir()
            record = {"result": {}, "stages": {}, "_t0": time.time()}
            self.rs.finish(SimpleNamespace(scenario="Ren70"), record, tmp, out, self.levels, self.pd_, self.sv,
                           self.param_data, False)
            self.assertFalse((out / "quantities.csv").exists())


if __name__ == "__main__":
    unittest.main()
