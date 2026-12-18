"""The pathway's 2035 step (test C19, change T7): spec, stored file, how it changes the scenario's
data, the numeric fossil share option, and the change record's wording."""
import copy
import json
import os
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
sys.path.insert(0, str(ROOT / "scripts"))

import pathway  # noqa: E402


def tiny_data():
    return {
        "year": 2035,
        "costs": {"FuelPrice": {"USCBlack": 3.0}},
        "existing_gen_mw": {("USCBlack", "CNSW"): 1000.0, ("USCBlackCCS", "MEL"): 500.0,
                            ("WindOn", "NQ"): 300.0, ("SolLargePV", "CQ"): 800.0},
        "existing_storage_mwh": {("BattStor02", "SQ"): 200.0},
        "brown_coal_slot": {"mw": 500.0, "stations": ["X"], "fuel_cost_per_gj": 0.9, "vom_per_mwh": 8.0,
                            "FuelEfficiency": 0.264, "FuelEmissionFactor": 0.083, "heat_rate_gj_per_mwh": 13.6},
        "customer_battery_scale": {r: 0.25 for r in pathway.REGIONS},
    }


def tiny_pd():
    return {
        "ElecConvCapExisting": {("NucLarge", "CNSW"): 0.0},
        "ElecStoCapExisting": {("BattStor02", "SQ"): 1000.0, ("HydPump159", "SNSW"): 350000.0},
        "ExistingCustBatt": {("BattStor02", "SQ"): 500.0},
        "RenCapMax": {("WindOn", "NQ"): 1000.0, ("SolLargePV", "CQ"): 500.0},
        "FuelPrice": {"USCBlack": 3.0, "USCBlackCCS": 3.0},
        "FuelEfficiency": {"USCBlack": 0.421, "USCBlackCCS": 0.3},
        "ElecConvVariableOM": {"USCBlack": 4.68, "USCBlackCCS": 8.85},
        "CarbStoCost": {"USCBlackCCS": 14.1},
        "CaptureRate": {"USCBlackCCS": 0.903},
        "FuelEmissionFactor": {("USCBlack", "MEL"): 0.09, ("USCBlackCCS", "MEL"): 0.09},
        "MaxAvailability": {"USCBlack": 0.64, "USCBlackCCS": 0.9},
    }


class Spec(unittest.TestCase):
    def test_year_only(self):
        self.assertEqual(pathway.check_spec({"year": 2035}), {"year": 2035})
        for bad in ({"year": 2040}, {"year": True}, {}, {"year": 2035, "carry": "x"}, None):
            with self.assertRaises(pathway.PathwayError):
                pathway.check_spec(bad)

    def test_financial_year(self):
        self.assertEqual(pathway.fy(2035), "2034-35")
        self.assertEqual(pathway.fy(2050), "2049-50")


class Stored(unittest.TestCase):
    def test_file_loads_and_matches_its_manifest(self):
        got = pathway.load({"year": 2035}, ROOT / "data" / "pathway")
        d, m = got["data"], got["meta"]
        self.assertEqual(d["year"], 2035)
        self.assertEqual(m["financial_year"], "2034-35")
        self.assertIn(("USCBlack", "CNSW"), d["existing_gen_mw"])
        self.assertNotIn("BrownCoal", {k[0] for k in d["existing_gen_mw"]})
        self.assertAlmostEqual(sum(v for k, v in d["existing_gen_mw"].items() if k[0] == pathway.SLOT),
                               d["brown_coal_slot"]["mw"], places=6)
        self.assertEqual(set(d["costs"]), {"ElecConvCapCost", "ElecStoCapCost", "TxCapCost", "FuelPrice",
                                           "IBRRemediationCost"})
        self.assertTrue(all(0 <= v <= 1 for v in d["customer_battery_scale"].values()))

    def test_tampered_file_is_refused(self):
        tmp = ROOT / "build" / "test-pathway"
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.copytree(ROOT / "data" / "pathway", tmp)
        man = tmp / "pathway-2035.json"
        m = json.loads(man.read_text())
        m["sha256"] = "0" * 64
        man.write_text(json.dumps(m))
        with self.assertRaises(pathway.PathwayError):
            pathway.load({"year": 2035}, tmp)
        shutil.rmtree(tmp)


