"""The MCP server's sudden_stops and loss_factors, whole months of network_limits, one farm's curtailment, and operational demand in
interval_stats, on made-up figures."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = r"""
const { runTool } = await import(process.argv[1]), files = {}, out = {};
const stop = (u, st, r, t, mw, back, off) => [u, st, r, t, mw, 90, 5, back, off];
files["stops/2026.json"] = { stops: [stop("AA1", "Alpha", "nsw", "2026-02-01 10:00", 600.4, "2026-02-01 20:00", 10), stop("BB1", "Beta", "qld", "2026-06-01 10:00", 300, "2026-06-03 10:00", 48), stop("AA1", "Alpha", "nsw", "2026-12-25 10:00", 500, null, null)],
  highest: { AA1: 660, BB1: 330 }, last_day: "2026-12-25" };
files["stops/2025.json"] = { stops: [stop("BB1", "Beta", "qld", "2025-06-01 10:00", 310, "2025-06-01 11:00", 1)], highest: { BB1: 330 }, last_day: "2025-12-31" };
files["losses/factors.json"] = { newest_year: "2026-27", units: { SF1: { station: "Sunny", region: "nsw", fuel: "solar", type: "GENERATOR", capacity_mw: 100, years: { "2025-26": [0.9, 1], "2026-27": [0.85, 1] } },
  SF2: { station: "Cloudy", region: "nsw", fuel: "solar", type: "GENERATOR", capacity_mw: 50, years: { "2026-27": [0.8, 1] } }, WF1: { station: "Windy", region: "vic", fuel: "wind", type: "GENERATOR", capacity_mw: 200, years: { "2025-26": [0.95, 1], "2026-27": [1.01, 1] } } } };
