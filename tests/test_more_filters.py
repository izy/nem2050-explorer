"""Asking the MCP server's tools for less at once: part of each day (start and end), several regions, and offers by company, fuel and
price. A shorter answer is a cut of the full one, its totals are worked out for the part given, and an answer asked for the old way
has nothing new in it. Run under Node on a made-up bucket, at 6 pm on 23 December 2026 (NEM time)."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

JS = r"""
import { serveMcp, toolList } from "@/mcp.js";
import { gather, dayKey } from "@/today.js";
import { SERVICES } from "@/collect.js";
const now = Date.parse("2026-12-23T08:00:00Z"), T = "2026-12-23", D = "2026-12-21", list = (n, f) => Array.from({ length: n }, (_, i) => f(i));
const RE = ["nsw", "qld", "sa", "tas", "vic"], ID = { nsw: "NSW1", qld: "QLD1", sa: "SA1", tas: "TAS1", vic: "VIC1" }, objects = {};
objects["status.json"] = { latest_day: "2026-12-22" }; objects["version.json"] = { version: "1" }; objects["index.json"] = {};
// Prices: day d of the month, interval i, is d + i / 1000; the half-hourly trading price likewise before October 2021.
for (const r of RE) for (const m of ["2026-12", "2021-09"]) { const days = m === "2026-12" ? 22 : 30; objects[`bids/price/${r}/${m}.json`] = { first_day: `${m}-01`, days, price: list(days * 288, (k) => Math.floor(k / 288) + 1 + (k % 288) / 1000),
  ...(m === "2021-09" ? { trading_price: list(days * 48, (k) => (k % 48) + 0.5) } : {}) }; }
// A day on the grid: coal 1200 MW and wind i MW in interval i, no output read from 14:00 to 14:30; rooftop solar the number of its half-hour.
const gap = (i) => i >= 168 && i < 174, day = (r, date) => ({ region: ID[r], date, price: list(288, (i) => i), demand: list(288, (i) => 5000 + i), net_imports: list(288, (i) => -12 * (i % 2)),
  output: { coal: list(288, (i) => (gap(i) ? null : 1200)), wind: list(288, (i) => (gap(i) ? null : i)) }, charging: list(288, (i) => (gap(i) ? null : -24)), rooftop_solar: { mw: list(48, (h) => h) }, notes: [] });
for (const r of RE) for (const d of [D, "2026-12-20"]) objects[`day/${r}/${d}.json`] = day(r, d);
// Bids for December: one unit's megawatts change at 17:00 on the 21st; the target is above zero in the evening and below it at midday.
const k0 = 20 * 288, run = (a, ...mw) => [a, ...mw, ...list(10 - mw.length, () => 0)];
objects["bids/units.json"] = { latest_day: "2026-12-22", units: Object.fromEntries([["bat1", "BAT1", "Big Battery", "battery", "Acme Power"], ["coal1", "COAL1", "Old Coal", "coal", "Bravo Energy"], ["coal2", "COAL2", "Old Coal", "coal", "Bravo Energy"]]
  .map(([s, duid, station, fuel, company]) => [s, { duid, station, region: "NSW1", fuel, company, type: fuel === "battery" ? "BIDIRECTIONAL" : "GENERATOR", first: "2026-12", last: "2026-12" }])) };
objects["bids/unit/bat1/2026-12.json"] = { duid: "BAT1", station: "Big Battery", region: "NSW1", fuel: "battery", type: "BIDIRECTIONAL", company: "Acme Power", first_day: "2026-12-01", days: 22,
  bids: { GEN: { prices: { "2026-12-20": list(10, (b) => b), [D]: list(10, (b) => 100 + b) }, runs: [[0, ...run(100, 60, 40)], [k0 + 204, ...run(80, 0, 80)]] } }, target: list(22 * 288, (k) => (k % 288 >= 204 ? 60 : k % 288 >= 132 && k % 288 < 144 ? -30 : 0)) };
const P = { "2026-12-20": [-1000, 0, 50, 300, 15000, 1, 2, 3, 4, 5], [D]: [-1000, 0, 50, 300, 15000, 1, 2, 3, 4, 5] };
objects[`bids/stack/nsw/${D}.json`] = { price: list(288, () => 50), units: [["BAT1", "Big Battery", "battery", "Acme Power", 30], ["COAL1", "Old Coal", "coal", "Bravo Energy", 250], ["COAL2", "Old Coal", "coal", "Bravo Energy", 100]]
  .map(([unit, station, fuel, company, t]) => ({ unit, station, fuel, company, kind: "GENERATOR", target: list(288, () => t), bids: { GEN: { prices: P, runs: [[0, ...run(400, 100, 0, 200, 50, 50)]] } } })) };
