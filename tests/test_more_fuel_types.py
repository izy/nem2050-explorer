"""fuel_types (nemdata/src/more/fuel_types.js): black and brown coal, gas by the kind of plant, diesel and kerosene. Run under Node on
a made-up bucket whose sums can be worked out by hand, at 10 am on 23 December 2026 (NEM time)."""
import csv
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

JS = r"""
import { serveMcp } from "@/mcp.js";
import { GAS_TYPE, typeOf } from "@/more/fuel_types.js";
const now = Date.parse("2026-12-23T00:00:00Z"), REG = { nsw: "NSW1", qld: "QLD1", sa: "SA1", tas: "TAS1", vic: "VIC1" };
const flat = (v, n = 288) => new Array(n).fill(v), days = (m, n) => Array.from({ length: n }, (_, i) => `${m}-${String(i + 1).padStart(2, "0")}`);
const list = [["PPCCGT", "sa", "gas"], ["TORRB1", "sa", "gas"], ["TORRA1", "sa", "gas"], ["BARKIPS1", "sa", "gas"], ["QPS1", "sa", "gas"], ["LONSDALE", "sa", "other", "liquid fuel (diesel)"], ["NEWGAS9", "sa", "gas"], ["MSTUART1", "qld", "other", "liquid fuel (kerosene)"], ["DRXS", "sa", "other", "demand response"], ["LYA1", "vic", "coal"]];
const objects = { "status.json": { latest_day: "2026-12-22" }, "version.json": { version: "1" },
  "bids/units.json": { latest_day: "2026-12-22", units: Object.fromEntries(list.map(([u, r, fuel, detail]) => [u.toLowerCase(), { duid: u, station: u, region: REG[r], fuel, fuel_detail: detail || null, type: "GENERATOR", company: "x", first: "2009-07", last: u === "TORRA1" ? "2021-09" : "2026-12", missing: [] }])) } };
// November and the first 22 days of December: the same each day; South Australia's rooftop estimate hasn't come for December.
const dates = [...days("2026-11", 30), ...days("2026-12", 22)], each = (v) => dates.map(() => v);
const MWH = { nsw: { coal: 1000, gas: 100, other: 20 }, qld: { coal: 2000, gas: 0, other: 5 }, sa: { coal: 0, gas: 960, other: 48 }, tas: { coal: 0, gas: 0, other: 0 }, vic: { coal: 3000, gas: 0, other: 0 } };
for (const r of Object.keys(REG)) objects[`summary/${r}/2026.json`] = { region: REG[r], year: 2026, dates, intervals: each(288), output_intervals: each(288).map((n, i) => (r === "sa" && i === 1 ? 280 : n)), demand_mwh: each(1), demand_avg: each(1), demand_max: each(1),
  mwh: { ...Object.fromEntries(Object.entries(MWH[r]).map(([k, v]) => [k, each(v)])), hydro: each(10), wind: each(30), solar: each(0), battery: each(0), charging: each(-5), net_imports: each(0), rooftop: dates.map((d) => (r === "sa" && d > "2026-11-30" ? null : 40)) } };
const mwh = { PPCCGT: 14400, TORRB1: 7200, BARKIPS1: 3600, QPS1: 1800, NEWGAS9: 900, LONSDALE: 720, MSTUART1: 90, DRXS: 5, LYA1: 7 };
const stats = (m, to) => ({ month: m, dispatch_to: to, units: list.filter(([u]) => mwh[u]).map(([u, r, fuel, d]) => ({ duid: u, region: REG[r], fuel, fuel_detail: d || null, energy_mwh: mwh[u] })) });
objects["bids/stats/2026-11.json"] = stats("2026-11", "2026-12-01T00:00"); objects["bids/stats/2026-12.json"] = stats("2026-12", "2026-12-23T04:00");
// November's unit files: a steady target, but for BARKIPS1, which runs on the 2nd only and draws a little on the 1st; the QPS1 file is missing.
const MW = { PPCCGT: 20, TORRB1: 10, LONSDALE: 1, NEWGAS9: 1.25, MSTUART1: 0, LYA1: 9 };
for (const [u, v] of Object.entries(MW)) objects[`bids/unit/${u.toLowerCase()}/2026-11.json`] = { duid: u, first_day: "2026-11-01", days: 30, bids: {}, target: flat(v, 288 * 30) };
objects["bids/unit/barkips1/2026-11.json"] = { duid: "BARKIPS1", first_day: "2026-11-01", days: 30, bids: {}, target: Array.from({ length: 288 * 30 }, (_, i) => (i < 288 ? -1 : i < 576 ? 12 : 0)) };
// 2 November every 5 minutes: PPCCGT's target is its interval's number, and 500 at the end of the day before.
const stack = (date, units) => ({ region: "SA1", date, price: flat(50), units: units.map(([u, fuel, d, target]) => ({ unit: u, station: u, company: "x", fuel, fuel_detail: d, kind: "GENERATOR", bids: {}, target })) });
objects["bids/stack/sa/2026-11-01.json"] = stack("2026-11-01", [["PPCCGT", "gas", null, flat(500)]]);
objects["bids/stack/sa/2026-11-02.json"] = stack("2026-11-02", [["PPCCGT", "gas", null, Array.from({ length: 288 }, (_, i) => i)], ["TORRB1", "gas", null, flat(-2)], ["LONSDALE", "other", null, flat(3)], ["DRXS", "other", "demand response", flat(7)]]);
const day = (r, date, output) => ({ region: REG[r], date, price: flat(50), demand: flat(1), net_imports: flat(0), charging: flat(0), output, rooftop_solar: { mw: Array.from({ length: 48 }, (_, i) => i) }, notes: [] });
const out5 = (coal) => ({ coal: flat(coal), gas: flat(40).map((v, i) => (i === 9 ? null : v)), hydro: flat(1), wind: flat(2), solar: flat(3), battery: flat(4), other: flat(5) });
objects["day/sa/2026-11-02.json"] = day("sa", "2026-11-02", out5(0)); objects["day/vic/2026-11-02.json"] = day("vic", "2026-11-02", out5(600)); objects["day/nsw/2026-11-02.json"] = day("nsw", "2026-11-02", out5(700));
// December's rooftop solar in each day's own file, but one day short of a half hour.
for (let d = 1; d <= 22; d += 1) { const date = `2026-12-${String(d).padStart(2, "0")}`; objects[`day/sa/${date}.json`] = { ...day("sa", date, out5(0)), rooftop_solar: { mw: Array.from({ length: 48 }, (_, i) => (d === 9 && i === 20 ? null : 4)), first_published: true } }; }
let reads = 0;
const env = { SITE: { async get(k) { reads += 1; return k in objects ? { text: async () => JSON.stringify(objects[k]) } : null; }, async head(k) { return k in objects ? {} : null; } } };
let id = 0;
const call = async (name, args) => { reads = 0; const c = (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name, arguments: args } }) }), env, now, {}, null)).json()).result; return { ...(c.structuredContent || JSON.parse(c.content[0].text)), size: c.content[0].text.length, reads }; };
const out = { types: GAS_TYPE, words: [typeOf("X", "other", "liquid fuel (diesel); no longer listed"), typeOf("X", "other", "bioenergy (bagasse)"), typeOf("X", "gas", null), typeOf("LYA1", "coal", null)] };
for (const [k, a] of Object.entries({ month: { from: "2026-11", detail: "monthly" }, both: { from: "2026-11", to: "2026-12", detail: "monthly" }, part: { region: "sa", from: "2026-11-02", to: "2026-11-30", detail: "monthly" }, daily: { region: "sa", from: "2026-11", detail: "daily" },
  daily5: { from: "2026-11-02", detail: "daily", page: 5 }, five: { region: "sa", from: "2026-11-02" }, vic: { region: "vic", from: "2026-11-02" }, gone: { region: "tas", from: "2026-11-02" } })) out[k] = await call("fuel_types", a);
out.mix = { month: await call("fuel_mix", { from: "2026-11", detail: "monthly" }), daily: await call("fuel_mix", { region: "sa", from: "2026-11", detail: "daily" }), five: await call("fuel_mix", { region: "sa", from: "2026-11-02" }) };
out.roof = { mix: await call("fuel_mix", { region: "sa", from: "2026-12-01", to: "2026-12-08", detail: "monthly" }), gap: await call("fuel_mix", { region: "sa", from: "2026-11", to: "2026-12", detail: "monthly" }), types: await call("fuel_types", { region: "sa", from: "2026-12-01", to: "2026-12-08", detail: "monthly" }), daily: await call("fuel_types", { region: "sa", from: "2026-12-08", to: "2026-12-09", detail: "daily" }) };
out.errors = {};
for (const [k, a] of Object.entries({ nothing: {}, words: { from: "last week" }, region: { from: "2026-11", region: "wa" }, before: { from: "2010-10" }, today: { from: "2026-12-23" }, page: { from: "2026-11-02", region: "sa", page: 2 }, dailyPage: { from: "2026-11", detail: "daily", page: 6 }, long: { from: "2000-01", to: "2026-12", detail: "monthly" } })) out.errors[k] = (await call("fuel_types", a)).error;
process.stdout.write(JSON.stringify(out));
"""
TYPES = ("gas_combined_cycle", "gas_open_cycle", "gas_steam", "gas_engine", "gas_not_by_type", "diesel", "kerosene")


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class FuelTypes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def rows(self, k):
        return {(x["period"], x["region"]): x for x in self.r[k]["answer"]["rows"]}

    def split(self, row):
        return tuple(row["by_type_mwh"][k] for k in TYPES)

    def test_the_types_are_the_registration_lists(self):
        with open(ROOT / "data/display/gas-technology.csv", newline="") as f:
            listed = {r["duid"].upper(): f"gas_{r['technology']}" for r in csv.DictReader(line for line in f if not line.startswith("#"))}
        more = {u: t for u, t in self.r["types"].items() if u not in listed}
        self.assertEqual({u: t for u, t in self.r["types"].items() if u in listed}, listed)
        self.assertEqual(more, {"LAVNORTH": "gas_open_cycle", "VPGS": "gas_open_cycle", **{f"TORRA{i}": "gas_steam" for i in range(1, 5)}}, "closed units, by their station")
        self.assertEqual(self.r["words"], ["diesel", None, None, None])

    def test_a_month_by_state(self):
        rows = self.rows("month")
        coal = {r: (rows["2026-11", r]["energy_mwh"]["black_coal"], rows["2026-11", r]["energy_mwh"]["brown_coal"]) for _, r in rows}
        self.assertEqual(coal, {"New South Wales": (30000, 0), "Queensland": (60000, 0), "South Australia": (0, 0), "Tasmania": (0, 0), "Victoria": (0, 90000), "the NEM": (90000, 90000)})
        self.assertEqual(self.split(rows["2026-11", "South Australia"]), (14400, 1800, 7200, 3600, 28800 - 27000, 720, 0), "a gas unit with no type listed is in what's left")
        self.assertEqual(self.split(rows["2026-11", "the NEM"]), (14400, 1800, 7200, 3600, 31800 - 27000, 720, 90))
        whole = {x["region"]: x for x in self.r["month"]["answer"]["whole_period"]}
        self.assertEqual(whole["the NEM"]["by_type_mwh"], rows["2026-11", "the NEM"]["by_type_mwh"])
        self.assertEqual(rows["2026-11", "South Australia"]["days_lacking_unit_output"], ["2026-11-02"])

    def test_totals_equal_fuel_mix(self):
        for k in ("month", "daily"):
            mix = {(x["period"], x["region"]): x for x in self.r["mix"][k]["answer"]["rows"]}
            self.assertEqual(set(mix), set(self.rows(k)))
            for key, x in self.rows(k).items():
                e, m = dict(x["energy_mwh"]), mix[key]["energy_mwh"]
                e["coal"] = e.pop("black_coal") + e.pop("brown_coal")
                self.assertEqual(e, m)
                self.assertEqual(x["share_of_generation_pct"]["gas"], mix[key]["share_of_generation_pct"]["gas"])
        a, b = self.r["five"]["answer"], self.r["mix"]["five"]["answer"]["days"][0]["intervals"]
        for x, y in zip(a["days"][0]["intervals"], b):
            row = dict(zip(a["columns"], x))
            self.assertEqual([row[k] for k in ("interval_ending", "gas", "wind", "other", "rooftop")], [y[k] for k in ("interval_ending", "gas", "wind", "other", "rooftop")])

    def test_rooftop_solar_the_totals_dont_have_yet(self):
        mix, gap, types, daily = (self.r["roof"][k]["answer"] for k in ("mix", "gap", "types", "daily"))
        gen = 960 + 48 + 10 + 30 + 96   # 4 MW for a day is 96 MWh
        for a in (mix, types):
            x = a["rows"][0]
            self.assertEqual((x["energy_mwh"]["rooftop"], x["share_of_generation_pct"]["rooftop"], x["share_of_generation_pct"]["gas"]), (8 * 96, round(100 * 96 / gen, 1), round(100 * 960 / gen, 1)), "from each day's own file")
            self.assertNotIn("shares_leave_out", x)
            self.assertIn("from 2026-12-01 to 2026-12-08 is AEMO's estimate as first published", " ".join(a["notes"]))
        november, december = gap["rows"]
        self.assertNotIn("shares_leave_out", november)
        self.assertEqual((december["energy_mwh"]["rooftop"], december["days_without_rooftop_solar"]), (21 * 96, 1), "the 9th lacks a half hour")
        self.assertEqual(december["shares_leave_out"], "rooftop solar on 2026-12-09: the other shares read too high")
        self.assertEqual(gap["whole_period"][0]["shares_leave_out"], december["shares_leave_out"])
        self.assertEqual([x.get("shares_leave_out") for x in daily["rows"]], [None, "rooftop solar on 2026-12-09: the other shares read too high"])

    def test_part_of_a_month_has_no_split(self):
        rows = self.rows("both")
        self.assertIsNotNone(rows["2026-11", "Victoria"]["by_type_mwh"])
        self.assertIsNone(rows["2026-12", "Victoria"]["by_type_mwh"])
        self.assertIn("2026-12: no split", self.r["both"]["answer"]["notes"][0])
        self.assertNotIn("by_type_mwh", self.r["both"]["answer"]["whole_period"][0])
        self.assertIsNone(self.rows("part")["2026-11", "South Australia"]["by_type_mwh"], "asked for from the 2nd")

    def test_days(self):
        a, rows = self.r["daily"]["answer"], self.rows("daily")
        self.assertEqual((len(rows), a["month_on_page"], a["region_on_page"]), (30, "2026-11", "South Australia"))
        self.assertEqual(self.split(rows["2026-11-01", "South Australia"]), (480, 0, 240, 0, 240, 24, 0), "20 MW for a day is 480 MWh; drawing power isn't output")
        self.assertEqual(rows["2026-11-02", "South Australia"]["by_type_mwh"]["gas_engine"], 288)
        self.assertEqual(rows["2026-11-03", "South Australia"]["by_type_mwh"]["gas_engine"], 0)
        self.assertIn("QPS1", a["notes"][0])
        self.assertLessEqual(self.r["daily"]["reads"], 40)
        five = self.r["daily5"]["answer"]
        self.assertEqual((five["region_on_page"], five["pages"], five["next_page"], [x["period"] for x in five["rows"]]), ("Victoria", 5, None, ["2026-11-02"]))

    def test_every_five_minutes(self):
        a = self.r["five"]["answer"]
        rows = [dict(zip(a["columns"], x)) for x in a["days"][0]["intervals"]]
        self.assertEqual((len(rows), rows[0]["interval_ending"], rows[-1]["interval_ending"]), (288, "00:05", "24:00"))
        self.assertEqual([rows[i]["gas_combined_cycle"] for i in (0, 1, 2, 287)], [500, 0, 1, 286], "the target for the moment the output is read: the interval before's")
        self.assertEqual((rows[5]["diesel"], rows[0]["diesel"], rows[5]["kerosene"], rows[5]["gas_steam"], rows[9]["gas"]), (3, 0, 0, 0, None), "AEMO's words come from the unit list where the day's file has none")
        vic = self.r["vic"]["answer"]
        first = dict(zip(vic["columns"], vic["days"][0]["intervals"][0]))
        self.assertEqual((first["black_coal"], first["brown_coal"], first["gas_steam"]), (0, 600, None))
        self.assertIn("No dispatch targets", vic["notes"][0])
        self.assertEqual(self.r["gone"]["answer"]["days_without_figures"], ["2026-11-02 Tasmania"])
        self.assertLess(self.r["five"]["size"], 60000)

    def test_words(self):
        e = self.r["errors"]
        self.assertIn("from", e["nothing"])
        self.assertIn("YYYY-MM-DD", e["words"])
        self.assertIn("Unknown region", e["region"])
        self.assertIn("1 November 2010", e["before"])
        self.assertIn("2026-12-22", e["today"])
        self.assertIn("1 page", e["page"])
        self.assertIn("5 pages", e["dailyPage"])
        self.assertIn("20 years", e["long"])
        self.assertIn("dispatch targets", self.r["month"]["method"])
        for k in ("black_coal", "brown_coal", "diesel", "gas_not_by_type", "other"):
            self.assertIn(k, self.r["month"]["definitions"])
        self.assertIn("diesel", self.r["five"]["definitions"])


if __name__ == "__main__":
    unittest.main()
