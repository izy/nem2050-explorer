"""The MCP server's curtailment tool (nemdata/src/more/curtailment.js), run under Node on a made-up bucket."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

JS = r"""
import { serveMcp } from "@/mcp.js";
const now = Date.parse("2026-12-22T23:07:00Z"), DAY = 288;
const objects = { "status.json": { latest_day: "2026-12-22" }, "version.json": { version: "1" } };
// South Australia: wind farms could make 100 MW, 40 of it curtailed in each day's first 12 hours; solar farms 50 MW from 6:00 to 18:00, none curtailed.
// Tasmania: wind farms only. November 2026 whole; December to the 22nd, with a gap on the 2nd.
const first12 = (i) => i % DAY < 144, sun = (i) => i % DAY >= 72 && i % DAY < 216;
const make = (r, m, days, gap) => {
  const n = days * DAY, a = (f) => Array.from({ length: n }, (_, i) => (gap != null && i === gap ? null : f(i)));
  objects[`curtailed/${r}/${m}.json`] = { month: m, farms: { wind: 2, solar: r === "sa" ? 1 : 0 }, wind_available: a(() => 100), wind_curtailed: a((i) => (first12(i) ? 40 : 0)),
    ...(r === "sa" ? { solar_available: a((i) => (sun(i) ? 50 : 0)), solar_curtailed: a(() => 0) } : {}) };
};
for (const r of ["sa", "tas"]) {
  make(r, "2026-11", 30); make(r, "2026-12", 22, DAY + 5);
  const dates = [...Array.from({ length: 30 }, (_, i) => `2026-11-${String(i + 1).padStart(2, "0")}`), ...Array.from({ length: 22 }, (_, i) => `2026-12-${String(i + 1).padStart(2, "0")}`)], all = (v) => dates.map(() => v), solar = r === "sa";
  const hours = (d) => ({ days: d, wind_available: Array(24).fill(100 * d), wind_curtailed: Array.from({ length: 24 }, (_, h) => (h < 12 ? 40 * d : 0)), ...(solar ? { solar_available: Array.from({ length: 24 }, (_, h) => (h >= 6 && h < 18 ? 50 * d : 0)), solar_curtailed: Array(24).fill(0) } : {}) });
  objects[`curtailed/${r}/2026.json`] = { region: r, year: 2026, dates, intervals: dates.map((d) => (d === "2026-12-02" ? 287 : 288)), wind_available_mwh: all(2400), wind_curtailed_mwh: all(480), solar_available_mwh: all(solar ? 600 : null), solar_curtailed_mwh: all(solar ? 0 : null),
    farms: { "2026-11": { wind: 2, solar: solar ? 1 : 0 }, "2026-12": { wind: 3, solar: solar ? 1 : 0 } }, by_hour_mwh: { "2026-11": hours(30), "2026-12": hours(21) } };
}
objects["day/sa/2026-11-03.json"] = { price: Array.from({ length: DAY }, (_, i) => (i ? -20.5 : 45.123)) };
let files = [];
const env = { SITE: { async get(k) { files.push(k); return k in objects ? { text: async () => JSON.stringify(objects[k]) } : null; }, async head() { return null; } } };
let id = 0;
const call = async (args) => { files = []; const c = (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name: "curtailment", arguments: args } }) }), env, now, {}, null)).json()).result; return { ...JSON.parse(c.content[0].text), bytes: c.content[0].text.length, reads: files.length, early: files.filter((f) => f.startsWith("curtailed/") && f.split("/")[2] < "2014-06" && f.split("/")[2] !== "2014.json") }; };
const out = {
  five: await call({ region: "sa", from: "2026-11-03" }), wind: await call({ region: "SA", from: "2026-11-03", fuel: "wind" }), last: await call({ region: "sa,tas", from: "2026-11", page: 60 }), none5: await call({ region: "nsw", from: "2026-11-03" }), some: await call({ from: "2026-11-03", page: 1 }),
  gap: await call({ region: "tas", from: "2026-12-02" }), daily: await call({ region: "sa", from: "2026-11-30", to: "2026-12-02", detail: "daily" }), monthly: await call({ from: "2026-11", to: "2026-12", detail: "monthly" }), solar: await call({ region: "tas", from: "2026-11", detail: "monthly", fuel: "solar" }),
  hours: await call({ from: "2026-11", to: "2026-12-03", detail: "by_hour" }), long: await call({ from: "2014-06", to: "2026-12", detail: "by_hour" }), longRows: await call({ from: "2014-06", to: "2026-12", detail: "monthly", page: 2 }),
  before: [await call({ region: "sa", from: "2009-07", to: "2014-07", detail: "daily" }), await call({ region: "sa", from: "2009-07", to: "2014-07", detail: "by_hour" }), await call({ region: "sa", from: "2009-07", to: "2014-07" }), await call({ region: "sa", from: "2013-01", to: "2014-05-31" }), await call({ region: "sa", from: "2013-01", to: "2014-05-31", detail: "monthly" })],
  bad: [], };
