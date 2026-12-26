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
  highest: { AA1: 660, BB1: 330 }, ran: { AA1: ["Alpha", "nsw", "2026-01-01", "2026-12-25"], BB1: ["Beta", "qld", "2026-01-01", "2026-12-25"] }, last_day: "2026-12-25", looked_to: "2026-12-25" };
files["stops/2025.json"] = { stops: [stop("BB1", "Beta", "qld", "2025-06-01 10:00", 310, "2025-06-01 11:00", 1)], highest: { BB1: 330 }, last_day: "2025-12-31" };
// Made before a stop was followed past the first weeks of the next year, with midnight as the next day's 00:00.
files["stops/2020.json"] = { stops: [stop("CC1", "Gamma", "vic", "2020-04-17 00:00", 500, "2020-04-17 02:55", 2.8), stop("CC1", "Gamma", "vic", "2020-12-20 20:00", 480, null, null)], highest: { CC1: 520 }, last_day: "2020-12-31" };
files["stops/2019.json"] = { stops: [], highest: { CC1: 520, DD1: 200 }, ran: { CC1: ["Gamma", "vic", "2019-01-01", "2019-12-31"], DD1: ["Delta", "sa", "2019-01-01", "2019-03-31"] }, last_day: "2019-12-31", looked_to: "2020-01-01" };
files["losses/factors.json"] = { newest_year: "2026-27", columns: ["loss_factor", "distribution_loss_factor", "loss_factor_for_charging"], units: {
  BAT1: { station: "Big Battery", region: "sa", fuel: "battery", type: "BIDIRECTIONAL", capacity_mw: 150, years: { "2025-26": [0.98, 1, 0.99], "2026-27": [0.96, 1, 0.99] } },
  BC1: { station: "Black Mountain", region: "qld", fuel: "black_coal", type: "GENERATOR", capacity_mw: 400, years: { "2026-27": [0.97, 1] } }, BR1: { station: "Brown Hill", region: "vic", fuel: "brown_coal", type: "GENERATOR", capacity_mw: 500, years: { "2026-27": [0.98, 1] } },
  MOVED: { station: "Moved Solar Farm", region: "tas", fuel: "solar", type: "GENERATOR", capacity_mw: 20, years: { "2025-26": [0.84, 1], "2026-27": [0.82, 1] }, changed: { "2025-26": [["2025-07-01", 0.8529], ["2025-07-29", 0.84]] } },
  PUMP: { station: "Hill Pumps", region: "tas", fuel: "hydro", type: "LOAD", capacity_mw: 90, years: { "2026-27": [1.04, 1] } }, DR1: { station: "Demand response", region: "tas", fuel: "other", type: "LOAD", capacity_mw: null, years: { "2026-27": [1, 1] } },
  DG_TAS1: { station: "TAS1 Dummy Generator", region: "tas", fuel: "other", type: "GENERATOR", capacity_mw: 3000, years: { "2026-27": [1, 1] } }, SF1: { station: "Sunny", region: "nsw", fuel: "solar", type: "GENERATOR", capacity_mw: 100, years: { "2025-26": [0.9, 1], "2026-27": [0.85, 1] } },
  SF2: { station: "Cloudy", region: "nsw", fuel: "solar", type: "GENERATOR", capacity_mw: 50, years: { "2026-27": [0.8, 1] } }, WF1: { station: "Windy", region: "vic", fuel: "wind", type: "GENERATOR", capacity_mw: 200, years: { "2025-26": [0.95, 1], "2026-27": [1.01, 1] } } } };
