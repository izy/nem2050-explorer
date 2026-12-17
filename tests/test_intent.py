"""Checks on the hand-written intent of the both-ways test cases (data/assumptions/test-scenarios.json,
key "intent"; its fields are described under "intent_format"). Every case of sweep 1's batches A and B
must have one, written before it runs. For a case that only changes cost inputs, the stated direction
is checked against the scenario's own data when DataUpLoad2050.gdx is available (NEM_SEM_GDX).

Run with: python3 -m unittest discover -s tests
"""
import json
import os
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "models" / "pyomo"), str(ROOT / "scripts")]
import overrides as ov  # noqa: E402
import sweep  # noqa: E402

KINDS = {"cost scaling", "adding an option", "changing a limit", "forcing a build", "swapping data",
         "changing time steps"}
DIRECTIONS = {"up", "down", "either"}
COSTS = {"ElecConvCapCost", "ElecStoCapCost", "TxCapCost", "REZTxCost", "FuelPrice"}
NEED_INTENT_BATCHES = {"A", "B"}


def tests_file() -> dict:
    return json.loads((ROOT / "data" / "assumptions" / "test-scenarios.json").read_text())


def cases_needing_intent() -> list:
    sw = sweep.load(ROOT / "data" / "sweeps" / "sweep-1.json")
    return [e for b in sw["batches"] if b["name"] in NEED_INTENT_BATCHES for e in b["cases"] if e != "base"]


class Intent(unittest.TestCase):
    def test_format_described(self):
        self.assertIn("intent_format", tests_file())

    def test_batches_a_and_b_have_intent(self):
        t = tests_file()["tests"]
        for e in cases_needing_intent():
            tid, case = e.split(" ")
            self.assertIn("intent", t[tid]["cases"][case], e)

    def test_fields(self):
        for tid, te in tests_file()["tests"].items():
            for name, case in te["cases"].items():
                it = case.get("intent")
                if it is None:
                    continue
                where = f"{tid} {name}"
                self.assertEqual(set(it), {"label", "expected_cost", "rule", "kinds", "written"}, where)
                self.assertIn(it["expected_cost"], DIRECTIONS, where)
                self.assertTrue(set(it["kinds"]) <= KINDS, where)
                if not it["kinds"]:  # a control: a case that should change nothing (C08 2011)
                    self.assertEqual(it["expected_cost"], "either", where)
                self.assertGreater(len(it["label"]), 20, where)
                self.assertRegex(it["written"], r"^\d{4}-\d{2}-\d{2}$", where)

    def test_rules_by_kind(self):
        """Time steps and weather years are 'either'; a single relaxed limit is not 'up'."""
        for tid, te in tests_file()["tests"].items():
            for name, case in te["cases"].items():
                it = case.get("intent")
                if it is None:
                    continue
                if "changing time steps" in it["kinds"] or "swapping data" in it["kinds"] \
                        or case.get("traces") or case.get("weather_year") or case.get("weather_years") \
                        or case.get("regions"):
                    self.assertEqual(it["expected_cost"], "either", f"{tid} {name}")


def have_gdx() -> bool:
    gdx = os.environ.get("NEM_SEM_GDX")
    return bool(gdx and Path(gdx).exists() and (os.environ.get("NEM_GDXDUMP") or shutil.which("gdxdump")))


@unittest.skipUnless(have_gdx(), "needs NEM_SEM_GDX and gdxdump")
class CostDirection(unittest.TestCase):
    """A case whose changes are all cost inputs moved one way has that direction; mixed is 'either'."""

    @classmethod
    def setUpClass(cls):
        import inputs
        import SEModel2050GenCost_pyomo as sem
        cls.sv, raw, _ = inputs.load_gdx(os.environ["NEM_SEM_GDX"])
        cls.pd0 = sem.scenario_param_data(raw, "Ren70", sem.WEATHER_YEAR, sv=cls.sv)

    def test_cost_cases(self):
        tests = ov.load()
        checked = 0
        for tid, te in tests["tests"].items():
            for name, case in te["cases"].items():
                it = case.get("intent")
                if it is None or case.get("model") or case.get("traces") or case.get("weather_year") \
                        or not case.get("changes") or not ov.run_ready(case):
                    continue  # no data edits to judge from (a model option, or a change still to build)
                signs = set()
                ok = True
                for ch in case["changes"]:
                    if ch.get("scalar") == "DiscountRate":
                        signs.add((ch["value"] > self.sv["DiscountRate"]) - (ch["value"] < self.sv["DiscountRate"]))
                    elif "rate_by_tech" in ch:
                        r0 = self.sv["DiscountRate"]
                        signs |= {(v > r0) - (v < r0) for v in ch["rate_by_tech"].values()}
                    elif ch.get("param") in COSTS and ("value" in ch or "scale" in ch):
                        tab = self.pd0[ch["param"]]
                        for k in ov._keys(ch["param"], tab, ch.get("index", "*")):
                            new = ch["value"] if "value" in ch else float(tab[k]) * ch["scale"]
                            signs.add((new > tab[k]) - (new < tab[k]))
                    else:
                        ok = False
                if not ok:
                    continue
                signs.discard(0)
                want = "either" if len(signs) != 1 else ("up" if signs == {1} else "down")
                self.assertEqual(it["expected_cost"], want, f"{tid} {name}")
                checked += 1
        self.assertGreater(checked, 0)


if __name__ == "__main__":
    unittest.main()
