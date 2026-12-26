"""The MCP server's interval_stats (nemdata/src/more/interval_stats.js) and its chart, on made-up figures."""
import json
import shutil
import statistics
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = r"""
const { runTool } = await import(process.argv[1]), { chartStats } = await import(process.argv[1].replace("mcp.js", "botstats.js")), { twoScales } = await import(process.argv[1].replace("mcp.js", "botchart.js"));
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
out.medians = [await ask({ measure: "price, demand", region: "nsw, qld", from: "2026-12-01", to: "2026-12-04", group_by: "day" }), await ask({ measure: "price", region: "nsw", from: "2026-12-01", to: "2026-12-04", group_by: "hour" })];
out.first = [await ask({ measure: "price", region: "nsw", from: "2026-12", only_when: "price > 105" }), await ask({ measure: "price", region: "nsw", from: "2026-12", only_days_when: "highest price > 105", group_by: "day" }), await ask({ measure: "price", region: "nsw", from: "2026", only_days_when: "highest price > 105", group_by: "day" }), await ask({ measure: "price", region: "nsw", from: "2026", group_by: "day" })];
out.top = await ask({ measure: "price, output", unit: "Big Battery", region: "sa", from: "2026-12-01", to: "2026-12-24", top: "2 highest price", top_by: "hour" });
out.battery = await ask({ measure: "charged, sold", unit: "Big Battery", from: "2026-12-01", to: "2026-12-01" });
out.hours = await ask({ measure: "price", region: "nsw", from: "2026-12-01", to: "2026-12-02", group_by: "hour", sort: "highest", limit: 1 });
out.live = await ask({ measure: "price", region: "nsw", from: "2026-12-25" , to: "2026-12-26" });
out.level = (await ask({ measure: "price", region: "qld", from: "2026-12-01", to: "2026-12-24", hours: "17:00-20:00", top: "3 highest price" })).top[0]; out.weeks = await ask({ measure: "price", region: "nsw", from: "2026-12-01", to: "2026-12-20", group_by: "week" });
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
const byWeek = [], w = await chartStats({ kind: "lines", inputs: { measure: "price", region: "all", from: "2025-07", to: "2026-12-20", group_by: "week" } }, async (n, a) => { byWeek.push([a.from, a.to]); return call(n, a); });
out.chartWeeks = w.error || { asked: byWeek, points: w.answer.rows.length, whole: w.answer.whole_period, rows: w.answer.rows, alt: w.chart.alt, svg: w.chart.svg };
out.chart = { bars: (c.chart.svg.match(/<rect /g) || []).length, alt: c.chart.alt, rows: c.answer.rows.length, bad: (await chartStats({ kind: "bars", plot: "vibes", inputs: { measure: "price", region: "nsw", from: "2026-12-01" } }, call)).error };
// A scatter's dots: two measures side by side for each hour, day or 5 minutes kept, from a source of its own that the MCP server doesn't offer.
const dots = async (inputs) => { const r = await chartStats({ kind: "scatter", inputs: { region: "nsw", from: "2026-12-01", to: "2026-12-10", ...inputs } }, call); return r.error ? { error: r.error } : { n: r.answer.dots, corr: r.answer.correlation, shows: r.answer.shows, quarters: r.answer.quarters, high: r.answer.highest_price }; };
out.scatter = { hours: await dots({ measure: "wind, price", group_by: "each_hour", hours: "12:00-14:00, 17:00-20:00" }), days: await dots({ measure: "wind share, price", group_by: "day", to: "2026-12-24" }), all: await dots({ measure: "wind, price" }), when: await dots({ measure: "wind, price", group_by: "each_hour", only_when: "price < 0", days: "weekdays" }),
  bad: [(await dots({ measure: "price" })).error, (await dots({ measure: "wind, price", region: "nsw, qld" })).error, (await dots({ measure: "wind, price", group_by: "month" })).error, (await dots({ measure: "wind, price", colour: "red" })).error] };
const { toolList } = await import(process.argv[1]); out.offered = toolList().some((t) => t.name === "interval_pairs");
const two = await chartStats({ kind: "lines", inputs: { measure: "price, demand", region: "nsw", from: "2026-12-01", to: "2026-12-04", group_by: "hour" }, separate: true }, call), three = await chartStats({ kind: "bars", inputs: { measure: "price, demand, coal share", region: "nsw", from: "2026-12-01", to: "2026-12-04", group_by: "day" } }, call);
const both = await chartStats({ kind: "lines", inputs: { measure: "price, demand", region: "nsw", from: "2026-12-01", to: "2026-12-04", group_by: "day" } }, call), mixed = await chartStats({ kind: "bars", inputs: { measure: "price, demand", region: "nsw", from: "2026-12-01", to: "2026-12-04", group_by: "day" } }, call), many = await chartStats({ kind: "lines", inputs: { measure: "price, demand", region: "nsw, qld", from: "2026-12-01", to: "2026-12-04", group_by: "day" } }, call);
out.scales = [both, mixed, many].map((x) => ({ svg: x.chart.svg, shows: x.answer.shows })); out.twoScales = [[[0, 6200], [0, 340]], [[0, 1470], [-13, 113]], [[-61, 59], [0, 510]], [[0, 0], [0, 5]]].map((x) => { const s = twoScales(...x); return s.map((q, i) => ({ ys: q.ys, zero: q.y(0), fits: q.ys[0] <= x[i][0] && q.ys.at(-1) >= x[i][1], top: q.y(q.ys.at(-1)) })); });
{ const asked = [], long = await chartStats({ kind: "lines", inputs: { measure: "coal, price", region: "vic", from: "2010-11", to: "2026-12", group_by: "month" } }, async (n, a) => { asked.push([a.from, a.to, a.group_by]); const at = []; for (let y = +a.from.slice(0, 4), m = +a.from.slice(5, 7); `${y}-${String(m).padStart(2, "0")}` <= a.to.slice(0, 7); m++) { if (m > 12) { m = 1; y++; } at.push(`${y}-${String(m).padStart(2, "0")}`); } return { structuredContent: { answer: { from: a.from, to: a.to, group_by: a.group_by, rows: a.group_by === "none" ? [] : ["coal", "price"].flatMap((measure) => at.map((period) => ({ region: "Victoria", measure, period, [measure === "coal" ? "average_mw" : "average_price"]: 50 }))) } } }; });
  out.longMonths = { asked, error: long.error || null, shows: long.answer && long.answer.shows }; }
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

    def test_two_scales_on_one_chart(self):
        lines, bars, many = self.out["scales"]
        for x in (lines, bars):
            self.assertIn("One chart with two scales. Left: Price. Right: Demand", x["shows"])
            self.assertIn("$/MWh (left)", x["svg"])
            self.assertIn("MW (right)", x["svg"])
        self.assertIn("Daily averages", lines["shows"])
        self.assertIn("one above the other", many["shows"], "two states' prices and demands are too many lines for one")
        for pair in self.out["twoScales"]:
            a, b = pair
            self.assertEqual((a["zero"], len(a["ys"]), a["top"]), (b["zero"], len(b["ys"]), b["top"]), "the same zero and lines across")
            self.assertTrue(a["fits"] and b["fits"], pair)

    def test_many_months_are_asked_for_in_pieces(self):
        long = self.out["longMonths"]
        self.assertIsNone(long["error"])
        self.assertEqual(long["asked"], [["2010-11-01", "2019-02-28", "month"], ["2019-03-01", "2026-12-31", "month"], ["2010-11", "2026-12", "none"]])

    def test_medians_of_the_days(self):
        days, hours = self.out["medians"]
        self.assertEqual(len(days["whole_period"]), 4)
        for whole in days["whole_period"]:
            mine = [r for r in days["rows"] if (r["region"], r["measure"]) == (whole["region"], whole["measure"])]
            self.assertEqual(len(mine), 4)
            self.assertIn("average_price" if whole["measure"] == "price" else "average_mw", whole["medians_of_the_days"])
            for k, v in whole["medians_of_the_days"].items():
                self.assertAlmostEqual(v, statistics.median(r[k] for r in mine), delta=0.0051)
        self.assertNotIn("medians_of_the_days", hours["whole_period"][0], "only days have a middle day")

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

    def test_the_first_time_and_the_days_that_match(self):
        when, few, year, all_days = self.out["first"]
        self.assertEqual((when["rows"][0]["first_at"], when["rows"][0]["last_at"]), ("2026-12-07 17:05", "2026-12-24 20:00"), "100 on the 1st, and 1 more a day")
        self.assertEqual((few["whole_period"][0]["first_day"], few["whole_period"][0]["last_day"], few["whole_period"][0]["days"]), ("2026-12-07", "2026-12-24", 18))
        self.assertEqual((len(year["rows"]), year["rows"][0]["period"]), (18, "2026-12-07"), "a whole year asked, with room for the days that match")
        self.assertIn("342 more, left out", year["rows_with_nothing_counted"])
        self.assertIn("That is 360 rows", all_days["error"], "with nothing to match, every day is a row")
        self.assertNotIn("first_at", self.row("evening"))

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

    def test_a_highest_price_reached_more_than_once(self):
        row = self.out["evening"]["rows"][0]
        self.assertEqual((row["highest_at"], row["intervals_at_highest"], row["intervals_at_lowest"]), ("2026-12-24 17:05", 36, 36), "the first is given, with how many there were")
        level = self.out["level"]
        self.assertEqual((len(level["listed"]), level["as_high_or_low_but_not_listed"]), (3, 33), "36 in all: a list of the highest few says how many more came level with its last")

    def test_by_week(self):
        rows = self.out["weeks"]["rows"]
        self.assertEqual([x["period"] for x in rows], ["week from 2026-11-30", "week from 2026-12-07", "week from 2026-12-14"], "Monday to Sunday")
        self.assertEqual([(x["days"], x.get("part_of_period")) for x in rows], [(6, "2026-12-01 to 2026-12-06 only"), (7, None), (7, None)])

    def test_a_chart_by_week_is_asked_for_a_piece_at_a_time(self):
        c = self.out["chartWeeks"]
        self.assertIsInstance(c, dict, c)
        self.assertEqual(c["asked"][0], ["2025-07-01", "2026-04-05"], "40 weeks of five states, each piece ending on a Sunday")
        self.assertEqual(c["asked"][1:], [["2026-04-06", "2026-12-20"], ["2025-07", "2026-12-20"]], "and the whole time by itself, last")
        self.assertEqual({x["period"] for x in c["whole"]}, {"whole period"})
        self.assertFalse(any("average_of_average_price" in x for x in c["rows"]), "never an average of the weeks' averages")
        self.assertIn("Weeks are Monday to Sunday", c["alt"])
        self.assertRegex(c["svg"], r">\d{1,2} [A-Z][a-z]{2} 2026<")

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


MORE = r"""
const { runTool } = await import(process.argv[1]), { chartStats } = await import(process.argv[1].replace("mcp.js", "botstats.js"));
// Sydney is 20 degrees but for the hour to 3 pm, which is 22, 27, 32 or 37 in turn. On weekdays NSW's demand peaks at 5 pm at 5,000 MW
// and 100 for each degree of that, and is lower the rest of a hot day; at weekends, and from March to November, it does neither.
const files = {}, day = (y, d) => new Date(Date.UTC(y, 0, 1 + d)), hot = (d) => 22 + 5 * (d % 4), per = (days, f, n = 288) => { const v = []; for (let d = 0; d < days; d++) for (let i = 0; i < n; i++) v.push(f(d, i)); return v; };
const summer = (y, d) => [0, 1, 11].includes(day(y, d).getUTCMonth()) && day(y, d).getUTCDay() % 6 !== 0;
for (const [y, days, known] of [[2025, 365, 365], [2026, 359, 353]]) {
  files[`fives/nsw/demand/${y}.json`] = { days, a_day: 288, values: per(days, (d, i) => (!summer(y, d) ? (i === 203 ? 20000 - 100 * hot(d) : 100) : i === 203 ? 5000 + 100 * hot(d) : 4000 - 10 * hot(d))) };
  files[`fives/nsw/price/${y}.json`] = { days, a_day: 288, values: per(days, (d) => (hot(d) === 37 ? 200 : 50)) };
  files[`weather/nsw/${y}.json`] = { place: "Sydney Olympic Park", first_day: `${y}-01-01`, last_day: day(y, known - 1).toISOString().slice(0, 10), days: known, hourly: per(known, (d, h) => (h === 14 ? hot(d) : 20), 24), source: "ERA5", credit: "Weather data by Open-Meteo.com", note: "A weather model's estimate." };
}
files["fives/nsw/generation/2026.json"] = files["fives/nsw/demand/2026.json"];
files["live/day/nsw/2026-12-26.json"] = { price: Array(288).fill(50).fill(null, 12), demand: Array(288).fill(100).fill(null, 12) };
files["weather/vic/2026.json"] = { ...files["weather/nsw/2026.json"], place: undefined };
// South Australia: the raise 6 second price is $150 for the first hour of each day of December and $2 after it, with a gap on the 3rd and
// the last 10 minutes of the 24th not in yet; the 24th to 26th, as first published, are $300.
const NAMES = ["raise_1_second", "raise_6_second", "raise_60_second", "raise_5_minute", "raise_regulation", "lower_1_second", "lower_6_second", "lower_60_second", "lower_5_minute", "lower_regulation"];
const month = (first_day, days, given) => ({ first_day, days, prices: Object.fromEntries(NAMES.map((k) => [k, given[k] || Array(days * 288).fill(1)])) });
files["frequency/sa/2026-12.json"] = month("2026-12-01", 24, { raise_6_second: per(24, (d, i) => ((d === 2 && i > 280) || (d === 23 && i > 285) ? null : i < 12 ? 150 : 2)), lower_regulation: per(24, (d) => d + 1) });
files["frequency/sa/2026-11.json"] = month("2026-11-01", 30, { raise_6_second: per(30, () => 9), lower_regulation: per(30, (d) => 0.5) });
files["frequency/sa/2024-08.json"] = month("2024-08-01", 31, { raise_1_second: per(31, () => 5) });
files["_collect/fcas/2026-12-24.json"] = files["_collect/fcas/2026-12-25.json"] = { regions: { sa: NAMES.map(() => Array(288).fill(300)) } };
files["_collect/fcas/2026-12-26.json"] = { regions: { sa: NAMES.map(() => Array.from({ length: 288 }, (_, i) => (i < 12 ? 300 : null))) } };
files["fives/sa/price/2026.json"] = { days: 358, a_day: 288, values: per(358, (d, i) => (i < 12 ? 500 : 50)) };
const asked = [], get = async (k) => { asked.push(k); return files[k] ? { text: async () => JSON.stringify(files[k]), json: async () => files[k], size: 1 } : null; }, env = { SITE: { get, head: get } }, now = Date.parse("2026-12-25T15:02:00Z");
const call = (n, a) => runTool(env, n, a, now, null), whole = async (a) => { const r = await call("interval_stats", a); return r.structuredContent || JSON.parse(r.content[0].text); }, ask = async (a) => { const b = await whole(a); return b.error ? { error: b.error } : b.answer; }, out = {};
out.service = await ask({ measure: "raise 6 second price", region: "sa", from: "2026-12", only_when: "raise_6_second > $100/MW" });
out.serviceAll = await ask({ measure: "raise_6_second", region: "sa", from: "2026-12-01", to: "2026-12-24" });
out.when = await ask({ measure: "price", region: "sa", from: "2026-12-01", to: "2026-12-23", only_when: "raise 6 sec price sa was over $100" });
out.months = await ask({ measure: "lower regulation", region: "sa", from: "2026-11", to: "2026-12", group_by: "month" });
asked.length = 0; out.second = await ask({ measure: "raise_1_second", region: "sa", from: "2024-07", to: "2024-08" }); out.read = asked.filter((k) => k.startsWith("frequency/"));
out.refused = []; for (const a of [{ measure: "raise_6_second", region: "nem", from: "2026-12" }, { measure: "raise_1_second", region: "sa", from: "2024-01", to: "2024-06" }, { measure: "raise_6_second", region: "sa", from: "2010", to: "2026" }, { measure: "demand", from: "2026-12", compare_with: "highest temperature" },
  { measure: "price", region: "nsw", from: "2026", months: "13" }, { measure: "price", region: "nsw", from: "2026", months: "2026-01" }, { measure: "price", region: "nsw", from: "2026-06", to: "2026-08", months: "summer" }, { measure: "raise_6_second share", region: "sa", from: "2026-12" }]) out.refused.push((await ask(a)).error);
