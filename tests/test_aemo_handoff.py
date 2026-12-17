"""Tests for the archive hand-off (scripts/aemo/handoff.py): fetching a month's files into the bucket
on a machine with the standard library only, and loading them with the monthly job, with no request to
NEMWEB. No network: a fake NEMWEB and an in-memory bucket.

Run with: python3 -m unittest discover -s tests
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
from aemo import handoff, monthly, nemweb, schema  # noqa: E402
from test_aemo_data import PRICE, REGIONS, FakeNemweb, aemo_csv, intervals, t, zipped  # noqa: E402
from test_aemo_r2 import NOV  # noqa: E402

MONTH = "2026-11"
FOLDER = "Data_Archive/Wholesale_Electricity/MMSDM/2026/MMSDM_2026_11/MMSDM_Historical_Data_SQLLoader/DATA/"
NAME = "PUBLIC_ARCHIVE#DISPATCHPRICE#FILE01#202611010000.zip"
DAYTIME = datetime(2026, 12, 17, 5, 0, tzinfo=timezone.utc)  # 3 pm Brisbane


class MemBucket:
    def __init__(self):
        self.objects = {}

    def size(self, key):
        return len(self.objects[key]) if key in self.objects else None

    def get(self, key):
        return self.objects.get(key)

    def put(self, key, path, sha256, throttle=None):
        data = open(path, "rb").read()
        assert hashlib.sha256(data).hexdigest() == sha256
        self.objects[key] = data

    def put_bytes(self, key, data):
        self.objects[key] = data

    def copy_down(self, prefix, out):
        for k, v in self.objects.items():
            if k.startswith(prefix):
                p = os.path.join(out, k[len(prefix):])
                os.makedirs(os.path.dirname(p), exist_ok=True)
                open(p, "wb").write(v)


def web_with_month():
    web = FakeNemweb()
    rows = [(s, 1, r, 1, 0, 50.0, s) for d in NOV for s in intervals(d) for r in REGIONS]
    web.put(FOLDER, NAME, zipped({NAME.replace(".zip", ".CSV"): aemo_csv([t(PRICE, rows)])}))
    return web


def fake_fetch(web):
    def fetch_file(url, path, throttle):
        data = web(url)
        open(path, "wb").write(data)
        if throttle:
            throttle.add(len(data))
        return len(data), hashlib.sha256(data).hexdigest()
    return fetch_file


def no_sleep(_):
    pass


class Signing(unittest.TestCase):
    """The hand-built Signature Version 4 matches boto3's own signer for R2, byte for byte."""

    def test_matches_botocore(self):
        try:
            from botocore.auth import S3SigV4Auth
            from botocore.awsrequest import AWSRequest
            from botocore.credentials import Credentials
        except ImportError:
            self.skipTest("botocore is not installed")
        b = handoff.Bucket("AKIDEXAMPLE", "secretexample", "acct.r2.cloudflarestorage.com", "nem2050-aemo")
        key = "handoff/mmsdm/2026-08/" + NAME
        for method, body in (("PUT", b"hello"), ("HEAD", b""), ("GET", b"")):
            url = "https://acct.r2.cloudflarestorage.com" + b.path(key)
            req = AWSRequest(method=method, url=url, data=body,
                             headers={"Content-Length": str(len(body))} if method == "PUT" else {})
            S3SigV4Auth(Credentials("AKIDEXAMPLE", "secretexample"), "s3", "auto").add_auth(req)
            mine = b.sign(method, key, hashlib.sha256(body).hexdigest(), req.headers["X-Amz-Date"],
                          {"Content-Length": len(body)} if method == "PUT" else None)
            self.assertEqual(mine["Authorization"], req.headers["Authorization"], method)
        self.assertIn("%23DISPATCHPRICE%23", b.path(key))


class Throttling(unittest.TestCase):
    def test_average_rate_and_no_burst_after_idle(self):
        clock = [0.0]
        slept = []

        def sleep(s):
            slept.append(s)
            clock[0] += s
        th = handoff.Throttle(1000, clock=lambda: clock[0], sleep=sleep)
        for _ in range(10):
            th.add(500)  # 5,000 bytes at 1,000 a second: 5 seconds
        self.assertAlmostEqual(clock[0], 5.0, places=6)
        clock[0] += 60  # a minute idle
        th.add(5000)  # earns at most 2 seconds of catching up
        self.assertAlmostEqual(clock[0], 65.0 + 3.0, places=6)


