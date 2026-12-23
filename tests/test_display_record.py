"""The record for the reality check (view 8): what was built each year, how often each kind of plant runs,
and which units have stopped, from AEMO's registration and each unit's measured output."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build, record  # noqa: E402


def make_record_raw(root: str) -> None:
    """November 2010 to August 2012 of unit output, and the registration."""
    import duckdb

    con = duckdb.connect()

    def write(sql: str, table: str, part: str, name: str = "data.parquet") -> None:
        path = os.path.join(root, "parquet", table, "version=1", part, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    # Every 5 minutes from 00:05 on 1 Nov 2010 to midnight at the end of 31 Aug 2012.
    n = (30 + 31 + 365 + 244) * 288  # November 2010 to August 2012
    t = f"SELECT TIMESTAMP '2010-11-01 00:05:00' + INTERVAL (i * 5) MINUTE AS t FROM range({n}) r(i)"
    h = "hour(t - INTERVAL 5 MINUTE)"
    rows = f"""
-- Black coal, 500 MW, 300 MW all along; brown coal, 400 MW, flat out until it stops on 15 Mar 2012
SELECT t, 'COAL1' AS d, 300.0 AS v FROM ({t})
UNION ALL SELECT t, 'COAL2', CASE WHEN t <= TIMESTAMP '2012-03-15 12:00:00' THEN 400.0 ELSE 0.0 END FROM ({t})
-- Wind, 100 MW, first sends power on 10 May 2011: 25 MW from 6 am to midnight
UNION ALL SELECT t, 'WIND1', CASE WHEN t > TIMESTAMP '2011-05-10 00:00:00' AND {h} >= 6 THEN 25.0 ELSE 0.0 END FROM ({t})
-- A battery's generating unit from 1 Feb 2012 to 15 Jun 2012, then a two-way unit at the same station from 20 Jun
UNION ALL SELECT t, 'BATG1', CASE WHEN t > TIMESTAMP '2012-02-01 00:00:00' AND t <= TIMESTAMP '2012-06-15 00:00:00' AND {h} BETWEEN 17 AND 19 THEN 10.0 ELSE 0.0 END FROM ({t})
UNION ALL SELECT t, 'BAT1', CASE WHEN t > TIMESTAMP '2012-06-20 00:00:00' AND {h} BETWEEN 17 AND 19 THEN 20.0
                                 WHEN t > TIMESTAMP '2012-06-20 00:00:00' AND {h} BETWEEN 10 AND 13 THEN -20.0 ELSE 0.0 END FROM ({t})
