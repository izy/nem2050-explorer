"""The change record's wording and kinds (scripts/change_record.py) and the gate on them
(scripts/input_gate.py), on small made-up inputs. Run with: python3 -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "models" / "pyomo")]
import change_record as cr  # noqa: E402
import input_gate as ig  # noqa: E402

BASE = {
    "FuelAllowed_int": {("NucLarge", "CNSW"): 0.0, ("NucLarge", "SEV"): 0.0, ("USCBlack", "CNSW"): 1.0,
                        ("USCBlackCCS", "CNSW"): 0.0},
    "FOAKProjCap": {("NucLarge", "CNSW"): 0.0, ("NucLarge", "SEV"): 0.0},
    "ElecConvCapExisting": {("NucLarge", "CNSW"): 0.0, ("NucLarge", "SEV"): 0.0},
    "FOAKProjCapCost": {("NucLarge", "CNSW"): 100.0, ("NucLarge", "SEV"): 80.0},
    "MaxAvailability": {"USCBlack": 0.64, "CCGTgas": 0.47},
    "FuelPrice": {"USCBlack": 4.4, "USCBlackCCS": 4.0},
}


def items_for(case, change):
    pd1 = {k: dict(v) for k, v in BASE.items()}
    for p, kv in change.items():
        pd1[p].update(kv)
    return cr.describe(case, cr.input_diff(BASE, pd1, {}, {}), pd1)


class Record(unittest.TestCase):
    def test_allowed_and_forced(self):
        it = items_for({}, {"FuelAllowed_int": {("NucLarge", "CNSW"): 1.0, ("NucLarge", "SEV"): 1.0},
                            "FOAKProjCap": {("NucLarge", "CNSW"): 1000.0},
                            "ElecConvCapExisting": {("NucLarge", "CNSW"): 1000.0},
                            "FOAKProjCapCost": {("NucLarge", "CNSW"): 45.0}})
        kinds = {i["kind"]: i["text"] for i in it}
        self.assertIn("large-scale nuclear allowed in 2 places", kinds["option:added"])
        self.assertIn("1 first-of-a-kind large-scale nuclear project forced to build (1,000 MW in CNSW)", kinds["build:forced"])
        self.assertIn("× 0.45", kinds["build:forced"])
        self.assertEqual(ig.kind_names({"items": it}), ["adding an option", "forcing a build"] if it[0]["kind"] == "option:added"
                         else ["forcing a build", "adding an option"])
        self.assertEqual(ig.record_direction({"items": it}), "either")

    def test_allowed_only(self):
        it = items_for({}, {"FuelAllowed_int": {("NucLarge", "CNSW"): 1.0}})
        self.assertEqual([i["kind"] for i in it], ["option:added"])
        self.assertEqual(ig.record_direction({"items": it}), "down")

    def test_limits_and_dead_costs(self):
        it = items_for({}, {"MaxAvailability": {"USCBlack": 0.89, "CCGTgas": 0.89},
                            "FuelPrice": {"USCBlack": 3.0, "USCBlackCCS": 3.0}})
        kinds = {i["kind"]: i["text"] for i in it}
        self.assertEqual(kinds["limit:relaxed"], "annual capacity factor cap: combined-cycle gas 0.47 → 0.89; black coal 0.64 → 0.89")
        self.assertEqual(kinds["cost:cheaper"], "fuel price of black coal × 0.682")
        self.assertIn("not allowed (no effect)", kinds["input"])  # CCS is not allowed
        self.assertEqual(ig.record_direction({"items": it}), "down")

    def test_nothing(self):
        self.assertEqual(cr.plain(items_for({"weather_year": "2011"}, {})), ["nothing changed"])


class Gate(unittest.TestCase):
    rec = {"items": [{"kind": "option:added", "text": "x"}], "model": {}, "model_plain": ["rows changed"]}

    def test_pass(self):
        intent = {"kinds": ["adding an option"], "expected_cost": "down"}
        self.assertEqual(ig.judge(intent, self.rec, -0.01), ("pass", []))
        self.assertEqual(ig.judge(intent, self.rec, 0.00005)[0], "pass")  # under the tolerance

    def test_wrong_direction(self):
        g, why = ig.judge({"kinds": ["adding an option"], "expected_cost": "down"}, self.rec, 0.002)
        self.assertEqual(g, "held")
        self.assertIn("rose", why[0])

    def test_label_mismatch(self):
        rec = {**self.rec, "items": self.rec["items"] + [{"kind": "build:forced", "text": "y"}]}
        g, why = ig.judge({"kinds": ["adding an option"], "expected_cost": "down"}, rec, 0.01)
        self.assertEqual(g, "held")
        self.assertTrue(any("doesn't say: forcing a build" in w for w in why))
        self.assertTrue(any("record's changes make it either" in w for w in why))

    def test_edit_not_in_model(self):
        rec = {**self.rec, "model_plain": ["no difference: the built model is the base's"]}
        self.assertEqual(ig.judge({"kinds": ["adding an option"], "expected_cost": "down"}, rec, 0.0)[0], "held")

    def test_control(self):
        rec = {"items": [], "model": {}, "model_plain": ["no difference: the built model is the base's"]}
        self.assertEqual(ig.judge({"kinds": [], "expected_cost": "either"}, rec, 0.0), ("pass", []))

    def test_sample(self):
        cases = [{"id": "A", "kinds": ["cost scaling"], "expected_cost": "down", "cost_change_rel": -0.3, "nuc_checked": True},
                 {"id": "B", "kinds": ["cost scaling"], "expected_cost": "up", "cost_change_rel": 0.2},
                 {"id": "C", "kinds": ["changing a limit"], "expected_cost": "either", "cost_change_rel": 0.01},
                 {"id": "D", "kinds": ["adding an option"], "expected_cost": "down", "cost_change_rel": 0.0, "gate": "held"}]
        need = ig.nuc_sample(cases)
        self.assertEqual(sorted(need), ["A", "B", "C", "D"])
        self.assertIn("first of its kind (changing a limit)", need["C"])

    def test_mix(self):
        th = ig.mix_thresholds([({"Wind": 50.0, "Hydro": 5.0}, {"Wind": 50.01, "Hydro": 5.02})])
        self.assertEqual(th, {"Hydro": 0.02, "Wind": 0.01})
        self.assertEqual(ig.mix_statement({"Wind": 0.008, "Hydro": 0.01}, th)["text"], "the mix barely moves")
        self.assertIn("wind +2.5 points", ig.mix_statement({"Wind": 2.5, "Hydro": 0.01}, th)["text"])


if __name__ == "__main__":
    unittest.main()


class ProfileLimit(unittest.TestCase):
    """Wind and solar output scaled down in a case's own changes is named as a tighter limit (C10's network limits)."""

    def test_lower_output_is_a_tighter_limit(self):
        src = (ROOT / "scripts" / "change_record.py").read_text()
        i = src.index('if p == "VREprofile" and not (case.get("weather_year")')
        block = src[i:i + 900]
        self.assertIn('"limit:tightened"', block)
        self.assertIn('"limit:relaxed"', block)
