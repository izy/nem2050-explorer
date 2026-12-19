"""Audit part A (scripts/display/audit.py): coverage, balance, limits, nulls and agreement over the public files."""
import json
from datetime import date
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import audit, build  # noqa: E402


def day(d, price=None, gap=0.0):
    out = {g: [0.0] * 288 for g in build.GROUPS}
    out["coal"] = [900.0] * 288
    return {"date": d, "first_interval_end": f"{d}T00:05", "price": price or [50.0] * 288, "demand": [1000.0 - gap] * 288,
            "net_imports": [120.0] * 288, "charging": [-20.0] * 288, "output": out}


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        site = r2.LocalBucket(os.path.join(cls.tmp.name, "site"))
        put = lambda k, d: site.put_bytes(k, json.dumps(d).encode())  # noqa: E731
        put("status.json", {"latest_day": "2010-11-03"})
        put("index.json", {"gaps": {}, "links": {"v-sa": {"id": "V-SA", "first": "2010-11-01", "last": "2010-11-02"}}})
        for r in ("nsw", "qld", "sa", "tas", "vic"):
            for d in ("2010-11-01", "2010-11-02", "2010-11-03"):
                if (r, d) == ("tas", "2010-11-02"):
                    continue  # a day unaccounted for
                p = [50.0] * 288
                if (r, d) == ("sa", "2010-11-03"):
                    p[10] = 99999.0  # above the cap
                put(f"day/{r}/{d}.json", day(d, p, gap=300.0 if (r, d) == ("vic", "2010-11-01") else 0.0))
            for m in ("2009-07",) + tuple(audit.months_between("2009-08", "2010-11")):
                put(f"price/{r}/{m}.json", {"first_day": f"{m}-01", "avg5": [50.0] * 31, "max5": [50.0] * 31, "min5": [50.0] * 31})
            put(f"summary/{r}/2010.json", {"dates": ["2010-11-01"], "price_avg": [50.0], "demand_avg": [1000.0], "below_0": [0], "caps": [["2010-07-01", 12500.0]]})
        put("price/sa/2010-11.json", {"first_day": "2010-11-01", "avg5": [50.0, 50.0, 49.0], "max5": [50.0] * 3, "min5": [50.0] * 3})
        put("link/v-sa/2010-11-01.json", {"flow": [100.0] * 287 + [600.0], "export_limit": [500.0] * 288, "import_limit": [-500.0] * 288})
        put("link/v-sa/2010-11-02.json", {"flow": [100.0] * 288, "export_limit": [500.0] * 288, "import_limit": [-500.0] * 288})
        put("record/curtailment.json", {"kinds": ["wind"], "by_year": {"2024": {"SA1": {"wind": {"curtailed_gwh": 1.0}}, "NEM": {"wind": {"curtailed_gwh": 1.0}}}}})
        put("record/built.json", {"units": [{"first_generated": "2011-04-05", "kind": "wind", "added_mw": 47.0}], "by_year": {"2011": {"wind": 50.0}}})
        cls.rec = audit.run(site, os.path.join(cls.tmp.name, "out"), mode="full", seed=1)
        cls.site = site

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_written_where_the_data_route_serves_it(self):
        for k in ("audit/latest.json", "audit/2010-11-03.json"):
            self.assertRegex(k, build.SITE_KEYS)
            self.assertTrue(self.site.get_bytes(k))

    def test_coverage(self):
        c = self.rec["checks"]["coverage"]
        self.assertEqual(c["regions"]["tas"]["missing"], ["2010-11-02"])
        self.assertFalse(c["pass"])

    def test_limits(self):
        lim = self.rec["checks"]["limits"]
        self.assertEqual(lim["prices"]["sa"]["prices_outside"], 1)
        self.assertEqual(lim["links"]["v-sa"]["beyond"], 1)
        self.assertEqual(lim["links"]["v-sa"]["most_over"], 100.0)
        self.assertFalse(lim["pass"], "a price above the cap fails; flows past limits are recorded only")

    def test_balance(self):
        b = self.rec["checks"]["balance"]["spread_mw"]
        self.assertEqual(b["nsw"]["max"], 0.0, "900 + 120 - 20 - 1000")
        self.assertEqual(b["vic"]["max"], 300.0)
        self.assertEqual(self.rec["proposed_tolerance_mw"]["vic"], 300)

    def test_agreement(self):
        a = self.rec["checks"]["agreement"]
        self.assertIn(["2010-11-03", ["price file plain average", "price file highest or lowest"]], a["days"]["sa"])
        self.assertEqual(a["record"]["built"], ["2011 wind"])
        self.assertFalse(a["pass"])


