"""How much wind and solar output was curtailed (scripts/display/curtail.py): AEMO's unconstrained forecast less
its dispatch target, for semi-scheduled wind and solar farms, by region, kind and year."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build, curtail  # noqa: E402


def make(root: str) -> None:
    import duckdb

    con = duckdb.connect()

    def write(sql: str, table: str, part: str, name: str = "data.parquet") -> None:
        path = os.path.join(root, "parquet", table, "version=1", part, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    write("SELECT * FROM (VALUES ('WIND1', 'G1'), ('SOLAR1', 'G2'), ('COAL1', 'G3')) v(DUID, GENSETID), "
          "(SELECT TIMESTAMP '2000-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO)", "DUALLOC", "snapshot=2024-03")
    write("SELECT * FROM (VALUES ('G1', 'Wind', 100.0), ('G2', 'Solar', 50.0), ('G3', 'Black coal', 500.0)) v(GENSETID, CO2E_ENERGY_SOURCE, REGISTEREDCAPACITY)",
          "GENUNITS", "snapshot=2024-03")
    write("SELECT DUID, TIMESTAMP '2000-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO, cap AS REGISTEREDCAPACITY "
          "FROM (VALUES ('WIND1', 100.0), ('SOLAR1', 50.0), ('COAL1', 500.0)) v(DUID, cap)", "DUDETAIL", "snapshot=2024-03")
    write("""SELECT DUID, REGIONID, STATIONID, 'GENERATOR' AS DISPATCHTYPE, NULL AS DISPATCHSUBTYPE, TIMESTAMP '2020-01-01' AS START_DATE,
                    TIMESTAMP '2999-12-31' AS END_DATE FROM (VALUES ('WIND1', 'SA1', 'WS'), ('SOLAR1', 'NSW1', 'SS'), ('COAL1', 'NSW1', 'CS')) v(DUID, REGIONID, STATIONID)""",
          "DUDETAILSUMMARY", "snapshot=2024-03")
    write("SELECT * FROM (VALUES ('WS', 'Windy'), ('SS', 'Sunny'), ('CS', 'Coaly')) v(STATIONID, STATIONNAME)", "STATION", "snapshot=2024-03")
    t = "SELECT TIMESTAMP '{m}-01 00:05:00' + INTERVAL (i * 5) MINUTE AS t, i FROM range(288) r(i)"
    for m in ("2021-09", "2023-12", "2024-01"):
        # The wind farm offers only 30 MW in the day's last hour (part of it out of service): not curtailment.
        rows = f"""SELECT t AS SETTLEMENTDATE, 'WIND1' AS DUID, 0 AS INTERVENTION, 60.0 AS UIGF, CASE WHEN i < 144 THEN 60.0 ELSE 30.0 END AS TOTALCLEARED,
                          CASE WHEN i >= 276 THEN 30.0 END AS AVAILABILITY, TIMESTAMP '2024-03-01' AS LASTCHANGED FROM ({t.format(m=m)})
                   UNION ALL SELECT t, 'SOLAR1', 0, 40.0, 40.0, 40.0, TIMESTAMP '2024-03-01' FROM ({t.format(m=m)})
                   UNION ALL SELECT t, 'COAL1', 0, NULL, 300.0, 300.0, TIMESTAMP '2024-03-01' FROM ({t.format(m=m)})
                   UNION ALL SELECT t, 'SOLAR1', 1, 40.0, 20.0, 40.0, TIMESTAMP '2024-03-02' FROM ({t.format(m=m)}) WHERE i = 0"""
        write(rows, "DISPATCHLOAD", f"month={m}")
    # November 2023: the forecast for part of the month only (as AEMO's column began part way through a month).
    write("SELECT TIMESTAMP '2023-11-30 00:05:00' + INTERVAL (i * 5) MINUTE AS SETTLEMENTDATE, 'WIND1' AS DUID, 0 AS INTERVENTION, "
          "60.0 AS UIGF, 60.0 AS TOTALCLEARED, TIMESTAMP '2024-03-01' AS LASTCHANGED FROM range(100) r(i)", "DISPATCHLOAD", "month=2023-11")
    # An older copy of one interval, which mustn't count.
    write("SELECT TIMESTAMP '2024-01-01 12:00:00' AS SETTLEMENTDATE, 'SOLAR1' AS DUID, 0 AS INTERVENTION, 40.0 AS UIGF, 0.0 AS TOTALCLEARED, "
          "TIMESTAMP '2024-02-01' AS LASTCHANGED", "DISPATCHLOAD", "month=2024-01", "older.parquet")


class Curtailment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw = os.path.join(cls.tmp.name, "raw")
        make(raw)
        cls.site = r2.LocalBucket(os.path.join(cls.tmp.name, "site"))
        cls.rec = curtail.run(r2.LocalBucket(raw), cls.site, os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"))
        cls.doc = json.loads(cls.site.get_bytes("record/curtailment.json"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_file(self):
        self.assertRegex("record/curtailment.json", build.SITE_KEYS)
        self.assertEqual((self.doc["first_month"], self.doc["last_month"]), ("2023-12", "2024-01"),
                         "from October 2021 only, and a first month the forecast covers only part of is left out")
        self.assertIn("total curtailment", self.doc["method"])
        self.assertIn("(December 2023)", self.doc["method"], "the first month with the forecast, in words")
        self.assertEqual(self.doc["by_year"]["2024"]["_to"], "2024-01-01", "the last day each period covers")
        self.assertEqual(sorted(self.doc["nem_by_month"]), ["2023-12", "2024-01"])
        self.assertEqual(self.doc["nem_by_month"]["2024-01"]["NEM"]["wind"]["curtailed_pct"], round(100 * 30 * 132 / (60 * 276 + 30 * 12), 1))
        self.assertIn("didn't offer", self.doc["method"])

    def test_forecast_less_target(self):
        y = self.doc["by_year"]["2024"]
        avail, curt = 60 * 276 + 30 * 12, 30 * (144 - 12)
        self.assertEqual(y["SA1"]["wind"], {"available_gwh": round(avail / 12 / 1000, 1), "curtailed_gwh": round(curt / 12 / 1000, 1),
                                            "curtailed_pct": round(100 * curt / avail, 1), "farms": 1},
                         "what it could have produced: the forecast, or what it offered where that was lower")
        self.assertEqual(y["NSW1"]["solar"]["curtailed_pct"], round(100 * 20 / (40 * 288), 1),
                         "one interval's target from AEMO's physical (intervention) run; the older copy doesn't count")
        self.assertNotIn("coal", y["NSW1"], "no forecast for coal")
        self.assertEqual(y["NEM"]["wind"]["curtailed_pct"], round(100 * curt / avail, 1))
        self.assertEqual(self.doc["by_financial_year"]["2023-24"]["_months"], 2)

    def test_months_are_read_and_removed(self):
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "store", "parquet", "DISPATCHLOAD")))


if __name__ == "__main__":
    unittest.main()
