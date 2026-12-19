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
    def test_two_steps(self):
        self.assertEqual(pathway.check_spec({"year": 2035}), {"year": 2035})
        self.assertEqual(pathway.check_spec({"year": 2050, "after": "pathway_2035_line"}),
                         {"year": 2050, "after": "pathway_2035_line"})
        self.assertEqual(pathway.check_spec({"year": 2035, "after": "pathway5_2030"}), {"year": 2035, "after": "pathway5_2030"})
        for bad in ({"year": 2042}, {"year": True}, {}, {"year": 2035, "carry": "x"}, None, {"year": 2050},
                    {"year": 2050, "after": "../x"}, {"year": 2040, "after": "build_cap"}):
            with self.assertRaises(pathway.PathwayError):
                pathway.check_spec(bad)
        self.assertEqual(pathway.file_name({"year": 2050, "after": "pathway_2035_line"}), "pathway-2050.json.gz")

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

    def test_carried_builds_stand(self):
        pd_ = tiny_pd()
        pd_["TxCapExisting"] = {("NQ", "CQ"): 1440.0, ("CQ", "NQ"): 1200.0}
        raw = copy.deepcopy(pd_)
        data = dict(tiny_data(), year=2050, brown_coal_slot=None, customer_battery_scale={r: 1.0 for r in pathway.REGIONS},
                    carry={"after": "pathway_2035_target", "from_run": "1", "carried_cost": {"total": 5e9},
                           "new_gen_mw": {("WindOn", "NQ"): 100.0, ("OCGTgas", "SQ"): 50.0},
                           "new_storage_mwh": {("BattStor04", "SQ"): 400.0},
                           "new_tx_mw": {("NQ", "CQ"): 60.0, ("CQ", "NQ"): 60.0}})
        log = pathway.apply(data, pd_, raw, ["BattStor02", "BattStor04"], {"BattStor02": 2.0})
        self.assertEqual(pd_["ElecConvCapExisting"][("OCGTgas", "SQ")], 50.0)
        self.assertEqual(pd_["RenCapMax"][("WindOn", "NQ")], 1000.0 - 300.0 - 100.0)
        self.assertEqual(pd_["ElecStoCapExisting"][("BattStor04", "SQ")], 400.0)
        self.assertEqual(pd_["TxCapExisting"], {("NQ", "CQ"): 1500.0, ("CQ", "NQ"): 1260.0})
        self.assertEqual(log["carried_cost_dollars"], 5e9)
        self.assertEqual(log["carried"]["transmission_mw"], 120.0)
        self.assertNotIn("brown_coal_mw", log)
        self.assertEqual(raw["TxCapExisting"], {("NQ", "CQ"): 1440.0, ("CQ", "NQ"): 1200.0})

    def test_carried_cost_terms(self):
        pd1 = {"ElecConvCapCost": {"WindOn": 2.0e6, "OCGTgas": 1.0e6}, "RegGenCostFactor": {("NQ", "WindOn"): 1.1, ("SQ", "OCGTgas"): 1.0},
               "ElecConvCapCostConversion": {"WindOn": 0.1, "OCGTgas": 0.2}, "ElecConvFixedOM": {"WindOn": 29000.0, "OCGTgas": 26000.0},
               "ElecConnectCost": {("WindOn", "NQ"): 100.0}, "IBRRemediationCost": {"WindOn": 1000.0}, "REZTxCost": {"NQ": 50000.0},
               "FuelConnectCost": {"OCGTgas": 400000.0}, "ElecStoCapCost": {"BattStor04": 300000.0},
               "RegStoCostFactor": {("SQ", "BattStor04"): 1.0}, "ElecStoConnectCost": {("BattStor04", "SQ"): 4000.0},
               "Duration_Hrs": {"BattStor04": 4.0}, "ElecStoCapCostConversion": {"BattStor04": 0.15},
               "ElecStoFixedOM": {"BattStor04": 8000.0}, "TxCapCost": {("NQ", "CQ"): 1.0e6}}
        out = pathway.carried_cost(pd1, {"TxCapCostConversion": 0.05}, {("WindOn", "NQ"): 10.0, ("OCGTgas", "SQ"): 5.0},
                                   {("BattStor04", "SQ"): 40.0}, {("NQ", "CQ"): 2.0, ("CQ", "NQ"): 2.0})
        self.assertAlmostEqual(out["VRECapitalCost"], 10 * 2e6 * 1.1 * 0.1)
        self.assertAlmostEqual(out["PeakingCapitalCost"], 5 * 1e6 * 0.2)
        self.assertAlmostEqual(out["FixedOandM"], 10 * 29000 + 5 * 26000)
        self.assertAlmostEqual(out["ConnectCost"], 10 * 100 * 0.1)
        self.assertAlmostEqual(out["IBRCost"], 10 * 1000 * 0.1)
        self.assertAlmostEqual(out["REZTranCost"], 10 * 50000 * 0.05)
        self.assertAlmostEqual(out["FuelConnectCost"], 5 * 400000 * 0.2)
        self.assertAlmostEqual(out["StorageCost"], 40 * ((300000 + 4000 / 4) * 0.15 + 8000 / 4))
        self.assertAlmostEqual(out["OtherTranCost"], 2 * 1e6 * 0.05)
        self.assertAlmostEqual(out["total"], sum(out[k] for k in pathway.CARRIED_LINES))

    def test_chain_keeps_what_still_stands(self):
        carry = {"after": "pathway5_2045", "from_run": "5", "items": [
            {"kind": "gen", "key": "WindOn|NQ", "amount": 100.0, "built": 2030, "life": 25.0, "charge": 10.0},
            {"kind": "sto", "key": "BattStor04|SQ", "amount": 400.0, "built": 2030, "life": 20.0, "charge": 4.0},
            {"kind": "sto", "key": "BattStor04|SQ", "amount": 200.0, "built": 2040, "life": 20.0, "charge": 3.0},
            {"kind": "tx", "key": "NQ|CQ", "amount": 50.0, "built": 2035, "life": 50.0, "charge": 2.0}]}
        got = pathway.standing(carry, 2050)
        self.assertEqual(got["new_gen_mw"], {"WindOn|NQ": 100.0})
        self.assertEqual(got["new_storage_mwh"], {"BattStor04|SQ": 200.0})   # the 2030 batteries are 20 years old
        self.assertEqual(got["new_tx_mw"], {"NQ|CQ": 50.0})
        self.assertEqual(got["carried_cost"], {"total": 15.0, "retired_charges": 4.0})
        self.assertEqual(pathway.standing(carry, 2045)["carried_cost"]["total"], 19.0)
        with self.assertRaises(pathway.PathwayError):
            pathway.standing(carry, 2040)

    def test_items_add_up(self):
        pd1 = {"ElecConvCapCost": {"WindOn": 2.0e6}, "RegGenCostFactor": {("NQ", "WindOn"): 1.0},
               "ElecConvCapCostConversion": {"WindOn": 0.1}, "ElecConvFixedOM": {"WindOn": 1000.0},
               "ElecConvEconomicLife_Yrs": {"WindOn": 25}, "ElecStoEconomicLife_Yrs": {"BattStor04": 20},
               "Duration_Hrs": {"BattStor04": 4.0}, "ElecStoCapCost": {"BattStor04": 1e5},
               "ElecStoCapCostConversion": {"BattStor04": 0.1}, "TxCapCost": {("NQ", "CQ"): 1e6}}
        sv1 = {"TxCapCostConversion": 0.05, "TxEconomicLife_Yrs": 50}
        gen, sto, tx = {("WindOn", "NQ"): 10.0}, {("BattStor04", "SQ"): 40.0}, {("NQ", "CQ"): 2.0}
        items = pathway.carried_items(pd1, sv1, gen, sto, tx, 2030)
        self.assertEqual([(i["kind"], i["key"], i["life"], i["built"]) for i in items],
                         [("gen", "WindOn|NQ", 25.0, 2030), ("sto", "BattStor04|SQ", 20.0, 2030), ("tx", "NQ|CQ", 50.0, 2030)])
        self.assertAlmostEqual(sum(i["charge"] for i in items), pathway.carried_cost(pd1, sv1, gen, sto, tx)["total"])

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


