"""The MCP server's batteries tool (nemdata/src/more/batteries.js): what each battery bought and sold, at what prices, and its
estimated revenue. Run under Node on a made-up bucket, at 10:07 am on 23 December 2026 (NEM time)."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

JS = r"""
import { serveMcp } from "@/mcp.js";
import { forget } from "@/cache.js";
const now = Date.parse("2026-12-23T00:07:00Z"), P = 288;
const unit = (duid, station, region, type, first, last, fuel = "battery") => ({ duid, station, region, type, first, last, fuel, company: `${station} Pty Ltd`, missing: [] });
const units = { big1: unit("BIG1", "Big Battery", "SA1", "BIDIRECTIONAL", "2024-09", "2026-12"), bigg1: unit("BIGG1", "Big Battery", "SA1", "GENERATOR", "2020-01", "2024-09"), bigl1: unit("BIGL1", "Big Battery", "SA1", "LOAD", "2020-01", "2024-09", "other"),
  two1: unit("TWO1", "Twin Battery", "SA1", "BIDIRECTIONAL", "2026-11", "2026-12"), two2: unit("TWO2", "Twin Battery", "SA1", "BIDIRECTIONAL", "2026-11", "2026-12"), nsw1: unit("NSWB1", "Twin Battery 2", "NSW1", "BIDIRECTIONAL", "2026-11", "2026-12"),
  sun1: unit("SUN1", "Big Battery", "SA1", "GENERATOR", "2026-11", "2026-12", "solar"),
  ...Object.fromEntries(Array.from({ length: 45 }, (_, i) => [`q${i}`, unit(`Q${i}`, `Queensland ${i}`, "QLD1", "BIDIRECTIONAL", "2026-11", "2026-12")])) };
const objects = { "bids/units.json": { latest_day: "2026-12-23", units }, "status.json": { latest_day: "2026-12-22" }, "version.json": { version: "1" }, "bids/stats/index.json": { months: ["2020-06", ...Array.from({ length: 12 }, (_, i) => `2025-${String(i + 1).padStart(2, "0")}`), "2026-11", "2026-12"] },
  "live/units.json": { units: { BIG1: ["sa", "battery", "B"], TWO1: ["sa", "battery", "B"], TWO2: ["sa", "battery", "B"], NSWB1: ["nsw", "battery", "B"], Q0: ["qld", "battery", "B"] } } };
