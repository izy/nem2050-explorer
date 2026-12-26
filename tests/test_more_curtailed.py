"""Wind and solar farm output curtailed, state by state, every 5 minutes (scripts/display/more/curtailed.py), on made-up records."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import more  # noqa: E402
from display.more import curtailed  # noqa: E402

NOW = datetime(2024, 1, 2, 22, tzinfo=timezone.utc)   # 8 am on 3 January 2024, NEM time


def make(root: str) -> None:
    import duckdb

    con = duckdb.connect()

    def write(sql: str, table: str, part: str) -> None:
        path = os.path.join(root, "parquet", table, "version=1", part, "data.parquet")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    units = "(VALUES ('WIND1', 'G1', 'SA1', 'SEMI-SCHEDULED'), ('SOLAR1', 'G2', 'NSW1', 'SEMI-SCHEDULED'), ('OLDWIND', 'G1', 'SA1', 'NON-SCHEDULED'), ('COAL1', 'G3', 'NSW1', 'SCHEDULED')) v(DUID, GENSETID, REGIONID, SCHEDULE_TYPE)"
    write(f"SELECT DUID, GENSETID, TIMESTAMP '2000-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO FROM {units}", "DUALLOC", "snapshot=2024-01")
    write("SELECT 'WIND1' AS DUID, TIMESTAMP '2000-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO, 100.0 AS REGISTEREDCAPACITY", "DUDETAIL", "snapshot=2024-01")
    write("SELECT * FROM (VALUES ('G1', 'Wind', 100.0), ('G2', 'Solar', 50.0), ('G3', 'Black coal', 500.0)) v(GENSETID, CO2E_ENERGY_SOURCE, REGISTEREDCAPACITY)", "GENUNITS", "snapshot=2024-01")
    write(f"""SELECT DUID, REGIONID, 'S' || DUID AS STATIONID, 'GENERATOR' AS DISPATCHTYPE, NULL AS DISPATCHSUBTYPE, SCHEDULE_TYPE, TIMESTAMP '2010-01-01' AS START_DATE,
                     TIMESTAMP '2999-12-31' AS END_DATE FROM {units}""", "DUDETAILSUMMARY", "snapshot=2024-01")
    write(f"SELECT 'S' || DUID AS STATIONID, DUID AS STATIONNAME FROM {units}", "STATION", "snapshot=2024-01")
    for m, days, forecast in (("2023-12", 31, False), ("2024-01", 3, True)):
        t = f"(SELECT TIMESTAMP '{m}-01 00:05:00' + INTERVAL (i * 5) MINUTE AS t, i FROM range({days} * 288) r(i))"
        late = "TIMESTAMP '2024-01-04' AS LASTCHANGED"
        one = lambda duid, uigf, avail, target, iv=0, where="true": (  # noqa: E731
            f"SELECT t AS SETTLEMENTDATE, '{duid}' AS DUID, {iv} AS INTERVENTION, {f'{uigf} AS UIGF,' if forecast else ''} {avail} AS AVAILABILITY, {target} AS TOTALCLEARED, {late} FROM {t} WHERE {where}")
        # The wind farm could make 60 MW and is held to 30 in the first half of each day; the solar farm is cut once, in AEMO's physical run.
        write(" UNION ALL ".join([one("WIND1", "60.0", "60.0", "CASE WHEN i % 288 < 144 THEN 30.0 ELSE 60.0 END"), one("SOLAR1", "40.0", "40.0", "40.0"),
                                  one("SOLAR1", "40.0", "40.0", "20.0", 1, "i = 0"), one("SOLAR1", "40.0", "40.0", "10.0", 0, "i = 7"), one("OLDWIND", "NULL::DOUBLE", "20.0", "0.0"), one("COAL1", "NULL::DOUBLE", "300.0", "300.0")]),
              "DISPATCHLOAD", f"month={m}")
        write(f"""SELECT t AS SETTLEMENTDATE, r AS REGIONID, 0 AS INTERVENTION, CASE r WHEN 'SA1' THEN 60.0 ELSE 0.0 END AS SS_WIND_UIGF, CASE r WHEN 'NSW1' THEN 40.0 ELSE 0.0 END AS SS_SOLAR_UIGF,
                         CASE r WHEN 'SA1' THEN CASE WHEN i % 288 < 144 THEN 30.0 ELSE 60.0 END ELSE 0.0 END AS SS_WIND_CLEAREDMW, CASE r WHEN 'NSW1' THEN 40.0 ELSE 0.0 END AS SS_SOLAR_CLEAREDMW,
                         SS_WIND_UIGF + SS_SOLAR_UIGF AS UIGF, SS_WIND_CLEAREDMW + SS_SOLAR_CLEAREDMW - 5 AS SEMISCHEDULE_CLEAREDMW, {late}
                  FROM {t}, (VALUES ('SA1'), ('NSW1')) x(r)""", "DISPATCHREGIONSUM", f"month={m}")


class Curtailed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw = os.path.join(cls.tmp.name, "raw")
        make(raw)
        cls.aemo, cls.bucket, cls.log = r2.LocalBucket(raw), r2.LocalBucket(os.path.join(cls.tmp.name, "site")), io.StringIO()
        cls.bucket.put_bytes("day/sa/2024-01-01.json", json.dumps({"price": [-5.0] * 72 + [0] * 72 + [-5.0] * 144}).encode())   # below $0 for half the time it was held down
        with redirect_stdout(cls.log):
            curtailed.make(cls.ctx(), ["2023-12", "2024-01"], NOW)
        cls.get = lambda k: json.loads(cls.bucket.get_bytes(k))

    @classmethod
    def ctx(cls, *words):
        return more.Context(list(words), (0, 1), os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"), cls.aemo, more.Site(cls.bucket, curtailed.PREFIX))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_a_month_every_5_minutes(self):
        d = type(self).get("curtailed/sa/2024-01.json")
        self.assertEqual((len(d["wind_available"]), d["farms"]), (2 * 288, {"wind": 1, "solar": 0}), "whole days only; the non-scheduled farm isn't counted")
        self.assertEqual((d["wind_available"][0], d["wind_curtailed"][0], d["wind_curtailed"][143], d["wind_curtailed"][144]), (60.0, 30.0, 30.0, 0.0))
        self.assertNotIn("solar_available", d)
        n = type(self).get("curtailed/nsw/2024-01.json")
        self.assertEqual(n["solar_curtailed"][:2], [20.0, 0.0], "the physical run's target")
        self.assertEqual(n["solar_curtailed"][7], 0.0, "a row held twice, alike but for its target: always the larger")
        self.assertEqual(type(self).get("curtailed/sa/2023-12.json")["wind_curtailed"][0], 30.0, "before the forecast column, from the availability AEMO's records hold")

    def test_a_year(self):
        d = type(self).get("curtailed/sa/2023.json")
        self.assertEqual((len(d["dates"]), d["dates"][-1], d["intervals"][0]), (31, "2023-12-31", 288))
        self.assertEqual((d["wind_available_mwh"][0], d["wind_curtailed_mwh"][0], d["solar_available_mwh"][0]), (1440.0, 360.0, None))
        h = d["by_hour_mwh"]["2023-12"]
        self.assertEqual((h["days"], h["wind_available"][0], h["wind_curtailed"][11], h["wind_curtailed"][12]), (31, 31 * 60.0, 31 * 30.0, 0.0))

    def test_each_farm(self):
        d = type(self).get("farms/2024-01.json")
        self.assertEqual((sorted(d["farms"]), d["first_day"], d["days"]), (["SOLAR1", "WIND1"], "2024-01-01", 2))
        w = d["farms"]["WIND1"]
        self.assertEqual((w["station"], w["region"], w["fuel"], w["capacity_mw"]), ("WIND1", "sa", "wind", 100.0))
        self.assertEqual((w["intervals"], w["available"], w["curtailed"]), ([288, 288], [1440.0, 1440.0], [360.0, 360.0]))
        self.assertEqual(w["curtailed_below_0"], [180.0, None], "half of it while the price was below zero; no price on hand the next day")
        self.assertEqual(d["farms"]["SOLAR1"]["curtailed"][0], 1.7)

    def test_a_month_again_keeps_the_others(self):
        before = type(self).get("curtailed/sa/2024.json")
        with redirect_stdout(io.StringIO()):
            curtailed.make(self.ctx(), ["2024-01"], NOW)
        self.assertEqual(type(self).get("curtailed/sa/2024.json"), before)
        self.assertEqual(before["dates"], ["2024-01-01", "2024-01-02"])

    def test_looking(self):
        said = io.StringIO()
        with redirect_stdout(said):
            curtailed.run(self.ctx("look", "2023-12", "2024-01"))
        a, b = (json.loads(x) for x in said.getvalue().splitlines() if x.startswith("{"))
        self.assertEqual((a["unit_columns"]["UIGF"], b["unit_columns"]["UIGF"]), (False, True))
        self.assertEqual((a["agree"]["targets"], a["agree"]["availability"], a["agree"]["forecast"]), ("99.99%", "none held", "100.00%"), "one interval was run twice")
        self.assertEqual([a["agree"][f"wind_and_solar_{k}"] for k in ("targets", "forecast", "above_forecast")], ["0.00%", "100.00%", "0.00%"], "the targets were made 5 MW out")
        self.assertEqual((a["wind_solar_units_not_semi_scheduled"], a["state_columns"]["SS_WIND_AVAILABILITY"]), (1, "no column"))
        self.assertIn("agrees with AEMO's state totals", self.log.getvalue())

    def test_the_words(self):
        for bad in ((), ("build", "2024"), ("everything",)):
            with self.assertRaises(SystemExit):
                curtailed.run(self.ctx(*bad))


if __name__ == "__main__":
    unittest.main()
