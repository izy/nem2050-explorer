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

    def test_the_monthly_run_looks_at_two_years_and_waits_for_a_complete_month(self):
        web = fake_archive()
        self.assertEqual(pricesetter.list_recent_months(web, today=date(2026, 12, 18), sleep=self.slept.append), ["2026-10", "2026-11"])
        self.assertFalse(any("/2009/" in u for u in web.requests), "older years aren't listed")
        rec = pricesetter.fetch_month("2026-11", self.tmp, require_every_day=True, **self.kw(web))  # only 3 of 30 days
        self.assertIn("lacks 27 day(s), from 2026-11-04", rec["waiting"])
        self.assertFalse(rec["complete"])
        self.assertFalse(any("NemPriceSetter" in u for u in web.requests), "nothing fetched from a part-published month")

    def test_deadline(self):
        web = fake_archive()
        run = pricesetter.fetch(["2026-10", "2026-11"], self.tmp, deadline=DAY, **self.kw(web))
        self.assertEqual(run["stopped"], "deadline")
        self.assertEqual(run["months"], {})


if __name__ == "__main__":
    unittest.main()


# ---------- reading, checking, handing over and loading ----------

import hashlib  # noqa: E402
import io  # noqa: E402
import zipfile  # noqa: E402
from datetime import date, timedelta  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import aemo_pricesetter  # noqa: E402
import aemo_pricesetter_load  # noqa: E402
from aemo import r2  # noqa: E402
from test_aemo_handoff import MemBucket  # noqa: E402

REGIONS5 = ("NSW1", "QLD1", "SA1", "TAS1", "VIC1")


