"""Past trading days' offers and rebids, from AEMO's record of every one (scripts/display/more/past_rebids.py), and the rebids tool on them."""
from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import bids, more, rebids  # noqa: E402
from display.more import past_rebids as past  # noqa: E402

PRICES = [-1000, 0, 50, 100, 150, 200, 300, 500, 1000, 13500]
DAY = "2015-06-10"


def rev(duid, day, at, kind="REBID", reason=None, category=None, change=None, periods=48, dr="GEN", prices=PRICES, limit=0, bidtype="ENERGY"):
    """A row of the record. change: (periods changed, end of the first, end of the last, largest change in availability)."""
    n, a, b, mx = change or (None, None, None, None)
    return {"SETTLEMENTDATE": f"{day} 00:00:00", "DUID": duid, "BIDTYPE": bidtype, "DIRECTION": dr, "OFFERDATE": at, "VERSIONNO": 1, "PARTICIPANTID": "CO", "ENTRYTYPE": kind,
            "REBIDEXPLANATION": reason, "REBID_EVENT_TIME": None, "REBID_AWARE_TIME": None, "REBID_DECISION_TIME": None, "REBID_CATEGORY": category, "DAILYENERGYCONSTRAINT": limit,
            **{f"PRICEBAND{k}": p for k, p in enumerate(prices, 1)}, "PERIODS": periods, "INTERVALS_CHANGED": n, "FIRST_INTERVAL_CHANGED": a, "LAST_INTERVAL_CHANGED": b,
            "MAXAVAIL_LARGEST_CHANGE_MW": mx, "MAXAVAIL_MEAN_CHANGE_MW": None}


REVISIONS = {
    "2015-06": [
        rev("COAL1", DAY, "2015-06-09 11:00:00", "DAILY"),
        rev("COAL1", DAY, "2015-06-10 16:02:14.250", reason='1600 A forecast, "SA" price', category="A", change=(4, "2015-06-10 16:30:00", "2015-06-10 18:00:00", 0)),
        rev("COAL1", DAY, "2015-06-10 18:31:00", reason="1825 P tube leak", category="P", change=(19, "2015-06-10 19:00:00", "2015-06-11 04:00:00", -50.5), limit=900),
        rev("COAL1", DAY, "2015-06-11 03:58:14", reason="1825 P tube leak", category="P", change=(0, None, None, 0), limit=900),
        rev("COAL1", DAY, "2015-06-10 09:00:00", bidtype="RAISE6SEC", reason="another service"),
        rev("COAL1", "2015-06-11", "2015-06-10 11:00:00", "DAILY"),
        rev("PUMP1", DAY, "2015-06-09 12:00:00", "DAILY"),
        rev("WIND1", DAY, "2015-06-09 12:00:00", "DAILY"),
        rev("GHOST", DAY, "2015-06-09 12:00:00", "DAILY")],
    "2024-09": [
        rev("BATT1", "2024-09-05", "2024-09-04 11:30:00", None, periods=None), rev("BATT1", "2024-09-05", "2024-09-04 11:30:00", None, periods=None, dr="LOAD"),
        rev("BATT1", "2024-09-05", "2024-09-05 05:00:00", None, reason="0459 A price", periods=None, prices=[*PRICES[:9], 17500]),
        rev("BATT1", "2024-09-05", "2024-09-05 05:00:00", None, reason="0459 A price", periods=None, dr="LOAD")]}
UNITS = {"COAL1": ("NSW1", "GENERATOR", "BIGCOAL", "OLDCO"), "PUMP1": ("QLD1", "LOAD", "PUMPS", "OLDCO"), "WIND1": ("SA1", "GENERATOR", "BREEZY", "OLDCO"), "BATT1": ("SA1", "BIDIRECTIONAL", "BATT", "OLDCO")}


def quiet(f, *a):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        got = f(*a)
    return got, out.getvalue()