for (const a of [{}, { from: "2026-13" }, { from: "2026-11-03", region: "wa" }, { from: "2014-05" }, { from: "2026-12-23" }, { from: "2026-11-03", region: "sa", page: 2 }, { from: "2026-11-05", to: "2026-11-01" }, { from: "2026-11", fuel: "gas" }]) out.bad.push((await call(a)).error);
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Curtailment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def test_every_5_minutes(self):
        a = self.r["five"]["answer"]
        d = a["days"][0]
        self.assertEqual((a["page"], a["pages"], d["region"], len(d["intervals"]), d["farms"]), (1, 1, "South Australia", 288, {"wind": 2, "solar": 1}))
        self.assertEqual(d["intervals"][0], {"interval_ending": "00:05", "price": 45.12, "wind_available": 100, "wind_curtailed": 40, "wind_curtailed_pct": 40, "solar_available": 0, "solar_curtailed": 0, "solar_curtailed_pct": None})
        self.assertEqual((d["intervals"][143]["wind_curtailed"], d["intervals"][144]["wind_curtailed"], d["intervals"][72]["solar_available"]), (40, 0, 50))
        self.assertLess(self.r["five"]["bytes"], 65000)
        self.assertNotIn("solar_available", self.r["wind"]["answer"]["days"][0]["intervals"][0])
        last = self.r["last"]["answer"]
        self.assertEqual((last["pages"], last["next_page"], last["days"][0]["date"], last["days"][0]["region"]), (60, None, "2026-11-30", "Tasmania"))
        self.assertIsNone(self.r["gap"]["answer"]["days"][0]["intervals"][0]["price"])
        self.assertIn("estimates", a["estimate"])
        self.assertIn("don't separate", self.r["five"]["note"])

    def test_missing_is_said(self):
        self.assertIn("No figures for wind farms and solar farms in New South Wales", self.r["none5"]["error"])
        self.assertEqual(self.r["some"]["answer"]["days_without_figures"], ["2026-11-03 New South Wales"])
        self.assertIsNone(self.r["gap"]["answer"]["days"][0]["intervals"][5]["wind_curtailed"])
        self.assertIn("No figures for solar farms in Tasmania", self.r["solar"]["error"])

    def test_days_and_months(self):
        a = self.r["daily"]["answer"]
        self.assertEqual([x["period"] for x in a["rows"]], ["2026-11-30", "2026-12-01", "2026-12-02"])
        self.assertEqual(a["rows"][0], {"period": "2026-11-30", "region": "South Australia", "days": 1, "wind": {"available_mwh": 2400, "curtailed_mwh": 480, "curtailed_pct": 20},
                                        "solar": {"available_mwh": 600, "curtailed_mwh": 0, "curtailed_pct": 0}, "wind_and_solar": {"available_mwh": 3000, "curtailed_mwh": 480, "curtailed_pct": 16}, "farms": {"wind": 2, "solar": 1}})
        self.assertEqual((a["rows"][2]["days_with_gaps"], a["whole_period"][0]["wind"]["available_mwh"], a["whole_period"][0]["farms"]["wind"]), (["2026-12-02"], 7200, 3))
        m = self.r["monthly"]["answer"]
        self.assertEqual([(x["period"], x["region"]) for x in m["rows"]], [(p, r) for p in ("2026-11", "2026-12") for r in ("South Australia", "Tasmania", "the NEM")])
        self.assertEqual((m["rows"][2]["wind"], m["rows"][2]["farms"], m["rows"][2]["days"]), ({"available_mwh": 144000, "curtailed_mwh": 28800, "curtailed_pct": 20}, {"wind": 4, "solar": 1}, 30))
        self.assertNotIn("solar", m["rows"][1])

    def test_the_average_day(self):
        a = self.r["hours"]["answer"]["average_day"]
        self.assertEqual([(x["region"], x["days"]) for x in a], [("South Australia", 32), ("Tasmania", 32), ("the NEM", 32)], "30 days of November and 2 of December's first 3: the 2nd has a gap")
        self.assertEqual((len(a[0]["hours"]), a[0]["hours"][0]), (24, {"hour_ending": "01:00", "wind_available": 100, "wind_curtailed": 40, "wind_curtailed_pct": 40, "solar_available": 0, "solar_curtailed": 0, "solar_curtailed_pct": None}))
        self.assertEqual((a[2]["hours"][6]["wind_available"], a[2]["hours"][6]["solar_available"], a[2]["hours"][12]["wind_curtailed"]), (200, 50, 0))
        self.assertIn("at most 25 region-years", self.r["long"]["error"])
        self.assertEqual(self.r["longRows"]["answer"]["from"], "2014-06-01")

    def test_nothing_before_june_2014_is_read(self):
        self.assertEqual([x["early"] for x in self.r["before"]], [[]] * 5)
        self.assertEqual(["No figures" in x.get("error", "") for x in self.r["before"]], [True, True, False, True, True])
        self.assertEqual(self.r["before"][2]["answer"]["days_without_figures"], ["2014-06-01 South Australia"])

    def test_few_files(self):
        self.assertLessEqual(max(x["reads"] for x in self.r.values() if isinstance(x, dict)), 40)

    def test_wrong_questions(self):
        want = ["Missing from", "Give from and to", "Unknown region", "No figures", "No figures", "There is 1 page", "from no later than to", "must be one of"]
        for said, part in zip(self.r["bad"], want):
            self.assertIn(part, said or "")


if __name__ == "__main__":
    unittest.main()
