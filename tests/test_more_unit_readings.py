"""Every unit's measured output on past days (scripts/display/more/unit_readings.py) and unit_output's answers from it, on made-up records."""
import io
import json
import os
import shutil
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
        for bad in ([], ["daily", "2011-01"], ["build", "2011"], ["build", "2012-01", "2011-01"], ["make"]):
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


JS = r"""
import fs from "node:fs"; import path from "node:path";
import { serveMcp } from "@/mcp.js";
const [root, now] = process.argv.slice(2), reads = [];
const env = { SITE: { async get(k) { reads.push(k); const f = path.join(root, k); if (!fs.existsSync(f)) return null; const t = fs.readFileSync(f, "utf8"); return { text: async () => t, body: t }; }, async head(k) { return fs.existsSync(path.join(root, k)) ? {} : null; } } };
Date.now = () => Number(now);
const out = {};
for (const [k, args] of Object.entries(JSON.parse(fs.readFileSync(0, "utf8")))) {
  reads.length = 0;
  const r = await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "unit_output", arguments: args } }) }), env, Number(now));
  const j = (await r.json()).result; out[k] = { ...(j.structuredContent || JSON.parse(j.content[0].text)), size: j.content[0].text.length, reads: [...reads] };
}
process.stdout.write(JSON.stringify(out));
"""
ASKED = {
    "old": {"unit": "er01", "date": "2011-11-01"}, "station": {"station": "eraring", "date": "2011-11-01", "start": "01:55", "end": "02:05"}, "gap": {"unit": "ER01", "date": "2011-11-02"},
    "started": {"unit": "ER01", "date": "2026-12-22"}, "small": {"unit": "TINY", "date": "2026-12-22"}, "yesterday": {"unit": "ER01", "date": "2026-12-23"}, "today": {"unit": "ER01"},
    "month": {"unit": "ER01", "from": "2011-11"}, "pair": {"station": "Eraring", "from": "2011-11-01", "to": "2011-11-02"}, "evening": {"unit": "ER01", "from": "2011-11", "start": "23:50"},
    "daily": {"unit": "ER01", "from": "2011-11", "to": "2012-02", "detail": "daily"}, "battery": {"unit": "BIG1", "from": "2011-11-01", "detail": "daily"},
    "lately": {"unit": "ER01", "from": "2026-12-20", "to": "2026-12-31", "detail": "daily"}, "lately5": {"unit": "ER01", "from": "2026-12-21", "to": "2026-12-24"},
    "today_daily": {"unit": "ER01", "detail": "daily"}, "a_day_daily": {"unit": "ER01", "date": "2011-11-01", "detail": "daily"},
    "long1": {"unit": "BIG1", "from": "2012-01-01", "to": "2012-12-31"}, "long9": {"unit": "BIG1", "from": "2012-01-01", "to": "2012-12-31", "page": 3}, "year": {"unit": "BIG1", "from": "2012-01-01", "to": "2012-12-31", "detail": "daily"},
    "x_none": {}, "x_before": {"unit": "ER01", "date": "2010-10-31"}, "x_from": {"unit": "ER01", "from": "2010-10"}, "x_after": {"unit": "ER01", "date": "2026-12-25"}, "x_both": {"unit": "ER01", "date": "2011-11-01", "from": "2011-11"},
    "x_to": {"unit": "ER01", "to": "2011-11"}, "x_year": {"unit": "ER01", "from": "2011-01-01", "to": "2012-01-02"}, "x_back": {"unit": "ER01", "from": "2011-12", "to": "2011-11"},
    "x_gone": {"unit": "GONE1", "date": "2011-11-01"}, "x_gone2": {"unit": "GONE1", "from": "2011-11", "detail": "daily"}, "x_page": {"unit": "ER01", "from": "2011-11", "page": 2}, "x_part": {"unit": "ER01", "from": "2011-11", "detail": "daily", "start": "10:00"},
    "x_no_day": {"unit": "ER01", "date": "2015-05-05"}, "x_no_days": {"unit": "ER01", "from": "2015-05"}, "x_word": {"unit": "ER01", "from": "last week"}}


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Answers(unittest.TestCase):
    """unit_output, asked of the builder's own files and the data site's collected readings."""

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            raw, site = Raw(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            site.put_bytes("live/units.json", json.dumps({"units": LIST}).encode())
            site.put_bytes("bids/units.json", json.dumps(BIDS).encode())
            one = raw.day("2011-11-01", {"ER01": "i", "PUMP1": "CASE WHEN i < 24 THEN 120 ELSE 0 END", "BIG1": "CASE WHEN i < 12 THEN -60 ELSE 30.26 END"})
            raw.write("2011-11", "month__a.parquet", f"{one} UNION ALL {raw.day('2011-11-02', {'ER01': '100'}, 'i <> 5')}")
            for m in range(1, 13):   # a leap year of one battery
                days = " UNION ALL ".join(raw.day(d, {"BIG1": "-123.4 + i"}) for d in ur.month_days(f"2012-{m:02d}"))
                raw.write(f"2012-{m:02d}", "month__a.parquet", days)
            raw.write("2026-12", "day-2026-12-21__dispatch_scada.parquet", raw.day("2026-12-21", {"ER01": "400"}))
            raw.write("2026-12", "day-2026-12-22__provisional__x.parquet", raw.day("2026-12-22", {"ER01": "410"}))
            for day, hours in (("2026-12-22", range(14, 24)), ("2026-12-23", range(24)), ("2026-12-24", range(7))):
                for h in hours:
                    site.put_bytes(f"_collect/units/{day}/{h:02d}.json", json.dumps({"date": day, "hour": h, "units": {"ER01": [500.25] * 12, "TINY": [1.11] * 12}, "updated_at": f"{day}T12:00:00Z"}).encode())
            ctx = lambda *w: more.Context(list(w), (0, 1), os.path.join(t, "store"), os.path.join(t, "out"), r2.LocalBucket(raw.root), more.Site(site, ur.PREFIX))  # noqa: E731
            with redirect_stdout(io.StringIO()):
                ur.run(ctx("build", "2010-11", "2012-12"))
                ur.daily(ctx(), NOW)
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f), os.path.join(t, "site"), str(int(NOW.timestamp() * 1000))], input=json.dumps(ASKED), capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def a(self, k):
        self.assertIn("answer", self.r[k], self.r[k].get("error"))
        return self.r[k]["answer"]

    def test_a_past_day_answers_as_today_does(self):
        a, now = self.a("old"), self.a("today")
        self.assertEqual(sorted(a), sorted(now), "the same fields as today's answer")
        self.assertEqual((a["readings"][0], a["newest"], a["readings_held"], a["so_far"], a["first_reading"]), ({"read_at": "00:00", "mw": {"ER01": 0}}, {"read_at": "23:55", "mw": {"ER01": 287}}, 288, False, "00:00"))
        self.assertEqual(a["energy_mwh"], {"ER01": {"out": 3444, "used": 0}})
        self.assertIn("as they stand now", self.r["old"]["definitions"]["method"])
        self.assertIn("first published", self.r["today"]["definitions"]["method"])
        self.assertEqual((now["readings_held"], now["newest"]["mw"], now["so_far"]), (84, {"ER01": 500.25}, True))

    def test_a_station_and_part_of_a_day(self):
        a = self.a("station")
        self.assertEqual(a["readings"], [{"read_at": "01:55", "mw": {"ER01": 23, "PUMP1": 120}, "total": -97}, {"read_at": "02:00", "mw": {"ER01": 24, "PUMP1": 0}, "total": 24}])
        self.assertEqual(self.a("gap")["readings_held"], 287)

    def test_the_day_collection_began(self):
        """22 December 2026: AEMO's records for the units they have, the readings collected from 2 pm for the others."""
        a, b, c = self.a("started"), self.a("small"), self.a("yesterday")
        self.assertEqual((a["readings_held"], a["newest"]["mw"], a["notes"]), (288, {"ER01": 410}, [ur.EARLY]))
        self.assertEqual((b["first_reading"], b["readings_held"], b["newest"]["mw"]), ("14:00", 120, {"TINY": 1.11}))
        self.assertEqual((c["readings_held"], c["newest"]["mw"]), (288, {"ER01": 500.25}), "the last month as first published")
        self.assertFalse(any(k.startswith("units/output/") for k in self.r["yesterday"]["reads"]), "no second file read where the first has the whole day")

    def test_several_days(self):
        a = self.a("month")
        self.assertEqual((a["from"], a["to"], a["pages"], a["columns"], [d["date"] for d in a["days"]]), ("2011-11-01", "2011-11-30", 1, ["read_at", "ER01"], ["2011-11-01", "2011-11-02"]))
        self.assertEqual((a["days"][0]["readings"][0], a["days"][0]["readings"][-1], len(a["days"][1]["readings"])), (["00:00", 0], ["23:55", 287], 287))
        self.assertEqual(a["whole_period"], {"ER01": {"out_mwh": 5835.7, "used_mwh": 0, "highest_mw": 287, "lowest_mw": 0, "days": 2, "first_day": "2011-11-01", "last_day": "2011-11-02", "readings_missing": 1}})
        p = self.a("pair")
        self.assertEqual((p["columns"], p["days"][0]["readings"][0], p["days"][1]["readings"][0]), (["read_at", "ER01", "PUMP1", "total"], ["00:00", 0, 120, -120], ["00:00", 100, None, 100]), "the pump has no readings at all on the 2nd")
        e = self.a("evening")
        self.assertEqual((e["days"][0]["readings"], e["days"][0]["energy_mwh"], "whole_period" in e), ([["23:50", 286], ["23:55", 287]], {"ER01": {"out": 47.8, "used": 0}}, False))

    def test_daily(self):
        a = self.a("daily")
        self.assertEqual(a["rows"], [{"date": "2011-11-01", "unit": "ER01", "out_mwh": 3444, "used_mwh": 0, "highest_mw": 287, "lowest_mw": 0},
                                     {"date": "2011-11-02", "unit": "ER01", "out_mwh": 2391.7, "used_mwh": 0, "highest_mw": 100, "lowest_mw": 100, "readings": 287}])
        self.assertEqual(self.a("battery")["rows"], [{"date": "2011-11-01", "unit": "BIG1", "out_mwh": 696.9, "used_mwh": 60, "highest_mw": 30.3, "lowest_mw": -60}])
        self.assertEqual([x["date"] for x in self.a("a_day_daily")["rows"]], ["2011-11-01"])
        self.assertEqual([(x["date"], x["readings"]) for x in self.a("today_daily")["rows"]], [("2026-12-24", 84)])

    def test_up_to_now(self):
        """AEMO's records, then yesterday and today as first published."""
        a = self.a("lately")
        self.assertEqual((a["to"], [(x["date"], x["highest_mw"], x.get("readings")) for x in a["rows"]]), ("2026-12-24", [("2026-12-21", 400, None), ("2026-12-22", 410, None), ("2026-12-23", 500.3, None), ("2026-12-24", 500.3, 84)]))
        self.assertEqual(self.r["lately"]["data_version"]["days_with_first_figures"], ["2026-12-22", "2026-12-23", "2026-12-24"])
        b = self.a("lately5")
        self.assertEqual([(d["date"], len(d["readings"])) for d in b["days"]], [("2026-12-21", 288), ("2026-12-22", 288), ("2026-12-23", 288), ("2026-12-24", 84)])
        self.assertEqual(b["notes"], [f"2026-12-22: {ur.EARLY}"])

    def test_pages_fit_and_reads_are_few(self):
        a, z = self.a("long1"), self.a("long9")
        self.assertEqual((len(a["days"]), a["pages"], a["next_page"], z["days"][0]["date"]), (10, 37, 2, "2012-01-21"))
        self.assertEqual(self.a("year")["pages"], 1)
        self.assertEqual((len(self.a("year")["rows"]), self.a("year")["whole_period"]["BIG1"]["days"]), (366, 366))
        for k, x in self.r.items():
            self.assertLess(x["size"], 62000, k)
            self.assertLess(len([y for y in x["reads"] if not y.startswith("_collect/")]), 40, k)

    def test_what_cant_be_answered_says_why(self):
        for k, want in {"x_none": "Give a unit code", "x_before": "go back to 1 November 2010", "x_from": "go back to 1 November 2010", "x_after": "hasn't happened yet", "x_both": "not both", "x_to": "Give from as well as to",
                        "x_year": "at most a year", "x_back": "no later than to", "x_gone": 'no output for the unit "GONE1" on 2011-11-01. Its bids run from 2010-11 to 2012-02.', "x_gone2": "from 2011-11-01 to 2011-11-30",
                        "x_page": "is 1 page", "x_part": "covers whole days", "x_no_day": "No readings on hand for 2015-05-05", "x_no_days": "No readings on hand from 2015-05-01 to 2015-05-31", "x_word": "YYYY-MM-DD"}.items():
            self.assertIn(want, self.r[k].get("error", ""), k)


if __name__ == "__main__":
    unittest.main()
