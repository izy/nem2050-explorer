"""The data site's bid files (scripts/display/bids.py), built from a made-up raw store: offers kept as change
points over the calendar month's 5-minute intervals (the first morning from the trading day before), a run
of nulls where no bid was made, band prices by trading day, dispatch targets with consumption below
zero, two-way units' and loads' bids to consume under LOAD, prices by region, the months rebuilt, slugs,
the units index, and only listed kinds of file in the public bucket.
"""
import json
import os
import re
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import bids, build  # noqa: E402

NOW = datetime(2026, 12, 18, 3, 0, tzinfo=timezone.utc)
BANDS = ", ".join(f"BANDAVAIL{k}" for k in range(1, 11))
PRICES = ", ".join(f"PRICEBAND{k}" for k in range(1, 11))


def make_bid_raw(root: str) -> None:
    import duckdb

    con = duckdb.connect()

    def write(sql: str, table: str, part: str) -> None:
        path = os.path.join(root, "parquet", table, "version=1", part, "data.parquet")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    # 5-minute intervals from 31 Oct 04:05 (the trading day before 1 Nov) to 1 Dec 04:00.
    ivals = ("SELECT TIMESTAMP '2026-10-31 04:05:00' + INTERVAL (i * 5) MINUTE AS t FROM range(288 * 31) r(i)")
    tday = "CAST(t - INTERVAL 245 MINUTE AS DATE)"
    lc = "TIMESTAMP '2026-12-02 00:00:00'"
    # COAL1: 600 MW available; band 1 rises from 300 to 350 MW at the interval ending 08:25 on 1 Nov; no
    # bid for the six intervals ending 16:45 to 17:10 on 2 Nov. BATT1 offers to generate (band 3 rising
    # each of its first ten intervals of the month) and bids to charge. PUMP1 is a load.
    rows = f"""
SELECT 'COAL1' AS DUID, 'GEN' AS DIRECTION, t, 600.0 AS MAXAVAIL,
       CASE WHEN t >= TIMESTAMP '2026-11-01 08:25:00' THEN 350.0 ELSE 300.0 END AS b1, 200.0 AS b2, 100.0 AS b3
FROM ({ivals}) WHERE NOT (t > TIMESTAMP '2026-11-02 16:40:00' AND t <= TIMESTAMP '2026-11-02 17:10:00')
UNION ALL SELECT 'BATT1', 'GEN', t, 100.0, 0.0, 50.0,
       CASE WHEN t > TIMESTAMP '2026-11-01 00:00:00' AND t <= TIMESTAMP '2026-11-01 00:50:00'
            THEN CAST(epoch(t - TIMESTAMP '2026-11-01 00:00:00') / 300 AS DOUBLE) ELSE 50.0 END FROM ({ivals})
UNION ALL SELECT 'BATT1', 'LOAD', t, 100.0, 100.0, 0.0, 0.0 FROM ({ivals})
UNION ALL SELECT 'PUMP1', 'LOAD', t, 200.0, 200.0, 0.0, 0.0 FROM ({ivals})
UNION ALL SELECT 'W/HOE#1', 'GEN', t, 250.0, 250.0, 0.0, 0.0 FROM ({ivals})
UNION ALL SELECT 'NOWHERE1', 'GEN', t, 10.0, 10.0, 0.0, 0.0 FROM ({ivals})
UNION ALL SELECT 'DRX1', 'GEN', t, 5.0, 5.0, 0.0, 0.0 FROM ({ivals})"""
    per = f"""SELECT {tday} AS SETTLEMENTDATE, DUID, 'ENERGY' AS BIDTYPE, DIRECTION, t AS INTERVAL_DATETIME,
                     1 AS PERIODID, MAXAVAIL, b1 AS BANDAVAIL1, b2 AS BANDAVAIL2, b3 AS BANDAVAIL3, 0.0 AS BANDAVAIL4,
                     0.0 AS BANDAVAIL5, 0.0 AS BANDAVAIL6, 0.0 AS BANDAVAIL7, 0.0 AS BANDAVAIL8, 0.0 AS BANDAVAIL9,
                     0.0 AS BANDAVAIL10, {lc} AS LASTCHANGED FROM ({rows})"""
    write(f"SELECT * FROM ({per}) WHERE SETTLEMENTDATE < DATE '2026-11-01'", "BIDPEROFFER_D", "month=2026-10")
    write(f"SELECT * FROM ({per}) WHERE SETTLEMENTDATE >= DATE '2026-11-01'", "BIDPEROFFER_D", "month=2026-11")
    # FCAS rows are left out
    write(f"""SELECT DATE '2026-11-01' AS SETTLEMENTDATE, 'COAL1' AS DUID, 'RAISEREG' AS BIDTYPE, 'GEN' AS DIRECTION,
              TIMESTAMP '2026-11-01 05:00:00' AS INTERVAL_DATETIME, 1 AS PERIODID, 9.0 AS MAXAVAIL,
              {", ".join(f"9.0 AS BANDAVAIL{k}" for k in range(1, 11))}, {lc} AS LASTCHANGED""",
          "BIDPEROFFER_D", "month=2026-11b")
    # Band prices: the trading day's date in hundreds, so each day's set can be told apart.
    days = "SELECT DATE '2026-10-31' + INTERVAL (d) DAY AS SETTLEMENTDATE FROM range(31) r(d)"
    write(f"""SELECT CAST(SETTLEMENTDATE AS TIMESTAMP) AS SETTLEMENTDATE, u.DUID, 'ENERGY' AS BIDTYPE, u.DIRECTION,
                     {", ".join(f"(day(SETTLEMENTDATE) * 100 + {k}) * (CASE WHEN u.DIRECTION = 'LOAD' THEN -1 ELSE 1 END) AS PRICEBAND{k}" for k in range(1, 11))},
                     {lc} AS LASTCHANGED
              FROM ({days}), (VALUES ('COAL1', 'GEN'), ('BATT1', 'GEN'), ('BATT1', 'LOAD'), ('PUMP1', 'LOAD'), ('W/HOE#1', 'GEN'), ('NOWHERE1', 'GEN'), ('DRX1', 'GEN')) u(DUID, DIRECTION)""",
          "BIDDAYOFFER_D", "month=2026-11")
    month = "SELECT TIMESTAMP '2026-11-01 00:05:00' + INTERVAL (i * 5) MINUTE AS t FROM range(288 * 30) r(i)"
    write(f"""SELECT t AS SETTLEMENTDATE, 1 AS RUNNO, DUID, 0 AS INTERVENTION, mw AS TOTALCLEARED, {lc} AS LASTCHANGED FROM ({month}),
              (VALUES ('COAL1', 500.0), ('PUMP1', 120.0), ('W/HOE#1', 0.0), ('OTHER9', 77.0), ('DRX1', 5.0)) u(DUID, mw)
              UNION ALL SELECT t, 1, 'BATT1', 0, CASE WHEN t <= TIMESTAMP '2026-11-01 08:00:00' THEN -40.0 ELSE 80.0 END, {lc} FROM ({month})
              UNION ALL SELECT TIMESTAMP '2026-11-01 00:05:00', 1, 'COAL1', 1, 999.0, {lc}""", "DISPATCHLOAD", "month=2026-11")
    write(f"""SELECT t AS SETTLEMENTDATE, 1 AS RUNNO, r AS REGIONID, 0 AS INTERVENTION, p AS RRP, {lc} AS LASTCHANGED FROM ({month}),
              (VALUES ('NSW1', 90.0), ('SA1', -20.5), ('QLD1', 60.0)) v(r, p)
              UNION ALL SELECT TIMESTAMP '2026-11-01 00:05:00', 1, 'NSW1', 1, 9999.0, {lc}""", "DISPATCHPRICE", "month=2026-11")
    write("""SELECT * FROM (VALUES ('COAL1', 'NSW1', 'GENERATOR', 'BAYS', 'P1', TIMESTAMP '2000-01-01', TIMESTAMP '2999-12-31'),
                                  ('BATT1', 'SA1', 'BIDIRECTIONAL', 'BIGB', 'P2', TIMESTAMP '2024-06-03', TIMESTAMP '2999-12-31'),
                                  ('PUMP1', 'QLD1', 'LOAD', 'WIVP', 'P3', TIMESTAMP '2000-01-01', TIMESTAMP '2999-12-31'),
                                  ('W/HOE#1', 'QLD1', 'GENERATOR', 'WIVH', 'P3', TIMESTAMP '2000-01-01', TIMESTAMP '2999-12-31'),
                                  ('DRX1', 'NSW1', 'LOAD', 'DRS', 'P1', TIMESTAMP '2000-01-01', TIMESTAMP '2999-12-31'))
              v(DUID, REGIONID, DISPATCHTYPE, STATIONID, PARTICIPANTID, START_DATE, END_DATE)""", "DUDETAILSUMMARY", "snapshot=2026-12")
    write(f"""SELECT * FROM (VALUES ('BAYS', 'Coal Station', {lc}), ('BIGB', 'Big Battery', {lc}), ('WIVP', 'Pumps', {lc}),
                                   ('WIVH', 'Hydro Station', {lc}), ('DRS', 'DR Site', {lc})) v(STATIONID, STATIONNAME, LASTCHANGED)""", "STATION", "snapshot=2026-12")
    write(f"""SELECT * FROM (VALUES ('P1', 'First Energy Pty Ltd', {lc}), ('P2', 'Second Storage Pty Ltd', {lc}),
                                   ('P3', 'Third Water Pty Ltd', {lc})) v(PARTICIPANTID, NAME, LASTCHANGED)""", "PARTICIPANT", "snapshot=2026-12")
    write("""SELECT * FROM (VALUES ('COAL1', 'G1', TIMESTAMP '2000-01-01', 1), ('BATT1', 'G2', TIMESTAMP '2000-01-01', 1),
                                  ('W/HOE#1', 'G3', TIMESTAMP '2000-01-01', 1)) v(DUID, GENSETID, EFFECTIVEDATE, VERSIONNO)""",
          "DUALLOC", "snapshot=2026-12")
    write("""SELECT * FROM (VALUES ('G1', 'Black coal'), ('G2', 'Battery Storage'), ('G3', 'Hydro')) v(GENSETID, CO2E_ENERGY_SOURCE)""",
          "GENUNITS", "snapshot=2026-12")


