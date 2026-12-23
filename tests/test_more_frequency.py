"""The frequency services' prices from July 2009 (scripts/display/more/frequency.py) and the tool that gives them, on made-up records."""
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
from display.more import frequency  # noqa: E402

NOW = datetime(2026, 12, 22, 22, tzinfo=timezone.utc)
OLD = [c for k, c in frequency.SERVICES.items() if not k.endswith("1_second")]


def make(root: str) -> None:
    import duckdb

    con = duckdb.connect()

    def write(sql: str, part: str, name: str = "data.parquet") -> None:
        path = os.path.join(root, "parquet", "DISPATCHPRICE", "version=1", part, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    def month(first: str, days: int, cols: list[str], value: str = "i % 288", iv: int = 0, changed: str = "2026-12-01", where: str = "true", region: str = "SA1") -> str:
        return (f"SELECT TIMESTAMP '{first} 00:05:00' + INTERVAL (i * 5) MINUTE AS SETTLEMENTDATE, '{region}' AS REGIONID, {iv} AS INTERVENTION, 50.0 AS RRP, "
                f"{', '.join(f'CAST({value} AS DOUBLE) AS {c}' for c in cols)}, TIMESTAMP '{changed}' AS LASTCHANGED FROM range({days} * 288) r(i) WHERE {where}")

    # July 2009: no 1 second columns; an interval missing, one with an intervention run and one corrected later.
    write(" UNION ALL ".join([month("2009-07-01", 31, OLD, where="i <> 5"), month("2009-07-01", 31, OLD, "999", 1, where="i = 7"), month("2009-07-01", 31, OLD, "0.123456789", changed="2026-12-02", where="i = 9")]), "month=2009-07")
    # October 2023: the 1 second columns hold figures from before the services began.
    write(month("2023-10-01", 31, list(frequency.SERVICES.values())), "month=2023-10")
    # A month still going: two whole days from the day bundles, and an early copy of the third, which has no prices for the services.
    write(month("2026-12-01", 2, list(frequency.SERVICES.values())), "month=2026-12", "day-2026-12-01__x.parquet")
    write("SELECT TIMESTAMP '2026-12-03 00:05:00' AS SETTLEMENTDATE, 'SA1' AS REGIONID, 0 AS INTERVENTION, 50.0 AS RRP, TIMESTAMP '2027-01-01' AS LASTCHANGED", "month=2026-12", "day-2026-12-03__provisional__x.parquet")


class Frequency(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw = os.path.join(cls.tmp.name, "raw")
        make(raw)
        cls.aemo, cls.bucket, cls.log = r2.LocalBucket(raw), r2.LocalBucket(os.path.join(cls.tmp.name, "site")), io.StringIO()
        with redirect_stdout(cls.log):
            for words in (["build", "2009-07", "2009-07"], ["build", "2023-10"], ["build", "2026-12"]):
                frequency.run(cls.ctx(*words))
        cls.get = lambda k: json.loads(cls.bucket.get_bytes(k))

    @classmethod
    def ctx(cls, *words, shard=(0, 1)):
        return more.Context(list(words), shard, os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"), cls.aemo, more.Site(cls.bucket, frequency.PREFIX))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_an_old_month(self):
        d = type(self).get("frequency/sa/2009-07.json")
        p = d["prices"]
        self.assertEqual((d["region"], d["days"], len(p), {len(v) for v in p.values()}), ("SA1", 31, 10, {31 * 288}))
        self.assertEqual(p["raise_6_second"][:10], [0, 1, 2, 3, 4, None, 6, 7, 8, 0.12346], "missing is null; the pricing run; the newest copy")
        self.assertEqual(p["raise_6_second"][287:289], [287, 0], "the 5 minutes ending midnight close the day")
        self.assertEqual(set(p["raise_1_second"]) | set(p["lower_1_second"]), {None})
        self.assertIn("lower_1_second 0", self.log.getvalue())

    def test_the_year_of_days(self):
        y = type(self).get("frequency/sa/2009.json")
        self.assertEqual((len(y["dates"]), y["held"]["raise_6_second"][:2], y["held"]["raise_1_second"][0]), (31, [287, 288], 0))
        self.assertEqual((y["average"]["lower_regulation"][1], y["highest"]["lower_regulation"][1], y["average"]["raise_1_second"][1]), (143.5, 287, None))

    def test_one_second_services_begin_in_october_2023(self):
        p = type(self).get("frequency/sa/2023-10.json")["prices"]
        self.assertEqual((p["raise_1_second"][8 * 288 - 1], p["raise_1_second"][8 * 288], p["raise_1_second"][8 * 288 + 1], p["raise_6_second"][1]), (None, 0, 1, 1))

    def test_a_month_still_going_stops_at_its_newest_full_record(self):
        d = type(self).get("frequency/sa/2026-12.json")
        self.assertEqual((d["days"], len(d["prices"]["raise_6_second"])), (2, 2 * 288))
        self.assertEqual(type(self).get("frequency/sa/2026.json")["dates"], ["2026-12-01", "2026-12-02"])

    def test_names_words_and_shares(self):
        for k in self.bucket.list(""):
            self.assertRegex(k, build.SITE_KEYS)
        for words in ([], ["look"], ["build", "2009"], ["build", "2009-07", "2009-08", "2009-09"]):
            with self.assertRaises(SystemExit):
                frequency.run(self.ctx(*words))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(frequency.run(self.ctx("build", shard=(17, 18))), "1 months", "the last share has the first year")

    def test_a_later_run_keeps_the_year_s_other_months(self):
        with tempfile.TemporaryDirectory() as t:
            site = r2.LocalBucket(t)
            foot, got = {}, lambda v: {f"2026-{v:02d}-01": {k: (1.0, 2.0, 288) for k in frequency.SERVICES}}
            ctx = more.Context([], (0, 1), t, t, None, more.Site(site, frequency.PREFIX))
            frequency.write_year(ctx, "sa", "2026", {"2026-01": got(1)}, foot)
            frequency.write_year(ctx, "sa", "2026", {"2026-02": got(2)}, foot)
            self.assertEqual(json.loads(site.get_bytes("frequency/sa/2026.json"))["dates"], ["2026-01-01", "2026-02-01"])


if __name__ == "__main__":
    unittest.main()
