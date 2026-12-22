"""Rebuilding final bids from AEMO's bid revisions, and the slim rebid record (scripts/aemo/bidgap.py), on a fake
archive checked against a plain reference of the rule (revisions replaced before 8 am, whose kept periods look like
half-hours, and a unit whose registration ends, included): a seed month and a validate month that have AEMO's final
tables, then a gap month (once half-hourly, once five-minute, which also covers a half-hourly offer carried into
five-minute days)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import duckdb  # noqa: E402

import aemo_bidgap  # noqa: E402
from aemo import bidgap, monthly  # noqa: E402

TS = "%Y/%m/%d %H:%M:%S"
REV_DAY = ["DUID", "BIDTYPE", "SETTLEMENTDATE", "OFFERDATE", "VERSIONNO", "PARTICIPANTID", "DAILYENERGYCONSTRAINT", "REBIDEXPLANATION",
           *bidgap.PRICES, "MINIMUMLOAD", "T1", "T2", "T3", "T4", "NORMALSTATUS", "LASTCHANGED", "MR_FACTOR", "ENTRYTYPE"]
REV_PER = ["DUID", "BIDTYPE", "SETTLEMENTDATE", "OFFERDATE", "PERIODID", "VERSIONNO", "MAXAVAIL", "FIXEDLOAD", "ROCUP", "ROCDOWN",
           "ENABLEMENTMIN", "ENABLEMENTMAX", "LOWBREAKPOINT", "HIGHBREAKPOINT", *bidgap.BANDS, "LASTCHANGED", "PASAAVAILABILITY", "MR_CAPACITY"]
# AEMO's newer layout, filed under the BIDPEROFFER name from March 2021: 288 periods always, its own month's days, not in order.
NEW_PER = ["DUID", "BIDTYPE", "TRADINGDATE", "OFFERDATETIME", "PERIODID", "MAXAVAIL", "FIXEDLOAD", "RAMPUPRATE", "RAMPDOWNRATE",
           "ENABLEMENTMIN", "ENABLEMENTMAX", "LOWBREAKPOINT", "HIGHBREAKPOINT", *bidgap.BANDS, "PASAAVAILABILITY"]
NEW_LAYOUT_FROM = date(2021, 3, 1)


def q(v):
    return f'"{v}"' if isinstance(v, str) and (" " in v or "," in v) else str(v)


def aemo_text(report, table, version, cols, rows):
    lines = ["C,FAKE,TEST", f"I,{report},{table},{version}," + ",".join(cols)]
    lines += [f"D,{report},{table},{version}," + ",".join(q(r[c]) for c in cols) for r in rows]
    lines.append("C,END OF REPORT")
    return ("\n".join(lines) + "\n").encode()


class World:
    """A few units' offers: (duid, bidtype, trading day, offer time, reason, mw(period))."""

    def __init__(self, five_min_from: date):
        self.five = five_min_from
        self.v = []
        self.span = {}   # units that join or leave: the first and last interval ends in AEMO's finals

    def periods(self, d):
        return 288 if d >= self.five else 48

    def version_periods(self, v):
        """A revision's periods as the rebuild reads it: AEMO's newer layout (its own month from March 2021) has 288."""
        return 288 if v[2] >= NEW_LAYOUT_FROM or v[2] >= self.five else 48

    def add(self, duid, bidtype, d, offer, reason, mw):
        self.v.append((duid, bidtype, d, offer, reason, mw))

    def in_force(self, duid, bidtype, d, i):
        """The plain rule: the same day's latest lodged by the gate; else the latest earlier day's latest."""
        lag = bidgap.LAG_5MS if d >= self.five else bidgap.LAG_BEFORE_5MS
        start = datetime(d.year, d.month, d.day, 4) + timedelta(minutes=5 * (i - 1))
        gate = start - timedelta(seconds=lag)
        same = [x for x in self.v if x[:3] == (duid, bidtype, d) and x[3] <= gate]
        if same:
            return max(same, key=lambda x: x[3])
        earlier = [x for x in self.v if x[:2] == (duid, bidtype) and x[2] < d]
        if not earlier:
            return None
        b = max(x[2] for x in earlier)
        return max([x for x in earlier if x[2] == b], key=lambda x: x[3])

    def keys(self):
        return sorted({x[:2] for x in self.v})

    def month_rows(self, month):
        first, last = bidgap.month_days(month)
        nxt = last + timedelta(days=1)
        day, per, new = [], [], []
        for duid, bt, d, offer, reason, mw in sorted(self.v, key=lambda x: (x[0], x[1], x[2], x[3])):
            base = {"DUID": duid, "BIDTYPE": bt, "SETTLEMENTDATE": d.strftime(TS), "OFFERDATE": offer.strftime(TS), "VERSIONNO": 1,
                    "PARTICIPANTID": "P1", "DAILYENERGYCONSTRAINT": 0, "REBIDEXPLANATION": reason, "MINIMUMLOAD": 0, "T1": 0, "T2": 0,
                    "T3": 0, "T4": 0, "NORMALSTATUS": "", "LASTCHANGED": offer.strftime(TS), "MR_FACTOR": "", "ENTRYTYPE": "REBID"}
            base.update({f"PRICEBAND{i}": 10 * i for i in range(1, 11)})
            if first <= d <= last:
                day.append(base)
            if first >= NEW_LAYOUT_FROM:
                if first <= d <= last:
                    for p in range(1, 289):
                        r = {"DUID": duid, "BIDTYPE": bt, "TRADINGDATE": d.strftime(TS), "OFFERDATETIME": offer.strftime(TS), "PERIODID": p,
                             "MAXAVAIL": mw(p), "FIXEDLOAD": "", "RAMPUPRATE": 3, "RAMPDOWNRATE": 3, "ENABLEMENTMIN": 0, "ENABLEMENTMAX": 0,
                             "LOWBREAKPOINT": 0, "HIGHBREAKPOINT": 0, "PASAAVAILABILITY": mw(p)}
                        r.update({f"BANDAVAIL{i}": (mw(p) if i == 1 else 0) for i in range(1, 11)})
                        new.append(r)
                continue
            # AEMO files a trading day's per-period revisions in the month before it ends: days 2 to the next month's 1st.
            if first + timedelta(days=1) <= d <= nxt:
                for p in range(1, self.periods(d) + 1):
                    r = {"DUID": duid, "BIDTYPE": bt, "SETTLEMENTDATE": d.strftime(TS), "OFFERDATE": offer.strftime(TS), "PERIODID": p,
                         "VERSIONNO": 1, "MAXAVAIL": mw(p), "FIXEDLOAD": 0, "ROCUP": 3, "ROCDOWN": 3, "ENABLEMENTMIN": 0, "ENABLEMENTMAX": 0,
                         "LOWBREAKPOINT": 0, "HIGHBREAKPOINT": 0, "LASTCHANGED": offer.strftime(TS), "PASAAVAILABILITY": mw(p), "MR_CAPACITY": 0}
                    r.update({f"BANDAVAIL{i}": (mw(p) if i == 1 else 0) for i in range(1, 11)})
                    per.append(r)
        # The newer layout's revisions come in no useful order (here: reversed, each revision's periods reversed too).
        new.reverse()
        return day, per, new

    def finals(self, month):
        first, last = bidgap.month_days(month)
        fday, fper = [], []
        d = first
        while d <= last:
            for duid, bt in self.keys():
                there = self.span.get(duid)
                day_row = False
                for i in range(1, 289):
                    e = datetime(d.year, d.month, d.day, 4) + timedelta(minutes=5 * i)
                    if there and not there[0] <= e <= there[1]:
                        continue
                    v = self.in_force(duid, bt, d, i)
                    if v is None:
                        continue
                    vp = i if self.version_periods(v) == 288 else (i + 5) // 6   # the revision's own period
                    pid = vp
                    fper.append({"SETTLEMENTDATE": d.strftime(TS), "DUID": duid, "BIDTYPE": bt, "BIDSETTLEMENTDATE": v[2].strftime(TS),
                                 "OFFERDATE": v[3].strftime(TS), "PERIODID": pid, "VERSIONNO": 1, "MAXAVAIL": v[5](vp), "FIXEDLOAD": 0,
                                 "ROCUP": 3, "ROCDOWN": 3, "ENABLEMENTMIN": 0, "ENABLEMENTMAX": 0, "LOWBREAKPOINT": 0, "HIGHBREAKPOINT": 0,
                                 **{f"BANDAVAIL{k}": (v[5](vp) if k == 1 else 0) for k in range(1, 11)},
                                 "LASTCHANGED": v[3].strftime(TS), "PASAAVAILABILITY": v[5](vp), "INTERVAL_DATETIME": e.strftime(TS), "MR_CAPACITY": 0})
                    if not day_row:
                        day_row = True
                        fday.append({"SETTLEMENTDATE": d.strftime(TS), "DUID": duid, "BIDTYPE": bt, "BIDSETTLEMENTDATE": v[2].strftime(TS),
                                     "OFFERDATE": v[3].strftime(TS), "VERSIONNO": 1, "PARTICIPANTID": "P1", "DAILYENERGYCONSTRAINT": 0,
                                     "REBIDEXPLANATION": v[4], **{f"PRICEBAND{k}": 10 * k for k in range(1, 11)}, "MINIMUMLOAD": 0,
                                     "T1": 0, "T2": 0, "T3": 0, "T4": 0, "NORMALSTATUS": "", "LASTCHANGED": v[3].strftime(TS),
                                     "MR_FACTOR": "", "ENTRYTYPE": "REBID"})
            d += timedelta(days=1)
        return fday, fper

    def files(self, month, with_finals):
        day, per, new = self.month_rows(month)
        out = {"BIDDAYOFFER": aemo_text("OFFER", "BIDDAYOFFER", 2, REV_DAY, day),
               "BIDPEROFFER": (aemo_text("OFFER", "BIDOFFERPERIOD", 1, NEW_PER, new) if new
                               else aemo_text("OFFER", "BIDPEROFFER", 1, REV_PER, per))}
        if with_finals:
            fday, fper = self.finals(month)
            out["BIDDAYOFFER_D"] = aemo_text("BID", "BIDDAYOFFER_D", 2, bidgap.DAY_COLS, fday)
            out["BIDPEROFFER_D"] = aemo_text("BID", "BIDPEROFFER_D", 2, bidgap.PER_COLS, fper)
        return out


