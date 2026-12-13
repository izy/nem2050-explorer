"""Checks on several weather years in one run (models/pyomo/multiyear.py, change T4, test C08).

Run with: python3 -m unittest discover -s tests
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
import multiyear  # noqa: E402
import overrides as ov  # noqa: E402


class MultiYear(unittest.TestCase):
    def test_one_year_is_unchanged(self):
        self.assertEqual(multiyear.blocks(4380, 1), (list(range(1, 4381)), [1], [4380]))
        self.assertEqual(multiyear.count({"dt": 2.0}), 1)

    def test_blocks(self):
        h, starts, ends = multiyear.blocks(4, 3)
        self.assertEqual(h, list(range(1, 13)))
        self.assertEqual(starts, [1, 5, 9])
        self.assertEqual(ends, [4, 8, 12])

    def test_stack(self):
        a = {"ElecDemand": {("NQ", 1): 1.0, ("NQ", 2): 2.0}, "VREprofile": {("WindOn", "NQ", 1): 0.5},
             "HydroChar": {("NQ", 1): 3.0, ("NQ", 2): 0.0}, "PeakDemand": {"NQ": 2.0}, "FuelPrice": {"x": 1}}
        b = {"ElecDemand": {("NQ", 1): 5.0, ("NQ", 2): 4.0}, "VREprofile": {("WindOn", "NQ", 2): 0.7},
             "HydroChar": {("NQ", 1): 1.0, ("NQ", 2): 1.0}, "PeakDemand": {"NQ": 5.0}, "FuelPrice": {"x": 1}}
        s = multiyear.stack([a, b], 2)
        self.assertEqual(s["ElecDemand"], {("NQ", 1): 1.0, ("NQ", 2): 2.0, ("NQ", 3): 5.0, ("NQ", 4): 4.0})
        self.assertEqual(s["VREprofile"], {("WindOn", "NQ", 1): 0.5, ("WindOn", "NQ", 4): 0.7})
        self.assertEqual(s["PeakDemand"], {"NQ": 5.0})
        self.assertEqual(s["FuelPrice"], {"x": 1})

    def test_refusals(self):
        for bad in ({"weather_years": ["2011"]}, {"weather_years": ["2011", "2017"], "weather_year": "2011"},
                    {"weather_years": ["2011", "2017"], "model": {"carbon_price": 35.0}}):
            with self.assertRaises(ValueError):
                multiyear.check_case(bad)

    def test_scalars(self):
        sv = ov.apply_scalars({"weather_years": ["2011", "2017", "2019"]}, {"dt": 2.0})
        self.assertEqual(sv["WeatherYearCount"], 3)

    def test_c08_case(self):
        c = ov.load()["tests"]["C08"]["cases"]["multi_year"]
        self.assertEqual(c["weather_years"], ["2011", "2017", "2019"])
        self.assertTrue(ov.run_ready(c))


if __name__ == "__main__":
    unittest.main()
