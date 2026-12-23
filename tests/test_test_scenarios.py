"""Checks on the both-ways test cases (data/assumptions/test-scenarios.json, models/pyomo/overrides.py).

The checks against DataUpLoad2050.gdx run only when NEM_SEM_GDX names the file and gdxdump is
available (scripts/build_gdx.sh); otherwise they are skipped.

Run with: python3 -m unittest discover -s tests
"""
import csv
import os
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
import overrides as ov  # noqa: E402

RANGES = ROOT / "data" / "assumptions" / "test-ranges.csv"


def have_gdx() -> bool:
    gdx = os.environ.get("NEM_SEM_GDX")
    return bool(gdx and Path(gdx).exists() and (os.environ.get("NEM_GDXDUMP") or shutil.which("gdxdump")))


def traces_built(case) -> bool:
    import traces
    step, method = traces.check_spec(case["traces"])
    return (traces.default_dir() / traces.file_name(str(case.get("weather_year") or "2011"), step, method)).exists()



def demand_built(case) -> bool:
    import demand
    return (demand.default_dir() / demand.file_name(case["demand"], str(case.get("weather_year") or "2011"))).exists()


class Definitions(unittest.TestCase):
    def setUp(self):
        self.tests = ov.load()

    def test_every_range_has_cases(self):
        with open(RANGES, newline="") as f:
            ids = [r["id"] for r in csv.DictReader(f)]
        self.assertEqual(sorted(self.tests["tests"]), ids)

    def test_cases_are_well_formed(self):
        ready = 0
        for tid, t in self.tests["tests"].items():
            self.assertTrue(t["assumption"])
            for name, c in t["cases"].items():
                self.assertTrue(c["label"], f"{tid} {name}")
                self.assertIsInstance(c["requires"], list)
                if ov.run_ready(c):
                    ready += 1
                    self.assertTrue(c["changes"] or c.get("weather_year") or c.get("weather_years") or c.get("model") or c.get("traces") or c.get("regions") or c.get("demand") or c.get("pathway"),
                                    f"{tid} {name} changes nothing")
                if c.get("demand"):
                    import demand
                    demand.check_spec(c["demand"])
                if c.get("compare_with"):
                    self.assertIn(c["compare_with"], t["cases"], f"{tid} {name}: compare_with names no case")
                    self.assertTrue(ov.run_ready(t["cases"][c["compare_with"]]), f"{tid} {name}: compare_with is not run-ready")
                for ch in c["changes"]:
                    kinds = [k for k in ov.CHANGE_KINDS if k in ch]
                    self.assertTrue(len(kinds) == 1 or "scalar" in ch or "rate_by_tech" in ch, f"{tid} {name}: {ch}")
        self.assertGreaterEqual(ready, 50)

    def test_both_directions_where_ready(self):
        # A test with any run-ready case has a run-ready low or high case.
        for tid, t in self.tests["tests"].items():
            if any(ov.run_ready(c) for c in t["cases"].values()) and tid not in ("C08", "C19"):  # C08: years; C19: low is the snapshot itself
                self.assertTrue(any(ov.run_ready(t["cases"].get(k, {"requires": [1]})) for k in ("low", "high")), tid)

    def test_unknown_case_refused(self):
        with self.assertRaises(ov.CaseError):
            ov.get_case(self.tests, "C05", "middle")


