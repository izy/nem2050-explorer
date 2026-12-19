"""Checks on the AEMO data pipeline (scripts/aemo) against a fake NEMWEB built from made-up data in
AEMO's own file formats: multi-table CSVs with C/I/D rows, zips inside zips, the daily bundles,
next-day files, the monthly archive in both namings, and a pre-2015 whole-month zip read by range.
No network and no AEMO data.

Run with: python3 -m unittest discover -s tests
"""
import csv
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import duckdb  # noqa: E402

from aemo import aemocsv, checks, daily, monthly, nemweb, query, schema, store  # noqa: E402

REGIONS = ["NSW1", "QLD1", "SA1", "TAS1", "VIC1"]
UNITS = ["BW01", "ER01", "WF1"]
TODAY = date(2026, 11, 20)


# ---------- AEMO's file format ----------

def fmt(v):
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.strftime('"%Y/%m/%d %H:%M:%S"')
    if isinstance(v, str) and any(c in v for c in ',"\n'):
        return '"' + v.replace('"', '""') + '"'
    return str(v)


def aemo_csv(tables):
    """tables: list of (report, subtype, version, columns, rows)."""
    lines = ["C,SYNTHETIC,TEST,AEMO,PUBLIC,2026/11/20,00:00:00,0,TEST,0"]
    for report, subtype, version, cols, rows in tables:
        lines.append(f"I,{report},{subtype},{version}," + ",".join(cols))
        for r in rows:
            lines.append(f"D,{report},{subtype},{version}," + ",".join(fmt(v) for v in r))
    lines.append("C,END OF REPORT," + str(len(lines) + 1))
    return ("\r\n".join(lines) + "\r\n").encode("latin-1")


