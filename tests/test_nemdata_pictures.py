"""The pictures a reply on X can carry (nemdata/src/botchart.js, botstats.js, bottable.js), on made-up figures: every figure in a
table comes from the tool's answer, and nothing on a picture runs over its edge or into its neighbour."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HARNESS = r"""
const at = (f) => import(process.argv[1] + f), { drawTable } = await at("bottable.js"), { chartStats } = await at("botstats.js"), { drawChart } = await at("botchart.js"), l = await at("botlabels.js"), out = { pictures: {} };
const asked = [], from = (answer) => async (name, a) => { asked.push([name, a]); return { structuredContent: typeof answer === "function" ? answer(name, a) : { answer } }; };
// Texts that run off the picture, or into the next one on the same line.
const crowded = (svg) => {
  const [, W, H] = /viewBox="0 0 (\d+) (\d+)"/.exec(svg), down = Number((/translate\(0 (\d+)\)/.exec(svg) || [0, 0])[1]), start = svg.indexOf("<g transform"), bad = [];
  const texts = [...svg.matchAll(/<text x="([-\d.]+)" y="([-\d.]+)" font-family="Inter" font-size="(\d+)" font-weight="(\d+)" fill="[^"]+" text-anchor="(\w+)">([^<]*)<\/text>/g)].map((m) => {
    const t = m[6].replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&"), w = l.widthOf(t, Number(m[3]), m[4] === "600"), x = Number(m[1]) - (m[5] === "end" ? w : m[5] === "middle" ? w / 2 : 0); return { t, x, end: x + w, y: Number(m[2]) + (start >= 0 && m.index > start ? down : 0) }; });
  for (const a of texts) { if (a.x < 0 || a.end > Number(W) + 0.5 || a.y > Number(H) || /undefined|NaN|null/.test(a.t)) bad.push(a.t); for (const b of texts) if (a !== b && Math.abs(a.y - b.y) < 8 && a.x < b.end - 0.5 && b.x < a.end - 0.5) bad.push(`${a.t} | ${b.t}`); }
  return { bad, texts: texts.map((x) => x.t) };
};
const keep = (name, r) => { if (r.error) { out[name] = { error: r.error }; return; } const c = crowded(r.chart.svg); out.pictures[name] = c.bad; out[name] = { texts: c.texts, answer: r.answer, alt: r.chart.alt, size: r.chart.svg.length, circles: (r.chart.svg.match(/<circle /g) || []).length }; };

// ---- Tables of interval_stats' rows ----
const STATES = ["New South Wales", "Queensland", "South Australia", "Tasmania", "Victoria"], months = Array.from({ length: 12 }, (_, m) => `2026-${String(m + 1).padStart(2, "0")}`);
const price = (region, period, average_price, more = {}) => ({ region, measure: "price", period, average_price, highest_price: average_price * 9 + 5000, highest_at: "2026-03-14 17:55", lowest_price: -999.99, days: 30, ...more });
const stats = (rows, more = {}) => ({ from: "2026-01-01", to: "2026-12-26 (so far)", group_by: "month", rows, ...more });
const byMonth = stats(STATES.flatMap((r, k) => months.map((m, i) => price(r, m, i === 3 && k === 2 ? undefined : (k + 1) * 31.4 + i + 0.126, i === 11 ? { part_of_period: "2026-12-01 to 2026-12-26 only" } : {}))));
keep("months", await drawTable({ tool: "interval_stats", inputs: { measure: "price", region: "all", from: "2026", group_by: "month" }, title: "Average price of $77.77 by month" }, from(byMonth)));
out.askedFor = asked[0];
keep("one", await drawTable({ tool: "interval_stats", inputs: { measure: "price", region: "sa", from: "2026" }, columns: ["average_price", "highest_price", "highest_at", "lowest_price"] }, from(stats([price("South Australia", "whole period", 82.4)], { group_by: "none" }))));
keep("fuels", await drawTable({ tool: "interval_stats", inputs: { measure: "coal share, wind share", from: "2026" } }, from(stats(["coal", "wind"].map((measure, k) => ({ region: "the NEM", measure, share_of: "generation", period: "whole period", share_pct: 46.2 - 30 * k, energy_mwh: 8661449 })), { group_by: "none" }))));
keep("hours", await drawTable({ tool: "interval_stats", inputs: { measure: "price", region: "nsw", from: "2026-11", group_by: "hour" } }, from(stats(Array.from({ length: 24 }, (_, h) => price("New South Wales", `${String(h).padStart(2, "0")}:00-${String(h + 1).padStart(2, "0")}:00`, 60 + h)), { group_by: "hour" }))));
keep("ranked", await drawTable({ tool: "interval_stats", inputs: { measure: "price", region: "all", from: "2026", sort: "highest" } }, from(stats(["Victoria", "Tasmania", "Queensland"].map((r, k) => price(r, "whole period", 90 - k * 20)), { group_by: "none" }))));
keep("against", await drawTable({ tool: "interval_stats", inputs: { measure: "price", region: "all", from: "2026-12-01", to: "2026-12-25" }, against: { from: "2025-12-01", to: "2025-12-25" } }, async (name, a) => ({ structuredContent: { answer: { from: a.from, to: a.to, group_by: "none", rows: STATES.map((r, k) => price(r, "whole period", a.from < "2026" ? 40 + k : 80 + k)) } } })));
keep("output", await drawTable({ tool: "interval_stats", inputs: { measure: "output, price", unit: "Callide C", region: "qld", from: "2026-12-24", group_by: "month" } }, from(stats(months.slice(0, 3).flatMap((period) => [{ region: "Queensland", station: "CALLIDE C NETT OFF", units: ["CPP_3", "CPP_4"], measure: "output", period, average_mw: 651.12 }, price("Queensland", period, 70)])))));
keep("tooBig", await drawTable({ tool: "interval_stats", inputs: {} }, from(stats(STATES.flatMap((r) => Array.from({ length: 31 }, (_, d) => price(r, `2026-10-${String(d + 1).padStart(2, "0")}`, 5))))))); 
keep("noColumn", await drawTable({ tool: "interval_stats", inputs: {}, columns: ["vibes"] }, from(byMonth)));
keep("refused", await drawTable({ tool: "interval_stats", inputs: {} }, async () => ({ structuredContent: { error: "Give one to eight measures." } })));

// ---- Tables of other tools' lists ----
const NAMES = ["LOY YANG A POWER STATION", "Vales Point \"B\" Power Station", "YALLOURN 'W' POWER STATION", "Melbourne Renewable Energy Hub Connection A1", "Shoalhaven Power Station (Bendeela And Kangaroo Valley Power Station And Pumps)", "Western Downs Battery Energy Storage System (BESS)"];
const many = (n, f) => Array.from({ length: n }, (_, i) => f(i));
const stops = { from: "2026-01-01", to: "2026-12-25", regions: STATES, what: "coal units that went from at least 60% of their year's highest output to nothing within ten minutes", stops: 32, by_station: many(5, (i) => ({ station: NAMES[i], region: STATES[i], stops: 9 - i, biggest_mw_lost: 700.4 - i, hours_off: 1000 * i })),
  list: many(12, (i) => ({ unit: `LYA${i}`, station: NAMES[i % 6], region: STATES[i % 5], last_reading_before: `2026-0${(i % 9) + 1}-02 03:05`, mw_lost: 721.6 - i, pct_of_highest: 93, running_again: i ? "2026-04-13 17:35" : null, hours_off: i ? 278.4 * i : null })) };
keep("stops", await drawTable({ tool: "sudden_stops", inputs: { from: "2026", limit: 40 } }, from(stops))); out.stopsAsked = asked.at(-1)[1];
keep("stations", await drawTable({ tool: "sudden_stops", inputs: { from: "2026" }, list: "by_station" }, from(stops)));
const factors = many(12, (i) => ({ unit: `SF${i}`, station: `Solar Farm ${"ABCDEFGHIJKL"[i]}`, region: "New South Wales", fuel: "solar", capacity_mw: 96, mlf: i === 5 ? null : 0.9032, dlf: 1, mlf_year_before: 1.019, mlf_change: i === 5 ? null : i === 6 ? 0.0101 : -0.1158 }));
keep("factors", await drawTable({ tool: "loss_factors", inputs: { region: "nsw", fuel: "solar", sort: "biggest_fall" } }, from({ year: "2026-27", regions: ["New South Wales"], fuel: "solar", units_found: 49, units: factors })));
keep("years", await drawTable({ tool: "loss_factors", inputs: { station: "Darlington" } }, from({ year: "2026-27", units: [{ unit: "D1", station: "Darlington Point Solar Farm", region: "New South Wales", mlf: 0.8554, every_year: { "2024-25": 0.8439, "2025-26": 0.8854, "2026-27": 0.8554 } }] })));
keep("limits", await drawTable({ tool: "network_limits", inputs: { from: "2026-11" } }, from({ from: "2026-11-01", to: "2026-11-30", region: "New South Wales", found: 169, constraints: many(60, (i) => ({ constraint: `N>${i}`, description: `Out= Nil, avoid O/L Jindera to Wodonga (60) 330kV line using 15 mins rating on trip of Wagga to Lower Tumut (051) 330kV line, Feedback, and a good deal more than fits ${i}`, hours_binding: 170.3 - i, share_of_time_pct: 23.7, average_marginal_value: -1992.96 })) })));
keep("rank", await drawTable({ tool: "rank_units", inputs: { by: "revenue" } }, from({ from: "2026-01", to: "2026-12", order: "highest_first", units_ranked: 402, rows: many(12, (i) => ({ rank: i + 1, unit: `U${i}`, station: NAMES[i % 6], region: STATES[i % 5], energy_mwh: i === 7 ? null : 1234567 / (i + 1), revenue: (i % 3 ? 1 : -1) * 9876543.2 / (i + 1), avg_price_received: 88.1 })) }), Date.now()));
keep("records", await drawTable({ tool: "records", inputs: { region: "all" }, only: "rooftop" }, from({ to: "2026-12-25", regions: STATES.map((region) => ({ region, records: [{ record: "Most rooftop solar output in a half hour", unit: "MW", value: 6641, date: "2026-12-10" }, { record: "Highest demand", unit: "MW", value: 14648.8, date: "2011-02-01" }] })) })));
out.badList = (await drawTable({ tool: "sudden_stops", inputs: {}, list: "nope" }, from(stops))).error;

// ---- A scatter, and price over demand ----
const pairs = (n, f, more = {}) => ({ from: "2026-07-01", to: "2026-09-30", a_point_for_each: "hour", of: [{ measure: "residual_demand", kind: "mw", region: "New South Wales" }, { measure: "price", kind: "price", region: "New South Wales" }], xs: Float64Array.from({ length: n }, (_, i) => 3000 + (i % 100) * 50), ys: Float64Array.from({ length: n }, (_, i) => f(i)), ...more });
const plain = (i) => 20 + (i % 100);
keep("dots", await chartStats({ kind: "scatter", inputs: { measure: "residual_demand, price", region: "nsw" } }, from(pairs(500, plain)))); out.pairsAsked = asked.at(-1)[0];
keep("spike", await chartStats({ kind: "scatter", inputs: { measure: "residual_demand, price", region: "nsw" } }, from(pairs(500, (i) => (i === 7 ? 15000 : i === 8 ? -1000 : plain(i))))));
keep("grouped", await chartStats({ kind: "scatter", inputs: { measure: "residual_demand, price", region: "nsw" } }, from(pairs(20000, plain, { a_point_for_each: "5 minutes" }))));
out.tooMany = (await chartStats({ kind: "scatter", inputs: { measure: "a, b" } }, from(pairs(110001, plain)))).error; out.tooFew = (await chartStats({ kind: "scatter", inputs: { measure: "a, b" } }, from(pairs(2, plain)))).error;
const now = Date.parse("2026-12-25T10:00:00Z"), day = async (name, a) => ({ structuredContent: { answer: { intervals: many(200, (i) => ({ interval_ending: `${String(Math.floor((i + 1) / 12)).padStart(2, "0")}:${String(((i + 1) % 12) * 5).padStart(2, "0")}`, price: i, demand: 5000 + i })) } } });
keep("over", await drawChart({ what: "price_and_demand", regions: ["qld"], period: "today" }, day, now));
const monthly = async (name) => ({ structuredContent: { answer: { rows: ["2026-01", "2026-02", "2026-03"].flatMap((period) => ["Queensland", "Victoria"].map((region) => (name === "prices" ? { period, region, average: 80 } : { period, region, days: 30, demand_average_mw: 6000 }))), next_page: null } } });
keep("overMonths", await drawChart({ what: "price_and_demand", regions: ["qld", "vic"], from: "2026-01-01", to: "2026-03-31" }, monthly, now));
out.noNem = (await drawChart({ what: "price_and_demand", regions: ["nem"], period: "today" }, day, now)).error;

// ---- Words ----
out.plants = NAMES.map(l.plant).concat(["CALLIDE C NETT OFF", "MacIntyre Wind Farm", "Orana Bess", "DR ENELX N1"].map(l.plant));
out.spans = [["2026-12-24", "2026-12-24"], ["2026-01-01", "2026-12-31"], ["2026-11-01", "2026-11-30"], ["2025-12-01", "2026-02-28"], ["2026-12-01", "2026-12-26 (so far)"], ["2026-11", "2026-11"], ["2026-12-25 09:30", "2026-12-26 09:30"]].map(([a, b]) => l.spanSaid(a, b));
out.titles = ["Dearest days of 2026", "Price hit $15,000", "Price, 5 to 8 pm", "Hours above $300", "Financial year 2025-26", ""].map((t) => l.titleOf(t, { from: "2026-01", hours: "17:00-20:00", only_when: "price > 300", to: "2026" }, "PLAIN"));
out.figures = [l.figure(-0.4, 0, { dollars: true }), l.figure(-1234.5, 0, { dollars: true }), l.figure(0.0101, 4, { signed: true }), l.figure(1234567.891, 1)];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't here")
class Pictures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--no-warnings", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata" / "src").as_uri() + "/"], capture_output=True, text=True, timeout=120)
        assert run.returncode == 0, run.stderr[-3000:]
        cls.out = json.loads(run.stdout.strip().splitlines()[-1])

    def texts(self, name):
        self.assertNotIn("error", self.out[name])
        return self.out[name]["texts"]

    def test_nothing_is_cut_off_or_overlaps(self):
        self.assertGreater(len(self.out["pictures"]), 18)
        self.assertEqual({k: v for k, v in self.out["pictures"].items() if v}, {})

    def test_a_table_is_filled_from_the_tools_answer(self):
        t = self.texts("months")
        self.assertEqual(self.out["askedFor"], ["interval_stats", {"measure": "price", "region": "all", "from": "2026", "group_by": "month"}])
        for words in ("Month", "NSW", "Qld", "SA", "Tas", "Vic", "Average price, $/MWh", "January 2026", "$32", "$168", "December 2026*", "* Part only: to 26 Dec 2026. – means no figure", "–", "Data: AEMO"):
            self.assertIn(words, t)
        self.assertEqual(sum(1 for x in t if re.fullmatch(r"\$\d+", x)), 59, "12 months of 5 states, one of them missing")
        self.assertNotIn("77.77", " ".join(t), "a figure in the model's title isn't shown")
        self.assertIn("Price by state", t)
        self.assertEqual(self.out["months"]["answer"]["rows"][0], {"region": "New South Wales", "measure": "price", "period": "2026-01", "average_price": 31.526}, "the model gets the figures as the tool gave them, and only those shown")
        self.assertIn("attached to the reply", self.out["months"]["answer"]["table"])
        self.assertIn("12 rows; columns: Month; NSW; Qld; SA; Tas; Vic", self.out["months"]["answer"]["shows"])

    def test_the_longest_side_goes_down_the_page(self):
        self.assertEqual([x for x in self.texts("ranked") if x in ("Victoria", "Tasmania", "Queensland")], ["Victoria", "Tasmania", "Queensland"], "in the order they were ranked")
        t = self.texts("against")
        self.assertIn("1 to 25 Dec 2025", t)
        self.assertLess(t.index("$40"), t.index("$80"), "the earlier time first")
        t = self.texts("fuels")
        for words in ("Coal", "Wind", "% of generation", "46.2", "16.2"):
            self.assertIn(words, t)
        t = self.texts("hours")
        self.assertEqual(t.count("Hour"), 2, "24 rows in two halves")
        self.assertIn("11 pm to midnight", t)
        t = self.texts("one")
        self.assertIn("When it was highest", t, "one row goes down the page")
        self.assertIn("14 Mar, 5:55 pm", t)
        t = self.texts("output")
        self.assertTrue({"651", "$70"} <= set(t), t)

    def test_lists_from_other_tools(self):
        t = self.texts("stops")
        self.assertEqual(self.out["stopsAsked"]["limit"], 12, "never more than a table holds")
        for words in ("Loy Yang A", "LYA0", "Vales Point B", "Yallourn W", "722", "still off", "2 Jan, 3:05 am", "Melbourne Renewable Energy Hub"):
            self.assertIn(words, t)
        self.assertIn("12 of 32, most MW lost first", self.out["stops"]["answer"]["shows"])
        self.assertIn("4,000", self.texts("stations"))
        t = self.texts("factors")
        for words in ("2025-26", "2026-27", "Change", "0.9032", "−0.1158", "+0.0101"):
            self.assertIn(words, t)
        self.assertNotIn("State", t, "the same for all, so it's said above")
        self.assertIn("New South Wales", " ".join(t[:3]))
        self.assertTrue({"2024-25", "0.8439"} <= set(self.texts("years")))
        self.assertEqual(sum(1 for x in self.texts("limits") if x.startswith("Out= Nil")), 10)
        self.assertIn("10 of 169", self.out["limits"]["answer"]["shows"])
        self.assertTrue({"−$9.88", "$ million", "GWh", "1,235"} <= set(self.texts("rank")))
        t = self.texts("records")
        self.assertEqual(t.count("6,641"), 5)
        self.assertNotIn("14,649", t)

    def test_what_a_table_cannot_hold_is_said(self):
        self.assertIn("31 rows by 5 columns", self.out["tooBig"]["error"])
        self.assertIn("no vibes. They have: average_price", self.out["noColumn"]["error"])
        self.assertEqual(self.out["refused"]["error"], "Give one to eight measures.")
        self.assertIn("by_station, list", self.out["badList"])

    def test_a_scatter(self):
        d = self.out["dots"]
        self.assertEqual((self.out["pairsAsked"], d["circles"]), ("interval_pairs", 500))
        self.assertIn("A dot for each hour: 500 in all", d["texts"])
        self.assertIn("Price, $/MWh", d["texts"])
        self.assertIn("Demand less wind and solar farms, MW", d["texts"])
        self.assertEqual((d["answer"]["correlation"], len(d["answer"]["quarters"]), d["answer"]["quarters"][0]["average_price"]), (1, 4, 32))
        self.assertNotIn("xs", d["answer"], "the model isn't given every dot")
        s = self.out["spike"]
        self.assertTrue({"1 higher, up to $15,000", "1 lower, down to −$1,000"} <= set(s["texts"]), s["texts"])
        self.assertEqual(s["circles"], 498, "what's off the scale is marked at the edge, and said")
        g = self.out["grouped"]
        self.assertLess(g["circles"], 2000)
        self.assertIn("The bigger the dot, the more 5-minute intervals it stands for: 20,000 in all", g["texts"])
        self.assertIn("too many points", self.out["tooMany"])
        self.assertIn("too few", self.out["tooFew"])

    def test_two_units_make_two_charts(self):
        for name in ("over", "overMonths"):
            self.assertTrue({"Price, $/MWh", "Demand, MW"} <= set(self.texts(name)))
        self.assertEqual([(r["region"], r["measure"], r["highest"]) for r in self.out["over"]["answer"]["regions"]], [("Queensland", "price", 199), ("Queensland", "demand", 5199)])
        self.assertIn("no one price", self.out["noNem"])

    def test_names_dates_and_titles(self):
        self.assertEqual(self.out["plants"], ["Loy Yang A", "Vales Point B", "Yallourn W", "Melbourne Renewable Energy Hub Connection A1", "Shoalhaven", "Western Downs Battery", "Callide C", "MacIntyre Wind Farm", "Orana Battery", "DR ENELX N1"])
        self.assertEqual(self.out["spans"], ["24 December 2026", "2026", "November 2026", "December 2025 to February 2026", "1 to 26 December 2026 so far", "November 2026", "9:30 am, 25 December to 9:30 am, 26 December 2026"])
        self.assertEqual(self.out["titles"], ["Dearest days of 2026", "PLAIN", "Price, 5 to 8 pm", "Hours above $300", "PLAIN", "PLAIN"], "a number in a title is one it asked with")
        self.assertEqual(self.out["figures"], ["$0", "−$1,235", "+0.0101", "1,234,567.9"])


if __name__ == "__main__":
    unittest.main()