class Apply(unittest.TestCase):
    raw = {"FuelPrice": {"CCGTgas": 13.39, "USCBlack": 3.69},
           "FuelAllowed_int": {("NucLarge", "CNSW"): 1.0, ("CCGTgas", "CNSW"): 1.0},
           "FOAKProjCap": {("NucLarge", "CNSW"): 1000.0}}
    sv = {"DiscountRate": 0.07, "TxEconomicLife_Yrs": 50.0, "TxConstructPeriod_Yrs": 2.0, "TxCapCostConversion": 0.0}

    def pd(self):
        return {"FuelPrice": {"CCGTgas": 13.39, "USCBlack": 4.4},
                "FuelAllowed_int": {("NucLarge", "CNSW"): 0.0, ("CCGTgas", "CNSW"): 1.0},
                "ElecConvCapExisting": {}, "ElecConvEconomicLife_Yrs": {"CCGTgas": 25.0},
                "ElecConvConstructPeriod_Yrs": {"CCGTgas": 2.0}, "ElecConvCapCostConversion": {"CCGTgas": 0.1},
                "ElecStoEconomicLife_Yrs": {"BattStor02": 20.0}, "ElecStoConstructPeriod_Yrs": {"BattStor02": 1.0},
                "ElecStoCapCostConversion": {"BattStor02": 0.1}}

    def test_annuity_matches_sem(self):
        # TxCapCostConversion in DataUpLoad2050.gdx: 7%, 50 years, 2 years to build.
        self.assertAlmostEqual(ov.annuity(0.07, 50, 2), 0.0829592817378968, places=14)

    def test_value_scale_restore(self):
        pd_ = self.pd()
        case = {"changes": [{"param": "FuelPrice", "index": "CCGTgas", "value": 9.0},
                            {"param": "FuelPrice", "index": "USCBlack", "scale": 0.5},
                            {"param": "FuelAllowed_int", "index": {"first": "NucLarge"}, "restore": True},
                            {"param": "ElecConvCapExisting", "index": {"first": ["NucLarge"]}, "restore_from": "FOAKProjCap"}]}
        out, log = ov.apply(case, pd_, self.raw, self.sv)
        self.assertEqual(out["FuelPrice"], {"CCGTgas": 9.0, "USCBlack": 2.2})
        self.assertEqual(out["FuelAllowed_int"][("NucLarge", "CNSW")], 1.0)
        self.assertEqual(out["ElecConvCapExisting"], {("NucLarge", "CNSW"): 1000.0})
        self.assertEqual(pd_["FuelPrice"]["CCGTgas"], 13.39)  # the input is not changed
        self.assertEqual([e["values_set"] for e in log], [1, 1, 1, 1])

    def test_missing_key_refused(self):
        with self.assertRaises(ov.CaseError):
            ov.apply({"changes": [{"param": "FuelPrice", "index": "CCGTGas", "value": 9.0}]}, self.pd(), self.raw, self.sv)
        with self.assertRaises(ov.CaseError):
            ov.apply({"changes": [{"param": "FuelPrice", "index": "*", "value": 1, "scale": 2}]}, self.pd(), self.raw, self.sv)

    def test_discount_rate_recomputes_annuities(self):
        case = {"changes": [{"scalar": "DiscountRate", "value": 0.03}]}
        sv = ov.apply_scalars(case, self.sv)
        self.assertAlmostEqual(sv["TxCapCostConversion"], ov.annuity(0.03, 50, 2))
        out, _ = ov.apply(case, self.pd(), self.raw, sv)
        self.assertAlmostEqual(out["ElecConvCapCostConversion"]["CCGTgas"], ov.annuity(0.03, 25, 2))
        self.assertAlmostEqual(out["ElecStoCapCostConversion"]["BattStor02"], ov.annuity(0.03, 20, 1))

    def test_rate_by_technology(self):
        case = {"changes": [{"rate_by_tech": {"CCGTgas": 0.105}, "default": 0.07}]}
        out, _ = ov.apply(case, self.pd(), self.raw, self.sv)
        self.assertAlmostEqual(out["ElecConvCapCostConversion"]["CCGTgas"], ov.annuity(0.105, 25, 2))
        self.assertAlmostEqual(out["ElecStoCapCostConversion"]["BattStor02"], ov.annuity(0.07, 20, 1))


