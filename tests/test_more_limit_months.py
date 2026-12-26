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
        end = date(2999, 12, 31)
        rows = [("A", date(2020, 3, 1), date(2025, 7, 1), 0.95, 1.0, None, False), ("A", date(2025, 7, 1), date(2025, 9, 1), 0.91239, 1.0, None, False), ("A", date(2025, 9, 1), date(2026, 2, 1), 0.91239, 0.99, None, False), ("A", date(2026, 2, 1), end, 0.9, None, None, False),
                ("B", date(2026, 10, 5), end, 1.02, 1.0, None, False), ("C", date(2010, 1, 1), date(2011, 1, 1), None, None, None, False), ("D", date(2026, 7, 1), date(2027, 1, 5), 0.8, 1.0, None, False), ("D", date(2027, 1, 5), end, 0.7, 1.0, None, False),
                ("BAT", date(2025, 7, 1), date(2025, 9, 8), 0.9891, 1.0, 0.9708, True), ("BAT", date(2025, 9, 8), date(2026, 7, 1), 0.9899, 1.0, 0.962, True), ("BAT", date(2026, 7, 1), end, 0.9801, 1.0, 0.9686, True),
                ("HYD", date(2013, 7, 1), date(2014, 7, 1), 0.9729, 1.0, 0.9875, False)]
        y, changed = losses.by_year(rows, date(2026, 12, 26))
        self.assertEqual(sorted(y), ["A", "B", "BAT", "D", "HYD"])
        self.assertEqual((y["A"]["2019-20"], y["A"]["2024-25"], y["A"]["2025-26"], y["A"]["2026-27"]), ([0.95, 1.0], [0.95, 1.0], [0.9, None], [0.9, None]), "the last that applied in the year")
        self.assertEqual(y["BAT"], {"2025-26": [0.962, 1.0, 0.9899], "2026-27": [0.9686, 1.0, 0.9801]}, "what it sells at first, then what it draws at")
        self.assertEqual(y["HYD"], {"2013-14": [0.9729, 1.0, 0.9875]}, "a hydro station with pumps, registered as a generator: AEMO gives its two the other way round")
        self.assertEqual((y["B"], y["D"]), ({"2026-27": [1.02, 1.0]}, {"2026-27": [0.8, 1.0]}), "not one that hasn't begun")
        self.assertEqual(changed, {"A": {"2025-26": [["2025-07-01", 0.9124], ["2026-02-01", 0.9]]}, "BAT": {"2025-26": [["2025-07-01", 0.9708, 0.9891], ["2025-09-08", 0.962, 0.9899]]}})
        self.assertEqual(max(losses.by_year(rows, date(2026, 6, 30))[0]["A"]), "2025-26", "none for a year that hasn't begun")

    def test_from_aemos_registration(self):
        import duckdb

        for both in (True, False):     # a copy of the registration from before AEMO added the second factor hasn't the column
            with self.subTest(both=both), tempfile.TemporaryDirectory() as tmp:
                store, con = os.path.join(tmp, "store"), duckdb.connect()

                def write(table, sql):
                    path = os.path.join(store, "parquet", table, "version=1", "snapshot=2026-12", "data.parquet")
                    os.makedirs(os.path.dirname(path))
                    con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")
                units = "(VALUES ('BAT1', 'BIDIRECTIONAL', 0.98, 0.95, 'Battery Storage'), ('WF1', 'GENERATOR', 0.9, NULL, 'Wind')) v(DUID, kind, first, second, src)"
                write("DUDETAILSUMMARY", f"""SELECT DUID, 'SA1' AS REGIONID, 'S' || DUID AS STATIONID, kind AS DISPATCHTYPE, NULL AS DISPATCHSUBTYPE, TIMESTAMP '2026-07-01' AS START_DATE, TIMESTAMP '2999-12-31' AS END_DATE,
                    first AS TRANSMISSIONLOSSFACTOR, 1.0 AS DISTRIBUTIONLOSSFACTOR{", second AS SECONDARY_TLF" if both else ""} FROM {units}""")
                write("DUALLOC", f"SELECT DUID, DUID AS GENSETID, TIMESTAMP '2020-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO FROM {units}")
                write("GENUNITS", f"SELECT DUID AS GENSETID, src AS CO2E_ENERGY_SOURCE, 100.0 AS REGISTEREDCAPACITY FROM {units}")
                write("DUDETAIL", f"SELECT DUID, 100.0 AS REGISTEREDCAPACITY, TIMESTAMP '2020-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO FROM {units}")
                write("STATION", f"SELECT 'S' || DUID AS STATIONID, DUID || ' station' AS STATIONNAME FROM {units}")
                site = r2.LocalBucket(os.path.join(tmp, "site"))
                with mock.patch.object(losses, "standing", return_value=True), mock.patch.object(losses.build, "market_today", return_value=date(2026, 12, 26)):
                    said = losses.make(more.Context(["build"], (0, 1), store, tmp, None, more.Site(site, losses.PREFIX)))
                doc = json.loads(site.get_bytes("losses/factors.json"))
                self.assertIn("2 units", said)
                self.assertEqual({u: x["years"] for u, x in doc["units"].items()}, {"BAT1": {"2026-27": [0.95 if both else None, 1.0, 0.98]}, "WF1": {"2026-27": [0.9, 1.0]}}, "never the charging one given as the selling one")
                self.assertEqual((doc["columns"], doc["units"]["BAT1"]["type"]), (losses.COLUMNS, "BIDIRECTIONAL"))


if __name__ == "__main__":
    unittest.main()