const lim = (c, type, n, top, words) => [c, words || `${c} words`, type, "why", n, 5, n * 2, top, "2026-10-01 10:00", 1];
files["limits/2026-10.json"] = { month: "2026-10", intervals: 8000, last_day: "2026-10-31", constraints: [lim("F_I+R6", "FCAS", 7000, 5), lim("N>>A", "Thermal", 1000, 9), lim("#AA1_E", "Quick", 10, 1), lim("V^B", "Voltage", 1200, 3), lim("NC_S_BAT1", "Non-Conformance", 9, 1), lim("NRM_SA1_NSW1", "Negative Residue", 8, 1), lim("CA_SPS_1", "Thermal", 7, 1)] };
files["limits/2026-11.json"] = { month: "2026-11", intervals: 8000, last_day: "2026-11-30", constraints: [lim("N>>A", "Thermal", 600, -50)] };
const farm = (a, c, b) => ({ station: "Blowy", region: "vic", fuel: "wind", capacity_mw: 500, intervals: a.map((x) => (x == null ? null : 288)), available: a, curtailed: c, curtailed_below_0: b });
files["farms/2026-10.json"] = { month: "2026-10", farms: { BL1: farm(Array(31).fill(100), Array(31).fill(20), Array(31).fill(15)) } };
files["farms/2026-11.json"] = { month: "2026-11", farms: { BL1: farm([100, null, 50], [0, null, 50], [0, null, null]) } };
files["opdemand/vic/2026.json"] = { days: 304, a_day: 48, values: Array.from({ length: 304 * 48 }, (_, i) => (i === 48 * 290 + 26 ? -20 : 4000)) };
const unit = (duid, station, region, fuel) => ({ duid, station, region, fuel });
files["bids/units.json"] = { units: { aa1: unit("AA1", "Alpha", "NSW1", "coal"), bb1: unit("BB1", "Beta", "QLD1", "coal"), cc1: unit("CC1", "Gamma", "VIC1", "coal"), dd1: unit("DD1", "Delta", "SA1", "coal"), gas1: unit("GAS1", "Gas Hill", "SA1", "gas"), yw1: unit("YW1", "HILL 'W' POWER STATION", "VIC1", "coal") } }; files["status.json"] = { latest_day: "2026-12-25" }; files["index.json"] = { regions: { nsw: { last: "2026-12-25" } } };
const get = async (k) => (files[k] ? { text: async () => JSON.stringify(files[k]), json: async () => files[k], size: 1 } : null), env = { SITE: { get, head: get } }, now = Date.parse("2026-12-25T15:02:00Z");
const ask = async (n, a) => { const r = await runTool(env, n, a, now, null), b = r.structuredContent || JSON.parse(r.content[0].text); return b.error ? { error: b.error } : b.answer; };
out.stops = [await ask("sudden_stops", {}), await ask("sudden_stops", { from: "2025", to: "2026", region: "qld", sort: "newest", limit: 1 }), await ask("sudden_stops", { from: "2026-02" }), await ask("sudden_stops", { unit: "GAS1" }), await ask("sudden_stops", { from: "2026", station: "alph" })];
out.unknown = {}; for (const [k, a] of Object.entries({ station: { from: "2026", station: "Alfa" }, unit: { from: "2026", unit: "ZZ9" }, tas: { region: "tas" }, gas: { from: "2026", station: "gas hill" }, not_then: { from: "2026", station: "gamma" }, state: { from: "2026", region: "sa" }, closed: { from: "2019-06", unit: "DD1" } })) out.unknown[k] = (await ask("sudden_stops", a)).error || "";
files["stops/2024.json"] = { stops: [stop("YW1", "HILL 'W' POWER STATION", "vic", "2024-12-30 24:00", 350, "2025-01-02 00:05", 48), stop("YW1", "HILL 'W' POWER STATION", "vic", "2024-03-01 10:00", 340, "2024-03-01 12:05", 2)], highest: { YW1: 380 }, last_day: "2024-12-31", looked_to: "2026-12-25" };
out.past = [await ask("sudden_stops", { from: "2024", station: "Hill W" }), await ask("sudden_stops", { from: "2024", station: "hill “w” power" }), await ask("search", { query: "Hill W" }), await ask("sudden_stops", { from: "2026-12-26" })];
out.older = [await ask("sudden_stops", { from: "2020-04-16", to: "2020-04-16" }), await ask("sudden_stops", { from: "2020-12", unit: "CC1" }), await ask("sudden_stops", { from: "2026", region: "nem" }), await ask("sudden_stops", { from: "2026", region: "sa, qld" })];
out.losses = [await ask("loss_factors", { station: "sunny" }), await ask("loss_factors", { region: "nsw", sort: "biggest_fall" }), await ask("loss_factors", { fuel: "solar", year: "2025-26" }), await ask("loss_factors", { year: "2026-28" }), await ask("loss_factors", { year: "2012" })];
out.factors = { battery: await ask("loss_factors", { unit: "BAT1" }), highest: await ask("loss_factors", { sort: "highest", region: "nem" }), coal: await ask("loss_factors", { fuel: "coal" }), brown: await ask("loss_factors", { fuel: "Brown Coal" }), batteries: await ask("loss_factors", { fuel: "batteries" }),
  bad: await ask("loss_factors", { fuel: "uranium" }), moved: await ask("loss_factors", { unit: "MOVED" }), tas: await ask("loss_factors", { region: "tas" }), pump: await ask("loss_factors", { station: "hill pumps" }), short: await ask("loss_factors", { station: "l", limit: 2 }) };
{ const { columns, ...old } = files["losses/factors.json"]; files["losses/factors.json"] = { ...old, units: { BAT1: { ...old.units.BAT1, years: { "2026-27": [0.99, 1] } } } }; out.factors.old = await ask("loss_factors", { unit: "BAT1", year: "2026-27", station: "battery" }); }
out.limits = [await ask("network_limits", { from: "2026-10", to: "2026-11", region: "nsw" }), await ask("network_limits", { from: "2026-10" }), await ask("network_limits", { from: "2026-10", date: "2026-10-01" }), await ask("network_limits", { region: "nsw" }), await ask("network_limits", { from: "2026-10", constraint: "nothing" })];
out.sa = await ask("network_limits", { from: "2026-10", region: "sa" }); out.nem = [await ask("network_limits", { from: "2026-10", region: "nem" }), await ask("network_limits", { from: "2026-10", region: "the moon" })];
out.words = (await runTool(env, "network_limits", { from: "2026-10" }, now, null)).structuredContent.definitions;
const { statesOf, unitRegions } = await import(new URL("limitstates.js", process.argv[1]).href), at = unitRegions(files["bids/units.json"].units);
out.flows = Object.fromEntries([["N_X_MBTE2_B", "Out= two Directlink cables, Qld to NSW limit"], ["S:VS_650_HY_TEST", "SA to VIC on Heywood and Murraylink combined upper transfer limit of 650 MW"], ["S>VMLMHNW1", "Out = Monash to North West Bend, limit Murraylink (SA to Vic) to avoid overloading a line"], ["V_SHWF_FLT_286", "Limit Stockyard Hill wind farm to 286 MW if Heywood flow is above 400 MW (SA to VIC direction)"]].map(([c, w]) => [c, statesOf(c, w, at).join(" ")]));
out.states = Object.fromEntries([["N>>N_NIL_1"], ["N^^Q_NIL_B1"], ["V>SML_VFRB_7"], ["S>SETXH1_SETXH2"], ["VS_600_TEST"], ["SVML_ZERO"], ["QNTE_ROC"], ["QNI_SOUTH_400_DYN"], ["V_T_NIL_FCSPS"], ["N_X_MBTE_3B"], ["NC_V_YWPS4"], ["NSA_S_POR01_05"], ["NSA_T^T_NIL_BL_5_DS"], ["C_Q_WAMBOWF1_072"],
  ["NRM_TAS1_VIC1"], ["SA_ISLE_STRENGTH"], ["QLD_STHN_ISLE_A"], ["L_PEC_NIL"], ["I_VS_NS_700", "VIC to SA on Heywood + NSW to SA on PEC upper transfer limit"], ["I_CTRL_ISSUE_ML", "DC Link Control Issue Constraint for Murraylink"], ["CA_BRIS_52460E76_1", "Constraint Automation, O/L XFMR T_1@R_TOWN@SA for CTG LS6W"], ["CA_SPS_3D7381B8_01", "O/L HWTS"],
  ["#STAN-4_E", "QSTN4.ENERGY * 1 <= 365 (Wt = 360)"], ["#TORRA1_P_E", "STSA1.ENERGY * 1 <= 0"], ["#V-S-MNSP1_I_E", "V-S-MNSP1.ENERGY * -1 = 3"], ["#NSW1_E_20250926", "Multiple NSW1 LHS <= 100"], ["#R035783_031_RAMP_F", "Hard Ramping constraint for constraint V^SML_BUDP_3, Effective Date: 01/01/2024"],
  ["$BB1", null], ["#SSE_CC1_8", "Minimum unit target for DUID CC1 required"], ["F_I+R6"], ["XYZ"]].map(([c, w]) => [c, statesOf(c, w, at).join(" ")]));
