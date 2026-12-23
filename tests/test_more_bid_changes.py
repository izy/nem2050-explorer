"""bid_changes (nemdata/src/more/bid_changes.js): what changed in the bids between two days. Run under Node on a made-up bucket whose
averages can be worked out by hand, at 10 am on 23 December 2026 (NEM time)."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

JS = r"""
import { serveMcp } from "@/mcp.js";
const now = Date.parse("2026-12-23T00:00:00Z"), A = "2026-12-21", B = "2026-12-22", Z = "2026-12-20";
const P = [-1000, 0, 40, 80, 150, 500, 900, 2000, 10000, 20000], P2 = [-1000, 0, 60, 80, 150, 500, 900, 2000, 10000, 20000];
const bands = (avail, o) => [avail, ...Array.from({ length: 10 }, (_, k) => o[k + 1] || 0)];
const unit = (u, company, fuel, bids, more = {}) => ({ unit: u, station: `${u} station`, company, fuel, fuel_detail: null, kind: "GENERATOR", bids, target: new Array(288).fill(0), ...more });
const day = (date, units) => ({ region: "VIC1", date, price: new Array(288).fill(50), units, built_at: "x" });
const same = (d, p = P) => ({ [d === A ? Z : A]: p, [d]: p });
const wind = (d) => unit("WIND1", "Breezy Pty Ltd", "wind", { GEN: { prices: same(d), runs: [[0, ...bands(90, { 1: 100 })]] } });
const objects = {
  "status.json": { latest_day: B }, "version.json": { version: "1" },
  "bids/units.json": { latest_day: B, units: Object.fromEntries([["COAL1", "coal", "AGL One Pty Ltd"], ["COAL2", "coal", "AGL Two Pty Ltd"], ["WIND1", "wind", "Breezy Pty Ltd"], ["BATT1", "battery", "Big Battery Co"], ["GONE1", "gas", "Old Gas"]]
    .map(([u, fuel, company]) => [u.toLowerCase(), { duid: u, station: `${u} station`, region: "VIC1", fuel, type: "GENERATOR", company, first: "2009-07", last: "2026-12", missing: [] }])) },
  // COAL1: 400 MW below $0 and 100 at $80 on the first day; from noon on the second, 200 of the 400 goes to $20,000.
  [`bids/stack/vic/${A}.json`]: day(A, [unit("COAL1", "AGL One Pty Ltd", "coal", { GEN: { prices: same(A), runs: [[0, ...bands(500, { 1: 400, 4: 100 })]] } }),
    unit("COAL2", "AGL Two Pty Ltd", "coal", { GEN: { prices: same(A), runs: [[0, ...bands(300, { 3: 300 })]] } }), wind(A),
    unit("BATT1", "Big Battery Co", "battery", { GEN: { prices: same(A), runs: [[0, ...bands(50, { 5: 50 })]] }, LOAD: { prices: same(A), runs: [[0, ...bands(60, { 2: 40, 4: 60 })]] } })]),
  // COAL2's third band goes from $40 to $60 at 4 am; BATT1 bids to charge only until noon; NEW1 has no bids the day before.
  [`bids/stack/vic/${B}.json`]: day(B, [unit("COAL1", "AGL One Pty Ltd", "coal", { GEN: { prices: same(B), runs: [[0, ...bands(500, { 1: 400, 4: 100 })], [144, ...bands(500, { 1: 200, 4: 100, 10: 200 })]] } }),
    unit("COAL2", "AGL Two Pty Ltd", "coal", { GEN: { prices: { [A]: P, [B]: P2 }, runs: [[0, ...bands(300, { 3: 300 })]] } }), wind(B),
    unit("BATT1", "Big Battery Co", "battery", { GEN: { prices: same(B), runs: [[0, ...bands(50, { 5: 50 })]] }, LOAD: { prices: same(B), runs: [[0, ...bands(60, { 2: 40, 4: 60 })], [144, null]] } }),
    unit("NEW1", "New Co", "gas", { GEN: { prices: same(B), runs: [[0, ...bands(0, { 10: 80 })]] } }, { fuel_detail: "odd" })]),
  // A day whose record stops at noon, and one with nothing.
  "bids/stack/vic/2026-12-10.json": day("2026-12-10", [unit("COAL1", "AGL One Pty Ltd", "coal", { GEN: { prices: { "2026-12-09": P, "2026-12-10": P }, runs: [[0, ...bands(500, { 1: 400 })], [144, null]] } })]),
};
objects["bids/stack/vic/2026-12-20.json"] = day("2026-12-20", Array.from({ length: 700 }, (_, i) => unit(`U${1000 + i}`, "Many Units Pty Ltd", "solar", { GEN: { prices: { "2026-12-19": P, "2026-12-20": P }, runs: [[0, ...bands(i + 1, { 1: i + 1 })]] } })));
objects["bids/stack/vic/2026-12-19.json"] = day("2026-12-19", [wind("2026-12-19")]);
const env = { SITE: { async get(k) { return k in objects ? { text: async () => JSON.stringify(objects[k]) } : null; }, async head(k) { return k in objects ? {} : null; } } };
let id = 0;
const call = async (name, args) => { const c = (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name, arguments: args } }) }), env, now, {}, null)).json()).result; return { ...(c.structuredContent || JSON.parse(c.content[0].text)), size: c.content[0].text.length }; };
const out = {};
for (const [k, a] of Object.entries({ all: { region: "Victoria" }, units: { region: "vic", detail: "unit" }, agl: { region: "vic", company: "agl" }, one: { unit: "coal1" }, evening: { unit: "COAL1", start: "12:00", end: "24:00" }, early: { unit: "COAL2", end: "04:00" },
  still: { unit: "WIND1" }, fuel: { region: "vic", detail: "fuel" }, gap: { region: "vic", against: "2026-12-10", company: "AGL One" }, many: { region: "vic", date: "2026-12-20", detail: "unit" }, many2: { region: "vic", date: "2026-12-20", detail: "unit", page: 2 } })) out[k] = await call("bid_changes", a);
