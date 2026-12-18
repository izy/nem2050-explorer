"""Checks on each state as one region (models/pyomo/regions.py, change T5, test C10 aggregated).

Run with: python3 -m unittest discover -s tests
"""
import os
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
sys.path.insert(0, str(ROOT / "scripts"))
import regions  # noqa: E402

# Two states: A (sub-regions a1, a2) and B (b1).
RL = ["a1", "a2", "b1"]
RMAP = [("a1", "A"), ("a2", "A"), ("b1", "B")]


def toy():
    return {
        "ElecDemand": {("a1", 1): 10.0, ("a1", 2): 10.0, ("a2", 1): 30.0, ("a2", 2): 50.0, ("b1", 1): 5.0, ("b1", 2): 5.0},
        "HydroChar": {("a1", 1): 1.0, ("a1", 2): 0.0, ("a2", 1): 0.0, ("a2", 2): 0.0, ("b1", 1): 2.0, ("b1", 2): 2.0},
        "PeakDemand": {"a1": 10.0, "a2": 50.0, "b1": 5.0},
        "HydroCap": {"a1": 100.0, "b1": 20.0},
        "RenCapMax": {("WindOn", "a1"): 300.0, ("WindOn", "a2"): 100.0, ("WindOn", "b1"): 50.0},
        "ElecConvCapExisting": {("NucLarge", "a1"): 1000.0},
        "FOAKProjCap": {("NucLarge", "a1"): 1000.0},
        "FOAKProjCapCost": {("NucLarge", "a1"): 2.0e7},
        "ElecStoCapExisting": {("HydPump159", "a1"): 500.0, ("BattStor02", "a2"): 4.0, ("BattStor02", "b1"): 2.0},
        "ExistingCustBatt": {("BattStor02", "a2"): 2.0, ("BattStor02", "b1"): 1.0},
        "PHESProjCap": {("HydPump159", "a1"): 500.0},
        "VREprofile": {("WindOn", "a1", 1): 0.6, ("WindOn", "a1", 2): 0.2, ("WindOn", "a2", 1): 0.2, ("WindOn", "a2", 2): 0.6,
                       ("WindOn", "b1", 1): 0.5, ("WindOn", "b1", 2): 0.5},
        "ElecConnectCost": {("WindOn", "a1"): 100.0, ("WindOn", "a2"): 200.0, ("WindOn", "b1"): 50.0,
                            ("OCGTgas", "a1"): 10.0, ("OCGTgas", "a2"): 30.0, ("OCGTgas", "b1"): 20.0},
        "ElecStoConnectCost": {("BattStor02", r): 7.0 for r in RL},
        "PeakContribution": {("WindOn", "a1"): 0.1, ("WindOn", "a2"): 0.3, ("WindOn", "b1"): 0.2},
        "REZTxCost": {"a1": 1000.0, "a2": 3000.0, "b1": 500.0},
        "RegGenCostFactor": {("a1", "WindOn"): 1.0, ("a2", "WindOn"): 1.4, ("b1", "WindOn"): 1.0,
                             ("a1", "OCGTgas"): 1.0, ("a2", "OCGTgas"): 1.2, ("b1", "OCGTgas"): 1.1},
        "RegStoCostFactor": {("a1", "BattStor02"): 1.0, ("a2", "BattStor02"): 1.1, ("b1", "BattStor02"): 1.0,
                             ("a1", "HydPump159"): 1.0, ("a2", "HydPump159"): 0.0, ("b1", "HydPump159"): 0.0},
        "FuelAllowed_int": {("OCGTgas", "a1"): 0.0, ("OCGTgas", "a2"): 1.0, ("OCGTgas", "b1"): 1.0},
        "FuelEmissionFactor": {("OCGTgas", "a1"): 9.0, ("OCGTgas", "a2"): 0.05, ("OCGTgas", "b1"): 0.06},
        "TxCapCost": {("a1", "a2"): 5.0, ("a2", "a1"): 5.0, ("a1", "b1"): 30.0, ("b1", "a1"): 30.0,
                      ("a2", "b1"): 20.0, ("b1", "a2"): 20.0},
        "TxCapExisting": {("a1", "a2"): 400.0, ("a2", "a1"): 400.0, ("a1", "b1"): 100.0, ("b1", "a1"): 150.0,
                          ("a2", "b1"): 60.0, ("b1", "a2"): 70.0},
        "OperatingReserve": {"A": 10.0, "B": 5.0},
        "FuelPrice": {"OCGTgas": 12.0},
    }


RAW = {"RenCapMax": {("WindOn", "a1"): 300.0, ("WindOn", "a2"): 100.0, ("WindOn", "b1"): 50.0}}


