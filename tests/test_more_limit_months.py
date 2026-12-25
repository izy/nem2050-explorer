"""How often each limit bound over a month, and each unit's loss factors (scripts/display/more/limit_months.py, losses.py)."""
import json
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from aemo import r2  # noqa: E402
from display import more  # noqa: E402
from display.more import limit_months, losses  # noqa: E402

NOW = datetime(2026, 11, 3, 22, tzinfo=timezone.utc)   # 8 am on 4 November 2026, NEM time


class Limits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.bucket = r2.LocalBucket(os.path.join(cls.tmp.name, "site"))
        words = lambda x: [["N>>LINE", f"{x} words", "Thermal", "Trip of a line"], ["F_I+R6", "Raise 6 sec", "FCAS", None], ["N>>LINE", f"{x} new words", "Thermal", "Trip of a line"]]  # noqa: E731
        # Day 1: the line binds in 3 intervals, once broken; its second version in the last. Day 2: once, and the service in one.
        one = [[[0, 10.0, 100, 100]], None, [[0, -40.0, 100, 101, 1.0], [1, 5.0, 1, 1]], [[2, 1.0, 90, 90], [0, 1.0, 100, 100]]] + [None] * 284
        two = [[[0, 2.5, 100, 100]], [[1, 5.0, 1, 1]]] + [[]] * 286
        for d, rows in (("2026-11-01", one), ("2026-11-03", two)):
            cls.bucket.put_bytes(f"constraints/{d}.json", json.dumps({"constraints": words(d), "intervals": rows}).encode())
        cls.said = limit_months.month(cls.ctx(limit_months), "2026-11", NOW)
        cls.doc = json.loads(cls.bucket.get_bytes("limits/2026-11.json"))

    @classmethod
    def ctx(cls, mod, *words):
        return more.Context(list(words), (0, 1), os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"), None, more.Site(cls.bucket, mod.PREFIX))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_a_month_of_limits(self):
        d = self.doc
        self.assertEqual((self.said, d["intervals"], d["days"], d["last_day"]), (2, 5, [2, 30], "2026-11-03"))
        self.assertEqual(d["constraints"][0], ["N>>LINE", "2026-11-03 words", "Thermal", "Trip of a line", 4, 2, -26.5, -40.0, "2026-11-01 00:15", 1], "once an interval, with the newest day's words")
        self.assertEqual(d["constraints"][1][:1] + d["constraints"][1][4:], ["F_I+R6", 2, 2, 10.0, 5.0, "2026-11-01 00:15", 0])

    def test_a_month_with_nothing(self):
        self.assertEqual(limit_months.month(self.ctx(limit_months), "2026-10", NOW), 0)
        self.assertNotIn("limits/2026-10.json", self.bucket.list("limits/"))

    def test_the_words(self):
        for mod, bad in ((limit_months, ()), (limit_months, ("build", "2026")), (losses, ("look",))):
            with self.assertRaises(SystemExit):
                mod.run(self.ctx(mod, *bad))
        with mock.patch.object(limit_months, "make", side_effect=lambda ctx, months: months):
            self.assertEqual(limit_months.run(self.ctx(limit_months, "build", "2025-12", "2026-02")), ["2026-02", "2026-01", "2025-12"])


class Losses(unittest.TestCase):
    def test_the_years(self):
        rows = [("A", date(2020, 3, 1), date(2025, 7, 1), 0.95, 1.0), ("A", date(2025, 7, 1), date(2026, 2, 1), 0.91239, 1.0), ("A", date(2026, 2, 1), date(2999, 12, 31), 0.9, None),
                ("B", date(2026, 10, 5), date(2999, 12, 31), 1.02, 1.0), ("C", date(2010, 1, 1), date(2011, 1, 1), None, None)]
        y = losses.by_year(rows, date(2026, 12, 26))
        self.assertEqual(sorted(y), ["A", "B"])
        self.assertEqual((y["A"]["2019-20"], y["A"]["2024-25"], y["A"]["2025-26"], y["A"]["2026-27"]), ([0.95, 1.0], [0.95, 1.0], [0.9124, 1.0], [0.9, None]), "the one in force on 1 July")
        self.assertEqual(y["B"], {"2026-27": [1.02, 1.0]})
        self.assertEqual(max(losses.by_year(rows, date(2026, 6, 30))["A"]), "2025-26", "none for a year that hasn't begun")


if __name__ == "__main__":
    unittest.main()
