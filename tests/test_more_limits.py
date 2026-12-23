"""The binding limits of past months (scripts/display/more/limits.py) and the tool that gives them, on made-up records."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build, constraints, more  # noqa: E402
from display.more import limits  # noqa: E402

DEFS = "SELECT * FROM (VALUES {}) v(GENCONID, EFFECTIVEDATE, VERSIONNO, DESCRIPTION, LIMITTYPE, REASON)"


def make(root: str) -> None:
    import duckdb

    con = duckdb.connect()

    def write(sql: str, table: str, part: str) -> None:
        path = os.path.join(root, "parquet", table, "version=1", part, "data.parquet")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    # The oldest layout: no version and nothing on what was dispatched.
    write("""SELECT * FROM (VALUES (TIMESTAMP '2010-02-01 00:05:00', 'LINE_A', 0, 7.0, 3.0, 0.0), (TIMESTAMP '2010-02-01 00:05:00', 'LINE_A', 1, 9.0, 9.0, 0.0),
        (TIMESTAMP '2010-02-02 00:00:00', 'LATER', 0, 5.0, -2.0, 1.5), (TIMESTAMP '2010-02-20 12:00:00', 'LINE_A', 0, 7.0, 3.0, 0.0), (TIMESTAMP '2010-02-20 12:00:00', 'UNKNOWN', 0, 7.0, 1.0, 0.0))
        v(SETTLEMENTDATE, CONSTRAINTID, INTERVENTION, RHS, MARGINALVALUE, VIOLATIONDEGREE)""", "DISPATCHCONSTRAINT", "month=2010-02")
    write("""SELECT * FROM (VALUES (TIMESTAMP '2016-05-01 00:05:00', 'LINE_A', 0, 7.0, 6.0, 3.0, 0.0, TIMESTAMP '2010-02-15', 1), (TIMESTAMP '2016-05-01 00:05:00', 'NEW_ONE', 0, 0.0, 0.0, 9.0, 0.0, TIMESTAMP '2016-04-01', 3))
        v(SETTLEMENTDATE, CONSTRAINTID, INTERVENTION, RHS, LHS, MARGINALVALUE, VIOLATIONDEGREE, GENCONID_EFFECTIVEDATE, GENCONID_VERSIONNO)""", "DISPATCHCONSTRAINT", "month=2016-05")
    write(DEFS.format("('LINE_A', TIMESTAMP '2009-01-01', 1, 'First words', 'Thermal', 'Line A'), ('NEW_ONE', TIMESTAMP '2016-04-01', 2, 'The version before', 'FCAS', NULL)"), "GENCONDATA", "snapshot=2009-07")
    write(DEFS.format("('LINE_A', TIMESTAMP '2010-02-15', 1, 'Second words', 'Thermal', 'Line A')"), "GENCONDATA", "snapshot=2010-02")
    write(DEFS.format("('LINE_A', TIMESTAMP '2020-01-01', 1, 'The newest words', 'Thermal', 'Line A'), ('LATER', TIMESTAMP '2012-01-01', 1, 'Words from 2012', NULL, NULL), ('LATER', TIMESTAMP '2020-01-01', 1, 'Words from 2020', NULL, NULL)"),
          "GENCONDATA", "snapshot=2020-01")


class Limits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw = os.path.join(cls.tmp.name, "raw")
        make(raw)
        cls.aemo, cls.bucket, cls.log = r2.LocalBucket(raw), r2.LocalBucket(os.path.join(cls.tmp.name, "site")), io.StringIO()
        cls.bucket.put_bytes("constraints/words.json", b'{"constraints":{"LINE_A":["The newest words","Thermal","Line A"]}}')
        cls.words = cls.bucket.get_bytes("constraints/words.json")
        with redirect_stdout(cls.log):
            cls.said = limits.run(cls.ctx("build"))
        cls.get = lambda k: json.loads(cls.bucket.get_bytes(k))

    @classmethod
    def ctx(cls, *words, shard=(0, 1)):
        return more.Context(list(words), shard, os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"), cls.aemo, more.Site(cls.bucket, limits.PREFIX))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_only_the_days_are_written(self):
        self.assertEqual((self.said, self.bucket.get_bytes("constraints/words.json")), ("2 months, 3 days", self.words), "today's limits keep their words")
        self.assertEqual(sorted(self.bucket.list("")), ["constraints/2010-02-01.json", "constraints/2010-02-20.json", "constraints/2016-05-01.json", "constraints/words.json"])
        for k in self.bucket.list(""):
            self.assertRegex(k, build.SITE_KEYS)

    def test_the_words_in_force_on_the_day(self):
        first, later, named = (type(self).get(f"constraints/{d}.json") for d in ("2010-02-01", "2010-02-20", "2016-05-01"))
        self.assertEqual({c[0]: c[1] for c in first["constraints"]}, {"LINE_A": "First words", "LATER": "Words from 2012"}, "none in force is held for the second: the first one after")
        self.assertEqual({c[0]: c[1] for c in later["constraints"]}, {"LINE_A": "Second words", "UNKNOWN": None})
        self.assertEqual({c[0]: c[1] for c in named["constraints"]}, {"LINE_A": "Second words", "NEW_ONE": "The version before"})

    def test_what_was_dispatched_is_null_where_the_records_lack_it(self):
        old, new = type(self).get("constraints/2010-02-01.json"), type(self).get("constraints/2016-05-01.json")
        self.assertEqual((old["intervals"][0], old["intervals"][287]), ([[0, 3.0, 7.0]], [[1, -2.0, 5.0, None, 1.5]]), "the pricing run only; the day's last interval ends at midnight")
        self.assertEqual([r[1:] for r in new["intervals"][0]], [[9.0, 0.0, 0.0], [3.0, 7.0, 6.0]], "zero dispatched is zero, not missing")
        self.assertIn("don't say what was dispatched", old["method"])
        self.assertNotIn("don't say what was dispatched", new["method"])

    def test_the_same_file_as_the_daily_build_s(self):
        with tempfile.TemporaryDirectory() as t, redirect_stdout(io.StringIO()):
            site = r2.LocalBucket(t)
            constraints.run(self.aemo, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2016-05"])
            theirs, ours = json.loads(site.get_bytes("constraints/2016-05-01.json")), type(self).get("constraints/2016-05-01.json")
        self.assertEqual(list(theirs), list(ours))
        for k in ("intervals", "units", "time", "method", "words", "source"):
            self.assertEqual(theirs[k], ours[k])

    def test_words_and_shares(self):
        for words in ([], ["words"], ["build", "2010"]):
            with self.assertRaises(SystemExit):
                limits.run(self.ctx(*words))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(limits.run(self.ctx("build", "2010-02", "2010-02", shard=(1, 2))), "0 months")


if __name__ == "__main__":
    unittest.main()