class Fetch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.catalog = schema.catalog()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_tables_match_the_monthly_job(self):
        for m in ("2015-01", "2020-06", "2023-11", "2026-08"):
            self.assertEqual(handoff.tables_for_month(self.catalog, m), monthly.tables_for_month(m))

    def fetch(self, web, bucket, now=DAYTIME):
        return handoff.fetch_month(MONTH, self.catalog, bucket, os.path.join(self.tmp, "work"), get=web,
                                   fetch_file=fake_fetch(web), now=lambda: now, sleep=no_sleep,
                                   throttles=(handoff.Throttle(1e12, sleep=no_sleep), handoff.Throttle(1e12, sleep=no_sleep)))

    def test_fetch_then_load_matches_a_direct_load_and_never_calls_nemweb(self):
        web, bucket = web_with_month(), MemBucket()
        rec = self.fetch(web, bucket)
        self.assertTrue(rec["complete"], rec)
        self.assertEqual([f["name"] for f in rec["files"]], [NAME])
        base = f"{handoff.PREFIX}{MONTH}/"
        self.assertEqual(sorted(bucket.objects), sorted([base + "listing.html", base + "manifest.json", base + NAME]))
        local = os.path.join(self.tmp, "local")
        bucket.copy_down(base, local)
        # Load from the hand-off: no request to NEMWEB at all.
        web.requests.clear()
        s1 = os.path.join(self.tmp, "s1")
        a = SimpleNamespace(store=s1, month=MONTH, tables="DISPATCHPRICE", record=os.path.join(s1, "r.json"), history=True)
        self.assertEqual(monthly.run(a, fetch=handoff.HandoffFetch(local, self.catalog, MONTH)), 0)
        self.assertEqual(web.requests, [])
        r1 = json.load(open(a.record))
        # The same month straight from NEMWEB.
        s2 = os.path.join(self.tmp, "s2")
        b = SimpleNamespace(store=s2, month=MONTH, tables="DISPATCHPRICE", record=os.path.join(s2, "r.json"), history=True)
        self.assertEqual(monthly.run(b, fetch=web), 0)
        r2 = json.load(open(b.record))
        self.assertEqual(r1["tables"], r2["tables"])
        self.assertEqual(r1["from_handoff"]["files"], 1)

    def test_first_refusal_stops_and_leaves_the_same_marker(self):
        web, bucket = web_with_month(), MemBucket()
        web.refuse.add(nemweb.HOST + FOLDER)
        rec = self.fetch(web, bucket)
        self.assertFalse(rec["complete"])
        self.assertEqual(rec["refused"]["code"], 403)
        markers = [k for k in bucket.objects if k.startswith(handoff.REFUSALS)]
        self.assertEqual(len(markers), 1)
        self.assertTrue(markers[0].endswith(f"-{MONTH}.json"))
        self.assertEqual(len(web.requests), 1, "nothing after the refusal")
        with self.assertRaises(ValueError):  # an incomplete hand-off can't be loaded
            local = os.path.join(self.tmp, "local")
            bucket.copy_down(f"{handoff.PREFIX}{MONTH}/", local)
            handoff.HandoffFetch(local, self.catalog, MONTH)

    def test_quiet_hours_stop_before_any_request_and_a_later_run_carries_on(self):
        web, bucket = web_with_month(), MemBucket()
        rec = self.fetch(web, bucket, now=datetime(2026, 12, 17, 15, 30, tzinfo=timezone.utc))  # 1:30 am Brisbane
        self.assertIn("quiet hours", rec["stopped"])
        self.assertEqual(web.requests, [])
        rec = self.fetch(web, bucket)  # after 3:45 am
        self.assertTrue(rec["complete"])
        n = len(web.requests)
        rec = self.fetch(web, bucket)  # again: the file is already there, only the listing is read
        self.assertEqual(rec["files"][0]["status"], "already in the bucket")
        self.assertTrue(rec["files"][0]["sha256"])
        self.assertEqual(len(web.requests), n + 1)

    def test_a_changed_file_is_refused_at_load(self):
        web, bucket = web_with_month(), MemBucket()
        self.fetch(web, bucket)
        local = os.path.join(self.tmp, "local")
        bucket.copy_down(f"{handoff.PREFIX}{MONTH}/", local)
        p = os.path.join(local, NAME)
        data = bytearray(open(p, "rb").read())
        data[-1] ^= 1
        open(p, "wb").write(bytes(data))
        with self.assertRaises(ValueError):
            handoff.HandoffFetch(local, self.catalog, MONTH)

    def test_quiet_hours_window(self):
        q = handoff.in_quiet_hours
        self.assertFalse(q(datetime(2026, 12, 17, 14, 49, tzinfo=timezone.utc)))  # 00:49 Brisbane
        self.assertTrue(q(datetime(2026, 12, 17, 14, 50, tzinfo=timezone.utc)))
        self.assertTrue(q(datetime(2026, 12, 17, 17, 44, tzinfo=timezone.utc)))  # 03:44
        self.assertFalse(q(datetime(2026, 12, 17, 17, 45, tzinfo=timezone.utc)))


if __name__ == "__main__":
    unittest.main()