def make_world(five: date) -> World:
    w = World(five)
    d, end = date(2021, 1, 1), date(2021, 4, 1)
    while d <= end:
        prev = datetime(d.year, d.month, d.day) - timedelta(hours=12)
        # U1 bids every day and rebids most days: once mid-morning, once a second outside the 5 pm interval's gate.
        w.add("U1", "ENERGY", d, prev, "DAILY", lambda p, k=d.day: 100 + k)
        if d.day % 4 == 0:   # replaced before 8 am: every period the first offer is used for is 48 or less
            w.add("U1", "ENERGY", d, datetime(d.year, d.month, d.day, 6, 28), "EARLY REBID", lambda p, k=d.day: 30 + k + (p % 5))
        if d.day % 3:
            w.add("U1", "ENERGY", d, datetime(d.year, d.month, d.day, 10, 28), "PLANT TRIP", lambda p, k=d.day: 50 + k + (p % 7))
            lag = bidgap.LAG_5MS if d >= five else bidgap.LAG_BEFORE_5MS
            w.add("U1", "ENERGY", d, datetime(d.year, d.month, d.day, 17, 0) - timedelta(seconds=lag - 1), "PRICE CHANGE",
                  lambda p, k=d.day: 70 + k)
        # U2 bids only in January: its last offer is carried for the rest of the run.
        if d.month == 1:
            w.add("U2", "ENERGY", d, prev, "DAILY", lambda p, k=d.day: 200 + k + p)
        # U3, an FCAS offer, starts on 14 February.
        if d >= date(2021, 2, 14):
            w.add("U3", "RAISE6SEC", d, prev + timedelta(hours=1), "DAILY", lambda p: 5)
        # U4 bids every day, but its registration ends on 20 March, and it was in dispatch until 1:20 pm that day: its offers
        # after that don't count. U5 bids from 10 March, a day before it is registered (from midnight on the 11th).
        w.add("U4", "ENERGY", d, prev, "DAILY", lambda p, k=d.day: 40 + (p + k) % 9)
        if d >= date(2021, 3, 10):
            w.add("U5", "ENERGY", d, prev, "DAILY", lambda p, k=d.day: 60 + (p + k) % 9)
        d += timedelta(days=1)
    w.span["U4"] = (datetime(2020, 1, 1), datetime(2021, 3, 20, 13, 20))
    w.span["U5"] = (datetime(2021, 3, 11, 0, 5), datetime(2999, 1, 1))
    return w


