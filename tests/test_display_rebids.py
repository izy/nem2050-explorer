"""AEMO's daily file of rebids, as the data site's collectors keep it (scripts/display/rebids.py)."""
from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from aemo import r2  # noqa: E402
from display import build, rebids  # noqa: E402

CSV = "\r\n".join([
    "C,NEMP.WORLD,NEXT_DAY_OFFER,AEMO,PUBLIC",
    "I,BIDS,BIDDAYOFFER,1,DUID,BIDTYPE,SETTLEMENTDATE,OFFERDATE,VERSIONNO,REBIDEXPLANATION,PRICEBAND1,MR_FACTOR",
    'D,BIDS,BIDDAYOFFER,1,A1,ENERGY,"2026/12/22 00:00:00","2026/12/21 11:00:00",1,"said, so",-1000,',
    'D,BIDS,BIDDAYOFFER,1,A1,ENERGY,"2026/12/22 00:00:00","2026/12/22 14:05:10",2,"0405P change",-1000,',
    "I,BIDS,BIDOFFERPERIOD,1,DUID,BIDTYPE,TRADINGDATE,OFFERDATETIME,PERIODID,MAXAVAIL",
    'D,BIDS,BIDOFFERPERIOD,1,A1,ENERGY,"2026/12/22 00:00:00","2026/12/22 14:05:10",121,50',
    'D,BIDS,BIDOFFERPERIOD,1,A1,ENERGY,"2026/12/22 00:00:00","2026/12/22 14:05:10",122,50',
    "C,END OF REPORT,9"]) + "\r\n"


class Look(unittest.TestCase):
    def test_what_a_file_holds(self):
        with tempfile.TemporaryDirectory() as t:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("X.CSV", CSV)
            site = r2.LocalBucket(os.path.join(t, "site"))
            site.put_bytes("_collect/rebids/2026-12-23.zip", buf.getvalue())
            r = rebids.look(site, "2026-12-23", os.path.join(t, "work"))
        a, b = r["tables"]
        self.assertEqual((a["subtype"], a["rows"], a["offers"], a["trading_days"], a["blank"]), ("BIDDAYOFFER", 2, 2, {"2026/12/22": 2}, ["MR_FACTOR"]))
        self.assertEqual((b["subtype"], b["rows"], b["offers"], b["distinct_periodid"]), ("BIDOFFERPERIOD", 2, 1, 2))
        self.assertEqual(r["offers_in_both"], {"BIDS,BIDDAYOFFER and BIDS,BIDOFFERPERIOD": 1}, "one of the two offers changed something by the interval")
        self.assertNotIn("said", str(r), "none of a company's words")


BANDS = ",".join(f"BANDAVAIL{k}" for k in range(1, 11))
DAY_I = ("I,BIDS,BIDDAYOFFER,1,DUID,BIDTYPE,SETTLEMENTDATE,OFFERDATE,VERSIONNO,PARTICIPANTID,DAILYENERGYCONSTRAINT,REBIDEXPLANATION," + ",".join(f"PRICEBAND{k}" for k in range(1, 11))
         + ",MINIMUMLOAD,T1,T2,T3,T4,NORMALSTATUS,LASTCHANGED,ENTRYTYPE,REBID_EVENT_TIME,REBID_AWARE_TIME,REBID_DECISION_TIME,REBID_CATEGORY,REFERENCE_ID,DIRECTION")
PER_I = ("I,BIDS,BIDOFFERPERIOD_SPARSE,2,DUID,BIDTYPE,TRADINGDATE,OFFERDATETIME,PERIODID,PERIODIDTO,MAXAVAIL,FIXEDLOAD,RAMPUPRATE,RAMPDOWNRATE,ENABLEMENTMIN,ENABLEMENTMAX,LOWBREAKPOINT,"
         f"HIGHBREAKPOINT,{BANDS},PASAAVAILABILITY,DIRECTION,ENERGYLIMIT,RECALL_PERIOD")
PRICES = [-1000, 0, 50, 100, 150, 200, 300, 500, 1000, 20300]


