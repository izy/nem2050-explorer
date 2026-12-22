"""Unit and company statistics (view 5), added up from the published bid files: energy dispatched and
consumed, how often a unit ran, capacity factor, average prices received and paid, estimated market revenue,
and megawatts on offer by price range; companies as their units added up."""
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
from display import bids, build, stats  # noqa: E402
from test_display_bids import make_bid_raw  # noqa: E402


class Stats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        make_bid_raw(cls.tmp.name)
        files, *_ = bids.build_month(cls.tmp.name, "2026-11", "now", build.credit)
        cls.site = r2.LocalBucket(os.path.join(cls.tmp.name, "site"))
        for k, v in files.items():
            cls.site.put_bytes(k, json.dumps(v).encode())
        keys = cls.keys = sorted(k for k in files if k.startswith("bids/unit/"))
        cls.out = stats.build_month(cls.site, "2026-11", keys, {"COAL1": 600.0}, "now")
        cls.units = {u["duid"]: u for u in cls.out["units"]}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_a_coal_unit_month(self):
        c = self.units["COAL1"]
        self.assertEqual(c["energy_mwh"], round(360000 + (999 - 500) / 12),
                         "500 MW for every 5 minutes of 30 days, the first interval's target from AEMO's physical (intervention) run")
        self.assertEqual((c["ran_pct"], c["avg_price_received"], c["revenue"]), (100.0, 90.0, round(32400000 + (999 - 500) / 12 * 90 * 1.5)),
                         "the first interval at its own target, and half its extra in the next, whose output starts there")
        self.assertEqual(c["capacity_factor_pct"], 83.3, "energy over 600 MW registered for 720 hours")
        self.assertAlmostEqual(sum(c["offered_mw"]), 600 * (8640 - 6) / 8640, delta=0.4, msg="on offer up to the maximum availability; no bid counts as zero")
        self.assertEqual(c["offered_mw"][:3], [0, 0, 0], "the fixture's band prices are all above $100")
        self.assertEqual(c["company"], "First Energy Pty Ltd")

    def test_a_battery_and_a_pump(self):
        b = self.units["BATT1"]
        self.assertEqual(b["consumed_mwh"], 320, "40 MW for the first 8 hours")
        self.assertEqual(b["energy_mwh"], round(80 * (8640 - 96) / 12))
        self.assertEqual((b["avg_price_received"], b["avg_price_paid"]), (-20.5, -20.5))
        self.assertIsNone(b["capacity_factor_pct"], "no registered capacity on hand")
        p = self.units["PUMP1"]
        self.assertEqual((p["energy_mwh"], p["consumed_mwh"], p["ran_pct"], p["consumed_pct"]), (0, 120 * 8640 // 12, 0.0, 100.0))
        self.assertIsNone(p["avg_price_received"])

    def test_companies_are_their_units_added_up(self):
        cos = {c["company"]: c for c in self.out["companies"]}
        first = cos["First Energy Pty Ltd"]
        self.assertEqual(first["units"], 2, "COAL1 and the demand response unit DRX1")
        self.assertEqual(first["energy_mwh"], self.units["COAL1"]["energy_mwh"] + self.units["DRX1"]["energy_mwh"])
        self.assertEqual(first["revenue"], self.units["COAL1"]["revenue"] + self.units["DRX1"]["revenue"])
        self.assertEqual(first["regions"], ["NSW1"])

    def test_offered_by_hour_of_day(self):
        coal = self.out["offered_by_hour"]["NSW1"]["coal"]
        self.assertEqual((len(coal), len(coal[0])), (24, 7))
        mean = sum(sum(h) for h in coal) / 24
        self.assertAlmostEqual(mean, sum(self.units["COAL1"]["offered_mw"]), delta=0.2, msg="the hours average to the month's figure")
        self.assertEqual(self.out["offered_by_hour"]["all"]["coal"], coal, "all regions includes NSW's coal")
        self.assertLess(sum(coal[16]), sum(coal[3]), "the six intervals with no bid (2 Nov, 4:45 to 5:10 pm) lower that hour's average")

    def test_file_says_what_not_why_and_names_its_sources(self):
        self.assertEqual(self.out["words"], bids.WORDS)
        self.assertEqual(self.out["ranges"][0], "Below $0")
        self.assertIn("it is not a company's income", self.out["method"])
        self.assertTrue(build.SITE_KEYS.match("bids/stats/2026-11.json") and build.SITE_KEYS.match("bids/stats/index.json"))
        motive = __import__("re").compile(r"\b(gaming|withholding|manipulat\w*|goug\w*|strategic\w*|exploit\w*|collu\w*|rorts?|"
                                          r"profiteer\w*|suspicious|deliberately|in order to|to drive up prices)\b", 2)
        self.assertIsNone(motive.search(json.dumps(self.out)))

    def test_run_writes_months_and_an_index(self):
        with tempfile.TemporaryDirectory() as t:
            raw = r2.LocalBucket(os.path.join(t, "raw"))
            make_bid_raw(raw.root)
            rec = stats.run(raw, self.site, os.path.join(t, "store"), os.path.join(t, "out"), None)
            self.assertEqual(rec["months"], ["2026-11"])
            idx = json.loads(self.site.get_bytes("bids/stats/index.json"))
            self.assertEqual(idx["months"], ["2026-11"])
            series = json.loads(self.site.get_bytes("bids/stats/series.json"))
            self.assertEqual(series["months"], ["2026-11"])
            self.assertEqual(series["series"]["2026-11"]["NSW1"]["coal"]["offered_mw"], self.units["COAL1"]["offered_mw"])
            self.assertEqual(series["rebuilt"], ["2021-03", "2024-07"])
            self.assertTrue(build.SITE_KEYS.match("bids/stats/series.json"))
            whole = {"dispatch_to": "2026-12-01T00:00", "offers_to": "2026-12-01T00:00"}
            self.assertEqual((idx["newest_covers"], series["newest_covers"]), (whole, whole), "what the newest month covers")
            self.assertEqual({k: json.loads(self.site.get_bytes("bids/stats/2026-11.json"))[k] for k in whole}, whole)

    def test_a_month_in_progress_is_averaged_over_its_intervals_on_hand(self):
        """The newest month has only some days: its figures say exactly what they cover, and its averages
        are over those intervals, not the whole month (which would understate them)."""
        import copy
        fs = [copy.deepcopy(json.loads(self.site.get_bytes(k))) for k in self.keys]
        upto = 10 * 288 + 48  # to 4 am on 11 November: the end of the 10 November trading day
        for f in fs:
            f["target"] = [t if i < upto else None for i, t in enumerate(f["target"])]
            for b in f["bids"].values():
                b["prices"] = {d: p for d, p in b["prices"].items() if d <= "2026-11-10"}
        self.assertEqual(stats.covered(fs), (upto, upto))
        self.assertEqual(stats.interval_end("2026-11-01", upto), "2026-11-11T04:00")
        coal = next(f for f in fs if f["duid"] == "COAL1")
        whole, part = stats.on_offer(coal, 8640), stats.on_offer(coal, 8640, upto)
        self.assertGreater(sum(part), 0)
        for w, p in zip(whole, part):
            self.assertAlmostEqual(p, w * 8640 / upto, delta=0.2, msg="over the intervals on hand")


if __name__ == "__main__":
    unittest.main()