const days = { "2020-06": 30, "2026-11": 30, "2026-12": 31 };
// A month of targets: charging at 60 MW from midday to 2 pm and selling at 90 MW from 6 to 7 pm, each day, times `size`.
const shape = (i) => { const h = Math.floor((i % P) / 12); return h === 12 || h === 13 ? -60 : h === 18 ? 90 : 0; };
const put = (slug, m, f) => { objects[`bids/unit/${slug}/${m}.json`] = { duid: units[slug].duid, first_day: `${m}-01`, days: days[m], bids: {}, target: Array.from({ length: days[m] * P }, (_, i) => f(i)) }; };
const upTo = (d, f) => (i) => (i < d * P ? f(i) : null);
put("big1", "2026-11", shape); put("big1", "2026-12", upTo(22, shape));
for (const u of ["two1", "two2", "nsw1"]) { put(u, "2026-11", (i) => (i < 9 * P ? null : shape(i) / 2)); put(u, "2026-12", upTo(22, (i) => shape(i) / 2)); }
put("bigg1", "2020-06", (i) => Math.max(shape(i), 0)); put("bigl1", "2020-06", (i) => Math.min(shape(i), 0));
// $20 in the middle of the day, $200 from 6 to 7 pm, else $80; in 2020 the half-hourly price is $100 all through.
const price = (i) => { const s = shape(i); return s < 0 ? 20 : s > 0 ? 200 : 80; };
for (const r of ["sa", "nsw", "qld"]) for (const m of ["2026-11", "2026-12"]) objects[`bids/price/${r}/${m}.json`] = { first_day: `${m}-01`, price: Array.from({ length: days[m] * P }, (_, i) => price(i)), trading_price: null };
objects["bids/price/sa/2020-06.json"] = { first_day: "2020-06-01", price: Array.from({ length: 30 * P }, (_, i) => price(i)), trading_price: new Array(30 * 48).fill(100) };
const row = (duid, region, type, mw, e, c, up, down, rev, fuel = "battery") => ({ duid, region, type, fuel, capacity_mw: mw, energy_mwh: e, consumed_mwh: c, avg_price_received: up, avg_price_paid: down, revenue: rev });
objects["bids/stats/2020-06.json"] = { month: "2020-06", first_day: "2020-06-01", days: 30, dispatch_to: "2020-07-01T00:00", units: [row("BIGG1", "SA1", "GENERATOR", 90, 2700, 0, 100, null, 270000), row("BIGL1", "SA1", "LOAD", 60, 0, 3600, null, 100, -360000, "other")] };
objects["bids/stats/2026-11.json"] = { month: "2026-11", first_day: "2026-11-01", days: 30, dispatch_to: "2026-12-01T00:00", units: [row("BIG1", "SA1", "BIDIRECTIONAL", 90, 2700, 3600, 200, 20, 468000), row("TWO1", "SA1", "BIDIRECTIONAL", 100, 1000, 1200, 150, 10, 138000), row("TWO2", "SA1", "BIDIRECTIONAL", 100, 3000, 3600, 250, 30, 642000),
  row("NSWB1", "NSW1", "BIDIRECTIONAL", 50, 0, 0, null, null, 0), row("SUN1", "SA1", "GENERATOR", 50, 9000, 0, 40, null, 360000, "solar")] };