-- A load and a demand response unit, never counted
UNION ALL SELECT t, 'LOAD1', -50.0 FROM ({t}) WHERE t > TIMESTAMP '2012-01-01 00:00:00'
UNION ALL SELECT t, 'WDR1', 5.0 FROM ({t}) WHERE t > TIMESTAMP '2011-03-01 00:00:00'
-- A gas peaker registered long ago that first runs in February 2011: already there, not built
UNION ALL SELECT t, 'PEAK1', CASE WHEN t > TIMESTAMP '2011-02-01 00:00:00' AND {h} = 18 THEN 100.0 ELSE 0.0 END FROM ({t})"""
    new = "TIMESTAMP '2012-09-05 00:00:00'"
    write(f"""SELECT t AS SETTLEMENTDATE, d AS DUID, v AS SCADAVALUE, {new} AS LASTCHANGED, strftime(t - INTERVAL 1 MINUTE, '%Y-%m') AS m FROM ({rows})""",
          "STAGE", "all")
    stage = os.path.join(root, "parquet", "STAGE", "version=1", "all", "data.parquet")
    for (m,) in con.execute(f"SELECT DISTINCT m FROM read_parquet('{stage}') ORDER BY 1").fetchall():
        write(f"SELECT SETTLEMENTDATE, DUID, SCADAVALUE, LASTCHANGED FROM read_parquet('{stage}') WHERE m = '{m}'",
              "DISPATCH_UNIT_SCADA", f"month={m}", "month__a.parquet")
    import shutil
    shutil.rmtree(os.path.join(root, "parquet", "STAGE"))
    # An older copy of one reading, which must not count.
    write("SELECT TIMESTAMP '2011-01-15 12:00:00' AS SETTLEMENTDATE, 'COAL1' AS DUID, 999.0 AS SCADAVALUE, TIMESTAMP '2011-01-16 00:00:00' AS LASTCHANGED",
          "DISPATCH_UNIT_SCADA", "month=2011-01", "day-2011-01-15__b.parquet")
    write("""SELECT * FROM (VALUES ('COAL1', 'G1'), ('COAL2', 'G2'), ('WIND1', 'G3'), ('WIND1', 'G3B'), ('BATG1', 'G4'), ('BAT1', 'G5'), ('BAT1', 'G5B'),
                                  ('LOAD1', 'L1'), ('WDR1', 'W1'), ('PEAK1', 'P1')) v(DUID, GENSETID), (SELECT TIMESTAMP '2000-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO)""",
          "DUALLOC", "snapshot=2012-09")
    write("""SELECT * FROM (VALUES ('G1', 'Black coal', 500.0), ('G2', 'Brown coal', 400.0), ('G3', 'Wind', 60.0), ('G3B', 'Wind', 40.0),
                                  ('G4', 'Battery Storage', 50.0), ('G5', 'Battery Storage', 60.0), ('G5B', 'Battery Storage', 60.0), ('L1', '', 50.0), ('W1', '', 5.0),
                                  ('P1', 'Natural Gas (Pipeline)', 120.0))
             v(GENSETID, CO2E_ENERGY_SOURCE, REGISTEREDCAPACITY)""", "GENUNITS", "snapshot=2012-09")
    # Each unit's own registration: the two-way battery's 60 MW, which its sets above list twice; the peaker has none.
    write("""SELECT DUID, TIMESTAMP '2000-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO, cap AS REGISTEREDCAPACITY
             FROM (VALUES ('COAL1', 500.0), ('COAL2', 400.0), ('WIND1', 100.0), ('BATG1', 50.0), ('BAT1', 60.0), ('LOAD1', 50.0), ('WDR1', 5.0)) v(DUID, cap)""",
          "DUDETAIL", "snapshot=2012-09")
    # Registration: the old units from 1998 (COAL1 with a later row as well); the new ones shortly before they first run.
    write("""SELECT DUID, 'NSW1' AS REGIONID, STATIONID, DISPATCHTYPE, DISPATCHSUBTYPE, START_DATE, TIMESTAMP '2999-12-31' AS END_DATE
             FROM (VALUES ('COAL1', 'BLACK', 'GENERATOR', NULL, TIMESTAMP '1998-10-25'), ('COAL1', 'BLACK', 'GENERATOR', NULL, TIMESTAMP '2011-06-01'),
                          ('COAL2', 'BROWN', 'GENERATOR', NULL, TIMESTAMP '1998-10-25'), ('WIND1', 'WINDY', 'GENERATOR', NULL, TIMESTAMP '2011-04-20'),
                          ('BATG1', 'BAT', 'GENERATOR', NULL, TIMESTAMP '2012-01-10'), ('BAT1', 'BAT', 'BIDIRECTIONAL', NULL, TIMESTAMP '2012-06-01'),
                          ('LOAD1', 'SMELT', 'LOAD', NULL, TIMESTAMP '2011-12-01'), ('WDR1', 'DR', 'GENERATOR', 'WDR', TIMESTAMP '2011-02-01'),
                          ('PEAK1', 'PEAKS', 'GENERATOR', NULL, TIMESTAMP '1999-03-01'))
             v(DUID, STATIONID, DISPATCHTYPE, DISPATCHSUBTYPE, START_DATE)""", "DUDETAILSUMMARY", "snapshot=2012-09")
    write("""SELECT * FROM (VALUES ('BLACK', 'BLACK COAL POWER STATION'), ('BROWN', 'Brown Station'), ('WINDY', 'Windy Hill Wind Farm'),
                                  ('BAT', 'Big Battery'), ('SMELT', 'Smelter'), ('DR', 'Demand Response')) v(STATIONID, STATIONNAME)""",
          "STATION", "snapshot=2012-09")


