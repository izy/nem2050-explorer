"""scripts/compare_trial.py's judging on small made-up run records: a case judged on its NUC answer
alone, a GPU answer against its NUC re-check (total cost within 0.1%; the
46-row allowance rule is gone), the fixed mix thresholds, and scripts/build_site.py's use of both."""
import copy
import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_site as b  # noqa: E402
import compare_trial as ct  # noqa: E402

GEN = {"Hydro": 17000, "Black coal USC": 0, "CCGT": 3000, "OCGT": 500, "Reciprocating gas": 200,
       "Reciprocating hydrogen": 10, "Solar PV": 90000, "Onshore wind": 120000}
TESTS = {"tests": {"C08": {"cases": {
    "2012": {"weather_year": "2012", "intent": {"label": "The weather of 2012", "expected_cost": "either",
                                                "rule": "x", "kinds": ["swapping data"]}},
    "2013": {"changes": ["dearer"], "intent": {"label": "Dearer gas", "expected_cost": "up",
                                               "rule": "x", "kinds": ["cost scaling"]}}}}}}
RECORD = {"items": [{"kind": "data:swapped", "text": "weather year 2011 to 2012", "count": 3}],
          "model": {}, "model_plain": ["1,234 coefficients differ"], "model_commit": "abc", "test_file_blob": "def"}
TRIAL = {"scenario": "Ren70", "pass_test": {"set_by": "test"},
         "nuc": {"run_id": "111", "base_run_id": "222"},
         "assumptions": [{"test": "C08", "name": "Weather", "low": "2012", "high": "2013", "nuc_sample": None}]}


