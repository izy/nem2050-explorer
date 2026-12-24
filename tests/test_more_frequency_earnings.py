"""The MCP server's frequency_earnings tool (nemdata/src/more/frequency_earnings.js), and the batteries tool's frequency_income,
run under Node on a made-up bucket, at 10:07 am on 23 December 2026 (NEM time)."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

JS = r"""
import { serveMcp } from "@/mcp.js";
const now = Date.parse("2026-12-23T00:07:00Z");
const months = (y, a = 1, b = 12) => Array.from({ length: b - a + 1 }, (_, i) => `${y}-${String(a + i).padStart(2, "0")}`);
const dim = (m) => new Date(Date.UTC(Number(m.slice(0, 4)), Number(m.slice(5)), 0)).getUTCDate();
const unit = (region, station, company, fuel, type, mw, paid) => ({ region, station, company, fuel, type, mw, paid });
const same = (n, v) => new Array(n).fill(v);
const year = (y, units, a = 1, b = 12, to = `${y}-12-31`) => { const m = months(y, a, b), days = m.map(dim); if (to < `${m.at(-1)}-${dim(m.at(-1))}`) days[days.length - 1] = Number(to.slice(8)); return { year: String(y), months: m, days, to, units }; };
const objects = { "version.json": { version: "1" }, "status.json": { latest_day: "2026-12-21" },
  // 2023: a battery that sold as one unit and charged as another. The 1 second services run from October, without prices until August 2024.
  "services/2023.json": year(2023, { OLDG: unit("SA1", "Big Battery", "Big Pty Ltd", "battery", "GENERATOR", { raise_6_second: same(12, 10), raise_1_second: [...same(9, null), 5, 5, 5] }, { raise_6_second: same(12, 1000), raise_1_second: same(12, null) }),
    OLDL: unit("SA1", "Big Battery", "Big Pty Ltd", "other", "LOAD", { lower_regulation: same(12, 4) }, { lower_regulation: same(12, 500) }) }),
  "services/2024.json": year(2024, { BIG1: unit("SA1", "Big Battery", "Big Pty Ltd", "battery", "BIDIRECTIONAL", { raise_1_second: same(12, 5), raise_6_second: same(12, 10) }, { raise_1_second: [...same(7, null), ...same(5, 200)], raise_6_second: same(12, 1000) }) }),
  "services/2026.json": year(2026, { BIG1: unit("SA1", "Big Battery", "Big Pty Ltd", "battery", "BIDIRECTIONAL", { raise_6_second: same(12, 10), lower_regulation: [...same(11, null), 3] }, { raise_6_second: same(12, 1000), lower_regulation: [...same(11, null), 70] }),
    COAL1: unit("NSW1", "Coal Station", "Coal Pty Ltd", "coal", "GENERATOR", { raise_regulation: same(12, 20) }, { raise_regulation: same(12, 5000) }), COAL2: unit("NSW1", "Coal Station", "Coal Pty Ltd", "coal", "GENERATOR", { raise_regulation: same(12, 20) }, { raise_regulation: same(12, 3000) }),
    DR1: unit("NSW1", "DR Someone", "Big Pty Ltd", "other", "LOAD", { raise_1_second: same(12, 1) }, { raise_1_second: same(12, 9) }) }, 1, 12, "2026-12-21"),
  "services/days/sa/2026.json": { region: "SA1", dates: ["2026-12-19", "2026-12-20", "2026-12-21"], units: { BIG1: [10, 20, 30] } }, "services/days/nsw/2026.json": { region: "NSW1", dates: ["2026-12-19", "2026-12-20", "2026-12-21"], units: { COAL1: [1, 2, 3], COAL2: [0, 0, 400] } },
  "services/days/sa/2024.json": { region: "SA1", dates: Array.from({ length: 70 }, (_, i) => new Date(Date.UTC(2024, 0, 1 + i)).toISOString().slice(0, 10)), units: { BIG1: same(70, 1) } } };
const env = { SITE: { async get(k) { return k in objects ? { text: async () => JSON.stringify(objects[k]) } : null; }, async head(k) { return k in objects ? {} : null; } } };
let id = 0;
const ask = async (args) => { const r = (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name: "frequency_earnings", arguments: args } }) }), env, now)).json()).result; return JSON.parse(r.content[0].text); };
const out = { one: await ask({ unit: "big1", from: "2026-11", to: "2026-12" }), station: await ask({ station: "big batt", from: "2023", to: "2026", detail: "yearly" }), all: await ask({ from: "2026-11" }), rows: await ask({ from: "2023-12", to: "2024-08", region: "sa" }),
  second: await ask({ unit: "BIG1", from: "2024-07", to: "2024-08", service: "raise_1_second" }), raise: await ask({ from: "2026-12", service: "lower" }), company: await ask({ from: "2026", rank_by: "company" }), stations: await ask({ from: "2026", rank_by: "station", fuel: "coal" }),
  demand: await ask({ from: "2026-01", fuel: "demand" }), days: await ask({ from: "2026-12-20", to: "2026-12-23", region: "sa,nsw" }), day: await ask({ unit: "BIG1", from: "2026-12-19", to: "2026-12-21" }), year: await ask({ from: "2026", unit: "COAL1" }), err: {} };