const lim = (c, type, n, top) => [c, `${c} words`, type, "why", n, 5, n * 2, top, "2026-10-01 10:00", 1];
files["limits/2026-10.json"] = { month: "2026-10", intervals: 8000, last_day: "2026-10-31", constraints: [lim("F_I+R6", "FCAS", 7000, 5), lim("N>>A", "Thermal", 1000, 9), lim("#N1", "Quick", 10, 1), lim("V^B", "Voltage", 1200, 3)] };
files["limits/2026-11.json"] = { month: "2026-11", intervals: 8000, last_day: "2026-11-30", constraints: [lim("N>>A", "Thermal", 600, -50)] };
const farm = (a, c, b) => ({ station: "Blowy", region: "vic", fuel: "wind", capacity_mw: 500, intervals: a.map((x) => (x == null ? null : 288)), available: a, curtailed: c, curtailed_below_0: b });
files["farms/2026-10.json"] = { month: "2026-10", farms: { BL1: farm(Array(31).fill(100), Array(31).fill(20), Array(31).fill(15)) } };
files["farms/2026-11.json"] = { month: "2026-11", farms: { BL1: farm([100, null, 50], [0, null, 50], [0, null, null]) } };
files["opdemand/vic/2026.json"] = { days: 304, a_day: 48, values: Array.from({ length: 304 * 48 }, (_, i) => (i === 48 * 290 + 26 ? -20 : 4000)) };
files["bids/units.json"] = { units: {} }; files["status.json"] = { latest_day: "2026-12-25" }; files["index.json"] = { regions: { nsw: { last: "2026-12-25" } } };
const get = async (k) => (files[k] ? { text: async () => JSON.stringify(files[k]), json: async () => files[k], size: 1 } : null), env = { SITE: { get, head: get } }, now = Date.parse("2026-12-25T15:02:00Z");
const ask = async (n, a) => { const r = await runTool(env, n, a, now, null), b = r.structuredContent || JSON.parse(r.content[0].text); return b.error ? { error: b.error } : b.answer; };
out.stops = [await ask("sudden_stops", {}), await ask("sudden_stops", { from: "2025", to: "2026", region: "qld", sort: "newest", limit: 1 }), await ask("sudden_stops", { from: "2026-02" }), await ask("sudden_stops", { unit: "GAS1" }), await ask("sudden_stops", { from: "2026", station: "alph" })];
out.losses = [await ask("loss_factors", { station: "sunny" }), await ask("loss_factors", { region: "nsw", sort: "biggest_fall" }), await ask("loss_factors", { fuel: "solar", year: "2025-26" }), await ask("loss_factors", { year: "2026-28" }), await ask("loss_factors", { year: "2012" })];
out.limits = [await ask("network_limits", { from: "2026-10", to: "2026-11", region: "nsw" }), await ask("network_limits", { from: "2026-10" }), await ask("network_limits", { from: "2026-10", date: "2026-10-01" }), await ask("network_limits", { region: "nsw" }), await ask("network_limits", { from: "2026-10", constraint: "nothing" })];
out.farm = [await ask("curtailment", { station: "blowy", from: "2026-10", to: "2026-11" }), await ask("curtailment", { unit: "BL1", from: "2026-11-03", detail: "daily" }), await ask("curtailment", { unit: "ZZ", from: "2026-10" })];
out.demand = await ask("interval_stats", { measure: "operational demand", region: "vic", from: "2026" });
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't installed")
class GapTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata/src/mcp.js").as_uri()], capture_output=True, text=True, timeout=120)
        assert run.returncode == 0, run.stderr[-3000:]
        cls.out = json.loads(run.stdout)

    def test_sudden_stops(self):
        year, qld, feb, gas, alpha = self.out["stops"]
        self.assertEqual((year["from"], year["to"], year["stops"], year["biggest_mw_lost"], year["hours_off"], year["not_back_yet"]), ("2026-01-01", "2026-12-25", 3, 600.4, 58, 1))
        self.assertEqual([x["mw_lost"] for x in year["list"]], [600.4, 500, 300])
        self.assertEqual((year["by_unit"][0]["unit"], year["by_unit"][0]["stops"], year["by_station"][0]["station"]), ("AA1", 2, "Alpha"))
        self.assertEqual((qld["stops"], len(qld["list"]), qld["listed"], qld["list"][0]["last_reading_before"]), (2, 1, 1, "2026-06-01 10:00"))
        self.assertEqual((feb["stops"], alpha["stops"]), (1, 2))
        self.assertIn("coal units only", gas["error"])

    def test_loss_factors(self):
        one, falls, solar, bad, old = self.out["losses"]
        self.assertEqual((one["year"], one["units"][0]["mlf"], one["units"][0]["mlf_change"], one["units"][0]["every_year"]), ("2026-27", 0.85, -0.05, {"2025-26": 0.9, "2026-27": 0.85}))
        self.assertEqual([x["unit"] for x in falls["units"]], ["SF1"], "one with no year before has no change to rank")
        self.assertEqual((solar["units_found"], solar["average_mlf"]), (1, 0.9))
        self.assertIn("2026-27", bad["error"])
        self.assertIn("No loss factors on hand for 2012-13", old["error"])

    def test_limits_over_months(self):
        nsw, all_, both, day, none = self.out["limits"]
        self.assertEqual([x["constraint"] for x in nsw["constraints"]], ["N>>A", "#N1"], "AEMO's names for the state, frequency services left out")
        self.assertEqual({k: nsw["constraints"][0][k] for k in ("hours_binding", "share_of_time_pct", "days", "average_marginal_value", "largest_marginal_value")},
                         {"hours_binding": 133.3, "share_of_time_pct": 10, "days": 10, "average_marginal_value": 2, "largest_marginal_value": -50})
        self.assertEqual((all_["constraints"][0]["constraint"], all_["constraints"][0]["limit_type"], all_["found"]), ("F_I+R6", "frequency service", 4))
        self.assertTrue(both["error"] and day["error"] and "nothing" in none["error"])

    def test_one_farm(self):
        months, day, none = self.out["farm"]
        w = months["whole_period"]
        self.assertEqual((w["days"], w["available_mwh"], w["curtailed_mwh"], w["curtailed_pct"]), (33, 3250, 670, 20.6))
        self.assertNotIn("curtailed_while_price_below_0_mwh", w, "a day's price isn't on hand")
        self.assertEqual((months["rows"][0]["period"], months["rows"][0]["curtailed_while_price_below_0_mwh"], months["rows"][0]["that_share_of_curtailed_pct"]), ("2026-10", 465, 75))
        self.assertEqual((day["rows_by"], day["rows"][0]["period"], day["rows"][0]["curtailed_pct"]), ("day", "2026-11-03", 100))
        self.assertIn("No wind or solar farm", none["error"])

    def test_operational_demand(self):
        r = self.out["demand"]["rows"][0]
        self.assertEqual((r["measure"], r["lowest_mw"], r["lowest_at"]), ("operational_demand", -20, "2026-10-18 13:30"), "the end of the half hour")
        self.assertEqual(r["part_of_period"], "2026-01-01 to 2026-10-31 only")


if __name__ == "__main__":
    unittest.main()