def offer(duid, at, kind, runs, dr="GEN", reason="", cat="", prices=PRICES, ramp=5, minimum=0, decision=""):
    """The day row and the availability rows of one offer: runs [(first, last, availability, {band: MW})]."""
    reason = reason.replace('"', '""')
    d = f'D,BIDS,BIDDAYOFFER,1,{duid},ENERGY,"2026/12/22 00:00:00","{at}",1,CO,0,"{reason}",{",".join(map(str, prices))},{minimum},0,0,0,0,,"{at}",{kind},,,{decision},{cat},r1,{dr}'
    p = [f'D,BIDS,BIDOFFERPERIOD_SPARSE,2,{duid},ENERGY,"2026/12/22 00:00:00","{at}",{a},{z},{mx},,{ramp},5,,,,,{",".join(str(b.get(k, 0)) for k in range(1, 11))},100,{dr},,' for a, z, mx, b in runs]
    return d, p


class Build(unittest.TestCase):
    """A coal unit with a daily offer and three rebids, and a battery that offers both ways."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.site = r2.LocalBucket(os.path.join(cls.tmp.name, "site"))
        full = [(1, 288, 600, {1: 200, 5: 400})]
        got = [offer("COAL1", "2026/12/21 11:00:00", "DAILY", full),
               offer("COAL1", "2026/12/22 16:02:14", "REBID", [(1, 150, 600, {1: 200, 5: 400}), (151, 174, 600, {1: 200, 10: 400}), (175, 288, 600, {1: 200, 5: 400})], reason='1600 A forecast, "SA" price', cat="A", decision="16:01"),
               # Lodged at 6:31 pm: what it says of the intervals already under way doesn't count, and its ramp rate changes too.
               offer("COAL1", "2026/12/22 18:31:00", "REBID", [(1, 180, 0, {}), (181, 288, 550, {1: 200, 5: 350})], reason="1825 P tube leak", cat="P", ramp=3),
               offer("COAL1", "2026/12/23 03:58:14", "REBID", [(1, 288, 0, {})], reason="too late", cat="P", ramp=3),
               offer("BATT1", "2026/12/21 11:30:00", "DAILY", [(1, 288, 100, {1: 100})]), offer("BATT1", "2026/12/21 11:30:00", "DAILY", [(1, 288, 100, {10: 100})], "LOAD"),
               offer("BATT1", "2026/12/22 05:00:00", "REBID", [(1, 288, 100, {1: 100})], reason="0459 A price", cat="A"), offer("BATT1", "2026/12/22 05:00:00", "REBID", [(1, 20, 100, {10: 100}), (21, 288, 80, {10: 80})], "LOAD", reason="0459 A price", cat="A"),
               offer("GHOST", "2026/12/22 05:00:00", "DAILY", full)]
        text = "\r\n".join(["C,X", DAY_I, *(d for d, _ in got), PER_I, *(x for _, p in got for x in p), "C,END"]) + "\r\n"
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("X.CSV", text)
        put = lambda k, d: cls.site.put_bytes(k, d if isinstance(d, bytes) else json.dumps(d).encode())  # noqa: E731
        put("_collect/rebids/2026-12-23.zip", buf.getvalue())
        put("bids/units.json", {"units": {"coal1": {"duid": "COAL1", "region": "NSW1", "station": "Coal", "fuel": "coal", "type": "GENERATOR", "company": "Coal Co"},
                                          "batt1": {"duid": "BATT1", "region": "SA1", "station": "Batt", "fuel": "battery", "type": "BIDIRECTIONAL", "company": "Batt Co"}}})
        # AEMO's own final bids for the month, as the bid build has them: the 22nd's trading day runs to 4 am on the 23rd.
        d = 21 * 288
        g = lambda *r: [d + 48 + r[0] - 1, *r[1:]]  # noqa: E731 - interval 1 of the trading day
        band = lambda **b: [b.get(f"b{k}", 0) for k in range(1, 11)]  # noqa: E731
        put("bids/unit/coal1/2026-12.json", {"first_day": "2026-12-01", "days": 31, "bids": {"GEN": {"runs": [[0, None, *[None] * 10], g(1, 600, *band(b1=200, b5=400)), g(151, 600, *band(b1=200, b10=400)), g(175, 600, *band(b1=200, b5=400)), g(181, 550, *band(b1=200, b5=350)), g(289, None, *[None] * 10)]}}})
        put("bids/unit/batt1/2026-12.json", {"first_day": "2026-12-01", "days": 31, "bids": {"GEN": {"runs": [[0, 100, *band(b1=100)]]}, "LOAD": {"runs": [[0, 100, *band(b10=100)], g(21, 80, *band(b10=80)), g(201, 99, *band(b10=99)), g(211, 80, *band(b10=80))]}}})
        cls.rec = rebids.run(cls.site, os.path.join(cls.tmp.name, "work"))
        cls.coal = json.loads(cls.site.get_bytes("rebids/unit/coal1/2026-12-22.json"))
        cls.batt = json.loads(cls.site.get_bytes("rebids/unit/batt1/2026-12-22.json"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_a_unit_s_offers_in_the_order_lodged(self):
        a, b, c, d = self.coal["offers"]
        self.assertEqual((a["at"], a["kind"], a["GEN"]), ("2026-12-21T11:00:00", "DAILY", {"prices": 0, "changed": [[1, 288, 600, 200, 0, 0, 0, 400]]}), "the day's first offer in full, empty bands at the end left off")
        self.assertEqual((b["at"], b["reason"], b["category"], b["decision"], b["GEN"]["changed"]), ("2026-12-22T16:02:14", '1600 A forecast, "SA" price', "A", "16:01", [[151, 174, 600, 200, 0, 0, 0, 0, 0, 0, 0, 0, 400]]), "only what changed, in the company's words")
        self.assertEqual((c["GEN"]["changed"], c["also_changed"]), ([[176, 180, 0], [181, 288, 550, 200, 0, 0, 0, 350]], ["ramp up rate"]), "from the first interval that starts after it was lodged, 6:35 pm")
        self.assertEqual(d["GEN"]["changed"], [], "lodged after the last interval began")
        self.assertEqual((self.coal["prices"], self.coal["first_interval_end"]), ({"GEN": [PRICES]}, "2026-12-22T04:05"))

    def test_both_directions_of_one_rebid_together(self):
        self.assertEqual(len(self.batt["offers"]), 2)
        self.assertEqual((self.batt["offers"][1]["GEN"]["changed"], self.batt["offers"][1]["LOAD"]["changed"]), ([], [[21, 288, 80, 0, 0, 0, 0, 0, 0, 0, 0, 0, 80]]))

    def test_a_region_s_offers(self):
        r = json.loads(self.site.get_bytes("rebids/region/nsw/2026-12-22.json"))
        self.assertEqual(r["offers"][1], ["2026-12-22T16:02:14", "COAL1", "REBID", "A", 0, [["GEN", 24, 151, 174, 0]]])
        self.assertEqual(r["offers"][2][5:], [[["GEN", 113, 176, 288, -600]], ["ramp up rate"]])
        self.assertEqual((r["reasons"][1], r["units"]["COAL1"]["prices"]), ("1825 P tube leak", {"GEN": PRICES}))
        self.assertEqual(json.loads(self.site.get_bytes("rebids/index.json"))["trading_days"], ["2026-12-22"])

    def test_against_aemo_s_final_bids(self):
        c = self.rec[0]["check"]
        self.assertEqual((c["intervals"], c["same"], c["apart"]), (864, 849, {"BATT1 LOAD": 10, "COAL1 GEN": 5}), "the battery's ten differ on purpose, and five the unit's record above doesn't have")
        self.assertEqual((self.rec[0]["no_region"], self.rec[0]["offers"], self.rec[0]["rebids"]), (["GHOST"], 6, 4))

    def test_names_and_nothing_built_twice(self):
        for k in self.site.list("rebids/"):
            self.assertRegex(k, build.SITE_KEYS)
        self.assertEqual(rebids.run(self.site, os.path.join(self.tmp.name, "again")), [])


if __name__ == "__main__":
    unittest.main()
