"""price_spike_detail (nemdata/src/more/spike_detail.js): what else AEMO recorded around a region's high prices. Run under Node on a
made-up bucket, at 10:07 am on 24 December 2026 (NEM time)."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

JS = r"""
import { serveMcp } from "@/mcp.js";
import { spellsOf } from "@/more/spike_detail.js";
const now = Date.parse("2026-12-24T00:07:00Z"), all = (v) => new Array(288).fill(v), at = (hhmm) => { const [h, m] = hhmm.split(":").map(Number); return (h * 60 + m) / 5 - 1; };
const FUELS = ["coal", "gas", "hydro", "wind", "solar", "battery", "other"];
const day = (high = {}, more = {}) => { const price = all(50); for (const [t, v] of Object.entries(high)) price[at(t)] = v;
  return { region: "SA1", date: "x", price, demand: price.map((_, i) => 1000 + i), net_imports: all(100), output: Object.fromEntries(FUELS.map((f, n) => [f, all(n * 10)])), charging: all(-5), rooftop_solar: { mw: new Array(48).fill(7) }, notes: [], ...more }; };
// 20 November: 23:50 high the day before; 00:20; 17:00 to 17:20 with a gap of a normal price, then 18:15 (within the hour), then 23:55.
const D = "2026-11-20", peakDay = day({ "00:20": 400, "17:00": 500, "17:05": 9000.5, "17:15": 9000.5, "18:15": 310, "23:55": 301 });
peakDay.output.wind[at("16:00")] = 200; peakDay.output.wind[at("17:05")] = 90.5; peakDay.output.gas[at("16:00")] = null;
const link = (from, to, a) => ({ from, to, flow: all(a[0]), export_limit: all(a[1]), import_limit: all(a[2]), price_from: all(11), price_to: all(22) });
const rows = (k, v) => { const x = Array.from({ length: 288 }, () => []); x[at(k)] = v; return x; };
const many = Object.fromEntries(Array.from({ length: 11 }, (_, h) => [`${String(2 * h + 1).padStart(2, "0")}:00`, 400 + h]));
const objects = {
  "version.json": { version: "1" }, "status.json": { latest_day: "2026-12-23" },
  "index.json": { regions: {}, prices: {}, links: { "v-sa": { from: "VIC1", to: "SA1", first: "2009-07-01", last: "2026-12-23" }, "nsw1-sa1": { from: "NSW1", to: "SA1", first: "2026-12-01", last: "2026-12-23" }, "vic1-nsw1": { from: "VIC1", to: "NSW1", first: "2009-07-01", last: "2026-12-23" } } },
  "day/sa/2026-11-19.json": day({ "23:50": 999 }), [`day/sa/${D}.json`]: peakDay, "day/sa/2026-11-21.json": day({ "00:30": 350 }), "day/vic/2026-11-20.json": day({ "17:05": 700 }), "day/sa/2026-10-05.json": day(many), "day/sa/2026-10-06.json": day(),
  "summary/spikes/sa/2026.json": { dates: ["2026-10-05", D], highest: [410, 9000.5] }, "summary/sa/2026.json": { dates: [D, "2026-12-02"], price_high: [9000.5, 150] }, "day/sa/2026-12-02.json": day({ "10:00": 150 }),
  "live/day/sa/2026-12-24.json": { ...day({ "09:00": 250 }), price: day({ "09:00": 250 }).price.map((v, i) => (i < 120 ? v : null)), demand: all(null).fill(900, 0, 120), net_imports: all(null).fill(0, 0, 120), output: { coal: all(null).fill(1, 0, 120) }, charging: all(null) },
  [`link/v-sa/${D}.json`]: link("VIC1", "SA1", [600, 600.5, -200]), [`link/vic1-nsw1/${D}.json`]: link("VIC1", "NSW1", [-300, 500, -100]),
  [`constraints/${D}.json`]: { constraints: [["V::S_ONE", "Heywood limit", "Transient stability", "Trip of a line"], ["NEW", null, null, null]], intervals: rows("17:05", [[0, -500.5, 600], [1, 20, 5, 8, 3], ...Array.from({ length: 12 }, () => [1, 1, 1])]) },
  "setters/index.json": { months: ["2026-11"], newest: "2026-11" },
  "setters/units/sa/2026-11.json": { units: { TORRB1: ["Torrens Island", "AGL", "gas"] }, days: { [D]: rows("17:05", [["TORRB1", 9000.5, "gen"]]).map((x, i) => (i === at("00:20") ? "adjusted" : i === at("23:55") ? null : x)) } },
};
// Rebids of 20 November's trading day: [lodged, unit, kind, category, reason, [[direction, intervals, first, last, MW]]]; 17:05 is its 157th interval.
const units = Object.fromEntries(["A1", "B1", "C1", "D1", "E1", "F1", "G1"].map((u) => [u, { station: `Station ${u}`, company: `Company ${u}`, fuel: "gas", type: "GENERATOR", prices: {} }]));
const bids = (offers) => ({ region: "SA1", trading_day: "x", units, reasons: ["Plant trip", "Price forecast"], offers, words: "w", built_at: "b" });
objects[`rebids/region/sa/${D}.json`] = bids([
  ["2026-11-20T14:54:59", "A1", "REBID", "P", 0, [["GEN", 200, 1, 288, -500]]],     // two hours before is 14:55: too early
  ["2026-11-20T14:55:00", "A1", "REBID", "P", 0, [["GEN", 10, 150, 160, -100]]], ["2026-11-20T15:00:00", "A1", "REBID", "P", 1, [["GEN", 20, 150, 170, -40]]],
  ["2026-11-20T15:10:00", "B1", "DAILY", null, null, [["GEN", 288, 1, 288, 900]]],
  ["2026-11-20T15:20:00", "C1", "REBID", "F", 1, [["GEN", 0, null, null, null]]], ["2026-11-20T15:30:00", "C1", "REBID", null, null, [["GEN", 5, 200, 204, -300]]],   // nothing; later in the evening
  ...["B1", "D1", "E1", "F1", "G1"].map((u, i) => [`2026-11-20T16:0${i}:00`, u, "REBID", "A", 1, [["GEN", i + 1, 157, 157 + i, i === 0 ? 250 : 0]]]),
  ["2026-11-20T16:59:59", "B1", "REBID", "A", 1, [["GEN", 1, 157, 157, 10]]], ["2026-11-20T17:00:00", "B1", "REBID", "A", 1, [["GEN", 100, 157, 256, 800]]]]);   // 17:00: the highest interval has begun