@unittest.skipUnless(have_gdx(), "needs NEM_SEM_GDX and gdxdump")
class AgainstData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import inputs
        cls.sv, cls.raw, _ = inputs.load_gdx(os.environ["NEM_SEM_GDX"])

    def test_annuities_reproduce_the_data_at_7_percent(self):
        out, _ = ov.apply({"changes": [{"rate_by_tech": {}, "default": 0.07}]}, dict(self.raw), self.raw, self.sv)
        for name in ("ElecConvCapCostConversion", "ElecStoCapCostConversion"):
            for k, v in self.raw[name].items():
                self.assertAlmostEqual(out[name][k], v, places=12, msg=f"{name} {k}")

    def test_every_ready_case_sets_values(self):
        import SEModel2050GenCost_pyomo as sem
        tests = ov.load()
        for tid, t in tests["tests"].items():
            for name in t["cases"]:
                c = ov.get_case(tests, tid, name)
                if not ov.run_ready(c) or (c.get("traces") and not traces_built(c)) or (c.get("demand") and not demand_built(c)):
                    continue
                sv = ov.apply_scalars(c, self.sv)
                sem.scenario_param_data(self.raw, "Ren70", case=c, sv=sv)
                for e in c["log"]:
                    if "values_set" in e:
                        self.assertGreater(e["values_set"], 0, f"{tid} {name}: {e}")

    def test_linopy_model_options(self):
        # The production builder: with no case, no option rows; each option adds or removes what it says.
        sys.path.insert(0, str(ROOT / "models" / "linopy"))
        import sem_linopy
        tests = ov.load()
        base, _ = sem_linopy.build(self.sv, self.raw, "Ren70")
        expect = {("C18", "unserved_energy"): (65700, 5), ("C13", "supply_cap"): (0, 1),
                  ("C17", "phes159"): (0, -1), ("C20", "high"): (0, -2), ("C20", "intensity"): (0, -1),
                  ("C10", "low"): (0, -36 * 4380)}
        for (tid, name), (dv, dc) in expect.items():
            c = ov.get_case(tests, tid, name)
            m, _ = sem_linopy.build(ov.apply_scalars(c, self.sv), self.raw, "Ren70", case=c)
            self.assertEqual((m.nvars - base.nvars, m.ncons - base.ncons), (dv, dc), f"{tid} {name}")
            self.assertTrue(c["model_log"])

    def test_unknown_model_option_refused(self):
        import extensions
        with self.assertRaises(ValueError):
            extensions.apply(None, {"carbon_tax": 10})

    def test_csiro_values_kept_where_cases_restate_them(self):
        tests = ov.load()
        c12 = tests["tests"]["C12"]["cases"]
        for ch in c12["low"]["changes"] + c12["high"]["changes"]:
            table = self.raw[ch["param"]]
            self.assertIn(ch["index"], table)


if __name__ == "__main__":
    unittest.main()


