"""The MCP server's interval_stats (nemdata/src/more/interval_stats.js) and its chart, on made-up figures."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = r"""
const { runTool } = await import(process.argv[1]), { chartStats } = await import(process.argv[1].replace("mcp.js", "botstats.js"));
// 1 to 24 December 2026 in the year's files; the 25th from the day file; the 26th so far from the live figures.
const D = 358, per = (f) => { const v = []; for (let d = 0; d < D; d++) for (let i = 0; i < 288; i++) v.push(d < 334 ? null : f(d - 334, i)); return v; };
const half = (f) => { const v = []; for (let d = 0; d < D; d++) for (let i = 0; i < 48; i++) v.push(d < 334 ? null : f(d - 334, i)); return v; };
const evening = (i) => i >= 204 && i < 240, midday = (i) => i >= 144 && i < 168;                       // 5 pm to 8 pm; noon to 2 pm
const price = (k) => (d, i) => (midday(i) ? -10 * k : evening(i) ? 100 * k + d : 50 * k), files = {};
const year = (r, s, values, a_day = 288) => { files[`fives/${r}/${s}/2026.json`] = { region: r, series: s, days: D, a_day, values }; };
["nsw", "qld", "sa", "tas", "vic"].forEach((r, k) => {
  year(r, "price", per(price(k + 1))); year(r, "demand", per(() => 1000 * (k + 1))); year(r, "wind", per((d, i) => (evening(i) ? 0 : 120))); year(r, "coal", per(() => 300));
  year(r, "generation", per((d, i) => 300 + (evening(i) ? 0 : 120) + (midday(i) ? 180 : 0))); year(r, "rooftop", half((d, h) => (h >= 24 && h < 28 ? 180 : 0)), 48);
  const day = (n) => ({ price: Array.from({ length: 288 }, (_, i) => (i < n ? 7 : null)), demand: Array.from({ length: 288 }, (_, i) => (i < n ? 500 : null)), output: { coal: Array.from({ length: 288 }, (_, i) => (i < n ? 1 : null)) } });
  files[`day/${r}/2026-12-25.json`] = day(288); files[`live/day/${r}/2026-12-26.json`] = day(12);
});
year("nem", "price", per(() => 60)); year("nem", "coal", per(() => 1500)); year("nem", "generation", per((d, i) => 5 * (300 + (evening(i) ? 0 : 120) + (midday(i) ? 180 : 0))));
files["fives/link/nsw1-qld1/2026.json"] = { link: "nsw1-qld1", from: "nsw", to: "qld", days: D, a_day: 288, flow: per((d, i) => (evening(i) ? 200 : -100)), at_limit: per((d, i) => (evening(i) ? 1 : 0)) };
files["bids/units.json"] = { units: { "bat-1": { duid: "BAT1", station: "Big Battery", region: "SA1", type: "BIDIRECTIONAL" } } };
files["fives/unit/bat-1/2026-12.json"] = { unit: "BAT1", kind: "bidirectional", first_day: "2026-12-01", days: 25, a_day: 288, values: Array.from({ length: 25 * 288 }, (_, k) => (k >= 24 * 288 ? null : midday(k % 288) ? -60 : evening(k % 288) ? 40 : 0)) };   // the 25th there, but empty
files["units/output/sa/2026-12-25.json"] = { about: { BAT1: { kind: "bidirectional" } }, units: { BAT1: Array.from({ length: 288 }, () => -12) } };
// 30 September and 1 October 2021: a price of 600 in the last 5 minutes of each half hour and 0 before it, and wind only then. Three
// gaps on 1 October, and all of 2 October missing before 3 October.
const y21 = (f, n = 276) => { const v = []; for (let d = 0; d < n; d++) for (let i = 0; i < 288; i++) v.push(d < 272 ? null : f(d - 272, i)); return v; };
files["fives/nsw/price/2021.json"] = { days: 276, a_day: 288, values: y21((d, i) => (d === 2 || (d === 1 && i < 3) ? null : i % 6 === 5 ? 600 : 0)) };
files["fives/nsw/wind/2021.json"] = { days: 276, a_day: 288, values: y21((d, i) => (i % 6 === 5 ? 120 : 0)) };
files["status.json"] = { latest_day: "2026-12-25" };
const get = async (k) => (files[k] ? { text: async () => JSON.stringify(files[k]), json: async () => files[k], size: 1 } : null), env = { SITE: { get, head: get } }, now = Date.parse("2026-12-25T15:02:00Z");
const call = (n, a) => runTool(env, n, a, now, null), ask = async (a) => { const r = await call("interval_stats", a), b = r.structuredContent || JSON.parse(r.content[0].text); return b.error ? { error: b.error } : b.answer; }, out = {};
out.evening = await ask({ measure: "price", region: "qld", from: "2026-12-01", to: "2026-12-24", hours: "17:00-20:00" });
out.minutes = [await ask({ measure: "price", region: "qld", from: "2026-12-01 16:58", to: "2026-12-01 20:03" }), await ask({ measure: "price", region: "qld", from: "2026-12-01 16:55", to: "2026-12-01 20:00" })];
out.settled = await Promise.all(["2021-09-30", "2021-10-01"].map((d) => ask({ measure: "price", region: "nsw", from: d, to: d, weighted_by: "wind" })));
out.gaps = await ask({ measure: "price", region: "nsw", from: "2021-09-30", to: "2021-10-03" });
out.weekend = await ask({ measure: "price", region: "qld", from: "2026-12-01", to: "2026-12-13", hours: "5pm-8pm", days: "weekends" });
out.negative = await ask({ measure: "price", region: "all", from: "2026-12-01", to: "2026-12-10", only_when: "price < 0", at_least_hours_a_day: 2 });
out.share = await ask({ measure: "coal share", from: "2026-12-01", to: "2026-12-10" });
out.received = await ask({ measure: "price", region: "nsw", from: "2026-12-01", to: "2026-12-01", weighted_by: "wind", daily_hours: 2 });
out.flow = await ask({ measure: "flow, at_limit", link: "QNI", towards: "qld", from: "2026-12-01", to: "2026-12-01" });
out.when = await ask({ measure: "price", region: "nsw", from: "2026-12-01", to: "2026-12-03", only_when: "flow qni towards qld > 0" });
out.days = await ask({ measure: "price", region: "nsw", from: "2026-12-01", to: "2026-12-24", only_days_when: "average price 17:00-20:00 >= 120" });
out.top = await ask({ measure: "price, output", unit: "Big Battery", region: "sa", from: "2026-12-01", to: "2026-12-24", top: "2 highest price", top_by: "hour" });
out.battery = await ask({ measure: "charged, sold", unit: "Big Battery", from: "2026-12-01", to: "2026-12-01" });
out.hours = await ask({ measure: "price", region: "nsw", from: "2026-12-01", to: "2026-12-02", group_by: "hour", sort: "highest", limit: 1 });
out.live = await ask({ measure: "price", region: "nsw", from: "2026-12-25" , to: "2026-12-26" });
out.since = await ask({ measure: "price", region: "nsw", from: "2026-12-25 23:00" });
out.limit = await ask({ measure: "at_limit", link: "QNI", from: "2026-12-01", to: "2026-12-01", only_when: "coal share of demand nsw > 10" });
out.daily = await ask({ measure: "price", region: "nsw", from: "2026-12-01", to: "2026-12-24", top: "3 highest price", top_by: "one_a_day" });
out.sunday = await ask({ measure: "price", region: "nsw", from: "2026-12-01", to: "2026-12-14", days: "sundays" });
out.gap = await ask({ measure: "price", region: "nsw", from: "2026-12-01", to: "2026-12-01", only_when: "price_gap nsw qld > 5" });
out.apart = await ask({ measure: "price", region: "nsw", from: "2026-12-01", to: "2026-12-01", only_when: "price_gap_either_way nsw qld > 20" });
out.span = await ask({ measure: "price", region: "nsw", from: "2026-12-01 04:00", to: "2026-12-02 04:00" });
out.nem = await ask({ measure: "price", region: "nem", from: "2026-12-01" });
out.nemWhen = (await ask({ measure: "price", region: "nem", from: "2026-12-01", only_when: "price < 0" })).error;
const { measuredBattery } = await import(process.argv[1].replace("mcp.js", "bot.js"));
out.measured = (await measuredBattery("batteries", { answer: { battery: "Big Battery", region: "South Australia", from: "2026-12-01", to: "2026-12-02", whole_period: { sold_mwh: 1, frequency_income: 5 }, rows: [] } }, call)).answer;
out.newest = await ask({ measure: "charged, sold", unit: "Big Battery", from: "2026-12-24", to: "2026-12-26" });
out.weigh = [(await ask({ measure: "price", region: "qld", from: "2026-12", weighted_by: "demand" })).error, (await ask({ measure: "price", region: "qld", from: "2026-12-01", to: "2026-12-02", hours: "17:00-20:00", weighted_by: "demand" })).rows[0]];
out.bad = []; for (const a of [{ measure: "vibes" }, { measure: "price", hours: "evening" }, { measure: "price", only_when: "sunny" }, { measure: "output" }, { measure: "net_imports", region: "nem" }]) out.bad.push((await ask({ from: "2026-12-01", ...a })).error);
const c = await chartStats({ kind: "bars", inputs: { measure: "price", region: "nsw, qld", from: "2026-12-01", to: "2026-12-04", group_by: "day" }, title: "Prices <b>" }, call);
out.chart = { bars: (c.chart.svg.match(/<rect /g) || []).length, alt: c.chart.alt, rows: c.answer.rows.length, bad: (await chartStats({ kind: "bars", plot: "vibes", inputs: { measure: "price", region: "nsw", from: "2026-12-01" } }, call)).error };
// A scatter's dots: two measures side by side for each hour, day or 5 minutes kept, from a source of its own that the MCP server doesn't offer.
const dots = async (inputs) => { const r = await chartStats({ kind: "scatter", inputs: { region: "nsw", from: "2026-12-01", to: "2026-12-10", ...inputs } }, call); return r.error ? { error: r.error } : { n: r.answer.dots, corr: r.answer.correlation, shows: r.answer.shows, quarters: r.answer.quarters, high: r.answer.highest_price }; };
out.scatter = { hours: await dots({ measure: "wind, price", group_by: "each_hour", hours: "12:00-14:00, 17:00-20:00" }), days: await dots({ measure: "wind share, price", group_by: "day", to: "2026-12-24" }), all: await dots({ measure: "wind, price" }), when: await dots({ measure: "wind, price", group_by: "each_hour", only_when: "price < 0", days: "weekdays" }),
  bad: [(await dots({ measure: "price" })).error, (await dots({ measure: "wind, price", region: "nsw, qld" })).error, (await dots({ measure: "wind, price", group_by: "month" })).error, (await dots({ measure: "wind, price", colour: "red" })).error] };