def day_zip(day: date, drop_file=None, no_energy=None, extra=()) -> bytes:
    """A NemPriceSetter day: 288 interval files, an energy setter per region (one joint, one constraint)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for k in range(1, 289):
            if k == drop_file:
                continue
            end = datetime(day.year, day.month, day.day, 4, 0) + timedelta(minutes=5 * k)
            rows = []
            for reg in REGIONS5:
                if (k, reg) == no_energy:
                    continue
                unit = {"SA1": "UNITA,ENOF,3,UNITB,ENOF,2", "TAS1": "#SOME_CONSTRAINT"}.get(reg, f"G{reg}")
                band = "202611150000001" if reg == "TAS1" else "3"
                rows.append(f'<PriceSetting PeriodID="{end:%Y-%m-%dT%H:%M:%S}+10:00" RegionID="{reg}" Market="Energy" '
                            f'Price="50.5" Unit="{unit}" DispatchedMarket="ENOF" BandNo="{band}" Increase="1" '
                            f'RRNBandPrice="48" BandCost="50.5" />')
                rows.append(f'<PriceSetting PeriodID="{end:%Y-%m-%dT%H:%M:%S}+10:00" RegionID="{reg}" Market="R6SE" '
                            f'Price="0.1" Unit="F1" DispatchedMarket="R6SE" BandNo="1" Increase="-1" RRNBandPrice="0.1" BandCost="-0.1" />')
            body = '<?xml version="1.0" encoding="UTF-8"?>\n<SolutionAnalysis>' + "".join(rows) + "</SolutionAnalysis>"
            z.writestr(f"NEMPriceSetter_{day:%Y%m%d}{k:03d}00.xml", body)
            for tag, how in extra:  # a second file for this interval: an identical copy, an OCD re-run, or a conflict
                if tag == k:
                    name, data = {"same": (f"NEMPriceSetter_{day:%Y%m%d}{k:03d}.xml", body),
                                  "ocd": (f"NEMPriceSetter_{day:%Y%m%d}{k:03d}00_OCD.xml", body.replace('Price="50.5"', 'Price="60.5"')),
                                  "conflict": (f"NEMPriceSetter_{day:%Y%m%d}{k:03d}00x.xml", body.replace('Price="50.5"', 'Price="70.5"'))}[how]
                    z.writestr(name, data)
    return buf.getvalue()


def fetched_month(root: str, month: str, days: int, drop_day=None, **kw) -> str:
    """A month as the fetcher leaves it: out/<month>/ with the zips and a complete manifest."""
    d = os.path.join(root, month)
    os.makedirs(d, exist_ok=True)
    files = []
    y, m = int(month[:4]), int(month[5:7])
    for i in range(1, days + 1):
        if i == drop_day:
            continue
        day = date(y, m, i)
        data = day_zip(day, **(kw if i == 2 else {}))
        name = f"NemPriceSetter_{day:%Y%m%d}_xml.zip"
        open(os.path.join(d, name), "wb").write(data)
        files.append({"name": name, "bytes": len(data), "listed_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    json.dump({"month": month, "complete": True, "files": files}, open(os.path.join(d, "manifest.json"), "w"))
    return root


class Loading(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_a_clean_month_loads_with_its_findings_recorded(self):
        src = fetched_month(os.path.join(self.tmp, "src"), "2026-02", 28, no_energy=(10, "QLD1"))
        rec = pricesetter.load_month("2026-02", src, os.path.join(self.tmp, "store"))
        self.assertEqual(rec["problems"], [])
        self.assertEqual(rec["surprises"], [])
        self.assertEqual(rec["info"]["energy_without_setter"], {"count": 1, "first": ["2026-02-02 04:50 QLD1"]})
        self.assertEqual(rec["info"]["joint_offers"], 28 * 288)
        self.assertEqual(rec["info"]["constraint_deficits"], 28 * 288)
        self.assertEqual(rec["stored_rows"], 28 * 288 * 10 - 2)  # that region-interval lacks both its rows
        import duckdb
        f = pricesetter.month_path(os.path.join(self.tmp, "store"), "2026-02")
        first, band = duckdb.connect().execute(
            f"SELECT min(PERIODID), max(BANDNO) FROM read_parquet('{f}', hive_partitioning=false)").fetchone()
        self.assertEqual(first, datetime(2026, 2, 1, 4, 5), "interval end, market time")
        self.assertEqual(band, 202611150000001, "a constraint's long number fits")
        cov = json.load(open(os.path.join(self.tmp, "store", "coverage", "PRICESETTER", "2026-02.json")))
        self.assertEqual(len(cov["days"]), 28)

    def test_a_missing_day_or_interval_file_is_a_problem(self):
        src = fetched_month(os.path.join(self.tmp, "src"), "2026-02", 28, drop_day=5, drop_file=7)
        rec = pricesetter.load_month("2026-02", src, os.path.join(self.tmp, "store"))
        self.assertEqual(sorted(p["kind"] for p in rec["problems"]), ["day missing", "intervals"])

    def test_ocd_reruns_are_kept_apart_and_identical_copies_kept_once(self):
        src = fetched_month(os.path.join(self.tmp, "src"), "2026-02", 28, extra=((5, "same"), (6, "ocd")))
        rec = pricesetter.load_month("2026-02", src, os.path.join(self.tmp, "store"))
        self.assertEqual(rec["problems"], [], "an OCD re-run and an identical copy are not problems")
        self.assertEqual(rec["info"]["ocd_reruns"], {"intervals": 1, "days": ["2026-02-02"]})
        self.assertEqual(len(rec["info"]["identical_files_dropped"]), 1, "one of the two identical files kept")
        self.assertEqual(rec["stored_rows"], 28 * 288 * 10 + 10, "the OCD re-run's 10 rows, not the copy's")
        import duckdb
        f = pricesetter.month_path(os.path.join(self.tmp, "store"), "2026-02")
        got = duckdb.connect().execute(f"SELECT RUNTYPE, count(*), max(PRICE) FROM read_parquet('{f}', hive_partitioning=false) "
                                       "WHERE PERIODID = TIMESTAMP '2026-02-02 04:30' GROUP BY 1 ORDER BY 1").fetchall()
        self.assertEqual(got, [("DISPATCH", 10, 50.5), ("OCD", 10, 60.5)])

    def test_two_different_files_for_one_interval_are_a_problem(self):
        src = fetched_month(os.path.join(self.tmp, "src"), "2026-02", 28, extra=((7, "conflict"),))
        rec = pricesetter.load_month("2026-02", src, os.path.join(self.tmp, "store"))
        (p,) = rec["problems"]
        self.assertEqual((p["day"], p["in_several_files"], p["covered"]), ("2026-02-02", 1, 288))
        self.assertIn("NEMPriceSetter_2026020200700x.xml", p["several_examples"][0])

    def test_a_changed_file_or_an_incomplete_fetch_is_refused(self):
        src = fetched_month(os.path.join(self.tmp, "src"), "2026-02", 28)
        p = os.path.join(src, "2026-02", "NemPriceSetter_20260203_xml.zip")
        open(p, "ab").write(b"x")
        with self.assertRaises(ValueError):
            pricesetter.load_month("2026-02", src, os.path.join(self.tmp, "store"))

    def test_hand_over_then_load_from_the_inbox(self):
        out = fetched_month(os.path.join(self.tmp, "out"), "2026-02", 28)
        mem = MemBucket()
        self.assertFalse(pricesetter.month_in_bucket(mem, "p/", "2026-02"))
        sent = pricesetter.upload_month(mem, "p/", "2026-02", out)
        self.assertEqual(sent["files"], 28)
        self.assertTrue(pricesetter.month_in_bucket(mem, "p/", "2026-02"))
        self.assertFalse(any(f.endswith(".zip") for f in os.listdir(os.path.join(out, "2026-02"))), "local copies removed")
        pricesetter.refusal_marker(mem, "p/", "2026-03", {"code": 403}, datetime(2026, 12, 17, tzinfo=timezone.utc))
        # The inbox as the loading job sees it.
        inbox = r2.LocalBucket(os.path.join(self.tmp, "inbox"))
        for k, v in mem.objects.items():
            path = os.path.join(self.tmp, "inbox", *k.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "wb").write(v)
        store_dir = os.path.join(self.tmp, "store")
        a = SimpleNamespace(store=store_dir, months="ready", inbox_bucket="inbox", prefix="p/", record=os.path.join(self.tmp, "r.json"))
        self.assertEqual(aemo_pricesetter_load.run(a, inbox), 0)
        rec = json.load(open(a.record))
        self.assertEqual(list(rec["months"]), ["2026-02"])
        self.assertEqual(rec["markers"], ["20261217T000000Z-2026-03.json"])
        self.assertTrue(os.path.exists(os.path.join(store_dir, "runs", "backfill", "refusals", "20261217T000000Z-2026-03.json")))
        self.assertTrue(aemo_pricesetter_load.stored(store_dir, "2026-02"))
        self.assertEqual(rec["fetch_records"], [])
        rec2 = (aemo_pricesetter_load.run(a, inbox), json.load(open(a.record)))[1]
        self.assertEqual(rec2["months"], {}, "a stored month isn't loaded again")

    def test_fetch_to_bucket_skips_months_already_handed_over_and_stops_at_a_refusal(self):
        mem = MemBucket()
        mem.objects["p/2026-01/manifest.json"] = json.dumps({"complete": True}).encode()
        calls = []

        def fake_fetch(months, out_dir, **kw):
            calls.append(months[0])
            if months[0] == "2026-03":
                return {"months": {"2026-03": {}}, "refused": {"code": 403, "url": "u"}, "stopped": None}
            fetched_month(out_dir, months[0], 3)
            return {"months": {months[0]: {"complete": True}}, "refused": None, "stopped": None}
        a = SimpleNamespace(to_bucket="inbox", prefix="p/", out=os.path.join(self.tmp, "out"), rate_kb=250, pause_seconds=2.0)
        real_fetch = pricesetter.fetch
        from aemo import handoff
        real_from_env = handoff.Bucket.from_env
        pricesetter.fetch = fake_fetch
        handoff.Bucket.from_env = classmethod(lambda cls, acct, name: mem)
        try:
            run = aemo_pricesetter.fetch_to_bucket(a, ["2026-01", "2026-02", "2026-03", "2026-04"], None)
        finally:
            pricesetter.fetch = real_fetch
            handoff.Bucket.from_env = real_from_env
        self.assertEqual(run["skipped"], ["2026-01"])
        self.assertEqual(calls, ["2026-02", "2026-03"], "nothing after the refusal")
        self.assertEqual(run["refused"]["code"], 403)
        self.assertTrue(pricesetter.month_in_bucket(mem, "p/", "2026-02"))
        self.assertTrue(any(k.startswith("p/refusals/") for k in mem.objects))
        self.assertTrue(any(k.startswith("p/runs/key-check-") for k in mem.objects), "key proven first")

    def test_key_check_only_then_the_loader_moves_the_record(self):
        mem = MemBucket()
        from aemo import handoff
        real_from_env, real_fetch = handoff.Bucket.from_env, pricesetter.fetch
        handoff.Bucket.from_env = classmethod(lambda cls, acct, name: mem)
        pricesetter.fetch = lambda *a, **k: self.fail("no AEMO request")
        try:
            a = SimpleNamespace(to_bucket="inbox", prefix="p/", out=self.tmp, rate_kb=250, pause_seconds=2.0, key_check_only=True)
            run = aemo_pricesetter.fetch_to_bucket(a, [], None)
        finally:
            handoff.Bucket.from_env, pricesetter.fetch = real_from_env, real_fetch
        self.assertTrue(run["key_check"].startswith("p/runs/key-check-"))
        inbox = r2.LocalBucket(os.path.join(self.tmp, "inbox"))
        for k, v in mem.objects.items():
            path = os.path.join(self.tmp, "inbox", *k.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "wb").write(v)
        store_dir = os.path.join(self.tmp, "store")
        b = SimpleNamespace(store=store_dir, months="ready", inbox_bucket="inbox", prefix="p/", record=os.path.join(self.tmp, "r.json"))
        self.assertEqual(aemo_pricesetter_load.run(b, inbox), 0)
        name = run["key_check"].rsplit("/", 1)[1]
        self.assertEqual(json.load(open(b.record))["fetch_records"], [name])
        self.assertTrue(os.path.exists(os.path.join(store_dir, "runs", "pricesetter", "fetch", name)))