out.known = (await whole({ measure: "demand", region: "nsw", from: "2025-12", to: "2026-02", months: "12,1,2", days: "weekdays", compare_with: "highest temperature nsw" }));
out.seasons = await ask({ measure: "demand", region: "nsw", from: "2025", to: "2026", months: "summer", days: "weekdays", compare_with: "daily maximum temperature", group_by: "season" });
out.today = await ask({ measure: "price", region: "nsw", from: "2026-12-10", to: "2026-12-26", compare_with: "highest demand 16:00-18:00" });
out.sofar = await ask({ measure: "price", region: "nsw", from: "2026-12-24", to: "2026-12-26", compare_with: "highest demand" });
out.plain = await ask({ measure: "demand", region: "nsw", from: "2026-01", compare_with: "price nsw" });
out.total = await ask({ measure: "demand", region: "nsw", from: "2026-01", compare_with: "total generation nsw" });
out.hot = await ask({ measure: "price", region: "nsw", from: "2026-12", only_days_when: "highest temperature nsw > 35 degrees" });
out.hotToo = await ask({ measure: "price", region: "nsw", from: "2026-12", only_days_when: "temperature nsw at least 37" });
out.cold = await ask({ measure: "price", region: "nsw", from: "2026-12", only_days_when: "lowest temperature nsw < 20" });
out.degrees = await ask({ measure: "temperature", region: "nsw", from: "2026-12-01", to: "2026-12-04" });
out.late = [await ask({ measure: "temperature", region: "nsw", from: "2026-12-20", to: "2026-12-24" }), await ask({ measure: "price", region: "nsw", from: "2026-12-21", only_when: "temperature > 35" }), await ask({ measure: "price", region: "nsw", from: "2026-12-18", to: "2026-12-24", only_when: "temperature > 21" })];
out.hottest = [await ask({ measure: "temperature, demand", region: "nsw", from: "2026-12", top: "3 highest temperature nsw" }), await ask({ measure: "temperature", region: "nsw", from: "2026-12", top: "2 highest temperature nsw", top_by: "one_a_day" })];
out.early = await ask({ measure: "temperature", region: "vic", from: "2026-12-01", to: "2026-12-04" });
out.same = await Promise.all(["12,1,2", "Dec-Feb", "summer", "february, december, 1"].map(async (months) => (await ask({ measure: "price", region: "nsw", from: "2025", to: "2026", months })).rows[0]));
out.years = await ask({ measure: "price", region: "nsw", from: "2025-07", to: "2026", months: "1,2", group_by: "year" });
out.cut = await ask({ measure: "price", region: "nsw", from: "2026-01-10", to: "2026-12-24", months: "12,1,2", group_by: "season" });
out.run = await ask({ measure: "price", region: "nsw", from: "2026-01", to: "2026-12-10", months: "12,2", days: "weekdays", only_when: "demand nsw > 0" });
const { drawTable: drawn } = await import(process.argv[1].replace("mcp.js", "bottable.js")), words = async (more) => (await drawn({ tool: "interval_stats", inputs: { measure: "temperature", region: "nsw", from: "2026-12", top: "3 highest temperature nsw", ...more } }, call)).chart.svg.replace(/<[^>]*>/g, " ");
out.tables = [await words({}), await words({ top_by: "one_a_day" })];
const chart = async (inputs) => { const c = await chartStats({ kind: "bars", inputs }, call); return { svg: c.chart.svg, alt: c.chart.alt }; };
out.charts = [await chart({ measure: "raise_6_second", region: "sa", from: "2026-12-01", to: "2026-12-04", group_by: "day" }), await chart({ measure: "temperature", region: "nsw", from: "2026", to: "2026", months: "1,2", group_by: "month" })];
const { drawTable } = await import(process.argv[1].replace("mcp.js", "bottable.js"));
out.table = (await drawTable({ tool: "interval_stats", inputs: { measure: "raise_6_second, price", region: "sa", from: "2026-11", to: "2026-12", group_by: "month" } }, call)).chart.svg;
out.dots = (await chartStats({ kind: "scatter", inputs: { measure: "temperature, demand", region: "nsw", from: "2026-01", to: "2026-02", group_by: "day" } }, call)).chart.svg;
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't here")
class ServicesTemperaturesAndMonths(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--input-type=module", "-e", MORE, (ROOT / "nemdata" / "src" / "mcp.js").as_uri()], capture_output=True, text=True, timeout=120)
        assert run.returncode == 0, run.stderr[-3000:]
        cls.out = json.loads(run.stdout.strip().splitlines()[-1])

    def row(self, k, i=0):
        return self.out[k]["rows"][i]

    def test_a_frequency_services_price(self):
        r = self.row("service")
        self.assertEqual((r["measure"], r["hours"], r["days"], r["highest_price"], r["prices_are"]), ("raise_6_second", round(24 + 2 / 12 + 24 + 1, 2), 26, 300, "$/MW for an hour of the service"), "24 days of AEMO's records, then the figures as first published, which only fill what those lack")
        self.assertEqual(self.out["service"]["counted_only_when"], ["raise 6 second price above 100"])
        a = self.row("serviceAll")
        self.assertEqual((a["average_price"], a["missing"]), (round((24 * 12 * 150 + (24 * 276 - 9) * 2 + 2 * 300) / (24 * 288 - 7), 2), "7 5-minute intervals in this time have no figure, and are left out"), "a gap is a gap, not nought")
        self.assertEqual((self.row("when")["average_price"], self.row("when")["hours"]), (500, 23))
        self.assertEqual([(r["period"], r["highest_price"], r["average_price"]) for r in self.out["months"]["rows"]][0], ("2026-11", 0.5, 0.5))
        self.assertEqual(self.out["months"]["rows"][1]["highest_price"], 300)

    def test_the_1_second_services_begin_in_august_2024(self):
        self.assertEqual((self.row("second")["average_price"], self.row("second")["days"], self.row("second")["part_of_period"]), (5, 31, "2024-08-01 to 2024-08-31 only"))
        self.assertIn("1 August 2024", self.out["second"]["note_on_1_second"])
        self.assertEqual(self.out["read"], ["frequency/sa/2024-08.json"], "a month with none isn't read")

    def test_what_it_cannot_do_is_said(self):
        for said, words in zip(self.out["refused"], ("Each state has its own prices", "from 1 August 2024", "frequency_prices has each month's", "name the state, such as highest temperature nsw", "12,1,2 for summer", "the years in from and to", "None of those months", "has no share")):
            self.assertIn(words, said)

    def test_daily_peaks_beside_the_temperature(self):
        a = self.out["known"]["answer"]
        d = a["rows"][0]["day_by_day"]
        self.assertEqual((d["compared_with"], d["days"], d["correlation_of_daily_highest"], d["correlation_of_daily_average"]), ("the day's highest temperature in New South Wales", 65, 1, -1), "the weekdays from 1 December 2025 to 28 February 2026")
        self.assertEqual([(b["highest_temperature"], b["average_of_daily_highest_mw"]) for b in d["by_temperature"]], [("20 to under 25", 7200), ("25 to under 30", 7700), ("30 to under 35", 8200), ("35 to under 40", 8700)])
        self.assertEqual((sum(b["days"] for b in d["by_temperature"]), d["by_temperature"][3]["average_of_daily_average_mw"]), (65, round((287 * 3630 + 8700) / 288, 2)))
        self.assertEqual((a["cities"], a["weather_source"], a["weather_credit"], a["months_counted"], a["days_counted"]), ({"New South Wales": "Sydney Olympic Park"}, "ERA5", "Weather data by Open-Meteo.com", "December, January, February", "weekdays"))
        self.assertNotIn("temperatures_run_to", a)
        self.assertIn("weather model's estimate", self.out["known"]["note"])
        self.assertIn("day_by_day", self.out["known"]["definitions"])

    def test_day_by_day_for_each_season_and_other_measures(self):
        rows = self.out["seasons"]["rows"]
        self.assertEqual([(r["period"], r["day_by_day"]["days"], r["day_by_day"]["correlation_of_daily_highest"]) for r in rows], [("summer 2024-25", 43, 1), ("summer 2025-26", 65, 1), ("summer 2026-27", 14, 1)], "temperatures run to 19 December 2026")
        self.assertEqual([r.get("part_of_period") for r in rows], ["2025-01-01 to 2025-02-28 only", None, "2026-12-01 to 2026-12-25 only"], "a summer cut short says so, weekdays or not")
        self.assertTrue("by_temperature" not in rows[0]["day_by_day"] and "by_temperature" in self.out["seasons"]["whole_period"][0]["day_by_day"])
        self.assertEqual(self.out["seasons"]["temperatures_run_to"], "2026-12-19")
        d = self.row("today")["day_by_day"]
        self.assertEqual((d["compared_with"], d["days"]), ("the day's highest demand in New South Wales, 16:00-18:00", 16), "10 to 25 December")
        self.assertEqual((self.row("sofar")["days"], self.row("sofar")["day_by_day"]["days"]), (3, 2), "today isn't over")
        self.assertTrue("correlation" in self.row("plain") and "day_by_day" not in self.row("plain"), "without highest, lowest or average it's interval by interval, as before")
        self.assertEqual(self.row("total")["correlation"], 1, "total generation is a measure, not a day's total")

    def test_days_by_their_temperature(self):
        self.assertEqual((self.row("hot")["average_price"], self.row("hot")["days"], self.out["hot"]["counted_only_days_when"]), (200, 5, ["the day's highest temperature in New South Wales above 35"]))
        self.assertEqual((self.row("hotToo")["days"], self.row("cold")["days"]), (5, 0))
        self.assertEqual({k: v for k, v in self.row("degrees").items() if "temperature" in k or k == "highest_at"}, {"average_temperature": round((92 * 20 + 22 + 27 + 32 + 37) / 96, 1), "highest_temperature": 37, "highest_at": "2026-12-02 15:00", "lowest_temperature": 20})
        self.assertIn("Nothing on hand", self.out["early"]["error"], "a file from an earlier build isn't used")

    def test_temperatures_not_in_yet_and_the_hottest_hours(self):
        none, counted, partly = self.out["late"]
        self.assertTrue(all("run to 2026-12-19" in x["error"] for x in (none, counted)), "not nought hours")
        self.assertEqual((partly["rows"][0]["hours"], partly["temperatures_run_to"]), (2, "2026-12-19"))
        hours, days = (x["top"][0] for x in self.out["hottest"])
        self.assertEqual([(x["interval_ending"], x["temperature"]) for x in hours["listed"]], [("2026-12-02 15:00", 37), ("2026-12-06 15:00", 37), ("2026-12-10 15:00", 37)], "an hour each, named by its end")
        self.assertIn("hourly", hours["ranked"])
        self.assertEqual([x["interval_ending"] for x in days["listed"]], ["2026-12-02 15:00", "2026-12-06 15:00"])
        self.assertTrue("The 3 highest hours" in self.out["tables"][0] and "Each day's highest hour, for the 3 highest days" in self.out["tables"][1], self.out["tables"])

    def test_some_months_of_every_year(self):
        a, *rest = self.out["same"]
        self.assertEqual((a["days"], rest), (31 + 28 + 31 + 31 + 28 + 26, [a, a, a]))
        self.assertEqual([(r["period"], r["days"], "part_of_period" in r) for r in self.out["years"]["rows"]], [("2026", 59, False)], "no row for a year with none of those months, and nothing missing from one with all of them")
        self.assertEqual([(r["period"], r["part_of_period"]) for r in self.out["cut"]["rows"]], [("summer 2025-26", "2026-01-10 to 2026-02-28 only"), ("summer 2026-27", "2026-12-01 to 2026-12-24 only")])
        self.assertEqual((self.out["run"]["longest_runs"][0]["longest_run_hours"], self.out["run"]["longest_runs"][0]["separate_runs"]), (5 * 24, 6), "February isn't joined to December, nor one week to the next: a run is unbroken")

    def test_charts_of_them(self):
        service, degrees = self.out["charts"]
        self.assertTrue("$/MW<" in service["svg"] and "$/MWh" not in service["svg"] and "Data: AEMO<" in service["svg"])
        self.assertTrue(">Celsius<" in degrees["svg"] and "Open-Meteo" in degrees["svg"])
        self.assertIn("Only January, February", degrees["alt"])
        self.assertTrue(">Average raise 6 second price<" in self.out["table"] and ">$/MW<" in self.out["table"] and ">$/MWh<" in self.out["table"], "each price with its own unit")
        self.assertTrue("Temperature, Celsius" in self.out["dots"] and "Open-Meteo" in self.out["dots"])


FAULTS = r"""
const { runTool } = await import(process.argv[1]), { chartStats } = await import(process.argv[1].replace("mcp.js", "botstats.js"));
const files = {}, STATES = ["nsw", "qld", "sa", "tas", "vic"], fill = (days, f, n = 288) => { const v = []; for (let d = 0; d < days; d++) for (let i = 0; i < n; i++) v.push(f(d, i)); return v; };
const year = (r, s, y, days, f, a_day = 288) => { files[`fives/${r}/${s}/${y}.json`] = { region: r, series: s, days, a_day, values: fill(days, f, a_day), built_at: "2026-12-25" }; }, D = 359;   // to 25 December
// Each state's price is its number times 10, and all the wind is in the last two; the day's first hour has a price of its own.
STATES.forEach((r, k) => { year(r, "price", 2026, D, (d, i) => (i < 12 ? 100 + d : 10 * (k + 1))); year(r, "wind", 2026, D, () => (k < 3 ? 0 : 100 * (k - 2))); });
year("nem", "price", 2026, D, () => 30); year("nem", "wind", 2026, D, () => 300);
year("qld", "charging", 2026, D, () => -300); year("sa", "charging", 2026, D, () => -40);
files["bids/units.json"] = { units: { "pump1": { duid: "PUMP1", station: "Big Hydro", region: "QLD1", fuel: "hydro", type: "LOAD", first: "2009-07" }, "wd1": { duid: "WD1", station: "Western Hub", region: "QLD1", fuel: "solar", type: "GENERATOR" },
  "wdb1": { duid: "WDB1", station: "Western Hub Battery", region: "QLD1", fuel: "battery", type: "BIDIRECTIONAL" }, "wdbl1": { duid: "WDBL1", station: "Western Hub Battery", region: "QLD1", fuel: "other", type: "LOAD" }, "eb1": { duid: "EB1", station: "East Battery", region: "SA1", fuel: "battery", type: "BIDIRECTIONAL" }, "eb2": { duid: "EB2", station: "East Battery Two", region: "SA1", fuel: "battery", type: "BIDIRECTIONAL" } } };
const unit = (slug, kind, f) => { files[`fives/unit/${slug}/2026-10.json`] = { unit: slug, kind, first_day: "2026-10-01", days: 31, a_day: 288, values: fill(31, f) }; };
unit("pump1", "load", (d, i) => (i < 144 ? 100 : 0)); unit("wdb1", "bidirectional", (d, i) => (i < 144 ? -50 : 40)); unit("wd1", "generator", () => 500);
// South Australia takes 200 MW until noon and sends out 100 after it; Heywood carries 150 of it and Murraylink 50, then 60 and 40 back. Its demand is 1,000, but nought or less from noon to 1 pm.
year("sa", "net_imports", 2026, D, (d, i) => (i < 144 ? 200 : -100)); year("sa", "generation", 2026, D, () => 800); year("sa", "demand", 2026, D, (d, i) => (i >= 144 && i < 156 ? (i % 2 ? 0 : -20) : 1000));
const link = (id, f) => { files[`fives/link/${id}/2026.json`] = { link: id, days: D, a_day: 288, flow: fill(D, f), at_limit: fill(D, () => 0) }; };
link("v-sa", (d, i) => (i < 144 ? 150 : -60)); link("v-s-mnsp1", (d, i) => (i < 144 ? 50 : -40));
year("nsw", "solar", 2026, D, (d, i) => 10 * (i % 12)); year("nsw", "coal", 2026, D, () => 300); year("nsw", "generation", 2026, D, (d, i) => 1000 - 10 * (i % 12)); year("nsw", "emissions", 2026, D, (d, i) => 500 + (i % 12)); year("nsw", "sent_out", 2026, D, () => 1000);
year("nsw", "rooftop", 2026, D, (d, h) => h, 48); year("nsw", "demand", 2026, D, (d, i) => 5000 + d);
files["live/day/nsw/2026-12-26.json"] = { price: Array(288).fill(1).fill(null, 12), demand: Array(288).fill(1).fill(null, 12), output: {} };
// 30 September and 1 October 2021: $900 in the last 5 minutes of each half hour and nothing before it.
files["fives/nsw/price/2021.json"] = { days: 274, a_day: 288, values: fill(274, (d, i) => (i % 6 === 5 ? 900 : 0)) };
year("nsw", "wind", 2015, 365, () => 100); year("nsw", "generation", 2015, 365, () => 1000); year("nsw", "price", 2015, 365, () => 40);
year("tas", "demand", 2025, 365, (d, i) => (d === 364 && i === 287 ? 1000 : 500)); year("tas", "demand", 2026, D, (d, i) => (d === 30 && i === 100 ? 5000 : d === 0 && i === 0 ? 800 : 500 + (i % 7)));   // a step at midnight on New Year's Eve
// Victoria's coal is 300 of 1,000 MW, but on 28 October 100 of 1,000 and then of 100, and on the 29th 310 of 1,000; its emissions go the same way.
const odds = (d, i, k) => (d === 300 ? [100, i < 144 ? 1000 : 100] : d === 301 ? [310, 1000] : [300, 1000])[k];
year("vic", "coal", 2026, D, (d, i) => odds(d, i, 0)); year("vic", "generation", 2026, D, (d, i) => odds(d, i, 1)); year("vic", "emissions", 2026, D, (d, i) => odds(d, i, 0)); year("vic", "sent_out", 2026, D, (d, i) => odds(d, i, 1));
// Tall Falls' pumps are listed as a station of their own; New South Wales has its first battery in October, and a little left over before it.
Object.assign(files["bids/units.json"].units, { "tf3": { duid: "TF3", station: "Tall Falls 3 Power Station", region: "VIC1", fuel: "hydro", type: "GENERATOR", first: "2009-07" }, "tfp": { duid: "TFP", station: "Tall Falls 3 Pumps", region: "VIC1", fuel: "hydro", type: "LOAD", first: "2009-07" }, "nb1": { duid: "NB1", station: "North Battery", region: "NSW1", fuel: "battery", type: "BIDIRECTIONAL", first: "2026-10" } });
unit("tf3", "generator", (d, i) => (i >= 204 ? 600 : 0)); unit("tfp", "load", (d, i) => (i < 144 ? 200 : 0)); year("nsw", "charging", 2026, D, (d) => (d < 273 ? -0.1 : -5));
files["opdemand/nsw/2026.json"] = { days: 304, a_day: 48, values: fill(304, (d, h) => 9000 - h, 48) };   // to 31 October
const asked = [], get = async (k) => { asked.push(k); return files[k] ? { text: async () => JSON.stringify(files[k]), json: async () => files[k], size: 1 } : null; }, env = { SITE: { get, head: get } }, now = Date.parse("2026-12-25T15:02:00Z"), odd = new Set();
const call = (n, a) => runTool(env, n, a, now, null), whole = async (a) => { const r = await call("interval_stats", a); return r.structuredContent || JSON.parse(r.content[0].text); };
const KNOWN = new Set(["from", "to", "region", "period", "station", "units", "group_by", "this_is", "less", "and", "measure", "note_on_rooftop", "note_on_demand", "note_on_half_hours"]);
const ask = async (a) => {
  const b = await whole(a);
  if (b.error) return { error: b.error };
  const walk = (v) => { if (Array.isArray(v)) v.forEach(walk); else if (v && typeof v === "object") for (const [k, x] of Object.entries(v)) { if (!b.definitions[k] && !KNOWN.has(k) && !/_temperature$/.test(k) && !b.answer.top) odd.add(k); if (k !== "cities") walk(x); } };
  walk(b.answer);
  return b.answer;
}, oct = { from: "2026-10-01", to: "2026-10-31" }, out = {};
out.charging = await ask({ measure: "charging, battery charging, battery_charging share of demand", region: "sa", ...oct });
out.pumps = await ask({ measure: "battery_charging, charging", region: "qld", ...oct }); out.meant = (await whole({ measure: "battery_charging, charging", region: "qld", ...oct })).definitions.measure;
out.nem = await ask({ measure: "price", region: "nem", from: "2026-10-01", to: "2026-10-01", weighted_by: "wind" });
out.supply = await ask({ measure: "net_imports share of supply, net_imports", region: "sa", ...oct });
out.pair = await ask({ measure: "flow vic-sa, flow sa-vic, flow vic-sa share of demand, flow heywood share of demand sa", ...oct });
out.pairWhen = await ask({ measure: "price", region: "sa", ...oct, only_when: "flow vic-sa > 0", only_days_when: "highest flow vic to sa >= 200" });
out.pairLink = await ask({ measure: "flow", link: "Victoria-South Australia", towards: "vic", ...oct });
out.share = await ask({ measure: "net_imports share of demand", region: "sa", ...oct });
out.steps = []; for (const [measure, m] of [["rooftop", 5], ["renewables share", 10], ["operational_demand", 25], ["temperature", 30], ["at_limit qni", 30], ["price_above_300", 30]]) out.steps.push((await ask({ measure, region: "nsw", ...oct, change_over_minutes: m })).error);
out.change = await ask({ measure: "coal share, emissions_intensity, price, solar", region: "nsw", from: "2026-10-01", to: "2026-10-01", change_over_minutes: 30 });
out.rooftop = await ask({ measure: "rooftop", region: "nsw", from: "2026-10-01", to: "2026-10-01", change_over_minutes: 30 });
out.days = await ask({ measure: "demand", region: "nsw", from: "2026-12-20", to: "2026-12-26", top: "2 lowest demand nsw", top_by: "day" });
out.soFar = await ask({ measure: "demand", region: "nsw", from: "2026-12-20", to: "2026-12-26", top: "2 lowest demand nsw", top_by: "hour" });
out.gaps = await ask({ measure: "price", region: "nsw", from: "2026-12-24", to: "2026-12-26", daily_hours: 0 });
out.sorted = await ask({ measure: "demand", region: "nsw", from: "2026-12-20", to: "2026-12-26", group_by: "day", sort: "lowest", limit: 1 });
const met = async (only_when) => { const a = await ask({ measure: "price", region: "nsw", ...oct, only_when }); return a.error || a.counted_only_when; };
out.and = []; for (const w of ["price < 50 and solar > 50", "wind and solar > 10 and price < 50", "rooftop > coal and gas and price < 50", "price > 0 and heywood at limit and coal > 5", "price < 0 or solar > 5", "price between 0 and 50", "price less than or equal to 50"]) out.and.push(await met(w));
out.cap = await Promise.all(["2021-09-30", "2021-10-01"].map((d) => ask({ measure: "price_above_300", region: "nsw", from: d, to: d })));
out.battery = await ask({ measure: "sold, charged, output", unit: "Western Hub", ...oct }); out.which = (await ask({ measure: "sold East", ...oct })).error;
out.early = [(await ask({ measure: "renewables share", region: "nsw", from: "2015" })).error, (await ask({ measure: "price", region: "nsw", from: "2015", only_when: "rooftop > 10" })).error, (await ask({ measure: "coal share of supply, wind", region: "nsw", from: "2015" })).note_on_rooftop, (await ask({ measure: "price", region: "nsw", from: "2015", only_when: "wind share > 5" })).note_on_rooftop];
out.midnight = await ask({ measure: "price", region: "nsw", from: "2026-10-05 22:00", to: "2026-10-06 00:00" });
out.back = [(await ask({ measure: "price", region: "nsw", from: "2026-10-05 18:00", to: "2026-10-05 06:00" })).error, (await ask({ measure: "price", region: "nsw", from: "2026-10-05 00:00", to: "2026-10-05 00:00" })).error];
out.hours = []; for (const hours of ["4-7pm", "11-2pm", "10pm-6", "9am-12", "16:00-19:00", "16-7pm", "10-4am"]) out.hours.push((await ask({ measure: "price", region: "nsw", ...oct, hours })).rows[0].hours_of_day);
out.said = [(await ask({ measure: "wind generation, average price", region: "vic", ...oct })).rows.map((r) => r.measure), (await ask({ measure: "renewables share of demand, wind share of demand", region: "nsw", ...oct })).note_on_demand || null, (await ask({ measure: "wind share of demand", region: "nsw", ...oct })).note_on_demand || null];
const newYear = { region: "tas", from: "2025-12-31", to: "2026-01-31" };
out.newYear = [await ask({ measure: "demand", ...newYear, change_over_minutes: 5, group_by: "year" }), await ask({ measure: "demand", ...newYear, top: "2 highest demand tas" }), await ask({ measure: "demand", ...newYear, only_when: "demand > 400" })];
asked.length = 0; out.long = (await ask({ measure: "price, demand, wind", region: "all", from: "2010", to: "2026" })).error; out.longRead = asked.filter((k) => k.startsWith("fives/")).length;
out.noLine = [(await ask({ measure: "flow qld-tas", ...oct })).error, (await ask({ measure: "at_limit vic-sa", ...oct })).error, (await ask({ measure: "price", region: "nem", ...oct, weighted_by: "output WD1" })).error];
for (const a of [{ measure: "price", region: "nsw", ...oct, compare_with: "highest demand", daily_hours: 2, only_when: "price > 0", at_least_hours_a_day: 2, group_by: "month", sort: "highest", limit: 1 }, { measure: "price_gap nsw qld, at_limit heywood", ...oct, days: "weekdays", months: "10" }, { measure: "price", region: "nsw", ...oct, compare_with: "coal", hours: "16:00-19:00" }]) await ask(a);
const vic = { region: "vic", from: "2026-10-27", to: "2026-10-30" }, ranks = async (measure, top_by, high = "highest") => (await ask({ measure, ...vic, top: `4 ${high} ${measure}`, top_by })).top[0].listed;
out.byDay = { days: await ranks("coal share", "day"), hours: (await ranks("coal share", "hour")).length, tonnes: await ranks("emissions_intensity", "day", "lowest"), rows: (await ask({ measure: "coal share", ...vic, group_by: "day", sort: "highest" })).rows.map((r) => [r.period, r.share_pct]),
  over: [await ask({ measure: "coal share", ...vic, only_days_when: "average coal share > 20" }), await ask({ measure: "coal share", ...vic, only_days_when: "average coal share 00:00-12:00 < 11" }), await ask({ measure: "emissions_intensity", ...vic, only_days_when: "emissions_intensity < 0.2" })].map((x) => x.rows[0].days), beside: (await ask({ measure: "coal share", ...vic, compare_with: "average coal share" })).rows[0].day_by_day.correlation_of_daily_average };
out.either = await ask({ measure: "price_gap_either_way nsw tas, price_gap nsw tas", ...oct });
const say = async (only_when, more = {}) => { const a = await ask({ measure: "price", region: "nsw", ...oct, only_when, ...more }); return a.error || a.counted_only_when.join("; "); };
out.plainly = []; for (const w of ["price below zero", "price is negative", "negative price sa", "price was positive", "above $300", "under 0", "price under zero and solar above 1,000 MW", "price < 0 and solar and rooftop > 5", "wind, solar and rooftop > 5", "flow heywood at limit", "wind > 50%", "coal and gas > 70%", "battery discharging > 5"]) out.plainly.push(await say(w));
out.unclear = []; for (const [w, m] of [["price > 50%"], ["hydro and wind > 5"], ["price < 0 and hydro and wind > 5"], ["below zero", { measure: "price, demand" }], ["demand > 70%"]]) out.unclear.push(await say(w, m));
out.dayPlainly = (await ask({ measure: "price", region: "nsw", ...oct, only_days_when: "lowest price below zero" })).counted_only_days_when;
out.clock = []; for (const hours of ["noon-3pm", "6pm-midnight", "midnight-6am"]) out.clock.push((await ask({ measure: "price", region: "nsw", ...oct, hours })).rows[0].hours_of_day);
out.halves = [await ask({ measure: "rooftop", region: "nsw", ...oct, top: "3 highest rooftop" }), await ask({ measure: "operational_demand", region: "nsw", from: "2026-10-05", to: "2026-10-05", top: "2 lowest operational_demand" }), await ask({ measure: "rooftop", region: "nsw", ...oct, top: "2 highest rooftop", top_by: "one_a_day" }), await ask({ measure: "rooftop", region: "nsw", from: "2026-10-05", to: "2026-10-05", top: "2 lowest rooftop", change_over_minutes: 30 })].map((x) => x.top[0]);
out.published = (await ask({ measure: "operational_demand", region: "nsw", from: "2026-11" })).error;
out.names = [await ask({ measure: "price nsw, price tas, demand", region: "nsw", ...oct, top: "1 highest price nsw" }), await ask({ measure: "output WD1, output WDB1, coal share vic", ...oct, top: "1 lowest price nsw" }), await ask({ measure: "coal share of generation, coal share of demand", region: "nsw", ...oct, top: "1 highest demand" })].map((x) => Object.keys(x.top[0].listed[0]));
out.weekdays = await ask({ measure: "price", region: "nsw", ...oct, days: "weekdays", only_when: "price > 0" });
out.fromStart = (await ask({ measure: "price", region: "nsw", from: "2026-10-05", to: "2026-10-05", only_when: "price > 0" })).longest_runs[0];
out.falls = await ask({ measure: "sold, charged, output", unit: "Tall Falls 3", ...oct }); out.pumpsOnly = await ask({ measure: "output Big Hydro", ...oct });
out.firstBattery = await ask({ measure: "battery_charging", region: "nsw", from: "2026-09", to: "2026-10", group_by: "month" });
out.halfHours = [await ask({ measure: "price", region: "nsw", from: "2021-09-30", to: "2021-09-30" }), await ask({ measure: "price", region: "nsw", from: "2021-10-01", to: "2021-10-01" })].map((x) => "note_on_half_hours" in x);
out.stations = (await ask({ measure: "output WD1", from: "2011", to: "2026" })).error;
out.odd = [...odd];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't here")
class WhatTheFiguresAreOf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--input-type=module", "-e", FAULTS, (ROOT / "nemdata" / "src" / "mcp.js").as_uri()], capture_output=True, text=True, timeout=120)
        assert run.returncode == 0, run.stderr[-3000:]
        cls.out = json.loads(run.stdout.strip().splitlines()[-1])

    def row(self, k, i=0):
        return self.out[k]["rows"][i]

    def pick(self, k, *names, i=0):
        return tuple(self.row(k, i).get(n) for n in names)

    def test_batteries_charging_without_the_pumps(self):
        self.assertEqual((self.row("pumps")["average_mw"], self.row("pumps", 1)["average_mw"]), (250, 300), "300 MW, less 100 of pumping for half of each day")
        self.assertEqual((self.row("charging")["average_mw"], self.row("charging", 1)["average_mw"]), (40, 40), "a state with no pumped hydro")
        self.assertIn("pumped hydro used to pump, together", self.out["meant"])

    def test_the_nems_price_weighted_state_by_state(self):
        by_state = [((100 + 273) * 12 + 10 * (k + 1) * 276) / 288 for k in range(5)]
        self.assertEqual(self.pick("nem", "weighted_average", "value_dollars"), (round((by_state[3] * 100 + by_state[4] * 200) / 300, 2), round((by_state[3] * 100 + by_state[4] * 200) * 24)))
        self.assertIn("own", self.row("nem")["weighted_how"])
        self.assertIn("every state has", self.out["noLine"][2])

    def test_a_share_of_supply_counts_only_what_came_in(self):
        self.assertEqual(self.pick("supply", "share_pct", "energy_mwh"), (round(100 * 200 / (1000 + 800), 1), 200 * 12 * 31))
        self.assertIn("only what came in", self.row("supply")["counts"])
        self.assertEqual(self.row("supply", 1)["energy_mwh"], 100 * 12 * 31, "the measure itself is net")

    def test_flow_between_two_states(self):
        self.assertEqual(self.pick("pair", "interconnector", "towards", "average_mw", "highest_mw", "lowest_mw"), ("Heywood and Murraylink", "South Australia", 50, 200, -100))
        self.assertEqual(self.pick("pair", "towards", "highest_mw", i=1), ("Victoria", 100))
        self.assertEqual((self.pick("pair", "region", "share_pct", i=2), self.pick("pair", "share_pct", i=3)), (("South Australia", round(100 * 200 * 144 / (1000 * 276), 1)), (round(100 * 150 * 144 / (1000 * 276), 1),)), "a time it flowed the other way counts as nought")
        self.assertEqual((self.row("pairWhen")["hours"], self.out["pairWhen"]["counted_only_when"]), (12 * 31, ["flow on Heywood and Murraylink above 0"]))
        self.assertEqual(self.pick("pairLink", "towards", "average_mw"), ("Victoria", -50))
        self.assertTrue("No line joins Queensland and Tasmania" in self.out["noLine"][0] and "Heywood or Murraylink" in self.out["noLine"][1])

    def test_a_share_of_demand_near_nought(self):
        r = self.row("share")
        self.assertEqual((r["left_out"], "highest_share_pct" in r, "missing" in r, r["share_pct"]), ("372 5-minute intervals when demand was zero or below: nothing can be a share of that", False, False, round(100 * (200 * 144 - 100 * 132) / (1000 * 276), 1)))
        self.assertIn("close to zero", r["no_highest_or_lowest"])

    def test_changes(self):
        for said, words in zip(self.out["steps"], ("rooftop solar for each half hour", "renewables is worked out with it", "operational demand for each half hour", "Temperatures are hourly", "ask for flow", "use price")):
            self.assertIn(words, said)
        self.assertEqual(self.pick("change", "biggest_rise_pct_points", "biggest_fall_pct_points"), (round(100 * 300 / 890 - 100 * 300 / 950, 1), round(100 * 300 / 950 - 100 * 300 / 890, 1)))
        self.assertEqual(self.pick("change", "biggest_rise_tonnes_per_mwh", "biggest_fall_tonnes_per_mwh", i=1), (0.006, -0.006))
        self.assertEqual(self.pick("change", "biggest_price_rise", "biggest_price_rise_to", i=2), (363, "2026-10-01 00:05"), "from the last half hour of the day before")
        self.assertEqual((self.pick("change", "biggest_rise_mw", "days", "missing", i=3), any("share_pct" in r or "missing" in r for r in self.out["change"]["rows"])), ((60, 1, None), False))
        self.assertEqual(self.pick("rooftop", "biggest_rise_mw", "biggest_rise_to", "biggest_fall_to"), (1, "2026-10-01 01:00", "2026-10-01 00:30"), "named by the end of the half hour")

    def test_today_isnt_ranked_with_whole_days(self):
        self.assertEqual([x["interval_ending"] for x in self.out["days"]["top"][0]["listed"]], ["2026-12-20 24:00", "2026-12-21 24:00"])
        self.assertIn("2026-12-26, which isn't over", self.out["days"]["left_out"])
        self.assertEqual([x["interval_ending"] for x in self.out["soFar"]["top"][0]["listed"]], ["2026-12-26 01:00", "2026-12-20 01:00"], "an hour that is over is ranked")
        self.assertEqual((self.pick("gaps", "average_daily_gap", "narrowest_gap_on", "days"), "left_out" in self.out["gaps"]), ((round((447 + 448) / 2, 2), "2026-12-24", 3), True))
        self.assertEqual((self.row("sorted")["period"], self.out["sorted"]["rows_in_all"]), ("2026-12-20", 6))

    def test_conditions_joined(self):
        self.assertEqual(self.out["and"][:4], [["price below 50", "solar above 50"], ["wind and solar above 10", "price below 50"], ["rooftop above coal and gas", "price below 50"], ["price above 0", "Heywood at its limit, either way", "coal above 5"]])
        self.assertTrue("ask once for each side" in self.out["and"][4] and "give both ends" in self.out["and"][5])
        self.assertEqual(self.out["and"][6], ["price at or below 50"])

    def test_what_a_300_dollar_cap_paid(self):
        before, after = (x["rows"][0] for x in self.out["cap"])
        self.assertEqual((before["cap_payout_total"], after["cap_payout_total"]), (0, 600 * 4), "each half hour's average, $150, until 1 October 2021")
        self.assertTrue("half hour" in before["settled"] and "settled" not in after)

    def test_a_battery_comes_first_for_what_was_sold(self):
        self.assertEqual([(r["station"], r["energy_mwh"]) for r in self.out["battery"]["rows"][:2]], [("Western Hub Battery", 40 * 12 * 31), ("Western Hub Battery", 50 * 12 * 31)])
        self.assertIn("East Battery; East Battery Two", self.out["which"])

    def test_before_rooftop_solars_estimates(self):
        self.assertTrue(all("1 August 2016" in x for x in self.out["early"]), self.out["early"])
        self.assertIn("no figure before then for renewables", self.out["early"][0])

    def test_times(self):
        self.assertEqual((self.out["midnight"]["to"], self.pick("midnight", "hours", "part_of_period")), ("2026-10-06 00:00", (2, None)))
        self.assertTrue(all("no later than from" in x for x in self.out["back"]))
        self.assertEqual(self.out["hours"], ["16:00-19:00", "11:00-14:00", "22:00-06:00", "09:00-12:00", "16:00-19:00", "16:00-19:00", "22:00-04:00"])

    def test_words(self):
        measures, note, none = self.out["said"]
        self.assertEqual((measures, none), (["wind", "price"], None))
        self.assertIn("share of underlying demand", note)
        self.assertEqual(self.out["odd"], [], "every field has a definition")

    def test_from_one_year_into_the_next(self):
        change, top, run = self.out["newYear"]
        self.assertEqual([(r["period"], r["biggest_fall_mw"], r["biggest_fall_to"]) for r in change["rows"]][1:], [("2026", -4497, "2026-01-31 08:30")])
        self.assertEqual((change["rows"][0]["biggest_rise_to"], change["whole_period"][0]["hours"] if "hours" in change["whole_period"][0] else None, any("missing" in r for r in change["rows"])), ("2025-12-31 24:00", None, False), "every interval has the one before it")
        self.assertEqual([(x["interval_ending"], x["value"]) for x in top["top"][0]["listed"]], [("2026-01-31 08:25", 5000), ("2025-12-31 24:00", 1000)])
        self.assertEqual((run["longest_runs"][0]["longest_run_hours"], run["longest_runs"][0]["separate_runs"]), (32 * 24, 1), "a run isn't cut at midnight on New Year's Eve")

    def test_a_days_share_is_its_energy(self):
        d = self.out["byDay"]
        order = ["2026-10-29", "2026-10-27", "2026-10-30", "2026-10-28"]
        self.assertEqual([(x["interval_ending"][:10], x["value"], x["coal_share_pct"]) for x in d["days"]], [(day, v, v) for day, v in zip(order, (31, 30, 30, 18.18))], "100 of 1,000 MW and then of 100 is 18%, not the 55 between 10 and 100")
        self.assertEqual((d["rows"], d["hours"]), ([[day, v] for day, v in zip(order, (31, 30, 30, 18.2))], 4), "the same order as the rows")
        self.assertEqual([(x["interval_ending"][:10], x["value"], x["emissions_intensity"]) for x in d["tonnes"]][0], ("2026-10-28", 0.182, 0.182))
        self.assertEqual((d["over"], d["beside"]), ([3, 1, 1], 1))

    def test_which_state_was_dearer(self):
        self.assertEqual((self.pick("either", "average_gap", "hours_dearer", "hours_cheaper"), self.pick("either", "average_gap", "hours_dearer", "hours_cheaper", i=1)), ((28.75, 0, 23 * 31), (-28.75, 0, 23 * 31)), "New South Wales was the cheaper")

    def test_conditions_in_plain_words(self):
        self.assertEqual(self.out["plainly"], ["price below 0", "price below 0", "price in South Australia below 0", "price above 0", "price above 300", "price below 0", "price below 0; solar above 1000", "price below 0; all solar above 5", "wind solar and rooftop above 5", "Heywood at its limit, either way",
                         "wind as a percentage of all generation, rooftop solar included above 50", "coal and gas as a percentage of all generation, rooftop solar included above 70", "battery above 5"])
        percent, two, joined, what, demand = self.out["unclear"]
        self.assertTrue("not of what" in percent and "not of what" in demand and "doesn't say what of" in what)
        self.assertTrue("all_solar" in two and "all_solar" in joined, "the measures that add some up are named")
        self.assertEqual((self.out["dayPlainly"], self.out["clock"]), (["the day's lowest price below 0"], ["12:00-15:00", "18:00-24:00", "00:00-06:00"]))

    def test_half_hours_are_ranked_once(self):
        roof, demand, daily, change = self.out["halves"]
        self.assertEqual([(x["interval_ending"], x["value"]) for x in roof["listed"]], [("2026-10-01 24:00", 47), ("2026-10-02 24:00", 47), ("2026-10-03 24:00", 47)])
        self.assertEqual([(x["interval_ending"], x["value"]) for x in demand["listed"]], [("2026-10-05 24:00", 8953), ("2026-10-05 23:30", 8954)])
        self.assertEqual([x["interval_ending"] for x in daily["listed"]], ["2026-10-01 24:00", "2026-10-02 24:00"])
        self.assertEqual([(x["interval_ending"], x["value"]) for x in change["listed"]], [("2026-10-05 00:30", -47), ("2026-10-05 01:00", 1)])
        self.assertTrue(all("half hours" in x["ranked"] for x in (roof, demand, daily)))
        self.assertIn("to 2026-10-31", self.out["published"])

    def test_every_measure_has_its_own_name_in_the_list(self):
        self.assertEqual(self.out["names"], [["interval_ending", "value", "price_nsw", "price_tas", "demand_mw"], ["interval_ending", "value", "output_wd1_mw", "output_wdb1_mw", "coal_share_pct"], ["interval_ending", "value", "coal_nsw_share_of_generation_pct", "coal_nsw_share_of_demand_pct"]])

    def test_a_run_is_unbroken_and_dated_by_its_ends(self):
        run = self.out["weekdays"]["longest_runs"][0]
        self.assertEqual((run["longest_run_hours"], run["from"], run["to"], run["separate_runs"]), (120, "2026-10-05 00:00", "2026-10-09 24:00", 5), "Monday to Friday")
        self.assertEqual((self.out["fromStart"]["longest_run_hours"], self.out["fromStart"]["from"]), (24, "2026-10-05 00:00"))

    def test_pumps_and_batteries(self):
        self.assertEqual([(r["units"], r["energy_mwh"]) for r in self.out["falls"]["rows"]], [(["TF3", "TFP"], 600 * 7 * 31), (["TF3", "TFP"], 200 * 12 * 31), (["TF3"], 600 * 7 * 31)], "pumps with a name of their own")
        self.assertEqual((self.pick("pumpsOnly", "average_mw"), "sold and charged" in self.row("pumpsOnly")["net"], "net" in self.row("falls", 2)), ((-50,), True, False))
        self.assertEqual([r["average_mw"] for r in self.out["firstBattery"]["rows"]], [0, 5], "nought before the first battery")

    def test_before_five_minute_settlement(self):
        self.assertEqual(self.out["halfHours"], [True, False])
        self.assertIn("nine years of one unit", self.out["stations"])

    def test_too_long_a_question(self):
        self.assertIn("Ask for up to 10 years at a time", self.out["long"])
        self.assertEqual(self.out["longRead"], 0, "said before anything is read")


if __name__ == "__main__":
    unittest.main()