def make_old_month(root: str, m: str = "2019-11", before: str = "2019-10-31", version: int = 1) -> None:
    """A 30-day month (November 2019) without a DIRECTION column: half-hourly trading prices, a load under its own DUID. Any other
    month also has a demand response unit, registered as such."""
    import duckdb

    con = duckdb.connect()

    def write(sql: str, table: str, part: str) -> None:
        path = os.path.join(root, "parquet", table, f"version={version}", part, "data.parquet")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

    units = "('OLDG1'), ('OLDL1')" + ("" if m == "2019-11" else ", ('OLDD1')")
    ivals = f"SELECT TIMESTAMP '{before} 04:05:00' + INTERVAL (i * 5) MINUTE AS t FROM range(288 * 31) r(i)"
    write(f"""SELECT CAST(t - INTERVAL 245 MINUTE AS DATE) AS SETTLEMENTDATE, DUID, 'ENERGY' AS BIDTYPE, t AS INTERVAL_DATETIME,
                     1 AS PERIODID, 100.0 AS MAXAVAIL, 100.0 AS BANDAVAIL1, {", ".join(f"0.0 AS BANDAVAIL{k}" for k in range(2, 11))}
              FROM ({ivals}), (VALUES {units}) u(DUID)""", "BIDPEROFFER_D", f"month={m}")
    days = f"SELECT DATE '{before}' + INTERVAL (d) DAY AS SETTLEMENTDATE FROM range(31) r(d)"
    write(f"""SELECT CAST(SETTLEMENTDATE AS TIMESTAMP) AS SETTLEMENTDATE, DUID, 'ENERGY' AS BIDTYPE,
                     {", ".join(f"{k * 10}.0 AS PRICEBAND{k}" for k in range(1, 11))}
              FROM ({days}), (VALUES {units}) u(DUID)""", "BIDDAYOFFER_D", f"month={m}")
    month = f"SELECT TIMESTAMP '{m}-01 00:05:00' + INTERVAL (i * 5) MINUTE AS t FROM range(288 * 30) r(i)"
    write(f"""SELECT t AS SETTLEMENTDATE, DUID, 0 AS INTERVENTION, 30.0 AS TOTALCLEARED FROM ({month}), (VALUES {units}) u(DUID)""",
          "DISPATCHLOAD", f"month={m}")
    write(f"SELECT t AS SETTLEMENTDATE, 'VIC1' AS REGIONID, 0 AS INTERVENTION, 40.0 AS RRP FROM ({month})", "DISPATCHPRICE", f"month={m}")
    halves = f"SELECT TIMESTAMP '{m}-01 00:30:00' + INTERVAL (i * 30) MINUTE AS t FROM range(48 * 30) r(i)"
    write(f"SELECT t AS SETTLEMENTDATE, 'VIC1' AS REGIONID, 42.0 AS RRP FROM ({halves})", "TRADINGPRICE", f"month={m}")
    write("""SELECT * FROM (VALUES ('OLDG1', 'VIC1', 'GENERATOR', NULL, 'S1', 'P1', TIMESTAMP '2000-01-01', TIMESTAMP '2999-12-31'),
                                  ('OLDL1', 'VIC1', 'LOAD', NULL, 'S1', 'P1', TIMESTAMP '2000-01-01', TIMESTAMP '2999-12-31'),
                                  ('OLDD1', 'VIC1', 'LOAD', 'WDR', 'S1', 'P1', TIMESTAMP '2021-10-24', TIMESTAMP '2999-12-31'))
              v(DUID, REGIONID, DISPATCHTYPE, DISPATCHSUBTYPE, STATIONID, PARTICIPANTID, START_DATE, END_DATE)""", "DUDETAILSUMMARY", "snapshot=2026-12")
    write("SELECT 'S1' AS STATIONID, 'Old Station' AS STATIONNAME", "STATION", "snapshot=2026-12")
    write("SELECT 'P1' AS PARTICIPANTID, 'Old Company' AS NAME", "PARTICIPANT", "snapshot=2026-12")
    write("SELECT 'OLDG1' AS DUID, 'G9' AS GENSETID, TIMESTAMP '2000-01-01' AS EFFECTIVEDATE, 1 AS VERSIONNO", "DUALLOC", "snapshot=2026-12")
    write("SELECT 'G9' AS GENSETID, 'Brown coal' AS CO2E_ENERGY_SOURCE", "GENUNITS", "snapshot=2026-12")


