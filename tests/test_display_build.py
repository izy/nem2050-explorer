"""Checks on the data site's build (scripts/display/build.py) with made-up AEMO tables in folders standing
in for the two buckets: what a region-day file holds, which days are skipped, the status and index files,
the size guard, and the check that the public bucket holds nothing else.

Run with: python3 -m unittest discover -s tests
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build  # noqa: E402

DAY = "2026-11-15"
NOW = datetime(2026, 11, 16, 14, 0, tzinfo=timezone.utc)  # market day 2026-11-17


def make_raw(root: str) -> None:
    import duckdb

    con = duckdb.connect()

    def write(sql: str, table: str, part: str) -> None:
        path = os.path.join(root, "parquet", table, "version=1", part, "data.parquet" if part.startswith("snapshot") else "month__t.parquet")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    ivals = f"SELECT TIMESTAMP '{DAY} 00:05:00' + INTERVAL (i * 5) MINUTE AS t FROM range(288) r(i)"
    regions = "(VALUES ('NSW1', 0), ('QLD1', 1), ('SA1', 2), ('TAS1', 3), ('VIC1', 4)) v(reg, k)"
    lc = "TIMESTAMP '2026-11-20 00:00:00' AS LASTCHANGED"
    # Prices, with one intervention row that must be left out; and a NSW-only, incomplete next day.
    write(f"""SELECT t AS SETTLEMENTDATE, reg AS REGIONID, 0::BIGINT AS INTERVENTION, 100.0 + k AS RRP, {lc} FROM ({ivals}), {regions}
              UNION ALL SELECT TIMESTAMP '{DAY} 00:05:00', 'NSW1', 1, 9999.0, {lc}
              UNION ALL SELECT TIMESTAMP '2026-11-16 00:05:00' + INTERVAL (i * 5) MINUTE, 'NSW1', 0, 1.0, {lc} FROM range(100) r(i)""",
          "DISPATCHPRICE", "month=2026-11")
    write(f"""SELECT t AS SETTLEMENTDATE, reg AS REGIONID, 0::BIGINT AS INTERVENTION, 1000.0 AS TOTALDEMAND, 50.0 AS NETINTERCHANGE, {lc}
              FROM ({ivals}), {regions}
              UNION ALL SELECT TIMESTAMP '2026-11-16 00:05:00' + INTERVAL (i * 5) MINUTE, 'NSW1', 0, 1.0, 0.0, {lc} FROM range(100) r(i)""",
          "DISPATCHREGIONSUM", "month=2026-11")
    units = """(VALUES ('COAL1', 1000.0), ('WIND1', 200.0), ('BATT1', 0.0), ('PUMP1', 100.0), ('MOVER', 10.0),
                       ('GASQ', 5.0), ('GASS', 5.0), ('GAST', 5.0), ('GASV', 5.0)) u(DUID, mw)"""
    write(f"""SELECT t AS SETTLEMENTDATE, DUID,
                     CASE WHEN DUID = 'BATT1' THEN CASE WHEN (epoch(t)::BIGINT / 300) % 2 = 0 THEN 50.0 ELSE -30.0 END
                          WHEN DUID = 'WIND1' AND t = TIMESTAMP '{DAY} 00:05:00' THEN -2.0 ELSE mw END AS SCADAVALUE, {lc}
              FROM ({ivals}), {units}""", "DISPATCH_UNIT_SCADA", "month=2026-11")
    halfs = f"SELECT TIMESTAMP '{DAY} 00:30:00' + INTERVAL (i * 30) MINUTE AS t FROM range(48) r(i)"
    write(f"""SELECT t AS INTERVAL_DATETIME, reg AS REGIONID, 300.0 AS POWER, 'MEASUREMENT' AS TYPE, {lc}
              FROM ({halfs}), {regions} WHERE NOT (reg = 'NSW1' AND t = TIMESTAMP '{DAY} 12:00:00') AND reg <> 'TAS1'
              UNION ALL SELECT t, reg, 999.0, 'SATELLITE', {lc} FROM ({halfs}), {regions} WHERE reg <> 'TAS1'""",
          "ROOFTOP_PV_ACTUAL", "month=2026-11")
    far, old = "TIMESTAMP '2999-12-31 00:00:00'", "TIMESTAMP '2020-01-01 00:00:00'"
    move = f"TIMESTAMP '{DAY} 12:00:00'"
    write(f"""SELECT * FROM (VALUES
              ('COAL1', 'NSW1', 'GENERATOR', {old}, {far}), ('WIND1', 'NSW1', 'GENERATOR', {old}, {far}),
              ('BATT1', 'NSW1', 'BIDIRECTIONAL', {old}, {far}), ('PUMP1', 'NSW1', 'LOAD', {old}, {far}),
              ('MOVER', 'VIC1', 'GENERATOR', {old}, {move}), ('MOVER', 'NSW1', 'GENERATOR', {move}, {far}),
              ('GASQ', 'QLD1', 'GENERATOR', {old}, {far}), ('GASS', 'SA1', 'GENERATOR', {old}, {far}),
              ('GAST', 'TAS1', 'GENERATOR', {old}, {far}), ('GASV', 'VIC1', 'GENERATOR', {old}, {far}))
              v(DUID, REGIONID, DISPATCHTYPE, START_DATE, END_DATE)""", "DUDETAILSUMMARY", "snapshot=2026-11")
    write(f"""SELECT * FROM (VALUES
              ('COAL1', 'OLD1', {old}, 1), ('COAL1', 'G_COAL', TIMESTAMP '2024-01-01 00:00:00', 1), ('WIND1', 'G_WIND', {old}, 1),
              ('BATT1', 'G_BATT', {old}, 1), ('PUMP1', 'G_PUMP', {old}, 1), ('MOVER', 'G_HYDRO', {old}, 1),
              ('GASQ', 'G_GAS', {old}, 1), ('GASS', 'G_GAS', {old}, 1), ('GAST', 'G_GAS', {old}, 1), ('GASV', 'G_GAS', {old}, 1))
              v(DUID, GENSETID, EFFECTIVEDATE, VERSIONNO)""", "DUALLOC", "snapshot=2026-11")
    write("""SELECT * FROM (VALUES ('OLD1', 'Brown coal'), ('G_COAL', 'Black coal'), ('G_WIND', 'Wind'),
              ('G_BATT', 'Battery Storage'), ('G_PUMP', ''), ('G_HYDRO', 'Hydro'), ('G_GAS', 'Natural Gas (Pipeline)'))
              v(GENSETID, CO2E_ENERGY_SOURCE)""", "GENUNITS", "snapshot=2026-11")


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        t = cls.tmp.name
        cls.raw, cls.site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
        make_raw(cls.raw.root)
        cls.rec = build.run(cls.raw, cls.site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-11"], now=NOW)
        cls.nsw = json.loads(cls.site.get_bytes(f"day/nsw/{DAY}.json"))
        cls.vic = json.loads(cls.site.get_bytes(f"day/vic/{DAY}.json"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_complete_days_only(self):
        keys = sorted(self.site.list(""))
        self.assertEqual(keys, sorted([f"day/{r}/{DAY}.json" for r in ("nsw", "qld", "sa", "tas", "vic")] + ["index.json", "status.json"]))
        why = {(s["region"], s["day"]): s["why"] for s in self.rec["skipped"]}
        self.assertIn("100 of 288", why[("nsw", "2026-11-16")])
        self.assertEqual(self.rec["days_written"], 5)

    def test_price_demand_and_imports(self):
        n = self.nsw
        self.assertEqual((len(n["price"]), n["price"][0], n["price"][-1]), (288, 100.0, 100.0))
        self.assertEqual(json.loads(self.site.get_bytes(f"day/vic/{DAY}.json"))["price"][0], 104.0)
        self.assertEqual(set(n["demand"]), {1000.0})
        self.assertEqual(set(n["net_imports"]), {-50.0}, "net imports are AEMO's net interchange turned round")
        self.assertEqual((n["first_interval_end"], n["time"]), (f"{DAY}T00:05", build.TIME_NOTE))

    def test_output_by_fuel_charging_and_dated_registration(self):
        o = self.nsw["output"]
        self.assertEqual(set(o["coal"]), {1000.0}, "the latest DUALLOC version decides the fuel")
        self.assertEqual((o["wind"][0], o["wind"][1]), (0.0, 200.0), "small negatives aren't output")
        self.assertEqual(sorted(set(o["battery"])), [0.0, 50.0])
        self.assertEqual(sorted(set(self.nsw["charging"])), [-130.0, -100.0], "pumping and charging below zero")
        # MOVER is VIC's until 12:00 and NSW's from the interval ending 12:00 (index 143).
        self.assertEqual((o["hydro"][142], o["hydro"][143]), (0.0, 10.0))
        self.assertEqual((self.vic["output"]["hydro"][142], self.vic["output"]["hydro"][143]), (10.0, 0.0))
        self.assertEqual(set(o["gas"]) | set(o["solar"]) | set(o["other"]), {0.0})

    def test_rooftop_prefers_the_measurement_figure(self):
        r = self.nsw["rooftop_solar"]
        self.assertEqual((len(r["mw"]), r["first_interval_end"]), (48, f"{DAY}T00:30"))
        self.assertEqual(r["mw"][23], 999.0, "satellite figure only where no measurement figure exists")
        self.assertEqual(set(r["mw"][:23] + r["mw"][24:]), {300.0})

    def test_a_day_without_rooftop_solar_is_written_with_a_note(self):
        tas = json.loads(self.site.get_bytes(f"day/tas/{DAY}.json"))
        self.assertIsNone(tas["rooftop_solar"])
        self.assertIn("rooftop solar", tas["notes"][0])
        self.assertEqual(self.nsw["notes"], [])

    def test_credit_licence_and_status(self):
        self.assertIn("AEMO", self.nsw["credit"])
        self.assertIn("CC BY 4.0", self.nsw["licence"])
        status = json.loads(self.site.get_bytes("status.json"))
        self.assertEqual((status["latest_day"], status["days_written"]), (DAY, 5))
        index = json.loads(self.site.get_bytes("index.json"))
        self.assertEqual(index["regions"]["nsw"], [DAY])

    def test_every_key_fits_the_data_route(self):
        import re
        worker_rule = re.compile(r"^(?:[a-z0-9][a-z0-9-]{0,63}/){0,6}[a-z0-9][a-z0-9-]{0,63}\.(json|csv|png)$")
        for k in self.site.list(""):
            self.assertRegex(k, worker_rule)


class Guards(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.raw, self.site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
        make_raw(self.raw.root)
        self.args = (self.raw, self.site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-11"])

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_stray_file_in_the_public_bucket_fails_the_build(self):
        self.site.put_bytes("notes/stray.html", b"<script></script>")
        with self.assertRaises(SystemExit) as cm:
            build.run(*self.args, now=NOW)
        self.assertIn("notes/stray.html", str(cm.exception))

    def test_size_guard(self):
        old = build.SITE_GUARD_BYTES
        build.SITE_GUARD_BYTES = 10
        try:
            with self.assertRaises(SystemExit):
                build.run(*self.args, now=NOW)
            self.assertEqual(self.site.list(""), {}, "nothing written past the guard")
        finally:
            build.SITE_GUARD_BYTES = old

    def test_withheld_files_are_not_written(self):
        build.run(*self.args, now=NOW, held={f"day/nsw/{DAY}.json"})
        self.assertNotIn(f"day/nsw/{DAY}.json", self.site.list(""))
        self.assertIn(f"day/vic/{DAY}.json", self.site.list(""))

    def test_takedown(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import display_takedown as td
        build.run(*self.args, now=NOW)
        td.takedown(self.site, f"day/qld/{DAY}.json")
        self.assertNotIn(f"day/qld/{DAY}.json", self.site.list(""))
        for bad in ("notes/x.html", f"day/qld/{DAY}.json"):
            with self.subTest(key=bad), self.assertRaises(SystemExit):
                td.takedown(self.site, bad)

    def test_months(self):
        today = date(2026, 1, 10)
        self.assertEqual(build.months_for("recent", today), ["2025-12", "2026-01"])
        self.assertEqual(len(build.months_for("last13", today)), 13)
        self.assertEqual(build.months_for("2025-11..2026-01", today), ["2025-11", "2025-12", "2026-01"])
        with self.assertRaises(SystemExit):
            build.months_for("2026-13", today)


if __name__ == "__main__":
    unittest.main()