def write_registration(st):
    d = os.path.join(st, "parquet", "DUDETAILSUMMARY", "version=7", "snapshot=2026-11")
    os.makedirs(d, exist_ok=True)
    duckdb.connect().execute(f"""COPY (SELECT * FROM (VALUES ('U1', TIMESTAMP '2000-01-01', TIMESTAMP '2999-12-31'), ('U3', TIMESTAMP '2021-02-14', TIMESTAMP '2999-12-31'),
        ('U4', TIMESTAMP '2000-01-01', TIMESTAMP '2021-02-01'), ('U4', TIMESTAMP '2021-02-01', TIMESTAMP '2021-03-20'), ('U5', TIMESTAMP '2021-03-11', TIMESTAMP '2999-12-31')) t(DUID, START_DATE, END_DATE))
        TO '{d}/data.parquet' (FORMAT parquet)""")   # U2 isn't listed: kept
    d = os.path.join(st, "parquet", "DISPATCHLOAD", "version=1", "month=2021-03")
    os.makedirs(d, exist_ok=True)
    duckdb.connect().execute(f"""COPY (SELECT 'U4' AS DUID, TIMESTAMP '2021-03-01 00:00:00' + i * INTERVAL 5 MINUTE AS SETTLEMENTDATE, 0 AS INTERVENTION, 1.0 AS TOTALCLEARED
        FROM range(1, 6000) r(i) WHERE TIMESTAMP '2021-03-01 00:00:00' + i * INTERVAL 5 MINUTE <= TIMESTAMP '2021-03-20 13:20:00') TO '{d}/m.parquet' (FORMAT parquet)""")