class Past(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.aemo, cls.site = r2.LocalBucket(os.path.join(cls.tmp.name, "aemo")), r2.LocalBucket(os.path.join(cls.tmp.name, "site"))
        for m, rows in REVISIONS.items():
            cls.table(f"BIDREVISIONS/version=1/month={m}/month__bidgap.parquet", rows, {"SETTLEMENTDATE": "TIMESTAMP", "OFFERDATE": "TIMESTAMP", "FIRST_INTERVAL_CHANGED": "TIMESTAMP", "LAST_INTERVAL_CHANGED": "TIMESTAMP",
                                                                                         "PERIODS": "BIGINT", "INTERVALS_CHANGED": "BIGINT", "MAXAVAIL_LARGEST_CHANGE_MW": "DOUBLE", "VERSIONNO": "BIGINT"})
        # AEMO's final bids for one day, by its registration: the offer in force each 5 minutes.
        times = ["2015-06-09 11:00:00"] * 150 + ["2015-06-10 16:02:14"] * 25 + ["2015-06-10 18:31:00"] * 113
        when = lambda i: f"2015-06-1{(i * 5 + 240) // 1440} {(i * 5 + 240) // 60 % 24:02d}:{i * 5 % 60:02d}:00"  # noqa: E731
        final = {"SETTLEMENTDATE": f"{DAY} 00:00:00", "BIDSETTLEMENTDATE": f"{DAY} 00:00:00", "BIDTYPE": "ENERGY", "VERSIONNO": 1}
        stamps = {k: "TIMESTAMP" for k in ("SETTLEMENTDATE", "BIDSETTLEMENTDATE", "OFFERDATE", "INTERVAL_DATETIME")}
        cls.table("BIDPEROFFER_D/version=2/month=2015-06/month__mmsdm.parquet",
                  [{**final, "DUID": "COAL1", "OFFERDATE": times[i - 1], "INTERVAL_DATETIME": when(i)} for i in range(1, 289)]
                  + [{**final, "DUID": "PUMP1", "OFFERDATE": "2015-06-09 12:00:00", "INTERVAL_DATETIME": when(i)} for i in range(1, 289)], stamps)
        cls.table("BIDDAYOFFER_D/version=2/month=2015-06/month__mmsdm.parquet", [{**final, "DUID": "COAL1", "OFFERDATE": "2015-06-10 18:31:00", **{f"PRICEBAND{k}": p for k, p in enumerate(PRICES, 1)}}], stamps)
        snap = "snapshot=2026-11/data.parquet"
        cls.table(f"DUDETAILSUMMARY/version=1/{snap}", [{"DUID": d, "REGIONID": r, "DISPATCHTYPE": k, "STATIONID": s, "PARTICIPANTID": p, "START_DATE": "2005-01-01 00:00:00"} for d, (r, k, s, p) in UNITS.items()], {"START_DATE": "TIMESTAMP"})
        cls.table(f"STATION/version=1/{snap}", [{"STATIONID": s, "STATIONNAME": f"{s} Station"} for _, _, s, _ in UNITS.values()])
        cls.table(f"PARTICIPANT/version=1/{snap}", [{"PARTICIPANTID": "OLDCO", "NAME": "New Name", "LASTCHANGED": "2020-01-01 00:00:00"}, {"PARTICIPANTID": "OLDCO", "NAME": "Old Name", "LASTCHANGED": "2003-01-01 00:00:00"}], {"LASTCHANGED": "TIMESTAMP"})
        cls.table(f"DUALLOC/version=1/{snap}", [{"DUID": d, "GENSETID": d, "EFFECTIVEDATE": "2005-01-01 00:00:00", "VERSIONNO": 1} for d in UNITS])
        cls.table(f"GENUNITS/version=1/{snap}", [{"GENSETID": d, "CO2E_ENERGY_SOURCE": f} for d, f in (("COAL1", "Black coal"), ("PUMP1", "Hydro"), ("WIND1", "Wind"), ("BATT1", "Battery storage"))])
        # A day the morning job made, with its file a unit, and the index it keeps.
        cls.site.put_bytes("rebids/unit/batt1/2024-09-20.json", b"{}")
        cls.site.put_bytes("bids/units.json", json.dumps({"units": {bids.slug(d): {"duid": d, "region": r, "station": "Now", "company": "Now", "fuel": "coal", "type": k} for d, (r, k, _, _) in UNITS.items()}}).encode())
        cls.said, cls.log = quiet(past.run, cls.context(["2015-06..2015-08", "2024-09"]))

    @classmethod
    def table(cls, key, rows, types=None):
        import duckdb
        src, path = os.path.join(cls.tmp.name, "rows.json"), os.path.join(cls.tmp.name, "aemo", "parquet", key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Path(src).write_text(json.dumps(rows))
        cols = ", ".join(f"CAST({c} AS {(types or {}).get(c) or ('DOUBLE' if c.startswith('PRICEBAND') or c == 'DAILYENERGYCONSTRAINT' else 'VARCHAR')}) AS {c}" for c in rows[0])
        duckdb.connect().execute(f"COPY (SELECT {cols} FROM read_json_auto('{src}', sample_size=-1)) TO '{path}' (FORMAT parquet)")

    @classmethod
    def context(cls, args, shard=(0, 1)):
        return more.Context(args, shard, os.path.join(cls.tmp.name, "store"), os.path.join(cls.tmp.name, "out"), cls.aemo, more.Site(cls.site, past.PREFIX))

    def day(self, region, day):
        return json.loads(self.site.get_bytes(f"rebids/region/{region}/{day}.json"))

    def test_a_day_with_what_each_offer_changed(self):
        d = self.day("nsw", DAY)
        self.assertEqual([o[:4] for o in d["offers"]], [["2015-06-09T11:00:00", "COAL1", "DAILY", None], ["2015-06-10T16:02:14", "COAL1", "REBID", "A"], ["2015-06-10T18:31:00", "COAL1", "REBID", "P"], ["2015-06-11T03:58:14", "COAL1", "REBID", "P"]])
        self.assertEqual([o[4] for o in d["offers"]], [None, 0, 1, 1], "each reason is kept once")
        self.assertEqual(d["reasons"], ['1600 A forecast, "SA" price', "1825 P tube leak"])
        # Half hours 25 to 28, ending 4:30 to 6 pm, are the 5 minutes ending 4:05 to 6 pm.
        self.assertEqual([o[5] for o in d["offers"]], [[["GEN", 288, 1, 288, None]], [["GEN", 24, 145, 168, 0]], [["GEN", 114, 175, 288, -50.5]], [["GEN", 0, None, None, None]]])
        self.assertEqual([o[6:] for o in d["offers"]], [[], [], [["daily energy limit"]], []])
        self.assertEqual(d["units"], {"COAL1": {"station": "BIGCOAL Station", "company": "Old Name", "fuel": "coal", "type": "GENERATOR", "prices": {"GEN": PRICES}}}, "named as at the time")
        self.assertEqual((d["note"], d["words"]), (past.NOTE_HALF_HOURS, rebids.WORDS))

    def test_a_pump_bids_to_consume(self):
        d = self.day("qld", DAY)
        self.assertEqual((d["offers"][0][5], list(d["units"]["PUMP1"]["prices"])), ([["LOAD", 288, 1, 288, None]], ["LOAD"]))

    def test_a_day_whose_record_lacks_it_says_so(self):
        d = self.day("sa", "2024-09-05")
        self.assertEqual(d["offers"], [["2024-09-04T11:30:00", "BATT1", "DAILY", None, None, [["GEN", None], ["LOAD", None]]], ["2024-09-05T05:00:00", "BATT1", "REBID", None, 0, [["GEN", None], ["LOAD", None]], ["band prices"]]])
        self.assertEqual(d["units"]["BATT1"]["prices"], {"GEN": [*PRICES[:9], 17500], "LOAD": PRICES})
        self.assertEqual(d["note"], " ".join([past.NOTE_NONE, past.NOTE_CATEGORY, past.NOTE_KIND]))

    def test_the_same_layout_as_the_morning_s_files(self):
        import datetime
        import numpy as np
        o = {"at": "2026-12-22T05:00:00", "kind": "DAILY", "participant": "CO", "reason": None, "category": None, "event": None, "aware": None, "decision": None,
             "dirs": {"GEN": {"prices": PRICES, "mw": np.zeros((288, 11)), "other": np.zeros((288, 6)), "seen": np.ones(288, bool), "daily": [""] * 6}}}
        files, _ = rebids.build_day(datetime.date(2026, 12, 22), {"COAL1": [o]}, {"COAL1": {"region": "NSW1", "slug": "coal1"}}, "x")
        ours, theirs = self.day("nsw", DAY), files["rebids/region/nsw/2026-12-22.json"]
        self.assertEqual([k for k in ours if k != "note"], list(theirs))
        self.assertEqual((list(ours["units"]["COAL1"]), len(ours["offers"][0])), (list(theirs["units"]["COAL1"]), len(theirs["offers"][0])))

    def test_what_a_run_writes_and_says(self):
        keys = [k for k in self.site.list("rebids/region/")]
        self.assertEqual(sorted(keys), ["rebids/region/nsw/2015-06-10.json", "rebids/region/nsw/2015-06-11.json", "rebids/region/qld/2015-06-10.json", "rebids/region/sa/2015-06-10.json", "rebids/region/sa/2024-09-05.json"])
        said = json.loads(self.said)
        self.assertEqual((said["months"], said["days"], said["files"], said["offers"], said["rebids"], said["short_months"]), (2, 3, 5, 9, 4, ["2015-06", "2024-09"]))
        self.assertIn("GHOST", self.log)
        self.assertNotIn("tube", self.log, "none of a company's words")
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "store", "parquet", "BIDREVISIONS")), "each month's file is deleted after it")

    def test_the_morning_s_days_are_left_alone(self):
        b = r2.LocalBucket(os.path.join(self.tmp.name, "site2"))
        for k in ("rebids/unit/batt1/2015-06-11.json", "rebids/region/nsw/2015-06-11.json"):
            b.put_bytes(k, b"mine")
        ctx = self.context(["2015-06..2024-09"])
        ctx.site = more.Site(b, past.PREFIX)
        quiet(past.run, ctx)
        self.assertEqual(b.get_bytes("rebids/region/nsw/2015-06-11.json"), b"mine")
        self.assertEqual(sorted(k[-15:-5] for k in b.list("rebids/region/")), [DAY, DAY, DAY, "2015-06-11"], "and no day after the first of them")

    def test_look_and_try(self):
        _, log = quiet(past.run, self.context(["look", "2015-06"]))
        d = json.loads(log.splitlines()[1])
        self.assertEqual((d["rows"], d["energy_rows"], d["kinds"], d["categories"], d["times_with_part_seconds"]), (9, 8, {"DAILY": 5, "REBID": 3}, {"None": 5, "P": 2, "A": 1}, 1))
        self.assertNotIn("tube", log)
        before = self.site.list("")
        said, log = quiet(past.run, self.context(["try", "2015-06"]))
        c = json.loads(log.splitlines()[0])["check"]
        # The final bids above name the second offer from 4:30 pm; it was lodged at 4:02 pm, in time for the 5 minutes from 4:05 pm.
        self.assertEqual((c["intervals"], c["same"], c["apart"], c["band_prices_same_pct"], c["units_not_here"]), (576, 571, {"COAL1 GEN": 5}, 100.0, []))
        self.assertEqual(self.site.list(""), before, "try writes nothing")

    def test_the_words(self):
        self.assertEqual(past.months_in(["2009-11..2010-02,2015-06"]), ["2009-11", "2009-12", "2010-01", "2010-02", "2015-06"])
        for bad in (["2015"], ["2015-06..2015-01"], ["2015-13"]):
            with self.assertRaises(SystemExit):
                past.months_in(bad)
        with self.assertRaises(SystemExit):
            past.run(self.context([]))


if __name__ == "__main__":
    unittest.main()
