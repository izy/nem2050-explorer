"""Who set the price (view 6): AEMO's price-setter records counted by fuel and region the way the AER
counts them, with loads and Basslink as their own groups and the NEM as the regions averaged."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build, setters  # noqa: E402


def make_setter_raw(root: str) -> None:
    """November 2026's trading days (4:05 am on 1 Nov to 4 am on 1 Dec), every region, and the registration."""
    import duckdb

    con = duckdb.connect()

    def write(sql: str, table: str, part: str, name: str = "data.parquet") -> None:
        path = os.path.join(root, "parquet", table, "version=1", part, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    h = ("SELECT t, hour(t - INTERVAL 5 MINUTE) AS hr FROM (SELECT TIMESTAMP '2026-11-01 04:05:00' + INTERVAL (i * 5) MINUTE AS t "
         "FROM range(288 * 30) r(i))")
    rows = f"""
-- NSW: coal every interval; from 6 to 7 pm a second coal unit and a gas unit too; at 3 am a frequency-service
-- row and a tie-break helper row as well, both left out
SELECT t, 'NSW1' AS r, 'COAL1' AS u, 'ENOF' AS dm, 80.0 AS offer, 'DISPATCH' AS rt FROM ({h})
UNION ALL SELECT t, 'NSW1', 'COAL2', 'ENOF', 90.0, 'DISPATCH' FROM ({h}) WHERE hr = 18
UNION ALL SELECT t, 'NSW1', 'GAS1', 'ENOF', 300.0, 'DISPATCH' FROM ({h}) WHERE hr = 18
UNION ALL SELECT t, 'NSW1', 'COAL1', 'R6SE', 5.0, 'DISPATCH' FROM ({h}) WHERE hr = 3
UNION ALL SELECT t, 'NSW1', 'ADPPV1,ENOF,6,BOWWPV1,ENOF,6', 'tbslack1', 0.0, 'DISPATCH' FROM ({h}) WHERE hr = 3
-- QLD: hydro, except a two-way battery offering from 6 pm and charging from noon, and a pump at the hydro
-- station from 1 pm
UNION ALL SELECT t, 'QLD1', CASE WHEN hr IN (12, 18) THEN 'BATT1' WHEN hr = 13 THEN 'PUMPL' ELSE 'W/HOE#1' END,
       CASE WHEN hr = 18 THEN 'BDOF,GEN' WHEN hr = 12 THEN 'BDOF,LOAD' WHEN hr = 13 THEN 'LDOF' ELSE 'ENOF' END,
       CASE WHEN hr = 12 THEN -30.0 ELSE 120.0 END, 'DISPATCH' FROM ({h})
-- SA: wind, except a battery's own charging unit (a load at the battery's station) from noon and a load
-- elsewhere from 3 am
UNION ALL SELECT t, 'SA1', CASE WHEN hr = 12 THEN 'HPRL1' WHEN hr = 3 THEN 'SMELT1' ELSE 'WIND1' END,
       CASE WHEN hr IN (3, 12) THEN 'LDOF' ELSE 'ENOF' END, CASE WHEN hr = 12 THEN -50.0 ELSE -10.0 END, 'DISPATCH' FROM ({h})
-- TAS: Basslink from midnight to 6 am, hydro otherwise
UNION ALL SELECT t, 'TAS1', CASE WHEN hr < 6 THEN 'T-V-MNSP1,TAS1' ELSE 'HYD1' END, 'ENOF', 70.0, 'DISPATCH' FROM ({h})
-- VIC: brown coal, except one interval missing, one with only a frequency-service row, one set by a unit
-- with no registration, and one AEMO re-ran (gas in the re-run)
UNION ALL SELECT t, 'VIC1', CASE WHEN t = TIMESTAMP '2026-11-10 12:00:00' THEN 'MYSTERY1' ELSE 'BRN1' END,
       CASE WHEN t = TIMESTAMP '2026-11-05 12:00:00' THEN 'L5RE' ELSE 'ENOF' END, 20.0, 'DISPATCH'
FROM ({h}) WHERE t <> TIMESTAMP '2026-11-03 12:00:00'
UNION ALL SELECT TIMESTAMP '2026-11-07 12:00:00', 'VIC1', 'GAS1', 'ENOF', 250.0, 'OCD'
-- a frequency market's price setter, left out
UNION ALL SELECT TIMESTAMP '2026-11-07 12:00:00', 'VIC1', 'GAS1', 'R6SE', 1.0, 'DISPATCH'"""
    write(f"""SELECT CAST(t - INTERVAL 245 MINUTE AS DATE) AS TRADINGDATE, t AS PERIODID, r AS REGIONID,
                     CASE WHEN dm IN ('R6SE', 'L5RE') AND u = 'GAS1' THEN 'Raise6Sec' ELSE 'Energy' END AS MARKET,
                     offer AS PRICE, u AS UNIT, dm AS DISPATCHEDMARKET, 1 AS BANDNO, 1.0 AS INCREASE, offer AS RRNBANDPRICE,
                     offer AS BANDCOST, rt AS RUNTYPE FROM ({rows})""", "PRICESETTER", "month=2026-11")
    write("""SELECT * FROM (VALUES ('COAL1', 'G1'), ('COAL2', 'G2'), ('GAS1', 'G3'), ('BATT1', 'G4'), ('W/HOE#1', 'G5'),
                                  ('HPRG1', 'G6'), ('WIND1', 'G7'), ('HYD1', 'G8'), ('BRN1', 'G9'), ('PUMPL', 'L1'), ('HPRL1', 'L2'),
                                  ('SMELT1', 'L3')) v(DUID, GENSETID), (SELECT TIMESTAMP '2000-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO)""",
          "DUALLOC", "snapshot=2026-12")
    write("""SELECT * FROM (VALUES ('G1', 'Black coal'), ('G2', 'Black coal'), ('G3', 'Natural Gas (Pipeline)'), ('G4', 'Battery Storage'),
                                  ('G5', 'Hydro'), ('G6', 'Battery Storage'), ('G7', 'Wind'), ('G8', 'Hydro'), ('G9', 'Brown coal'),
                                  ('L1', ''), ('L2', NULL), ('L3', '')) v(GENSETID, CO2E_ENERGY_SOURCE)""", "GENUNITS", "snapshot=2026-12")
    write("""SELECT DUID, STATIONID, 'GENERATOR' AS DISPATCHTYPE, TIMESTAMP '2000-01-01' AS START_DATE, TIMESTAMP '2999-12-31' AS END_DATE
             FROM (VALUES ('HPRG1', 'HPR'), ('HPRL1', 'HPR'), ('W/HOE#1', 'WIVH'), ('PUMPL', 'WIVH'), ('SMELT1', 'SMELT'),
                          ('COAL1', 'BAYS'), ('BATT1', 'BIGB')) v(DUID, STATIONID)""", "DUDETAILSUMMARY", "snapshot=2026-12")
    # The price flags. SA's price was changed after dispatch from 3 to 5 pm on 20 Nov (24 intervals); the
    # market was suspended in Tasmania from 1 to 2 am on 1 Dec (12 intervals, in December's files: the
    # trading month's last hours). NSW's flag at noon on 15 Nov is in an older copy and an intervention run
    # only, so it doesn't count.
    nov = "SELECT TIMESTAMP '2026-11-01 00:05:00' + INTERVAL (i * 5) MINUTE AS t FROM range(288 * 30) r(i)"
    dec = "SELECT TIMESTAMP '2026-12-01 00:05:00' + INTERVAL (i * 5) MINUTE AS t FROM range(48) r(i)"
    regions = "(VALUES ('NSW1'), ('QLD1'), ('SA1'), ('TAS1'), ('VIC1')) v(r)"
    new = "TIMESTAMP '2026-12-05 00:00:00'"
    write(f"""SELECT t AS SETTLEMENTDATE, 1 AS RUNNO, r AS REGIONID, 0 AS INTERVENTION, 50.0 AS RRP,
                     CASE WHEN r = 'SA1' AND t > TIMESTAMP '2026-11-20 15:00:00' AND t <= TIMESTAMP '2026-11-20 17:00:00' THEN 1 ELSE 0 END AS APCFLAG,
                     0 AS MARKETSUSPENDEDFLAG, {new} AS LASTCHANGED FROM ({nov}), {regions}
              UNION ALL SELECT TIMESTAMP '2026-11-15 12:00:00', 1, 'NSW1', 1, 50.0, 1, 0, {new}""", "DISPATCHPRICE", "month=2026-11", "month__a.parquet")
    write("""SELECT TIMESTAMP '2026-11-15 12:00:00' AS SETTLEMENTDATE, 1 AS RUNNO, 'NSW1' AS REGIONID, 0 AS INTERVENTION, 50.0 AS RRP,
                    1 AS APCFLAG, 0 AS MARKETSUSPENDEDFLAG, TIMESTAMP '2026-11-16 00:00:00' AS LASTCHANGED""",
          "DISPATCHPRICE", "month=2026-11", "day-2026-11-15__b.parquet")
    write(f"""SELECT t AS SETTLEMENTDATE, 1 AS RUNNO, r AS REGIONID, 0 AS INTERVENTION, 50.0 AS RRP, 0 AS APCFLAG,
                     CASE WHEN r = 'TAS1' AND t > TIMESTAMP '2026-12-01 01:00:00' AND t <= TIMESTAMP '2026-12-01 02:00:00' THEN 1 ELSE 0 END
                     AS MARKETSUSPENDEDFLAG, {new} AS LASTCHANGED FROM ({dec}), {regions}""", "DISPATCHPRICE", "month=2026-12", "day-2026-12-01__c.parquet")
    # An older snapshot, which the build must not read.
    write("""SELECT 'COAL1' AS DUID, 'GX' AS GENSETID, TIMESTAMP '2000-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO""", "DUALLOC", "snapshot=2026-10")


class Groups(unittest.TestCase):
    def test_what_each_row_counts_for(self):
        fuel = {"COAL1": "coal", "BATT1": "battery", "HPRL1": "other"}
        self.assertEqual(setters.group_of("ENOF", "COAL1", fuel), "coal")
        self.assertEqual(setters.group_of("BDOF,GEN", "BATT1", fuel), "battery")
        self.assertEqual(setters.group_of("BDOF,LOAD", "BATT1", fuel), "charging", "a two-way battery taking power")
        self.assertEqual(setters.group_of("LDOF", "HPRL1", fuel, {"HPRL1"}), "charging", "a battery's own charging unit")
        self.assertEqual(setters.group_of("LDOF", "HPRL1", fuel), "loads", "a load at no battery or hydro station")
        self.assertEqual(setters.group_of("ENOF", "T-V-MNSP1", fuel), "basslink")
        self.assertEqual(setters.group_of("ENOF", "NOBODY", fuel), "other", "no registered fuel")
        for dm in ("R6SE", "L5RE,GEN", "tbslack1", "tbslack2", "GenericConstraintDeficit"):
            self.assertIsNone(setters.group_of(dm, "COAL1", fuel), dm)

    def test_the_unit_named_first(self):
        self.assertEqual(setters.duid_of("T-V-MNSP1,TAS1"), "T-V-MNSP1")
        self.assertEqual(setters.duid_of("TARONG#1"), "TARONG#1")
        self.assertEqual(setters.duid_of(None), "")


class Month(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import duckdb

        cls.tmp = tempfile.TemporaryDirectory()
        make_setter_raw(cls.tmp.name)
        con = duckdb.connect()
        cls.fuel_of, cls.storage = setters.fuels(con, cls.tmp.name)
        cls.doc, cls.info = setters.build_month(con, cls.tmp.name, "2026-11", cls.fuel_of, "now", cls.storage)
        cls.reg = cls.doc["regions"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_registration(self):
        self.assertEqual(self.fuel_of["BRN1"], "coal")
        self.assertEqual(self.fuel_of["PUMPL"], "other", "loads are registered with no fuel")
        self.assertEqual(self.storage & {"HPRL1", "PUMPL", "SMELT1", "SNOWYP"}, {"HPRL1", "PUMPL", "SNOWYP"},
                         "loads at a battery or hydro station, and Tumut 3's pumps")

    def test_each_fuel_counts_once_an_interval(self):
        n = self.reg["NSW1"]
        self.assertEqual(n["share"], {"coal": 96.0, "gas": 4.0}, "coal 8,640 times (two coal units at 6 pm count once), gas 360")
        self.assertEqual((n["intervals"], n["no_offer"], n["missing"]), (8640, 0, 0))
        self.assertEqual(n["by_hour"]["coal"][18], 50.0)
        self.assertEqual(n["by_hour"]["gas"][17:20], [0.0, 50.0, 0.0], "the hour from 6 pm is the intervals ending 6:05 to 7:00 pm")
        self.assertEqual(n["by_hour"]["coal"][3], 100.0, "frequency-service and tie-break rows are left out")
        self.assertEqual(n["avg_offer"], {"coal": 80.21, "gas": 300.0}, "two coal offers at 6 pm average 85")

    def test_batteries_pumps_and_other_loads(self):
        q = self.reg["QLD1"]
        self.assertEqual(q["share"], {"hydro": 87.5, "battery": 4.17, "charging": 8.33})
        self.assertEqual((q["by_hour"]["charging"][12], q["by_hour"]["charging"][13]), (100.0, 100.0), "the battery charging, then the pump")
        self.assertEqual(q["avg_offer"]["charging"], 45.0)
        s = self.reg["SA1"]
        self.assertEqual(s["share"], {"wind": 91.64, "charging": 4.18, "loads": 4.18}, "24 adjusted intervals are left out")

    def test_basslink_is_its_own_group(self):
        self.assertEqual(self.reg["TAS1"]["share"], {"hydro": 75.1, "basslink": 24.9}, "12 suspended intervals left out")

    def test_adjusted_and_suspended_prices_are_left_out(self):
        self.assertEqual((self.reg["SA1"]["intervals"], self.reg["SA1"]["adjusted"]), (8616, 24), "the price changed after dispatch")
        self.assertEqual((self.reg["TAS1"]["intervals"], self.reg["TAS1"]["adjusted"]), (8628, 12),
                         "the market suspended in the trading month's last hours, from the next month's files")
        self.assertEqual((self.reg["NSW1"]["intervals"], self.reg["NSW1"]["adjusted"]), (8640, 0),
                         "a flag in an older copy or an intervention run only doesn't count")
        self.assertEqual(self.reg["SA1"]["by_hour"]["wind"][15], 100.0)

    def test_gaps_reruns_and_unregistered_units(self):
        v = self.reg["VIC1"]
        self.assertEqual((v["intervals"], v["no_offer"], v["adjusted"], v["missing"]), (8638, 1, 0, 1))
        self.assertEqual(v["share"], {"coal": 99.98, "gas": 0.01, "other": 0.01}, "the re-run's gas replaces the first run's coal")
        self.assertEqual(self.info["unknown_units"], ["MYSTERY1"])
        self.assertEqual(self.reg["NSW1"]["by_hour"]["coal"][12], 100.0, "a re-run in one region leaves the others alone")

    def test_the_nem_is_the_regions_averaged(self):
        a = self.reg["all"]
        for g in setters.GROUPS:
            mean = sum(self.reg[r]["share"].get(g, 0) for r in setters.REGIONS) / 5
            self.assertAlmostEqual(a["share"].get(g, 0), round(mean, 2), places=6, msg=g)
        self.assertAlmostEqual(sum(a["share"].values()), 100, delta=0.05)
        self.assertEqual((a["intervals"], a["no_offer"], a["adjusted"], a["missing"]), (8640 * 5 - 2 - 36, 1, 36, 1))
        self.assertEqual(a["avg_offer"]["coal"], 50.11, "pooled over every region-interval coal set the price")
        self.assertAlmostEqual(sum(v[18] for v in a["by_hour"].values()), 100, delta=0.3)

    def test_the_file_says_what_it_is(self):
        d = self.doc
        self.assertEqual((d["month"], d["days"], d["groups"][-3:]), ("2026-11", 30, ["basslink", "charging", "loads"]))
        self.assertIn("It says nothing about why.", d["words"])
        self.assertIn("AEMO", d["credit"])
        for r in self.reg.values():
            self.assertTrue(set(r["share"]) <= set(setters.GROUPS))


class Run(unittest.TestCase):
    def test_a_run_writes_the_month_index_and_series(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_setter_raw(os.path.join(tmp, "raw"))
            read = r2.LocalBucket(os.path.join(tmp, "raw"))
            site = r2.LocalBucket(os.path.join(tmp, "site"))
            site.put_bytes("setters/2026-10.json", json.dumps({"regions": {"all": {"share": {"coal": 100.0}}}}).encode())
            rec = setters.run(read, site, os.path.join(tmp, "store"), os.path.join(tmp, "out"), None)
            self.assertEqual((rec["months"], rec["on_hand"], rec["units_without_fuel"]), (["2026-11"], 2, {"2026-11": 1}))
            keys = sorted(site.list(""))
            self.assertEqual([k for k in keys if not k.startswith(("setters/day/", "setters/units/"))],
                             ["img/setters/2026-11.png", "img/setters/latest.png",
                              "setters/2026-10.json", "setters/2026-11.json", "setters/index.json", "setters/series.json"],
                             "images for the month built, and the newest as the latest")
            self.assertTrue(all(build.SITE_KEYS.match(k) for k in keys))
            idx = json.loads(site.get_bytes("setters/index.json"))
            self.assertEqual((idx["months"], idx["newest"]), (["2026-10", "2026-11"], "2026-11"))
            ser = json.loads(site.get_bytes("setters/series.json"))
            doc = json.loads(site.get_bytes("setters/2026-11.json"))
            self.assertEqual(ser["series"]["2026-11"]["TAS1"], doc["regions"]["TAS1"]["share"])
            self.assertEqual(ser["labels"]["charging"], "Charging and pumping")
            self.assertFalse(os.path.exists(os.path.join(tmp, "store", "parquet", "PRICESETTER")), "each month's raw files are removed")
            self.assertFalse(os.path.exists(os.path.join(tmp, "store", "parquet", "DISPATCHPRICE", "version=1", "month=2026-11")))
            self.assertEqual((doc["regions"]["TAS1"]["adjusted"], rec["months_without_price_flags"]), (12, []),
                             "the next month's flags are read for the trading month's last hours")
            self.assertTrue(os.path.exists(os.path.join(tmp, "out", "setters-record.json")))
            # The registration read is the newest snapshot only (the older one maps COAL1 to nothing).
            self.assertEqual(doc["regions"]["NSW1"]["share"]["coal"], 96.0)

    def test_which_units_set_the_price_each_interval_and_counts_by_unit_and_company(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_setter_raw(os.path.join(tmp, "raw"))
            read = r2.LocalBucket(os.path.join(tmp, "raw"))
            site = r2.LocalBucket(os.path.join(tmp, "site"))
            # The month's unit statistics name the units (station, company); a unit missing from them falls back to the unit list.
            site.put_bytes("bids/stats/2026-11.json", json.dumps({"units": [
                {"duid": "COAL1", "station": "Bayswater", "company": "Coal Co", "fuel": "coal"},
                {"duid": "COAL2", "station": "Bayswater", "company": "Coal Co", "fuel": "coal"},
                {"duid": "GAS1", "station": "Gas Town", "company": "Gas Co", "fuel": "gas"}]}).encode())
            site.put_bytes("bids/units.json", json.dumps({"units": {"brn1": {"duid": "BRN1", "station": "Brown", "company": "Brown Co", "fuel": "coal"}}}).encode())
            rec = setters.run(read, site, os.path.join(tmp, "store"), os.path.join(tmp, "out"), None)
            keys = sorted(site.list("setters/units/"))
            self.assertEqual(keys, [f"setters/units/{r}/{m}.json" for r in ("nsw", "qld", "sa", "tas", "vic") for m in ("2026-11", "2026-12")])
            self.assertTrue(all(build.SITE_KEYS.match(k) for k in keys))
            self.assertEqual(rec["unit_files"], 10)
            nsw = json.loads(site.get_bytes("setters/units/nsw/2026-11.json"))
            slot = lambda hh, mm: hh * 12 + mm // 5  # noqa: E731  # the interval starting hh:mm
            day = nsw["days"]["2026-11-02"]
            self.assertEqual(len(day), 288)
            self.assertEqual(day[slot(18, 0)], [["COAL1", 80.0, "gen"], ["COAL2", 90.0, "gen"], ["GAS1", 300.0, "gen"]], "every offer that set it, with its price")
            self.assertEqual(day[slot(3, 0)], [["COAL1", 80.0, "gen"]], "frequency-service and tie-break rows left out")
            self.assertIsNone(nsw["days"]["2026-11-01"][0], "before 4:05 am on 1 November: October's trading month, not built")
            self.assertEqual(nsw["units"]["COAL1"], ["Bayswater", "Coal Co", "coal"])
            qld = json.loads(site.get_bytes("setters/units/qld/2026-11.json"))["days"]["2026-11-02"]
            self.assertEqual(qld[slot(12, 0)], [["BATT1", -30.0, "load"]], "a battery charging set it")
            sa = json.loads(site.get_bytes("setters/units/sa/2026-11.json"))["days"]["2026-11-20"]
            self.assertEqual(sa[slot(15, 0)], "adjusted")
            vic = json.loads(site.get_bytes("setters/units/vic/2026-11.json"))
            self.assertIsNone(vic["days"]["2026-11-03"][slot(11, 55)], "missing from the records")
            self.assertEqual(vic["days"]["2026-11-05"][slot(11, 55)], [], "no energy offer recorded")
            self.assertEqual(vic["days"]["2026-11-07"][slot(11, 55)], [["GAS1", 250.0, "gen"]], "the re-run")
            self.assertEqual(vic["units"]["BRN1"], ["Brown", "Brown Co", "coal"], "from the unit list")
            tas = json.loads(site.get_bytes("setters/units/tas/2026-11.json"))
            self.assertEqual(tas["days"]["2026-11-10"][slot(2, 0)], [["T-V-MNSP1", 70.0, "gen"]])
            self.assertEqual(tas["units"]["T-V-MNSP1"][0], "Basslink")
            m = json.loads(site.get_bytes("setters/2026-11.json"))
            n = m["regions"]["NSW1"]
            counted = n["intervals"]
            self.assertEqual(n["units"]["COAL1"], counted, "coal set it in every counted interval")
            self.assertEqual(n["units"]["GAS1"], 30 * 12, "6 to 7 pm each day")
            self.assertEqual(n["companies"]["Coal Co"], counted, "a company counts once an interval, however many of its units set it")
            self.assertEqual(m["regions"]["all"]["units"]["GAS1"], 30 * 12 + 1, "the whole NEM adds the regions' counts (Victoria's re-run)")
            self.assertEqual(m["unit_info"]["GAS1"], ["Gas Town", "Gas Co", "gas"])
            self.assertEqual(list(n["units"]), sorted(n["units"]), "alphabetical, no ranking")
            self.assertEqual(n["share"], {"coal": round(100 * (counted) / (counted + 30 * 12), 2), "gas": round(100 * 30 * 12 / (counted + 30 * 12), 2)}, "the fuel counts as before")

    def test_each_region_day_for_the_day_view(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_setter_raw(os.path.join(tmp, "raw"))
            read = r2.LocalBucket(os.path.join(tmp, "raw"))
            site = r2.LocalBucket(os.path.join(tmp, "site"))
            # October's trading month, built before, left NSW's first hours of 1 November as coal.
            site.put_bytes("setters/day/nsw/2026-11.json", json.dumps({"days": {"2026-11-01": "01" * 48 + "--" * 240}}).encode())
            rec = setters.run(read, site, os.path.join(tmp, "store"), os.path.join(tmp, "out"), None)
            keys = sorted(k for k in site.list("setters/day/"))
            self.assertEqual(keys, [f"setters/day/{r}/{m}.json" for r in ("nsw", "qld", "sa", "tas", "vic") for m in ("2026-11", "2026-12")])
            self.assertTrue(all(build.SITE_KEYS.match(k) for k in keys))
            self.assertEqual(rec["day_files"], 10)
            day = lambda r, m: json.loads(site.get_bytes(f"setters/day/{r}/{m}.json"))["days"]  # noqa: E731
            slot = lambda hh, mm: 2 * (hh * 12 + mm // 5)  # noqa: E731  # the interval starting hh:mm
            nsw = day("nsw", "2026-11")
            self.assertEqual(sorted(nsw)[0], "2026-11-01")
            self.assertEqual(len(nsw), 30)
            self.assertTrue(all(len(v) == 576 for v in nsw.values()))
            self.assertEqual(nsw["2026-11-01"][:96], "01" * 48, "October's build kept for the hours before 4:05 am")
            self.assertEqual(nsw["2026-11-02"][slot(18, 0):slot(18, 0) + 2], "03", "coal and gas from 6 pm")
            self.assertEqual(setters.groups_of("03"), ["coal", "gas"])
            self.assertEqual(nsw["2026-11-02"][slot(3, 0):slot(3, 0) + 2], "01", "frequency-service and tie-break rows left out")
            vic = day("vic", "2026-11")
            self.assertEqual(vic["2026-11-07"][slot(11, 55):slot(11, 55) + 2], "02", "the re-run's gas")
            self.assertEqual(vic["2026-11-03"][slot(11, 55):slot(11, 55) + 2], "--", "missing from the records")
            self.assertEqual(vic["2026-11-05"][slot(11, 55):slot(11, 55) + 2], "00", "no energy offer recorded")
            self.assertEqual(day("sa", "2026-11")["2026-11-20"][slot(15, 0):slot(15, 0) + 2], "zz", "the price changed after dispatch")
            self.assertEqual(setters.groups_of("zz"), None)
            tas = day("tas", "2026-11")["2026-11-10"]
            self.assertEqual((tas[slot(2, 0):slot(2, 0) + 2], setters.groups_of(tas[slot(2, 0):slot(2, 0) + 2])), ("40", ["basslink"]))
            dec = day("tas", "2026-12")["2026-12-01"]
            self.assertEqual(dec[slot(1, 0):slot(1, 0) + 2], "zz", "the next month's first hours, suspended")
            self.assertEqual(dec[slot(4, 0):], "--" * (288 - 48), "after 4 am on 1 December: December's trading month, not built")
            self.assertEqual(setters.code_of([]), "00")
            self.assertEqual(setters.day_slot(datetime(2026, 11, 2, 0, 0)), ("2026-11-01", 287), "the interval ending midnight")

    def test_the_command_line_takes_a_comma_list_of_months(self):
        """As aemo-pricesetter-load passes the months it has just loaded."""
        from unittest import mock

        from display import bids

        with tempfile.TemporaryDirectory() as tmp:
            make_setter_raw(os.path.join(tmp, "raw"))
            raw, site = r2.LocalBucket(os.path.join(tmp, "raw")), r2.LocalBucket(os.path.join(tmp, "site"))

            class Fake:
                def __new__(cls, key, secret, bucket=None):
                    assert (key, secret, bucket) == ("k", "s", build.SITE_BUCKET)
                    return site

                @classmethod
                def from_env(cls):
                    return raw

            with mock.patch.object(r2, "R2Bucket", Fake), mock.patch.dict(os.environ, {"R2_SITE_ACCESS_KEY_ID": "k", "R2_SITE_SECRET_ACCESS_KEY": "s"}):
                rc = bids.main(["--setters", "--months", "2026-10,2026-11", "--store", os.path.join(tmp, "store"), "--out", os.path.join(tmp, "out")])
            self.assertEqual(rc, 0)
            self.assertEqual(sorted(k for k in site.list("") if not k.startswith(("setters/day/", "setters/units/"))),
                             ["img/setters/2026-11.png", "img/setters/latest.png", "setters/2026-11.json", "setters/index.json", "setters/series.json"],
                             "October isn't stored, so only November is built")

    def test_stored_months(self):
        listing = {"parquet/PRICESETTER/version=1/month=2026-11/a.parquet": 1, "parquet/PRICESETTER/version=1/month=2009-07/a.parquet": 1,
                   "parquet/PRICESETTER/version=1/month=2026-12/manifest.json": 1, "parquet/DISPATCHPRICE/version=1/month=2026-10/a.parquet": 1}
        self.assertEqual(setters.stored_months(listing), ["2009-07", "2026-11"])


if __name__ == "__main__":
    unittest.main()