class Archive:
    """Serves a World's files in place of the archive."""

    def __init__(self, world, finals_months):
        self.w, self.finals, self.cache = world, set(finals_months), {}

    def files(self, month):
        if month not in self.cache:
            self.cache[month] = self.w.files(month, month in self.finals)
            if month == "2021-03" and month in self.finals:
                # An offer in AEMO's finals that its revision files don't hold: U1's from 3:45 am at the end of the 20th's trading day.
                n, out = 0, []
                for line in self.cache[month]["BIDPEROFFER_D"].decode().split("\n"):
                    f = line.split(",")
                    if line.startswith("D,") and f[5] == "U1" and '"2021/03/20 00:00:00"' == f[4] and int(f[-2].strip('"')[11:16].replace(":", "")) in (345, 350, 355, 400):
                        f[8] = '"2021/03/21 03:30:00"'
                        n += 1
                    out.append(",".join(f))
                assert n == 4, n
                self.cache[month]["BIDPEROFFER_D"] = "\n".join(out).encode()
        return self.cache[month]

    def find_sources(self, month, tables, fetch, fetch_range=None):
        f = self.files(month)
        return {t: ([{"name": f"PUBLIC_DVD_{t}_{month.replace('-', '')}010000.CSV", "url": f"{month}/{t}", "size": len(f[t]), "part": 1}]
                    if t in f else []) for t in tables}

    def fetch_source(self, src, tmp, fetch, fetch_range=None):
        month, t = src["url"].split("/")
        data = self.files(month)[t]
        return src["name"], data, len(data), "fake"


def build_program(folder):
    prog = os.path.join(folder, "bidstream")
    subprocess.run(["gcc", "-O2", "-o", prog, str(ROOT / "scripts/aemo/bidstream.c")], check=True)
    return prog