class Pooling(unittest.TestCase):
    def setUp(self):
        self.pd = toy()
        self.out, self.log = regions.apply({"aggregate": "states"}, self.pd, RAW, RMAP, RL)

    def test_pooled_into_the_sub_region_with_most_demand(self):
        self.assertEqual(self.log["pooled_into"], {"A": "a2", "B": "b1"})
        self.assertEqual(self.log["emptied"], ["a1"])

    def test_sums_are_kept(self):
        o = self.out
        self.assertEqual(o["ElecDemand"], {("a2", 1): 40.0, ("a2", 2): 60.0, ("b1", 1): 5.0, ("b1", 2): 5.0})
        self.assertEqual(o["PeakDemand"], {"a2": 60.0, "b1": 5.0})
        self.assertEqual(o["HydroCap"], {"a2": 100.0, "b1": 20.0})
        self.assertEqual(o["RenCapMax"], {("WindOn", "a2"): 400.0, ("WindOn", "b1"): 50.0})
        self.assertEqual(o["ElecConvCapExisting"], {("NucLarge", "a2"): 1000.0})
        self.assertEqual(o["ElecStoCapExisting"][("HydPump159", "a2")], 500.0)
        self.assertEqual(o["FOAKProjCapCost"], {("NucLarge", "a2"): 2.0e7})

    def test_traces_weighted_by_resource_limit(self):
        o = self.out["VREprofile"]
        self.assertAlmostEqual(o[("WindOn", "a2", 1)], 0.75 * 0.6 + 0.25 * 0.2)
        self.assertAlmostEqual(o[("WindOn", "a2", 2)], 0.75 * 0.2 + 0.25 * 0.6)
        self.assertNotIn(("WindOn", "a1", 1), o)
        self.assertAlmostEqual(self.out["PeakContribution"][("WindOn", "a2")], 0.75 * 0.1 + 0.25 * 0.3)
        self.assertAlmostEqual(self.out["RegGenCostFactor"][("a2", "WindOn")], 0.75 * 1.0 + 0.25 * 1.4)
        self.assertAlmostEqual(self.out["REZTxCost"]["a2"], 0.75 * 1000.0 + 0.25 * 3000.0)

    def test_other_costs_averaged_where_buildable(self):
        o = self.out
        # OCGT may run only in a2 within state A: its factor, connection and emissions are a2's.
        self.assertAlmostEqual(o["RegGenCostFactor"][("a2", "OCGTgas")], 1.2)
        self.assertAlmostEqual(o["ElecConnectCost"][("OCGTgas", "a2")], 30.0)
        self.assertAlmostEqual(o["FuelEmissionFactor"][("OCGTgas", "a2")], 0.05)
        # The emptied sub-region is never cheaper than the pooled one.
        self.assertEqual(o["RegGenCostFactor"][("a1", "OCGTgas")], o["RegGenCostFactor"][("a2", "OCGTgas")])
        self.assertAlmostEqual(o["RegStoCostFactor"][("a2", "BattStor02")], 1.05)

    def test_nothing_runs_or_is_built_in_an_emptied_sub_region(self):
        o = self.out
        self.assertEqual(o["FuelAllowed_int"][("OCGTgas", "a1")], 0.0)
        self.assertEqual(o["FuelAllowed_int"][("OCGTgas", "a2")], 1.0)
        self.assertEqual(o["RegStoCostFactor"][("a1", "BattStor02")], 0.0)
        self.assertNotIn(("WindOn", "a1"), o["RenCapMax"])
        # Snowy 2.0's technology stays existing-only.
        self.assertEqual(o["RegStoCostFactor"][("a2", "HydPump159")], 0.0)
        self.assertEqual(o["RegStoCostFactor"][("a1", "HydPump159")], 0.0)

    def test_links(self):
        o = self.out
        self.assertEqual(o["TxCapExisting"], {("a2", "b1"): 160.0, ("b1", "a2"): 220.0})
        self.assertEqual(o["TxCapCost"], {("a2", "b1"): 20.0, ("b1", "a2"): 20.0})

    def test_untouched_and_input_unchanged(self):
        self.assertEqual(self.out["OperatingReserve"], {"A": 10.0, "B": 5.0})
        self.assertEqual(self.out["FuelPrice"], {"OCGTgas": 12.0})
        self.assertEqual(self.pd, toy())

    def test_refusals(self):
        with self.assertRaises(ValueError):
            regions.apply({"aggregate": "nem"}, self.pd, RAW, RMAP, RL)
        bad = dict(toy(), NewRegionalThing={("x", "a1"): 1.0})
        with self.assertRaises(ValueError):
            regions.apply({"aggregate": "states"}, bad, RAW, RMAP, RL)


