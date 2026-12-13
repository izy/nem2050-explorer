"""Checks on test C15's rooftop PV cost (scripts/rooftop_cost.py, data/assumptions/rooftop-pv.json).

Run with: python3 -m unittest discover -s tests
"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
import overrides as ov  # noqa: E402
import rooftop_cost as rc  # noqa: E402

INPUTS = json.loads((ROOT / "data" / "assumptions" / "rooftop-pv.json").read_text())


class Rooftop(unittest.TestCase):
    def test_every_input_has_a_source(self):
        for k, v in INPUTS.items():
            if k == "about":
                continue
            self.assertTrue(v["source"], k)
            self.assertTrue(v["status"].startswith(("opened", "our assumption")), k)
            if v["status"].startswith("our assumption"):
                self.assertIn("Our assumption", v["source"], k)

    def test_annual_cost(self):
        # 87 GW x (936 $/kW x annuity(7%, 25 years) + 12 $/kW/yr)
        a = 0.07 * 1.07 ** 25 / (1.07 ** 25 - 1)
        self.assertAlmostEqual(rc.rooftop_annual_cost(INPUTS), 87e6 * (936 * a + 12.0), places=0)

    def test_capacity_and_generation_agree(self):
        # 117 TWh from 87 GW is a 15.4% capacity factor, plausible for rooftop PV.
        cf = INPUTS["generation_twh_2050"]["value"] * 1e6 / (INPUTS["capacity_gw_2050"]["value"] * 1e3 * 8760)
        self.assertTrue(0.13 < cf < 0.18, cf)

    def test_on_published_results(self):
        with open(ROOT / "data" / "targets" / "gencost-2026-27-draft-slcoe.csv", newline="") as f:
            rows = {r["scenario"]: r for r in rc.compute(list(csv.DictReader(f)), INPUTS)}
        self.assertEqual(len(rows), 13)
        r = rows["Ren70"]
        self.assertAlmostEqual(r["operational_demand_twh"], 252.3, places=0)
        self.assertGreater(r["average_over_operational_demand"], r["average_cost"])
        self.assertLess(r["average_over_all_demand"], r["average_over_operational_demand"])

    def test_case_is_report_only(self):
        c = ov.load()["tests"]["C15"]["cases"]["rooftop_cost"]
        self.assertEqual(c["report_only"], "scripts/rooftop_cost.py")
        self.assertFalse(ov.run_ready(c))
        self.assertTrue((ROOT / c["report_only"]).exists())


if __name__ == "__main__":
    unittest.main()
