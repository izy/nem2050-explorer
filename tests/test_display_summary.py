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
    # Interconnector days, as in the MCP server's tests: 300 MW towards SA for 12 hours (at the 300 MW limit for 6), then
    # 200 MW back; and a day with the limit towards SA below zero for 8 hours (held towards Vic) and a tiny flow and a zero.
    put("link/v-sa/2025-07-01.json", {"from": "VIC1", "to": "SA1", "flow": [300.0] * 144 + [-200.0] * 144,
                                      "export_limit": [300.0] * 72 + [600.0] * 216, "import_limit": [-500.0] * 288})
    put("link/v-sa/2025-07-02.json", {"from": "VIC1", "to": "SA1", "flow": [100.0] * 48 + [-150.0] * 96 + [0.3, 0.0] + [-50.0] * 142,
                                      "export_limit": [100.0] * 48 + [-150.0] * 96 + [600.0, 0.0] + [600.0] * 142, "import_limit": [-500.0] * 288})
    put("link/v-sa/2025-07-03.json", {"from": "VIC1", "to": "SA1", "flow": [50.0] * 288})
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
        self.assertEqual(self.rec["files"], 6, "only regions and interconnectors with files, each region-year with its spike file and, with output, its revenue file")
        self.assertEqual((self.rec["link_files"], self.rec["spike_files"], self.rec["revenue_files"]), (1, 2, 1))
        for k in self.site.list("monthly/"):
            self.assertRegex(k, build.SITE_KEYS)

    def test_what_each_fuel_earned(self):
        doc = json.loads(self.site.get_bytes("summary/revenue/nsw/2025.json"))
        self.assertEqual((doc["dates"], doc["intervals"]), (["2025-07-01", "2025-07-02"], [287, 288]))
        y = json.loads(self.site.get_bytes("summary/nsw/2025.json"))
        d = json.loads(self.site.get_bytes("day/nsw/2025-07-01.json"))
        for g in build.GROUPS:
            out = d["output"][g]   # the last interval has no reading, so the one before it keeps the reading at its start
            mean = [(out[i] + (out[i] if out[i + 1] is None else out[i + 1])) / 2 for i in range(287)]
            self.assertEqual(doc["energy_mwh"][g][0], round(sum(mean) / 12, 1), g)
            self.assertAlmostEqual(doc["energy_mwh"][g][0], y["mwh"][g][0], delta=max(1, 0.01 * y["mwh"][g][0]), msg=g)
            self.assertEqual(doc["revenue"][g][0], round(sum(m * p for m, p in zip(mean, d["price"])) / 12), g)
        # 24 MW of charging: at -$10 for 24 intervals (paid to take power), then $500, $100 and one interval at the cap.
        self.assertEqual((doc["charging_mwh"][0], doc["charging_paid"][0]), (574.0, round(24 * sum(d["price"][:287]) / 12)))

    def test_settled_on_the_half_hour_before_october_2021(self):
        price = [0.0, 0.0, 0.0, 0.0, 0.0, 600.0] + [None] + [50.0] * 5
        self.assertEqual(summary.settled(price, "2021-09-30"), [100.0] * 6 + [None] * 6)
        self.assertEqual(summary.settled(price, "2021-10-01"), price)
        day = {"price": price, "output": {g: [12.0 if g == "gas" else 0.0] * 12 for g in build.GROUPS}, "charging": [0.0] * 12}
        got = summary.revenue_days({"2021-09-30": day, "2021-10-01": day})
        self.assertEqual((got["revenue"]["gas"], got["energy_mwh"]["gas"], got["intervals"]), ([600, 850], [6.0, 11.0], [6, 11]))

    def test_output_over_an_interval_is_the_mean_of_the_readings_at_its_start_and_end(self):
        self.assertEqual(summary.over_interval([0.0, 60.0, None, 30.0], 90.0), [30.0, 60.0, None, 60.0], "a missing next reading: the start's alone")
        self.assertEqual(summary.over_interval([10.0, 20.0]), [15.0, 20.0])
        self.assertEqual(summary.over_interval([]), [])
        day = lambda mw: {"price": [0.0] * 11 + [120.0], "output": {g: [mw if g == "battery" else 0.0] * 12 for g in build.GROUPS}, "charging": [0.0] * 12}  # noqa: E731
        got = summary.revenue_days({"2025-12-30": day(0.0), "2025-12-31": day(100.0)}, after=day(200.0))
        self.assertEqual(got["revenue"]["battery"], [500, 1500], "the last interval ends at the next day's first reading, into the next year too")
        self.assertEqual(summary.revenue_days({"2025-12-30": day(0.0), "2025-12-31": day(100.0)})["revenue"]["battery"], [500, 1000])
        self.assertEqual(summary.revenue_days({"2025-12-29": day(100.0), "2025-12-31": day(0.0)}, after=day(50.0))["revenue"]["battery"], [1000, 250],
                         "a day not on hand is never skipped over")

    def test_the_spike_days(self):
        days = {"2025-07-02": {"price": [100, 301, None, 5000, 300]}, "2025-07-01": {"price": [100, 300]}, "2025-07-03": {"price": [-50, 1000]}}
        self.assertEqual(summary.spike_days(days), {"dates": ["2025-07-02", "2025-07-03"], "highest": [5000, 1000],
                                                    "intervals": [[[1, 301], [3, 5000]], [[1, 1000]]]}, "above $300, not at it")
        doc = json.loads(self.site.get_bytes("summary/spikes/nsw/2025.json"))
        self.assertEqual((doc["level"], len(doc["dates"]), len(doc["highest"]), len(doc["intervals"])), (300, len(doc["dates"]), len(doc["dates"]), len(doc["dates"])))

    def test_an_interconnectors_year(self):
        y = json.loads(self.site.get_bytes("summary/link/v-sa/2025.json"))
        self.assertEqual((y["from"], y["to"], y["dates"]), ("VIC1", "SA1", ["2025-07-01", "2025-07-02", "2025-07-03"]))
        day = lambda i: {c: y[c][i] for c in summary.LINK_COLS}  # noqa: E731
        self.assertEqual(day(0), {"intervals": 288, "to_intervals": 144, "from_intervals": 144, "still_intervals": 0, "mwh_to": 3600, "mwh_from": 2400,
                                  "max_to": 300, "max_from": 200, "at_limit_to": 72, "at_limit_from": 0, "held_to": 0, "held_from": 0})
        self.assertEqual(day(1), {"intervals": 288, "to_intervals": 49, "from_intervals": 238, "still_intervals": 1, "mwh_to": 400.0, "mwh_from": 1791.7,
                                  "max_to": 100, "max_from": 150, "at_limit_to": 48, "at_limit_from": 0, "held_to": 0, "held_from": 96},
                         "as power_flows counts the same day: 4 hours at the limit towards SA, 8 held towards Vic, a zero counted once")
        self.assertEqual((y["at_limit_to"][2], y["held_from"][2], y["mwh_to"][2]), (None, None, 1200), "no limits in the file: null, not zero")
        self.assertIn("power_flows", y["method"])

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
