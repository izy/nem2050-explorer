"""Daily summaries for "Make a chart" (scripts/display/summary.py): a value per day for each region and year, from
the data site's own price and day files, so a chart over years fetches a file a year and matches the other charts."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
from aemo import r2  # noqa: E402
from display import build, summary  # noqa: E402
from test_display_ask import day_file  # noqa: E402


def make(tmp: str):
    import duckdb

    con = duckdb.connect()
    raw = os.path.join(tmp, "raw")
    path = os.path.join(raw, "parquet", "MARKET_PRICE_THRESHOLDS", "version=1", "snapshot=2025-08", "data.parquet")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    con.execute(f"""COPY (SELECT * FROM (VALUES (TIMESTAMP '2024-07-01', 1, 17500.0), (TIMESTAMP '2025-07-01', 2, 18600.0))
                    v(EFFECTIVEDATE, VERSIONNO, VOLL)) TO '{path}' (FORMAT parquet)""")
    site = r2.LocalBucket(os.path.join(tmp, "site"))
    put = lambda k, d: site.put_bytes(k, json.dumps(d).encode())  # noqa: E731
    price = [-10.0] * 24 + [500.0] * 12 + [100.0] * 252
    price[100] = 18600.0
    d = day_file("2025-07-01", price, [60.0] * 288, [0.0] * 72 + [120.0] * 144 + [0.0] * 72, missing=[287])
    d["charging"] = [-24.0] * 288
    d["net_imports"] = [12.0] * 144 + [-36.0] * 144
    d["demand"] = [900.0] * 287 + [1200.0]
    put("day/nsw/2025-07-01.json", d)
    d2 = day_file("2025-07-02", [80.0] * 288, [0.0] * 288, [0.0] * 288, rooftop=False)
    d2["charging"], d2["net_imports"] = [0.0] * 288, [0.0] * 288
    put("day/nsw/2025-07-02.json", d2)
    put("price/nsw/2025-07.json", {"first_day": "2025-07-01", "days": 3, "avg5": [180.004, 80.0, None], "weighted": [200.0, 80.0, None],
                                   "max5": [18600.0, 80.0, None], "min5": [-10.0, 80.0, None], "energy": [10.0, 30.0, None],
                                   "below_0": [None, 2, None], "at_or_below_0": [None, 3, None]})
    put("price/nsw/2009-07.json", {"first_day": "2009-07-01", "days": 2, "avg5": [40.0, 41.0], "weighted": [42.0, 43.0],
                                   "max5": [90.0, 91.0], "min5": [10.0, 11.0], "energy": [1.0, 1.0]})
    return r2.LocalBucket(raw), site


class Summaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw, cls.site = make(cls.tmp.name)
        cls.rec = summary.run(raw, cls.site, os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"))
        cls.y = json.loads(cls.site.get_bytes("summary/nsw/2025.json"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_files_fit_the_data_route(self):
        for k in self.site.list("summary/"):
            self.assertRegex(k, build.SITE_KEYS)
        self.assertEqual(self.rec["years"], [2009, 2025])
        self.assertEqual(self.rec["files"], 2, "only regions with files")
        for k in self.site.list("monthly/"):
            self.assertRegex(k, build.SITE_KEYS)

    def test_the_monthly_file(self):
        rec = summary.write_monthly(self.site, None)
        keys = sorted(self.site.list("monthly/"))
        self.assertTrue(keys, "a monthly file for each region with price files")
        self.assertEqual((rec["written"], rec["unchanged"]), (len(keys), 0))
        doc = json.loads(self.site.get_bytes(keys[0]))
        self.assertEqual(len(doc["months"]), len(doc["weighted"]))
        self.assertTrue(all(d > 0 for d in doc["days"]), "only months with prices")
        again = summary.write_monthly(self.site, None)
        self.assertEqual((again["written"], again["unchanged"]), (0, len(keys)), "nothing changed: nothing rewritten")


    def test_a_value_per_day(self):
        y = self.y
        self.assertEqual(y["dates"], ["2025-07-01", "2025-07-02"], "a day with no figures at all is left out")
        self.assertEqual(y["price_avg"], [180.0, 80.0])
        self.assertEqual(y["price_high"], [18600.0, 80.0])
        self.assertEqual(y["price_low"], [-10.0, 80.0])
        self.assertEqual(y["price_weighted"], [200.0, 80.0])
        self.assertEqual(y["price_energy"], [10, 30], "the weights, so a period's weighted price matches the prices page")

    def test_the_caps_are_listed(self):
        self.assertEqual(self.y["caps"], [["2024-07-01", 17500.0], ["2025-07-01", 18600.0]])

    def test_counts_of_low_high_and_capped_prices(self):
        self.assertEqual((self.y["intervals"][0], self.y["below_0"][0], self.y["above_300"][0], self.y["at_cap"][0]), (288, 24, 13, 1))

    def test_below_zero_from_the_price_files_where_they_count_it(self):
        self.assertEqual(self.y["below_0"], [24, 2], "the first day's price file has no count, so the day file's")
        self.assertEqual(self.y["at_or_below_0"], [None, 3])

    def test_demand(self):
        self.assertEqual(self.y["demand_max"][0], 1200.0)
        self.assertEqual(self.y["demand_avg"][0], round((900 * 287 + 1200) / 288, 1))
        self.assertEqual(self.y["demand_mwh"][0], round((900 * 287 + 1200) / 12))

    def test_energy(self):
        m = self.y["mwh"]
        self.assertEqual(self.y["output_intervals"][0], 287, "the interval with no output figures is left out")
        self.assertEqual(m["coal"][0], round(600 * 287 / 12))
        self.assertEqual(m["wind"][0], round(60 * 287 / 12))
        self.assertEqual(m["solar"][0], round(120 * 144 / 12))
        self.assertEqual(m["charging"][0], round(24 * 287 / 12), "charging as a positive number")
        self.assertEqual(m["net_imports"][0], round((12 * 144 - 36 * 144) / 12), "below zero: sent out; every interval, as AEMO's regional figures have them all")
        self.assertEqual(m["rooftop"], [round(100 * 48 / 2), None], "rooftop solar over the half-hours with AEMO's estimate")

    def test_prices_before_the_day_files(self):
        y = json.loads(self.site.get_bytes("summary/nsw/2009.json"))
        self.assertEqual(y["price_avg"], [40.0, 41.0])
        self.assertEqual(y["demand_avg"], [None, None])
        self.assertEqual(y["mwh"]["coal"], [None, None])

    def test_the_build_makes_this_years_and_never_stops_for_it(self):
        self.assertEqual(summary.years_for(["2025-12", "2026-01"]), [2025, 2026])
        self.assertTrue(build.summaries_for(None, None, self.tmp.name, ["2026-01"], None).startswith("no summaries"))


class Monthly(unittest.TestCase):
    """Each month's figures from its price file: exact whole-number sums, so any run of months adds up as its days do."""

    @staticmethod
    def month(first, w, e, a, hi=100.0, lo=-5.0, b0=2):
        n = len(w)
        return {"first_day": first, "days": n, "weighted": w, "energy": e, "avg5": a, "max5": [hi] * n, "min5": [lo] * n,
                "below_0": [b0 if x is not None else None for x in a], "at_or_below_0": [b0 + 1 if x is not None else None for x in a]}

    def test_exact_sums_and_rounding(self):
        f = self.month("2026-11-01", [100.01, 200.07, None], [1000.1, 3000.3, None], [90.01, 90.02, 90.04])
        m = summary.monthly({"2026-11": f})
        self.assertEqual(m["exact"], {"weighted_energy": [10001 * 10001 + 20007 * 30003], "energy": [40004], "average": [27007]})
        self.assertEqual(m["weighted"], [summary.js_round((10001 * 10001 + 20007 * 30003) / 40004 / 100, 2)])
        self.assertEqual((m["days"], m["average"], m["pending"]), ([3], [90.02], {"2026-11": ["2026-11-03"]}))
        self.assertEqual(summary.js_round(0.125, 2), 0.13, "halves up, as JavaScript's Math.round")
        self.assertEqual(summary.js_round(-0.125, 2), -0.12)

    def test_days_after_the_newest_complete_day_are_left_out(self):
        f = self.month("2026-12-01", [80.0, 80.0, 70.0], [1000.0, 1000.0, 900.0], [70.0, 70.0, 60.0])
        m = summary.monthly({"2026-12": f}, newest="2026-12-02")
        self.assertEqual((m["days"], m["exact"]["energy"]), ([2], [20000]))

    def test_a_failure_removes_the_monthly_files(self):
        class Broken(r2.LocalBucket):
            def get_bytes(self, key):
                if key.startswith("price/"):
                    raise OSError("unreadable")
                return super().get_bytes(key)
        with tempfile.TemporaryDirectory() as tmp:
            b = Broken(tmp)
            b.put_bytes("price/sa/2026-11.json", b"{}")
            b.put_bytes("monthly/sa.json", b"{}")
            with self.assertRaises(Exception):
                summary.write_monthly(b, None)
            self.assertEqual(list(b.list("monthly/")), [], "removed: long periods then come from the price files")



if __name__ == "__main__":
    unittest.main()