class Apply(unittest.TestCase):
    def test_fleet_batteries_limits_and_slot(self):
        pd_ = tiny_pd()
        raw = copy.deepcopy(pd_)
        log = pathway.apply(tiny_data(), pd_, raw, ["BattStor02", "BattStor04"], {"BattStor02": 2.0})
        ex = pd_["ElecConvCapExisting"]
        self.assertEqual(ex[("USCBlack", "CNSW")], 1000.0)
        self.assertEqual(ex[("USCBlackCCS", "MEL")], 500.0)
        # customer part 500 MW x 2 h = 1,000 MWh scaled to 250; plus 200 MWh of grid batteries
        self.assertAlmostEqual(pd_["ElecStoCapExisting"][("BattStor02", "SQ")], 1000.0 - 750.0 + 200.0)
        self.assertEqual(pd_["ElecStoCapExisting"][("HydPump159", "SNSW")], 350000.0)
        self.assertEqual(log["customer_batteries_mwh"], {"2050": 1000.0, "2035": 250.0})
        self.assertEqual(pd_["RenCapMax"][("WindOn", "NQ")], 700.0)
        self.assertEqual(pd_["RenCapMax"][("SolLargePV", "CQ")], 0.0)
        self.assertEqual(log["zone_limits_used_mw"], 800.0)
        self.assertEqual(pd_["FuelPrice"]["USCBlackCCS"], 0.9)
        self.assertEqual(pd_["FuelPrice"]["USCBlack"], 3.0)
        self.assertEqual(pd_["CaptureRate"]["USCBlackCCS"], 0.0)
        self.assertEqual(pd_["CarbStoCost"]["USCBlackCCS"], 0.0)
        self.assertEqual(pd_["MaxAvailability"]["USCBlackCCS"], 0.64)
        self.assertEqual(pd_["FuelEmissionFactor"][("USCBlackCCS", "MEL")], 0.083)
        self.assertEqual(pd_["FuelEmissionFactor"][("USCBlack", "MEL")], 0.09)
        self.assertEqual(raw, tiny_pd(), "the input data must not change")

    def test_share_with_rooftop(self):
        self.assertAlmostEqual(pathway.large_scale_share(0.82, 221.04, 49.12), 0.78, places=4)
        self.assertAlmostEqual(pathway.large_scale_share(0.5, 100.0, 0.0), 0.5)


class FossilShare(unittest.TestCase):
    def test_target_from_case(self):
        import SEModel2050GenCost_pyomo as sem
        self.assertEqual(sem.fossil_share_target("Ren70"), sem.FossilEnergyShare["Ren70"])
        self.assertEqual(sem.fossil_share_target("Ren70", {"model": {"fossil_share": "off"}}), sem.FossilEnergyShare["Ren70"])
        self.assertEqual(sem.fossil_share_target("Ren70", {"model": {"fossil_share": 0.22}}), 0.22)
        for bad in (1.5, -0.1):
            with self.assertRaises(ValueError):
                sem.fossil_share_target("Ren70", {"model": {"fossil_share": bad}})

    def test_change_record_wording(self):
        import change_record as cr
        kind, text = cr.MODEL_OPTIONS["fossil_share"]
        self.assertEqual(text(0.22), "fossil share target set to 22% (a 78% renewable share)")
        self.assertEqual(text("off"), "fossil share target removed")


class Cases(unittest.TestCase):
    def test_both_2035_cases(self):
        t = json.loads((ROOT / "data" / "assumptions" / "test-scenarios.json").read_text())["tests"]["C19"]["cases"]
        for name, share in (("pathway_2035_target", 0.22), ("pathway_2035_line", 0.5213)):
            c = t[name]
            self.assertEqual(c["pathway"], {"year": 2035})
            self.assertEqual(c["traces"], {"step_hours": 2, "method": "sample", "year": 2035})
            self.assertEqual(c["model"], {"fossil_share": share})
            self.assertEqual(c["intent"]["expected_cost"], "either")


def have_gdx():
    gdx = os.environ.get("NEM_SEM_GDX")
    return bool(gdx and Path(gdx).exists() and (os.environ.get("NEM_GDXDUMP") or shutil.which("gdxdump"))
                and os.environ.get("NEM_TRACES"))


@unittest.skipUnless(have_gdx(), "needs NEM_SEM_GDX, gdxdump and NEM_TRACES with the 2035 traces")
class WithCsiroData(unittest.TestCase):
    def test_scenario_data_and_record(self):
        import inputs
        import overrides
        import SEModel2050GenCost_pyomo as sem
        import change_record as cr
        sv, pdata, _ = inputs.load_gdx(os.environ["NEM_SEM_GDX"])
        tests = overrides.load()
        case = overrides.get_case(tests, "C19", "pathway_2035_target")
        sv1 = overrides.apply_scalars(case, sv)
        pd1 = sem.scenario_param_data(pdata, "Ren70", sem.WEATHER_YEAR, case=case, sv=sv1)
        pd0 = sem.scenario_param_data(pdata, "Ren70", sem.WEATHER_YEAR, sv=sv)
        self.assertGreater(sum(pd1["ElecConvCapExisting"].values()), 50000)
        self.assertEqual(pd1["CaptureRate"]["USCBlackCCS"], 0.0)
        self.assertEqual(pd1["FuelAllowed_int"].get(("USCBlackCCS", "MEL"), 0.0), 0.0)
        items = cr.describe(case, cr.input_diff(pd0, pd1, sv, sv1), pd1)
        kinds = {i["kind"] for i in items}
        self.assertNotIn("unknown", kinds)
        self.assertTrue({"data:swapped", "option:added", "option:removed", "limit:tightened"} <= kinds)


if __name__ == "__main__":
    unittest.main()