for (const [k, a] of Object.entries({ none: {}, both: { unit: "A", station: "B", from: "2026-01" }, unknown: { unit: "NOPE", from: "2026-01" }, name: { station: "zzz", from: "2026-01" }, before: { from: "2001-01" }, future: { from: "2027-02" }, region: { from: "2026-01", region: "wa" },
  dailyService: { from: "2026-12-20", service: "raise" }, detail: { from: "2026-12", detail: "daily", service: "raise" }, notYet: { from: "2026-12-22" }, page: { from: "2026-01", page: 2 }, wind: { from: "2026-01", fuel: "wind" }, long: { from: "2024-01-01", to: "2024-03-10", detail: "daily", region: "sa" } })) out.err[k] = (await ask(a)).error;
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class FrequencyEarnings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def a(self, k):
        self.assertNotIn("error", self.r[k], k)
        return self.r[k]["answer"]

    def test_one_unit_by_month(self):
        a = self.a("one")
        self.assertEqual([(r["month"], r["total"]) for r in a["rows"]], [("2026-11", 1000), ("2026-12", 1070)])
        self.assertEqual(a["whole_period"]["estimated_earnings"], {"raise_6_second": 2000, "lower_regulation": 70})
        self.assertEqual(a["whole_period"]["average_mw_enabled"], {"raise_6_second": 10, "lower_regulation": round(3 * 21 / 51, 2)}, "averaged over the days there are")
        self.assertEqual((a["to"], a["whole_period"]["days_counted"]), ("2026-12-21", 51))
        self.assertIn("2026-12 so far: to 2026-12-21.", a["notes"])

    def test_a_station_over_years_is_its_old_pair_and_its_new_unit(self):
        a = self.a("station")
        self.assertEqual((sorted(a["units"]), a["kind"]), (["BIG1", "OLDG", "OLDL"], "battery"))
        self.assertEqual([(r["year"], r["total"]) for r in a["rows"]], [(2023, 18000), (2024, 13000), (2026, 12070)])
        self.assertTrue(any("1 second services" in n for n in a["notes"]))

    def test_the_whole_nem(self):
        a = self.a("all")
        nem = a["whole_period"][-1]
        self.assertEqual((nem["region"], nem["total"], nem["units"]), ("the NEM", 9009, 4))
        self.assertEqual(nem["by_fuel"], {"battery": 1000, "coal": 8000, "demand": 9})
        self.assertEqual(sum(r["total"] for r in a["whole_period"][:-1]), nem["total"])
        self.assertEqual([(r["rank"], r["unit"], r["total"]) for r in a["ranking"]], [(1, "COAL1", 5000), (2, "COAL2", 3000), (3, "BIG1", 1000), (4, "DR1", 9)])

    def test_the_1_second_services_without_prices(self):
        a = self.a("second")
        self.assertEqual([(r["month"], r["total"], r["average_mw_enabled"]) for r in a["rows"]], [("2024-07", None, {"raise_1_second": 5}), ("2024-08", 200, {"raise_1_second": 5})])
        self.assertEqual([r["total"] for r in self.a("rows")["rows"]], [1500] + [1000] * 7 + [1200])

    def test_part_of_the_services_and_other_rankings(self):
        self.assertEqual(self.a("raise")["whole_period"][-1]["by_service"], {"lower_regulation": 70})
        self.assertEqual([(r["company"], r["units"], r["total"], r["regions"]) for r in self.a("company")["ranking"]],
                         [("Coal Pty Ltd", 2, 96000, ["New South Wales"]), ("Big Pty Ltd", 2, 12178, ["New South Wales", "South Australia"])])
        self.assertEqual([(r["station"], r["units"], r["total"]) for r in self.a("stations")["ranking"]], [("Coal Station", 2, 96000)])
        self.assertEqual([r["unit"] for r in self.a("demand")["ranking"]], ["DR1"])
        self.assertEqual(len(self.a("year")["rows"]), 12, "a year by itself is its twelve months")

    def test_days(self):
        a = self.a("days")
        self.assertEqual([(r["date"], r["region"], r["total"]) for r in a["rows"]],
                         [("2026-12-20", "New South Wales", 2), ("2026-12-20", "South Australia", 20), ("2026-12-21", "New South Wales", 403), ("2026-12-21", "South Australia", 30)])
        self.assertEqual([r["unit"] for r in a["ranking"]], ["COAL2", "BIG1", "COAL1"])
        self.assertIn("two days behind", a["notes"][0])
        self.assertEqual(self.a("day")["whole_period"], {"total": 60, "days_counted": 3})

    def test_every_field_is_defined(self):
        for k in ("one", "station", "all", "company", "days", "day"):
            found = set()

            def walk(v):
                if isinstance(v, dict):
                    for x, b in v.items():
                        found.add(x)
                        if x not in ("by_service", "by_fuel", "estimated_earnings", "average_mw_enabled"):
                            walk(b)
                elif isinstance(v, list):
                    for b in v:
                        walk(b)
            walk(self.r[k]["answer"])
            self.assertEqual(found - set(self.r[k]["definitions"]) - {"page", "pages", "next_page", "detail", "month", "year", "date", "unit", "from", "to"}, set(), k)

    def test_plain_errors(self):
        e = self.r["err"]
        for k, words in {"none": "from", "both": "not both", "unknown": "NOPE wasn't enabled", "name": "No station", "before": "July 2009", "future": "hasn't happened yet", "region": "wa", "dailyService": "whole months", "detail": "all the services together",
                         "notYet": "two days", "page": "1 page", "wind": "No unit of that kind", "long": "62"}.items():
            self.assertIn(words, e[k] or "", k)


if __name__ == "__main__":
    unittest.main()
