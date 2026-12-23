"""AEMO's daily file of rebids, as the data site's collectors keep it (scripts/display/rebids.py)."""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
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
        put("bids/units.json", {"latest_day": "2026-12-22", "units": {"coal1": {"duid": "COAL1", "region": "NSW1", "station": "Coal", "fuel": "coal", "type": "GENERATOR", "company": "Coal Co"},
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

    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_the_ai_connection_s_answers(self):
        """The rebids tool on the files built above."""
        js = r"""
import { serveMcp } from "%s";
import { readFileSync, existsSync } from "node:fs";
const root = process.argv[1], SITE = { async get(k) { const f = `${root}/${k}`; return existsSync(f) ? { text: async () => readFileSync(f, "utf8"), json: async () => JSON.parse(readFileSync(f, "utf8")) } : null; } };
const call = async (args) => { const r = await serveMcp(new Request("https://nemdata.gencost2050.au/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream", "MCP-Protocol-Version": "2025-11-25" },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "rebids", arguments: args } }) }), { SITE }, Date.parse("2026-12-23T00:00:00Z")); return JSON.parse((await r.json()).result.content[0].text); };
const out = {};
for (const [k, a] of Object.entries({ unit: { unit: "coal1" }, batt: { unit: "BATT1", from: "05:00", to: "05:00" }, all: {}, sa: { region: "SA", category: "A" }, company: { company: "coal co", from: "18:00", to: "03:59" }, counts: { detail: "counts" }, none: { unit: "NOPE" }, day: { date: "2026-12-21" }, late: { date: "2026-12-23" }, back: { from: "03:00", to: "16:00" } })) out[k] = await call(a);
process.stdout.write(JSON.stringify(out));
""" % (Path(__file__).resolve().parents[1] / "nemdata/src/mcp.js").as_uri()
        r = subprocess.run(["node", "--input-type=module", "-e", js, os.path.join(self.tmp.name, "site")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        o = json.loads(r.stdout)
        u = o["unit"]["answer"]
        self.assertEqual((u["trading_day"], u["unit"], u["region"], u["found"], u["pages"], u["band_prices"]), ("2026-12-22", "COAL1", "New South Wales", 4, 1, {"GEN": PRICES}))
        self.assertEqual(u["offers"][1], {"lodged": "2026-12-22T16:02:14", "kind": "rebid", "category": "A", "reason": '1600 A forecast, "SA" price', "decision_time": "16:01", "changed": {"GEN": [["16:35", "18:30", 600, [200, 0, 0, 0, 0, 0, 0, 0, 0, 400]]]}})
        self.assertEqual(u["offers"][2]["changed"]["GEN"], [["18:40", "19:00", 0, [0] * 10], ["19:05", "04:00", 550, [200, 0, 0, 0, 350, 0, 0, 0, 0, 0]]], "it starts at 6:35 pm, the first interval after 6:31 pm")
        self.assertEqual((u["offers"][3]["changed"], u["offers"][2]["also_changed"]), ({"GEN": []}, ["ramp up rate"]))
        self.assertIn("before it for the same trading day", o["unit"]["definitions"]["changed"])
        self.assertEqual([x["changed"]["LOAD"] for x in o["batt"]["answer"]["offers"]], [[["05:45", "04:00", 80, [0] * 9 + [80]]]])
        a = o["all"]["answer"]
        self.assertEqual((a["found"], [x[1] for x in a["offers"]]), (6, ["COAL1", "BATT1", "BATT1", "COAL1", "COAL1", "COAL1"]), "every region, in the order lodged")
        self.assertEqual(a["offers"][3], ["2026-12-22T16:02:14", "COAL1", "rebid", "A", '1600 A forecast, "SA" price', {"GEN": [24, "16:35", "18:30", 0]}])
        self.assertEqual(a["units"]["BATT1"]["band_prices"], {"GEN": PRICES, "LOAD": PRICES})
        self.assertEqual((o["sa"]["answer"]["found"], [x[0] for x in o["company"]["answer"]["offers"]]), (1, ["2026-12-22T18:31:00", "2026-12-23T03:58:14"]), "times after midnight are the next morning")
        c = o["counts"]["answer"]
        self.assertEqual((c["offers_in_all"], c["rebids_in_all"], c["units"][0]["unit"], c["units"][0]["by_category"]), (6, 4, "COAL1", {"A": 1, "P": 2}))
        self.assertEqual([k for k in ("none", "day", "late", "back") if "error" not in o[k]], [])
        self.assertIn("The newest is 2026-12-22", o["late"]["error"])

    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_the_light_reader_finds_every_offer(self):
        """nemdata/src/rebidrows.js, which parses only the offers a page needs, against each file read whole; and the files' own pages
        joined up: 400 offers, in the order lodged, none missing and none twice."""
        r = json.loads(self.site.get_bytes("rebids/region/nsw/2026-12-22.json"))
        big = {"nsw": [], "sa": []}
        for i in range(400):
            t = f"2026-12-22T{5 + i // 60:02d}:{i % 60:02d}:00"
            row = [t, f"U{i % 7}", "REBID" if i % 5 else "DAILY", "PAF"[i % 3] if i % 4 else None, i % 3 if i % 6 else None, [["GEN", 3, 1, 9, -2.5]], *([["ramp up rate", "band prices"]] if i % 9 == 0 else [])]
            big["nsw" if i % 3 else "sa"].append(row)
        said = ['1600 A "SA", price],["2026', 'tab\there, "offers":[', "caf\u00e9"]   # words that look like the file's own layout
        root = os.path.join(self.tmp.name, "light")
        site = r2.LocalBucket(root)
        put = lambda k, d: site.put_bytes(k, (json.dumps(d, separators=(",", ":"), ensure_ascii=False) + "\n").encode())  # noqa: E731
        for reg, rows in big.items():
            put(f"rebids/region/{reg}/2026-12-22.json", {**r, "region": reg.upper() + "1", "offers": rows, "reasons": said, "units": {f"U{k}": {"station": f"S{k}", "company": "Odd Co" if k % 2 else "Even Co", "fuel": "gas", "prices": {}} for k in range(7)}})
        put("rebids/region/tas/2026-12-22.json", {**r, "region": "TAS1", "offers": [], "reasons": [], "units": {}})
        put("rebids/index.json", {"trading_days": ["2026-12-22"]})
        js = r"""
import { openRows, offerAt, brief } from "%(rows)s";
import { serveMcp } from "%(mcp)s";
import { readFileSync, existsSync } from "node:fs";
const root = process.argv[1], SITE = { async get(k) { const f = `${root}/${k}`; return existsSync(f) ? { text: async () => readFileSync(f, "utf8") } : null; } }, out = { files: {} };
for (const reg of ["nsw", "sa", "tas"]) {
  const text = readFileSync(`${root}/rebids/region/${reg}/2026-12-22.json`, "utf8"), whole = JSON.parse(text), d = openRows(text);
  out.files[reg] = { same: JSON.stringify(d.starts.map((_, i) => offerAt(d, i))) === JSON.stringify(whole.offers), n: d.starts.length, built: d.built_at === whole.built_at, reasons: JSON.stringify(d.reasons) === JSON.stringify(whole.reasons),
    brief: whole.offers.every((o, i) => { const b = brief(d, i); return b.unit === o[1] && b.kind === o[2] && b.category === o[3]; }) };
}
const ask = async (args) => { const r = await serveMcp(new Request("https://nemdata.gencost2050.au/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream", "MCP-Protocol-Version": "2025-11-25" },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "rebids", arguments: args } }) }), { SITE }, Date.parse("2026-12-23T00:00:00Z")); return JSON.parse((await r.json()).result.content[0].text); };
const all = async (q) => { const got = []; let a; for (let page = 1; page; page = a.next_page) { a = (await ask({ ...q, page })).answer; got.push(...a.offers.map((o) => [o[0], o[1], o[3], o[4]])); } return { found: a.found, pages: a.pages, got }; };
out.all = await all({}); out.odd = await all({ company: "odd", category: "A", from: "06:00", to: "09:59" }); out.beyond = (await ask({ page: 4 })).error;
process.stdout.write(JSON.stringify(out));
""" % {"rows": (Path(__file__).resolve().parents[1] / "nemdata/src/rebidrows.js").as_uri(), "mcp": (Path(__file__).resolve().parents[1] / "nemdata/src/mcp.js").as_uri()}
        run = subprocess.run(["node", "--input-type=module", "-e", js, root], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr[-2000:])
        o = json.loads(run.stdout)
        for reg, n in (("nsw", len(big["nsw"])), ("sa", len(big["sa"])), ("tas", 0)):
            self.assertEqual(o["files"][reg], {"same": True, "n": n, "built": True, "reasons": True, "brief": True}, reg)
        want = sorted(([x[0], x[1], x[3], None if x[4] is None else said[x[4]]] for x in big["nsw"] + big["sa"]), key=lambda x: x[:2])
        self.assertEqual((o["all"]["found"], o["all"]["pages"], o["all"]["got"]), (400, 3, want))
        self.assertEqual(o["odd"]["got"], [x for x in want if int(x[1][1:]) % 2 and x[2] == "A" and "T06:00" <= x[0][10:] < "T10:00"])
        self.assertIn("There are 3 pages", o["beyond"])

    def test_the_daily_check(self):
        from display import audit
        site = r2.LocalBucket(os.path.join(self.tmp.name, "auditsite"))
        self.assertTrue(audit.rebids_check(site, "2026-12-22")["pass"], "none on hand yet")
        site.put_bytes("rebids/index.json", self.site.get_bytes("rebids/index.json"))
        self.assertEqual([audit.rebids_check(site, d)["pass"] for d in ("2026-12-22", "2026-12-23", "2026-12-24")], [True, True, False], "a day behind is as it should be before AEMO's file lands")
        site.put_bytes(rebids.CHECKED, b'{"2026-12-22": 98.2}')
        self.assertFalse(audit.rebids_check(site, "2026-12-22")["pass"])

    def test_names_and_nothing_built_twice(self):
        for k in self.site.list("rebids/"):
            self.assertRegex(k, build.SITE_KEYS)
        self.assertEqual(rebids.run(self.site, os.path.join(self.tmp.name, "again")), [])


if __name__ == "__main__":
    unittest.main()