class Report(unittest.TestCase):
    def test_carried_cost_line(self):
        import report
        rep = {"ObjStack": {("Ren70", "FuelCost"): 60.0, ("Ren70", "VRECapitalCost"): 40.0},
               "CostStack": {("Ren70", "FuelCost"): 0.6, ("Ren70", "VRECapitalCost"): 0.4},
               "AverageCost": {("Ren70",): 1.0}}
        report.add_cost_item(rep, "Ren70", "CarriedCost", 50.0)
        self.assertEqual(rep["ObjStack"][("Ren70", "CarriedCost")], 50.0)
        self.assertAlmostEqual(rep["CostStack"][("Ren70", "CarriedCost")], 0.5)
        self.assertAlmostEqual(rep["AverageCost"][("Ren70",)], 1.5)


class Cases(unittest.TestCase):
    def test_both_2035_cases(self):
        t = json.loads((ROOT / "data" / "assumptions" / "test-scenarios.json").read_text())["tests"]["C19"]["cases"]
        for name, share in (("pathway_2035_target", 0.22), ("pathway_2035_line", 0.5213)):
            c = t[name]
            self.assertEqual(c["pathway"], {"year": 2035})
            self.assertEqual(c["traces"], {"step_hours": 2, "method": "sample", "year": 2035})
            self.assertEqual(c["model"], {"fossil_share": share})
            self.assertEqual(c["intent"]["expected_cost"], "either")

    def test_uncapped_2050_step_differs_only_by_the_cap(self):
        t = json.loads((ROOT / "data" / "assumptions" / "test-scenarios.json").read_text())["tests"]["C19"]["cases"]
        high, free = t["high"], t["pathway5_2050_uncapped"]
        self.assertEqual(free["pathway"], {"year": 2050, "after": "pathway5_2045_free"})
        self.assertEqual(high["pathway"], {"year": 2050, "after": "pathway5_2045"})
        f45, c45 = t["pathway5_2045_free"], t["pathway5_2045"]
        self.assertEqual(f45["pathway"], c45["pathway"])
        self.assertEqual(f45["traces"], c45["traces"])
        self.assertEqual(f45["model"], {"fossil_share": c45["model"]["fossil_share"]})
        self.assertEqual(high["model"], {"max_new_capacity_mw": {"techs": ["WindOn", "SolLargePV"], "mw": 13600}})
        self.assertNotIn("model", free)
        self.assertEqual(free["changes"], high["changes"])
        self.assertEqual(free["requires"], high["requires"])
        self.assertNotIn("traces", free)

    def test_build_limit_is_five_years_of_large_scale_builds(self):
        # Clean Energy Council annual reports, large-scale wind plus utility-scale solar, MW: 2021 to 2025
        # (2025 from the key findings' split, without rooftop solar)
        built = [1746 + 1209, 1411 + 860, 946 + 1900, 836 + 1300, 1400 + 2000]
        mw = round(5 * sum(built) / len(built), -2)
        self.assertEqual(mw, 13600)
        t = json.loads((ROOT / "data" / "assumptions" / "test-scenarios.json").read_text())["tests"]["C19"]["cases"]
        for k in ("pathway5_2030", "pathway5_2035", "pathway5_2040", "pathway5_2045", "high"):
            self.assertEqual(t[k]["model"]["max_new_capacity_mw"]["mw"], mw, k)
            self.assertIn("13,600 MW", t[k]["note"], k)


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