if __name__ == "__main__":
    unittest.main()


class Recomputed(unittest.TestCase):
    """The build's own code run again on the raw tables gives the published files exactly; a changed file is caught."""

    def test_exact_match_and_a_change_caught(self):
        import random
        sys.path.insert(0, str(ROOT / "tests"))
        from test_display_build import NOW, make_raw

        with tempfile.TemporaryDirectory() as t:
            raw, site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            make_raw(raw.root)
            build.run(raw, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-11"], now=NOW)
            rec = audit.recompute(raw, site, os.path.join(t, "audit"), random.Random(1), months_n=1, days_n=30, skip_newest=0)
            self.assertGreater(rec["compared"], 0)
            self.assertEqual(rec["fields"], {}, rec["differ"])
            self.assertTrue(rec["pass"])
            key = next(k for k in site.list("day/"))
            doc = json.loads(site.get_bytes(key))
            doc["price"][0] = (doc["price"][0] or 0) + 0.01
            site.put_bytes(key, json.dumps(doc).encode())
            rec = audit.recompute(raw, site, os.path.join(t, "audit"), random.Random(1), months_n=1, days_n=30, skip_newest=0)
            self.assertEqual(rec["fields"].get("price"), 1)
            self.assertEqual(rec["differ"][0][1]["price"]["positions"], 1)
            self.assertEqual(rec["differ"][0][1]["price"]["largest"], 0.01, "prices match to the cent")
            self.assertFalse(rec["pass"])

    def test_one_step_of_the_last_digit_is_the_same_figure(self):
        self.assertEqual(audit.differences({"output": {"coal": [100.1]}}, {"output": {"coal": [100.2]}}), [])
        self.assertEqual(audit.differences({"output": {"coal": [100.1]}}, {"output": {"coal": [100.3]}}), ["output"])
        self.assertEqual(audit.differences({"price": [50.01]}, {"price": [50.02]}), ["price"], "prices to the cent")
        self.assertEqual(audit.last_digit_steps({"output": {"coal": [1.0, 2.0]}}, {"output": {"coal": [1.1, 2.0]}}), 1)

    def test_a_field_added_later_counts_as_its_default(self):
        self.assertEqual(audit.differences({"price": [1]}, {"price": [1], "provisional": False}), [])
        self.assertEqual(audit.differences({"price": [1]}, {"price": [1], "provisional": True}), ["provisional"])
        self.assertEqual(audit.detail({"coal": [1, 2], "gas": [3]}, {"coal": [1, 5], "gas": [3]}), {"coal": {"positions": 1, "largest": 3, "length": [2, 2]}})


class Change(unittest.TestCase):
    def test_the_daily_records_are_summed_up(self):
        with tempfile.TemporaryDirectory() as t:
            raw = r2.LocalBucket(os.path.join(t, "raw"))
            raw.put_bytes("runs/daily/2026-12/101.json", json.dumps({"market_date": "2026-12-18", "exit_code": 0, "surprises": [{"table": "DISPATCHLOAD"}], "problems": [1, 2],
                                                                     "monthly": [{"month": "2026-11", "summary": "2026-11: archive replaced daily files", "problems": []}]}).encode())
            raw.put_bytes("runs/daily/2026-12/102.json", json.dumps({"market_date": "2026-12-19", "exit_code": 3, "refused": {"code": 403}}).encode())
            raw.put_bytes("runs/daily/2026-10/50.json", json.dumps({"market_date": "2026-10-01", "exit_code": 3}).encode())
            c = audit.change(raw, today=date(2026, 12, 19))
            self.assertEqual((c["runs"], c["problems"]), (2, 2), "the October run is older than 31 days")
            self.assertEqual(c["surprises"], [["2026-12-18", "DISPATCHLOAD"]])
            self.assertEqual(c["refusals"], ["2026-12-19"])
            self.assertEqual(c["failed_runs"], [["2026-12-19", 3]])
            self.assertEqual(c["monthly"][0]["month"], "2026-11")
            self.assertTrue(c["pass"])