def write_run(d: Path, objective: float, scale: float = 1.0, status: str = "Optimal", worst: float | None = 0.01,
              accepted=None, gap=None, test=None, gpu: bool = False):
    d.mkdir(parents=True, exist_ok=True)
    rows = [("generation", k, "GWh", v * scale) for k, v in GEN.items()]
    rows.append(("generation", "Total", "GWh", sum(GEN.values()) * scale))
    rows += [("capacity", "Solar PV", "GW", 60.0), ("capacity", "Battery storage 4hrs", "GW", 10.0),
             ("annual_cost", "Total", "2026 $m", objective / 1e6 * 0.99), ("average_cost", "Total", "2026 $/MWh", objective / 2.5e8),
             ("emissions", "Total", "MtCO2e", 12.0 * scale)]
    with open(d / "results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["table", "item", "unit", "scenario", "value", "view"])
        for t, i, u, v in rows:
            w.writerow([t, i, u, "Ren70", v, "both"])
    res = {"model_status": status, "objective": objective}
    if worst is not None and not gpu:
        res["hourly_balance"] = {"worst_mw": worst, "within_1mw": worst <= 1.0}
    if accepted is not None:
        res.update(time_limited_accepted=accepted, gap_at_time_limit=gap)
    rec = {"result": res, "model_commit": "c0ffee", "scenario": "Ren70"}
    if test:
        rec["test"] = test
    (d / "run-record.json").write_text(json.dumps(rec))
    if gpu:
        (d / "feasibility.json").write_text(json.dumps({"groups": {"hourly balance": {"worst": worst, "pass": worst <= 1.0}}}))


class Batch(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.nuc, self.records = self.tmp / "nuc", self.tmp / "records"
        for case in ("2012", "2013"):
            (self.records / f"Ren70-C08-{case}").mkdir(parents=True)
            rec = copy.deepcopy(RECORD)
            if case == "2013":
                rec["items"] = [{"kind": "cost:dearer", "text": "gas price × 1.5", "count": 4}]
            (self.records / f"Ren70-C08-{case}" / "record.json").write_text(json.dumps(rec))
        write_run(self.nuc / "Ren70", 32.4e9)

    def case(self, case, **kw):
        test = {"weather_year": case} if case == "2012" else {"changes": ["dearer"]}
        write_run(self.nuc / f"Ren70-C08-{case}", test=test, **kw)

    def judge(self, trial=None, gpu=None):
        trial = copy.deepcopy(trial or TRIAL)
        trial["_name"] = "batch-test.json"
        return ct.judge(trial, gpu, self.nuc, self.nuc / "Ren70", self.records, TESTS["tests"], "blob",
                        ct.fixed_mix_thresholds())

    def cases(self, out):
        return {c["case"]: c for c in out["assumptions"][0]["cases"]}

    # NUC answers alone
    def test_optimal_within_1mw_and_gate_pass_publishes(self):
        self.case("2012", objective=31.5e9, scale=0.98)
        self.case("2013", objective=32.6e9)
        c = self.cases(self.judge())
        self.assertEqual(c["2012"]["answer_from"], "nuc")
        self.assertEqual(c["2012"]["publish"], "yes")
        self.assertAlmostEqual(c["2012"]["change_vs_base"]["total_cost_pct"], (31.5 / 32.4 - 1) * 100, places=3)
        self.assertEqual(c["2013"]["publish"], "yes")
        self.assertTrue(c["2012"]["nuc_check"]["answer_is_nuc"])
        self.assertEqual(c["2012"]["trace"]["nuc_run"], "111")

    def test_against_the_expected_direction_is_held(self):
        self.case("2013", objective=31.0e9)  # expected up, fell 4%
        c = self.cases(self.judge())["2013"]
        self.assertEqual((c["gate"], c["publish"]), ("held", "held"))
        self.assertEqual(len(c["held_reason"]), 1, c["held_reason"])
        self.assertIn("where the label expects up", c["held_reason"][0])

    def test_time_limited_counts_only_under_1e4(self):
        self.case("2012", objective=31.5e9, status="Time limit reached", accepted=True, gap=5e-5)
        self.assertEqual(self.cases(self.judge())["2012"]["publish"], "yes")
        self.case("2012", objective=31.5e9, status="Time limit reached", accepted=True, gap=2e-4)
        self.assertTrue(self.cases(self.judge())["2012"]["publish"].startswith("no"))
        self.case("2012", objective=31.5e9, status="Time limit reached", accepted=False, gap=5e-5)
        self.assertTrue(self.cases(self.judge())["2012"]["publish"].startswith("no"))

    def test_1mw_fails_or_missing(self):
        self.case("2012", objective=31.5e9, worst=1.5)
        self.assertIn("1 MW", self.cases(self.judge())["2012"]["publish"])
        self.case("2012", objective=31.5e9, worst=None)
        self.assertIn("1 MW", self.cases(self.judge())["2012"]["publish"])

    def test_base_needs_1mw_or_stated_evidence(self):
        write_run(self.nuc / "Ren70", 32.4e9, worst=None)
        self.case("2012", objective=31.5e9)
        self.assertEqual(self.cases(self.judge())["2012"]["publish"], "no: the NUC base fails its checks")
        trial = copy.deepcopy(TRIAL)
        trial["nuc"]["base_check"] = {"evidence": "agreed with a GPU base that passed 1 MW"}
        out = self.judge(trial)
        self.assertEqual(self.cases(out)["2012"]["publish"], "yes")
        self.assertEqual(out["base"]["nuc_checks"]["one_mw_basis"], "agreed with a GPU base that passed 1 MW")

    def test_mix_thresholds_are_the_trials(self):
        self.case("2012", objective=31.5e9)
        out = self.judge()
        self.assertEqual(out["mix_thresholds"], json.loads((ROOT / "config/mix-thresholds.json").read_text())["thresholds_pp"])
        self.assertEqual(out["mix_thresholds"], json.loads((ROOT / "data/results/trial-1/results.json").read_text())["mix_thresholds"])

    # GPU answers against the NUC
    def gpu_batch(self, nuc_obj):
        gpu = self.tmp / "gpu"
        write_run(gpu / "base", 32.4e9, worst=0.5, gpu=True)
        write_run(gpu / "C08-2012", 31.5e9, scale=0.98, worst=0.6, gpu=True, test={"weather_year": "2012"})
        # The NUC re-check: same total cost, but a reported row (Solar PV capacity) far apart. The 46-row
        # allowance rule is superseded, so only total cost decides.
        self.case("2012", objective=nuc_obj, scale=0.98)
        with open(self.nuc / "Ren70-C08-2012" / "results.csv") as f:
            text = f.read().replace("capacity,Solar PV,GW,Ren70,60.0", "capacity,Solar PV,GW,Ren70,75.0")
        (self.nuc / "Ren70-C08-2012" / "results.csv").write_text(text)
        trial = copy.deepcopy(TRIAL)
        trial["assumptions"][0].update(high=None, nuc_sample="2012")
        return self.cases(self.judge(trial, gpu))["2012"]

    def test_gpu_agrees_on_total_cost_whatever_the_rows(self):
        c = self.gpu_batch(31.5e9 * 1.0004)
        self.assertEqual(c["answer_from"], "gpu")
        self.assertTrue(c["nuc_check"]["agreement"]["agrees"])
        self.assertNotIn("rows_outside_allowance", c["nuc_check"]["agreement"])
        self.assertEqual(c["publish"], "yes")

    def test_gpu_disagrees_beyond_0_1pct(self):
        c = self.gpu_batch(31.5e9 * 1.002)
        self.assertFalse(c["nuc_check"]["agreement"]["agrees"])
        self.assertEqual(c["publish"], "no: the NUC re-check disagrees")


class CompareWith(unittest.TestCase):
    """A case whose test file names "compare_with" (C14: the final Step Change) is also measured from
    that case; its change against the base is unchanged."""

    def test_measured_from_the_named_case(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        nuc, records = tmp / "nuc", tmp / "records"
        write_run(nuc / "Ren70", 32.4e9)
        tests = copy.deepcopy(TESTS["tests"])
        tests["C08"]["cases"]["2013"] = dict(tests["C08"]["cases"]["2012"], compare_with="2012")
        tests["C08"]["cases"]["2013"]["intent"] = dict(tests["C08"]["cases"]["2012"]["intent"])
        for case, obj in (("2012", 31.0e9), ("2013", 31.62e9)):
            (records / f"Ren70-C08-{case}").mkdir(parents=True)
            (records / f"Ren70-C08-{case}" / "record.json").write_text(json.dumps(RECORD))
            write_run(nuc / f"Ren70-C08-{case}", obj, test={"weather_year": "2012"})
        trial = copy.deepcopy(TRIAL)
        trial["_name"] = "t.json"
        out = ct.judge(trial, None, nuc, nuc / "Ren70", records, tests, "blob", ct.fixed_mix_thresholds())
        c = {x["case"]: x for x in out["assumptions"][0]["cases"]}
        self.assertNotIn("change_vs_compare_with", c["2012"])
        m = c["2013"]["change_vs_compare_with"]
        self.assertEqual(m["case"], "2012")
        self.assertAlmostEqual(m["total_cost_pct"], (31.62 / 31.0 - 1) * 100, places=3)
        self.assertAlmostEqual(c["2013"]["change_vs_base"]["total_cost_pct"], (31.62 / 32.4 - 1) * 100, places=3)
        self.assertIn("2013 against C08 2012: total cost +620 $m a year (+2.00%)", ct.summary_md(out))


class Site(unittest.TestCase):
    """build_site.py shows a NUC answer only with a builders match, and measures it from the NUC base."""

    def results(self, builders):
        tmp = Path(tempfile.mkdtemp(dir=ROOT / "data/results"))
        self.addCleanup(shutil.rmtree, tmp)
        nuc = tmp / "nuc"
        write_run(nuc / "Ren70", 32.4e9)
        write_run(nuc / "Ren70-C08-2012", 31.5e9, scale=0.98, test={"weather_year": "2012"})
        (tmp / "records" / "Ren70-C08-2012").mkdir(parents=True)
        (tmp / "records" / "Ren70-C08-2012" / "record.json").write_text(json.dumps(RECORD))
        trial = copy.deepcopy(TRIAL)
        trial["assumptions"][0]["high"] = None
        trial["_name"] = "t.json"
        if builders is not None:
            trial["builders"] = {"run": "1", "matched": builders}
        out = ct.judge(trial, None, nuc, nuc / "Ren70", tmp / "records", TESTS["tests"], "blob", ct.fixed_mix_thresholds())
        (tmp / "results.json").write_text(json.dumps(out))
        return tmp / "results.json"

    def show(self, path):
        names = ["Coal", "Gas", "Hydrogen", "Nuclear", "Hydro", "Wind", "Solar"]
        return b.trial_case(path, "C08", "2012", {"average_cost": 127.4}, names)

    def test_nuc_answer_published_with_a_builders_match(self):
        out = self.show(self.results(["C08:2012"]))
        self.assertEqual(out["record"]["answer"], "nuc")
        self.assertAlmostEqual(out["annual_change_pct"], (31.5 / 32.4 - 1) * 100, places=2)
        self.assertEqual(out["trace"]["test_id"], "C08/2012")

    def test_nuc_answer_refused_without_one(self):
        with self.assertRaisesRegex(b.NotPublishable, "builders"):
            self.show(self.results(None))
        with self.assertRaisesRegex(b.NotPublishable, "builders"):
            self.show(self.results(["C08:2013"]))


class OnTop(unittest.TestCase):
    """A nuclear case shown on top of the first plants being built (C01 csiro),
    only where it forces the same plants at the same first-of-a-kind costs."""

    def results(self, forced_case: str, extra_items=()):
        tmp = Path(tempfile.mkdtemp(dir=ROOT / "data/results"))
        self.addCleanup(shutil.rmtree, tmp)
        nuc = tmp / "nuc"
        write_run(nuc / "Ren70", 32.4e9)
        write_run(nuc / "Ren70-C08-2012", 36.1e9, scale=1.0, test={"weather_year": "2012"})   # the reference
        write_run(nuc / "Ren70-C08-2013", 36.0e9, scale=1.0, test={"changes": ["dearer"]})    # on top of it
        for case, forced in (("2012", "3 plants forced to build (2,600 MW)"), ("2013", forced_case)):
            (tmp / "records" / f"Ren70-C08-{case}").mkdir(parents=True)
            rec = copy.deepcopy(RECORD)
            rec["items"] = [{"kind": "build:forced", "text": forced, "count": 3}]
            if case == "2013":
                rec["items"] += [dict(i) for i in extra_items]
            (tmp / "records" / f"Ren70-C08-{case}" / "record.json").write_text(json.dumps(rec))
        tests = copy.deepcopy(TESTS["tests"])
        for k in ("2012", "2013"):
            tests["C08"]["cases"][k]["intent"].update(expected_cost="either", kinds=["forcing a build"])
        if extra_items:
            tests["C08"]["cases"]["2013"]["intent"]["kinds"].append("cost scaling")
        trial = copy.deepcopy(TRIAL)
        trial["_name"] = "t.json"
        trial["builders"] = {"run": "1", "matched": ["C08:2012", "C08:2013"]}
        out = ct.judge(trial, None, nuc, nuc / "Ren70", tmp / "records", tests, "blob", ct.fixed_mix_thresholds())
        (tmp / "results.json").write_text(json.dumps(out))
        return tmp / "results.json"

    def shown(self, path):
        names = ["Coal", "Gas", "Hydrogen", "Nuclear", "Hydro", "Wind", "Solar"]
        base = {"average_cost": 127.4}
        ref = b.trial_case(path, "C08", "2012", base, names)
        item = b.trial_case(path, "C08", "2013", base, names)
        return ref, b.on_top(item, path, "C08", "2013", {"path": path, "test": "C08", "case": "2012", "item": ref},
                             "building the first plants", base, names)

    def test_measured_from_the_reference_as_a_share_of_the_base(self):
        ref, c = self.shown(self.results("3 plants forced to build (2,600 MW)"))
        self.assertGreater(ref["change_pct"], 10)
        # average cost is objective / 2.5e8 in write_run: (36.0 - 36.1) / 32.4 of the base
        self.assertAlmostEqual(c["change_pct"], (36.0 - 36.1) / 32.4 * 100, places=2)
        self.assertAlmostEqual(c["effect_per_mwh"], 127.4 * c["change_pct"] / 100, places=2)
        self.assertEqual(c["on_top_of"]["test_id"], "C08/2012")
        self.assertEqual(c["on_top_of"]["change_pct"], ref["change_pct"])
        self.assertEqual(c["mix_moves"], [])  # same mix as the reference

    SCALED = "3 plants forced to build (2,600 MW); their first-of-a-kind cost × 2.5 of the data's"

    def test_refused_where_the_first_plants_cost_more_with_no_build_cost_change(self):
        with self.assertRaisesRegex(ValueError, "more than its own change"):
            self.shown(self.results(self.SCALED))

    def test_accepted_where_the_first_plants_scale_with_the_cases_own_build_cost(self):
        """C02: every nuclear plant, the first ones included, at the case's build cost."""
        _, c = self.shown(self.results(self.SCALED, [{"kind": "cost:dearer", "text": "capital cost of large-scale nuclear × 2.5", "count": 1}]))
        self.assertEqual(c["on_top_of"]["test_id"], "C08/2012")

    def test_refused_where_the_scaling_is_not_the_build_cost_change(self):
        with self.assertRaisesRegex(ValueError, "not the case's own build-cost change"):
            self.shown(self.results(self.SCALED, [{"kind": "cost:dearer", "text": "capital cost of large-scale nuclear × 1.5", "count": 1}]))
        with self.assertRaisesRegex(ValueError, "not the case's own build-cost change"):
            self.shown(self.results(self.SCALED, [{"kind": "cost:dearer", "text": "annual capital charge of large-scale nuclear × 2.5", "count": 1}]))

    def test_refused_where_the_plants_or_places_differ(self):
        with self.assertRaisesRegex(ValueError, "more than its own change"):
            self.shown(self.results("3 plants forced to build (2,600 MW in CNSW, CSA, NQ)"))
        with self.assertRaisesRegex(ValueError, "more than its own change"):
            self.shown(self.results("3 plants forced to build (2,600 MW in CNSW, CSA, NQ); their first-of-a-kind cost × 2.5 of the data's",
                                    [{"kind": "cost:dearer", "text": "capital cost of large-scale nuclear × 2.5", "count": 1}]))


class OnTopDemand(OnTop):
    """C14: low and high measured from step_final, all three swapping only the demand."""

    def results(self, forced_case: str = "", extra_items=()):
        tmp = Path(tempfile.mkdtemp(dir=ROOT / "data/results"))
        self.addCleanup(shutil.rmtree, tmp)
        nuc = tmp / "nuc"
        write_run(nuc / "Ren70", 32.4e9)
        write_run(nuc / "Ren70-C08-2012", 32.0e9, test={"weather_year": "2012"})   # the reference (step_final)
        write_run(nuc / "Ren70-C08-2013", 30.0e9, scale=0.87, test={"changes": ["dearer"]})  # low, on top of it
        texts = {"2012": "demand from AEMO's 2026 ISP Step Change forecast (final traces, POE50, 2049-50, 252.0 TWh) in place of CSIRO's",
                 "2013": "demand from AEMO's 2026 ISP Slower Growth forecast (final traces, POE50, 2049-50, 219.2 TWh) in place of CSIRO's"}
        for case in ("2012", "2013"):
            (tmp / "records" / f"Ren70-C08-{case}").mkdir(parents=True)
            rec = copy.deepcopy(RECORD)
            rec["items"] = [{"kind": "data:swapped", "text": texts[case], "count": 1}] + [dict(i) for i in extra_items if case == "2013"]
            (tmp / "records" / f"Ren70-C08-{case}" / "record.json").write_text(json.dumps(rec))
        tests = copy.deepcopy(TESTS["tests"])
        for k in ("2012", "2013"):
            tests["C08"]["cases"][k]["intent"].update(expected_cost="either", kinds=["swapping data"])
        if extra_items:
            tests["C08"]["cases"]["2013"]["intent"]["kinds"].append("cost scaling")
        trial = copy.deepcopy(TRIAL)
        trial["_name"] = "t.json"
        trial["builders"] = {"run": "1", "matched": ["C08:2012", "C08:2013"]}
        out = ct.judge(trial, None, nuc, nuc / "Ren70", tmp / "records", tests, "blob", ct.fixed_mix_thresholds())
        (tmp / "results.json").write_text(json.dumps(out))
        return tmp / "results.json"

    def test_measured_from_the_reference_as_a_share_of_the_base(self):
        ref, c = self.shown(self.results())
        # annual cost in write_run is 0.99 of the objective: (30.0 - 32.0) / 32.4 of the base
        self.assertAlmostEqual(c["annual_change_pct"], (30.0 - 32.0) / 32.4 * 100, places=2)
        self.assertEqual(c["on_top_of"]["test_id"], "C08/2012")
        self.assertEqual(c["on_top_of"]["kind"], "demand")
        # against the reference itself: average cost is objective / 2.5e8 in write_run
        self.assertAlmostEqual(c["change_pct_vs_reference"], (30.0 - 32.0) / 32.0 * 100, places=2)

    def test_refused_where_the_case_changes_more_than_the_demand(self):
        with self.assertRaisesRegex(ValueError, "more than its own change"):
            self.shown(self.results(extra_items=[{"kind": "cost:dearer", "text": "gas price × 1.5", "count": 4}]))

    # the forced-build tests of OnTop do not apply here
    test_refused_where_the_first_plants_cost_more_with_no_build_cost_change = None
    test_accepted_where_the_first_plants_scale_with_the_cases_own_build_cost = None
    test_refused_where_the_scaling_is_not_the_build_cost_change = None
    test_refused_where_the_plants_or_places_differ = None


class FinalCheck(unittest.TestCase):
    """A NUC answer HiGHS marked Unknown only because its final check after postsolve was just over its
    allowance counts when the run accepted it, the violation is under twice the allowance and HiPO's
    last gap is under 1e-4; any other Unknown doesn't."""

    def status(self, **res):
        d = Path(tempfile.mkdtemp())
        (d / "run-record.json").write_text(json.dumps({"result": dict({"model_status": "Unknown"}, **res)}))
        return ct.nuc_status(d)

    def test_counts_only_just_over(self):
        fc = {"violation": 100.3, "allowance": 100.0, "hipo_gap": 2.02e-5, "before_postsolve": 98.9}
        st = self.status(final_check_accepted=True, final_check=fc, accepted_as="accepted: final check just over: ...")
        self.assertTrue(st["counts"])
        self.assertTrue(st["final_check_accepted"])
        self.assertFalse(self.status(final_check_accepted=True, final_check=dict(fc, violation=250.0))["counts"])
        self.assertFalse(self.status(final_check_accepted=True, final_check=dict(fc, hipo_gap=2e-4))["counts"])
        self.assertFalse(self.status(final_check_accepted=False, final_check=fc)["counts"])
        self.assertFalse(self.status()["counts"])


if __name__ == "__main__":
    unittest.main()


class OwnDirection(unittest.TestCase):
    """An on-top card's "Expected" line: the direction of the items the case has and its reference lacks."""

    def rec(self, *items):
        return {"change_record": {"items": [{"kind": k, "text": t} for k, t in items]}}

    def test_directions(self):
        import build_site as bs
        ref = self.rec(("option:added", "nuclear allowed"), ("build:forced", "first plants forced"))
        fee = self.rec(("option:added", "nuclear allowed"), ("build:forced", "first plants forced"),
                       ("cost:dearer", "running cost + 1.56"))
        self.assertEqual(bs.own_direction(fee, ref), "up")
        relaxed = self.rec(("option:added", "nuclear allowed"), ("build:forced", "first plants forced"),
                           ("limit:relaxed", "cap 0.9 -> 0.93"))
        self.assertEqual(bs.own_direction(relaxed, ref), "down")
        both = self.rec(("option:added", "nuclear allowed"), ("build:forced", "first plants forced x 0.5"),
                        ("cost:cheaper", "capital x 0.5"))
        self.assertEqual(bs.own_direction(both, ref), "either")
        self.assertEqual(bs.own_direction(ref, ref), "either")


class CarriedCharges(unittest.TestCase):
    """A pathway step's total adds the carried charges to the solve's objective."""

    def test_objective_adds_carried_charges(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "run-record.json").write_text(json.dumps({"result": {"objective": 12.0e9},
                                                           "test": {"pathway_log": {"carried_cost_dollars": 16.0e9}}}))
            self.assertEqual(ct.objective(d), 28.0e9)
            (d / "run-record.json").write_text(json.dumps({"result": {"objective": 32.0e9}, "test": {"case": "low"}}))
            self.assertEqual(ct.objective(d), 32.0e9)