out.many_last = await call("bid_changes", { region: "vic", date: "2026-12-20", detail: "unit", page: out.many.answer.pages });
out.stack = await call("bid_stack", { region: "vic", date: B, detail: "hourly", group_by: "price_step" });
out.errors = {};
for (const [k, a] of Object.entries({ nothing: {}, region: { region: "wa" }, same: { region: "vic", date: A, against: A }, today: { region: "vic", date: "2026-12-23" }, before: { region: "vic", date: "2009-06-30" }, elsewhere: { unit: "COAL1", region: "qld" },
  unit: { unit: "NOPE" }, gone: { unit: "GONE1" }, company: { region: "vic", company: "zebra" }, short: { region: "vic", company: "a" }, times: { region: "vic", start: "10:00", end: "09:00" }, page: { region: "vic", page: 9 }, afternoon: { region: "vic", against: "2026-12-10", start: "13:00" } })) out.errors[k] = (await call("bid_changes", a)).error;
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class BidChanges(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def rows(self, k, side="offers", by="unit"):
        return {x[by]: x for x in self.r[k]["answer"][side]}

    def test_one_unit_by_hand(self):
        a = self.r["one"]["answer"]
        x = a["offers"][0]
        self.assertEqual((a["date"], a["against"], a["region"], a["detail"], a["compared_with"]), ("2026-12-22", "2026-12-21", "Victoria", "unit", "the day before (the default)"))
        self.assertEqual(x["steps"], [["below $0", 400, 300, -100, 400, 300, -100], ["$50 to $100", 100, 100, 0, 100, 100, 0], ["$5,000 and above", 0, 100, 100, 0, 100, 100]], "200 MW for half the day")
        self.assertEqual((x["total"], x["mw_moved"]), (["all prices", 500, 500, 0, 500, 500, 0], 100), "a shift counts once")
        self.assertEqual(self.r["evening"]["answer"]["offers"][0]["steps"][0], ["below $0", 400, 200, -200, 400, 200, -200], "over the time asked for only")

    def test_band_prices(self):
        x = self.rows("units")["COAL2"]
        self.assertEqual(x["band_price_changes"], [{"part": "after 04:00", "bands": [[3, 40, 60]]}])
        self.assertEqual(x["steps"], [["$0 to $50", 300, 50, -250, 300, 50, -250], ["$50 to $100", 0, 250, 250, 0, 250, 250]], "the old price holds to 04:00")
        early = self.r["early"]["answer"]["offers"][0]
        self.assertEqual((early["mw_moved"], "band_price_changes" in early), (0, False), "a unit asked for by name is shown though nothing changed")

    def test_offers_and_bids_to_consume_apart(self):
        a = self.r["units"]["answer"]
        self.assertEqual([x["unit"] for x in a["offers"]], ["COAL2", "COAL1", "NEW1"], "largest move first")
        self.assertEqual(a["unchanged"], {"offers": ["BATT1", "WIND1"]})
        b = a["bids_to_consume"][0]
        self.assertEqual((b["unit"], b["steps"], b["intervals_without_a_bid"]), ("BATT1", [["$0 to $50", 40, 20, -20, 0, 0, 0], ["$50 to $100", 60, 30, -30, 60, 30, -30]], {"against": 0, "on_date": 144}), "bids to consume fill dearest first")
        new = self.rows("units")["NEW1"]
        self.assertEqual((new["steps"], new["mw_moved"], new["fuel_detail"], new["intervals_without_a_bid"]), ([["$5,000 and above", 0, 80, 80, 0, 0, 0]], 0, "odd", {"against": 288, "on_date": 0}), "offered, none of it available")
        self.assertEqual(self.r["still"]["answer"]["offers"][0]["total"], ["all prices", 100, 100, 0, 90, 90, 0])

    def test_by_company_and_fuel(self):
        a = self.r["all"]["answer"]
        self.assertEqual([(x["company"], x["units"], x["mw_moved"]) for x in a["offers"]], [("AGL Two Pty Ltd", ["COAL2"], 250), ("AGL One Pty Ltd", ["COAL1"], 100), ("New Co", ["NEW1"], 0)])
        self.assertEqual([x["unit"] for x in self.r["agl"]["answer"]["offers"]], ["COAL2", "COAL1"], "a company's units, one by one")
        coal = self.rows("fuel", by="fuel")["coal"]
        self.assertEqual((coal["units"], coal["mw_moved"], coal["total"][4:]), (["COAL1", "COAL2"], 350, [800, 800, 0]))

    def test_totals_equal_bid_stack(self):
        hours = self.r["stack"]["answer"]["hours"]
        for side in ("offers", "bids_to_consume"):
            want = {}
            for h in hours:
                for step, offered, available, *_ in h[side]:
                    o, v = want.get(step, (0, 0))
                    want[step] = (o + offered / 24, v + available / 24)
            got = {r[0]: (r[2], r[5]) for r in self.r["units"]["answer"]["totals"][side]["steps"] if r[2]}
            self.assertEqual(sorted(got), sorted(want))
            for step, (o, v) in want.items():
                self.assertAlmostEqual(got[step][0], o, delta=0.06)
                self.assertAlmostEqual(got[step][1], v, delta=0.06)

    def test_a_gap_is_not_zero(self):
        a = self.r["gap"]["answer"]
        self.assertEqual(a["offers"][0]["steps"][0][:3], ["below $0", 400, 300])
        self.assertIn("144 of the 288", a["notes"][0])
        self.assertIn("no bids", self.r["errors"]["afternoon"])

    def test_pages(self):
        p, q, last = self.r["many"], self.r["many2"], self.r["many_last"]
        self.assertGreater(p["answer"]["pages"], 1)
        self.assertEqual((p["answer"]["next_page"], last["answer"]["next_page"]), (2, None))
        self.assertLess(max(p["size"], q["size"], last["size"]), 70000)
        self.assertEqual((p["answer"]["offers"][0]["unit"], p["answer"]["offers_changed"]), ("U1699", 701))

    def test_words(self):
        e = self.r["errors"]
        self.assertIn("Give a region", e["nothing"])
        self.assertIn("Unknown region", e["region"])
        self.assertIn("two different days", e["same"])
        self.assertIn("isn't complete yet", e["today"])
        self.assertIn("1 July 2009", e["before"])
        self.assertIn("COAL1 is in Victoria, not Queensland", e["elsewhere"])
        self.assertIn("search", e["unit"])
        self.assertIn("GONE1 had no bids", e["gone"])
        self.assertIn("zebra", e["company"])
        self.assertIn("three letters", e["short"])
        self.assertIn("later than start", e["times"])
        self.assertIn("1 page", e["page"])
        for k in ("one", "units", "all"):
            self.assertIn("nothing about why", self.r[k]["words"])
            self.assertTrue({"steps", "total"} <= set(self.r[k]["answer"]["totals"]["offers"]))
            self.assertIn("mw_moved", self.r[k]["definitions"])


if __name__ == "__main__":
    unittest.main()
