"""Estimated emissions (scripts/display/emissions.py): each unit's measured output times AEMO's emission factor for it,
by region and fuel, every 5 minutes, with each day's totals."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build, emissions  # noqa: E402


def make(root: str) -> None:
    import duckdb

    con = duckdb.connect()

    def write(sql, table, part, name="data.parquet"):
        path = os.path.join(root, "parquet", table, "version=1", part, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    write("SELECT * FROM (VALUES ('COAL1', 'G1'), ('GAS1', 'G2'), ('GAS1', 'G3'), ('WIND1', 'G4'), ('BAT1', 'G5'), ('GAS2', 'G6'), ('OIL1', 'G7')) v(DUID, GENSETID), "
          "(SELECT TIMESTAMP '2000-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO)", "DUALLOC", "snapshot=2024-03")
    for snap, coal in (("2024-02", 0.9), ("2024-03", 1.0)):   # the coal unit's factor changes
        write(f"""SELECT * FROM (VALUES ('G1', 'Black coal', 500.0, {coal}), ('G2', 'Natural Gas (Pipeline)', 100.0, 0.4), ('G3', 'Natural Gas (Pipeline)', 300.0, 0.6),
                  ('G4', 'Wind', 100.0, 0.0), ('G5', 'Battery Storage', 100.0, 0.5), ('G6', 'Natural Gas (Pipeline)', 50.0, NULL), ('G7', 'Diesel oil', 50.0, {'1.2' if snap == '2024-03' else 'NULL'}))
                  v(GENSETID, CO2E_ENERGY_SOURCE, REGISTEREDCAPACITY, CO2E_EMISSIONS_FACTOR)""", "GENUNITS", f"snapshot={snap}")
    write("SELECT 'G1' AS GENSETID, 500.0 AS REGISTEREDCAPACITY", "GENUNITS", "snapshot=2023-12")
    write("""SELECT DUID, REGIONID, DISPATCHTYPE, TIMESTAMP '2000-01-01' AS START_DATE, TIMESTAMP '2999-12-31' AS END_DATE
             FROM (VALUES ('COAL1', 'NSW1', 'GENERATOR'), ('GAS1', 'SA1', 'GENERATOR'), ('GAS2', 'SA1', 'GENERATOR'), ('WIND1', 'SA1', 'GENERATOR'),
                          ('BAT1', 'SA1', 'BIDIRECTIONAL'), ('OIL1', 'SA1', 'GENERATOR'), ('PUMP1', 'NSW1', 'LOAD')) v(DUID, REGIONID, DISPATCHTYPE)""",
          "DUDETAILSUMMARY", "snapshot=2024-03")
    for m in ("2024-01", "2024-02", "2024-03"):
        write(f"""SELECT TIMESTAMP '{m}-01 00:00:00' + INTERVAL ((i + 1) * 5) MINUTE AS SETTLEMENTDATE, DUID, mw AS SCADAVALUE, TIMESTAMP '2024-04-01' AS LASTCHANGED
                  FROM range(576) r(i), (VALUES ('COAL1', 400.0), ('GAS1', 100.0), ('WIND1', 50.0), ('BAT1', 80.0), ('GAS2', 10.0), ('OIL1', 5.0), ('PUMP1', 200.0)) v(DUID, mw)""",
              "DISPATCH_UNIT_SCADA", f"month={m}")
    # Two intervals on 2 March when AEMO's records hold one unit only.
    src = os.path.join(root, "parquet", "DISPATCH_UNIT_SCADA", "version=1", "month=2024-03", "data.parquet")
    con.execute(f"CREATE TABLE keep AS SELECT * FROM '{src}' WHERE NOT (SETTLEMENTDATE IN (TIMESTAMP '2024-03-02 13:30:00', TIMESTAMP '2024-03-02 13:35:00') AND DUID <> 'WIND1')")
    con.execute(f"COPY keep TO '{src}' (FORMAT parquet)")
    # An older copy of one reading, and a reading below zero (power the station draws), which mustn't count.
    write("SELECT TIMESTAMP '2024-03-01 12:00:00' AS SETTLEMENTDATE, 'COAL1' AS DUID, 9999.0 AS SCADAVALUE, TIMESTAMP '2024-03-02' AS LASTCHANGED "
          "UNION ALL SELECT TIMESTAMP '2024-03-01 12:05:00', 'COAL1', -20.0, TIMESTAMP '2024-04-02'", "DISPATCH_UNIT_SCADA", "month=2024-03", "older.parquet")


class Emissions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw = os.path.join(cls.tmp.name, "raw")
        make(raw)
        cls.read = r2.LocalBucket(raw)
        cls.site = r2.LocalBucket(os.path.join(cls.tmp.name, "site"))
        cls.args = (os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"))
        cls.rec = emissions.run(cls.read, cls.site, *cls.args)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def doc(self, key):
        return json.loads(self.site.get_bytes(key))

    def test_the_names_are_allowed(self):
        for k in self.site.list(""):
            self.assertRegex(k, build.SITE_KEYS)

    def test_every_interval(self):
        d = self.doc("emissions/nsw/2024-03.json")
        self.assertEqual((len(d["coal"]), d["coal"][0], d["coal"][143], d["coal"][144], d["coal"][576]), (31 * 288, 372.0, 372.0, 0.0, None),
                         "the newest copy counts; a reading below zero is no output; no reading is null, not zero")
        s = self.doc("emissions/sa/2024-03.json")
        # GAS1: 100 MW less 2% own use at 0.55 (two sets' factors weighted by capacity). GAS2 (10 MW): no factor in March, none newer.
        self.assertEqual((s["gas"][0], s["other"][0], s["coal"][0], s["sent_out_mw"][0]), (53.9, 5.9, 0.0, 163),
                         "own use taken off fuelled stations only; batteries never counted")
        self.assertEqual(len(d["sent_out_mw"]), 31 * 288)

    def test_a_gap_in_aemo_s_records_is_no_figure(self):
        d, s = self.doc("emissions/sa/2024-03.json"), self.doc("emissions/nsw/2024-03.json")
        self.assertEqual([d["gas"][288 + i] for i in (160, 161, 162, 163)], [53.9, None, None, 53.9], "a few units only: null, never zero")
        self.assertEqual((d["sent_out_mw"][288 + 161], s["coal"][288 + 161]), (None, None))
        y = self.doc("summary/emissions/sa/2024.json")
        self.assertEqual(y["intervals"][y["dates"].index("2024-03-02")], 286)
        self.assertEqual(self.rec["thin_intervals"], 2)

    def test_the_factor_in_force(self):
        self.assertEqual(self.doc("emissions/nsw/2024-02.json")["coal"][0], 334.8, "February's factor, not March's")
        self.assertEqual(self.doc("emissions/sa/2024-02.json")["other"][0], 5.9, "no factor in February's table: the newest one's")
        jan = self.doc("emissions/nsw/2024-01.json")
        self.assertEqual((jan["coal"][0], jan["factors_from"]), (334.8, "2024-02"), "before the snapshots begin: the earliest held")
        self.assertIn("before 2024-02, the earliest AEMO's tables carry", jan["method"])
        self.assertNotIn("before 2024-02", self.doc("emissions/nsw/2024-02.json")["method"])
        self.assertEqual(emissions.snapshot_order("2024-02", ["2024-01", "2024-02", "2024-03"]), ["2024-02", "2024-01", "2024-03"])
        self.assertEqual(self.rec["without_factors"], ["2023-12"], "AEMO's earliest snapshots carry no factors: never read as zero emissions")

    def test_own_use(self):
        t = emissions.own_use()
        self.assertEqual((t["BW01"], t["LYA1"], t["TORRA1"] if "TORRA1" in t else 5.0), (6.0, 9.0, 5.0))
        self.assertTrue(all(0 < v <= 10 for v in t.values()))

    def test_the_days(self):
        y = self.doc("summary/emissions/sa/2024.json")
        i = y["dates"].index("2024-03-01")
        self.assertEqual((y["gas_t"][i], y["other_t"][i], y["coal_t"][i], y["sent_out_mwh"][i], y["intervals"][i]), (1294, 141, 0, 3905, 288),
                         "batteries and pumping left out of the generation the intensity uses")
        m = self.rec["months"][-1]
        self.assertEqual((m["month"], m["mwh_no_factor"]), ("2024-03", 469), "a gas unit with no factor is reported, not hidden")

    def test_part_of_a_year_keeps_the_other_months(self):
        before = self.doc("summary/emissions/sa/2024.json")
        emissions.run(self.read, self.site, *self.args, ["2024-02"])
        after = self.doc("summary/emissions/sa/2024.json")
        self.assertEqual({k: before[k] for k in before if k != "built_at"}, {k: after[k] for k in after if k != "built_at"})

    def test_quarters_against_aemo(self):
        self.assertEqual(emissions.quarter("2025-01"), "2025-Q1")
        self.assertEqual(emissions.quarter("2025-12"), "2025-Q4")
        self.assertEqual(self.rec["against_aemo"], {}, "only quarters AEMO's reports are on hand for")


if __name__ == "__main__":
    unittest.main()