class BidGapChain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.program = build_program(cls.dir)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def patch(self, arch, five=None):
        old = monthly.find_sources, monthly.fetch_source, bidgap.FIVE_MINUTE_FROM
        monthly.find_sources, monthly.fetch_source = arch.find_sources, arch.fetch_source
        if five:
            bidgap.FIVE_MINUTE_FROM = five

        def undo():
            monthly.find_sources, monthly.fetch_source, bidgap.FIVE_MINUTE_FROM = old
        self.addCleanup(undo)

    def patch_check(self):
        old = aemo_bidgap.CHECK_FROM
        aemo_bidgap.CHECK_FROM = "2021-03"
        self.addCleanup(setattr, aemo_bidgap, "CHECK_FROM", old)

    def run_chain(self, five: date):
        world = make_world(five)
        self.patch(Archive(world, ["2021-01", "2021-02", "2021-03"]), five)
        work = tempfile.mkdtemp(dir=self.dir)
        st, carry, tmp = (os.path.join(work, x) for x in ("store", "carry", "tmp"))
        for x in (st, tmp):
            os.makedirs(x)
        write_registration(st)
        recs = {}
        # The newer layout's check stands in on March 2021 (served with finals for it), before any gap month is written.
        self.patch_check()
        path = os.path.join(work, "check.json")
        code = aemo_bidgap.main(["month", "--month", "2021-03", "--check", "--store", st, "--program", self.program, "--tmp", tmp,
                                 "--pause", "0", "--record", path])
        recs["check"] = json.load(open(path))
        self.assertEqual(code, 0, recs["check"].get("problem"))
        self.assertTrue(json.load(open(os.path.join(st, "runs", "bidgap", "layout-check.json")))["passed"])
        self.assertEqual((sorted(x for x in os.listdir(st) if x != "coverage"), sorted(os.listdir(os.path.join(st, "parquet")))), (["parquet", "runs"], ["DISPATCHLOAD", "DUDETAILSUMMARY"]),
                         "the check writes nothing but its own result")
        for m in ("2021-01", "2021-02", "2021-03"):
            path = os.path.join(work, f"{m}.json")
            code = aemo_bidgap.main(["month", "--month", m, "--store", st, "--carry", carry, "--program", self.program,
                                     "--tmp", tmp, "--pause", "0", "--record", path])
            recs[m] = json.load(open(path))
            self.assertEqual(code, 0, (m, recs[m].get("problem"), recs[m].get("compared")))
        return world, st, recs

    def check_gap(self, world, st, recs):
        self.assertEqual([recs[m]["mode"] for m in ("check", "2021-01", "2021-02", "2021-03")], ["check", "seed", "validate", "gap"])
        chk = recs["check"]["compared"]["per_interval"]
        self.assertEqual((chk["identical_pct_of_offers_on_file"], chk["offer_not_on_file"], chk["offer_not_on_file_units"]), (100.0, 4, {"U1": 4}), chk)
        self.assertEqual(chk["aemo_rows"] - chk["identical"], 4, "an offer AEMO's revisions don't hold is counted apart, and still not identical")
        self.assertEqual(chk["rebuilt_rows"], chk["aemo_rows"], "nothing carried past the end of a registration")
        # U4: from 1:25 pm on the 20th to 4 am on 1 April; U5: from 4:05 am to midnight on the 10th.
        self.assertEqual(recs["2021-03"]["not_in_market"], {"units": 2, "first_day_and_intervals": {"U4": ["2021-03-20", 12 * 288 - 112], "U5": ["2021-03-10", 240]},
                                                            "units_not_in_registration": 1, "units_checked_against_dispatch": 1})
        day = recs["check"]["compared"]["daily"]
        self.assertEqual((day["identical_pct"], day["rebuilt_rows"]), (100.0, day["aemo_rows"]), "a daily row for a day a unit is there for any part of")
        self.assertEqual([recs[m]["stream"]["max_period"] for m in ("check", "2021-03")], [288, 288])
        self.assertLess(chk["aemo_rows"], chk["aemo_rows_all"], "only offers lodged for that month (U2's, from January, left out)")
        self.assertIn("skipped", recs["2021-03"]["spot_check"], "no price setters in the store copy: said, not failed")
        cmp = recs["2021-02"]["compared"]
        self.assertEqual(cmp["per_interval"]["identical_pct"], 100.0, cmp)
        self.assertEqual(cmp["daily"]["identical_pct"], 100.0, cmp)
        self.assertEqual(cmp["per_interval"]["rebuilt_rows"], cmp["per_interval"]["aemo_rows"])
        # March, rebuilt and written, against the plain rule.
        con = duckdb.connect()
        got = {r[:3]: r[3:] for r in con.execute(f"""SELECT DUID || '|' || BIDTYPE, CAST(SETTLEMENTDATE AS DATE), INTERVAL_DATETIME,
                OFFERDATE, MAXAVAIL, BANDAVAIL1, PERIODID FROM read_parquet('{st}/parquet/BIDPEROFFER_D/*/month=2021-03/*.parquet')""").fetchall()}
        want = {}
        for r in world.finals("2021-03")[1]:
            k = (f"{r['DUID']}|{r['BIDTYPE']}", datetime.strptime(r["SETTLEMENTDATE"], TS).date(), datetime.strptime(r["INTERVAL_DATETIME"], TS))
            want[k] = (datetime.strptime(r["OFFERDATE"], TS), float(r["MAXAVAIL"]), float(r["BANDAVAIL1"]), int(r["PERIODID"]))
        self.assertEqual(set(got), set(want))
        bad = [(k, got[k], want[k]) for k in want if (got[k][0], float(got[k][1]), float(got[k][2]), int(got[k][3])) != want[k]]
        self.assertEqual(bad[:5], [])
        days = con.execute(f"SELECT count(*), count(DISTINCT DUID) FROM read_parquet('{st}/parquet/BIDDAYOFFER_D/*/month=2021-03/*.parquet')").fetchone()
        self.assertEqual(days, (31 * 3 + 20 + 22, 5))
        # The rebid record: every revision of the month, each with its availability summary (the first day's from the carry).
        rev = con.execute(f"""SELECT count(*), count(PERIODS), count(*) FILTER (WHERE REBIDEXPLANATION = 'PLANT TRIP' AND INTERVALS_CHANGED > 0)
            FROM read_parquet('{st}/parquet/BIDREVISIONS/*/month=2021-03/*.parquet')""").fetchone()
        n = len([v for v in world.v if v[2].strftime("%Y-%m") == "2021-03"])
        n1 = len([v for v in world.v if v[2] == date(2021, 3, 1)])
        self.assertEqual(rev[:2], (n, n1), "the newer layout isn't in order: summaries only for the first day (from the older layout's carry)")
        self.assertIn("left out", recs["2021-03"]["period_summaries"])
        feb = con.execute(f"""SELECT count(*), count(PERIODS), count(*) FILTER (WHERE REBIDEXPLANATION = 'PLANT TRIP' AND INTERVALS_CHANGED > 0)
            FROM read_parquet('{st}/parquet/BIDREVISIONS/*/month=2021-02/*.parquet')""").fetchone()
        nf = len([v for v in world.v if v[2].strftime("%Y-%m") == "2021-02"])
        self.assertEqual(feb[:2], (nf, nf), "AEMO's older layout, in order: every revision summarised (the first day from the carry)")
        self.assertGreater(feb[2], 0)
        self.assertEqual([recs["2021-03"]["rebuilt"][k] for k in ("per_missing", "per_missing_units", "day_missing_units")], [0, {}, {}])
        self.assertGreater(recs["2021-03"]["rebuilt"]["per_by_source"].get("state", 0), 0)   # U2, carried from January

    def test_half_hourly_gap(self):
        self.check_gap(*self.run_chain(date(2021, 10, 1)))

    def test_five_minute_gap_with_a_half_hourly_offer_carried_in(self):
        self.check_gap(*self.run_chain(date(2021, 3, 1)))

    def test_a_gap_month_waits_for_the_layout_check(self):
        self.patch(Archive(make_world(date(2021, 10, 1)), []))
        work = tempfile.mkdtemp(dir=self.dir)
        code = aemo_bidgap.main(["month", "--month", "2021-03", "--store", work, "--carry", os.path.join(work, "carry"),
                                 "--program", self.program, "--tmp", work, "--pause", "0", "--record", os.path.join(work, "r.json")])
        self.assertEqual(code, 2)
        self.assertIn("newer layout's check", json.load(open(os.path.join(work, "r.json")))["problem"])

    def test_a_gap_month_needs_the_chain(self):
        self.patch(Archive(make_world(date(2021, 10, 1)), []))
        work = tempfile.mkdtemp(dir=self.dir)
        os.makedirs(os.path.join(work, "runs", "bidgap"))
        json.dump({"passed": True}, open(os.path.join(work, "runs", "bidgap", "layout-check.json"), "w"))
        code = aemo_bidgap.main(["month", "--month", "2021-03", "--store", work, "--carry", os.path.join(work, "carry"),
                                 "--program", self.program, "--tmp", work, "--pause", "0", "--record", os.path.join(work, "r.json")])
        self.assertEqual(code, 2)
        self.assertIn("chain", json.load(open(os.path.join(work, "r.json")))["problem"])


