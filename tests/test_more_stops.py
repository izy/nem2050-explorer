"""Coal units' sudden stops (scripts/display/more/stops.py) and AEMO's operational demand (opdemand.py), on made-up records."""
import json
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from aemo import r2  # noqa: E402
from display import more  # noqa: E402
from display.more import opdemand, stops  # noqa: E402

NOW = datetime(2026, 1, 3, 22, tzinfo=timezone.utc)   # 8 am on 4 January 2026, NEM time


class Stops(unittest.TestCase):
    def test_finding(self):
        up, off = [600] * 10, [0] * 12
        self.assertEqual(stops.find(up + off + [5] + up, 600), [(9, 1, 22)])
        self.assertEqual(stops.find(up + [250] + off + up, 600), [(9, 2, 23)], "through one reading on the way down")
        self.assertEqual(stops.find(up + [500, 400, 300, 200, 100] + off, 600), [], "a stop that ran down first")
        self.assertEqual(stops.find([350] * 10 + off, 600), [], "at under 60% of its highest")
        self.assertEqual(stops.find(up + [0, 0, 600] + up, 600), [], "two readings of nought and back: not a stop")
        self.assertEqual(stops.find(up + [None] * 3 + off, 600), [], "no readings as it went")
        self.assertEqual(stops.find(up + off, 600), [(9, 1, None)], "not back yet")

    def test_a_year(self):
        with tempfile.TemporaryDirectory() as tmp:
            bucket = r2.LocalBucket(tmp)
            about = {"C1": {"fuel": "coal", "station": "Big Coal"}, "G1": {"fuel": "gas", "station": "Gas"}, "C2": {"fuel": "coal", "station": "Small"}}
            for d, c1 in (("2025-12-30", [500] * 288), ("2025-12-31", [500] * 100 + [0] * 188), ("2026-01-01", [0] * 24 + [80] * 264), ("2026-01-02", [500] * 280 + [0] * 8)):
                bucket.put_bytes(f"units/output/nsw/{d}.json", json.dumps({"about": about, "units": {"C1": c1, "G1": [300] * 100 + [0] * 188, "C2": [10] * 288}}).encode())
            ctx = more.Context([], (0, 1), tmp, tmp, None, more.Site(bucket, stops.PREFIX))
            self.assertEqual((stops.year(ctx, 2025, NOW), stops.year(ctx, 2026, NOW)), (1, 1))
            d = json.loads(bucket.get_bytes("stops/2025.json"))
            self.assertEqual(d["stops"], [["C1", "Big Coal", "nsw", "2025-12-31 08:20", 500, 100, 5, "2026-01-01 02:05", 17.7]], "back in the new year; gas and a unit at 10 MW left out")
            self.assertEqual((d["highest"], d["units"], d["last_day"]), ({"C1": 500}, 1, "2025-12-31"))
            self.assertEqual(json.loads(bucket.get_bytes("stops/2026.json"))["stops"], [["C1", "Big Coal", "nsw", "2026-01-02 23:20", 500, 100, 5, None, None]])

    def test_the_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            for bad in ((), ("build", "2025-01"), ("all",)):
                with self.assertRaises(SystemExit):
                    stops.run(more.Context(list(bad), (0, 1), tmp, tmp, None, None))


class OperationalDemand(unittest.TestCase):
    def test_a_year_from_aemos_table(self):
        import duckdb

        with tempfile.TemporaryDirectory() as tmp:
            raw, site = os.path.join(tmp, "raw"), r2.LocalBucket(os.path.join(tmp, "site"))
            path = os.path.join(raw, "parquet", opdemand.TABLE, "version=1", "month=2025-01", "data.parquet")
            os.makedirs(os.path.dirname(path))
            duckdb.connect().execute(f"""COPY (SELECT r AS REGIONID, TIMESTAMP '2025-01-01 00:30:00' + INTERVAL (i * 30) MINUTE AS INTERVAL_DATETIME, k * 100 + i AS OPERATIONAL_DEMAND, 1 AS LASTCHANGED
                FROM range(48) x(i), (VALUES ('NSW1', 1), ('QLD1', 2), ('SA1', 3), ('TAS1', 4), ('VIC1', 5)) v(r, k)
                UNION ALL SELECT 'SA1', TIMESTAMP '2025-01-01 00:30:00', -50, 2 UNION ALL SELECT 'SA1', TIMESTAMP '2025-01-01 01:00:00', NULL, 2) TO '{path}' (FORMAT parquet)""")
            ctx = more.Context(["build"], (0, 1), os.path.join(tmp, "store"), tmp, r2.LocalBucket(raw), more.Site(site, opdemand.PREFIX))
            self.assertIn("6 files", opdemand.run(ctx))
            sa, nem = (json.loads(site.get_bytes(f"opdemand/{s}/2025.json")) for s in ("sa", "nem"))
            self.assertEqual((sa["days"], sa["a_day"], len(sa["values"]), sa["values"][0], sa["values"][47]), (1, 48, 48, -50, 347), "the newest copy; midnight's half hour belongs to the day before")
            self.assertEqual(nem["values"][0], 100 + 200 - 50 + 400 + 500)
            self.assertEqual(opdemand.daily(ctx), "nothing newer")


if __name__ == "__main__":
    unittest.main()