objects["setters/index.json"] = { newest: "2026-11" };
objects["setters/2026-11.json"] = { regions: Object.fromEntries([...Object.values(ID), "all"].map((k) => [k, { intervals: 8640, share: { coal: 100 }, avg_offer: { coal: 50 } }])) };
for (const r of RE) objects[`setters/units/${r}/2026-11.json`] = { units: { COAL1: ["Old Coal", "Bravo Energy", "coal"], NIGHT: ["Night", "Night Co", "hydro"] }, days: Object.fromEntries(list(30, (d) => [`2026-11-${String(d + 1).padStart(2, "0")}`, list(288, (i) => (i === 210 ? null : [[i < 100 ? "NIGHT" : "COAL1", i, "gen"]]))])) };
objects["live/units.json"] = { units: { BAT1: ["nsw", "battery", "B"], COAL1: ["nsw", "coal", "G"], COAL2: ["nsw", "coal", "G"] } };
const at = (i) => new Date(Date.parse(`${T}T00:00:00Z`) + (i + 1) * 3e5).toISOString().slice(0, 16);
await gather({ read: async (k) => objects[k] || null, write: async (k, v) => { objects[k] = v; }, map: async () => objects["live/units.json"].units, services: SERVICES, stamp: "s" }, list(215, (i) => [
  { kind: "scada", d: { interval: at(i), units: { BAT1: i === 200 ? -60 : 12, COAL1: 600, COAL2: 300 } } },
  { kind: "dispatch", d: { interval: at(i), links: {}, constraints: [], regions: Object.fromEntries(RE.map((r) => [r, { price: i, demand: 1, net_imports: 0, services: SERVICES.map(() => 1) }])) } }]).flat());