class NotFilled(unittest.TestCase):
    def test_rows_that_can_t_be_filled_are_listed_by_unit(self):
        con = duckdb.connect()
        con.execute("""CREATE TABLE chosen AS SELECT k, DATE '2021-04-01' AS d, i AS idx, TIMESTAMP '2021-04-01 04:00:00' + i * INTERVAL 5 MINUTE AS e, i AS pid,
            DATE '2021-04-01' AS bday_c, '2021/04/01 00:00:00' AS day_txt_c, 'o' AS offer_txt_c, 'day' AS src
            FROM (VALUES ('A|ENERGY|GEN'), ('B|ENERGY|GEN')) t(k), range(1, 289) r(i)""")
        bands = ", ".join(f"'0' AS {b}" for b in bidgap.BANDS)
        con.execute(f"""CREATE TABLE pool AS SELECT k, bday_c AS bday, offer_txt_c AS offer_txt, idx AS pid, 288 AS np, '9' AS MAXAVAIL, '' AS FIXEDLOAD, {bands}
            FROM chosen WHERE k LIKE 'A%' OR idx > 3""")
        con.execute("CREATE TABLE vperiods AS SELECT k, bday, offer_txt, 288 AS vmax FROM pool GROUP BY ALL")
        con.execute("CREATE TABLE dayrows AS SELECT 'A|ENERGY|GEN' AS k, DATE '2021-04-01' AS bday, 'o' AS offer_txt")
        got = bidgap.build_finals(con, "2021-04", False)
        self.assertEqual((got["per_missing"], got["per_missing_units"], got["day_missing"], got["day_missing_units"]), (3, {"B": 3}, 1, {"B": 1}))
        self.assertTrue(bidgap.too_many_missing(got), "3 of 576 rows")

    def test_how_many_unfilled_rows_stop_a_month(self):
        r = lambda per, day: {"per_missing_pct": per, "day_missing_pct": day}  # noqa: E731
        self.assertFalse(bidgap.too_many_missing(r(0.0041, 0.0163)), "the hours before one unit's first offers in six services (3 May 2021)")
        week = 100 * 7 * 288 * 10 / 10_000_000   # a unit's ten services for a week, of a month's rows
        self.assertTrue(bidgap.too_many_missing(r(week, 0.0)))
        self.assertTrue(bidgap.too_many_missing(r(0.0, 0.21)))