class Record(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw = os.path.join(cls.tmp.name, "raw")
        make_record_raw(raw)
        cls.site = r2.LocalBucket(os.path.join(cls.tmp.name, "site"))
        seen, add_up = {}, record.add_up
        record.add_up = lambda *a, **k: seen.setdefault("args", a) and add_up(*a, **k)
        try:
            cls.rec = record.run(r2.LocalBucket(raw), cls.site, os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"))
        finally:
            record.add_up = add_up
        cls.inputs = seen["args"][:4]
        cls.files = {k: json.loads(cls.site.get_bytes(k)) for k in cls.site.list("")}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_files(self):
        self.assertEqual(sorted(self.files), ["ask/fleet.json", "ask/stations/2010.json", "ask/stations/2011.json", "ask/stations/2012.json",
                                              "record/built.json", "record/running.json", "record/stopped.json"])
        self.assertTrue(all(build.SITE_KEYS.match(k) for k in self.files))
        self.assertEqual(self.rec["months"], 22)
        self.assertEqual(self.files["record/running.json"]["newest_reading"], "2012-09-01T00:00")

    def test_built_each_year(self):
        b = self.files["record/built.json"]
        self.assertEqual(b["by_year"], {"2011": {"wind": 100.0}, "2012": {"battery": 60.0}},
                         "the coal units and the peaker were registered long before; the two-way battery adds 10 MW to the 50 MW unit it takes over")
        self.assertNotIn("PEAK1", {u["duid"] for u in b["units"]}, "first ran in February 2011, but registered in 1999")
        units = {u["duid"]: u for u in b["units"]}
        self.assertEqual(units["WIND1"]["first_generated"], "2011-05-10")
        self.assertEqual(units["WIND1"]["capacity_mw"], 100.0, "the unit's own registered capacity")
        self.assertEqual(units["BAT1"]["capacity_mw"], 60.0, "its set is listed twice, under two names: its own capacity, not 120 MW")
        self.assertEqual((units["BAT1"]["added_mw"], units["BAT1"]["takes_over_from"]), (10.0, ["BATG1"]))
        self.assertNotIn("LOAD1", units)
        self.assertNotIn("WDR1", units, "demand response isn't a plant")

    def test_how_often_each_kind_runs(self):
        r = self.files["record/running.json"]
        y = r["by_year"]["2011"]
        self.assertEqual((y["black_coal"]["capacity_factor_pct"], y["black_coal"]["share_of_time_generating_pct"]), (60.0, 100.0),
                         "the older copy of one reading (999 MW) doesn't count")
        self.assertEqual(y["black_coal"]["energy_gwh"], 2628.0)
        self.assertEqual((y["black_coal"]["average_capacity_mw"], y["black_coal"]["units"], y["_months"]), (500.0, 1, 12),
                         "the fleet's capacity over the year")
        self.assertEqual(y["wind"]["average_capacity_mw"], round(100 * 214 / 365, 1), "running June to December: 214 of the year's 365 days")
        self.assertEqual(y["brown_coal"]["capacity_factor_pct"], 100.0)
        self.assertEqual(y["wind"]["capacity_factor_pct"], round(100 * 25 * 0.75 / 100, 1), "full months only: June to December")
        self.assertEqual(y["wind"]["share_of_time_generating_pct"], 75.0)
        self.assertEqual(r["by_year"]["2010"]["black_coal"]["capacity_factor_pct"], 60.0, "December 2010, the first full month")
        self.assertNotIn("wind", r["by_year"]["2010"])
        fy = r["by_financial_year"]["2011-12"]
        self.assertEqual(fy["brown_coal"]["capacity_factor_pct"], 100.0, "to February 2012, the month before it stopped")
        self.assertEqual(r["by_year"]["2012"]["black_coal"]["capacity_factor_pct"], 60.0, "to August 2012, the last complete month")

    def test_gas_by_technology(self):
        g = self.files["record/running.json"]["gas_by_technology"]
        self.assertEqual(g["by_year"]["2012"]["not_listed"]["units"], 1, "the test's peaker isn't in AEMO's list")
        self.assertEqual(g["by_year"]["2012"]["not_listed"]["capacity_factor_pct"],
                         self.files["record/running.json"]["by_year"]["2012"]["gas"]["capacity_factor_pct"], "the same figures as gas together")
        self.assertEqual(g["labels"]["combined_cycle"], "Combined cycle")
        with_tech = record.add_up(*self.inputs, tech={"PEAK1": "open_cycle"})
        self.assertEqual(set(with_tech["gas_running"]["year"]["2012"]) - {"_months"}, {"open_cycle"})
        self.assertEqual(record.gas_kind("NEWPEAK", {"start": "FAST"}, {}), "fast_start", "not in the list: AEMO's start type")
        self.assertEqual(record.gas_kind("NEWGAS", {"start": "SLOW"}, {}), "not_listed")
        self.assertEqual(record.gas_kind("AGLSOM", {"start": "SLOW"}, {"AGLSOM": "open_cycle"}), "open_cycle", "the list comes first")
        tech = record.gas_technology()
        self.assertGreater(len(tech), 50)
        self.assertEqual(tech.get("AGLSOM"), "open_cycle")
        self.assertTrue(set(tech.values()) <= set(record.GAS_KINDS))

    def test_units_that_stopped(self):
        s = self.files["record/stopped.json"]["units"]
        self.assertEqual([(u["duid"], u["last_generated"]) for u in s], [("COAL2", "2012-03-15")],
                         "the battery unit taken over isn't counted as stopped")
        self.assertNotIn("first_generated", s[0], "already running when the records begin")
        self.assertIn("lives can't be worked out", self.files["record/stopped.json"]["method"])

    def test_how_often_each_station_ran_for_the_question_box(self):
        y = self.files["ask/stations/2011.json"]
        self.assertEqual((y["year"], y["intervals"], y["complete"], len(y["months"])), (2011, 365 * 288, True, 12))
        st = {s["id"]: s for s in y["stations"]}
        self.assertEqual(sorted(st), ["BAT", "BLACK", "BROWN", "PEAKS", "WINDY"], "no loads or demand response")
        self.assertEqual((st["BAT"]["n_on"], st["BAT"]["n"]), (0, 365 * 288), "readings of zero: there, but it never ran")
        self.assertEqual((st["BLACK"]["n_on"], st["BLACK"]["n"], st["BLACK"]["gwh"]), (365 * 288, 365 * 288, 2628.0),
                         "the older copy of one reading (999 MW) doesn't count")
        self.assertEqual((st["WINDY"]["name"], st["WINDY"]["region"], st["WINDY"]["kinds"]), ("Windy Hill Wind Farm", "NSW1", ["wind"]))
        self.assertEqual(st["WINDY"]["n_on"], 236 * 216, "10 May to 31 December, 6 am to midnight")
        self.assertEqual(st["PEAKS"]["n_on"], 334 * 12, "an hour a day from 1 February")
        bat = {s["id"]: s for s in self.files["ask/stations/2012.json"]["stations"]}["BAT"]
        self.assertEqual(bat["kinds"], ["battery"])
        self.assertEqual(bat["n_on"], (135 + 73) * 36, "both units at the station, charging not counted: 1 Feb to 14 Jun, 20 Jun to 31 Aug")
        self.assertFalse(self.files["ask/stations/2012.json"]["complete"])
        self.assertEqual(self.files["ask/stations/2010.json"]["months"], ["2010-11", "2010-12"])

    def test_the_fleet_from_day_to_day(self):
        f = self.files["ask/fleet.json"]["fleet"]["NSW1"]
        self.assertEqual(f["wind"], [["2011-05-10", 100.0]])
        self.assertEqual(f["brown_coal"], [["2010-11-01", 400.0], ["2012-03-16", 0.0]], "until the day after its last reading")
        self.assertEqual(f["battery"], [["2012-02-01", 50.0], ["2012-06-20", 60.0]], "the old unit until the one taking over starts")
        self.assertEqual(f["gas"], [["2011-02-01", 120.0]], "from its first reading of 1 MW or more")
        self.assertEqual(f["black_coal"], [["2010-11-01", 500.0]])

    def test_registered_capacity(self):
        import duckdb
        with tempfile.TemporaryDirectory() as root:
            for table, sql in (
                    ("DUALLOC", "SELECT DUID, GENSETID, TIMESTAMP '2018-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO FROM (VALUES ('TWICE', 'T1'), ('TWICE', 'T1 AGAIN'), "
                                "('PARTS', 'P1'), ('PARTS', 'P2'), ('SOME', 'S1'), ('NONE', 'N1'), ('NONE', 'N2'), ('ZERO', 'Z1'), ('GROWN', 'W1')) v(DUID, GENSETID)"),
                    ("GENUNITS", "SELECT * FROM (VALUES ('T1', 270.0), ('T1 AGAIN', 270.0), ('P1', 60.0), ('P2', 40.0), ('S1', 98.0), ('N1', 30.0), ('N2', 20.0), ('Z1', 80.0), "
                                 "('W1', 90.0)) v(GENSETID, REGISTEREDCAPACITY)"),
                    ("DUDETAIL", "SELECT * FROM (VALUES ('TWICE', TIMESTAMP '2018-01-01', 1, 270.0), ('PARTS', TIMESTAMP '2018-01-01', 1, 100.0), ('SOME', TIMESTAMP '2018-01-01', 1, 204.0), "
                                 "('ZERO', TIMESTAMP '2018-01-01', 1, 0.0), ('GROWN', TIMESTAMP '2018-01-01', 1, 80.0), ('GROWN', TIMESTAMP '2020-01-01', 1, 85.0), "
                                 "('GROWN', TIMESTAMP '2020-01-01', 2, 90.0), ('GROWN', TIMESTAMP '2999-01-01', 1, 95.0), ('DR', TIMESTAMP '2018-01-01', 1, 5.0)) v(DUID, EFFECTIVEDATE, VERSIONNO, REGISTEREDCAPACITY)")):
                path = os.path.join(root, "parquet", table, "version=1", "snapshot=2026-12")
                os.makedirs(path)
                duckdb.connect().execute(f"COPY ({sql}) TO '{path}/data.parquet' (FORMAT parquet)")
            want = {"TWICE": 270.0,   # its set is listed under two names: counted once
                    "PARTS": 100.0,   # two sets, each its own
                    "SOME": 204.0,    # one of its sets isn't listed
                    "NONE": 50.0,     # no registration of its own: its sets added up
                    "ZERO": 80.0,     # nor one of 0 MW
                    "GROWN": 90.0}    # the newest registration in force, not one still to come
            self.assertEqual(dict(duckdb.connect().execute(record.capacity_sql(root)).fetchall()), want, "a unit with no sets has none")
            # The statistics find it the same way.
            from display import stats
            self.assertEqual(stats.capacities(os.path.join(root, "store"), r2.LocalBucket(root)), want)

    def test_months_are_read_and_removed(self):
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "store", "parquet", "DISPATCH_UNIT_SCADA")))


if __name__ == "__main__":
    unittest.main()