const reads = [], env = { SITE: { async get(k) { reads.push(k); return k in objects ? { text: async () => JSON.stringify(objects[k]), body: JSON.stringify(objects[k]) } : null; }, async head(k) { return k in objects ? {} : null; } } };
const call = async (name, args) => { reads.length = 0; const j = await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name, arguments: args } }) }), env, now)).json(); return { ...JSON.parse(j.result.content[0].text), reads: new Set(reads).size }; };
const out = { tools: Object.fromEntries(toolList().map((t) => [t.name, Object.keys(t.inputSchema.properties)])), a: [] };
for (const [name, args] of JSON.parse(process.argv[2])) out.a.push(await call(name, args));
process.stdout.write(JSON.stringify(out));
"""

D = "2026-12-21"
EVENING = {"start": "16:00", "end": "18:00"}
ASKED = {
    "p": ("prices", {"from": "2026-12", "region": "nsw"}), "p2": ("prices", {"from": "2026-12", "region": "nsw", **EVENING}),
    "pall": ("prices", {"from": "2026-12", **EVENING}), "p21": ("prices", {"from": "2021-09-05", "region": "sa", "start": "06:10", "end": "07:05"}),
    "pnow": ("prices", {"from": "2026-12-23", "region": "sa", **EVENING}), "plate": ("prices", {"from": "2026-12-23", "region": "sa", "start": "20:00"}),
    "g": ("day_on_the_grid", {"region": "nsw", "date": D}), "g2": ("day_on_the_grid", {"region": "nsw", "date": D, **EVENING}), "gall": ("day_on_the_grid", {"region": "nsw", "date": D, "start": "00:00"}),
    "ggap": ("day_on_the_grid", {"region": "nsw", "date": D, "start": "14:00", "end": "14:30"}), "gpart": ("day_on_the_grid", {"region": "nsw", "date": D, "start": "13:30", "end": "14:15"}),
    "gh": ("day_on_the_grid", {"region": "nsw", "date": D, "detail": "hourly"}), "gh2": ("day_on_the_grid", {"region": "nsw", "date": D, "detail": "hourly", "start": "16:00", "end": "17:30"}),
    "m": ("fuel_mix", {"from": "2026-12-20", "to": D, "region": "nsw"}), "m2": ("fuel_mix", {"from": "2026-12-20", "to": D, "region": "nsw", **EVENING}),
    "b": ("unit_bids", {"unit": "BAT1", "date": D}), "b2": ("unit_bids", {"unit": "BAT1", "date": D, "start": "16:30", "end": "17:30"}), "b3": ("unit_bids", {"unit": "BAT1", "date": D, "start": "11:00", "end": "12:00", "detail": "hourly"}),
    "bnight": ("unit_bids", {"unit": "BAT1", "date": D, "end": "04:00"}),
    "o": ("unit_output", {"station": "Old Coal"}), "o2": ("unit_output", {"unit": "BAT1", "start": "16:30", "end": "17:00"}),
    "s": ("bid_stack", {"region": "nsw", "date": D, **EVENING}), "sco": ("bid_stack", {"region": "nsw", "date": D, "company": "acme", **EVENING}), "sst": ("bid_stack", {"region": "nsw", "date": D, "company": "old coal", **EVENING}),
    "sf": ("bid_stack", {"region": "nsw", "date": D, "fuel": "coal", "min_price": 50, "max_price": 300, **EVENING}), "sg": ("bid_stack", {"region": "nsw", "date": D, "fuel": "coal", "max_price": 0, "group_by": "fuel", **EVENING}),
    "sday": ("bid_stack", {"region": "nsw", "date": D, "min_price": 10000}),
    "w": ("who_set_the_price", {"region": "nsw"}), "w2": ("who_set_the_price", {"region": "vic, New South Wales", "start": "17:00", "end": "18:00"}), "wall": ("who_set_the_price", {"start": "17:00", "end": "17:05"}),
    "wf": ("who_set_the_price", {"region": "sa,tas", "detail": "fuels"}),
    "x1": ("prices", {"from": D, "start": "18:00", "end": "16:00"}), "x2": ("fuel_mix", {"from": D, "start": "4pm"}), "x3": ("prices", {"from": "2026-12", "detail": "daily", "end": "16:00"}),
    "x4": ("who_set_the_price", {"detail": "monthly", "start": "16:00"}), "x5": ("unit_bids", {"unit": "BAT1", "start": "16:01", "end": "16:04"}), "x6": ("bid_stack", {"region": "nsw", "date": D, "company": "nobody"}),
    "x7": ("bid_stack", {"region": "nsw", "date": D, "min_price": 5, "max_price": 1}), "x8": ("bid_stack", {"region": "nsw", "date": D, "min_price": "5"}), "x9": ("unit_output", {"unit": "BAT1", "start": "19:00"}),
    "x10": ("day_on_the_grid", {"region": "nsw", "date": "2026-12-23", "start": "19:00"}), "x11": ("who_set_the_price", {"region": "sa,wa"}), "x12": ("bid_stack", {"region": "nsw", "date": D, "fuel": "gas"}),
}


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Filters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f), json.dumps(list(ASKED.values()))], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        got = json.loads(r.stdout)
        cls.tools, cls.r = got["tools"], dict(zip(ASKED, got["a"]))

    def a(self, k):
        self.assertNotIn("error", self.r[k], (k, self.r[k].get("error")))
        return self.r[k]["answer"]

    def test_the_new_words_are_offered(self):
        for name in ("prices", "day_on_the_grid", "fuel_mix", "unit_bids", "unit_output", "network_limits", "bid_stack", "who_set_the_price"):
            self.assertLessEqual({"start", "end"}, set(self.tools[name]), name)
        self.assertLessEqual({"company", "fuel", "min_price", "max_price"}, set(self.tools["bid_stack"]))

    def test_an_answer_asked_the_old_way_has_nothing_new(self):
        for k in ("p", "g", "gh", "m", "b", "o", "w"):
            self.assertFalse({"start", "end", "only"} & set(self.a(k)), k)
            self.assertFalse({"start", "end", "only"} & set(self.r[k]["definitions"]), k)
        self.assertNotIn("only", self.a("s"))
        self.assertNotIn("average", self.a("p")["days"][0])
        self.assertEqual((self.a("p")["first_interval_ending"], len(self.a("p")["days"][0]["prices"])), ("00:05", 288))

    def test_prices(self):
        full, part = self.a("p"), self.a("p2")
        self.assertEqual((part["start"], part["end"], part["first_interval_ending"], part["pages"]), ("16:00", "18:00", "16:05", 1))
        self.assertEqual([d["prices"] for d in part["days"]], [d["prices"][192:216] for d in full["days"]])
        self.assertEqual((part["days"][2]["average"], part["days"][2]["highest"], part["days"][2]["lowest"]), (3.2, 3.215, 3.192))   # day 3: 3.192 to 3.215
        self.assertIn("from start to end, not of the whole day", self.r["p2"]["definitions"]["average"])
        self.assertEqual((len(self.a("pall")["days"]), self.a("pall")["pages"]), (23 * 5, 1))   # 23 days with today, all five regions on one page
        self.assertLess(self.r["pall"]["reads"], 40)

    def test_prices_before_october_2021_and_today(self):
        a = self.a("p21")
        self.assertEqual((a["first_interval_ending"], a["first_half_hour_ending"], len(a["days"][0]["prices"])), ("06:15", "06:30", 11))
        self.assertEqual(a["days"][0]["trading_prices"], [12.5, 13.5, 14.5])   # the half-hours ending 06:30, 07:00 and 07:30
        now = self.a("pnow")["days"][0]
        self.assertEqual((now["so_far"], now["prices"][0], len(now["prices"])), ("17:55", 192, 23))
        late = self.a("plate")["days"][0]
        self.assertEqual((late["prices"], late["average"], late["so_far"]), ([], None, "17:55"))

    def test_day_on_the_grid(self):
        full, part = self.a("g"), self.a("g2")
        self.assertEqual(part["intervals"], full["intervals"][192:216])
        # Two hours: coal 1200 MW; wind 192 to 215 MW; rooftop 32 to 35 MW a half-hour each; charging 24 MW; 12 MW out every second interval.
        self.assertEqual(part["energy_mwh"], {"coal": 2400, "wind": 407, "rooftop": 67})
        self.assertEqual((part["charging_mwh"], part["net_imports_mwh"]), (-48, -12))
        self.assertEqual(part["price"], {"average": 203.5, "highest": {"value": 215, "interval_ending": "18:00"}, "lowest": {"value": 192, "interval_ending": "16:05"}})
        self.assertEqual(part["demand"], {"average": 5203.5, "highest": {"value": 5215, "interval_ending": "18:00"}})
        self.assertEqual(part["share_of_generation_pct"], {"coal": 83.5, "wind": 14.2, "rooftop": 2.3})
        self.assertEqual(part["notes"], [])
        self.assertIn("from start to end only, not the whole day", self.r["g2"]["definitions"]["energy_mwh"])
        whole = self.a("gall")
        for k in ("energy_mwh", "share_of_generation_pct", "price", "demand", "net_imports_mwh", "charging_mwh", "intervals"):
            self.assertEqual(whole[k], full[k], k)

    def test_day_on_the_grid_with_a_gap(self):
        none = self.a("ggap")
        self.assertEqual((none["energy_mwh"]["coal"], none["charging_mwh"], none["energy_mwh"]["rooftop"]), (None, None, 14))   # missing is never zero
        some = self.a("gpart")
        self.assertEqual(some["energy_mwh"]["coal"], 600)
        self.assertIn("unit output for 3 of the 9 intervals from 13:30 to 14:15", some["notes"][0])
        self.assertIn("6 of the day's 288 intervals", self.a("g")["notes"][0])

    def test_hourly_averages(self):
        full, part = self.a("gh")["hourly_averages"], self.a("gh2")["hourly_averages"]
        self.assertEqual(part[0], full[16])
        self.assertEqual((len(part), part[1]["hour_ending"], part[1]["price"]), (2, "18:00", 206.5))   # 17:00 to 17:30: 204 to 209
        self.assertIn("cuts short", self.r["gh2"]["definitions"]["end"])

    def test_fuel_mix(self):
        full, part = self.a("m"), self.a("m2")
        self.assertEqual((full["pages"], part["pages"], len(part["days"])), (2, 1, 2))
        self.assertEqual(part["days"][0]["intervals"], full["days"][0]["intervals"][192:216])

    def test_unit_bids(self):
        full, part = self.a("b"), self.a("b2")
        self.assertEqual(part["bids"]["GEN"]["intervals"], full["bids"]["GEN"]["intervals"][198:210])
        self.assertEqual(part["dispatch_target"], full["dispatch_target"][198:210])
        self.assertEqual((part["bids"]["GEN"]["intervals"][5]["max_availability"], part["bids"]["GEN"]["intervals"][6]["max_availability"]), (100, 80))
        self.assertEqual((part["energy_dispatched_mwh"], part["energy_consumed_mwh"], full["energy_dispatched_mwh"], full["energy_consumed_mwh"]), (30, 0, 420, 30))
        self.assertIn("from start to end only", self.r["b2"]["definitions"]["energy_dispatched_mwh"])
        self.assertEqual((list(part["bids"]["GEN"]["band_prices_by_trading_day"]), list(self.a("bnight")["bids"]["GEN"]["band_prices_by_trading_day"]), len(full["bids"]["GEN"]["band_prices_by_trading_day"])), ([D], ["2026-12-20"], 2))
        self.assertEqual((self.a("b3")["dispatch_target_hourly"], self.a("b3")["energy_consumed_mwh"]), ([{"hour_ending": "12:00", "mw": -30}], 30))

    def test_unit_output(self):
        a = self.a("o2")
        self.assertEqual([x["read_at"] for x in a["readings"]], ["16:30", "16:35", "16:40", "16:45", "16:50", "16:55"])
        self.assertEqual((a["readings_held"], a["newest"]["read_at"], a["energy_mwh"]["BAT1"]), (6, "16:55", {"out": 5, "used": 5}))   # five readings of 12 MW, one of -60
        self.assertIn("not the whole day", self.r["o2"]["definitions"]["energy_mwh"])

    def test_bid_stack_by_company_fuel_and_price(self):
        full = self.a("s")["intervals"]
        self.assertEqual((len(full), len(full[0]["offers"])), (24, 12))
        for k, unit in (("sco", {"BAT1"}), ("sst", {"COAL1", "COAL2"})):
            a = self.a(k)
            self.assertEqual([x["offers"] for x in a["intervals"]], [[o for o in x["offers"] if o[4] in unit] for x in full])
            self.assertEqual((set(a["intervals"][0]["dispatch_targets"]), set(a["units"]), a["only"]["units_matching"]), (unit, unit, len(unit)))
        some = self.a("sf")
        # COAL1's target of 250 MW fills its -1000 band (100) then 150 of the 200 at $50, worked out from all its offers.
        self.assertEqual(some["intervals"][0]["offers"], [[50, 200, 200, 150, "COAL1", 3], [50, 200, 200, 0, "COAL2", 3], [300, 50, 50, 0, "COAL1", 4], [300, 50, 50, 0, "COAL2", 4]])
        self.assertEqual(some["only"], {"fuel": "coal", "min_price": 50, "max_price": 300, "units_matching": 2})
        self.assertIn("not the whole region's stack", self.r["sf"]["definitions"]["only"])
        self.assertEqual(self.a("sg")["intervals"][0]["offers"], [["coal", 200, 200, 200, 2]])
        day = self.a("sday")
        self.assertEqual((day["pages"], day["intervals_on_page"], len(day["intervals"][0]["offers"]), day["only"]), (2, 171, 3, {"min_price": 10000}))

    def test_who_set_the_price(self):
        two = self.a("w2")
        self.assertEqual((two["region"], two["pages"], {d["region"] for d in two["days"]}), ("New South Wales, Victoria", 1, {"New South Wales", "Victoria"}))
        self.assertEqual(two["days"][0]["intervals"], [x for x in self.a("w")["days"][0]["intervals"] if "17:00" < x[0] <= "18:00"])
        self.assertEqual((len(two["days"]), len(two["days"][0]["intervals"]), list(two["unit_info"])), (60, 11, ["COAL1"]))   # one interval AEMO's records lack
        self.assertEqual((len(self.a("wall")["days"]), self.a("wall")["region"]), (150, "all five regions"))
        self.assertEqual([x["region"] for x in self.a("wf")["rows"]], ["South Australia", "Tasmania"])

    def test_refusals_say_what_to_ask(self):
        for k, words in {"x1": "end must be later than start", "x2": "HH:MM", "x3": "detail: daily covers whole days", "x4": "detail: monthly covers whole days", "x5": "too close together", "x6": "No units with \"nobody\"",
                         "x7": "max_price is below min_price", "x8": "min_price must be a number", "x9": "those on hand run from 00:00 to 17:50", "x10": "they go to 17:55 so far", "x11": "Unknown region \"wa\"", "x12": "No gas units bid in New South Wales"}.items():
            self.assertIn(words, self.r[k].get("error", ""), k)


if __name__ == "__main__":
    unittest.main()