class SpotCheck(unittest.TestCase):
    def test_the_fill_ends_in_the_price_setting_band(self):
        st = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, st, True)
        con = duckdb.connect()
        for t, sql in (("PRICESETTER", """SELECT * FROM (VALUES ('SA1', 'U1', TIMESTAMP '2021-03-02 18:30:00', 3, 80.0, 82.0, 'Energy', 'DISPATCH', 1.0),
                                                         ('SA1', 'U2', TIMESTAMP '2021-03-02 18:30:00', 2, 80.0, 82.0, 'Energy', 'DISPATCH', 1.0),
                                                         ('SA1', 'U1', TIMESTAMP '2021-03-02 18:35:00', 3, 80.0, 82.0, 'Energy', 'DISPATCH', 1.0))
                                              t(REGIONID, UNIT, PERIODID, BANDNO, RRNBANDPRICE, PRICE, MARKET, RUNTYPE, INCREASE), (SELECT 'ENOF' AS DISPATCHEDMARKET)
                                      UNION ALL SELECT 'SA1', 'U1', TIMESTAMP '2021-03-02 18:30:00', 7, 1.0, 82.0, 'Energy', 'DISPATCH', 1.0, 'R5RE'"""),
                       ("DISPATCHLOAD", """SELECT * FROM (VALUES (TIMESTAMP '2021-03-02 18:30:00', 'U1', 0, 150.0), (TIMESTAMP '2021-03-02 18:30:00', 'U2', 0, 50.0))
                                               t(SETTLEMENTDATE, DUID, INTERVENTION, TOTALCLEARED)""")):
            d = os.path.join(st, "parquet", t, "version=1", "month=2021-03")
            os.makedirs(d)
            con.execute(f"COPY ({sql}) TO '{d}/m.parquet' (FORMAT parquet)")
        bands = ", ".join(f"'{v}' AS BANDAVAIL{i}" for i, v in enumerate((100, 0, 100, 0, 0, 0, 0, 0, 0, 0), 1))
        con.execute(f"""CREATE TABLE per AS SELECT DUID, 'ENERGY' AS BIDTYPE, '2021/03/02 18:30:00' AS INTERVAL_DATETIME, '200' AS MAXAVAIL, {bands}
            FROM (VALUES ('U1'), ('U2')) t(DUID)""")
        out = bidgap.spot_check(con, st, "2021-03", "per")
        # U1: 150 MW fills bands 1 (100) and 3 (50 of 100): it ends in band 3, the price setter's. U2: 50 MW ends in band 1, not 2 (0 MW).
        self.assertEqual((out["setters_sampled"], out["with_rebuilt_offer"], out["with_target"], out["fill_ends_in_band"], out["band_has_mw"]),
                         (2, 2, 2, 1, 1), "18:35 is not a sampled time; a frequency-service offer isn't an energy offer")
        self.assertEqual(out["fill_ends_in_band_pct"], 50.0)
        self.assertIn("skipped", bidgap.spot_check(con, st, "2021-04", "per"))


