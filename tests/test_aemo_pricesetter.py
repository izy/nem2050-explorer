"""Tests for the price-setter fetcher (scripts/aemo/pricesetter.py) against a fake NEMWEB (no network).

Run with: python3 -m unittest discover -s tests
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
from aemo import handoff, nemweb, pricesetter  # noqa: E402
from test_aemo_data import FakeNemweb  # noqa: E402

BASE = "Data_Archive/Wholesale_Electricity/NEMDE/"
DAY = datetime(2026, 12, 17, 9, 30, tzinfo=timezone.utc)  # 7:30 pm Brisbane


def fake_archive():
    web = FakeNemweb()
    web.put(BASE, "2009", "dir")
    web.put(BASE, "2026", "dir")
    web.put(BASE, "README.txt", b"x")
    web.put(BASE + "2009/", "NEMDE_2009_07", "dir")
    web.put(BASE + "2026/", "NEMDE_2026_10", "dir")
    web.put(BASE + "2026/", "NEMDE_2026_11", "dir")
    for month, days in (("2026_11", 3), ("2026_10", 2), ("2009_07", 1)):
        folder = f"{BASE}{month[:4]}/NEMDE_{month}/NEMDE_Market_Data/NEMDE_Files/"
        for d in range(1, days + 1):
            web.put(folder, f"NemPriceSetter_{month.replace('_', '')}{d:02d}_xml.zip", f"zip {month} {d}".encode() * 50)
            web.put(folder, f"NEMDE_{month.replace('_', '')}{d:02d}_full.zip", b"never fetched" * 100)
    return web


def fetcher(web):
    def fetch_file(url, path, throttle):
        data = web(url)
        open(path, "wb").write(data)
        throttle.add(len(data))
        import hashlib
        return len(data), hashlib.sha256(data).hexdigest()
    return fetch_file


class PriceSetter(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.slept = []

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def kw(self, web, now=DAY, busy=lambda: None):
        return dict(get=web, fetch_file=fetcher(web), now=lambda: now, sleep=self.slept.append, busy=busy,
                    throttle=handoff.Throttle(1e12, sleep=lambda s: None))

    def test_months_oldest_first(self):
        self.assertEqual(pricesetter.list_months(fake_archive(), sleep=self.slept.append), ["2009-07", "2026-10", "2026-11"])
        self.assertEqual(self.slept, [2.0, 2.0], "a pause between listings")

    def test_a_month_fetches_only_the_price_setter_zips_with_a_manifest(self):
        web = fake_archive()
        rec = pricesetter.fetch_month("2026-11", self.tmp, **self.kw(web))
        self.assertTrue(rec["complete"], rec)
        self.assertEqual([f["name"] for f in rec["files"]], [f"NemPriceSetter_202611{d:02d}_xml.zip" for d in (1, 2, 3)])
        self.assertFalse(any("_full" in u for u in web.requests), "the dispatch engine's full outputs are never fetched")
        self.assertEqual(self.slept, [2.0, 2.0], "a pause between files")
        man = json.load(open(os.path.join(self.tmp, "2026-11", "manifest.json")))
        self.assertEqual(man["user_agent"], nemweb.USER_AGENT)
        self.assertTrue(all(f["sha256"] and f["bytes"] == f["listed_bytes"] for f in man["files"]))
        n = len(web.requests)
        rec = pricesetter.fetch_month("2026-11", self.tmp, **self.kw(web))  # again: only the listing
        self.assertEqual(len(web.requests), n + 1)
        self.assertEqual({f["status"] for f in rec["files"]}, {"already here"})

    def test_first_refusal_stops_everything(self):
        web = fake_archive()
        web.refuse.add(nemweb.HOST + BASE + "2026/NEMDE_2026_10/NEMDE_Market_Data/NEMDE_Files/")
        run = pricesetter.fetch(["2009-07", "2026-10", "2026-11"], self.tmp, **self.kw(web))
        self.assertEqual(run["refused"]["month"], "2026-10")
        self.assertEqual(run["refused"]["code"], 403)
        self.assertNotIn("2026-11", run["months"])
        self.assertFalse(any("NEMDE_2026_11" in u for u in web.requests), "nothing after the refusal")

    def test_no_requests_in_quiet_hours_or_around_the_daily_update(self):
        web = fake_archive()
        for utc_hour, utc_min in ((15, 0), (20, 35), (14, 45)):  # 1:00 am, 6:35 am, 00:45 Brisbane
            rec = pricesetter.fetch_month("2026-11", self.tmp, **self.kw(web, now=datetime(2026, 12, 17, utc_hour, utc_min, tzinfo=timezone.utc)))
            self.assertIn("no requests", rec["stopped"])
        self.assertEqual(web.requests, [])
        self.assertIsNone(pricesetter.window(datetime(2026, 12, 17, 21, 30, tzinfo=timezone.utc)))  # 7:30 am
        self.assertIsNone(pricesetter.window(datetime(2026, 12, 17, 17, 45, tzinfo=timezone.utc)))  # 3:45 am

    def test_another_aemo_job_running_stops_the_run(self):
        web = fake_archive()
        run = pricesetter.fetch(["2026-10", "2026-11"], self.tmp, **self.kw(web, busy=lambda: "aemo-daily.yml is running"))
        self.assertEqual(run["stopped"], "aemo-daily.yml is running")
        self.assertEqual(web.requests, [])

    def test_deadline(self):
        web = fake_archive()
        run = pricesetter.fetch(["2026-10", "2026-11"], self.tmp, deadline=DAY, **self.kw(web))
        self.assertEqual(run["stopped"], "deadline")
        self.assertEqual(run["months"], {})


if __name__ == "__main__":
    unittest.main()