def zipped(members: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return buf.getvalue()


def intervals(day: date):
    start = datetime(day.year, day.month, day.day)
    return [start + timedelta(minutes=5 * k) for k in range(1, 289)]


PRICE = ("DISPATCH", "PRICE", 5, ["SETTLEMENTDATE", "RUNNO", "REGIONID", "DISPATCHINTERVAL", "INTERVENTION", "RRP", "LASTCHANGED"])
REGIONSUM = ("DISPATCH", "REGIONSUM", 9, ["SETTLEMENTDATE", "RUNNO", "REGIONID", "DISPATCHINTERVAL", "INTERVENTION", "TOTALDEMAND"])
ICRES = ("DISPATCH", "INTERCONNECTORRES", 3, ["SETTLEMENTDATE", "RUNNO", "INTERCONNECTORID", "DISPATCHINTERVAL", "INTERVENTION", "MWFLOW"])
CONSTRAINT = ("DISPATCH", "CONSTRAINT", 5, ["SETTLEMENTDATE", "RUNNO", "CONSTRAINTID", "DISPATCHINTERVAL", "INTERVENTION", "RHS", "MARGINALVALUE", "VIOLATIONDEGREE"])
CASE = ("DISPATCH", "CASE_SOLUTION", 2, ["SETTLEMENTDATE", "RUNNO", "INTERVENTION", "TOTALOBJECTIVE"])
SCADA = ("DISPATCH", "UNIT_SCADA", 1, ["SETTLEMENTDATE", "DUID", "SCADAVALUE", "LASTCHANGED"])
LOAD = ("DISPATCH", "UNIT_SOLUTION", 6, ["SETTLEMENTDATE", "RUNNO", "DUID", "INTERVENTION", "TOTALCLEARED", "AVAILABILITY"])
DAYOFFER = ("BID", "BIDDAYOFFER_D", 3, ["SETTLEMENTDATE", "DUID", "BIDTYPE", "DIRECTION", "PRICEBAND1", "PRICEBAND10", "REBIDEXPLANATION"])
PEROFFER = ("BID", "BIDPEROFFER_D", 4, ["SETTLEMENTDATE", "DUID", "BIDTYPE", "DIRECTION", "INTERVAL_DATETIME", "PERIODID", "MAXAVAIL", "BANDAVAIL1"])


def t(spec, rows, version=None):
    r, s, v, cols = spec
    return (r, s, version or v, cols, rows)


def dispatchis_day(day, drop=0, version=None):
    """The day bundle: a zip of two zips, each a multi-table CSV for half the day's intervals."""
    ivs = intervals(day)[: 288 - drop]
    halves = [ivs[:144], ivs[144:]]
    inner = {}
    for i, half in enumerate(halves):
        tables = [
            t(PRICE, [(s, 1, r, 1, 0, 50 + k % 7, s) for k, s in enumerate(half) for r in REGIONS], version),
            t(REGIONSUM, [(s, 1, r, 1, 0, 1000.5) for s in half for r in REGIONS]),
            t(ICRES, [(s, 1, "NSW1-QLD1", 1, 0, -100.0) for s in half]),
            t(CONSTRAINT, [(s, 1, c, 1, 0, 10, mv, 0) for s in half for c, mv in (("C_BIND", 2.5), ("C_SLACK", 0))]),
            t(CASE, [(s, 1, 0, 12345.6) for s in half]),
        ]
        inner[f"PUBLIC_DISPATCHIS_{day:%Y%m%d}_{i}.zip"] = zipped({f"PUBLIC_DISPATCHIS_{day:%Y%m%d}_{i}.CSV": aemo_csv(tables)})
    return zipped(inner)


def scada_day(day):
    rows = [(s, u, 100.0 if u != "ER01" else 0.0, s) for s in intervals(day) for u in UNITS]
    return zipped({f"PUBLIC_DISPATCHSCADA_{day:%Y%m%d}.zip": zipped({"x.CSV": aemo_csv([t(SCADA, rows)])})})


def trading_intervals(day):
    start = datetime(day.year, day.month, day.day, 4, 0)
    return [start + timedelta(minutes=5 * k) for k in range(1, 289)]


def next_day_dispatch(day):
    rows = [(s, 1, u, 0, 50.0, 60.0) for s in trading_intervals(day) for u in UNITS]
    # The real file also carries constraint rows: they must not be written from here.
    cons = [(s, 1, "C_OTHER", 1, 0, 1, 9.9, 0) for s in trading_intervals(day)[:3]]
    return zipped({f"PUBLIC_NEXT_DAY_DISPATCH_{day:%Y%m%d}.CSV": aemo_csv([t(LOAD, rows), t(CONSTRAINT, cons)])})


def bidmove(day):
    sd = datetime(day.year, day.month, day.day)
    dayoffer = [(sd, u, "ENERGY", "GEN", -1000, 15000, 'Change in "forecast", ok') for u in UNITS]
    per = [(sd, u, "ENERGY", "GEN", s, k + 1, 100, 50) for k, s in enumerate(trading_intervals(day)) for u in UNITS]
    return zipped({f"PUBLIC_BIDMOVE_COMPLETE_{day:%Y%m%d}.CSV": aemo_csv([t(DAYOFFER, dayoffer), t(PEROFFER, per)])})


DREGION2 = ("DREGION", "", 2, ["SETTLEMENTDATE", "RUNNO", "REGIONID", "INTERVENTION", "RRP", "TOTALDEMAND", "NETINTERCHANGE"])
DREGION3 = ("DREGION", "", 3, ["SETTLEMENTDATE", "RUNNO", "REGIONID", "INTERVENTION", "RRP", "EEP", "ROP", "APCFLAG",
                               "MARKETSUSPENDEDFLAG", "TOTALDEMAND", "DEMANDFORECAST", "NETINTERCHANGE", "EXCESSGENERATION"])
DUNIT3 = ("DUNIT", "", 3, ["SETTLEMENTDATE", "RUNNO", "DUID", "INTERVENTION", "DISPATCHMODE", "AGCSTATUS", "INITIALMW", "TOTALCLEARED"])


def archive_price(s):
    """The price dispatchis_day gives the interval ending at s."""
    j = int((s - datetime.combine((s - timedelta(minutes=1)).date(), datetime.min.time())).total_seconds() // 300) - 1
    return 50 + (j % 144) % 7


def daily_report(day, price_shift=0.0):
    """AEMO's next-morning daily report for a trading day: DREGION and DUNIT in two versions each, as AEMO
    ships them, plus a table we don't keep; one interval has an intervention run's rows too."""
    ivs = trading_intervals(day)
    reg = [(s, 1, r, 0, archive_price(s) + price_shift, 0, 0, 0, 0, 1000.5, 1001, 0, 0) for s in ivs for r in REGIONS]
    reg += [(ivs[10], 1, r, 1, 99, 0, 0, 0, 0, 1000.5, 1001, 0, 0) for r in REGIONS]
    units = [(s, 1, u, 0, 0, 1, 100.0 if u != "ER01" else 0.0, 90.0) for s in ivs for u in UNITS]
    units += [(ivs[10], 1, u, 1, 0, 1, 100.0 if u != "ER01" else 0.0, 80.0) for u in UNITS]
    tables = [t(CASE, [(s, 1, 0, 1.0) for s in ivs]),
              t(DREGION2, [r[:5] + (r[9], r[11]) for r in reg]), t(DREGION3, reg),
              t(DUNIT3, [u[:7] for u in units], version=2), t(DUNIT3, units)]
    tables[3] = ("DUNIT", "", 2, DUNIT3[3][:7], [u[:7] for u in units])
    return zipped({f"PUBLIC_DAILY_{day:%Y%m%d}0000_{day + timedelta(days=1):%Y%m%d}040503.CSV": aemo_csv(tables)})


def add_reports(web, days, **kw):
    for d in days:
        web.put("Reports/Current/Daily_Reports/", f"PUBLIC_DAILY_{d:%Y%m%d}0000_{d + timedelta(days=1):%Y%m%d}040503.zip",
                daily_report(d, **kw))


def early_files(store_dir):
    return sorted(os.path.relpath(f, store_dir) for f in
                  Path(store_dir, "parquet").glob("*/version=*/month=*/day-*__provisional__*.parquet"))


# ---------- a fake NEMWEB ----------

class FakeNemweb:
    def __init__(self):
        self.files = {}  # folder url -> {name: bytes}
        self.refuse = set()
        self.requests = []

    def put(self, folder, name, data):
        self.files.setdefault(nemweb.HOST + folder, {})[name] = data

    def listing(self, folder_url):
        rows = []
        path = "/" + folder_url[len(nemweb.HOST):]
        for name, data in sorted(self.files.get(folder_url, {}).items()):
            when = datetime(2026, 11, 20, 1, 7)
            rows.append(f' {when:%A, %B %d, %Y} {when:%I:%M %p}        {len(data) if isinstance(data, bytes) else "&lt;dir&gt;"} '
                        f'<A HREF="{path}{name}">{name}</A><br>')
        return ("<html><body><pre>" + "".join(rows) + "</pre></body></html>").encode()

    def __call__(self, url, headers=None):
        self.requests.append(url)
        for r in self.refuse:
            if url.startswith(r):
                raise nemweb.Refused(url, 403)
        if url in self.files:
            return self.listing(url)
        folder, name = url.rsplit("/", 1)
        data = self.files.get(folder + "/", {}).get(name)
        if data is None:
            raise nemweb.urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        return data


def fake_with_days(days_calendar, days_trading, drop=None, price_version=None):
    web = FakeNemweb()
    for d in days_calendar:
        web.put("Reports/Archive/DispatchIS_Reports/", f"PUBLIC_DISPATCHIS_{d:%Y%m%d}.zip",
                dispatchis_day(d, drop=(drop or {}).get(d, 0), version=price_version))
        web.put("Reports/Archive/Dispatch_SCADA/", f"PUBLIC_DISPATCHSCADA_{d:%Y%m%d}.zip", scada_day(d))
    for d in days_trading:
        web.put("Reports/Current/Next_Day_Dispatch/", f"PUBLIC_NEXT_DAY_DISPATCH_{d:%Y%m%d}_0000000550000001.zip", next_day_dispatch(d))
        web.put("Reports/Current/Bidmove_Complete/", f"PUBLIC_BIDMOVE_COMPLETE_{d:%Y%m%d}_0000000550000002.zip", bidmove(d))
    return web


def daily_args(store_dir, **kw):
    a = dict(store=store_dir, days=7, sources="", max_files=0, budget_seconds=600, record=os.path.join(store_dir, "record.json"))
    a.update(kw)
    return SimpleNamespace(**a)


def span(a, b):
    return [a + timedelta(days=i) for i in range((b - a).days + 1)]


class FormatTests(unittest.TestCase):
    def test_split_nested_zips_quotes_and_column_variants(self):
        with tempfile.TemporaryDirectory() as tmp:
            sd = datetime(2026, 11, 1)
            a = zipped({"in.zip": zipped({"a.CSV": aemo_csv([
                t(DAYOFFER, [(sd, "U1", "ENERGY", "GEN", 1, 2, "line one,\nline two with \"quotes\"")]),
                t(PRICE, [(sd + timedelta(minutes=5), 1, "NSW1", 1, 0, 9.5, sd)])])})})
            other_cols = ("BID", "BIDDAYOFFER_D", 3, ["SETTLEMENTDATE", "DUID", "BIDTYPE", "PRICEBAND1"])
            b = aemo_csv([t(other_cols, [(sd, "U2", "ENERGY", 3)])])
            parts = aemocsv.split([("a.zip", a), ("b.CSV", b)], tmp)
            keys = sorted((k[0], k[1], k[2], len(k[3])) for k in parts)
            self.assertEqual(keys, [("BID", "BIDDAYOFFER_D", 3, 4), ("BID", "BIDDAYOFFER_D", 3, 7), ("DISPATCH", "PRICE", 5, 7)])
            p = next(v for k, v in parts.items() if k[1] == "BIDDAYOFFER_D" and len(k[3]) == 7)
            with open(p.path, newline="", encoding="latin-1") as fh:
                rows = list(csv.reader(fh))
            self.assertEqual(rows[1][6], 'line one,\nline two with "quotes"')
            self.assertEqual(p.rows, 1)

    def test_a_blank_second_name_reads_as_null(self):
        data = aemo_csv([("GENCONDATA", "", 5, ["GENCONID", "CONSTRAINTTYPE"], [("C1", "<=")])])
        with tempfile.TemporaryDirectory() as d:
            parts = aemocsv.split([("old.CSV", data)], d, want={("GENCONDATA", "NULL")})
            self.assertEqual([(k[:3], p.rows) for k, p in parts.items()], [(("GENCONDATA", "NULL", 5), 1)])

    def test_split_keeps_only_wanted_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            parts = aemocsv.split([("n.zip", next_day_dispatch(TODAY))], tmp, want={("DISPATCH", "UNIT_SOLUTION")})
            self.assertEqual([k[:3] for k in parts], [("DISPATCH", "UNIT_SOLUTION", 6)])

    def test_type_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "x.csv")
            with open(p, "w") as fh:
                fh.write('DUID,SETTLEMENTDATE,RUNNO,MW,NOTE,EMPTYCOL\n123,"2026/11/01 00:05:00",1,1.5,a,\n456,,2,-2,3,\n')
            types = schema.infer_types(p, ["DUID", "SETTLEMENTDATE", "RUNNO", "MW", "NOTE", "EMPTYCOL"])
            self.assertEqual(types, {"DUID": "VARCHAR", "SETTLEMENTDATE": "TIMESTAMP", "RUNNO": "BIGINT",
                                     "MW": "DOUBLE", "NOTE": "VARCHAR", "EMPTYCOL": "DOUBLE"})

    def test_catalogue_and_schemas_agree(self):
        cat = schema.catalog()
        for key, s in schema.schemas().items():
            table, v = key.split("/v")
            self.assertIn(table, cat["tables"], key)
            self.assertEqual(s["irow"][:2], cat["tables"][table]["irow"], key)
            self.assertEqual(s["irow"][2], int(v), key)
        for name, tab in cat["tables"].items():
            self.assertTrue(any(k.startswith(name + "/v") for k in schema.schemas()), f"{name} has no schema")
            for c in tab["sort"]:
                self.assertTrue(any(c in s["columns"] for k, s in schema.schemas().items() if k.startswith(name + "/v")),
                                f"{name}: sort column {c} not in any version")
        for src, d in cat["daily_sources"].items():
            if d.get("provisional"):  # early copies of other sources' tables
                self.assertTrue(all(cat["tables"][t].get("daily") for t in d["tables"]), src)
                continue
            self.assertTrue(any(t.get("daily") == src for t in cat["tables"].values()))

    def test_archive_names(self):
        self.assertEqual(nemweb.mmsdm_table_of("PUBLIC_ARCHIVE#BIDOFFERPERIOD#FILE57#202610010000.zip"), ("BIDOFFERPERIOD", 57))
        self.assertEqual(nemweb.mmsdm_table_of("PUBLIC_DVD_DISPATCHLOAD_201506010000.zip"), ("DISPATCHLOAD", 1))
        self.assertEqual(nemweb.mmsdm_table_of("PUBLIC_DVD_BIDPEROFFER2_202206010000.zip"), ("BIDPEROFFER", 2))
        self.assertEqual(nemweb.mmsdm_table_of("PUBLIC_DVD_DISPATCH_UNIT_SCADA_201506010000.zip"), ("DISPATCH_UNIT_SCADA", 1))

    def test_expected_intervals(self):
        self.assertEqual(checks.expected_intervals("DISPATCHPRICE", TODAY), 1440)
        self.assertEqual(checks.expected_intervals("DISPATCH_UNIT_SCADA", TODAY), 288)
        self.assertEqual(checks.expected_intervals("TRADINGPRICE", date(2021, 9, 30)), 240)
        self.assertEqual(checks.expected_intervals("TRADINGPRICE", date(2021, 10, 1)), 1440)
        self.assertEqual(checks.expected_intervals("ROOFTOP_PV_ACTUAL", TODAY), 240)
        self.assertIsNone(checks.expected_intervals("DISPATCHCONSTRAINT", TODAY))


class DailyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = os.path.join(self.tmp.name, "store")
        # Calendar-day bundles to two days ago; trading-day files to yesterday.
        self.cal = span(TODAY - timedelta(days=7), TODAY - timedelta(days=2))
        self.trd = span(TODAY - timedelta(days=8), TODAY - timedelta(days=1))

    def record(self):
        return json.load(open(os.path.join(self.store, "record.json")))

    def test_daily_end_to_end_and_repeat(self):
        web = fake_with_days(self.cal, self.trd)
        self.assertEqual(daily.run(daily_args(self.store), fetch=web, today=TODAY), 0, self.record()["problems"])
        rec = self.record()
        self.assertEqual(rec["problems"], [])
        self.assertEqual(rec["checks"]["DISPATCHPRICE"]["complete_through"], (TODAY - timedelta(days=3)).isoformat())
        con = duckdb.connect()
        store.create_views(con, self.store)
        # Binding constraints only, and none from the next-day file.
        self.assertEqual(con.execute("SELECT DISTINCT CONSTRAINTID FROM dispatchconstraint").fetchall(), [("C_BIND",)])
        # A trading-day file splits across calendar days: 4:05 am to midnight, and midnight to 4:00 am.
        d = TODAY - timedelta(days=4)
        n = con.execute(f"SELECT count(*) FROM dispatchload WHERE CAST(SETTLEMENTDATE - INTERVAL 1 MINUTE AS DATE) = DATE '{d}'").fetchone()[0]
        self.assertEqual(n, 288 * len(UNITS))
        # Text with quotes and commas survives.
        self.assertEqual(con.execute("SELECT DISTINCT REBIDEXPLANATION FROM biddayoffer_d").fetchone()[0], 'Change in "forecast", ok')
        # Types from schemas.json.
        types = dict(con.execute("SELECT column_name, column_type FROM (DESCRIBE dispatchprice)").fetchall())
        self.assertEqual((types["SETTLEMENTDATE"], types["REGIONID"], types["RRP"], types["RUNNO"]),
                         ("TIMESTAMP", "VARCHAR", "DOUBLE", "BIGINT"))
        # A repeat run fetches no files.
        before = len(store.manifest(self.store))
        web.requests.clear()
        self.assertEqual(daily.run(daily_args(self.store), fetch=web, today=TODAY), 0)
        self.assertEqual(len(store.manifest(self.store)), before)
        self.assertTrue(all(u.endswith("/") for u in web.requests), "only listings on a repeat run")

    def test_missing_intervals_fail_the_check(self):
        bad = TODAY - timedelta(days=5)
        web = fake_with_days(self.cal, self.trd, drop={bad: 12})
        self.assertEqual(daily.run(daily_args(self.store), fetch=web, today=TODAY), 2)
        probs = self.record()["problems"]
        self.assertIn({"table": "DISPATCHPRICE", "day": bad.isoformat(), "kind": "intervals", "detail": "1380 of 1440 intervals"}, probs)
        self.assertEqual(self.record()["checks"]["DISPATCHPRICE"]["complete_through"], (bad - timedelta(days=1)).isoformat())

    def test_a_known_gap_is_not_reported_again(self):
        bad = TODAY - timedelta(days=5)
        web = fake_with_days(self.cal, self.trd, drop={bad: 12})
        old = checks.KNOWN_GAPS
        gaps = os.path.join(self.tmp.name, "gaps.csv")
        with open(gaps, "w") as fh:
            fh.write(f"table,day,reason,checked_by\nDISPATCHPRICE,{bad},test,test\nDISPATCHREGIONSUM,{bad},test,test\n"
                     f"DISPATCHINTERCONNECTORRES,{bad},test,test\nDISPATCHCASESOLUTION,{bad},test,test\n")
        checks.KNOWN_GAPS = Path(gaps)
        try:
            self.assertEqual(daily.run(daily_args(self.store), fetch=web, today=TODAY), 0, self.record()["problems"])
        finally:
            checks.KNOWN_GAPS = old

    def test_refusal_stops_at_once(self):
        web = fake_with_days(self.cal, self.trd)
        web.refuse.add(nemweb.HOST + "Reports/Archive/Dispatch_SCADA/")
        self.assertEqual(daily.run(daily_args(self.store), fetch=web, today=TODAY), 3)
        rec = self.record()
        self.assertEqual(rec["refused"]["code"], 403)
        self.assertGreater(rec["sources"]["dispatchis"]["fetched"], 0)
        self.assertNotIn("next_day_dispatch", rec["sources"])
        self.assertIn("refused", rec["summary"])

    def test_unknown_version_is_stored_and_reported(self):
        web = fake_with_days(self.cal[-1:], [], price_version=99)
        code = daily.run(daily_args(self.store, sources="dispatchis"), fetch=web, today=TODAY)
        self.assertEqual(code, 2)
        self.assertTrue(any(x.startswith("DISPATCHPRICE version 99 is not in schemas.json") for x in self.record()["surprises"]))
        self.assertEqual(self.record()["new_versions"][0]["version"], 99)
        self.assertTrue(store.table_files(self.store, "DISPATCHPRICE")[0].count("version=99"))


class EarlyFiguresTests(unittest.TestCase):
    """Yesterday's price, demand and unit output from AEMO's next-morning daily report, until the
    archive bundles arrive (provisional.py)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = os.path.join(self.tmp.name, "store")
        self.cal = span(TODAY - timedelta(days=7), TODAY - timedelta(days=2))
        self.trd = span(TODAY - timedelta(days=8), TODAY - timedelta(days=1))

    def record(self):
        return json.load(open(os.path.join(self.store, "record.json")))

    def test_yesterday_early_then_replaced_by_the_archive(self):
        web = fake_with_days(self.cal, self.trd)
        add_reports(web, self.trd)
        self.assertEqual(daily.run(daily_args(self.store), fetch=web, today=TODAY), 0, self.record()["surprises"])
        r = self.record()["provisional"]
        # Only the reports for days the archive lacks (and the day before, for its last four hours).
        self.assertEqual([f["trading_day"] for f in r["fetched"]], [(TODAY - timedelta(days=2)).isoformat(), (TODAY - timedelta(days=1)).isoformat()])
        y = (TODAY - timedelta(days=1)).isoformat()
        self.assertEqual(r["kept"][y]["DISPATCHPRICE"]["intervals"], 1440)
        self.assertEqual(r["kept"][y]["DISPATCHREGIONSUM"]["intervals"], 1440)
        self.assertEqual(r["kept"][y]["DISPATCH_UNIT_SCADA"], {"intervals": 288, "complete": True, "units": 3, "fewest_units_in_an_interval": 3})
        self.assertFalse(r["kept"][TODAY.isoformat()]["DISPATCHPRICE"]["complete"])  # only its first four hours so far
        # The day the archive has was compared, matched, and not kept.
        compared = {c["table"]: c for c in r["compared"]}
        self.assertEqual(set(compared), {"DISPATCHPRICE", "DISPATCHREGIONSUM", "DISPATCH_UNIT_SCADA"})
        self.assertTrue(all(not c["problems"] for c in r["compared"]), r["compared"])
        self.assertEqual(compared["DISPATCHPRICE"]["rows_matched"], 240 * 5)  # the archive here has no intervention run
        self.assertEqual(compared["DISPATCH_UNIT_SCADA"]["missing_output_share"], 0)
        self.assertEqual(compared["DISPATCH_UNIT_SCADA"]["extra_output_share"], 0)
        self.assertIsNone(r["held"])
        files = early_files(self.store)
        self.assertEqual({f.split("day-")[1][:10] for f in files}, {y, TODAY.isoformat()})
        self.assertTrue(self.record()["summary"].endswith(f"early figures for {y}"), self.record()["summary"])
        with duckdb.connect() as con:
            n = con.execute(f"SELECT count(*), count(DISTINCT SETTLEMENTDATE) FROM read_parquet('{self.store}/parquet/DISPATCH_UNIT_SCADA/*/*/day-{y}__provisional__*.parquet')").fetchone()
        self.assertEqual(n, (288 * 3, 288))  # one row per unit and interval, the intervention run's row dropped

        # Next morning: the archive brings yesterday, which replaces the early copy; today's report comes in.
        web2 = fake_with_days(self.cal + [TODAY - timedelta(days=1)], self.trd + [TODAY])
        add_reports(web2, self.trd + [TODAY])
        self.assertEqual(daily.run(daily_args(self.store), fetch=web2, today=TODAY + timedelta(days=1)), 0, self.record()["surprises"])
        r = self.record()["provisional"]
        self.assertEqual(sorted((x["table"], x["day"]) for x in r["replaced"]),
                         [("DISPATCHPRICE", y), ("DISPATCHREGIONSUM", y), ("DISPATCH_UNIT_SCADA", y)])
        self.assertEqual([f["trading_day"] for f in r["fetched"]], [TODAY.isoformat()])
        self.assertEqual({f.split("day-")[1][:10] for f in early_files(self.store)},
                         {TODAY.isoformat(), (TODAY + timedelta(days=1)).isoformat()})
        self.assertEqual(r["kept"][TODAY.isoformat()]["DISPATCHPRICE"]["intervals"], 1440)
        self.assertTrue(r["kept"][TODAY.isoformat()]["DISPATCHPRICE"]["complete"])

    def test_a_report_that_disagrees_with_the_archive_is_held(self):
        web = fake_with_days(self.cal, self.trd)
        add_reports(web, self.trd, price_shift=0.5)
        self.assertEqual(daily.run(daily_args(self.store), fetch=web, today=TODAY), 2)
        rec = self.record()
        self.assertTrue(rec["provisional"]["held"])
        self.assertTrue(any("early figures, DISPATCHPRICE" in s for s in rec["surprises"]), rec["surprises"])
        self.assertEqual(early_files(self.store), [])

    def test_a_test_run_compares_and_keeps_nothing(self):
        web = fake_with_days(self.cal, self.trd)
        self.assertEqual(daily.run(daily_args(self.store), fetch=web, today=TODAY), 0)  # the archive, no reports yet
        add_reports(web, self.trd)
        args = daily_args(self.store, sources="daily_reports", provisional_test=True, provisional_overlap=2)
        self.assertEqual(daily.run(args, fetch=web, today=TODAY), 0, self.record()["surprises"])
        r = self.record()["provisional"]
        self.assertEqual(len(r["fetched"]), 4)
        self.assertEqual(sorted({c["day"] for c in r["compared"]}),
                         [(TODAY - timedelta(days=k)).isoformat() for k in (4, 3, 2)])
        self.assertTrue(all(c["compared"] and not c["problems"] for c in r["compared"]), r["compared"])
        self.assertEqual(r["kept"][(TODAY - timedelta(days=1)).isoformat()]["DISPATCHPRICE"]["intervals"], 1440)
        self.assertEqual(r["held"], "a test run keeps nothing")
        self.assertEqual(early_files(self.store), [])
        self.assertFalse([m for m in store.manifest(self.store) if m.get("source") == "daily_reports"])

    def test_a_refused_report_stops_the_run(self):
        web = fake_with_days(self.cal, self.trd)
        add_reports(web, self.trd)
        web.refuse.add(nemweb.HOST + "Reports/Current/Daily_Reports/PUBLIC_DAILY_")
        self.assertEqual(daily.run(daily_args(self.store), fetch=web, today=TODAY), 3)
        self.assertEqual(len([u for u in web.requests if "PUBLIC_DAILY_" in u]), 1)
        self.assertEqual(early_files(self.store), [])


class MonthlyTests(unittest.TestCase):
    MONTH = "2026-11"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = os.path.join(self.tmp.name, "store")

    def archive(self, web, month_days, drop_day=None, naming="new"):
        y, m = 2026, 11
        price_rows, scada_rows = [], []
        for d in month_days:
            ivs = intervals(d)[:-12] if d == drop_day else intervals(d)
            price_rows += [(s, 1, r, 1, 0, 50 + k % 7, s) for k, s in enumerate(ivs) for r in REGIONS]
            scada_rows += [(s, u, 100.0 if u != "ER01" else 0.0, s) for s in ivs for u in UNITS]
        folder = f"Data_Archive/Wholesale_Electricity/MMSDM/{y}/MMSDM_{y}_{m:02d}/MMSDM_Historical_Data_SQLLoader/DATA/"
        for table, spec, rows in (("DISPATCHPRICE", PRICE, price_rows), ("DISPATCH_UNIT_SCADA", SCADA, scada_rows)):
            name = (f"PUBLIC_ARCHIVE#{table}#FILE01#{y}{m:02d}010000.zip" if naming == "new"
                    else f"PUBLIC_DVD_{table}_{y}{m:02d}010000.zip")
            web.put(folder, name, zipped({name.replace(".zip", ".CSV"): aemo_csv([t(spec, rows)])}))
        return web

    def margs(self, **kw):
        a = dict(store=self.store, month=self.MONTH, tables="DISPATCHPRICE,DISPATCH_UNIT_SCADA",
                 record=os.path.join(self.store, "mrecord.json"))
        a.update(kw)
        return SimpleNamespace(**a)

    def test_archive_month_replaces_daily_files(self):
        days = span(date(2026, 11, 1), date(2026, 11, 30))
        web = fake_with_days(days[10:15], [])
        daily.run(daily_args(self.store, days=40, sources="dispatchis,dispatch_scada"), fetch=web, today=date(2026, 11, 30))
        self.assertTrue(store.table_files(self.store, "DISPATCHPRICE", self.MONTH, "day"))
        self.archive(web, days)
        code = monthly.run(self.margs(), fetch=web)
        rec = json.load(open(os.path.join(self.store, "mrecord.json")))
        self.assertEqual(code, 0, rec["problems"])
        self.assertEqual(store.table_files(self.store, "DISPATCHPRICE", self.MONTH, "day"), [])
        self.assertEqual(len(store.table_files(self.store, "DISPATCHPRICE", self.MONTH, "month")), 1)
        self.assertEqual(rec["tables"]["DISPATCHPRICE"]["replaced_daily_files"], 5)
        con = duckdb.connect()
        store.create_views(con, self.store)
        self.assertEqual(con.execute("SELECT count(*) FROM dispatchprice").fetchone()[0], 30 * 288 * 5)
        self.assertEqual(rec["checks"]["DISPATCH_UNIT_SCADA"]["complete_through"], "2026-11-30")
        # The daily job now leaves that month alone.
        before = store.table_files(self.store, "DISPATCHPRICE", self.MONTH)
        web.put("Reports/Archive/DispatchIS_Reports/", "PUBLIC_DISPATCHIS_20261120.zip", dispatchis_day(date(2026, 11, 20)))
        daily.run(daily_args(self.store, days=40, sources="dispatchis"), fetch=web, today=date(2026, 11, 30))
        self.assertEqual(store.table_files(self.store, "DISPATCHPRICE", self.MONTH), before)

    def test_archive_with_fewer_intervals_keeps_the_daily_files(self):
        days = span(date(2026, 11, 1), date(2026, 11, 30))
        web = fake_with_days(days[10:12], [])
        daily.run(daily_args(self.store, days=40, sources="dispatchis"), fetch=web, today=date(2026, 11, 30))
        self.archive(web, days, drop_day=days[11])
        code = monthly.run(self.margs(tables="DISPATCHPRICE"), fetch=web)
        rec = json.load(open(os.path.join(self.store, "mrecord.json")))
        self.assertEqual(code, 2)
        self.assertTrue(any(p["kind"] == "archive has less" and p["day"] == days[11].isoformat() for p in rec["problems"]))
        self.assertEqual(len(store.table_files(self.store, "DISPATCHPRICE", self.MONTH, "day")), 2)
        self.assertEqual(store.table_files(self.store, "DISPATCHPRICE", self.MONTH, "month"), [])

    def test_old_naming_and_a_table_missing_from_the_archive(self):
        web = self.archive(FakeNemweb(), span(date(2026, 11, 1), date(2026, 11, 30)), naming="old")
        code = monthly.run(self.margs(tables="DISPATCHPRICE,BIDPEROFFER_D"), fetch=web)
        rec = json.load(open(os.path.join(self.store, "mrecord.json")))
        self.assertEqual(rec["tables"]["DISPATCHPRICE"]["rows"], 30 * 288 * 5)
        self.assertIn({"table": "BIDPEROFFER_D", "day": self.MONTH, "kind": "not in archive",
                       "detail": "no file for this table in AEMO's monthly archive"}, rec["problems"])
        self.assertEqual(code, 2)

    def test_pre_2015_table_read_from_the_whole_month_zip_by_range(self):
        days = span(date(2012, 6, 1), date(2012, 6, 30))
        rows = [(s, 1, r, 1, 0, 30.0, s) for d in days for s in intervals(d) for r in REGIONS]
        inner = zipped({"PUBLIC_DVD_DISPATCHPRICE_201206010000.CSV": aemo_csv([t(PRICE, rows)])})
        whole = zipped({"06/MMSDM_Historical_Data_SQLLoader/DATA/PUBLIC_DVD_DISPATCHPRICE_201206010000.zip": inner,
                        "06/MMSDM_Historical_Data_SQLLoader/DATA/PUBLIC_DVD_OTHER_201206010000.zip": b"x" * 5000})
        web = FakeNemweb()
        web.put("Data_Archive/Wholesale_Electricity/MMSDM/2012/", "MMSDM_2012_06.zip", whole)
        ranges = []

        def fetch_range(start, end):
            ranges.append((start, end))
            return whole[start:end + 1]

        code = monthly.run(self.margs(month="2012-06", tables="DISPATCHPRICE"), fetch=web, fetch_range=fetch_range)
        rec = json.load(open(os.path.join(self.store, "mrecord.json")))
        self.assertEqual(code, 0, rec["problems"])
        self.assertEqual(rec["tables"]["DISPATCHPRICE"]["rows"], 30 * 288 * 5)
        self.assertTrue(ranges)
        self.assertNotIn("https://nemweb.com.au/Data_Archive/Wholesale_Electricity/MMSDM/2012/MMSDM_2012_06.zip", web.requests)


class QueryTests(unittest.TestCase):
    def test_saved_question_runs_and_records_its_sql(self):
        with tempfile.TemporaryDirectory() as tmp:
            st = os.path.join(tmp, "store")
            web = fake_with_days(span(TODAY - timedelta(days=4), TODAY - timedelta(days=2)), [])
            daily.run(daily_args(st, sources="dispatchis"), fetch=web, today=TODAY)
            sql = os.path.join(tmp, "q.sql")
            with open(sql, "w") as fh:
                fh.write("SELECT REGIONID, count(*) AS n, avg(RRP) AS price FROM dispatchprice GROUP BY 1 ORDER BY 1")
            out = os.path.join(tmp, "out.csv")
            query.run(SimpleNamespace(store=st, sql=sql, text="", out=out, show=5))
            with open(out) as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual([r["REGIONID"] for r in rows], REGIONS)
            self.assertEqual(int(rows[0]["n"]), 3 * 288)
            meta = json.load(open(out + ".json"))
            self.assertEqual(len(meta["sql_sha256"]), 64)

    def test_saved_questions_parse(self):
        for f in sorted((ROOT / "data" / "aemo" / "queries").glob("*.sql")):
            con = duckdb.connect()
            con.execute("CREATE TABLE dispatch_unit_scada (SETTLEMENTDATE TIMESTAMP, DUID VARCHAR, SCADAVALUE DOUBLE)")
            con.execute("CREATE TABLE dispatchprice (SETTLEMENTDATE TIMESTAMP, REGIONID VARCHAR, INTERVENTION BIGINT, RRP DOUBLE)")
            con.execute("CREATE TABLE dispatchregionsum (SETTLEMENTDATE TIMESTAMP, REGIONID VARCHAR, INTERVENTION BIGINT, TOTALDEMAND DOUBLE)")
            con.execute("CREATE TABLE dualloc (DUID VARCHAR, GENSETID VARCHAR)")
            con.execute("CREATE TABLE genunits (GENSETID VARCHAR, CO2E_ENERGY_SOURCE VARCHAR)")
            con.execute("CREATE TABLE dudetailsummary (DUID VARCHAR, REGIONID VARCHAR, STATIONID VARCHAR, END_DATE TIMESTAMP)")
            con.execute("CREATE TABLE station (STATIONID VARCHAR, STATIONNAME VARCHAR)")
            con.execute(f.read_text()).fetchall()  # runs on empty tables without error


if __name__ == "__main__":
    unittest.main()


class EarlyFiguresNativeDemand(unittest.TestCase):
    """The early figures keep the two columns native demand is made of, when AEMO's daily report has them, so the
    newest day's price weighted by demand needn't wait for the archive bundle (it was blank on 18 Dec 2026)."""

    def convert(self, cols, row):
        from aemo import provisional
        data = zipped({"PUBLIC_DAILY_202612180000_20261219040503.CSV": aemo_csv([("DREGION", "", 3, cols, [row])])})
        with tempfile.TemporaryDirectory() as tmp:
            tables, surprises = provisional.convert("PUBLIC_DAILY_202612180000_20261219040503.zip", data, tmp)
            with open(tables["DISPATCHREGIONSUM"][0], encoding="latin-1") as fh:
                return tables["DISPATCHREGIONSUM"][1], list(csv.DictReader(fh)), surprises

    def test_kept_when_the_report_has_them(self):
        cols = ["SETTLEMENTDATE", "RUNNO", "REGIONID", "INTERVENTION", "RRP", "TOTALDEMAND", "NETINTERCHANGE", "INITIALSUPPLY", "TOTALINTERMITTENTGENERATION"]
        got, rows, surprises = self.convert(cols, ("2026/12/18 00:05:00", 1, "NSW1", 0, 90, 8000, -500, 8100.5, 950.25))
        self.assertIn("INITIALSUPPLY", got)
        self.assertIn("TOTALINTERMITTENTGENERATION", got)
        self.assertEqual((rows[0]["INITIALSUPPLY"], rows[0]["TOTALINTERMITTENTGENERATION"]), ("8100.5", "950.25"))
        self.assertFalse([x for x in surprises if "DREGION" in x], surprises)

    def test_left_out_when_it_lacks_them(self):
        cols = ["SETTLEMENTDATE", "RUNNO", "REGIONID", "INTERVENTION", "RRP", "TOTALDEMAND", "NETINTERCHANGE"]
        got, rows, surprises = self.convert(cols, ("2026/12/18 00:05:00", 1, "NSW1", 0, 90, 8000, -500))
        self.assertNotIn("INITIALSUPPLY", got)
        self.assertFalse([x for x in surprises if "DREGION" in x], surprises)
