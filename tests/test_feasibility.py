"""The feasibility gate (scripts/check_feasibility.py with config/match-tolerances.json):
an hourly balance miss above the threshold fails a solution; other groups are only reported.

Run with: python3 -m unittest discover -s tests
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def residuals(balance_miss: float, storage_miss: float) -> dict:
    def fam(miss, rows, at):
        return {"rows": rows, "max_abs": miss, "at": at if miss else None, "bound": 0.0, "value": miss,
                "over_1e-6": int(miss > 1e-6), "over_1e-3": int(miss > 1e-3), "over_0.01": int(miss > 0.01),
                "over_0.1": int(miss > 0.1), "over_1": int(miss > 1), "over_10": int(miss > 10),
                "over_100": int(miss > 100), "over_1000": int(miss > 1000)}
    return {"solution": "x.sol", "solution_status": "Optimal",
            "rows_by_equation": {"ConElecDemandSupplyBalance": fam(balance_miss, 65700, "ConElecDemandSupplyBalance(NQ,1)"),
                                 "ConElecStateOfChargeBalance": fam(storage_miss, 459795, "ConElecStateOfChargeBalance(BattStor02,NQ,1)"),
                                 "ConMaxAnnFuelElecProd": fam(0.0, 135, None)},
            "columns_by_variable": {"ElecConvCap": fam(0.0, 774, None)}}


class FeasibilityGate(unittest.TestCase):
    def run_check(self, res: dict) -> tuple[int, list]:
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "r.json"
            r.write_text(json.dumps(res))
            p = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_feasibility.py"), "--residuals", str(r),
                                "--out", str(Path(d) / "f.json"), "--summary", str(Path(d) / "f.md"), "--strict"],
                               capture_output=True, text=True)
            return p.returncode, json.loads((Path(d) / "f.json").read_text())

    def test_balance_miss_fails(self):
        rc, v = self.run_check(residuals(242.0, 0.0))
        self.assertEqual(rc, 1)
        self.assertFalse(v[0]["feasible"])
        g = v[0]["groups"]["hourly balance"]
        self.assertEqual((g["worst"], g["over"], g["at"]), (242.0, 1, "ConElecDemandSupplyBalance(NQ,1)"))

    def test_storage_miss_is_reported_only(self):
        rc, v = self.run_check(residuals(0.5, 48.7))
        self.assertEqual(rc, 0)
        self.assertTrue(v[0]["feasible"])
        self.assertFalse(v[0]["groups"]["storage"]["pass"])

    def test_gated_group_with_no_rows_fails(self):
        res = residuals(0.0, 0.0)
        res["rows_by_equation"] = {"R%d" % i: d for i, d in enumerate(res["rows_by_equation"].values())}
        rc, v = self.run_check(res)
        self.assertEqual(rc, 1)
        self.assertFalse(v[0]["feasible"])
        g = v[0]["groups"]["hourly balance"]
        self.assertEqual((g["rows"], g["pass"]), (0, False))
        self.assertIn("no rows matched", g["reason"])

    def test_threshold_comes_from_config(self):
        tol = json.loads((ROOT / "config" / "match-tolerances.json").read_text())
        gated = [g for g in tol["feasibility"]["groups"] if g.get("gate")]
        self.assertEqual([(g["group"], g["equations"], g["max_abs"]) for g in gated],
                         [("hourly balance", ["ConElecDemandSupplyBalance"], 1.0)])


if __name__ == "__main__":
    unittest.main()