class Month(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        make_bid_raw(cls.tmp.name)
        cls.files, cls.units, cls.skipped, cls.latest = bids.build_month(cls.tmp.name, "2026-11", "now", build.credit)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_one_file_per_unit_and_per_region(self):
        self.assertEqual(sorted(k for k in self.files if not k.startswith("bids/stack/")), ["bids/price/nsw/2026-11.json", "bids/price/qld/2026-11.json", "bids/price/sa/2026-11.json",
                                              "bids/unit/batt1/2026-11.json", "bids/unit/coal1/2026-11.json", "bids/unit/drx1/2026-11.json",
                                              "bids/unit/pump1/2026-11.json", "bids/unit/w-hoe-1/2026-11.json"])
        self.assertEqual(self.skipped, [{"kind": "bids", "unit": "NOWHERE1", "month": "2026-11", "why": "no region in AEMO's registration records"}])
        for k in self.files:
            self.assertTrue(build.SITE_KEYS.match(k), k)

    def test_one_stack_file_per_region_per_day_from_the_unit_files(self):
        stacks = sorted(k for k in self.files if k.startswith("bids/stack/"))
        self.assertEqual(len(stacks), 3 * 30, "three regions, thirty days")
        for k in self.files:
            if k.startswith("bids/stack/"):
                self.assertTrue(build.SITE_KEYS.match(k), k)
        units = {f["duid"]: f for k, f in self.files.items() if k.startswith("bids/unit/")}
        prices = {f["region"]: f["price"] for k, f in self.files.items() if k.startswith("bids/price/")}
        for key in stacks:
            st = self.files[key]
            d = (date.fromisoformat(st["date"]) - date(2026, 11, 1)).days
            i0 = d * 288
            self.assertEqual(st["price"], prices[st["region"]][i0:i0 + 288])
            self.assertEqual([u["unit"] for u in st["units"]], sorted(u["unit"] for u in st["units"]))
            for u in st["units"]:
                f = units[u["unit"]]
                self.assertEqual(f["region"], st["region"])
                self.assertEqual(u["target"], f["target"][i0:i0 + 288])
                self.assertEqual((u["station"], u["company"], u["fuel"], u["kind"]), (f["station"], f["company"], f["fuel"], f["type"]))
                for dr, b in u["bids"].items():
                    self.assertTrue(set(b["prices"]) <= {(date.fromisoformat(st["date"]) - timedelta(days=1)).isoformat(), st["date"]})
                    self.assertEqual(b["runs"][0][0], 0, "the bid in force at midnight comes first")
                    # Each interval of the day has the bid the unit file has for it.
                    full = f["bids"][dr]["runs"]
                    for i in (0, 47, 48, 150, 287):
                        want = [r for r in full if r[0] <= i0 + i][-1][1:]
                        got = [r for r in b["runs"] if r[0] <= i][-1][1:]
                        self.assertEqual(got, want, (key, u["unit"], dr, i))

    def test_offers_as_change_points_with_a_gap(self):
        c = self.files["bids/unit/coal1/2026-11.json"]
        runs = c["bids"]["GEN"]["runs"]
        i_0825 = (8 * 60 + 25) // 5 - 1
        gap = 288 + (16 * 60 + 45) // 5 - 1
        self.assertEqual(runs[0], [0, 600, 300, 200, 100, 0, 0, 0, 0, 0, 0, 0], "the first morning, from the trading day before")
        self.assertEqual(runs[1][:3], [i_0825, 600, 350])
        self.assertEqual(runs[2], [gap] + [None] * 11, "six intervals with no bid")
        self.assertEqual(runs[3][:3], [gap + 6, 600, 350])
        self.assertEqual(len(runs), 4)
        self.assertEqual((c["days"], c["first_day"], c["first_interval_end"]), (30, "2026-11-01", "2026-11-01T00:05"))
        self.assertEqual((c["station"], c["fuel"], c["type"], c["company"], c["region"]), ("Coal Station", "coal", "GENERATOR", "First Energy Pty Ltd", "NSW1"))

    def test_band_prices_by_trading_day(self):
        p = self.files["bids/unit/coal1/2026-11.json"]["bids"]["GEN"]["prices"]
        self.assertEqual(sorted(p)[0], "2026-10-31", "the first morning uses the trading day before")
        self.assertEqual(p["2026-10-31"][:2], [3101, 3102])
        self.assertEqual(p["2026-11-30"][9], 3010)

    def test_targets_with_consumption_below_zero(self):
        c = self.files["bids/unit/coal1/2026-11.json"]["target"]
        self.assertEqual((len(c), c[0], c[-1]), (8640, 999, 500), "the first interval's target from AEMO's physical (intervention) run")
        b = self.files["bids/unit/batt1/2026-11.json"]
        self.assertEqual((b["target"][0], b["target"][95], b["target"][96]), (-40, -40, 80), "two-way units as AEMO signs them")
        self.assertEqual(sorted(b["bids"]), ["GEN", "LOAD"])
        self.assertEqual([r[0] for r in b["bids"]["GEN"]["runs"]][:11], list(range(11)), "band 3 rises each of the first ten intervals")
        p = self.files["bids/unit/pump1/2026-11.json"]
        self.assertEqual((p["target"][0], sorted(p["bids"])), (-120, ["LOAD"]), "a load's consumption turned round")
        self.assertEqual(self.files["bids/unit/w-hoe-1/2026-11.json"]["target"][0], 0)
        d = self.files["bids/unit/drx1/2026-11.json"]
        self.assertEqual((d["target"][0], sorted(d["bids"]), d["type"], d["demand_response"]), (5, ["GEN"], "LOAD", True),
                         "a demand response unit's cut stays above zero")
        self.assertEqual([self.files[f"bids/unit/{k}/2026-11.json"]["demand_response"] for k in ("coal1", "batt1", "pump1")],
                         [False, False, False])

    def test_prices_by_region(self):
        n = self.files["bids/price/nsw/2026-11.json"]
        self.assertEqual((len(n["price"]), n["price"][0], n["trading_price"]), (8640, 90, None))
        self.assertEqual(self.files["bids/price/sa/2026-11.json"]["price"][5], -20.5)

    def test_slugs(self):
        self.assertEqual((bids.slug("W/HOE#1"), bids.slug("TARONG#2"), bids.slug("CALL_B_1"), bids.slug("BW01")),
                         ("w-hoe-1", "tarong-2", "call-b-1", "bw01"))
        self.assertEqual(self.units["w-hoe-1"]["duid"], "W/HOE#1")


class OldMonth(unittest.TestCase):
    def test_before_five_minute_settlement_and_a_load_without_direction(self):
        with tempfile.TemporaryDirectory() as t:
            make_old_month(t)
            files, units, _, _ = bids.build_month(t, "2019-11", "now", build.credit)
            v = files["bids/price/vic/2019-11.json"]
            self.assertEqual((len(v["trading_price"]), v["trading_price"][0], v["price"][0]), (1440, 42, 40))
            self.assertEqual(sorted(files["bids/unit/oldl1/2019-11.json"]["bids"]), ["LOAD"])
            self.assertEqual(files["bids/unit/oldl1/2019-11.json"]["target"][0], -30)
            self.assertEqual(sorted(files["bids/unit/oldg1/2019-11.json"]["bids"]), ["GEN"])
            self.assertEqual(files["bids/unit/oldg1/2019-11.json"]["bids"]["GEN"]["prices"]["2019-11-01"][0], 10)


class ColumnsPerSetOfFiles(unittest.TestCase):
    def test_a_batch_with_new_files_reads_their_columns(self):
        """The bid build swaps each batch's files in and out of one folder: the oldest bids have no
        DIRECTION column, the newest do, and each batch must see its own (a cached answer from the first
        batch once merged two-way units' offers to generate and to consume)."""
        import duckdb

        with tempfile.TemporaryDirectory() as t:
            def put(month, cols):
                path = os.path.join(t, "parquet", "BIDPEROFFER_D", "version=1", f"month={month}", "a.parquet")
                os.makedirs(os.path.dirname(path), exist_ok=True)
                duckdb.connect().execute(f"COPY (SELECT {cols}) TO '{path}' (FORMAT parquet)")
                return path

            old = put("2010-01", "'X' AS DUID")
            self.assertNotIn("DIRECTION", build.columns(t, "BIDPEROFFER_D"))
            os.remove(old)
            put("2025-12", "'X' AS DUID, 'LOAD' AS DIRECTION")
            self.assertIn("DIRECTION", build.columns(t, "BIDPEROFFER_D"), "the next batch's files, not the first batch's answer")


class NamesAsAtTheMonth(unittest.TestCase):
    """Company names as at each month's end: who was registered from AEMO's dated rows, and the name as it
    stood when the month ended, from every snapshot, so a sale or a renaming shows each company only for
    its own months, even where a month's snapshot was made after a later change."""

    def test_every_snapshot_of_the_names(self):
        listing = {f"parquet/{t}/version=1/snapshot={s}/data.parquet": 1 for t in ("PARTICIPANT", "STATION", "DUDETAILSUMMARY")
                   for s in ("2026-09", "2026-11", "2026-12")}
        keys = bids.raw_keys(listing, ["2026-10", "2026-11"])
        for t in ("PARTICIPANT", "STATION"):
            self.assertEqual(sorted(k.split("/")[3] for k in keys if f"/{t}/" in k), ["snapshot=2026-09", "snapshot=2026-11", "snapshot=2026-12"])
        self.assertEqual(sorted(k.split("/")[3] for k in keys if "/DUDETAILSUMMARY/" in k), ["snapshot=2026-12"], "dated rows: newest only")
        self.assertEqual(bids.as_at_order(False, "2026-12-01 00:00:00"), "ORDER BY snapshot DESC", "no LASTCHANGED: the newest snapshot")

    def test_a_sale_and_a_renaming(self):
        import duckdb

        with tempfile.TemporaryDirectory() as t:
            make_bid_raw(t)
            con = duckdb.connect()

            def write(sql, table, part):
                path = os.path.join(t, "parquet", table, "version=1", part, "data.parquet")
                os.makedirs(os.path.dirname(path), exist_ok=True)
                con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

            # COAL1's company went by another name in November's snapshot.
            write("""SELECT * FROM (VALUES ('P1', 'First Energy (then) Pty Ltd', TIMESTAMP '2026-01-01'), ('P2', 'Second Storage Pty Ltd', TIMESTAMP '2026-01-01'),
                                       ('P3', 'Third Water Pty Ltd', TIMESTAMP '2026-01-01')) v(PARTICIPANTID, NAME, LASTCHANGED)""",
                  "PARTICIPANT", "snapshot=2026-11")
            files, *_ = bids.build_month(t, "2026-11", "now", build.credit)
            self.assertEqual(files["bids/unit/coal1/2026-11.json"]["company"], "First Energy (then) Pty Ltd", "the name as at the month")
            # SOLD1 passed from P1 to P3 on 10 November: October shows P1, November (registration at month end) P3.
            write("""SELECT * FROM (VALUES ('SOLD1', 'NSW1', 'GENERATOR', 'BAYS', 'P1', TIMESTAMP '2000-01-01', TIMESTAMP '2026-11-10'),
                                       ('SOLD1', 'NSW1', 'GENERATOR', 'BAYS', 'P3', TIMESTAMP '2026-11-10', TIMESTAMP '2999-12-31'))
                     v(DUID, REGIONID, DISPATCHTYPE, STATIONID, PARTICIPANTID, START_DATE, END_DATE)""", "DUDETAILSUMMARY", "snapshot=2026-11")
            con.execute("CREATE TEMP TABLE bidders AS SELECT 'SOLD1' AS DUID")
            fuel = build.fuel_case("mode(nullif(trim(g.CO2E_ENERGY_SOURCE), ''))")
            got = {}
            for m in ("2026-10", "2026-11"):
                row = con.execute(bids.units_sql(os.path.abspath(t), m, True, True, fuel)).fetchall()
                got[m] = (row[0][4], row[0][5])
            self.assertEqual(got, {"2026-10": ("P1", "First Energy (then) Pty Ltd"), "2026-11": ("P3", "Third Water Pty Ltd")})
            # P4 was renamed on 3 December, after November ended, yet November's snapshot (made in
            # December) already has the new name: November keeps the old one, December takes the new.
            write("SELECT * FROM (VALUES ('P4', 'Fourth Power Pty Ltd', TIMESTAMP '2020-05-01')) v(PARTICIPANTID, NAME, LASTCHANGED)",
                  "PARTICIPANT", "snapshot=2026-10")
            write("""SELECT * FROM (VALUES ('P4', 'Fourth Power (renamed) Pty Ltd', TIMESTAMP '2026-12-03 11:32:49'),
                                       ('P1', 'First Energy (then) Pty Ltd', TIMESTAMP '2026-01-01')) v(PARTICIPANTID, NAME, LASTCHANGED)""",
                  "PARTICIPANT", "snapshot=2026-11")
            write("""SELECT * FROM (VALUES ('MACQ1', 'NSW1', 'GENERATOR', 'BAYS', 'P4', TIMESTAMP '2000-01-01', TIMESTAMP '2999-12-31'))
                     v(DUID, REGIONID, DISPATCHTYPE, STATIONID, PARTICIPANTID, START_DATE, END_DATE)""", "DUDETAILSUMMARY", "snapshot=2026-10")
            con.execute("CREATE OR REPLACE TEMP TABLE bidders AS SELECT 'MACQ1' AS DUID")
            names = {m: con.execute(bids.units_sql(os.path.abspath(t), m, True, True, fuel)).fetchall()[0][5] for m in ("2026-11", "2026-12")}
            self.assertEqual(names, {"2026-11": "Fourth Power Pty Ltd", "2026-12": "Fourth Power (renamed) Pty Ltd"})


class Run(unittest.TestCase):
    def test_a_month_s_directions_never_depend_on_the_months_built_beside_it(self):
        with tempfile.TemporaryDirectory() as t:
            make_bid_raw(t)  # bids with directions, beside a month without them
            make_old_month(t, version=2)
            files, *_ = bids.build_month(t, "2019-11", "now", build.credit)
            load, gen = files["bids/unit/oldl1/2019-11.json"], files["bids/unit/oldg1/2019-11.json"]
            self.assertEqual((list(load["bids"]), load["demand_response"], set(load["target"])), (["LOAD"], False, {-30}))
            self.assertEqual((list(gen["bids"]), gen["demand_response"], set(gen["target"])), (["GEN"], False, {30}))
            self.assertNotIn("rebuilt", load)
            files, *_ = bids.build_month(t, "2026-11", "now", build.credit)
            self.assertEqual({k.split("/")[2]: list(f["bids"]) for k, f in files.items() if k.startswith("bids/unit/")},
                             {"batt1": ["GEN", "LOAD"], "coal1": ["GEN"], "drx1": ["GEN"], "pump1": ["LOAD"], "w-hoe-1": ["GEN"]})

    def test_a_rebuilt_month_says_so_and_keeps_demand_response_apart(self):
        import duckdb

        from display import bids_check

        with tempfile.TemporaryDirectory() as t:
            make_old_month(t, "2022-06", "2022-05-31")
            files, _, skipped, _ = bids.build_month(t, "2022-06", "now", build.credit)
            self.assertEqual(skipped, [])
            got = {f["duid"]: (list(f["bids"]), f["demand_response"], set(f["target"])) for k, f in files.items() if k.startswith("bids/unit/")}
            self.assertEqual(got, {"OLDG1": (["GEN"], False, {30}), "OLDL1": (["LOAD"], False, {-30}), "OLDD1": (["GEN"], True, {30})})
            for k, f in files.items():
                if not k.startswith("bids/price/"):
                    self.assertTrue(f["rebuilt"])
                    self.assertIn("worked out here from AEMO's record of every bid and rebid", f["method"])
            con = duckdb.connect()
            for sl in ("oldg1", "oldl1", "oldd1"):
                f, p = files[f"bids/unit/{sl}/2022-06.json"], files["bids/price/vic/2022-06.json"]
                raw = bids_check.from_raw(con, os.path.abspath(t), f["duid"], "VIC1", "2022-06-02", False, False)
                self.assertFalse(any(bids_check.compare(f, bids_check.from_file(f, p, 1), raw).values()), sl)

    def test_a_load_whose_rebuilt_offers_say_gen_still_bids_to_consume(self):
        """AEMO's reserve trader units (registered as loads) keep offers from before directions; the rebuilt files say GEN there."""
        import duckdb

        from display import bids_check

        with tempfile.TemporaryDirectory() as t:
            make_old_month(t, "2022-06", "2022-05-31")
            for table in bids.BID_TABLES:
                path = os.path.join(t, "parquet", table, "version=1", "month=2022-06", "data.parquet")
                duckdb.connect().execute(f"COPY (SELECT *, 'GEN' AS DIRECTION FROM read_parquet('{path}')) TO '{path}.new' (FORMAT parquet)")
                os.replace(path + ".new", path)
            files, *_ = bids.build_month(t, "2022-06", "now", build.credit)
            got = {f["duid"]: (list(f["bids"]), f["demand_response"]) for k, f in files.items() if k.startswith("bids/unit/")}
            self.assertEqual(got, {"OLDG1": (["GEN"], False), "OLDL1": (["LOAD"], False), "OLDD1": (["GEN"], True)})
            f, p = files["bids/unit/oldl1/2022-06.json"], files["bids/price/vic/2022-06.json"]
            raw = bids_check.from_raw(duckdb.connect(), os.path.abspath(t), "OLDL1", "VIC1", "2022-06-02", True, False)
            self.assertFalse(any(bids_check.compare(f, bids_check.from_file(f, p, 1), raw).values()))

    def test_a_load_with_an_old_offer_and_a_new_one_uses_the_new_one(self):
        """The rebuilt months can hold a load's old offer with no direction (GEN there) beside the one in force, which says LOAD, with no
        LASTCHANGED on either. The later one stands, whichever comes first in the file."""
        import duckdb

        from display import bids_check

        for order in ("GEN", "LOAD"):
            with tempfile.TemporaryDirectory() as t:
                make_old_month(t, "2022-06", "2022-05-31")
                for table in bids.BID_TABLES:
                    path = os.path.join(t, "parquet", table, "version=1", "month=2022-06", "data.parquet")
                    con = duckdb.connect()
                    con.execute(f"CREATE TABLE a AS SELECT *, NULL::TIMESTAMP AS LASTCHANGED FROM read_parquet('{path}')")
                    con.execute("CREATE TABLE b AS SELECT *, 'GEN' AS DIRECTION, TIMESTAMP '2020-01-01' AS BIDSETTLEMENTDATE, TIMESTAMP '2019-12-30 10:00' AS OFFERDATE FROM a")
                    new = "MAXAVAIL + 7 AS MAXAVAIL" if table == "BIDPEROFFER_D" else "PRICEBAND1 - 5 AS PRICEBAND1"
                    con.execute(f"INSERT INTO b SELECT * REPLACE ({new}, 'LOAD' AS DIRECTION, TIMESTAMP '2022-05-30' AS BIDSETTLEMENTDATE, TIMESTAMP '2022-05-29 10:00' AS OFFERDATE) FROM b WHERE DUID = 'OLDL1'")
                    con.execute(f"COPY (SELECT * FROM b ORDER BY DIRECTION = '{order}' DESC) TO '{path}.new' (FORMAT parquet)")
                    os.replace(path + ".new", path)
                    con.close()
                files, *_ = bids.build_month(t, "2022-06", "now", build.credit)
                f, p = files["bids/unit/oldl1/2022-06.json"], files["bids/price/vic/2022-06.json"]
                with tempfile.TemporaryDirectory() as t0:
                    make_old_month(t0, "2022-06", "2022-05-31")
                    was = bids.build_month(t0, "2022-06", "now", build.credit)[0]["bids/unit/oldl1/2022-06.json"]["bids"]["LOAD"]
                self.assertEqual({r[1] for r in f["bids"]["LOAD"]["runs"] if r[1] is not None}, {r[1] + 7 for r in was["runs"] if r[1] is not None}, f"{order} first")
                self.assertEqual({v[0] for v in f["bids"]["LOAD"]["prices"].values()}, {v[0] - 5 for v in was["prices"].values()})
                raw = bids_check.from_raw(duckdb.connect(), os.path.abspath(t), "OLDL1", "VIC1", "2022-06-02", True, False)
                self.assertFalse(any(bids_check.compare(f, bids_check.from_file(f, p, 1), raw).values()))

    def test_two_copies_of_a_target_always_give_the_same_answer(self):
        """AEMO's file for some intervals of 2022 holds rows alike in run, time and everything but the target."""
        import duckdb

        for order in ("ASC", "DESC"):
            with tempfile.TemporaryDirectory() as t:
                make_old_month(t, "2022-06", "2022-05-31")
                path = os.path.join(t, "parquet", "DISPATCHLOAD", "version=1", "month=2022-06", "data.parquet")
                con = duckdb.connect()
                con.execute(f"CREATE TABLE a AS SELECT *, 1 AS RUNNO, SETTLEMENTDATE AS LASTCHANGED FROM read_parquet('{path}')")
                con.execute("INSERT INTO a SELECT * REPLACE (35.5 AS TOTALCLEARED) FROM a WHERE DUID = 'OLDG1' AND SETTLEMENTDATE = TIMESTAMP '2022-06-02 08:35'")
                con.execute("INSERT INTO a SELECT * REPLACE (99.0 AS TOTALCLEARED, LASTCHANGED - INTERVAL 1 MINUTE AS LASTCHANGED) FROM a WHERE DUID = 'OLDG1' AND SETTLEMENTDATE = TIMESTAMP '2022-06-02 08:40'")
                con.execute(f"COPY (SELECT * FROM a ORDER BY TOTALCLEARED {order}) TO '{path}.new' (FORMAT parquet)")
                os.replace(path + ".new", path)
                con.close()
                f = bids.build_month(t, "2022-06", "now", build.credit)[0]["bids/unit/oldg1/2022-06.json"]
                i = 288 + 8 * 12 + 6
                self.assertEqual(f["target"][i:i + 2], [35.5, 30.0], "the larger of two alike; an older row never stands")

    def test_a_two_way_unit_without_directions_is_reported(self):
        import duckdb

        with tempfile.TemporaryDirectory() as t:
            make_old_month(t, "2022-06", "2022-05-31")
            self.assertEqual(bids.no_direction(duckdb.connect(), os.path.abspath(t), "2022-06", False, {"OLDG1"}),
                             [{"kind": "direction", "unit": "OLDG1", "month": "2022-06", "rows": 8640, "why": "a two-way unit's bids without a direction"}])

    def test_index_and_bucket(self):
        with tempfile.TemporaryDirectory() as t:
            raw, site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            make_bid_raw(raw.root)
            self.assertEqual(bids.raw_keys({"parquet/BIDPEROFFER_D/version=1/month=2021-05/a.parquet": 5}, ["2021-05"]), {"parquet/BIDPEROFFER_D/version=1/month=2021-05/a.parquet": 5})
            rec = bids.run(raw, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-11"], now=NOW)
            self.assertEqual((rec["months"], rec["written"]), (["2026-11"], {"unit": 5, "price": 3, "stack": 90}))
            self.assertEqual(rec["bucket_bytes"], sum(site.list("").values()) - len(site.get_bytes("bids/units.json")),
                             "the public bucket's size after the month's files, for the log")
            idx = json.loads(site.get_bytes("bids/units.json"))
            self.assertEqual(sorted(idx["units"]), ["batt1", "coal1", "drx1", "pump1", "w-hoe-1"])
            self.assertEqual(idx["units"]["coal1"]["first"], "2026-11")
            self.assertEqual(idx["rebuilt"], ["2021-03", "2024-07"])
            self.assertEqual(idx["latest_day"], "2026-11-30", "the newest day with a dispatch target")
            self.assertIn("rebuilt here from AEMO's record of every bid and rebid", idx["rebuilt_note"])
            self.assertTrue(all(build.SITE_KEYS.match(k) for k in site.list("")))

    def test_batches_fetch_build_and_clear(self):
        with tempfile.TemporaryDirectory() as t:
            raw, site = r2.LocalBucket(os.path.join(t, "raw")), r2.LocalBucket(os.path.join(t, "site"))
            make_bid_raw(raw.root)
            old, bids.BATCH = bids.BATCH, 1
            try:
                rec = bids.run(raw, site, os.path.join(t, "store"), os.path.join(t, "out"), ["2026-10", "2026-11"], now=NOW)
            finally:
                bids.BATCH = old
            self.assertEqual(rec["written"]["unit"], 5, "2026-10 has no dispatch files in the fixture, so only November's units")
            left = [p for p in Path(t, "store").rglob("*.parquet") if p.parts[-4] not in bids.STANDING_TABLES]
            self.assertEqual(left, [], "each batch's bid and dispatch files are deleted once built")

    def test_index_lists_missing_months(self):
        listing = {f"bids/unit/u1/{m}.json": 1 for m in ("2021-01", "2021-02", "2021-03", "2021-05")}
        idx = bids.index(listing, {"u1": {"duid": "U1"}}, None, "now")
        self.assertEqual(idx["units"]["u1"]["missing"], ["2021-04"])


class Check(unittest.TestCase):
    """The independent check: a unit-day from the published files against the raw rows."""

    def test_a_built_day_matches_its_raw_rows_and_a_changed_one_does_not(self):
        import copy

        import duckdb

        from display import bids_check

        with tempfile.TemporaryDirectory() as t:
            make_bid_raw(t)
            files, *_ = bids.build_month(t, "2026-11", "now", build.credit)
            con = duckdb.connect()
            for sl, region in (("coal1", "NSW1"), ("batt1", "SA1"), ("pump1", "QLD1"), ("drx1", "NSW1")):
                f, p = files[f"bids/unit/{sl}/2026-11.json"], files[f"bids/price/{bids.REGIONS[region]}/2026-11.json"]
                for day_index, day in ((0, "2026-11-01"), (1, "2026-11-02")):
                    raw = bids_check.from_raw(con, os.path.abspath(t), f["duid"], region, day, True, False)
                    self.assertEqual(bids_check.compare(f, bids_check.from_file(f, p, day_index), raw),
                                     dict.fromkeys(("bands", "band_prices", "max_availability", "target", "price", "revenue", "direction"), 0), (sl, day))
            f, p = files["bids/unit/coal1/2026-11.json"], files["bids/price/nsw/2026-11.json"]
            raw = bids_check.from_raw(con, os.path.abspath(t), "COAL1", "NSW1", "2026-11-01", True, False)
            g = copy.deepcopy(f)
            g["bids"]["GEN"]["runs"][0][2] += 5
            g["target"][3] += 10
            bad = bids_check.compare(g, bids_check.from_file(g, p, 0), raw)
            self.assertGreater(bad["bands"], 0)
            self.assertEqual(bad["target"], 1)
            self.assertEqual(bad["revenue"], 1)
            # A demand response unit's offers wrongly filed as bids to consume, its cut as consumption, as a
            # build that missed the bids' directions would file them: caught from the raw rows.
            f, p = files["bids/unit/drx1/2026-11.json"], files["bids/price/nsw/2026-11.json"]
            g = copy.deepcopy(f)
            g["bids"] = {"LOAD": g["bids"].pop("GEN")}
            g["demand_response"] = False
            g["target"] = [None if v is None else -v for v in g["target"]]
            raw = bids_check.from_raw(con, os.path.abspath(t), "DRX1", "NSW1", "2026-11-01", True, False)
            bad = bids_check.compare(g, bids_check.from_file(g, p, 0), raw)
            self.assertEqual(bad["direction"], 1)
            self.assertGreater(bad["bands"], 0)

    def test_unit_months_from_the_index(self):
        from display import bids_check

        idx = {"units": {"u1": {"first": "2021-01", "last": "2021-04", "missing": ["2021-02"]}, "u2": {"first": "2026-11", "last": "2026-11"}}}
        self.assertEqual(bids_check.unit_months(idx, None), [("u1", "2021-01"), ("u1", "2021-03"), ("u1", "2021-04"), ("u2", "2026-11")])
        self.assertEqual(bids_check.unit_months(idx, {"2026-11"}), [("u2", "2026-11")])


class Wording(unittest.TestCase):
    """The plan's wording rules: say what the data records, never why."""
    MOTIVE = re.compile(r"\b(gaming|withholding|withhold|manipulat\w*|goug\w*|strategic\w*|exploit\w*|collu\w*|rorts?|"
                        r"profiteer\w*|suspicious|deliberately|in order to|to drive up prices)\b", re.I)

    def test_no_motive_words_in_what_the_bid_files_say(self):
        with tempfile.TemporaryDirectory() as t:
            make_bid_raw(t)
            files, _, _, _ = bids.build_month(t, "2026-11", "now", build.credit)
        texts = [v for f in files.values() for k, v in f.items() if isinstance(v, str)]
        texts += [bids.REBUILT_NOTE, bids.WORDS]
        for text in texts:
            self.assertIsNone(self.MOTIVE.search(text), text)
        self.assertEqual(bids.WORDS, "This shows what was offered and dispatched, as AEMO records it. It says nothing about why.")


if __name__ == "__main__":
    unittest.main()
