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
from datetime import date, datetime, timedelta, timezone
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
    write(f"""SELECT t AS INTERVAL_DATETIME, reg AS REGIONID,
                     CASE WHEN reg = 'QLD1' AND t = TIMESTAMP '{DAY} 13:00:00' THEN NULL ELSE 300.0 END AS POWER, 'MEASUREMENT' AS TYPE, {lc}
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
    # Interconnectors: Victoria to NSW complete (with an intervention row to leave out); Heywood only 100 intervals.
    write(f"""SELECT t AS SETTLEMENTDATE, 'VIC1-NSW1' AS INTERCONNECTORID, 0::BIGINT AS INTERVENTION, 300.0 AS MWFLOW,
                     700.0 AS EXPORTLIMIT, -400.0 AS IMPORTLIMIT, {lc} FROM ({ivals})
              UNION ALL SELECT TIMESTAMP '{DAY} 00:05:00', 'VIC1-NSW1', 1, 9999.0, 1.0, -1.0, {lc}
              UNION ALL SELECT TIMESTAMP '{DAY} 00:05:00' + INTERVAL (i * 5) MINUTE, 'V-SA', 0, -50.0, 600.0, -500.0, {lc} FROM range(100) r(i)""",
          "DISPATCHINTERCONNECTORRES", "month=2026-11")
    write(f"""SELECT * FROM (VALUES ('VIC1-NSW1', 'VIC1', 'NSW1', {lc.split(' AS ')[0]}), ('V-SA', 'VIC1', 'SA1', {lc.split(' AS ')[0]}))
              v(INTERCONNECTORID, REGIONFROM, REGIONTO, LASTCHANGED)""", "INTERCONNECTOR", "snapshot=2026-11")


OLD_DAY = "2021-09-30"  # before five-minute settlement: the weighted price still weights each 5-minute price, as the AER does


def make_raw_before_5ms(root: str) -> None:
    import duckdb

    con = duckdb.connect()

    def write(sql: str, table: str, part: str) -> None:
        path = os.path.join(root, "parquet", table, "version=1", part, "data.parquet" if part.startswith("snapshot") else "month__t.parquet")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    lc = "TIMESTAMP '2021-10-20 00:00:00' AS LASTCHANGED"
    halfs = f"SELECT i, TIMESTAMP '{OLD_DAY} 00:30:00' + INTERVAL (i * 30) MINUTE AS t FROM range(48) r(i)"
    regions = "(VALUES ('NSW1'), ('QLD1'), ('SA1'), ('TAS1'), ('VIC1')) v(reg)"
    ivals = f"SELECT i, TIMESTAMP '{OLD_DAY} 00:05:00' + INTERVAL (i * 5) MINUTE AS t FROM range(288) r(i)"
    write(f"SELECT t AS SETTLEMENTDATE, reg AS REGIONID, 0::BIGINT AS INTERVENTION, CASE WHEN i < 144 THEN 20.0 ELSE 80.0 END AS RRP, {lc} FROM ({ivals}), {regions}",
          "DISPATCHPRICE", "month=2021-09")
    write(f"SELECT t AS SETTLEMENTDATE, reg AS REGIONID, 0::BIGINT AS INTERVENTION, CASE WHEN i < 144 THEN 1000.0 ELSE 3000.0 END AS TOTALDEMAND, 0.0 AS NETINTERCHANGE, {lc} FROM ({ivals}), {regions}",
          "DISPATCHREGIONSUM", "month=2021-09")
    write(f"SELECT t AS SETTLEMENTDATE, reg AS REGIONID, CASE WHEN i < 24 THEN 10.0 ELSE 30.0 END AS RRP, {lc} FROM ({halfs}), {regions}",
          "TRADINGPRICE", "month=2021-09")
    write(f"SELECT t AS SETTLEMENTDATE, reg AS REGIONID, CASE WHEN i < 24 THEN 1000.0 ELSE 3000.0 END AS TOTALDEMAND, {lc} FROM ({halfs}), {regions}",
          "TRADINGREGIONSUM", "month=2021-09")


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
        regions = ("nsw", "qld", "sa", "tas", "vic")
        self.assertEqual(keys, sorted([f"day/{r}/{DAY}.json" for r in regions] + [f"price/{r}/2026-11.json" for r in regions]
                                      + [f"link/vic1-nsw1/{DAY}.json", "live/units.json", "index.json", "status.json", "version.json", "img/day/latest.png"]
                                      + [f"summary/{r}/2026.json" for r in regions] + [f"monthly/{r}.json" for r in regions]
                                      + [f"summary/{k}/{r}/2026.json" for k in ("spikes", "revenue") for r in regions] + ["summary/link/vic1-nsw1/2026.json"]))
        self.assertEqual(self.rec["image"], f"img/day/latest.png for {DAY}", "the newest complete day, for sharing")
        why = {(s["region"], s["day"]): s["why"] for s in self.rec["skipped"] if s.get("kind", "day") == "day"}
        self.assertIn("100 of 288", why[("nsw", "2026-11-16")])
        self.assertEqual((self.rec["days_written"], self.rec["written"]), (5, {"day": 5, "price": 5, "link": 1}))
        self.assertNotIn("output_missing", self.nsw, "a complete day has no blank intervals")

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
        q = json.loads(self.site.get_bytes(f"day/qld/{DAY}.json"))["rooftop_solar"]["mw"]
        self.assertEqual((q[25], set(q[:25] + q[26:])), (999.0, {300.0}),
                         "a measurement row with no figure falls back to the satellite figure, as a missing row does")

    def test_a_day_without_rooftop_solar_is_written_with_a_note(self):
        tas = json.loads(self.site.get_bytes(f"day/tas/{DAY}.json"))
        self.assertIsNone(tas["rooftop_solar"])
        self.assertIn("rooftop solar", tas["notes"][0])
        self.assertEqual(self.nsw["notes"], [])

    def test_rooftop_solar_as_first_published_until_the_archive_has_it(self):
        from display import summary
        site = r2.LocalBucket(os.path.join(self.tmp.name, "roofsite"))
        est = {k: [10.04] * 48 for k in ("nsw", "qld", "sa", "tas", "vic")}
        part = {"sa": [None] * 48, "tas": [20.0] + [None] * 47}
        site.put_bytes(f"_collect/rooftop/{DAY}.json", json.dumps({"date": DAY, "measurement": {**est, "tas": [None] + [12.0] * 47, "sa": [None] * 48}, "satellite": {**part}}).encode())
        build.run(self.raw, site, os.path.join(self.tmp.name, "roofstore"), os.path.join(self.tmp.name, "roofout"), ["2026-11"], NOW, held=set())
        day = lambda r: json.loads(site.get_bytes(f"day/{r}/{DAY}.json"))  # noqa: E731
        tas = day("tas")
        self.assertEqual((tas["rooftop_solar"]["mw"], tas["rooftop_solar"]["first_published"]), ([20.0] + [12.0] * 47, True), "the satellite estimate where the first is missing")
        self.assertIn("as it first published it", tas["notes"][0])
        self.assertEqual(day("nsw")["rooftop_solar"], self.nsw["rooftop_solar"], "AEMO's archive stands where it has the day")
        self.assertEqual((summary.day_figures(tas, [])["mwh.rooftop"], summary.day_figures(day("nsw"), [])["mwh.rooftop"] is None), (None, False), "a month's total waits for all its days")
        self.assertEqual(build.collected_rooftop(site, [date.fromisoformat(DAY)]).keys() & {("sa", date.fromisoformat(DAY))}, set(), "a day not held in full is left out")

    def test_rooftop_solar_from_a_weekly_bundle(self):
        """AEMO's weekly bundles of half-hour files (zips in a zip), as the collectors keep them: a file's name is 30 minutes after the
        half hour inside ends, so a bundle runs from half past eleven the night before its first day."""
        import io
        import zipfile

        def bundle(first, n=336, blank=None):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                for k in range(n):
                    end = datetime.fromisoformat(first) + timedelta(minutes=30 * (k - 1))
                    inner = io.BytesIO()
                    with zipfile.ZipFile(inner, "w", zipfile.ZIP_DEFLATED) as y:
                        rows = [f'D,ROOFTOP,ACTUAL,2,"{end:%Y/%m/%d %H:%M}:00",{r},{"" if (r, k) == blank else end.day + end.hour / 100},1,MEASUREMENT,"x"' for r in ("NSW1", "QLD1", "SA1", "TAS1", "VIC1")]
                        y.writestr("R.CSV", "\r\n".join(["C,X", "I,ROOFTOP,ACTUAL,2,INTERVAL_DATETIME,REGIONID,POWER,QI,TYPE,LASTCHANGED", *rows, "C,END"]))
                    z.writestr(f"PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_{end + timedelta(minutes=30):%Y%m%d%H%M%S}_{k:016d}.zip", inner.getvalue())
            return buf.getvalue()
        site, days = r2.LocalBucket(os.path.join(self.tmp.name, "weeksite")), [date(2026, 12, d) for d in range(1, 12)]
        site.put_bytes("_collect/rooftop-weeks/2026-11-26.zip", bundle("2026-11-26"))
        site.put_bytes("_collect/rooftop-weeks/2026-12-03.zip", bundle("2026-12-03", blank=("SA1", 60)))
        site.put_bytes("_collect/rooftop-weeks/2026-12-10.zip", b"cut short")
        got = build.collected_rooftop(site, days)
        self.assertEqual(sorted({d.day for (r, d) in got if r == "nsw"}), [1, 2, 3, 4, 5, 6, 7, 8], "the 9th's last two half hours are in the next bundle, which can't be read")
        self.assertEqual(sorted({d.day for (r, d) in got if r == "sa"}), [1, 2, 3, 5, 6, 7, 8], "a blank leaves that region's day out")
        self.assertEqual((got[("nsw", days[1])][:3], got[("nsw", days[1])][-2:]), ([build.r1(2 + h / 100) for h in (0, 1, 1)], [build.r1(2.23), 3.0]), "the half hours in their places, across two bundles")
        site.put_bytes("_collect/rooftop/2026-12-09.json", json.dumps({"measurement": {r: [None] * 46 + [6.0, 7.0] for r in ("nsw", "qld", "sa", "tas", "vic")}, "satellite": {}}).encode())
        self.assertEqual(build.collected_rooftop(site, days)[("vic", days[8])][-3:], [build.r1(9.23), 6.0, 7.0], "half hours from their own files beside the bundle's")

    def test_credit_licence_and_status(self):
        self.assertIn("AEMO", self.nsw["credit"])
        self.assertIn("CC BY 4.0", self.nsw["licence"])
        status = json.loads(self.site.get_bytes("status.json"))
        self.assertEqual((status["latest_day"], status["days_written"]), (DAY, 5))
        index = json.loads(self.site.get_bytes("index.json"))
        self.assertEqual(index["regions"]["nsw"], {"first": DAY, "last": DAY, "missing": []})
        self.assertEqual(index["prices"]["vic"], {"first": "2026-11", "last": "2026-11", "missing": []})
        self.assertEqual(index["links"]["vic1-nsw1"], {"id": "VIC1-NSW1", "from": "VIC1", "to": "NSW1", "first": DAY, "last": DAY, "missing": []})
        self.assertEqual(status["files_on_hand"], {"day": 5, "price": 5, "link": 1})
        self.assertFalse(status["latest_day_provisional"])
        self.assertFalse(self.nsw["provisional"])

    def test_prices_by_day_for_the_month(self):
        p = json.loads(self.site.get_bytes("price/nsw/2026-11.json"))
        i = int(DAY[-2:]) - 1
        self.assertEqual((p["days"], p["first_day"], len(p["avg5"])), (30, "2026-11-01", 30))
        self.assertEqual((p["avg5"][i], p["max5"][i], p["min5"][i]), (100.0, 100.0, 100.0), "the intervention row is left out")
        self.assertEqual((p["weighted"][i], p["energy"][i]), (100.0, 24000.0))
        self.assertIsNone(p["weighted"][i + 1], "an incomplete day is null")
        self.assertEqual(json.loads(self.site.get_bytes("price/vic/2026-11.json"))["avg5"][i], 104.0)
        why = {(s["region"], s["day"]): s["why"] for s in self.rec["skipped"] if s.get("kind") == "price"}
        self.assertIn("100 of 288", why[("nsw", "2026-11-16")])

    def test_live_panel_unit_list(self):
        u = json.loads(self.site.get_bytes("live/units.json"))["units"]
        self.assertEqual(u["COAL1"], ["nsw", "coal", "G"])
        self.assertEqual(u["BATT1"], ["nsw", "battery", "B"])
        self.assertEqual(u["PUMP1"], ["nsw", "other", "L"])
        self.assertEqual(u["MOVER"], ["nsw", "hydro", "G"], "the newest registration decides the region")
        self.assertIsNone(json.loads(self.site.get_bytes("status.json"))["aemo_refusal"], "no daily record, no pause")

    def test_interconnector_day(self):
        x = json.loads(self.site.get_bytes(f"link/vic1-nsw1/{DAY}.json"))
        self.assertEqual((x["link"], x["from"], x["to"], len(x["flow"])), ("VIC1-NSW1", "VIC1", "NSW1", 288))
        # The first interval has an intervention: flow and limits come from AEMO's physical run (INTERVENTION 1).
        self.assertEqual((x["flow"][0], x["export_limit"][0], x["import_limit"][0]), (9999.0, 1.0, -1.0))
        self.assertEqual((set(x["flow"][1:]), set(x["export_limit"][1:]), set(x["import_limit"][1:])), ({300.0}, {700.0}, {-400.0}))
        self.assertEqual((set(x["price_from"]), set(x["price_to"])), ({104.0}, {100.0}), "price at each end: Victoria, then NSW")
        self.assertNotIn(f"link/v-sa/{DAY}.json", self.site.list(""))
        why = {(s["link"], s["day"]): s["why"] for s in self.rec["skipped"] if s.get("kind") == "link"}
        self.assertIn("100 of 288", why[("v-sa", DAY)])

    def test_every_key_fits_the_data_route(self):
        import re
        worker_rule = re.compile(r"^(?:[a-z0-9][a-z0-9-]{0,63}/){0,6}[a-z0-9][a-z0-9-]{0,63}\.(json|csv|png)$")
        for k in self.site.list(""):
            self.assertRegex(k, worker_rule)


class LivePanel(unittest.TestCase):
    @unittest.skipUnless(__import__("shutil").which("node"), "needs node")
    def test_the_panels_code_gives_the_day_files_figures(self):
        from display import live_check
        with tempfile.TemporaryDirectory() as t:
            raw = r2.LocalBucket(os.path.join(t, "raw"))
            make_raw(raw.root)
            rec = live_check.run(raw, os.path.join(t, "store"), os.path.join(t, "out"), "2026-11")
        self.assertEqual(rec["region_intervals_compared"], 288 * 5)
        self.assertEqual({k: rec["over_tolerance"][k] for k in ("price", "demand", "net_imports")}, {"price": 0, "demand": 0, "net_imports": 0})
        # The only differences: MOVER changed region at noon. The panel uses each unit's newest registration;
        # the day files use the one in force at the time, so its 10 MW sits in the other region before noon.
        self.assertEqual((rec["over_tolerance"]["mix"], rec["largest_difference"]["mix"]), (143 * 2, 10.0))
        # Each interconnector's flow, limits and end prices, as the link files have them.
        self.assertGreater(rec["link_intervals_compared"], 0)
        self.assertEqual(rec["links_over_tolerance"], {"link_flow": 0, "link_limit": 0, "link_price": 0}, rec["link_examples"])

    def test_switch_off_and_on(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import live_switch
        with tempfile.TemporaryDirectory() as t:
            site = r2.LocalBucket(os.path.join(t, "site"))
            live_switch.switch(site, "off")
            self.assertIn("live/off.json", site.list("live/"))
            live_switch.switch(site, "on")
            self.assertNotIn("live/off.json", site.list("live/"))
            with self.assertRaises(SystemExit):
                live_switch.switch(site, "maybe")


class DailyRefusal(unittest.TestCase):
    def test_the_newest_daily_record_decides(self):
        with tempfile.TemporaryDirectory() as t:
            raw = r2.LocalBucket(os.path.join(t, "raw"))
            self.assertIsNone(build.daily_refusal(raw))
            raw.put_bytes("runs/daily/2026-12/900.json", json.dumps({"daily": {"refused": {"url": "u", "code": 403}}}).encode())
            raw.put_bytes("runs/daily/2026-12/1000.json", json.dumps({"daily": {"refused": None}}).encode())
            self.assertIsNone(build.daily_refusal(raw), "a later clean run clears it")
            raw.put_bytes("runs/daily/2026-12/1001.json", json.dumps({"perishable": {"x": [{"refused": {"code": 429, "url": "v"}}]}}).encode())
            self.assertEqual(build.daily_refusal(raw), {"record": "runs/daily/2026-12/1001.json", "code": 429, "url": "v"})


class ThinIntervals(unittest.TestCase):
    """An interval where only a few units report (as in AEMO's own records on three days in 2024 and 2025)
    leaves every region's day out, and index.json carries the known gaps' notes for the page."""

    def test_a_day_with_a_thin_interval_is_left_out_everywhere(self):
        import duckdb

        with tempfile.TemporaryDirectory() as t:
            raw, site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            make_raw(raw.root)
            path = os.path.join(raw.root, "parquet", "DISPATCH_UNIT_SCADA", "version=1", "month=2026-11", "month__t.parquet")
            con = duckdb.connect()
            con.execute(f"""COPY (SELECT * FROM read_parquet('{path}') WHERE NOT (SETTLEMENTDATE = TIMESTAMP '{DAY} 13:30:00'
                            AND DUID <> 'COAL1')) TO '{path}.new' (FORMAT parquet)""")
            con.close()
            os.replace(path + ".new", path)
            rec = build.run(raw, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-11"], now=NOW)
            self.assertEqual(rec["written"]["day"], 0)
            why = {s["region"]: s["why"] for s in rec["skipped"] if s.get("kind", "day") == "day" and s["day"] == DAY}
            self.assertEqual(set(why), {"nsw", "qld", "sa", "tas", "vic"})
            # NSW still has one unit there, so only the thin-interval rule leaves it out; the others have none.
            self.assertEqual(why["nsw"], "unit output from only a few units in 1 intervals")
            self.assertEqual(why["vic"], "unit output missing in 1 intervals")
            index = json.loads(site.get_bytes("index.json"))
            self.assertIn("2024-09-05", index["gaps"])
            self.assertTrue(index["gaps"]["2025-03-04"].startswith("AEMO's own records have no output figures"))

class KnownGapDay(unittest.TestCase):
    """A day in AEMO's own known gaps (known-gaps.csv) is written in every region, with output by fuel and
    charging left blank in the thin intervals, never zero, and a note naming them."""

    def test_written_with_the_gap_left_blank(self):
        import duckdb
        from unittest import mock

        note = "AEMO's own records have no output figures for the power stations for the 5-minute interval ending 13:30 on this day, in every region."
        with tempfile.TemporaryDirectory() as t:
            raw, site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            make_raw(raw.root)
            path = os.path.join(raw.root, "parquet", "DISPATCH_UNIT_SCADA", "version=1", "month=2026-11", "month__t.parquet")
            con = duckdb.connect()
            con.execute(f"""COPY (SELECT * FROM read_parquet('{path}') WHERE NOT (SETTLEMENTDATE = TIMESTAMP '{DAY} 13:30:00'
                            AND DUID <> 'COAL1')) TO '{path}.new' (FORMAT parquet)""")
            con.close()
            os.replace(path + ".new", path)
            with mock.patch.object(build, "unit_output_gaps", return_value={DAY: note}):
                rec = build.run(raw, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-11"], now=NOW)
            self.assertFalse([s for s in rec["skipped"] if s.get("kind", "day") == "day" and s["day"] == DAY])
            i = (13 * 60 + 30) // 5 - 1
            for region in ("nsw", "vic"):
                d = json.loads(site.get_bytes(f"day/{region}/{DAY}.json"))
                self.assertEqual(d["output_missing"], [i], region)
                self.assertEqual(d["output_missing_note"], note)
                self.assertIn(note, d["notes"])
                for g, vals in d["output"].items():
                    self.assertIsNone(vals[i], f"{region} {g}: blank, not zero")
                    self.assertEqual(sum(v is None for v in vals), 1, f"{region} {g}: only the gap is blank")
                self.assertIsNone(d["charging"][i])
                self.assertEqual(len(d["price"]), 288)
                self.assertTrue(all(v is not None for v in d["price"] + d["demand"]), "price and demand stay complete")


class EarlyDay(unittest.TestCase):
    """A day whose price still comes from the early (provisional) files is marked and noted."""

    def test_an_early_day_is_marked(self):
        with tempfile.TemporaryDirectory() as t:
            raw, site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            make_raw(raw.root)
            folder = os.path.join(raw.root, "parquet", "DISPATCHPRICE", "version=1", "month=2026-11")
            os.rename(os.path.join(folder, "month__t.parquet"), os.path.join(folder, f"day-{DAY}__provisional__PUBLIC_DAILY_x.parquet"))
            build.run(raw, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-11"], now=NOW)
            nsw = json.loads(site.get_bytes(f"day/nsw/{DAY}.json"))
            self.assertTrue(nsw["provisional"])
            self.assertEqual(nsw["notes"][-1], build.PROVISIONAL_NOTE)
            self.assertTrue(json.loads(site.get_bytes("status.json"))["latest_day_provisional"])
            self.assertEqual(nsw["provisional_note"], build.PROVISIONAL_NOTE, "it says the report leaves some generators out")

    def test_every_generator_counts_where_the_collectors_hold_the_day(self):
        """AEMO's next-morning report has only the units it dispatches; the collectors' files have every unit."""
        import duckdb
        from unittest import mock

        def early(t, held=288, drop="WIND1"):
            raw, site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            make_raw(raw.root)
            folder = os.path.join(raw.root, "parquet", "DISPATCH_UNIT_SCADA", "version=1", "month=2026-11")
            con, old = duckdb.connect(), os.path.join(folder, "month__t.parquet")
            rows = con.execute(f"SELECT SETTLEMENTDATE, DUID, SCADAVALUE FROM read_parquet('{old}') WHERE SETTLEMENTDATE > TIMESTAMP '{DAY}' AND SETTLEMENTDATE <= TIMESTAMP '{DAY}' + INTERVAL 1 DAY").fetchall()
            con.execute(f"COPY (SELECT * FROM read_parquet('{old}') WHERE DUID <> '{drop}') TO '{os.path.join(folder, f'day-{DAY}__provisional__PUBLIC_DAILY_x.parquet')}' (FORMAT parquet)")
            os.remove(old)
            hours = [{} for _ in range(24)]
            for at, duid, mw in rows:
                i = round((at - datetime.fromisoformat(DAY)).total_seconds() / 300) - 1
                if duid != "GASQ":   # one the collectors lack: the report's stands
                    hours[i // 12].setdefault(duid, [None] * 12)[i % 12] = float(mw)
            for h, u in enumerate(hours):
                site.put_bytes(f"_collect/units/{DAY}/{h:02d}.json", json.dumps({"date": DAY, "hour": h, "units": u}).encode())
            site.put_bytes(f"_collect/day/{DAY}.json", json.dumps({"date": DAY, "held": {"scada": "1" * held + "0" * (288 - held)}}).encode())
            build.run(raw, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-11"], now=NOW)
            return {r: json.loads(site.get_bytes(f"day/{r}/{DAY}.json")) for r in ("nsw", "vic", "qld")}, json.loads(site.get_bytes("summary/nsw/2026.json"))
        with tempfile.TemporaryDirectory() as t:
            whole, year = early(t)
        with tempfile.TemporaryDirectory() as t:
            part, _ = early(t, held=287)
        with tempfile.TemporaryDirectory() as t:
            raw, site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            make_raw(raw.root)
            build.run(raw, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-11"], now=NOW)
            final = {r: json.loads(site.get_bytes(f"day/{r}/{DAY}.json")) for r in ("nsw", "vic", "qld")}
            final_year = json.loads(site.get_bytes("summary/nsw/2026.json"))
        for r in ("nsw", "vic", "qld"):
            self.assertEqual((whole[r]["output"], whole[r]["charging"]), (final[r]["output"], final[r]["charging"]), f"{r}: as AEMO's full records will have it")
        self.assertGreater(sum(final["nsw"]["output"]["wind"]), 0)
        self.assertLess(sum(part["nsw"]["output"].get("wind", [0.0])), 1, "the report's, where the collectors lack an interval")
        self.assertEqual((whole["nsw"]["provisional"], whole["nsw"]["provisional_note"], part["nsw"]["provisional_note"]), (True, build.WHOLE_UNITS_NOTE, build.PROVISIONAL_NOTE))
        self.assertEqual(year, final_year, "the yearly file follows")
        with tempfile.TemporaryDirectory() as t, mock.patch.object(build, "collected_units", side_effect=KeyError("held")):
            self.assertEqual(early(t)[0]["nsw"]["provisional_note"], build.PROVISIONAL_NOTE, "a fault there leaves the day as the report has it")


class BeforeFiveMinuteSettlement(unittest.TestCase):
    def test_weighted_price_weights_each_5_minute_price_before_five_minute_settlement_too(self):
        with tempfile.TemporaryDirectory() as t:
            raw, site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            make_raw_before_5ms(raw.root)
            rec = build.run(raw, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2021-09"],
                            now=datetime(2021, 10, 2, 0, 0, tzinfo=timezone.utc))
            p = json.loads(site.get_bytes("price/nsw/2021-09.json"))
            self.assertEqual(p["avg5"][29], 50.0, "the plain average is of the 5-minute price")
            # 5-minute: (20 x 1000 x 144 + 80 x 3000 x 144) / (1000 x 144 + 3000 x 144) = 65, as the AER weights it (the
            # half-hourly settlement tables here would give 25); energy (144 x 1000 + 144 x 3000) / 12 MWh
            self.assertEqual((p["weighted"][29], p["energy"][29]), (65.0, 48000.0))
            self.assertEqual(rec["written"]["day"], 0, "no unit output, so no day views")

    def test_raw_files_leave_out_settlement_tables_after_five_minute_settlement(self):
        listing = {"parquet/TRADINGPRICE/version=1/month=2021-09/a.parquet": 1, "parquet/TRADINGPRICE/version=1/month=2021-10/a.parquet": 1,
                   "parquet/DISPATCHPRICE/version=1/month=2021-10/a.parquet": 1}
        self.assertEqual(sorted(build.raw_keys(listing, ["2021-09", "2021-10"])),
                         ["parquet/DISPATCHPRICE/version=1/month=2021-10/a.parquet", "parquet/TRADINGPRICE/version=1/month=2021-09/a.parquet"])

    def test_spans(self):
        self.assertEqual(build.spans(["2024-02-27", "2024-03-01"]), {"first": "2024-02-27", "last": "2024-03-01", "missing": ["2024-02-28", "2024-02-29"]})
        self.assertEqual(build.spans(["2024-11", "2025-02"])["missing"], ["2024-12", "2025-01"])
        self.assertEqual(build.spans([]), {"first": None, "last": None, "missing": []})

    def test_public_names(self):
        ok = ["day/nsw/2026-11-15.json", "price/sa/2009-07.json", "link/vic1-nsw1/2010-01-02.json", "link/t-v-mnsp1/2026-12-01.json",
              "index.json", "status.json", "live/now.json", "live/status.json", "live/units.json", "live/off.json"]
        bad = ["day/nsw/2026-11-15.csv", "price/nsw/2009.json", "link/VIC1-NSW1/2010-01-02.json", "raw/DISPATCHPRICE.parquet",
               "parquet/DISPATCHPRICE/version=1/month=2026-11/a.parquet", "bids/all-units.json", "link/vic1-nsw1/2010-01.json",
               "live/history.json", "live/now.csv"]
        for k in ok:
            self.assertRegex(k, build.SITE_KEYS)
        for k in bad:
            self.assertNotRegex(k, build.SITE_KEYS)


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

    def test_older_files_without_a_last_changed_time(self):
        # Some of AEMO's older files have no LASTCHANGED column; the build keeps one copy of each row anyway.
        import duckdb
        con = duckdb.connect()
        for path in Path(self.raw.root, "parquet", "DISPATCH_UNIT_SCADA").rglob("*.parquet"):
            con.execute(f"COPY (SELECT * EXCLUDE (LASTCHANGED) FROM read_parquet('{path}')) TO '{path}.tmp' (FORMAT parquet)")
            os.replace(f"{path}.tmp", path)
        build._COLUMNS.clear()
        rec = build.run(*self.args, now=NOW)
        self.assertEqual(rec["written"]["day"], 5)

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


class PricesOnly(unittest.TestCase):
    def test_only_the_price_files(self):
        with tempfile.TemporaryDirectory() as t:
            raw, site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            make_raw(raw.root)
            rec = build.run(raw, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-11"], now=NOW, only="prices")
            keys = sorted(site.list(""))
            self.assertTrue(keys and all(k.startswith(("price/", "monthly/")) for k in keys), keys)
            self.assertEqual(rec["written"]["price"], 5)
            self.assertEqual(rec["monthly"]["written"], 5, "the monthly price files follow the price files")


class FuelOverride(unittest.TestCase):
    def test_a_unit_counted_under_another_group_than_its_genset_record(self):
        import duckdb
        rows = dict(duckdb.connect().execute(
            f"SELECT DUID, {build.fuel_case('src')} FROM (VALUES ('GERMCRK', 'Landfill biogas methane'), "
            "('OTHER1', 'Landfill biogas methane'), ('GAS1', 'Natural Gas (Pipeline)'), ('NONE1', NULL)) t(DUID, src)").fetchall())
        self.assertEqual(rows, {"GERMCRK": "gas", "OTHER1": "other", "GAS1": "gas", "NONE1": "other"})

    def test_the_record_counts_it_the_same(self):
        from display import record
        self.assertEqual(record.kind_of("Landfill biogas methane", "GERMCRK"), "gas")
        self.assertEqual(record.kind_of("Landfill biogas methane", "OTHER1"), "other")


class RooftopNote(unittest.TestCase):
    def test_why_a_day_has_no_rooftop_solar(self):
        from datetime import datetime as dt
        built = "2026-12-19T09:35:44+00:00"
        part = [(dt(2024, 9, 5, 0, 0) + build.timedelta(minutes=30 * k), 1.0) for k in range(1, 49) if k not in (26, 27)]
        self.assertEqual(build.rooftop_note(date(2024, 9, 5), part, built),
                         "AEMO's rooftop solar estimate for this day is missing the half-hours ending 13:00 and 13:30, so rooftop solar isn't included.")
        self.assertIn("isn't stored yet", build.rooftop_note(date(2026, 12, 17), [], built), "a recent day: not yet in")
        self.assertEqual(build.rooftop_note(date(2020, 1, 1), [], built), "AEMO's records have no rooftop solar estimate for this day, so rooftop solar isn't included.")
        self.assertEqual(build.rooftop_note(date(2015, 1, 1), [], built), "AEMO's rooftop solar estimates begin in August 2016.")


class RooftopGapAndGeneration(unittest.TestCase):
    def test_a_known_rooftop_gap_is_written_with_blanks(self):
        from datetime import datetime as dt
        part = [(dt(2024, 9, 5) + build.timedelta(minutes=30 * k), 100.0 + k) for k in range(1, 49) if k not in (26, 27)]
        slots = build.rooftop_slots(date(2024, 9, 5), part)
        self.assertEqual(len(slots), 48)
        self.assertEqual([i for i, v in enumerate(slots) if v is None], [25, 26], "the half-hours ending 13:00 and 13:30")
        self.assertIn("2024-09-05", build.unit_output_gaps(table="ROOFTOP_PV_ACTUAL"))
        self.assertIn("rooftop solar estimate for the half-hours ending 13:00 and 13:30", build.known_gaps()["2024-09-05"])

    def test_a_run_that_writes_marks_a_new_generation(self):
        import atexit
        from aemo import r2
        wrote, hooks = {}, []

        class Fake:
            def __init__(self, *a, **kw): pass
            def put_bytes(self, k, data): wrote[k] = data
            def delete(self, keys): wrote.setdefault("_deleted", []).extend(keys)
        orig_bucket, orig_register = r2.R2Bucket, atexit.register
        r2.R2Bucket, atexit.register = Fake, hooks.append
        try:
            b = build.site_bucket("k", "s")
            b.put_bytes("day/sa/2026-12-18.json", b"{}")
            b.delete(["x.json"])
        finally:
            r2.R2Bucket, atexit.register = orig_bucket, orig_register
        self.assertNotIn("generation.json", wrote, "written at the end of the run")
        for h in hooks:
            h()
        doc = json.loads(wrote["generation.json"])
        self.assertEqual(doc["files_written"], 2)
        self.assertRegex(doc["generation"], r"^\d{8}T\d{6}Z-")
        self.assertRegex("generation.json", build.SITE_KEYS)

    def test_a_run_that_writes_nothing_leaves_the_generation(self):
        import atexit
        from aemo import r2
        wrote, hooks = {}, []

        class Fake:
            def __init__(self, *a, **kw): pass
            def put_bytes(self, k, data): wrote[k] = data
        orig_bucket, orig_register = r2.R2Bucket, atexit.register
        r2.R2Bucket, atexit.register = Fake, hooks.append
        try:
            build.site_bucket("k", "s")
        finally:
            r2.R2Bucket, atexit.register = orig_bucket, orig_register
        for h in hooks:
            h()
        self.assertEqual(wrote, {})
