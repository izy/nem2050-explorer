"""Checks on copying the AEMO store to and from the R2 bucket (scripts/aemo/r2.py), with a local folder
standing in for the bucket: placeholders, coverage files, the monthly swap across runs, the 60 GB
guard, what a push may never do, the key check, and the history mode for old table versions.
No network, no AEMO data, no keys.

Run with: python3 -m unittest discover -s tests
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from aemo import checks, daily, monthly, r2, store  # noqa: E402
from test_aemo_data import (PRICE, REGIONS, FakeNemweb, aemo_csv, daily_args, fake_with_days, intervals,  # noqa: E402
                            span, t, zipped)

NOV = span(date(2026, 11, 1), date(2026, 11, 30))


class ReadOnly(r2.LocalBucket):
    def upload(self, path, key):
        raise PermissionError("read only")

    def put_bytes(self, key, data):
        raise PermissionError("read only")

    def delete(self, keys):
        raise PermissionError("read only")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bucket = r2.LocalBucket(os.path.join(self.tmp.name, "bucket"))
        self.n = 0
        store.FETCH = None
        self.addCleanup(setattr, store, "FETCH", None)

    def fresh(self, months=None):
        """A new runner: an empty store pulled from the bucket."""
        self.n += 1
        s = os.path.join(self.tmp.name, f"run{self.n}")
        os.makedirs(s)
        r2.pull(self.bucket, s, months)
        return s

    def archive(self, web, days, version=None):
        rows = [(s, 1, r, 1, 0, 50.0, s) for d in days for s in intervals(d) for r in REGIONS]
        folder = "Data_Archive/Wholesale_Electricity/MMSDM/2026/MMSDM_2026_11/MMSDM_Historical_Data_SQLLoader/DATA/"
        name = "PUBLIC_ARCHIVE#DISPATCHPRICE#FILE01#202611010000.zip"
        web.put(folder, name, zipped({name.replace(".zip", ".CSV"): aemo_csv([t(PRICE, rows, version)])}))


class RoundTrip(Base):
    def test_daily_runs_on_a_partial_mirror(self):
        today = date(2026, 11, 20)
        web = fake_with_days(span(today - timedelta(days=7), today - timedelta(days=2)),
                             span(today - timedelta(days=8), today - timedelta(days=1)))
        s1 = self.fresh()
        self.assertEqual(daily.run(daily_args(s1), fetch=web, today=today), 0)
        out = r2.push(self.bucket, s1)
        self.assertGreater(out["uploaded"], 20)
        self.assertEqual(r2.push(self.bucket, s1)["uploaded"], 0, "a second push sends nothing new")
        Path(s1, "runs", "daily").mkdir(parents=True)
        Path(s1, "runs", "daily", "r1.json").write_text("{}")
        self.assertEqual(r2.push(self.bucket, s1)["uploaded"], 1)
        keys = self.bucket.list()
        self.assertTrue(any(k.startswith("coverage/DISPATCHPRICE/2026-11") for k in keys))
        self.assertTrue(any(k.startswith("manifest/2026-11") for k in keys))
        self.assertTrue(all(size > 0 for size in keys.values()))
        # A second runner: placeholders only, nothing downloaded but coverage and manifests.
        s2 = self.fresh(months={"2026-10", "2026-11"})
        placeholders = [f for f in store.table_files(s2, "DISPATCHPRICE") if os.path.getsize(f) == 0]
        self.assertTrue(placeholders)
        web.requests.clear()
        self.assertEqual(daily.run(daily_args(s2), fetch=web, today=today), 0, json.load(open(os.path.join(s2, "record.json")))["problems"])
        self.assertTrue(all(u.endswith("/") for u in web.requests), "a repeat on a new runner only lists folders")
        rec = json.load(open(os.path.join(s2, "record.json")))
        self.assertEqual(rec["checks"]["DISPATCHPRICE"]["complete_through"], (today - timedelta(days=3)).isoformat())
        plan = r2.plan_push(s2)
        self.assertEqual(plan.deletes, [])
        self.assertTrue(all(not k.startswith("parquet/") for _, k, _ in plan.uploads), plan.uploads)

    def test_monthly_swap_across_runners(self):
        web = fake_with_days(NOV[10:15], [])
        s1 = self.fresh()
        daily.run(daily_args(s1, days=40, sources="dispatchis"), fetch=web, today=date(2026, 11, 30))
        r2.push(self.bucket, s1)
        self.assertEqual(sum(1 for k in self.bucket.list("parquet/DISPATCHPRICE/") if "/day-" in k), 5)
        self.archive(web, NOV)
        s2 = self.fresh(months={"2026-11"})
        a = SimpleNamespace(store=s2, month="2026-11", tables="DISPATCHPRICE", record=os.path.join(s2, "m.json"))
        self.assertEqual(monthly.run(a, fetch=web), 0, json.load(open(a.record))["problems"])
        out = r2.push(self.bucket, s2)
        self.assertEqual(out["deleted"], 5)
        keys = self.bucket.list("parquet/DISPATCHPRICE/")
        self.assertEqual([k for k in keys if "/day-" in k], [])
        self.assertEqual(len([k for k in keys if "/month__" in k]), 1)
        cov = json.loads((Path(self.bucket.root) / "coverage/DISPATCHPRICE/2026-11.json").read_text())
        self.assertEqual(len(cov), 1)
        self.assertEqual(len(next(iter(cov.values()))["days"]), 30)
        # A third runner checks the month from the coverage alone.
        s3 = self.fresh(months={"2026-11"})
        problems, summary = checks.check_store(s3, ["DISPATCHPRICE"], date(2026, 11, 1), date(2026, 11, 30))
        self.assertEqual(problems, [])
        self.assertEqual(summary["DISPATCHPRICE"]["complete_through"], "2026-11-30")
        # The daily job no longer fetches November's files once the archive month is stored.
        web.requests.clear()
        daily.run(daily_args(s3, days=40, sources="dispatchis"), fetch=web, today=date(2026, 12, 3))
        fetched = [u for u in web.requests if not u.endswith("/")]
        self.assertTrue(all("2026113" in u or "202612" in u for u in fetched), fetched)

    def test_skip_if_stored(self):
        web = FakeNemweb()
        self.archive(web, NOV)
        s1 = self.fresh()
        a = SimpleNamespace(store=s1, month="2026-11", tables="DISPATCHPRICE", record=os.path.join(s1, "m.json"))
        self.assertEqual(monthly.run(a, fetch=web), 0)
        r2.push(self.bucket, s1)
        s2 = self.fresh(months={"2026-11"})
        web.requests.clear()
        b = SimpleNamespace(store=s2, month="2026-11", tables="DISPATCHPRICE", record=os.path.join(s2, "m.json"), skip_if_stored=True)
        self.assertEqual(monthly.run(b, fetch=web), 0)
        self.assertTrue(json.load(open(b.record))["skipped"])
        self.assertEqual(web.requests, [])
        # A month missing one table fetches only that table.
        from test_aemo_data import SCADA
        srows = [(x, u, 1.0, x) for d in NOV for x in intervals(d) for u in ("A", "B")]
        folder = "Data_Archive/Wholesale_Electricity/MMSDM/2026/MMSDM_2026_11/MMSDM_Historical_Data_SQLLoader/DATA/"
        sname = "PUBLIC_ARCHIVE#DISPATCH_UNIT_SCADA#FILE01#202611010000.zip"
        web.put(folder, sname, zipped({sname.replace(".zip", ".CSV"): aemo_csv([t(SCADA, srows)])}))
        web.requests.clear()
        c = SimpleNamespace(store=s2, month="2026-11", tables="DISPATCHPRICE,DISPATCH_UNIT_SCADA", record=os.path.join(s2, "m2.json"), skip_if_stored=True)
        self.assertEqual(monthly.run(c, fetch=web), 0)
        rec = json.load(open(c.record))
        self.assertEqual(rec["filled_only"], ["DISPATCH_UNIT_SCADA"])
        fetched = [u for u in web.requests if not u.endswith("/")]
        self.assertEqual(len(fetched), 1, fetched)
        self.assertIn("DISPATCH_UNIT_SCADA", fetched[0])

    def test_missing_coverage_is_rebuilt_from_the_file(self):
        web = FakeNemweb()
        self.archive(web, NOV)
        s1 = self.fresh()
        monthly.run(SimpleNamespace(store=s1, month="2026-11", tables="DISPATCHPRICE", record=""), fetch=web)
        r2.push(self.bucket, s1)
        self.bucket.delete(["coverage/DISPATCHPRICE/2026-11.json"])
        s2 = self.fresh(months={"2026-11"})
        with self.assertRaises(store.MissingCoverage):
            store.stored_day_stats(s2, "DISPATCHPRICE", "2026-11")
        store.FETCH = lambda rel, path: self.bucket.download(rel, path)
        self.assertEqual(len(store.stored_day_stats(s2, "DISPATCHPRICE", "2026-11")), 30)


class Guard(Base):
    def test_guard_refuses_growth_past_the_limit(self):
        s = self.fresh()
        os.makedirs(os.path.join(s, "raw", "x"))
        Path(s, "raw", "x", "a.zip").write_bytes(b"x" * 1000)
        plan = r2.plan_push(s)
        r2.check_guard(plan, limit=2000)
        with self.assertRaises(r2.GuardError):
            r2.check_guard(plan, limit=900)
        with self.assertRaises(r2.GuardError):
            r2.check_guard(plan, limit=2000, reserve=1500)
        with self.assertRaises(r2.GuardError):
            r2.push(self.bucket, s, limit=900)
        self.assertEqual(self.bucket.list(), {})

    def test_a_push_never_deletes_monthly_data_or_uploads_empty_files(self):
        web = FakeNemweb()
        self.archive(web, NOV)
        s1 = self.fresh()
        monthly.run(SimpleNamespace(store=s1, month="2026-11", tables="DISPATCHPRICE", record=""), fetch=web)
        r2.push(self.bucket, s1)
        s2 = self.fresh(months={"2026-11"})
        os.remove(store.table_files(s2, "DISPATCHPRICE", "2026-11", "month")[0])
        with self.assertRaises(r2.PushRefused):
            r2.plan_push(s2)
        s3 = self.fresh(months={"2026-11"})
        Path(s3, "parquet", "DISPATCHPRICE", "version=5", "month=2026-12").mkdir(parents=True)
        Path(s3, "parquet", "DISPATCHPRICE", "version=5", "month=2026-12", "day-2026-12-01__x.parquet").write_bytes(b"")
        with self.assertRaises(r2.PushRefused):
            r2.plan_push(s3)

    def test_a_standing_table_s_newest_snapshot_can_come_down_whole(self):
        with tempfile.TemporaryDirectory() as tmp:
            b = r2.LocalBucket(os.path.join(tmp, "bucket"))
            for snap in ("2026-10", "2026-11"):
                b.put_bytes(f"parquet/DUDETAILSUMMARY/version=7/snapshot={snap}/data.parquet", snap.encode())
            b.put_bytes("parquet/STATION/version=1/snapshot=2026-11/data.parquet", b"x")
            st = os.path.join(tmp, "store")
            os.makedirs(st)
            got = r2.pull(b, st, {"2024-08"}, snapshot_tables=("DUDETAILSUMMARY",))
            size = lambda *p: os.path.getsize(os.path.join(st, "parquet", *p, "data.parquet"))  # noqa: E731
            self.assertEqual((size("DUDETAILSUMMARY", "version=7", "snapshot=2026-11"), size("DUDETAILSUMMARY", "version=7", "snapshot=2026-10"),
                              size("STATION", "version=1", "snapshot=2026-11")), (7, 0, 0), "the newest whole; the rest placeholders")
            self.assertEqual(got.downloaded, ["parquet/DUDETAILSUMMARY/version=7/snapshot=2026-11/data.parquet"])
            plan = r2.plan_push(st)
            self.assertEqual((plan.uploads, plan.deletes), ([], []), "copying it down changes nothing in the bucket")


class HistoryCount(unittest.TestCase):
    def test_a_month_counts_when_every_table_it_should_have_is_stored(self):
        import aemo_r2
        from aemo import monthly as mo, schema
        full = {}
        for tname in mo.tables_for_month("2026-11"):
            kind = schema.catalog()["tables"][tname]["kind"]
            part = "month=2026-11/month__MMSDM_2026_11_0.parquet" if kind == "interval" else "snapshot=2026-11/data.parquet"
            full[f"parquet/{tname}/version=1/{part}"] = 10
        h = aemo_r2.history(full, "2026-11", "2026-10")
        self.assertEqual((h["loaded"], h["total"], h["missing"]), (1, 2, ["2026-10"]))
        partial = {k: v for k, v in full.items() if "/DISPATCHPRICE/" not in k}
        self.assertEqual(aemo_r2.history(partial, "2026-11", "2026-11")["loaded"], 0)
        # Final bids are a known gap in 2022: a month without them still counts.
        y22 = {k.replace("2026-11", "2022-06").replace("2026_11", "2022_06"): v for k, v in full.items()
               if "BIDPEROFFER_D" not in k and "BIDDAYOFFER_D" not in k and "DEMANDOPERATIONALACTUAL" not in k
               and "GENUNITS_UNIT" not in k}
        self.assertEqual(aemo_r2.history(y22, "2022-06", "2022-06")["loaded"], 1)


class DropCheck(unittest.TestCase):
    def test_tables_that_only_need_rows_have_no_drop_test(self):
        days = {f"2026-10-{d:02d}": {"rows": 6700} for d in range(1, 25)}
        days["2026-10-25"] = {"rows": 5296}
        p, _ = checks.check_table("DISPATCHCONSTRAINT", days, date(2026, 10, 25), date(2026, 10, 25), gaps=set())
        self.assertEqual(p, [])
        # Where intervals are checked, a row drop alone (interventions ending) isn't flagged; fewer units is.
        scada = {k: {**v, "intervals": 288, "units": 300} for k, v in days.items()}
        p, _ = checks.check_table("DISPATCH_UNIT_SCADA", scada, date(2026, 10, 25), date(2026, 10, 25), gaps=set())
        self.assertEqual(p, [])
        scada["2026-10-25"]["units"] = 200
        p, _ = checks.check_table("DISPATCH_UNIT_SCADA", scada, date(2026, 10, 25), date(2026, 10, 25), gaps=set())
        self.assertEqual([x["kind"] for x in p], ["units"])


class Polite(unittest.TestCase):
    def test_refusal_markers_set_the_wait_and_the_pace(self):
        import aemo_r2
        from datetime import datetime, timezone
        now = datetime(2026, 12, 17, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(aemo_r2.polite_plan([], now), (0.0, 2.0))
        recent = ["runs/backfill/refusals/20261216T235000Z-2012-06.json"]
        self.assertEqual(aemo_r2.polite_plan(recent, now), (1200.0, 8.0), "20 minutes left of the 30, then slower")
        older = ["runs/backfill/refusals/20261216T210000Z-2012-06.json"]
        self.assertEqual(aemo_r2.polite_plan(older, now), (0.0, 8.0), "no wait after 30 minutes, still slower")
        old = ["runs/backfill/refusals/20261216T100000Z-2012-06.json"]
        self.assertEqual(aemo_r2.polite_plan(old, now), (0.0, 2.0), "back to the usual pace after 6 hours")

    def test_monthly_pauses_between_files(self):
        import time as _t
        from test_aemo_data import SCADA
        web = FakeNemweb()
        rows = [(x, 1, r, 1, 0, 50.0, x) for d in NOV for x in intervals(d) for r in REGIONS]
        srows = [(x, u, 1.0, x) for d in NOV for x in intervals(d) for u in ("A", "B")]
        folder = "Data_Archive/Wholesale_Electricity/MMSDM/2026/MMSDM_2026_11/MMSDM_Historical_Data_SQLLoader/DATA/"
        for table, spec, rr in (("DISPATCHPRICE", PRICE, rows), ("DISPATCH_UNIT_SCADA", SCADA, srows)):
            name = f"PUBLIC_ARCHIVE#{table}#FILE01#202611010000.zip"
            web.put(folder, name, zipped({name.replace(".zip", ".CSV"): aemo_csv([t(spec, rr)])}))
        slept = []
        orig = _t.sleep
        monthly.time.sleep = lambda s: slept.append(s)
        try:
            with tempfile.TemporaryDirectory() as d:
                a = SimpleNamespace(store=d, month="2026-11", tables="DISPATCHPRICE,DISPATCH_UNIT_SCADA", record="", pause_seconds=2.0)
                monthly.run(a, fetch=web)
        finally:
            monthly.time.sleep = orig
        self.assertEqual(slept, [2.0], "one pause, between the two files")


class HeldElsewhere(unittest.TestCase):
    def test_only_files_the_bucket_lacks_are_listed(self):
        import aemo_r2
        cands = [{"source": "network", "file_name": "PUBLIC_NETWORK_20261209203005_1.zip", "sha256": "a"},
                 {"source": "market_notice", "file_name": "NEMITWEB1_MKTNOTICE_20261018.R145660", "sha256": "b"}]
        bucket = [{"source": "market_notice", "file_name": "NEMITWEB1_MKTNOTICE_20261018.R145660", "sha256": "b"},
                  {"source": "network", "file_name": "PUBLIC_NETWORK_20261210083006_2.zip", "sha256": "c"},
                  {"source": "network", "file_name": "PUBLIC_NETWORK_20261211083006_3.zip", "sha256": "d"}]
        out = aemo_r2.held_elsewhere(cands, bucket)
        self.assertEqual([(r["file_name"], r["newer_in_bucket"]) for r in out],
                         [("PUBLIC_NETWORK_20261209203005_1.zip", "PUBLIC_NETWORK_20261210083006_2.zip")])


class Interventions(Base):
    def test_an_interval_with_only_an_intervention_row_counts(self):
        from test_aemo_data import PRICE as _P
        web = FakeNemweb()
        rows = []
        for d in NOV:
            for x in intervals(d):
                for r in REGIONS:
                    flag = 1 if d == NOV[5] else 0  # one day: only the intervention run's rows
                    rows.append((x, 1, r, 1, flag, 50.0, x))
        folder = "Data_Archive/Wholesale_Electricity/MMSDM/2026/MMSDM_2026_11/MMSDM_Historical_Data_SQLLoader/DATA/"
        name = "PUBLIC_ARCHIVE#DISPATCHPRICE#FILE01#202611010000.zip"
        web.put(folder, name, zipped({name.replace(".zip", ".CSV"): aemo_csv([t(_P, rows)])}))
        s1 = self.fresh()
        a = SimpleNamespace(store=s1, month="2026-11", tables="DISPATCHPRICE", record=os.path.join(s1, "m.json"))
        self.assertEqual(monthly.run(a, fetch=web), 0, json.load(open(a.record))["problems"])
        r2.push(self.bucket, s1)
        # Recheck from the bucket alone: the same answer, no AEMO request.
        import aemo_r2
        web.requests.clear()
        out = aemo_r2.recheck(self.bucket, os.path.join(self.tmp.name, "re"), ["DISPATCHPRICE"], ["2026-11"])
        self.assertEqual(out["months"]["2026-11"]["problems"], [])
        self.assertEqual(out["months"]["2026-11"]["checks"]["DISPATCHPRICE"]["complete_through"], "2026-11-30")
        self.assertEqual(web.requests, [])
        self.assertTrue(all(v > 0 for v in self.bucket.list().values()), "no placeholder copied up")


class MissingIntervals(Base):
    def test_recheck_names_the_missing_intervals(self):
        from test_aemo_data import PRICE as _P
        web = FakeNemweb()
        rows = []
        for d in NOV:
            for i, x in enumerate(intervals(d)):
                for r in REGIONS:
                    if d == NOV[5] and (i in (0, 287) or (i == 100 and r == REGIONS[-1])):
                        continue  # one day lacks its first and last intervals, and one region one more
                    rows.append((x, 1, r, 1, 0, 50.0, x))
        folder = "Data_Archive/Wholesale_Electricity/MMSDM/2026/MMSDM_2026_11/MMSDM_Historical_Data_SQLLoader/DATA/"
        name = "PUBLIC_ARCHIVE#DISPATCHPRICE#FILE01#202611010000.zip"
        web.put(folder, name, zipped({name.replace(".zip", ".CSV"): aemo_csv([t(_P, rows)])}))
        s1 = self.fresh()
        a = SimpleNamespace(store=s1, month="2026-11", tables="DISPATCHPRICE", record=os.path.join(s1, "m.json"))
        monthly.run(a, fetch=web)
        r2.push(self.bucket, s1)
        import aemo_r2
        out = aemo_r2.recheck(self.bucket, os.path.join(self.tmp.name, "re"), ["DISPATCHPRICE"], ["2026-11"])
        probs = [p for p in out["months"]["2026-11"]["problems"] if p["kind"] == "intervals"]
        self.assertEqual(len(probs), 1, out["months"]["2026-11"]["problems"])
        self.assertEqual(probs[0]["day"], NOV[5].isoformat())
        self.assertEqual(probs[0]["missing"], ["00:05", f"08:25 ({REGIONS[-1]})", "24:00"])
        self.assertTrue(all(v > 0 for v in self.bucket.list().values()), "no placeholder copied up")


class MissingTradingDay(unittest.TestCase):
    def test_bids_count_from_four_am(self):
        import duckdb
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "parquet", "BIDPEROFFER_D", "version=4", "month=2026-11")
            os.makedirs(folder)
            con = duckdb.connect()
            # Trading day 5 Nov: intervals ending 04:05 on the 5th to 04:00 on the 6th; drop 04:05, 13:00 and 01:00 next day.
            con.execute("""CREATE TABLE t AS SELECT TIMESTAMP '2026-11-05 00:00:00' AS SETTLEMENTDATE, 'U1' AS DUID,
                           TIMESTAMP '2026-11-05 04:00:00' + k * INTERVAL 5 MINUTE AS INTERVAL_DATETIME, 10.0 AS MAXAVAIL
                           FROM range(1, 289) r(k) WHERE k NOT IN (1, 108, 252)""")
            con.execute(f"COPY t TO '{os.path.join(folder, 'month__x.parquet')}' (FORMAT parquet)")
            con.close()
            self.assertEqual(checks.missing_intervals(tmp, "BIDPEROFFER_D", "2026-11-05"),
                             ["04:05", "13:00", "01:00 next day"])


class Refetch(Base):
    def test_fetching_a_stored_month_again_rewrites_its_file_in_place(self):
        web = FakeNemweb()
        self.archive(web, NOV)
        s1 = self.fresh()
        a = SimpleNamespace(store=s1, month="2026-11", tables="DISPATCHPRICE", record=os.path.join(s1, "m.json"), history=True)
        self.assertEqual(monthly.run(a, fetch=web), 0)
        r2.push(self.bucket, s1)
        first = sorted(k for k in self.bucket.list("parquet/DISPATCHPRICE/"))
        s2 = self.fresh()
        r2.pull(self.bucket, s2, {"2026-11"})
        b = SimpleNamespace(store=s2, month="2026-11", tables="DISPATCHPRICE", record=os.path.join(s2, "m.json"), history=True)
        self.assertEqual(monthly.run(b, fetch=web), 0, json.load(open(b.record))["problems"])
        r2.push(self.bucket, s2)
        self.assertEqual(sorted(k for k in self.bucket.list("parquet/DISPATCHPRICE/")), first, "one month file, same name")
        self.assertTrue(all(v > 0 for v in self.bucket.list().values()), "no placeholder copied up")


class KeyCheck(Base):
    def test_key_check(self):
        ok = r2.key_check(self.bucket, ReadOnly(self.bucket.root), "t1")
        self.assertTrue(ok["ok"], ok)
        self.assertEqual(self.bucket.list("checks/"), {})
        bad = r2.key_check(self.bucket, r2.LocalBucket(self.bucket.root), "t2")
        self.assertFalse(bad["ok"])
        self.assertEqual(self.bucket.list("checks/"), {})


class History(Base):
    def test_old_version_is_typed_from_known_columns(self):
        web = FakeNemweb()
        self.archive(web, NOV, version=2)  # a version schemas.json does not list
        s = self.fresh()
        a = SimpleNamespace(store=s, month="2026-11", tables="DISPATCHPRICE", record=os.path.join(s, "m.json"), history=True)
        self.assertEqual(monthly.run(a, fetch=web), 0)
        rec = json.load(open(a.record))
        self.assertEqual(rec["surprises"], [])
        self.assertEqual(rec["new_versions"][0]["version"], 2)
        self.assertEqual(rec["new_versions"][0]["columns"]["RRP"], "DOUBLE")
        # An old version with a column we've never seen: stored, recorded with the inferred column, not a surprise.
        web2 = FakeNemweb()
        rows = [(x, 1, r, 1, 0, 50.0, x, "") for d in NOV for x in intervals(d) for r in REGIONS]
        spec = ("DISPATCH", "PRICE", 2, PRICE[3] + ["OLD_FLAG"])
        folder = "Data_Archive/Wholesale_Electricity/MMSDM/2026/MMSDM_2026_11/MMSDM_Historical_Data_SQLLoader/DATA/"
        name = "PUBLIC_ARCHIVE#DISPATCHPRICE#FILE01#202611010000.zip"
        web2.put(folder, name, zipped({name.replace(".zip", ".CSV"): aemo_csv([(spec[0], spec[1], spec[2], spec[3], rows)])}))
        s3 = os.path.join(self.tmp.name, "old")
        a3 = SimpleNamespace(store=s3, month="2026-11", tables="DISPATCHPRICE", record=os.path.join(s3, "m.json"), history=True)
        self.assertEqual(monthly.run(a3, fetch=web2), 0, json.load(open(a3.record)))
        rec3 = json.load(open(a3.record))
        self.assertEqual((rec3["surprises"], rec3["new_versions"][0]["inferred"]), ([], ["OLD_FLAG"]))
        # Without history mode (the monthly update) the same is news.
        s2 = os.path.join(self.tmp.name, "other")
        a2 = SimpleNamespace(store=s2, month="2026-11", tables="DISPATCHPRICE", record=os.path.join(s2, "m.json"))
        self.assertEqual(monthly.run(a2, fetch=web), 2)

    def test_pre_2015_table_missing_from_the_month_zip(self):
        inner = zipped({"PUBLIC_DVD_DISPATCHPRICE_201206010000.CSV": aemo_csv([t(PRICE, [])])})
        whole = zipped({"06/MMSDM_Historical_Data_SQLLoader/DATA/PUBLIC_DVD_DISPATCHPRICE_201206010000.zip": inner})
        web = FakeNemweb()
        web.put("Data_Archive/Wholesale_Electricity/MMSDM/2012/", "MMSDM_2012_06.zip", whole)
        s = self.fresh()
        a = SimpleNamespace(store=s, month="2012-06", tables="DISPATCH_UNIT_SCADA", record=os.path.join(s, "m.json"))
        code = monthly.run(a, fetch=web, fetch_range=lambda a_, b_: whole[a_:b_ + 1])
        rec = json.load(open(a.record))
        self.assertEqual(code, 2)
        self.assertEqual([p["kind"] for p in rec["problems"]], ["not in archive"], "one problem, not one per missing day")

    def test_month_level_known_gap_covers_its_days(self):
        gaps = Path(self.tmp.name, "gaps.csv")
        gaps.write_text("table,day,reason,checked_by\nDISPATCHPRICE,2026-11,test,test\n")
        old = checks.KNOWN_GAPS
        checks.KNOWN_GAPS = gaps
        self.addCleanup(setattr, checks, "KNOWN_GAPS", old)
        s = self.fresh()
        a = SimpleNamespace(store=s, month="2026-11", tables="DISPATCHPRICE", record=os.path.join(s, "m.json"))
        web = FakeNemweb()
        web.put("Data_Archive/Wholesale_Electricity/MMSDM/2026/MMSDM_2026_11/MMSDM_Historical_Data_SQLLoader/DATA/", "README.txt", b"x")
        self.assertEqual(monthly.run(a, fetch=web), 0, json.load(open(a.record))["problems"])


if __name__ == "__main__":
    unittest.main()