class ChangeRecord(unittest.TestCase):
    def test_one_structural_item(self):
        import change_record
        diff = {"ElecDemand": {("a1", 1): (10.0, 0.0)}, "RenCapMax": {("WindOn", "a1"): (300.0, 0.0)}}
        items = change_record.describe({"regions": {"aggregate": "states"}, "changes": []}, diff, {})
        self.assertEqual([it["kind"] for it in items], ["data:swapped"])
        items = change_record.describe({"regions": {"aggregate": "states"}, "model": {"carbon_price": 1}}, diff, {})
        self.assertEqual([it["kind"] for it in items], ["unknown"])

    def test_gate_compares_the_regions_key(self):
        import input_gate
        self.assertIn("regions", input_gate.definition({"regions": {"aggregate": "states"}}))


def have_gdx() -> bool:
    gdx = os.environ.get("NEM_SEM_GDX")
    return bool(gdx and Path(gdx).exists() and (os.environ.get("NEM_GDXDUMP") or shutil.which("gdxdump")))


@unittest.skipUnless(have_gdx(), "needs NEM_SEM_GDX (CSIRO's DataUpLoad2050.gdx) and gdxdump")
class OnCsiroData(unittest.TestCase):
    def test_c10_aggregated_keeps_every_total(self):
        import inputs
        import overrides as ov
        import SEModel2050GenCost_pyomo as sem
        sv, pdata, _ = inputs.load_gdx(os.environ["NEM_SEM_GDX"])
        case = ov.get_case(ov.load(), "C10", "aggregated")
        base = sem.scenario_param_data(pdata, "Ren70", sem.WEATHER_YEAR, sv=sv)
        agg = sem.scenario_param_data(pdata, "Ren70", sem.WEATHER_YEAR, case=case, sv=ov.apply_scalars(case, sv))
        self.assertEqual(case["regions_log"]["pooled_into"], {"QLD": "SQ", "NSW": "SNW", "SA": "CSA", "VIC": "MEL", "TAS": "TAS"})
        for p in ("ElecDemand", "HydroChar", "HydroCap", "PeakDemand", "RenCapMax", "ElecStoCapExisting"):
            self.assertAlmostEqual(sum(agg[p].values()), sum(base[p].values()), places=3, msg=p)
        # Links only between states: the ten one-way links of the five state pairs.
        self.assertEqual(len(agg["TxCapCost"]), 10)


class Inertia(unittest.TestCase):
    """C07's minimum inertia (models/pyomo/extensions.py min_inertia)."""

    def test_cases_use_aemo_levels_and_the_same_h(self):
        import overrides as ov
        c = ov.load()["tests"]["C07"]["cases"]
        secure = c["inertia_secure_new"]["model"]["min_inertia"]
        shares = c["inertia_allocation_flywheel"]["model"]["min_inertia"]
        # AEMO, 2024 Inertia Report, Table 1: secure levels; sub-network allocations (Tasmania: satisfactory level).
        self.assertEqual(secure["mws"], {"NSW": 12500, "QLD": 13700, "SA": 5600, "TAS": 3800, "VIC": 15400})
        self.assertEqual(shares["mws"], {"NSW": 9600, "QLD": 10500, "SA": 4300, "TAS": 3200, "VIC": 11800})
        self.assertEqual((secure["price"], shares["price"]), (7600, 170))  # HoustonKemp for the AEMC, Table 3.1
        self.assertEqual(secure["h"], shares["h"])
        # The middle of each range in ERCOT's 2018 fleet survey.
        for k, (lo, hi) in {"USCBlack": (2.9, 4.5), "CCGTgas": (1.1, 9), "OCGTgas": (1, 12.5), "RecipGas": (1.1, 2.1),
                            "NucLarge": (3.8, 4.34), "hydro": (2, 3)}.items():
            self.assertAlmostEqual(secure["h"][k], (lo + hi) / 2, places=2, msg=k)

    def test_spec_refusals(self):
        import extensions
        states, fuels = ["NSW", "QLD", "SA", "TAS", "VIC"], ["USCBlack", "OCGTgas"]
        ok = {"mws": {s: 1 for s in states}, "h": {"USCBlack": 3, "hydro": 2}, "price": 1}
        extensions.inertia_spec(ok, states, fuels)
        for bad in (dict(ok, mws={"NSW": 1}), dict(ok, h={"WindOn": 1}), dict(ok, price=0)):
            with self.assertRaises(ValueError):
                extensions.inertia_spec(bad, states, fuels)

    def test_change_record_says_a_limit(self):
        import change_record
        self.assertEqual(change_record.MODEL_OPTIONS["min_inertia"][0], "limit:tightened")


class RunningCost(unittest.TestCase):
    def test_variable_running_cost_is_a_cost(self):
        import change_record
        diff = {"ElecConvVariableOM": {"NucLarge": (5.33, 24.09), "NucSMR": (5.33, 24.09)}}
        items = change_record.describe({"changes": [{"param": "ElecConvVariableOM"}]}, diff,
                                       {"FuelAllowed_int": {("NucLarge", "CNSW"): 1.0, ("NucSMR", "CSA"): 1.0}})
        self.assertEqual([it["kind"] for it in items], ["cost:dearer"])
