// Tools of the MCP server kept in files of their own. mcp.js holds the first ones and the parts every tool shares, which it
// passes in as `kit`; each file here adds its tool with kit.tool(...), and its checks of a question's words with kit.CHECK.
// A tool whose answer isn't a plain record of what happened puts its own `note` in what it returns.
import records from "./records.js";
import spikeDetail from "./spike_detail.js";
import emissionsUsed from "./emissions_used.js";
import curtailment from "./curtailment.js";
import fuelTypes from "./fuel_types.js";
import batteries from "./batteries.js";
import bidChanges from "./bid_changes.js";
import model2050 from "./model_2050.js";
import todaysDollars from "./todays_dollars.js";
import projects from "./projects.js";
import temperature from "./temperature.js";
import forecastRecord from "./forecast_record.js";
import frequencyEarnings from "./frequency_earnings.js";
import intervalStats from "./interval_stats.js";
import suddenStops from "./sudden_stops.js";
import lossFactors from "./loss_factors.js";
import plannedOutages from "./planned_outages.js";
import fuelParts from "./fuel_parts.js";

export function addTools(kit) { for (const add of [records, spikeDetail, emissionsUsed, curtailment, fuelTypes, batteries, bidChanges, model2050, todaysDollars, projects, temperature, forecastRecord, frequencyEarnings, intervalStats, suddenStops, lossFactors, plannedOutages, fuelParts]) add(kit); }