objects["bids/stats/2026-12.json"] = { month: "2026-12", first_day: "2026-12-01", days: 31, dispatch_to: "2026-12-23T04:00", units: [row("BIG1", "SA1", "BIDIRECTIONAL", 90, 1980, 2640, 200, 20, 343200), row("TWO1", "SA1", "BIDIRECTIONAL", 100, 1, 1, 1, 1, 0), row("TWO2", "SA1", "BIDIRECTIONAL", 100, 1, 1, 1, 1, 0)] };
// What two batteries earned from the frequency services: BIG1 $300 in November and $10 a day to 21 December, TWO1 $40 in November.
objects["services/2026.json"] = { year: "2026", months: ["2026-11", "2026-12"], days: [30, 21], to: "2026-12-21", units: { BIG1: { paid: { raise_6_second: [200, 210], lower_regulation: [100, null] } }, TWO1: { paid: { raise_6_second: [40, null] } } } };
objects["services/days/sa/2026.json"] = { region: "SA1", dates: Array.from({ length: 51 }, (_, i) => new Date(Date.UTC(2026, 10, 1 + i)).toISOString().slice(0, 10)), units: { BIG1: new Array(51).fill(10) } };
// Today so far, read at the start of each 5 minutes: 30 MW out until 5 am, then charging at 60 MW, the last reading at 10 am.
const D = "2026-12-23";
for (let h = 0; h < 24; h += 1) if (h <= 10) objects[`_collect/units/${D}/${String(h).padStart(2, "0")}.json`] = { updated_at: "u", units: Object.fromEntries(["BIG1", "TWO1", "NSWB1", "Q0"].map((u) => [u, Array.from({ length: 12 }, (_, k) => (h * 12 + k > 120 ? null : h < 5 ? 30 : -60))])) };
for (const r of ["sa", "nsw", "qld", "vic", "tas"]) objects[`live/day/${r}/${D}.json`] = { date: D, price: Array.from({ length: P }, (_, i) => (i < 121 ? 50 : null)) };
const env = { SITE: { async get(k) { return k in objects ? { text: async () => JSON.stringify(objects[k]) } : null; }, async head(k) { return k in objects ? {} : null; } } };
let id = 0;
const call = async (name, args, at = now) => { const c = (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name, arguments: args } }) }), env, at, {}, null)).json()).result; return c.structuredContent || JSON.parse(c.content[0].text); };
const ask = (args, at) => call("batteries", args, at);
const out = {
  five: await ask({ unit: "big1", from: "2026-11-02" }), pages: await ask({ station: "big", from: "2026-11", page: 5 }), daily: await ask({ unit: "BIG1", from: "2026-11", detail: "daily" }), history: await call("unit_history", { unit: "BIG1", from: "2026-11", detail: "daily" }),
  old: await ask({ unit: "BIG1", from: "2020-06-03", detail: "daily" }), oldMonth: await ask({ unit: "BIGL1", from: "2020-06", detail: "monthly" }), oldPrice: await ask({ unit: "BIG1", from: "2020-06-03" }),
  hours: await ask({ unit: "BIG1", from: "2026-11", detail: "by_hour" }), month: await ask({ from: "2026-11" }), low: await ask({ from: "2026-11", sort_by: "price_paid", order: "lowest_first" }), sofar: await ask({ region: "sa", from: "2026-11-10", to: "2026-12-05", detail: "monthly" }),
  region: await ask({ region: "sa", from: "2026-11-09", to: "2026-11-10" }), regionHours: await ask({ region: "sa,nsw", from: "2026-11", detail: "by_hour" }), twin: await ask({ unit: "TWO1", from: "2026-11-10", detail: "daily" }), twins: await ask({ station: "twin battery", from: "2026-11-10", detail: "daily" }),
  gap: await ask({ station: "twin battery", from: "2026-11-08", to: "2026-11-10", detail: "daily" }), today: await ask({ unit: "BIG1", from: "2026-12-22", to: "2026-12-23", detail: "daily" }), today5: await ask({ unit: "BIG1", from: D }), todayAll: await ask({ from: D }), newMonth: await ask({ unit: "BIG1", from: "2027-01-01" }, Date.parse("2026-12-31T14:30:00Z")),
};
// Early next morning, before the day's build: yesterday comes from AEMO's readings and the day's own price file, and still does for all five regions once the targets are in.
for (const r of ["sa", "nsw", "qld", "vic", "tas"]) objects[`day/${r}/${D}.json`] = { date: D, price: new Array(P).fill(50) };
out.yesterday = await ask({ unit: "BIG1", from: D, detail: "daily" }, Date.parse("2026-12-23T15:00:00Z"));
objects["status.json"] = { latest_day: D }; objects["bids/units.json"].latest_day = "2026-12-24"; forget();
out.yesterdayAll = await ask({ from: D }, Date.parse("2026-12-24T05:00:00Z")); out.yesterdayState = await ask({ from: D, region: "sa" }, Date.parse("2026-12-24T05:00:00Z"));
objects["status.json"] = { latest_day: "2026-12-22" }; objects["bids/units.json"].latest_day = D; forget();
out.err = {};
for (const [k, a] of Object.entries({ none: {}, region: { from: "2026-11", region: "wa" }, tas: { from: "2026-11", region: "tas" }, before: { from: "2015-01" }, future: { from: "2027-01" }, backwards: { from: "2026-11-05", to: "2026-11-01" }, five: { from: "2026-11", detail: "5min" }, both: { from: "2026-11", unit: "BIG1", station: "Big" },
  coal: { from: "2026-11", unit: "SUN1" }, unknown: { from: "2026-11", unit: "NOPE" }, many: { from: "2026-11", station: "Queensland" }, page: { from: "2026-11", unit: "BIG1", page: 6 }, long: { from: "2026-11-01", to: "2026-11-05", region: "qld" }, years: { from: "2025-01", to: "2026-12", region: "sa" } })) out.err[k] = (await ask(a)).error || "no error";
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Batteries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def test_a_day_every_five_minutes(self):
        r = self.r["five"]
        a, d = r["answer"], r["answer"]["days"][0]
        self.assertEqual((a["battery"], a["units"], a["registered_mw"], a["detail"], a["source"], len(d["intervals"])), ("Big Battery", ["BIG1"], 90, "5min", "dispatch_targets", 288))
        self.assertEqual(a["interval_columns"], ["interval_ending", "charging_mw", "selling_mw", "price"])
        self.assertEqual([d["intervals"][i] for i in (0, 144, 216, 287)], [["00:05", 0, 0, 80], ["12:05", 60, 0, 20], ["18:05", 0, 90, 200], ["24:00", 0, 0, 80]])
        # Sold 90 MW for an hour, bought 60 MW for two. A target is for its interval's end, so half an interval of each falls at $80:
        # sold 3.75 MWh at $200 less than the hour and 3.75 at $80 after it; bought 2.5 less at $20 and 2.5 at $80.
        sales, cost = 86.25 * 200 + 3.75 * 80, 117.5 * 20 + 2.5 * 80
        self.assertEqual((d["sold_mwh"], d["bought_mwh"], d["net_revenue"]), (90, 120, round(sales - cost)))
        self.assertEqual((d["average_price_received"], d["average_price_paid"], d["full_power_hours_a_day"]), (round(sales / 90, 2), round(cost / 120, 2), 1))
        self.assertEqual(a["whole_period"]["round_trip_pct"], 75)
        self.assertIn("frequency services", a["estimate"])
        self.assertIn("dispatch targets, as unit_history does", a["estimate"])
        self.assertIn("unit_output has what was measured", a["estimate"])
        self.assertIn("follow AEMO's readings", self.r["today5"]["answer"]["estimate"])
        self.assertIn("estimates", r["note"])
        self.assertEqual(r["page"], "https://nemdata.gencost2050.au/bids#big1/2026-11-02")

    def test_every_field_is_defined(self):
        skip = {"page", "pages", "next_page", "detail", "region"}
        for k in ("five", "daily", "month", "region", "hours", "regionHours"):
            found = set()

            def walk(v):
                if isinstance(v, dict):
                    for a, b in v.items():
                        found.add(a)
                        walk(b)
                elif isinstance(v, list):
                    for b in v:
                        walk(b)
            walk(self.r[k]["answer"])
            self.assertEqual(found - set(self.r[k]["definitions"]) - skip - {"interval_columns"}, set(), k)

    def test_it_agrees_with_unit_history(self):
        a, h = self.r["daily"]["answer"], self.r["history"]["answer"]
        self.assertEqual([(x["date"], x["sold_mwh"], x["bought_mwh"], x["average_price_received"], x["net_revenue"]) for x in a["rows"]],
                         [(x["date"], x["energy_mwh"], x["consumed_mwh"], x["avg_price_received"], x["revenue"]) for x in h["rows"]])
        self.assertEqual((len(a["rows"]), a["whole_period"]["sold_mwh"]), (30, 2700))

    def test_pages(self):
        a = self.r["pages"]["answer"]
        self.assertEqual((a["page"], a["pages"], a["next_page"], a["whole_period"], [d["date"] for d in a["days"]]), (5, 5, None, None, ["2026-11-29", "2026-11-30"]))

    def test_two_old_units_are_one_battery_at_the_half_hourly_price(self):
        a = self.r["old"]["answer"]
        self.assertEqual((a["units"], a["registered_mw"]), (["BIGG1", "BIGL1"], 90), "asked by the new unit's code; the charging unit is one AEMO lists under no fuel")
        self.assertEqual(a["whole_period"], {"sold_mwh": 90, "average_price_received": 100, "bought_mwh": 120, "average_price_paid": 100, "net_revenue": -3000, "frequency_income": None, "round_trip_pct": 75, "full_power_hours_a_day": 1})
        self.assertEqual(self.r["oldPrice"]["answer"]["days"][0]["intervals"][150], ["12:35", 60, 0, 100], "the price the energy settled at")
        m = self.r["oldMonth"]["answer"]
        self.assertEqual((m["units"], m["rows"][0]["net_revenue"], m["rows"][0]["registered_mw"], m["rows"][0]["round_trip_pct"]), (["BIGG1", "BIGL1"], -90000, 90, 75))

    def test_what_the_frequency_services_paid(self):
        rows = {r["battery"]: r["frequency_income"] for r in self.r["month"]["answer"]["ranking"]}
        self.assertEqual((rows["Big Battery"], rows["Twin Battery"], rows["Twin Battery 2"]), (300, 40, 0))
        self.assertEqual({r["frequency_income"] for r in self.r["daily"]["answer"]["rows"]}, {10})
        a = self.r["today"]["answer"]
        self.assertEqual([r["frequency_income"] for r in a["rows"]], [None, None], "22 and 23 December aren't in yet")
        self.assertIn("frequency_income isn't in yet for 2026-12-22, 2026-12-23", " ".join(a["notes"]))
        self.assertNotIn("frequency_income", self.r["hours"]["answer"], "not worked out by the hour")

    def test_the_average_day(self):
        h = self.r["hours"]["answer"]["hours"]
        self.assertEqual((len(h), h[12], h[18], h[0]), (24, {"hour_ending": "13:00", "charging_mw": 60, "selling_mw": 0, "average_price": 20},
                         {"hour_ending": "19:00", "charging_mw": 0, "selling_mw": 90, "average_price": 200}, {"hour_ending": "01:00", "charging_mw": 0, "selling_mw": 0, "average_price": 80}))
        a = self.r["regionHours"]["answer"]["average_days"]
        self.assertEqual([(x["region"], x["batteries"]) for x in a], [("New South Wales", 1), ("South Australia", 2)])
        self.assertAlmostEqual(a[1]["hours"][18]["selling_mw"], round((90 * 9 + 180 * 21) / 30, 1))

    def test_the_ranking_from_the_monthly_figures(self):
        a = self.r["month"]["answer"]
        self.assertEqual([(x["rank"], x["battery"], x["units"], x["net_revenue"]) for x in a["ranking"]], [(1, "Twin Battery", ["TWO1", "TWO2"], 780000), (2, "Big Battery", ["BIG1"], 468000), (3, "Twin Battery 2", ["NSWB1"], 0)], "the solar farm at the station isn't counted")
        top = a["ranking"][0]
        self.assertEqual((top["sold_mwh"], top["average_price_received"], top["average_price_paid"], top["registered_mw"], top["full_power_hours_a_day"]), (4000, 225, 25, 200, round(4000 / 200 / 30, 2)))
        self.assertEqual([(x["region"], x["batteries"], x["net_revenue"]) for x in a["whole_period"]], [("New South Wales", 1, 0), ("South Australia", 2, 1248000), ("the NEM", 3, 1248000)])
        self.assertEqual([x["battery"] for x in self.r["low"]["answer"]["ranking"]], ["Big Battery", "Twin Battery", "Twin Battery 2"], "one with no figure comes last")

    def test_monthly_figures_are_for_whole_months(self):
        a = self.r["sofar"]["answer"]
        self.assertEqual((a["from"], a["to"], len(a["rows"])), ("2026-11-01", "2026-12-23", 2))
        self.assertEqual(len(a["notes"]), 2)
        self.assertIn("2026-12 so far: to 2026-12-23 04:00", a["notes"][1])

    def test_a_region_day_by_day(self):
        a = self.r["region"]["answer"]
        self.assertEqual((a["detail"], [(x["date"], x["batteries"], x["sold_mwh"]) for x in a["rows"]]), ("daily", [("2026-11-09", 1, 90), ("2026-11-10", 2, 180)]), "a battery with no figures yet that day isn't counted")
        self.assertEqual([(x["battery"], x["sold_mwh"]) for x in a["ranking"]], [("Big Battery", 180), ("Twin Battery", 90)])

    def test_one_unit_of_a_station_with_several(self):
        self.assertEqual((self.r["twin"]["answer"]["units"], self.r["twin"]["answer"]["whole_period"]["sold_mwh"]), (["TWO1"], 45))
        self.assertIn("TWO2", self.r["twin"]["answer"]["notes"][0])
        self.assertEqual((self.r["twins"]["answer"]["units"], self.r["twins"]["answer"]["whole_period"]["sold_mwh"]), (["TWO1", "TWO2"], 90), "a whole name wins over a longer one that holds it")
        self.assertEqual(self.r["gap"]["answer"]["days_without_figures"], ["2026-11-08", "2026-11-09"])

    def test_today_so_far(self):
        a = self.r["today"]["answer"]
        self.assertEqual([(x["date"], x["source"], x.get("so_far")) for x in a["rows"]], [("2026-12-22", "dispatch_targets", None), ("2026-12-23", "output_readings", "10:00")])
        # Read at the start of each interval, 60 readings of 30 MW: 59 intervals end at 30, and the one to 5 am ends at -60.
        self.assertEqual((a["rows"][1]["sold_mwh"], a["rows"][1]["bought_mwh"]), (round(59 * 30 / 12, 1), round(61 * 60 / 12, 1)))
        net = (59.5 * 30 - 60.5 * 60) / 12 * 50
        self.assertAlmostEqual(a["rows"][1]["net_revenue"], net, delta=0.51)
        d = self.r["today5"]["answer"]["days"][0]
        self.assertEqual((len(d["intervals"]), d["intervals"][58], d["intervals"][59]), (120, ["04:55", 0, 30, 50], ["05:00", 60, 0, 50]))
        self.assertEqual(self.r["today5"]["data_version"]["days_with_first_figures"], ["2026-12-23"])
        every = self.r["todayAll"]["answer"]
        self.assertEqual((every["source"], [x["region"] for x in every["whole_period"]], len(every["ranking"])), ("output_readings", ["New South Wales", "Queensland", "South Australia", "the NEM"], 4))
        self.assertIn("no figures yet", self.r["newMonth"]["error"])
        y = self.r["yesterday"]["answer"]
        self.assertEqual((y["source"], y["rows"][0]["sold_mwh"], y["rows"][0]["net_revenue"], "so_far" in y["rows"][0]), ("output_readings", a["rows"][1]["sold_mwh"], a["rows"][1]["net_revenue"], False))
        z = self.r["yesterdayAll"]["answer"]
        self.assertEqual((z["source"], z["whole_period"][-1]["net_revenue"]), ("output_readings", every["whole_period"][-1]["net_revenue"]))
        self.assertIn("no figures for", self.r["yesterdayState"]["error"], "one region by targets, which this made-up bucket lacks for the day")

    def test_plain_errors(self):
        e = self.r["err"]
        self.assertIn("Missing from", e["none"])
        self.assertIn("Unknown region", e["region"])
        self.assertIn("No batteries that make offers in AEMO's market in Tasmania", e["tas"])
        self.assertIn("they run from 2020-01 to 2026-12", e["before"])
        self.assertIn("hasn't happened yet", e["future"])
        self.assertIn("no later than to", e["backwards"])
        self.assertIn("one battery at a time", e["five"])
        self.assertIn("not both", e["both"])
        self.assertIn("isn't a battery", e["coal"])
        self.assertIn("No battery with the unit code", e["unknown"])
        self.assertIn("matches 45 batteries", e["many"])
        self.assertIn("There are 5 pages", e["page"])
        self.assertIn("ask for a shorter period, or whole months", e["long"])
        self.assertIn("at most 12 months", e["years"])

    def test_sizes(self):
        for k in ("five", "month", "region", "hours", "pages"):
            self.assertLess(len(json.dumps(self.r[k], separators=(",", ":"))), 60000, k)


if __name__ == "__main__":
    unittest.main()
