"""Every unit's measured output on past days (scripts/display/more/unit_readings.py) and unit_output's answers from it, on made-up records."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build, more  # noqa: E402
from display.more import unit_readings as ur  # noqa: E402

NOW = datetime(2026, 12, 23, 21, tzinfo=timezone.utc)   # 7 am on 24 December 2026, NEM time
LIST = {"ER01": ["nsw", "coal", "G"], "PUMP1": ["nsw", "hydro", "L"], "TINY": ["nsw", "other", "G"], "BIG1": ["sa", "battery", "B"], "GONE1": ["nsw", "coal", "G"]}
BIDS = {"units": {"er01": {"duid": "ER01", "station": "Eraring Power Station", "region": "NSW1", "fuel": "coal", "type": "GENERATOR", "company": "Origin", "first": "2010-11", "last": "2026-12"},
                  "big1": {"duid": "BIG1", "station": "Big Battery", "region": "SA1", "fuel": "battery", "type": "BIDIRECTIONAL", "company": "Big", "first": "2020-01", "last": "2026-12"},
                  "pump1": {"duid": "PUMP1", "station": "Eraring Power Station", "region": "NSW1", "fuel": "hydro", "type": "LOAD", "company": "Origin", "first": "2010-11", "last": "2026-12"},
                  "gone1": {"duid": "GONE1", "station": "Gone Station", "region": "NSW1", "fuel": "coal", "type": "GENERATOR", "company": "Gone", "first": "2010-11", "last": "2012-02"}}}


class Raw:
    """A made-up private bucket."""

    def __init__(self, root: str):
        import duckdb

        self.root, self.con = root, duckdb.connect()

    def write(self, month: str, name: str, rows: str) -> str:
        path = os.path.join(self.root, "parquet", ur.TABLE, "version=1", f"month={month}", name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.con.execute(f"COPY ({rows}) TO '{path}' (FORMAT parquet)")
        return path

    @staticmethod
    def day(day: str, units: dict[str, str], where: str = "true") -> str:
        """A day's readings: units, {code: MW as SQL of i, the reading's place in the day from 0}."""
        return " UNION ALL ".join(f"SELECT TIMESTAMP '{day} 00:05:00' + INTERVAL (i * 5) MINUTE AS SETTLEMENTDATE, '{u}' AS DUID, CAST({mw} AS DOUBLE) AS SCADAVALUE, "
                                  f"TIMESTAMP '{day} 12:00:00' AS LASTCHANGED FROM range(288) x(i) WHERE {where}" for u, mw in units.items())


class Readings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw = cls.raw = Raw(os.path.join(cls.tmp.name, "raw"))
        cls.aemo, cls.bucket = r2.LocalBucket(raw.root), r2.LocalBucket(os.path.join(cls.tmp.name, "site"))
        cls.bucket.put_bytes("live/units.json", json.dumps({"units": LIST}).encode())
        cls.bucket.put_bytes("bids/units.json", json.dumps(BIDS).encode())
        # November 2011: two days. ER01 climbs 1 MW a reading; on the 2nd it has a reading twice, one missing and one empty; the pump
        # runs for the first two hours; a code the site doesn't know.
        one = raw.day("2011-11-01", {"ER01": "i", "PUMP1": "CASE WHEN i < 24 THEN 120 ELSE 0 END", "TINY": "0.04", "BIG1": "CASE WHEN i < 12 THEN -60 ELSE 30.26 END", "NOBODY": "5"})
        two = raw.day("2011-11-02", {"ER01": "CASE WHEN i = 7 THEN NULL ELSE 100 END"}, "i <> 5")
        again = "SELECT TIMESTAMP '2011-11-02 00:05:00' AS SETTLEMENTDATE, 'ER01' AS DUID, 555.0 AS SCADAVALUE, TIMESTAMP '2011-11-09' AS LASTCHANGED"
        raw.write("2011-11", "month__a.parquet", f"{one} UNION ALL {two} UNION ALL {again}")
        # December 2026: the 21st in full; the 22nd from the next morning's report; the 23rd, only its first four hours.
        raw.write("2026-12", "day-2026-12-21__dispatch_scada.parquet", raw.day("2026-12-21", {"ER01": "400", "BIG1": "0"}))
        cls.early = raw.write("2026-12", "day-2026-12-22__provisional__x.parquet", raw.day("2026-12-22", {"ER01": "410", "BIG1": "-12"}))
        raw.write("2026-12", "day-2026-12-23__provisional__y.parquet", raw.day("2026-12-23", {"ER01": "420"}, "i < 48"))
        cls.log = io.StringIO()
        with redirect_stdout(cls.log):
            cls.said = ur.run(cls.ctx("build", "2010-11", "2011-12"))
        cls.get = lambda k: json.loads(cls.bucket.get_bytes(k))

    @classmethod
    def ctx(cls, *words, shard=(0, 1)):
        return more.Context(list(words), shard, os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"), cls.aemo, more.Site(cls.bucket, ur.PREFIX))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_a_day(self):
        d = type(self).get("units/output/nsw/2011-11-01.json")
        self.assertEqual((d["region"], d["date"], d["first_interval_end"]), ("NSW1", "2011-11-01", "2011-11-01T00:05"))
        self.assertEqual((d["units"]["ER01"][0], d["units"]["ER01"][287], len(d["units"]["ER01"])), (0, 287, 288), "stamped 00:05: the first of the day; midnight: the last")
        self.assertEqual(d["units"]["TINY"][0], 0, "one decimal")
        self.assertEqual(d["about"]["ER01"], {"fuel": "coal", "kind": "generator", "station": "Eraring Power Station"})
        self.assertEqual(d["about"]["TINY"], {"fuel": "other", "kind": "generator"})
        self.assertEqual(sorted(d["units"]), ["ER01", "PUMP1", "TINY"], "a code the site doesn't know is left out")
        self.assertIn("left out (1): NOBODY", type(self).log.getvalue())
        self.assertEqual(type(self).get("units/output/sa/2011-11-01.json")["units"]["BIG1"][11:13], [-60, 30.3])

    def test_missing_is_null_and_the_newest_copy_counts(self):
        a = type(self).get("units/output/nsw/2011-11-02.json")["units"]["ER01"]
        self.assertEqual((a[0], a[5], a[6], a[7], a[8]), (555, None, 100, None, 100))
        self.assertNotIn("PUMP1", type(self).get("units/output/nsw/2011-11-02.json")["units"], "a unit with no reading all day")

    def test_a_month(self):
        d = type(self).get("units/output/month/nsw/2011-11.json")
        self.assertEqual((len(d["dates"]), d["days_held"]), (30, ["2011-11-01", "2011-11-02"]))
        er, pump = d["units"]["ER01"], d["units"]["PUMP1"]
        self.assertEqual([er[k][0] for k in ur.COLUMNS], [round(sum(range(288)) / 12, 1), 0, 287, 0, 288])
        self.assertEqual([er[k][1] for k in ur.COLUMNS], [round((285 * 100 + 555) / 12, 1), 0, 555, 100, 286])
        self.assertEqual([er[k][2] for k in ur.COLUMNS], [None, None, None, None, None], "a day AEMO's records don't have")
        self.assertEqual((pump["out_mwh"][0], pump["used_mwh"][0], pump["highest_mw"][0]), (0, 240, 120))
        b = type(self).get("units/output/month/sa/2011-11.json")["units"]["BIG1"]
        self.assertEqual((b["out_mwh"][0], b["used_mwh"][0], b["lowest_mw"][0]), (round(276 * 30.3 / 12, 1), 60, -60))

    def test_the_log(self):
        said = json.loads(type(self).said)
        self.assertEqual((said["months"], said["days"], said["files"], said["repeated_or_empty"], said["days_short_of_intervals"]), (1, 2, 8, 2, 1), "a file a region a day with readings, and a month's file for each of the five regions")
        self.assertEqual(said["bytes"], sum(v for k, v in type(self).bucket.list("units/output/").items() if "2011-11" in k))
        self.assertTrue(all(build.SITE_KEYS.match(k) for k in type(self).bucket.list("units/output/")))
        self.assertFalse(any(build.SITE_KEYS.match(k) for k in ("units/output/2011-11-01.json", "units/output/month/nsw/2011-11-01.json", "units/nsw/2011-11-01.json")))

    def test_shards_share_the_months(self):
        held = {f"2020-{k:02d}": {} for k in range(1, 13)}
        got = [self.ctx("build", shard=(i, 5)).mine(sorted(held)) for i in range(5)]
        self.assertEqual(sorted(sum(got, [])), sorted(held))
        for bad in ([], ["build", "2011"], ["build", "2012-01", "2011-01"], ["make"]):
            with self.assertRaises(SystemExit):
                ur.run(self.ctx(*bad))

    def test_the_morning(self):
        c = type(self)
        with redirect_stdout(io.StringIO()):
            first = ur.daily(self.ctx(), NOW)
            self.assertEqual(first, "2 days made (1 early), 1 not whole yet, 0 units not in the list")
            d = c.get("units/output/nsw/2026-12-22.json")
            self.assertEqual((d["provisional"], d["note"], d["units"]["ER01"][0]), (True, ur.EARLY, 410))
            m = c.get("units/output/month/nsw/2026-12.json")
            self.assertEqual((m["days_held"], m["units"]["ER01"]["out_mwh"][20:23]), (["2026-12-21", "2026-12-22"], [9600, 9840, None]))
            self.assertEqual(m["provisional_days"], ["2026-12-22"])
            self.assertTrue(ur.daily(self.ctx(), NOW).startswith("0 days made"), "nothing new")
            # AEMO's full records for the 22nd replace the early ones; the 21st stays as it was.
            os.remove(c.early)
            c.raw.write("2026-12", "day-2026-12-22__dispatch_scada.parquet", c.raw.day("2026-12-22", {"ER01": "411", "TINY": "1", "BIG1": "-12"}))
            self.assertTrue(ur.daily(self.ctx(), NOW).startswith("1 days made (0 early)"))
        d, m = c.get("units/output/nsw/2026-12-22.json"), c.get("units/output/month/nsw/2026-12.json")
        self.assertEqual(("provisional" in d, "note" in d, d["units"]["ER01"][0], d["units"]["TINY"][0]), (False, False, 411, 1))
        self.assertEqual(m["provisional_days"], [])
        self.assertEqual((m["days_held"], m["units"]["ER01"]["highest_mw"][20:22], m["units"]["TINY"]["out_mwh"][20:22]), (["2026-12-21", "2026-12-22"], [400, 411], [None, 24]))

    def test_an_early_day_takes_the_readings_the_site_collected(self):
        """build.whole_units puts them in place of the next-morning report's."""
        with tempfile.TemporaryDirectory() as t:
            raw, site = Raw(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            raw.write("2026-12", "day-2026-12-22__provisional__x.parquet", raw.day("2026-12-22", {"ER01": "410"}))
            site.put_bytes("live/units.json", json.dumps({"units": LIST}).encode())
            site.put_bytes("_collect/day/2026-12-22.json", json.dumps({"held": {"scada": "1" * 288}}).encode())
            for h in range(24):
                site.put_bytes(f"_collect/units/2026-12-22/{h:02d}.json", json.dumps({"hour": h, "units": {"ER01": [410] * 12, "TINY": [h] * 12}}).encode())
            ctx = more.Context([], (0, 1), os.path.join(t, "store"), os.path.join(t, "out"), r2.LocalBucket(raw.root), more.Site(site, ur.PREFIX))
            with redirect_stdout(io.StringIO()):
                ur.daily(ctx, NOW)
            d = json.loads(site.get_bytes("units/output/nsw/2026-12-22.json"))
            self.assertEqual((d["note"], d["units"]["TINY"][11:13], d["units"]["TINY"][287]), (ur.EARLY_WHOLE, [0, 1], 23))


if __name__ == "__main__":
    unittest.main()