out.farm = [await ask("curtailment", { station: "blowy", from: "2026-10", to: "2026-11" }), await ask("curtailment", { unit: "BL1", from: "2026-11-03", detail: "daily" }), await ask("curtailment", { unit: "ZZ", from: "2026-10" })];
out.refused = []; for (const a of [{ detail: "by_hour" }, { detail: "5min" }, { fuel: "solar" }, { region: "nsw" }, { station: "blowy" }]) out.refused.push((await ask("curtailment", { unit: "BL1", from: "2026-10", ...a })).error || "");
out.kept = await ask("curtailment", { unit: "BL1", from: "2026-10", fuel: "wind", region: "vic" });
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
        self.assertEqual((year["from"], year["to"], year["stops"], year["biggest_mw_lost"], year["hours_off"], year["not_back_yet"]), ("2026-01-01", "2026-12-25", 3, 600.4, 71.9, 1), "10 and 48 hours, and the 13.9 so far of the one still off")
        self.assertEqual({k: year["list"][1][k] for k in ("running_again", "hours_off", "still_off_at_end_of")}, {"running_again": None, "hours_off": 13.9, "still_off_at_end_of": "2026-12-25"})
        self.assertEqual([x["mw_lost"] for x in year["list"]], [600.4, 500, 300])
        self.assertEqual((year["by_unit"][0]["unit"], year["by_unit"][0]["stops"], year["by_station"][0]["station"]), ("AA1", 2, "Alpha"))
        self.assertEqual((qld["stops"], len(qld["list"]), qld["listed"], qld["list"][0]["last_reading_before"]), (2, 1, 1, "2026-06-01 10:00"))
        self.assertEqual((feb["stops"], alpha["stops"]), (1, 2))
        self.assertIn("coal units only", gas["error"])

    def test_what_isnt_counted_and_hours_past_the_period(self):
        year, qld, feb, _, _ = self.out["stops"]
        self.assertIn("under 60% of their year's highest output", year["not_counted"])
        self.assertIn("may not be the latest coal unit to stop", year["not_counted"])
        self.assertIn("use planned_outages", year["days_not_in_yet"], "asked to today, 26 December: readings are in to the 25th")
        self.assertNotIn("days_not_in_yet", feb)
        self.assertNotIn("hours_off_in_period", year, "all of it falls in the period, or up to the last day in")
        old, quoted, found, today = self.out["past"]
        self.assertEqual((old["stops"], old["hours_off"], old["hours_off_in_period"], old["by_station"][0]["hours_off_in_period"]), (2, 50, 25.9, 25.9), "2 hours, and to midnight on 31 December")
        self.assertIn("after one of these stops the unit was still off at the end of 2024-12-31", old["hours_past_the_period"])
        self.assertEqual([x.get("hours_off_in_period") for x in old["list"]], [23.9, None])
        self.assertEqual((quoted["stops"], [x["unit"] for x in found["units"]]), (2, ["YW1"]), "whatever the quote marks and case")
        self.assertIn("use planned_outages: coal_units_now", today["error"])

    def test_what_it_does_not_know_is_not_no_stops(self):
        e = self.out["unknown"]
        self.assertIn('No power station with "Alfa" in its name', e["station"])
        self.assertIn('No unit with the code "ZZ9"', e["unit"])
        self.assertIn("Tasmania has no coal", e["tas"])
        self.assertIn("Gas Hill has no coal units", e["gas"])
        self.assertIn("Gamma had no coal unit running from 2026-01-01 to 2026-12-25", e["not_then"])
        self.assertIn("No coal unit ran from 2026-01-01 to 2026-12-25 in South Australia", e["state"])
        self.assertIn("DD1 (Delta) didn't run from 2019-06-01", e["closed"], "it last ran in March")

    def test_older_files_and_the_whole_nem(self):
        midnight, off, nem, two = self.out["older"]
        self.assertEqual((midnight["stops"], midnight["list"][0]["last_reading_before"]), (1, "2020-04-16 24:00"), "midnight belongs to the day that is ending")
        self.assertEqual((off["not_back_yet"], off["list"][0]["still_off_at_end_of"], off["hours_off"]), (1, "2021-02-14", 1347.9), "only as far as the file was followed")
        self.assertEqual((nem["stops"], nem["regions"]), (3, ["New South Wales", "Queensland"]))
        self.assertEqual((two["regions"], two["no_coal_units_then"]), (["Queensland"], ["South Australia"]))

    def test_loss_factors(self):
        one, falls, solar, bad, old = self.out["losses"]
        self.assertEqual((one["year"], one["units"][0]["mlf"], one["units"][0]["mlf_change"], one["units"][0]["every_year"]), ("2026-27", 0.85, -0.05, {"2025-26": 0.9, "2026-27": 0.85}))
        self.assertEqual([x["unit"] for x in falls["units"]], ["SF1"], "one with no year before has no change to rank")
        self.assertEqual((solar["units_found"], solar["average_mlf"]), (2, 0.87))
        self.assertIn("2026-27", bad["error"])
        self.assertIn("No loss factors on hand for 2012-13", old["error"])

    def test_a_battery_has_two_factors(self):
        f = self.out["factors"]
        b = f["battery"]["units"][0]
        self.assertEqual({k: b[k] for k in b if k.startswith("mlf")}, {"mlf_selling": 0.96, "mlf_charging": 0.99, "mlf_selling_year_before": 0.98, "mlf_charging_year_before": 0.99, "mlf_selling_change": -0.02, "mlf_charging_change": 0})
        self.assertEqual(b["every_year"]["2025-26"], {"mlf_selling": 0.98, "mlf_charging": 0.99})
        self.assertEqual([x["unit"] for x in f["highest"]["units"]], ["WF1", "BR1", "BC1", "BAT1", "SF1", "MOVED", "SF2"], "the battery by what it sells; the pump, demand response and the dummy left out")
        self.assertEqual((f["highest"]["units_found"], f["highest"]["average_mlf"], f["highest"]["loads_and_dummies_left_out"]), (7, 0.9129, 3))
        old = f["old"]["units"][0]
        self.assertEqual((old["mlf_selling"], old["mlf_charging"]), (None, 0.99), "a file from before the second factor was read has only the one for charging")

    def test_fuels_loads_and_changes_in_a_year(self):
        f = self.out["factors"]
        self.assertEqual([(x["unit"], x["fuel"]) for x in f["coal"]["units"]], [("BC1", "coal"), ("BR1", "coal")])
        self.assertEqual(([x["unit"] for x in f["brown"]["units"]], [x["unit"] for x in f["batteries"]["units"]]), (["BR1"], ["BAT1"]))
        self.assertIn("isn't one of the fuels: coal", f["bad"]["error"])
        m = f["moved"]["units"][0]
        self.assertEqual((m["mlf_year_before"], m["mlf_change"], m["changed_during_year"]), (0.84, -0.02, {"2025-26": [{"from": "2025-07-01", "mlf": 0.8529}, {"from": "2025-07-29", "mlf": 0.84}]}))
        self.assertEqual((f["tas"]["units_found"], f["tas"]["average_mlf"], f["tas"]["loads_and_dummies_left_out"]), (1, 0.82, 3))
        self.assertEqual((f["pump"]["units"][0]["mlf"], f["short"]["units_found"], f["short"]["listed"], len(f["short"]["units"])), (1.04, 5, 2, 2), "a list cut short says so")

    def test_limits_over_months(self):
        nsw, all_, both, day, none = self.out["limits"]
        self.assertEqual([(x["constraint"], x["states"]) for x in nsw["constraints"]], [("N>>A", ["New South Wales"]), ("#AA1_E", ["New South Wales"]), ("NRM_SA1_NSW1", ["New South Wales", "South Australia"])], "not every code that begins with N; frequency services left out")
        self.assertEqual((nsw["in_no_state"], [x["constraint"] for x in self.out["sa"]["constraints"]]), (1, ["NC_S_BAT1", "NRM_SA1_NSW1"]))
        self.assertEqual({k: nsw["constraints"][0][k] for k in ("hours_binding", "share_of_time_pct", "days", "average_marginal_value", "largest_marginal_value")},
                         {"hours_binding": 133.3, "share_of_time_pct": 10, "days": 10, "average_marginal_value": 2, "largest_marginal_value": -50})
        self.assertEqual((all_["constraints"][0]["constraint"], all_["found"], all_["frequency_service_limits"]["found"], all_["frequency_service_limits"]["most_often_binding"][0]["constraint"]), ("V^B", 6, 1, "F_I+R6"), "frequency services apart")
        self.assertEqual((self.out["nem"][0]["found"], "Unknown region" in self.out["nem"][1]["error"]), (6, True))
        self.assertIn("penalty", self.out["words"]["average_marginal_value"])
        self.assertTrue(both["error"] and day["error"] and "nothing" in none["error"])

    def test_a_flow_that_only_the_words_name(self):
        self.assertEqual(self.out["flows"], {"N_X_MBTE2_B": "nsw qld", "S:VS_650_HY_TEST": "sa vic", "S>VMLMHNW1": "sa vic", "V_SHWF_FLT_286": "vic"}, "the last only mentions a flow")

    def test_the_states_a_limit_is_in(self):
        self.assertEqual(self.out["states"], {
            "N>>N_NIL_1": "nsw", "N^^Q_NIL_B1": "nsw qld", "V>SML_VFRB_7": "sa vic", "S>SETXH1_SETXH2": "sa", "VS_600_TEST": "sa vic", "SVML_ZERO": "sa vic", "QNTE_ROC": "nsw qld", "QNI_SOUTH_400_DYN": "nsw qld", "V_T_NIL_FCSPS": "tas vic", "N_X_MBTE_3B": "nsw",
            "NC_V_YWPS4": "vic", "NSA_S_POR01_05": "sa", "NSA_T^T_NIL_BL_5_DS": "tas", "C_Q_WAMBOWF1_072": "qld", "NRM_TAS1_VIC1": "tas vic", "SA_ISLE_STRENGTH": "sa", "QLD_STHN_ISLE_A": "qld", "L_PEC_NIL": "nsw sa vic", "I_VS_NS_700": "nsw sa vic", "I_CTRL_ISSUE_ML": "sa vic",
            "CA_BRIS_52460E76_1": "sa", "CA_SPS_3D7381B8_01": "", "#STAN-4_E": "qld", "#TORRA1_P_E": "sa", "#V-S-MNSP1_I_E": "sa vic", "#NSW1_E_20250926": "nsw", "#R035783_031_RAMP_F": "sa vic", "$BB1": "qld", "#SSE_CC1_8": "vic", "F_I+R6": "", "XYZ": ""})

    def test_one_farm(self):
        months, day, none = self.out["farm"]
        w = months["whole_period"]
        self.assertEqual((w["days"], w["available_mwh"], w["curtailed_mwh"], w["curtailed_pct"]), (33, 3250, 670, 20.6))
        self.assertNotIn("curtailed_while_price_below_0_mwh", w, "a day's price isn't on hand")
        self.assertEqual((months["rows"][0]["period"], months["rows"][0]["curtailed_while_price_below_0_mwh"], months["rows"][0]["that_share_of_curtailed_pct"]), ("2026-10", 465, 75))
        self.assertEqual((day["rows_by"], day["rows"][0]["period"], day["rows"][0]["curtailed_pct"]), ("day", "2026-11-03", 100))
        self.assertIn("No wind or solar farm", none["error"])
        by_hour, five, solar, nsw, both = self.out["refused"]
        self.assertTrue(all("ask for detail: daily or monthly" in e for e in (by_hour, five)), "never months given for hours")
        self.assertTrue(all("Blowy is a wind farm in Victoria" in e for e in (solar, nsw)))
        self.assertIn("not both", both)
        self.assertEqual(self.out["kept"]["whole_period"]["days"], 31)

    def test_operational_demand(self):
        r = self.out["demand"]["rows"][0]
        self.assertEqual((r["measure"], r["lowest_mw"], r["lowest_at"]), ("operational_demand", -20, "2026-10-18 13:30"), "the end of the half hour")
        self.assertEqual(r["part_of_period"], "2026-01-01 to 2026-10-31 only")


if __name__ == "__main__":
    unittest.main()