const { toolList } = await import(process.argv[1]); out.offered = toolList().some((t) => t.name === "interval_pairs");
const two = await chartStats({ kind: "lines", inputs: { measure: "price, demand", region: "nsw", from: "2026-12-01", to: "2026-12-04", group_by: "hour" } }, call), three = await chartStats({ kind: "bars", inputs: { measure: "price, demand, coal share", region: "nsw", from: "2026-12-01", to: "2026-12-04", group_by: "day" } }, call);
out.two = { svg: two.chart.svg, plotted: two.answer.plotted, shows: two.answer.shows }; out.three = three.error;
const { drawTable } = await import(process.argv[1].replace("mcp.js", "bottable.js")), t = await drawTable({ tool: "interval_stats", inputs: { measure: "price, demand", region: "all", from: "2026-12-01", to: "2026-12-04", hours: "17:00-20:00" }, columns: ["highest_price", "average_mw"] }, call); out.table = { svg: t.chart.svg, rows: t.answer.rows.slice(0, 2) };
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't here")
class IntervalStats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata" / "src" / "mcp.js").as_uri()], capture_output=True, text=True, timeout=120)
        assert run.returncode == 0, run.stderr[-3000:]
        cls.out = json.loads(run.stdout.strip().splitlines()[-1])

    def row(self, k, i=0):
        return self.out[k]["rows"][i]

    def test_hours_and_days(self):
        r = self.row("evening")
        self.assertEqual((r["average_price"], r["hours"], r["days"], r["highest_price"], r["highest_at"]), (211.5, 72, 24, 223, "2026-12-24 17:05"))
        self.assertEqual((self.row("weekend")["average_price"], self.row("weekend")["days"]), (208, 4), "5, 6, 12 and 13 December")
        self.assertEqual((self.out["hours"]["rows"][0]["period"], self.out["hours"]["rows_in_all"]), ("17:00-18:00", 24))

    def test_only_when(self):
        rows = self.out["negative"]["rows"]
        self.assertEqual([(r["region"], r["hours"], r["average_price"], r["share_of_time_pct"], r["days_with_at_least_those_hours"]) for r in rows][:2],
                         [("New South Wales", 20, -10, 8.3, 10), ("Queensland", 20, -20, 8.3, 10)])
        before, after = (x["rows"][0] for x in self.out["settled"])
        self.assertEqual((before["average_price"], before["weighted_average"], after["weighted_average"]), (100, 100, 600), "energy was paid the half hour's average until 1 October 2021")
        self.assertTrue("half hour" in before["settled"] and "settled" not in after)
        self.assertNotIn("missing", before)
        self.assertEqual(after["missing"], "3 5-minute intervals in this time have no figure, and are left out")
        self.assertIn("291 5-minute intervals", self.out["gaps"]["rows"][0]["missing"])
        one, two = self.out["minutes"]
        self.assertEqual((one["rows"], one["from"], one["to"]), (two["rows"], "2026-12-01 16:55", "2026-12-01 20:00"), "a time between two readings is taken as the reading before")
        self.assertEqual(self.out["negative"]["longest_runs"][0], {"region": "New South Wales", "longest_run_hours": 2, "from": "2026-12-01 12:00", "to": "2026-12-01 14:00", "separate_runs": 10, "average_run_hours": 2})
        self.assertEqual((self.row("when")["average_price"], self.row("when")["hours"]), (101, 9))
        self.assertEqual(self.row("days")["days"], 4, "the evenings of 21 to 24 December")

    def test_shares_weights_and_flows(self):
        self.assertEqual(self.row("share")["share_pct"], round(100 * 300 * 24 / (300 * 24 + 120 * 21 + 180 * 2), 1), "energy added up, then divided")
        r = self.row("received")
        self.assertEqual((r["weighted_average"], r["average_daily_gap"]), (round((50 * 19 - 10 * 2) / 21, 2), 110))
        f, limit = self.out["flow"]["rows"]
        self.assertEqual((f["towards"], f["energy_towards_mwh"], f["energy_away_mwh"], f["hours_towards"], limit["hours_at_limit"]), ("Queensland", 600, 2100, 3, 3))
        sold, charged = self.row("battery", 1), self.row("battery", 0)
        self.assertEqual((charged["energy_mwh"], sold["energy_mwh"], sold["station"]), (120, 120, "Big Battery"))

    def test_the_highest_and_what_else(self):
        top = self.out["top"]["top"][0]["listed"]
        self.assertEqual(top[0], {"interval_ending": "2026-12-24 18:00", "value": 323, "price": 323, "output_mw": 40})

    def test_one_a_day_named_days_and_limits_each_way(self):
        self.assertEqual([x["interval_ending"] for x in self.out["daily"]["top"][0]["listed"]], ["2026-12-24 17:05", "2026-12-23 17:05", "2026-12-22 17:05"])
        self.assertEqual(self.row("sunday")["days"], 2)
        self.assertEqual({k: v for k, v in self.row("limit").items() if "limit" in k}, {"hours_at_limit": 3, "hours_at_limit_towards_qld": 3, "hours_at_limit_towards_nsw": 0, "share_of_time_at_limit_pct": 12.5})
        self.assertEqual(self.out["limit"]["counted_only_when"], ["coal as a percentage of demand in New South Wales above 10"])

    def test_from_one_time_to_another(self):
        self.assertEqual((self.out["span"]["from"], self.out["span"]["to"], self.row("span")["days"]), ("2026-12-01 04:00", "2026-12-02 04:00", 2))
        self.assertEqual(self.row("span")["average_price"], round((50 * 19 - 10 * 2 + 100 * 3) / 24, 2))

    def test_the_nem_has_no_price_of_its_own(self):
        r = self.row("nem")
        self.assertEqual((r["average_price"], "lowest_price" in r, "five states" in r["this_is"]), (60, False, True))
        self.assertIn("each state has one", self.out["nemWhen"])

    def test_a_battery_as_measured(self):
        self.assertEqual(self.out["measured"]["measured"], {"discharged_mwh": 240, "charged_mwh": 240, "average_price_received": 300.5, "average_price_paid": -30, "energy_market_earnings": 79320})
        self.assertEqual((self.out["measured"]["frequency_income"], "rows" in self.out["measured"]), (5, False))

    def test_a_units_newest_days(self):
        charged, sold = self.out["newest"]["rows"]
        self.assertEqual((charged["energy_mwh"], sold["energy_mwh"]), (120 + 288, 120), "the 24th from the month's file, the 25th from its day's")
        self.assertEqual(charged["part_of_period"], "2026-12-24 to 2026-12-25 only", "nothing yet for the 26th, and it says so")

    def test_one_way_to_weight_by_demand(self):
        self.assertIn("prices tool", self.out["weigh"][0])
        self.assertIn("scheduled demand", self.out["weigh"][1]["weighted_by"])

    def test_a_gap_one_way_and_either_way(self):
        self.assertEqual((self.row("gap")["hours"], self.row("apart")["hours"]), (2, 22), "NSW is dearer by $10 at midday, and cheaper by $50 or more the rest of the day")
        self.assertIn("one way only", self.out["gap"]["counted_only_when"][0])

    def test_the_newest_days(self):
        self.assertEqual((self.row("live")["average_price"], self.row("live")["intervals"], self.out["live"]["to"]), (7, 300, "2026-12-26 (so far)"))
        self.assertEqual(self.row("since")["intervals"], 24)

    def test_what_it_cannot_read_is_said(self):
        for said, words in zip(self.out["bad"], ("doesn't start with a measure", "hours are spans", "doesn't start with a measure", "name it in unit", "for one state")):
            self.assertIn(words, said)

    def test_a_chart_of_it(self):
        c = self.out["chart"]
        self.assertEqual((c["bars"], c["rows"]), (1 + 8 + 2, 8), "the background, a bar a day for each state, and the key")
        self.assertTrue(c["alt"].startswith("Prices b. 1 to 4 December 2026"), c["alt"])
        self.assertIn("no vibes", c["bad"])

    def test_a_scatter_of_two_measures(self):
        s = self.out["scatter"]
        self.assertEqual((s["hours"]["n"], s["hours"]["corr"], s["hours"]["high"]), (50, -1, 109), "2 + 3 hours a day for 10 days; no wind in the dear evenings, and wind at midday")
        self.assertEqual((s["days"]["n"], s["all"]["n"]), (24, 2880))
        self.assertIn("The bigger the dot, the more 5-minute intervals", s["all"]["shows"])
        self.assertEqual(s["when"]["n"], 16, "2 hours below zero on each of 8 weekdays")
        self.assertIn("Only when price below $0", s["when"]["shows"])
        for said, words in zip(s["bad"], ("Give two measures", "one state", "each_hour or day", "Unknown argument")):
            self.assertIn(words, said)
        self.assertFalse(self.out["offered"], "for this Worker's own pictures: not a tool of the MCP server")

    def test_two_units_are_two_charts_and_never_two_scales(self):
        t = self.out["two"]
        self.assertTrue("Price, $/MWh" in t["svg"] and "Demand, MW" in t["svg"])
        self.assertEqual(t["plotted"], "average_price, average_mw")
        self.assertIn("one above the other", t["shows"])
        self.assertIn("3 different units", self.out["three"])

    def test_a_table_of_it(self):
        svg = self.out["table"]["svg"]
        for words in (">New South Wales<", ">Highest price<", ">Average demand<", ">$103<", ">1,000<", ">$503<", ">5,000<"):
            self.assertIn(words, svg)
        self.assertEqual(self.out["table"]["rows"][0]["highest_price"], 103)


if __name__ == "__main__":
    unittest.main()
