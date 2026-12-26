"""The capacity a fuel's units offered (nemdata/src/botoffers.js), for the bot's charts, on made-up figures."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = r"""
const { offered, splitOffers } = await import(process.argv[1]), { chartStats } = await import(process.argv[1].replace("botoffers", "botstats"));
const now = Date.parse("2026-12-26T06:00:00Z"), asked = [], out = {};
// Two Victorian units and one in NSW; one Victorian unit stops offering in 2026, and December has 26 days so far.
const call = async (n, a) => {
  asked.push([n, a.month || a.from, a.region || null]);
  if (n === "interval_stats") return { structuredContent: { answer: { from: `${a.from}-01`, to: `${a.to}-31`, group_by: a.group_by, rows: a.group_by === "none" ? [] : ["2025-12", "2026-01", "2026-12"].map((period) => ({ region: "Victoria", measure: a.measure, period, [a.measure === "price" ? "average_price" : "average_mw"]: 80 })) } } };
  if (a.month < "2025-12" || (a.month > "2026-01" && a.month < "2026-12")) return { structuredContent: { error: "No unit figures" } };
  const row = (unit, region, mw, kind = "generator") => ({ unit, region, kind, offered_mw_by_range: mw });
  return { structuredContent: { answer: { months: [{ month: a.month, offers_to: a.month === "2026-12" ? "2026-12-27T00:00" : a.month === "2025-12" ? "2026-01-01T00:00" : "2026-02-01T00:00" }], next_page: null,
    rows: [row("A1", "Victoria", [300, 100, 0, 0, 0, 0, 50]), row("A2", "Victoria", a.month < "2026" ? [200, 0, 0, 0, 0, 0, 0] : [0, 0, 0, 0, 0, 0, 0]), row("P1", "Victoria", [999, 0, 0, 0, 0, 0, 0], "load"), ...(a.region ? [] : [row("N1", "New South Wales", [600, 0, 0, 0, 0, 0, 0])])] } } };
};
out.split = ["coal_available, price", "price, coal max availability", "coal MAXAVAIL", "gas available capacity", "coal", "wind_capacity"].map(splitOffers);
const ask = (inputs) => offered(["coal"], inputs, call, now);
out.months = await ask({ region: "vic", from: "2025-12", to: "2026", group_by: "month" });
out.years = (await ask({ region: "vic, nem", from: "2025", to: "2026", group_by: "year" })).answer.rows;
out.early = (await ask({ region: "vic", from: "2005", to: "2006", group_by: "month" })).error || null;
out.wrong = [await ask({ region: "vic", from: "2025-12", to: "2026-01", group_by: "day" }), await ask({ region: "vic", from: "2025-12", to: "2026-01", group_by: "month", hours: "16:00-20:00" }), await ask({ region: "wa", from: "2025-12", to: "2026-01", group_by: "month" })].map((x) => x.error);
asked.length = 0;
const draw = (measure) => chartStats({ kind: "lines", inputs: { measure, region: "vic", from: "2025-12", to: "2026-12", group_by: "month" } }, call, now);
const one = await draw("coal_available"); out.ranks = asked.filter(([n]) => n === "rank_units").length;
const price = await draw("coal_available, price"), both = await draw("coal_available, coal");
out.charts = [one, price, both].map((x) => ({ error: x.error || null, shows: x.answer && x.answer.shows, svg: x.chart && x.chart.svg }));
// A single figure is given without a picture, and in words by the bot's interval_stats.
const single = await chartStats({ kind: "bars", inputs: { measure: "coal_available", region: "vic", from: "2026-01", to: "2026-01", group_by: "month" } }, call, now); out.single = [!!single.chart, single.answer.chart, single.answer.rows[0].average_mw];
const { serverTool } = await import(process.argv[1].replace("botoffers", "bot")), said = await serverTool("interval_stats", { measure: "coal_available", region: "vic", from: "2026-01", to: "2026-01" }, call); out.said = said.answer.rows;
// A line for each year, January to December along the bottom.
const monthly = (years) => async (n, a) => ({ structuredContent: { answer: { from: "2010-11-01", to: "2026-12-31", group_by: a.group_by, rows: a.group_by === "none" ? [] : years.flatMap((y) => Array.from({ length: y === 2010 ? 2 : 12 }, (_, i) => ({ region: "New South Wales", measure: a.measure, period: `${y}-${String(y === 2010 ? i + 11 : i + 1).padStart(2, "0")}`, average_mw: (y - 2009) * 10 + i, days: 30 }))) } } });
const apart = (years, more = {}) => chartStats({ kind: "lines", years_apart: true, inputs: { measure: "wind", region: "nsw", from: "2010-11", to: "2026-12", group_by: "month", ...more } }, monthly(years), now), seventeen = Array.from({ length: 17 }, (_, i) => 2010 + i);
const wide = await apart(seventeen), few = await apart([2024, 2025, 2026]);
out.years17 = { lines: (wide.chart.svg.match(/<path[^>]*fill="none"/g) || []).length, svg: wide.chart.svg, years: wide.answer.years }; out.years3 = few.chart.svg; out.yearsWrong = [await apart([2026]), await apart(seventeen, { group_by: "quarter" })].map((x) => x.error);
// Dots on a line for the coal units that stopped suddenly.
const weeks = ["2025-12-29", "2026-01-05", "2026-01-12"], hours = Array.from({ length: 24 }, (_, i) => `2026-01-05 ${String(i).padStart(2, "0")}:00-${String(i + 1).padStart(2, "0")}:00`), wanted = [];
const stopping = async (n, a) => {
  if (n === "sudden_stops") { wanted.push(a); return { structuredContent: { answer: { to: "2026-01-18", what: "coal units that stopped", not_counted: "trips from low output", stops: 3, by_station: [{ station: "Callide", stops: 3, hours_off: 5 }], list: ["2026-01-05 14:00", "2026-01-04 24:00", "2026-01-11 03:05"].map((last_reading_before) => ({ region: "Queensland", last_reading_before })) } } }; }
  const regions = String(a.region).split(","), rows = a.group_by === "none" ? [] : regions.flatMap((r) => (a.group_by === "week" ? weeks.map((w) => `week from ${w}`) : a.group_by === "hour" ? ["00:00-01:00", "01:00-02:00"] : hours).map((period) => ({ region: r.trim() === "qld" ? "Queensland" : "Victoria", measure: "price", period, average_price: 50 })));
  return { structuredContent: { answer: { from: "2026-01-01", to: "2026-01-18", group_by: a.group_by, rows } } };
};
const stopChart = (group_by, mark_stops, region = "qld") => chartStats({ kind: "lines", mark_stops, inputs: { measure: "price", region, from: "2026-01-01", to: "2026-01-18", group_by } }, stopping, now), dotsIn = (x) => (x.chart.svg.match(/<circle[^>]*#ff5a52/g) || []).map((c) => /cx="([\d.]+)"/.exec(c)[1]);
const byWeek = await stopChart("week", "qld"), byHour = await stopChart("each_hour", "Callide"), noDay = await stopChart("hour", "all"), twoLines = await stopChart("week", "all", "qld, vic");
out.stops = { week: dotsIn(byWeek), hour: dotsIn(byHour), said: byWeek.answer, key: byWeek.chart.svg.includes("Each dot: a coal unit stopping suddenly"), wrong: [noDay.error, twoLines.error], asked: wanted.map((a) => [a.region || null, a.station || null, a.from, a.to]) };
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't here")
class Offers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, str(ROOT / "nemdata/src/botoffers.js")], capture_output=True, text=True, timeout=60)
        assert run.returncode == 0, run.stderr[-3000:]
        cls.out = json.loads(run.stdout)

    def test_which_measures(self):
        self.assertEqual([(x["offers"], x["rest"], x["first"]) for x in self.out["split"]], [
            (["coal"], ["price"], True), (["coal"], ["price"], False), (["coal"], [], True), (["gas"], [], True), ([], ["coal"], False), ([], ["wind_capacity"], False)])

    def test_added_up_by_month(self):
        a = self.out["months"]["answer"]
        self.assertEqual([(r["period"], r["average_mw"], r["days"]) for r in a["rows"]], [("2025-12", 650, 31), ("2026-01", 450, 31), ("2026-12", 450, 26)], "what a load takes isn't counted")
        self.assertEqual((a["from"], a["to"]), ("2025-12-01", "2026-12-26"))
        self.assertIn("MAXAVAIL", a["about_available"])

    def test_years_and_the_nem(self):
        self.assertEqual([(r["region"], r["period"], r["average_mw"]) for r in self.out["years"]], [("Victoria", "2025", 650), ("Victoria", "2026", 450), ("the NEM", "2025", 1250), ("the NEM", "2026", 1050)])

    def test_what_it_cannot_do(self):
        self.assertTrue(self.out["early"])
        day, hours, place = self.out["wrong"]
        self.assertIn("whole months", day)
        self.assertIn("no hours", hours)
        self.assertIn("region is", place)

    def test_charts(self):
        one, price, both = self.out["charts"]
        self.assertEqual([x["error"] for x in (one, price, both)], [None, None, None])
        self.assertEqual(self.out["ranks"], 13, "each month is read once")
        self.assertIn("Coal available (MAXAVAIL)", one["svg"])
        self.assertIn("Left: Coal available (MAXAVAIL). Right: Price", price["shows"])
        self.assertNotIn("stroke-dasharray", both["svg"], "a colour each, beside output")

    def test_a_line_for_each_year(self):
        wide = self.out["years17"]
        self.assertEqual([y["year"] for y in wide["years"]], [str(y) for y in range(2010, 2027)])
        self.assertEqual((wide["years"][0]["months"], wide["years"][0]["highest_month"], wide["years"][1]["average_mw"]), (2, "2010-12", 25.5))
        for month in ("Jan", "Dec"):
            self.assertIn(f">{month}</text>", wide["svg"])
        self.assertEqual(wide["svg"].count("#f5b841"), self.out["years3"].count("#f5b841"), "the newest year alone has its colour")
        one, quarters = self.out["yearsWrong"]
        self.assertIn("one year", one)
        self.assertIn("group_by month", quarters)

    def test_dots_for_sudden_stops(self):
        stops = self.out["stops"]
        self.assertEqual((len(stops["week"]), len(set(stops["week"]))), (3, 2), "midnight at the end of Sunday is in the week before")
        self.assertEqual(len(stops["hour"]), 1, "14:00 is in the hour to it, and the other two are on other days")
        self.assertTrue(stops["key"])
        self.assertEqual((stops["said"]["stops_marked"], stops["said"]["stops_by_station"], stops["said"]["stops_not_counted"]), (3, [{"station": "Callide", "stops": 3}], "trips from low output"))
        hour_of_day, two = stops["wrong"]
        self.assertIn("group_by each_hour", hour_of_day)
        self.assertIn("one line", two)
        self.assertEqual(stops["asked"][:2], [["qld", None, "2026-01-01", "2026-01-18"], [None, "Callide", "2026-01-01", "2026-01-18"]])

    def test_one_figure(self):
        self.assertEqual(self.out["single"], [False, "none drawn: it is a single figure", 450])
        self.assertEqual([(r["measure"], r["average_mw"]) for r in self.out["said"]], [("coal_available", 450)])


if __name__ == "__main__":
    unittest.main()