class CombinedRealWorld(unittest.TestCase):
    """The combined real-world case (every measured assumption set to what has actually happened, all
    at once, no nuclear) is rebuilt here from its parts and the reality check."""

    def setUp(self):
        import json
        self.tests = ov.load()["tests"]
        self.rc = json.loads((ROOT / "data" / "assumptions" / "reality-check.json").read_text())
        self.items = {it["key"]: it for a in self.rc["assumptions"] for it in a.get("in_2026_money", [])}
        self.cases = {y: self.tests["C11"]["cases"][f"real_world_{y}"] for y in ("2015", "2019", "2011")}
        self.case = self.cases["2011"]

    def test_it_covers_every_measured_difference(self):
        import json
        differs = sorted(a["id"] for a in self.rc["assumptions"]
                         if a["verdict"] in ("looks_lower", "looks_higher") and a["size"]["basis"] != "not_measured")
        # If a verdict changes, this list changes and the case must be looked at again. C06 (time steps) stays at
        # CSIRO's 2-hour steps in the combined case: the grid's 5-minute steps can't be solved here, and the combined
        # answer's text says so and gives the hourly result on its own.
        self.assertEqual(differs, ["C04", "C05", "C06", "C10", "C11", "C13", "C16", "C19"]
                         if any(a["id"] == "C10" and a["size"]["basis"] != "not_measured" for a in self.rc["assumptions"])
                         else ["C04", "C05", "C06", "C11", "C13", "C16", "C19"])
        what = json.loads((ROOT / "data" / "site" / "content.json").read_text())["site"]["what_matters"]["combined"]["what"]
        self.assertIn("2-hour time steps", what)
        self.assertIn("hourly steps on their own add 0.5%", what)
        for y, c in self.cases.items():
            self.assertTrue(ov.run_ready(c), y)
            self.assertEqual(c["real_world_combined"], y)

    def test_weather_years(self):
        # The median year (2015) for the main figure, the cheapest (2019) and CSIRO's 2011 for the range.
        import json
        site = json.loads((ROOT / "site" / "data" / "site.json").read_text())
        c08 = [a for a in site["assumptions"] if a["id"] == "C08"][0]
        years = {c["case"]: c["change_pct"] for c in c08["cases"] if c["case"].isdigit()}
        years["2011"] = 0.0
        order = sorted(years, key=years.get)
        self.assertEqual((order[0], order[-1]), ("2019", "2011"))           # cheapest and dearest on record
        others = [y for y in order if y != "2011"]
        self.assertIn("2015", others[len(others) // 2 - 1:len(others) // 2 + 1])  # a middle year of the other 14
        for y, c in self.cases.items():
            self.assertEqual(c.get("weather_year", "2011"), y)
            rest = {k: v for k, v in c.items() if k not in ("weather_year", "label", "intent", "note", "real_world_combined")}
            self.assertEqual(rest, {k: v for k, v in self.case.items() if k not in ("label", "intent", "note", "real_world_combined")}, y)

    def test_it_is_its_parts_together(self):
        c, t = self.case, self.tests
        zone = round(self.items["cwo_like_for_like"]["aud_2026"] / 574, 3)
        link = round(self.items["vni_west"]["aud_2026"] / 6.95e9, 4)
        self.assertEqual((zone, link), (2.126, 1.1867))
        want = (t["C11"]["cases"]["rez_record_2026"]["changes"] + t["C05"]["cases"]["tx_4"]["changes"]
                + t["C04"]["cases"]["by_record"]["changes"]
                + [{"param": "ElecStoCapCost", "index": "HydPump24", "scale": round(self.items["borumba"]["aud_2026"] / 196, 3)},
                   {"param": "ElecStoCapCost", "index": "HydPump10", "scale": round(self.items["kidston"]["aud_2026"] / 3280, 3)}]
                + t["C10"]["cases"]["network_record"]["changes"])
        self.assertEqual(c["changes"], want)
        self.assertEqual(t["C11"]["cases"]["rez_record_2026"]["changes"],
                         [{"param": "TxCapCost", "index": "*", "scale": link}, {"param": "REZTxCost", "index": "*", "scale": zone}])
        self.assertEqual(c["model"], {"max_new_capacity_mw": t["C19"]["cases"]["wind_cap_1_3"]["model"]["max_new_capacity_mw"],
                                      "gas_generation_cap_mwh": t["C13"]["cases"]["supply_cap"]["model"]["gas_generation_cap_mwh"]})
        # No nuclear, and nothing beyond the parts: CSIRO's settings everywhere else.
        self.assertFalse([ch for ch in c["changes"] if ch.get("param") in ("FuelAllowed_int", "FOAKProjCap", "ElecConvCapCost")])
        self.assertFalse(c.get("weather_year") or c.get("weather_years") or c.get("traces"))  # the 2011 run; the others differ only in weather year

    def test_transmission_scalings_compound(self):
        # C11's record and C05's 4% finance are two scalings of the same costs: applied in order, they multiply.
        part = {"changes": [ch for ch in self.case["changes"] if ch["param"] in ("TxCapCost", "REZTxCost")]}
        pd_ = {"TxCapCost": {("CNSW", "NNSW"): 100.0}, "REZTxCost": {"N1": 10.0}}
        out, _ = ov.apply(part, pd_, {}, {"DiscountRate": 0.07})
        self.assertAlmostEqual(out["REZTxCost"]["N1"], 10.0 * 2.126 * 0.606909, places=9)
        self.assertAlmostEqual(out["TxCapCost"][("CNSW", "NNSW")], 100.0 * 1.1867 * 0.606909, places=9)

    def test_backing_runs_match_the_record(self):
        # The two runs the reality page cites for C02's and C11's record ends are set from the record figures.
        c02 = {ch["param"]: ch for ch in self.tests["C02"]["cases"]["cost_9060"]["changes"] if ch["param"] == "ElecConvCapCost"}
        uae = self.items["barakah_overnight"]["aud_2026"] * 1000
        self.assertAlmostEqual(c02["ElecConvCapCost"]["value"], uae, delta=1.0)
        sizes = {a["id"]: a["size"] for a in self.rc["assumptions"]}
        self.assertIn("C02/cost_9060", sizes["C02"]["cases"])
        self.assertIn("C11/rez_record_2026", sizes["C11"]["cases"])


class FirstNuclearPlants(unittest.TestCase):
    """What the first nuclear plants cost in each published case is what its label says: the stated cost (or
    the technology's own) with the stated premium, plus that plant's connection."""

    CONNECT = {("NucLarge", "CNSW"): 101502.277858, ("NucLarge", "SEV"): 77761.012886, ("NucSMR", "CSA"): 120316.53631}
    SMALL = 11954000.0

    def costs(self, case):
        c = ov.load()["tests"][case.split(":")[0]]["cases"][case.split(":")[1]]
        return {tuple(ch["index"]["keys"][0]): ch["value"] for ch in c["changes"] if ch.get("param") == "FOAKProjCapCost"}, c

    def test_a_c02_case_costs_what_its_label_says(self):
        for name, x in {"low": 6700, "cost_9060": 9060, "high": 24000, "cost_31000": 31000,
                        "low_start_2040": 6700, "low_start_frontier": 6700, "low_waste_us": 6700, "low_waste_sweden": 6700}.items():
            got, c = self.costs(f"C02:{name}")
            self.assertIn(f"{x:,} $/kW", c["intent"]["label"], name)
            for k, connect in self.CONNECT.items():
                own = self.SMALL if k[0] == "NucSMR" else x * 1000.0
                self.assertAlmostEqual(got[k] - connect, own, delta=400.0, msg=f"{name} {k}")  # 9,060 stands for 9,060.37

    def test_c01_premiums(self):
        for name, prem in {"low": (0.0, 0.0, 0.0), "high": (1.6, 0.8, 1.2267)}.items():
            got, _ = self.costs(f"C01:{name}")
            for (k, connect), p in zip(self.CONNECT.items(), prem):
                own = self.SMALL if k[0] == "NucSMR" else 9606000.0
                self.assertAlmostEqual((got[k] - connect) / own - 1, p, places=4, msg=f"{name} {k}")


class NuclearStartDate(unittest.TestCase):
    """No nuclear before about 2040, both ways, on C02 low: the case's own changes plus a limit on new nuclear
    beyond CSIRO's first plants (2.6 GW: 1,000 MW large-scale in CNSW and in SEV, 600 MW SMR in CSA)."""

    FIRST = 2600.0

    def test_cases_are_c02_low_with_a_cap(self):
        t = ov.load()["tests"]["C02"]["cases"]
        low = t["low"]
        caps = {"low_start_2040": 0.0, "low_start_frontier": 13300.0 - self.FIRST}  # GenCost 2040; Frontier Economics 13.3 GW by 2049
        for name, mw in caps.items():
            c = t[name]
            self.assertTrue(ov.run_ready(c), name)
            self.assertEqual(c["changes"], low["changes"], name)
            self.assertEqual(c["model"], dict(low.get("model") or {}, max_new_capacity_mw={"techs": ["NucLarge", "NucSMR"], "mw": mw}), name)
            # Against the base (not against C02 low), as the input gate judges: nuclear allowed, the first
            # plants forced, cheaper and a new limit, so either direction.
            self.assertEqual(c["intent"]["expected_cost"], "either", name)
            self.assertEqual(set(c["intent"]["kinds"]), set(low["intent"]["kinds"]) | {"changing a limit"}, name)
            self.assertIn("changing a limit", c["intent"]["kinds"], name)
            self.assertIn("CSIRO's setting: no limit", c["note"], name)


class NuclearWaste(unittest.TestCase):
    """Nuclear waste and decommissioning, one way: two published fees on nuclear's running cost."""

    def test_fees_and_cases(self):
        us = 1.0 * 1.556  # US$1/MWh (1.0 mill/kWh) at the Reserve Bank's 16 Dec 2026 rate
        se = 125.0 * 125.94 / 123.41 * 1.672 / 11.3685  # 12.5 ore/kWh, CPI Sep 2024 -> Sep 2026, SEK -> EUR -> AUD
        self.assertAlmostEqual(us, 1.556, places=3)
        self.assertAlmostEqual(se, 18.76, places=2)
        T = ov.load()["tests"]
        for test, base in (("C01", "csiro"), ("C02", "low")):
            b = T[test]["cases"][base]
            for key, fee in (("us", us), ("sweden", se)):
                c = T[test]["cases"][f"{base}_waste_{key}"]
                self.assertTrue(ov.run_ready(c))
                self.assertEqual(c["changes"][:-1], b["changes"])
                last = c["changes"][-1]
                self.assertEqual((last["param"], last["index"]), ("ElecConvVariableOM", {"keys": ["NucLarge", "NucSMR"]}))
                self.assertAlmostEqual(last["value"], 5.33 + fee, places=2)
                self.assertEqual(c.get("model"), b.get("model"))
                self.assertIn("can only raise the cost", c["label"])
                self.assertEqual(c["intent"]["expected_cost"], "either")


class SecondKeyIndex(unittest.TestCase):
    """{"first": tech, "second": regions} picks one technology in some regions only (C10's finer cases)."""

    def test_second_narrows_first(self):
        import sys
        sys.path.insert(0, str(ROOT / "models" / "pyomo"))
        import overrides as ov
        table = {("WindOn", "WNV", 1): 0.5, ("WindOn", "MEL", 1): 0.4, ("SolLargePV", "WNV", 1): 0.3}
        self.assertEqual(ov._keys("VREprofile", table, {"first": "WindOn", "second": ["WNV"]}), [("WindOn", "WNV", 1)])
        self.assertEqual(len(ov._keys("VREprofile", table, {"first": "WindOn"})), 2)
        with self.assertRaises(ov.CaseError):
            ov._keys("VREprofile", table, {"first": "WindOn", "second": ["TAS"]})