objects["rebids/region/sa/2026-11-19.json"] = bids([["2026-11-19T22:15:00", "A1", "REBID", "P", 0, [["GEN", 60, 200, 288, 70]]], ["2026-11-20T00:14:59", "B1", "REBID", "P", 0, [["GEN", 1, 244, 244, -5]]], ["2026-11-20T00:15:00", "B1", "REBID", "P", 0, [["GEN", 1, 245, 245, -5]]]]);
// The last month's limits come from the collectors' files until the day's own file is built.
objects["day/sa/2026-12-23.json"] = day({ "10:00": 320 }); objects["_collect/limits/2026-12-23/09.json"] = { updated_at: "u", slots: { [at("10:00")]: [["SMALL", 2, 1, 1, 0], ["BIG", -40, 7, 7, 0]] } };
const env = { SITE: { async get(k) { return k in objects ? { text: async () => JSON.stringify(objects[k]), body: JSON.stringify(objects[k]) } : null; }, async head(k) { return k in objects ? {} : null; } } };
let id = 0;
const call = async (args) => { const c = (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name: "price_spike_detail", arguments: args } }) }), env, now, {}, null)).json()).result; return c.structuredContent || JSON.parse(c.content[0].text); };
const out = { runs: spellsOf([1, 9, null, 9, ...new Array(12).fill(1), 9], 5), near: spellsOf([9, ...new Array(11).fill(1), 9], 5) };
out.newest = await call({ region: "South Australia" }); out.low = await call({ region: "sa", level: 200 }); out.lower = (await call({ region: "sa", level: 100, date: "2026-12-02" })).answer.spells.length;
out.evening = await call({ region: "sa", date: D, start: "17:00", end: "17:05", detail: "summary" }); out.none = await call({ region: "sa", date: D, start: "03:00", end: "04:00" });
out.vic = await call({ region: "vic", date: D, detail: "summary" });
out.p1 = await call({ region: "sa", date: "2026-10-05" }); out.last = await call({ region: "sa", date: "2026-10-05", page: out.p1.answer.pages }); out.dec = await call({ region: "sa", date: "2026-12-23", detail: "summary" });
out.err = [];
for (const a of [{}, { region: "wa" }, { region: "sa", date: "2010-10-31" }, { region: "sa", date: "2026-12-25" }, { region: "sa", date: "2026-10-07" }, { region: "sa", level: 99 }, { region: "sa", level: "300" }, { region: "sa", start: "18:00", end: "17:00" }, { region: "sa", start: "6pm" }, { region: "sa", date: "today" }, { region: "tas" }, { region: "sa", date: D, page: 2 }]) out.err.push((await call(a)).error);
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class SpikeDetail(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def test_spells(self):
        self.assertEqual((self.r["runs"], self.r["near"]), ([[1, 3], [16, 16]], [[0, 12]]), "high prices less than an hour apart are one spell")
        a = self.r["newest"]["answer"]
        self.assertEqual((a["date"], a["level"], a["day"]), ("2026-11-20", 300, {"highest": 9000.5, "highest_at": "17:05", "intervals_above": 6, "spells": 3}), "the newest day above the level")
        self.assertEqual([(s["first_interval_ending"], s["last_interval_ending"], s["intervals_above"], s["highest"], s["highest_at"]) for s in a["spells"]],
                         [("00:20", "00:20", 1, 400, "00:20"), ("17:00", "18:15", 4, 9000.5, "17:05"), ("23:55", "23:55", 1, 301, "23:55")])
        self.assertEqual([(s.get("also_above_before_midnight"), s.get("also_above_after_midnight")) for s in a["spells"]], [(True, None), (None, None), (None, True)])

    def test_before_the_highest_and_after(self):
        first, evening, last = self.r["newest"]["answer"]["spells"]
        self.assertEqual((first["an_hour_before"]["interval_ending"], last["an_hour_after"]["interval_ending"]), ("2026-11-19 23:20", "2026-11-21 00:55"), "the day before and the day after are read where needed")
        self.assertEqual((evening["an_hour_before"]["interval_ending"], evening["an_hour_after"]["interval_ending"]), ("16:00", "19:15"))
        c = evening["change_to_the_highest"]
        self.assertEqual((c["price"], c["demand"], c["wind"], c["gas"], c["rooftop"]), (8950.5, 13, -109.5, None, 0), "a figure AEMO's records lack makes no change")
        rows = evening["intervals"]
        self.assertEqual((len(rows), rows[0][0], rows[-1][0], rows[13][:4], len(rows[0])), (40, "16:00", "19:15", ["17:05", 9000.5, 1204, 100], len(self.r["newest"]["answer"]["columns"])))
        self.assertNotIn("intervals", self.r["evening"]["answer"]["spells"][0])
        today = self.r["low"]["answer"]
        self.assertEqual((today["date"], today["live_so_far"], today["spells"][0]["an_hour_after"]["interval_ending"]), ("2026-12-24", "to 10:00, as AEMO first publishes it", "10:00"))
        self.assertEqual(len(today["spells"][0]["intervals"]), 25)

    def test_links_limits_and_setters(self):
        s = self.r["evening"]["answer"]["spells"][0]
        self.assertEqual(s["links"], [{"interconnector": "v-sa", "name": "Heywood", "neighbour": "Victoria", "mw_in": 600, "most_in": 600.5, "most_out": 200, "at_limit": "most_in", "neighbour_price": 11}], "a link not yet built isn't there")
        self.assertEqual([(x["interconnector"], x["mw_in"], x["most_in"], x["most_out"], x["at_limit"], x["neighbour_price"]) for x in self.r["vic"]["answer"]["spells"][0]["links"]],
                         [("v-sa", -600, 200, 600.5, "most_out", 22), ("vic1-nsw1", 300, 100, 500, "most_in", 22)], "the same link from its other end")
        self.assertEqual((len(s["limits"]), s["limits"][0]["description"], s["limits"][0]["dispatched"], s["limits"][0]["violated_by"], s["limits"][1]["violated_by"]), (8, "Heywood limit", None, 0, 3))
        self.assertEqual(s["price_set_by"], [{"unit": "TORRB1", "station": "Torrens Island", "company": "AGL", "fuel": "gas", "offer_price": 9000.5, "side": "gen"}])
        self.assertEqual([x["price_set_by"] for x in self.r["newest"]["answer"]["spells"]][::2], ["adjusted", None])
        dec = self.r["dec"]["answer"]
        self.assertEqual([x["constraint"] for x in dec["spells"][0]["limits"]], ["BIG", "SMALL"], "the collectors' limits until the day's file is built")
        self.assertTrue(any("2026-12 isn't published yet" in n for n in dec["notes"]))
        self.assertTrue(any("Rebids aren't on hand for the trading day of 2026-12-23" in n and "7 am" in n for n in dec["notes"]))

    def test_rebids(self):
        r = self.r["evening"]["answer"]["spells"][0]["rebids_before"]
        self.assertEqual((r["lodged_from"], r["lodged_before"], r["rebids"], r["units"], r["by_category"], r["rebids_covering_the_highest"]), ("14:55", "17:00", 10, 7, {"P": 2, "F": 1, "none given": 1, "A": 6}, 8))
        self.assertEqual([(x["unit"], x["rebids"], x["reason"]) for x in r["largest"]], [("B1", 2, "Price forecast"), ("A1", 2, "Plant trip"), ("G1", 1, "Price forecast"), ("F1", 1, "Price forecast"), ("E1", 1, "Price forecast")], "a unit once, by its largest change")
        self.assertEqual((r["largest"][1]["changed"], r["largest"][1]["company"]), ({"GEN": [10, "16:30", "17:20", -100]}, "Company A1"))
        early = self.r["newest"]["answer"]["spells"][0]["rebids_before"]
        self.assertEqual((early["lodged_from"], early["lodged_before"], early["rebids"], [x["unit"] for x in early["largest"]]), ("2026-11-19 22:15", "00:15", 2, ["A1", "B1"]), "before 4 am: the trading day before")

    def test_pages_and_words(self):
        a, z = self.r["p1"]["answer"], self.r["last"]["answer"]
        self.assertEqual((a["spells_found"], a["page"], a["next_page"], z["page"], z["next_page"]), (11, 1, 2, a["pages"], None))
        self.assertEqual((a["spells"][0]["first_interval_ending"], z["spells"][-1]["first_interval_ending"], len(a["spells"]) + len(z["spells"])), ("01:00", "21:00", 11))
        n = self.r["none"]["answer"]
        self.assertEqual((n["spells"], n["spells_found"], n["day"]["spells"]), ([], 0, 3))
        self.assertIn("No price above $300/MWh in South Australia on 2026-11-20 from 03:00 to 04:00. The day's highest was $9000.5/MWh", n["notes"][-1])
        self.assertEqual({x["note"] for x in (self.r["newest"], self.r["none"], self.r["p1"])}, {"This shows what else was happening. It doesn't prove what caused the price."})
        self.assertEqual((self.r["newest"]["page"], self.r["lower"]), ("https://nemdata.gencost2050.au/#sa/2026-11-20", 1))
        for k in ("mw_in", "most_in", "at_limit", "marginal_value", "offer_price", "rebids_covering_the_highest", "change_to_the_highest"):
            self.assertIn(k, self.r["newest"]["definitions"])

    def test_errors_in_plain_words(self):
        e = self.r["err"]
        for got, want in zip(e, ("Missing region", 'Unknown region "wa"', "Days run from 2010-11-01", "hasn't happened yet", "No figures for South Australia on 2026-10-07", "Give a level of $100/MWh or more", "level must be a number", "end must be later",
                                 "Give start and end as HH:MM", "Give the date as YYYY-MM-DD", "No price above $300/MWh in Tasmania this year or last", "There is 1 page"), strict=True):
            self.assertIn(want, got)


if __name__ == "__main__":
    unittest.main()