class BidStream(unittest.TestCase):
    def test_out_of_order_revisions_are_caught(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        prog = build_program(d)
        rows = [{"DUID": u, "BIDTYPE": "ENERGY", "SETTLEMENTDATE": "2021/03/02 00:00:00", "OFFERDATE": o, "PERIODID": 1, "MAXAVAIL": 1,
                 **{b: 0 for b in bidgap.BANDS}} for u, o in (("A", "2021/03/01 10:00:00"), ("B", "2021/03/01 10:00:00"), ("A", "2021/03/01 11:00:00"))]
        text = aemo_text("OFFER", "BIDPEROFFER", 1, ["DUID", "BIDTYPE", "SETTLEMENTDATE", "OFFERDATE", "PERIODID", "MAXAVAIL", *bidgap.BANDS], rows)
        open(os.path.join(d, "w.tsv"), "w").close()
        p = subprocess.run([prog, "BIDPEROFFER", os.path.join(d, "w.tsv"), os.path.join(d, "r.csv"), os.path.join(d, "v.tsv")],
                           input=text, capture_output=True)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["order_breaks"], 1)

    def test_modes(self):
        self.assertEqual([aemo_bidgap.mode_for(m) for m in ("2020-12", "2021-01", "2021-02", "2021-03", "2024-07", "2024-08")],
                         ["record", "seed", "validate", "gap", "gap", "record"])


if __name__ == "__main__":
    unittest.main()
