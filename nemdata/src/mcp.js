// The data site's MCP server, at /mcp: AI tools (Claude's connectors and others) can ask it about the NEM's
// figures and get answers from the same ready-made files the pages read. No AI runs here, no key is needed,
// nothing is written, and the private store of AEMO's raw files isn't reachable from this Worker at all.
//
// Transport: MCP's streamable HTTP, for both eras of the protocol on the one endpoint. A POST carries one JSON-RPC
// message and gets JSON back; notifications get 202 with no body; batches are refused. There is no server-sent event
// stream, so GET and DELETE get 405, as the specifications allow (a browser's GET goes to the Connect page).
//  - Modern (2026-07-28): no handshake and no sessions; every request carries its protocol version in _meta and in the
//    MCP-Protocol-Version header, with Mcp-Method (and Mcp-Name for tools/call) mirrored from the body, and each is
//    checked (400 and HeaderMismatch, -32020, if they differ). server/discover says what's supported; an unknown method
//    gets 404 with -32601.
//  - Legacy (2025-11-25, 2025-06-18, 2025-03-26, 2024-11-05): initialize, then requests with the session number it gave
//    (Mcp-Session-Id, made up on the spot with a check of its own, not stored). A session number this server didn't
//    give gets 404, so the client starts again.
// A protocol version the server doesn't support, in the header or _meta, gets 400 and UnsupportedProtocolVersionError
// (-32022) listing the versions it does.
//
// Limits: 1,200 requests a minute from one address (MCP_ADDRESS; the data route's SCRAPE where that isn't bound), as
// AI services send many people's questions from the same addresses; and, for legacy sessions, 120 a minute per session
// (MCP_SESSION). A refusal is a JSON-RPC error with the request's id, retry_after_seconds in its data, and Retry-After.
//
// Answers are kept at Cloudflare's edge, keyed by the tool and its arguments, so a repeated question reads
// no files: for an hour when every file read is a finished month, a minute when it read today's live
// figures, else 5 minutes.
//
// Every tool's answer carries what the figures mean (definitions), the data version (/data/version.json and
// the built_at of each file read), NEM time, the AEMO credit, and "This shows what happened, as AEMO records
// it. It says nothing about why." (emissions and fuel_revenue say they are estimates instead). The data site's wording rules apply to every text here: say what the data
// records, never why; name fuels and regions in summaries, never rank companies (a unit's own answer gives
// the company AEMO lists for it, as the bid pages do).

import { cachePolicy, edgeKey, edgeOrigin, generation, remembered, shared } from "./cache.js";
import { kindOf, newest as newestFigures, readings } from "./newest.js";
import { FIRST_FIGURES, RECENT_DAYS, RECENT_FILE, RECENT_FROM, SERVICE_KEYS, recentDoc } from "./recent.js";
import { FORECAST_FILE, FORECAST_LABEL, forecastDoc } from "./forecast.js";
import { LIVE_FILE, liveDoc } from "./today.js";
import { brief, inOrder, matching, openRows } from "./rebidrows.js";
import { addTools } from "./more/index.js";
import { statesOf, unitRegions } from "./limitstates.js";

export const MCP_PATH = "/mcp";
// Releases of the MCP server: the newest is its version in serverInfo. Add a line with every change to its tools,
// answers or protocol handling.
export const RELEASES = [
  ["0.1.0", "2026-12-19", "Eight read-only tools over the published files"],
  ["1.0.0", "2026-12-19", "Both protocol eras (2026-07-28 and 2025-11-25 back to 2024-11-05), arguments checked against each schema, output schemas, the data version on errors, search paging"],
  ["1.1.0", "2026-12-20", "A burst of first requests reads each file once; a zero flow counts once, as no flow; resultType only for 2026-07-28 clients; initialize needs protocolVersion; tools/list carries ttlMs and cacheScope for 2026-07-28"],
  ["1.2.0", "2026-12-20", "The finest detail by default: day_on_the_grid, power_flows and unit_bids give every 5-minute interval (intervals); detail: hourly gives hourly averages as before"],
  ["1.2.1", "2026-12-20", "Output schemas describe the answers of day_on_the_grid, power_flows and unit_bids, their intervals and hourly rows included; an optional argument given as null counts as not given, as the input schemas now say"],
  ["1.3.0", "2026-12-21", "bid_stack: a region's bid stack for each 5-minute interval of a day, unit by unit (every offer sorted by price, with what was dispatched, each unit's dispatch target, the price and what set it), paged; hourly or grouped by fuel or price step on request. search: filters for region, fuel and kind, so a region's units come in one call. Descriptions say wind farms, solar farms and batteries are included and which tools give 5-minute data"],
  ["1.3.1", "2026-12-21", "Kept answers are keyed by the server's version as well as the data's, so a new release never answers from an older version's copies. bid_stack pages are about 60 KB, and it says when a month's price-setter records aren't published yet"],
  ["1.4.0", "2026-12-21", "who_set_the_price: any range of months, all regions at once; full detail by default (every 5-minute interval's price-setting offers with unit, station, company, fuel and offer price, paged); detail: monthly gives the AER-style fuel counts as before plus counts by unit and company"],
  ["1.5.0", "2026-12-21", "unit_history: one unit or a station's units over days or months; full 5-minute detail by default (target, price, availability, MW by band, band prices), paged; daily or monthly summaries on request (energy, hours running and at zero, average price received, revenue, offers below $0, capacity factor)"],
  ["1.6.0", "2026-12-21", "prices: any period, one region, several or all five at once (the default); full detail by default (every 5-minute price, with the half-hourly trading price before October 2021), paged; detail: daily or monthly gives the summary rows as before, now for each region, with each region's whole period"],
  ["1.7.0", "2026-12-21", "fuel_mix: output by fuel over any period, one region, several or all five; full detail by default (every 5-minute interval's output by fuel, charging, demand, net imports and half-hourly rooftop solar), paged; daily or monthly rows on request (energy and share by fuel, charging, net imports, demand), with the whole NEM when all five are asked"],
  ["1.7.1", "2026-12-21", "fuel_mix: 144 daily or monthly rows a page (about 60 KB)"],
  ["1.8.0", "2026-12-21", "interconnector_flows: flows over any period, one interconnector, several or all; full detail by default (every 5-minute interval's flow, limits and end prices), paged; daily or monthly rows on request (hours and energy each way, largest flows, hours with no flow, hours at a limit or held by one), with each interconnector's whole period"],
  ["1.9.0", "2026-12-21", "rank_units: every unit in a region, several regions or the NEM ranked by energy, consumption, capacity, capacity factor, share or MW offered below $0, revenue, average price received or how often it ran, over a month or up to 12; every figure for every unit, paged; fuel and kind filters"],
  ["1.9.1", "2026-12-21", "who_set_the_price: 3 region-months a page of monthly counts (about 60 KB with the units and companies named)"],
  ["1.10.0", "2026-12-21", "price_spikes: every 5-minute interval above a chosen level (default $300/MWh) over any period, one region, several or all five; each day above it with its highest price, the count and each interval's time and price, paged; the count of days above the level for the whole period"],
  ["1.10.1", "2026-12-21", "unit_bids: band prices are described as the unit offered them, before AEMO's loss factors (they were wrongly described as after them)"],
  ["1.11.0", "2026-12-21", "price_spikes pages filled to about 60 KB; interconnector_flows and power_flows take common names (Basslink, Heywood, QNI, Terranora or Directlink, Murraylink, VNI, EnergyConnect) and name each interconnector; who_set_the_price detail: fuels (a year of all regions on one page); fuel_detail (AEMO's words for units outside the main fuel groups) in search, unit_bids, unit_history, rank_units, bid_stack and who_set_the_price; bid_stack says its targets cover only units that bid"],
  ["1.11.1", "2026-12-21", "who_set_the_price detail: fuels gives each fuel's share and average price offered (share by hour stays with detail: monthly), so a year of all regions is about 40 KB"],
  ["1.11.2", "2026-12-21", "unit_bids gives the unit's fuel group from the unit list, so a unit regrouped from AEMO's registration list shows its group in every month"],
  ["1.11.3", "2026-12-21", "page below 1 refused in every tool; months AEMO hasn't published price setters for said as not published yet, with the newest month held; one set of fuel names in every tool (coal, gas, hydro, wind, solar, battery, other, rooftop) and setter_kinds saying which price-setter groups are fuels, an interconnector, charging and pumping or other loads; interconnector_flows names its figures by the two regions as power_flows does (renamed in its daily and monthly rows, with <from> and <to> the link's two regions as AEMO counts it, for Heywood VIC1 and SA1: hours_towards_to became hours_<from>_to_<to> and hours_towards_from hours_<to>_to_<from>; mwh_towards_to and mwh_towards_from became mwh_<from>_to_<to> and mwh_<to>_to_<from>; largest_mw_towards_to and largest_mw_towards_from became largest_flow_mw.<from>_to_<to> and largest_flow_mw.<to>_to_<from>; hours_at_limit_towards_to and hours_at_limit_towards_from became hours_at_a_limit.towards_<to> and hours_at_a_limit.towards_<from>; hours_held_towards_to and hours_held_towards_from became hours_held_by_a_limit.towards_<to> and hours_held_by_a_limit.towards_<from>), and every flow answer says the link's direction (a new field, direction); whats_been_built uses the same kind names and pages its units (150 a page) instead of stopping at 150"],
  ["1.12.0", "2026-12-22", "fuel_mix at 5-minute detail gives the same rows as day_on_the_grid (a row per interval: price, demand, net imports, each fuel, charging, rooftop solar for its half-hour), one region-day a page; day_on_the_grid always gives the rooftop key (null where AEMO has no estimate yet); demand is described as AEMO's scheduled demand in both; price_spikes at $300 or more reads the yearly spike files, one round of reads"],
  ["1.12.1", "2026-12-22", "bid_stack and unit_bids say days from March 2021 to July 2024 are being rebuilt from AEMO's bid revisions (not just that they are missing)"],
  ["1.12.2", "2026-12-22", "Wording: fuel_mix's daily and monthly demand figures are described as scheduled demand (they always were; they were called operational demand); price_spikes' description gives its real page size and its limit of 25 region-years an answer"],
  ["1.12.3", "2026-12-22", "interconnector_flows at 5-minute detail gives power_flows' rows (a row per interval: flow, both limits, the price at each end), two interconnector-days a page, in place of a list per figure; prices' description says which interval each value is (the first ends 00:05)"],
  ["1.12.4", "2026-12-22", "Wording: interconnector_flows' description says its 5-minute detail is power_flows' rows, two interconnector-days a page, and gives the real page size"],
  ["1.12.5", "2026-12-22", "Definitions say that hydro includes pumped hydro's generation, that prices are rounded to the cent (so 0 can be a small amount above or below $0), and that an interconnector's limits are AEMO's as recorded, in a few intervals far more than the link could carry"],
  ["1.13.0", "2026-12-22", "The newest whole day is on hand from midnight: prices, price_spikes, day_on_the_grid, fuel_mix, power_flows and interconnector_flows use AEMO's first figures for a day until its final ones are in, and data_version names those days (days_with_first_figures)"],
  ["1.13.1", "2026-12-22", "Wording: output (each fuel, and charging) is AEMO's reading at the start of each 5-minute interval, and dispatch targets are for its end; no figure changed"],
  ["1.14.0", "2026-12-22", "emissions: estimated emissions from power stations over any period, one region, several or all five; full detail by default (every 5-minute interval's tonnes an hour by fuel, MW sent out and intensity), paged; daily or monthly rows on request, with each region's whole period"],
  ["1.15.0", "2026-12-22", "fuel_revenue: what each fuel earned from the energy market over any period, one region, several or all five; full detail by default (every 5-minute interval's price and dollars by fuel), paged; daily or monthly rows on request (revenue, share, energy and average price received by fuel, and what charging paid), with each region's whole period"],
  ["1.15.1", "2026-12-22", "emissions and fuel_revenue start each answer by saying the figures are estimates and what they leave out; fuel_revenue uses the average of the output readings at each interval's start and end, so output and price cover the same 5 minutes; both tools' note says the same, and intensity's definition says how it compares with AEMO's own index"],
  ["1.15.3", "2026-12-23", "Today's output by fuel is read every 5 minutes (it was about every 10), in day_on_the_grid and fuel_mix; prices, demand and flows as before. Each fuel's energy so far counts every interval once"],
  ["1.16.0", "2026-12-23", "Bids for March 2021 to July 2024: unit_bids, unit_history, bid_stack and rank_units cover every month from July 2009. AEMO's monthly archive has no final bids for those 41 months, so they are rebuilt from its record of every bid and rebid; an answer that uses them says so in notes"],
  ["1.18.0", "2026-12-23", "unit_output: what any unit, or every unit of a station, is putting out, every 5 minutes, a few minutes after each reading; frequency_prices: the price of each of the ten frequency services in each region, every 5 minutes. Both from 22 December 2026 and for the last 31 days"],
  ["1.19.0", "2026-12-23", "Today so far has rooftop solar: AEMO's estimate for each half hour, out about 35 minutes after it ends, in day_on_the_grid and fuel_mix at 5-minute detail. Finished days keep it, as first published, until AEMO's monthly archive replaces it; days since 1 December 2026 are being filled in"],
  ["1.20.0", "2026-12-23", "market_notices: the notices AEMO issues to the market, in full and in its own words, a few minutes after each is made, from 22 December 2026. unit_output says plainly when it doesn't know a unit's code"],
  ["1.21.0", "2026-12-23", "network_limits: the limits binding in AEMO's dispatch in each 5-minute interval (lines, interconnectors, groups of units, frequency services), with marginal values and AEMO's own words, a few minutes after each interval, from 22 December 2026 and for the last 31 days"],
  ["1.21.1", "2026-12-23", "A new day's output by fuel counts every generator AEMO gives readings for, from 23 December 2026; where it comes from AEMO's next-morning report alone, the answer says that leaves out some smaller generators"],
  ["1.21.2", "2026-12-23", "Where an answer's rows are lists of values, its definitions now cover the columns (network_limits, bid_stack, unit_history)"],
  ["1.22.0", "2026-12-23", "rebids: every offer and rebid lodged for a trading day, with the time, the unit, the company's stated reason, its band prices and what it changed, from 22 December 2026"],
  ["1.22.1", "2026-12-23", "rebids: a page holds 150 offers (a unit's own, as many as fit about 60 KB); the offers and their order are the same. search takes up to 200 characters. who_set_the_price gives an error where a month's figures aren't on hand"],
  ["1.23.0", "2026-12-23", "price_forecast: AEMO's forecast of each region's price, demand, net imports, wind and solar farm output for every half hour of the next 16 to 40 hours, run again every half hour"],
  ["1.23.1", "2026-12-23", "price_forecast: the note on each answer says it's AEMO's forecast, not what happened"],
  ["1.24.0", "2026-12-23", "Six new tools. price_spike_detail: what else AEMO recorded around a region's high prices (demand, output by fuel, flows, network limits, who set the price, rebids), an hour before, at the highest price and an hour after. emissions_of_power_used: each region's estimated emissions with imports counted and exports left out. fuel_types: output with black and brown coal apart, gas by the kind of plant, and diesel on its own. batteries: when each battery charged and sold, at what prices, and an estimate of what it made in the energy market. bid_changes: what changed in the final bids between two days. model_2050: the average cost and electricity mix of a 2050 grid with any of the Try it page's settings changed"],
  ["1.25.0", "2026-12-23", "Three new tools. curtailment: how much wind and solar farm output was curtailed, every 5 minutes, by day, by month or as an average day, from June 2014. prices_in_todays_dollars: past prices adjusted for inflation, by year, quarter or month, from July 2009. projects_and_closures: which power stations and batteries are expected to close and when, and which new projects are committed, anticipated or only announced, from AEMO's lists of 30 October 2026. Shorter answers on request: start and end times of day on prices, day_on_the_grid, fuel_mix, unit_bids, unit_output and who_set_the_price, with totals and averages worked out for that part; several regions at once on who_set_the_price; company, fuel, min_price and max_price on bid_stack. Answers without them are unchanged"],
  ["1.26.0", "2026-12-23", "records: each region's highs and lows, and the whole NEM's, with when each was set, the one before it and how often it was broken. forecast_record: AEMO's past forecasts of price and demand, 1, 4, 12 and 24 hours ahead, beside what happened, from December 2024. rebids: every trading day from 1 July 2009, except 20 October 2025 and 1 to 21 December 2026. For days before 22 December 2026 each offer is a row, with its time, reason and band prices; what it changed is on hand for most days to May 2016 and a few months since"],
  ["1.27.0", "2026-12-23", "temperature: hourly temperature in or near Sydney, Brisbane, Adelaide, Hobart and Melbourne beside the state's demand, price and rooftop solar, from July 2009 to about six days ago; daily rows, and days grouped by their highest temperature, on request. Temperatures are a weather model's estimates (ERA5, from Open-Meteo), not a weather station's readings"],
  ["1.28.0", "2026-12-23", "price_forecast also gives AEMO's forecast of rooftop solar for each half hour, with the time AEMO made it"],
  ["1.29.0", "2026-12-24", "unit_output: AEMO's measured output of any unit or station for any day from 1 November 2010 (it was the last 31 days), several days at a time, and a row a day on request. frequency_prices: any day from 1 July 2009, with averages and highs by day or month over longer periods; the 1 second services' prices are on hand from August 2024. network_limits: any day from 1 July 2009; older days have no dispatched figure where AEMO's record has none"],
  ["1.29.1", "2026-12-24", "fuel_mix and fuel_types say where a period's shares leave out rooftop solar because it isn't in the daily totals yet (days_without_rooftop_solar, and a note). rank_units, and bid_stack's grouped totals, leave out AEMO's own placeholder entries (its reserve trader and dummy generators). Net imports and demand are described as AEMO's dispatch figures, not measurements"],
  ["1.30.0", "2026-12-24", "emissions_of_power_used: daily and monthly rows are each day's 5-minute results added up, so they agree with the 5-minute detail (they were worked out from the day's totals, and could differ by a few percent, more on some days in South Australia and Tasmania); whole periods over any number of years, and quicker. whats_available gives the newest day with AEMO's final figures, which final bids run to. temperature's message for a day too new says the newest day with temperatures. model_2050 says that CSIRO's 30% rule counts the power customers use, while its mix counts all that is made, and beside a setting it moved to a step, what was asked. day_on_the_grid's hourly detail says when today's last hour isn't over"],
  ["1.31.0", "2026-12-24", "prices gives the whole NEM when all five regions are asked, at daily and monthly detail; fuel_mix gives today so far at daily and monthly detail; search takes several regions, and says when an offset is past the last match; a unit's kind is given in small letters everywhere (generator, load, bidirectional); rebids takes start and end for the time of day, as the other tools do (from and to still work); prices are said to be before GST; similar tools point to each other; first answers are quicker"],
  ["1.32.0", "2026-12-24", "Every answer names both versions: mcp_server_version (this server and its tools) and data_files_version (the files behind it), with a line on what each counts. data_version stays as it was"],
  ["1.32.1", "2026-12-24", "A whole year works wherever a tool takes months: from 2024 to 2025 is January 2024 to December 2025."],
  ["1.33.0", "2026-12-26", "One new tool. frequency_earnings: what batteries, power stations and demand response earned from the ten frequency services, estimated from the MW each was enabled for and the prices, by month, year or day, for a unit, a station, a region, a kind of unit or the whole NEM, with rankings, from July 2009. batteries: frequency_income beside net_revenue, by day and month, and as a way to rank. unit_output: just after midnight, before the day's first reading is in, it gives the last ones from the day before. model_2050: another weather year now works with a carbon price up to $517 a tonne (it stopped at $150), with or without the first nuclear plants, when the other settings are CSIRO's; with others moved, or a limit on new wind, it still stops at $150"],
  ["1.34.0", "2026-12-26", "Four new tools. interval_stats: averages, totals, highs, lows, counts and shares worked out from every 5-minute interval, for any hours of the day, weekdays or weekends, months of the year, or only the times a condition held (price below zero, coal above 70% of generation, flow one way), of prices, demand, each fuel, a unit or station, flow between two states, the frequency services' prices, emissions and temperature, grouped by hour, day, month, quarter, season or year; the highest or lowest intervals; the gap between each day's dearest and cheapest hours; and what a fuel or station was paid on average. From November 2010; AEMO's operational demand from August 2024. sudden_stops: coal units that went from a good output to nothing within ten minutes, from November 2010. loss_factors: each unit's marginal and distribution loss factors by financial year, from 2009-10. planned_outages: which units are out or will be, and when each is due back, as generators have told AEMO (its MT PASA), for about three years ahead, and which coal units are off right now, with the MW out by fuel and what has moved in the last two weeks. network_limits: how often each limit bound over whole months (from, to and region). curtailment: one farm's, by day or month (unit or station), and how much of it was while the price was below zero"],
  ["1.34.1", "2026-12-26", "market_notices: a state in any form (SA, SA1, South Australia) finds every notice on it, and the answer says how far back the notices go. sudden_stops: says that stops from under 60% of a unit's highest output aren't counted, gives hours off within the period asked where they run past it, and points to planned_outages for units off now. prices: when the highest and lowest prices were, by day or month for up to 7 days, for each day of 5-minute prices and for today. interval_stats: first_at and last_at, the first and last time a condition held; days that don't meet a condition no longer count towards the most rows an answer holds. fuel_mix and fuel_types: rooftop solar for the days AEMO's monthly archive doesn't have yet, from each day's own figures; a row that still leaves it out says so. forecast_record: says to which day past forecasts run. A station's name is found whatever its quote marks, punctuation or case (Yallourn W)."],
  ["1.34.2", "2026-12-26", "interval_stats: figures by week, Monday to Sunday (group_by week)."],
  ["1.34.3", "2026-12-26", "interval_stats: says when a highest or lowest price was reached in more than one 5-minute interval (intervals_at_highest, intervals_at_lowest); highest_at and lowest_at are the first. A list of the highest or lowest says how many more came level with its last one."],
  ["1.34.4", "2026-12-30", "interval_stats: with group_by day, the median over the days of each figure (medians_of_the_days), for example the median day's average price. planned_outages: the times given for coal units now are when AEMO read their output, as in unit_output; they were five minutes late. A very long company, constraint or about is refused, as search does. The list of tools is about a fifth shorter to read; no tool or argument changed. fuel_mix and fuel_types: rooftop solar for the month in progress now comes from the yearly files too; the figures are the same."],
];
export const SERVER = { name: "nemdata", title: "NEM 2050 explorer: AEMO data", version: RELEASES[RELEASES.length - 1][0] };
export const MODERN = ["2026-07-28"];
export const LEGACY = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
export const PROTOCOLS = [...MODERN, ...LEGACY];
const META_VERSION = "io.modelcontextprotocol/protocolVersion";
export const CREDIT = "Source data: Australian Energy Market Operator (AEMO), NEMWEB. © AEMO, used under AEMO's copyright permission. "
  + "Calculations: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by AEMO.";
export const WHAT_NOT_WHY = "This shows what happened, as AEMO records it. It says nothing about why.";
// The tools whose figures are worked out here, not recorded by AEMO.
const ESTIMATES = new Set(["emissions", "fuel_revenue", "emissions_of_power_used", "curtailment", "prices_in_todays_dollars", "temperature", "frequency_earnings"]), ESTIMATE_NOTE = "These are estimates worked out from AEMO's records. They say nothing about why.";
const FORECAST_NOTE = "This is AEMO's forecast, not what happened, and not a prediction by this site.";
const MODEL_CREDIT = "Source: CSIRO, GenCost 2026-27 draft and its system model, CC BY 4.0; run, changed and calculated by the NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by CSIRO.";
const LISTS_CREDIT = "Source: Australian Energy Market Operator (AEMO), NEM Generation Information and Generating Unit Expected Closure Year. © AEMO, used under AEMO's copyright permission. "
  + "Totals: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by AEMO.";
const DOLLARS_CREDIT = `${CREDIT} Inflation: Australian Bureau of Statistics, Consumer Price Index, Australia, CC BY 4.0.`;
const WEATHER_CREDIT = `${CREDIT} Temperatures: weather data by Open-Meteo.com, CC BY 4.0, from ERA5; contains modified Copernicus Climate Change Service information.`;
const creditFor = (name) => ({ model_2050: MODEL_CREDIT, projects_and_closures: LISTS_CREDIT, prices_in_todays_dollars: DOLLARS_CREDIT, temperature: WEATHER_CREDIT }[name] || CREDIT);
const MODEL_NOTE = "This is a model's answer about 2050, not a forecast and not AEMO's records.";
const PLANS_NOTE = "These are owners' and developers' plans as AEMO lists them, not what happened.";
const RECORD_NOTE = "These are AEMO's forecasts as published, beside what happened. They say nothing about why.";
const noteFor = (name) => (name === "price_forecast" ? FORECAST_NOTE : name === "forecast_record" ? RECORD_NOTE : name === "model_2050" ? MODEL_NOTE : name === "projects_and_closures" ? PLANS_NOTE : ESTIMATES.has(name) ? ESTIMATE_NOTE : WHAT_NOT_WHY);
const TIME = "NEM time (AEST, no daylight saving)";
const SITE_URL = "https://nemdata.gencost2050.au";
const REGIONS = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria" };
const REGION_WORDS = { nsw1: "nsw", "new south wales": "nsw", sydney: "nsw", qld1: "qld", queensland: "qld", brisbane: "qld",
  sa1: "sa", "south australia": "sa", adelaide: "sa", tas1: "tas", tasmania: "tas", tassie: "tas", hobart: "tas",
  vic1: "vic", victoria: "vic", melbourne: "vic" };
const RID = { NSW1: "nsw", QLD1: "qld", SA1: "sa", TAS1: "tas", VIC1: "vic" };
const FUELS = ["coal", "gas", "hydro", "wind", "solar", "battery", "other"];
// One set of fuel names in every answer: coal, gas, hydro, wind (wind farms), solar (solar farms), battery, other, and rooftop
// (rooftop solar) where it's counted; the same words the fuel arguments take.
const FUEL_KEYS_ALL = ["coal", "gas", "hydro", "wind", "solar", "battery", "other", "rooftop"];
const FUEL_WORDS = "one of coal, gas, hydro (including pumped hydro's generation), wind (wind farms), solar (solar farms), battery, other (see fuel_detail), and rooftop (rooftop solar) where it's counted: the same names in every tool";
const PER_DAY = 288;
// AEMO's archive has no final bids for these months: they are rebuilt from its record of every bid and rebid
// (scripts/aemo/bidgap.py), and every answer that uses them says so.
const REBUILT = ["2021-03", "2024-07"], isRebuilt = (m) => m >= REBUILT[0] && m <= REBUILT[1];
const REBUILT_NOTE = "AEMO's monthly archive has no final bids for March 2021 to July 2024. For those months they are rebuilt here from AEMO's record of every bid and rebid.";
// While the unit list on hand is from before they were built (it names the gap), a missing month says they are on the way.
const beingRebuilt = (units, m) => Boolean(isRebuilt(m) && units && units.gap && units.gap.length);

const COMMON = { "X-Content-Type-Options": "nosniff", "X-Robots-Tag": "noindex, nofollow", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store" };

// ---- small helpers ----
const r1 = (v) => (v == null || Number.isNaN(v) ? null : Math.round(v * 10) / 10);
const r2 = (v) => (v == null || Number.isNaN(v) ? null : Math.round(v * 100) / 100);
const r3 = (v) => (v == null || Number.isNaN(v) ? null : Math.round(v * 1000) / 1000);
const sum = (a) => a.reduce((s, v) => s + (v || 0), 0);

// One day of a price file as whole numbers: the weighted price in cents times the energy in tenths of a MWh, the
// energy in tenths, the plain average in cents (the files hold them to the cent and to a tenth), so sums are exact.
function dayUnit(f, i, d) {
  const hasW = f.weighted[i] != null && f.energy[i];
  const e10 = hasW ? Math.round(f.energy[i] * 10) : 0;
  return { key: d, month: d.slice(0, 7), days: 1, wsum: hasW ? Math.round(f.weighted[i] * 100) * e10 : 0, energy: e10,
    avgsum: Math.round(f.avg5[i] * 100), highest: f.max5[i], lowest: f.min5[i], below: f.below_0 ? f.below_0[i] : null,
    counted: f.below_0 && f.below_0[i] != null ? 1 : 0, pending: hasW ? [] : [d] };
}
const nemNow = (now) => new Date(now + 10 * 3600e3);
const nemToday = (now) => nemNow(now).toISOString().slice(0, 10);
const addDays = (d, n) => new Date(Date.parse(`${d}T00:00:00Z`) + n * 864e5).toISOString().slice(0, 10);
const daysBetween = (a, b) => Math.round((Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 864e5);
const isDay = (s) => typeof s === "string" && /^\d{4}-\d{2}-\d{2}$/.test(s) && !Number.isNaN(Date.parse(`${s}T00:00:00Z`))
  && new Date(`${s}T00:00:00Z`).toISOString().slice(0, 10) === s;
const isMonth = (s) => typeof s === "string" && /^\d{4}-(0[1-9]|1[0-2])$/.test(s);
const lastOfMonth = (m) => { const d = new Date(`${m}-01T00:00:00Z`); d.setUTCMonth(d.getUTCMonth() + 1); d.setUTCDate(0); return d.toISOString().slice(0, 10); };
const nextMonth = (m) => { const d = new Date(`${m}-01T00:00:00Z`); d.setUTCMonth(d.getUTCMonth() + 1); return d.toISOString().slice(0, 7); };
// The time an interval ends, from its number in the day (0 is the 5 minutes ending 00:05).
const lastWith = (a) => { for (let i = (a || []).length - 1; i >= 0; i--) if (a[i] != null) return i; return -1; };
const ending = (i, minutes = 5) => { const t = (i + 1) * minutes; return t >= 1440 ? "24:00" : `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`; };

class AskError extends Error {}

// A name as people type it: case, quote marks and punctuation don't count ("Yallourn W" is AEMO's YALLOURN 'W' POWER STATION).
export const plainName = (v) => String(v || "").toLowerCase().replace(/['"`\u2018\u2019\u201c\u201d]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
const hasName = (name, words) => { const w = plainName(words); return w !== "" && plainName(name).includes(w); };
export function region(x) {
  const k = String(x || "").trim().toLowerCase();
  if (REGIONS[k]) return k;
  if (REGION_WORDS[k]) return REGION_WORDS[k];
  throw new AskError(`Unknown region "${x}". Use one of: nsw, qld, sa, tas, vic.`);
}

// Small index files kept in the Worker's memory (milliseconds): a question without a date reads status.json or
// index.json first, so keeping them saves a trip to the bucket before the data.
const IN_MEMORY = { "status.json": 60e3, "index.json": 60e3, "setters/index.json": 60e3, "rebids/index.json": 60e3, "bids/units.json": 60e3,
  "bids/stats/index.json": 60e3, "version.json": 300e3 };

// One file, parsed, with a note of its build time for the answer's data version. Data files come from the edge
// copy the data route keeps (same key, with the data generation) or else the bucket, kept at the edge for next
// time. Time spent waiting is added up for the Server-Timing header: metadata (the small files above) and storage.
// A file, from the edge copy or the bucket; one read at a time per file in this instance (shared), so a burst of
// first requests on a fresh Worker reads each file once.
// parse: how to read the text, where a tool doesn't need all of it (src/rebidrows.js).
async function fetchDoc(env, key, seen, parse = JSON.parse) {
  const k = edgeKey(edgeOrigin(env), key, (seen && seen.gen) || "0");
  return shared(k, () => fetchDocOnce(env, key, seen, k, parse));
}
async function fetchDocOnce(env, key, seen, k, parse) {
  if (LIVE_FILE.test(key)) return liveDoc(env, key);   // today's figures (src/today.js)
  if (RECENT_FILE.test(key)) return recentDoc(env, key);   // the last month's, as first published (src/recent.js)
  if (FORECAST_FILE.test(key)) return forecastDoc(env, key);   // AEMO's newest price forecast (src/forecast.js)
  const edge = typeof caches !== "undefined" ? caches.default : null;
  const policy = cachePolicy(key);
  if (edge && policy) {
    const hit = await edge.match(k);
    if (hit) return parse === JSON.parse ? hit.json() : parse(await hit.text());
  }
  const o = await env.SITE.get(key);
  if (!o) return null;
  const text = await o.text();
  if (edge && policy) {
    const put = edge.put(k, new Response(text, { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": policy.edge } }));
    if (seen && seen.ctx && seen.ctx.waitUntil) seen.ctx.waitUntil(put); else await put;
  }
  return parse(text);
}

// Wall time spent waiting, by kind: reads made side by side overlap, so the spans are merged, not added.
function span(t, kind, t0, t1) { (t.spans = t.spans || []).push([kind, t0, t1]); }
export function waited(spans, kind) {
  const list = spans.filter((x) => x[0] === kind).map((x) => [x[1], x[2]]).sort((a, b) => a[0] - b[0]);
  let total = 0, end = -Infinity;
  for (const [a, b] of list) { if (b <= end) continue; total += b - Math.max(a, end); end = b; }
  return total;
}

async function read(env, key, seen, parse) {
  const t = (seen && seen.t) || { metadata: 0, storage: 0 };
  const t0 = Date.now();
  // Kept in memory under the data generation too, so a rebuild or correction is read afresh as soon as it is seen.
  const doc = IN_MEMORY[key] ? await remembered(`${(seen && seen.gen) || "0"}:${key}`, IN_MEMORY[key], () => fetchDoc(env, key, seen)) : await fetchDoc(env, key, seen, parse);
  // The newest figures held (src/newest.js): a day the files don't have yet, from the live collector's.
  const now = (seen && seen.now) || Date.now();
  const v = kindOf(key, now) ? await newestFigures(env, key, doc, { now, index: () => fetchDoc(env, "index.json", seen) }) : null;
  span(t, IN_MEMORY[key] ? "metadata" : "storage", t0, Date.now());
  const got = v ? v.doc : doc;
  if (doc && seen) seen.push({ file: `/data/${key}`, built_at: doc.built_at || null });
  if (seen && seen.first && key !== "status.json" && key !== "index.json") {
    if (v) v.first.forEach((d) => { seen.first.add(d); seen.push({ file: `/data/live/${key.includes("link/") ? "link" : "day"}/.../${d}.json`, built_at: got.updated_at || null }); });
    else if (got && got.provisional && got.date) seen.first.add(got.date);
  }
  return got;
}
// The newest whole day held, its figures first or final; and the days whose figures are first, for an answer's data version.
const newestDay = (st) => (st ? st.newest_day || st.latest_day : null);
const FIRST_FINAL = "first: as AEMO first published them (during the day, or in its next-morning report), replaced by its final figures within about two days; where a day's output by fuel comes from that report alone it leaves out some smaller generators, and the day's notes say so; final: AEMO's full records";
const REGION_DAY_TOOLS = new Set(["prices", "price_spikes", "day_on_the_grid", "fuel_mix", "fuel_types", "emissions_of_power_used"]);
async function firstDays(env, name, answer, seen, now) {
  const days = new Set(seen.first), today = nemToday(now);
  if (seen.some((f) => f.file.startsWith("/data/live/") && f.file.endsWith(`/${today}.json`))) days.add(today);
  const end = [answer.date, answer.to].find((d) => typeof d === "string" && isDay(d));
  if (REGION_DAY_TOOLS.has(name) && end) {   // the newest day a build brought in is still from the morning report
    const st = await read(env, "status.json", { t: seen.t, gen: seen.gen, ctx: seen.ctx, now, push() {} });
    const start = [answer.date, answer.from].find((d) => typeof d === "string" && isDay(d)) || end;
    if (st && st.latest_day_provisional && start <= st.latest_day && end >= st.latest_day) days.add(st.latest_day);
  }
  return [...days].sort();
}

async function dataVersion(env, seen) {
  const v = await read(env, "version.json", seen && { t: seen.t, gen: seen.gen, ctx: seen.ctx, push() {} });
  return v ? { version: v.version, changelog: `${SITE_URL}/data/version.json` } : { version: null };
}

// The two version numbers, side by side in every answer: an AI agent asked for the version finds the right one.
const VERSIONS_NOTE = "mcp_server_version is this MCP server's version, the one to give when asked which version this is: it changes when the tools do. "
  + "data_files_version is a separate number for the files behind it (the same as data_version's version): it changes when a kind of file or its fields do, not when new data arrives.";
const named = (data) => ({ mcp_server_version: SERVER.version, data_files_version: data.version, versions_note: VERSIONS_NOTE });

// ---- the tools ----
const TOOLS = [];
// What every tool's structuredContent holds (the answer itself differs by tool).
export const OUTPUT_SCHEMA = { type: "object", required: ["tool", "asked", "answer", "definitions", "time", "note", "mcp_server_version", "data_files_version", "data_version", "credit"],
  properties: {   // kept short: it goes with every tool in the list; versions_note and definitions in each answer say the rest
    tool: { type: "string" }, asked: { type: "object" }, answer: { type: "object", description: "the figures" },
    definitions: { type: "object", description: "what each field in the answer means" }, page: { type: "string" }, time: { type: "string" }, note: { type: "string" },
    mcp_server_version: { type: "string" }, data_files_version: { type: ["string", "null"] }, versions_note: { type: "string" },
    data_version: { type: "object", required: ["version", "generation"] }, credit: { type: "string" }, developers: { type: "string" } } };
// What's inside the answer, for the tools that give a day's 5-minute intervals (or hourly averages if asked).
const NUM = { type: ["number", "null"] }, CLOCK = { type: "string", pattern: "^[0-2][0-9]:[0-5][0-9]$" };
const rows = (time, fields, max, extra = {}) => ({ type: "array", maxItems: max, items: { type: "object", required: [time, ...Object.keys(fields)],
  properties: { [time]: CLOCK, ...fields, ...extra }, additionalProperties: false } });
const PEAK = { type: ["object", "null"], required: ["value", "interval_ending"], properties: { value: { type: "number" }, interval_ending: CLOCK } };
const DAY_ROW = { price: NUM, demand: NUM, net_imports: NUM, charging: NUM };
const FUEL_COLS = Object.fromEntries(["coal", "gas", "hydro", "wind", "solar", "battery", "other", "rooftop"].map((f) => [f, NUM]));
const FLOW_ROW = { flow: NUM, export_limit: NUM, import_limit: NUM, price_from: NUM, price_to: NUM };
const BANDS = { type: ["array", "null"], minItems: 10, maxItems: 10, items: NUM };
const BID_SIDE = { type: "object", required: ["band_prices_by_trading_day"], properties: {
  band_prices_by_trading_day: { type: "object", additionalProperties: { type: "array", items: NUM } },
  intervals: rows("interval_ending", { max_availability: NUM, mw_by_band: BANDS }, 288),
  hourly_averages: rows("hour_ending", { max_availability: NUM, mw_by_band: BANDS }, 24) } };
const DAY = { type: "string", pattern: "^[0-9]{4}-[0-9]{2}-[0-9]{2}$" }, SO_FAR = { type: ["string", "boolean"], description: "false for a whole day; for today, how far it goes" };
const ANSWERS = {
  day_on_the_grid: { type: "object", required: ["region", "date", "live_so_far", "energy_mwh", "price", "demand"], properties: {
    region: { type: "string" }, date: DAY, start: CLOCK, end: CLOCK, live_so_far: SO_FAR,
    energy_mwh: { type: "object", additionalProperties: NUM }, share_of_generation_pct: { type: ["object", "null"], additionalProperties: NUM },
    price: { type: "object", properties: { average: NUM, highest: PEAK, lowest: PEAK } }, demand: { type: "object", properties: { average: NUM, highest: PEAK } },
    net_imports_mwh: NUM, charging_mwh: NUM, notes: { type: "array" },
    intervals: { ...rows("interval_ending", DAY_ROW, 288, FUEL_COLS), description: "every 5-minute interval (the default)" },
    hourly_averages: { ...rows("hour_ending", DAY_ROW, 24, FUEL_COLS), description: "hourly averages, with detail: hourly" } } },
  power_flows: { type: "object", required: ["interconnector", "from", "to", "date", "live_so_far"], properties: {
    interconnector: { type: "string" }, from: { type: "string" }, to: { type: "string" }, direction: { type: "string" }, date: DAY, live_so_far: SO_FAR,
    largest_flow_mw: { type: "object", additionalProperties: NUM }, hours_no_flow: NUM,
    hours_at_a_limit: { type: ["object", "null"], additionalProperties: NUM }, hours_held_by_a_limit: { type: ["object", "null"], additionalProperties: NUM }, notes: { type: "array" },
    intervals: { ...rows("interval_ending", FLOW_ROW, 288), description: "every 5-minute interval (the default)" },
    hourly_averages: { ...rows("hour_ending", FLOW_ROW, 24), description: "hourly averages, with detail: hourly" } },
    additionalProperties: { description: "hours and MWh each way, named by the two regions, for example hours_VIC1_to_SA1 and mwh_VIC1_to_SA1" } },
  unit_bids: { type: "object", required: ["unit", "date", "bids", "energy_dispatched_mwh", "energy_consumed_mwh"], properties: {
    unit: { type: "string" }, station: { type: ["string", "null"] }, region: { type: ["string", "null"] }, fuel: { type: ["string", "null"] },
    kind: { type: ["string", "null"] }, company: { type: ["string", "null"] }, date: DAY, start: CLOCK, end: CLOCK,
    bids: { type: "object", properties: { GEN: BID_SIDE, LOAD: BID_SIDE }, additionalProperties: BID_SIDE },
    dispatch_target: { ...rows("interval_ending", { mw: NUM }, 288), description: "every 5-minute interval (the default)" },
    dispatch_target_hourly: { ...rows("hour_ending", { mw: NUM }, 24), description: "hourly averages, with detail: hourly" },
    energy_dispatched_mwh: NUM, energy_consumed_mwh: NUM, trading_day_note: { type: "string" } } },
};
const STACK_SLOT = (time) => ({ type: "object", required: [time, "price", "offers", "bids_to_consume"], properties: {
  [time]: CLOCK, price: NUM, price_set_by: { type: ["array", "string", "null"], items: { type: "string" } },
  dispatch_targets: { type: "object", additionalProperties: NUM },
  offers: { type: "array", items: { type: "array" }, description: "rows in the order of offer_columns" },
  bids_to_consume: { type: "array", items: { type: "array" }, description: "rows in the order of offer_columns" } } });
ANSWERS.bid_stack = { type: "object", required: ["region", "date", "start", "end", "detail", "group_by", "page", "pages", "next_page", "offer_columns"], properties: {
  region: { type: "string" }, date: DAY, start: CLOCK, end: CLOCK, detail: { type: "string", enum: ["5min", "hourly"] },
  group_by: { type: "string", enum: ["unit", "fuel", "price_step", "fuel_and_price_step"] },
  only: { type: "object", description: "what the offers were limited to, if anything" }, page: { type: "integer", minimum: 1 }, pages: { type: "integer", minimum: 1 }, next_page: { type: ["integer", "null"] },
  intervals_in_window: { type: "integer" }, intervals_on_page: { type: "integer" }, hours_in_window: { type: "integer" }, hours_on_page: { type: "integer" },
  offer_columns: { type: "array", items: { type: "string" } },
  setter_kinds: { type: "object", additionalProperties: { type: "string" } }, notes: { type: "array", items: { type: "string" } },
  units: { type: "object", additionalProperties: { type: "object", properties: { station: { type: ["string", "null"] }, company: { type: ["string", "null"] },
    fuel: { type: ["string", "null"] }, fuel_detail: { type: ["string", "null"] }, kind: { type: ["string", "null"] } } } },
  intervals: { type: "array", items: STACK_SLOT("interval_ending"), description: "each 5-minute interval on this page (the default)" },
  hours: { type: "array", items: STACK_SLOT("hour_ending"), description: "hourly averages, with detail: hourly" } } };
const outputFor = (name) => (ANSWERS[name]
  ? { ...OUTPUT_SCHEMA, properties: { ...OUTPUT_SCHEMA.properties, answer: { ...ANSWERS[name], description: OUTPUT_SCHEMA.properties.answer.description } } }
  : OUTPUT_SCHEMA);
function tool(name, title, description, properties, required, run, check = null) {
  TOOLS.push({ name, title, description, inputSchema: { type: "object", properties, required, additionalProperties: false },
    outputSchema: outputFor(name),
    annotations: { title, readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false }, run, check });
}

// As listed: an optional argument may also be null, which counts as not given (checkArguments skips it).
function listed(schema) {
  const props = Object.fromEntries(Object.entries(schema.properties).map(([k, p]) => [k, schema.required.includes(k) ? p
    : { ...p, type: [p.type, "null"], ...(p.enum ? { enum: [...p.enum, null] } : {}) }]));
  return { ...schema, properties: props };
}
// The arguments against the tool's schema, before anything else: unknown or misspelt ones, missing required ones and
// the wrong kind of value are refused, naming them.
// An answer repeats what was asked, so nothing in it can be very long: a name or a few words, or a list of units, measures or conditions.
const NAMED = new Set(["query", "company", "about", "constraint"]), LONGEST_ARG = 2000;
function checkArguments(t, args) {
  const props = t.inputSchema.properties, names = Object.keys(props);
  const takes = names.length ? `${t.name} takes: ${names.join(", ")}.` : `${t.name} takes no arguments.`;
  const unknown = Object.keys(args).filter((k) => !names.includes(k));
  if (unknown.length) throw new AskError(`Unknown argument${unknown.length > 1 ? "s" : ""}: ${unknown.map((k) => k.slice(0, 60)).join(", ")}. ${takes}`);
  const missing = t.inputSchema.required.filter((k) => args[k] == null || String(args[k]).trim() === "");
  if (missing.length) throw new AskError(`Missing ${missing.map((k) => `${k} (${props[k].description.replace(/\.$/, "")})`).join("; ")}.`);
  for (const [k, v] of Object.entries(args)) {
    if (v == null) continue;
    const want = props[k].type;
    const ok = want === "integer" ? Number.isInteger(v) : want === "string" ? typeof v === "string" : true;
    if (!ok) throw new AskError(`${k} must be ${want === "integer" ? "a whole number" : "text"}.`);
    const longest = NAMED.has(k) ? SEARCH_LONGEST : LONGEST_ARG;
    if (want === "string" && v.length > longest) throw new AskError(`${k} is too long: give up to ${longest} characters.`);
    if (props[k].enum && !props[k].enum.includes(v)) throw new AskError(`${k} must be one of: ${props[k].enum.join(", ")}.`);
    if (k === "page" && v < 1) throw new AskError("page starts at 1.");
  }
}
// A whole year, "2024", as AI agents often give one, where a tool takes months: from its January, or to its December. A year in from
// alone is that whole year.
const YEAR = /^(?:19|20)\d{2}$/;
export function wholeYears(t, args) {
  const months = (k) => /YYYY-MM(?!-)/.test(((t.inputSchema.properties || {})[k] || {}).description || "");
  if (!months("from") || !(YEAR.test(args.from) || YEAR.test(args.to))) return args;
  const out = { ...args };
  if (YEAR.test(args.from)) { out.from = `${args.from}-01`; if (args.to == null) out.to = `${args.from}-12`; }
  if (YEAR.test(args.to)) out.to = `${args.to}-12`;
  return out;
}
// Checks of the words of a question that need no file, run before anything is read or looked up.
const dayOrMonth = (v) => v == null || isDay(v) || isMonth(v);
const CHECK = {
  interconnector_flows: (a) => { if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to."); },
  fuel_revenue: (a) => { regionList(a.region); if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to."); },
  emissions: (a) => { regionList(a.region); if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to."); },
  price_spikes: (a) => { regionList(a.region); if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to."); },
  fuel_mix: (a) => { regionList(a.region); if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to."); },
  prices: (a) => { regionList(a.region); if (!a.from || !dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to."); },
  unit_output: (a) => {
    if (a.date != null && !isDay(a.date)) throw new AskError("Give the date as YYYY-MM-DD.");
    if (a.date != null && (a.from != null || a.to != null)) throw new AskError("Give date for one day, or from and to for several, not both.");
    if (a.to != null && a.from == null) throw new AskError("Give from as well as to.");
    if (!dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
  },
  price_forecast: (a) => { regionList(a.region); },
  rebids: (a) => { regionList(a.region); if (a.date != null && !isDay(a.date)) throw new AskError("Give the date as YYYY-MM-DD."); },
  frequency_prices: (a) => { regionList(a.region); if (a.date != null && !isDay(a.date)) throw new AskError("Give the date as YYYY-MM-DD.");
    if (a.date != null && (a.from != null || a.to != null)) throw new AskError("Give either date, for one day, or from and to, for a period.");
    if (a.from == null && a.to != null) throw new AskError("Give from as well as to.");
    if (!dayOrMonth(a.from) || !dayOrMonth(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
    if (["daily", "monthly"].includes(a.detail) && a.date == null && a.from == null) throw new AskError(`detail: ${a.detail} goes with a period: give from and to, for example from 2015-10 to 2015-12.`); },
  day_on_the_grid: (a) => { region(a.region); if (a.date != null && !isDay(a.date)) throw new AskError("Give the date as YYYY-MM-DD."); },
  power_flows: (a) => { if (!String(a.link || "").trim()) throw new AskError("Name an interconnector, for example v-sa or vic1-nsw1 (whats_available lists them)."); if (a.date != null && !isDay(a.date)) throw new AskError("Give the date as YYYY-MM-DD."); },
  search: (a) => { if (String(a.query || "").length > SEARCH_LONGEST) throw new AskError(`query is too long: give up to ${SEARCH_LONGEST} characters of a unit code, station or company.`); if (a.region != null) regionList(a.region); if (a.region == null && a.fuel == null && a.kind == null && String(a.query || "").trim().length < 2) throw new AskError("Give at least two letters to search for, or a region, fuel or kind to list."); if (a.offset != null && a.offset < 0) throw new AskError("offset can't be below zero."); },
  unit_history: (a) => { if (!a.unit && !a.station) throw new AskError("Give a unit code (unit) or part of a station's name (station); search finds them."); const ok = (v) => v == null || isDay(v) || isMonth(v); if (!a.from || !ok(a.from) || !ok(a.to)) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to."); if (a.page != null && a.page < 1) throw new AskError("page starts at 1."); },
  bid_stack: (a) => { region(a.region); if (a.date != null && !isDay(a.date)) throw new AskError("Give the date as YYYY-MM-DD."); const f = a.start == null ? 0 : clock(a.start), t = a.end == null ? 1440 : clock(a.end); if (f == null || t == null) throw new AskError("Give start and end as HH:MM, NEM time, for example 16:00 and 18:00."); if (t <= f) throw new AskError("end must be later than start."); for (const k of ["min_price", "max_price"]) if (a[k] != null && !Number.isFinite(a[k])) throw new AskError(`${k} must be a number, in $/MWh.`); if (a.min_price != null && a.max_price != null && a.max_price < a.min_price) throw new AskError("max_price is below min_price."); if (a.page != null && a.page < 1) throw new AskError("page starts at 1."); },
  unit_bids: (a) => { if (!String(a.unit || "").trim()) throw new AskError("Give AEMO's unit code, for example HPR1; search finds codes."); if (a.date != null && !isDay(a.date)) throw new AskError("Give the date as YYYY-MM-DD."); },
  who_set_the_price: (a) => { for (const k of ["month", "from", "to"]) if (a[k] != null && !isMonth(a[k])) throw new AskError("Give month, from and to as YYYY-MM."); if (a.from && a.to && a.to < a.from) throw new AskError("from is after to: give from no later than to."); regionList(a.region); if (a.page != null && a.page < 1) throw new AskError("page starts at 1."); },
  whats_been_built: (a) => { if (a.region) region(a.region); if (a.from_year != null && a.to_year != null && a.from_year > a.to_year) throw new AskError("from_year is after to_year: give from_year no later than to_year."); },
};
const REGION_ARG = { type: "string", description: "A NEM region: nsw, qld, sa, tas or vic (names such as Victoria work too)." };

tool("whats_available", "What's available",
  "What the NEM data covers: the days and months on hand for each region and interconnector, AEMO's known gaps, the newest complete day, "
  + "the newest month of price-setter figures, and the data version. Call this first to see what can be asked.",
  {}, [], async (env, args, seen, now) => {
    const [ix, st, se, bs, rb] = await Promise.all(["index.json", "status.json", "setters/index.json", "bids/stats/index.json", "rebids/index.json"].map((k) => read(env, k, seen)));
    if (!ix) throw new AskError("The index of files isn't on hand right now.");
    const span = (o) => Object.fromEntries(Object.entries(o || {}).map(([k, v]) => [k, { first: v.first, last: v.last, missing: (v.missing || []).length }]));
    return {
      answer: {
        newest_complete_day: newestDay(st),
        newest_day_with_final_figures: (st && st.latest_day) || null,
        today_so_far: `Today (${nemToday(now)}) is answered from the live figures, as AEMO first publishes them.`,
        days_by_region: span(ix.regions), price_months_by_region: span(ix.prices),
        interconnectors: Object.fromEntries(Object.entries(ix.links || {}).map(([k, v]) => [k, { from: v.from, to: v.to, first: v.first, last: v.last }])),
        known_gaps_in_aemo_records: ix.gaps || {},
        price_setter_months: se ? { first: se.months[0], newest: se.newest } : null,
        bid_months: bs ? { first: bs.months[0], last: bs.months[bs.months.length - 1], note: bs.months.includes(REBUILT[0]) ? REBUILT_NOTE : "No final bids from March 2021 to July 2024 in AEMO's archive." } : null,
        ...(newRebidDays(rb).length ? { rebid_days: { first: REBIDS_PAST.first, last: newRebidDays(rb).pop(), missing: REBIDS_PAST.missing + daysBetween(REBIDS_PAST.last, newRebidDays(rb).pop()) - newRebidDays(rb).length } } : {}),
        tools: TOOLS.map((t) => t.name),
        bulk: `For many files or whole years of figures, read the files directly: ${SITE_URL}/developers lists every one.`,
      },
      definitions: { newest_complete_day: "the newest whole day on hand, its figures first or final (AEMO's next-morning report replaces first figures); emissions run to the day before until then",
        newest_day_with_final_figures: "the newest day with AEMO's final figures. Final bids (unit_bids, bid_stack, bid_changes), unit_history, emissions and fuel_revenue run to this day; the next day is added by about 5:30 am, NEM time. records, curtailment and the daily and monthly rows of emissions_of_power_used follow by about 8 am, and temperature runs about six days behind",
        first: "first day or month on hand", last: "last day or month on hand", missing: "how many days or months in between aren't on hand" },
      page: `${SITE_URL}/developers`,
    };
  });

// Several regions at once: one, a list separated by commas, or all (the default), always in the usual order.
function regionList(v) {
  const s = v == null ? "" : String(v).trim();
  if (!s || s.toLowerCase() === "all") return Object.keys(REGIONS);
  const asked = s.split(/\s*(?:,|;|&|\band\b)\s*/i).filter(Boolean).map((x) => region(x));
  return Object.keys(REGIONS).filter((k) => asked.includes(k));
}
export const PRICE_REGION_DAYS_PER_PAGE = 28;  // region-days of 5-minute prices a page holds (about 60 KB)
export const PRICE_ROWS_PER_PAGE = 366;        // daily or monthly rows a page holds
const PRICE_FIRST_DAY = "2009-07-01";

// A region's price figures over a period as units to add up: with byDay every day from the month price files; otherwise
// whole months from the region's monthly file (one read) and the days of a month the period starts or ends part way
// through from its own price file. The monthly file holds each month's exact sums (whole numbers of cents and tenths of
// a MWh, from the same daily figures), so whole months add up exactly as their days would; a file without them, or
// written against another newest day, is passed over for the price files.
async function priceUnits(env, r, from, to, byDay, newest, seen, final = newest) {
  const months = monthsFrom(from.slice(0, 7), to.slice(0, 7));
  const whole = (m) => from <= `${m}-01` && to >= lastOfMonth(m);
  const fileMonths = byDay ? months : months.filter((m) => !whole(m));
  const [mdoc, files] = await Promise.all([byDay ? null : read(env, `monthly/${r}.json`, seen),
    Promise.all(fileMonths.map((m) => read(env, `price/${r}/${m}.json`, seen)))]);
  const units = [];
  const daysOf = (f) => {
    if (!f) return;
    for (let i = 0; i < f.days; i++) {
      const d = addDays(f.first_day, i);
      if (d < from || d > to || f.avg5[i] == null || (newest && d > newest)) continue;  // not yet in: left out, never $0
      units.push(dayUnit(f, i, d));
    }
  };
  files.forEach(daysOf);
  const wholeMonths = byDay ? [] : months.filter(whole);
  if (wholeMonths.length) {
    if (mdoc && mdoc.exact && (!final || mdoc.newest_complete_day === final)) {
      const at = new Map(mdoc.months.map((m, i) => [m, i]));
      // A month with a day the monthly file hasn't got yet (newer than its newest) comes from its own price file.
      const late = newest && final && newest > final ? final.slice(0, 7) : "9999-99";
      (await Promise.all(wholeMonths.filter((m) => m >= late).map((m) => read(env, `price/${r}/${m}.json`, seen)))).forEach(daysOf);
      for (const m of wholeMonths.filter((x) => x < late)) {
        const i = at.get(m);
        if (i === undefined) continue;
        units.push({ key: m, month: m, days: mdoc.days[i], wsum: mdoc.exact.weighted_energy[i], energy: mdoc.exact.energy[i],
          avgsum: mdoc.exact.average[i], highest: mdoc.highest[i], lowest: mdoc.lowest[i], below: mdoc.below_0[i], counted: mdoc.counted_days[i],
          pending: (mdoc.pending || {})[m] || [] });
      }
    } else (await Promise.all(wholeMonths.map((m) => read(env, `price/${r}/${m}.json`, seen)))).forEach(daysOf);
  }
  return units.sort((a, b) => (a.key < b.key ? -1 : a.key > b.key ? 1 : 0));
}
// The weighted price needs AEMO's native demand, which comes a day or two after the prices themselves: days without it
// are pending, left out of the weighted figure (and named), but kept in the average, highest and lowest. Sums in whole
// numbers (cents, tenths of a MWh), so any grouping of the same days gives exactly the same figures.
function rollPrices(list, label, regionName) {
  const days = sum(list.map((x) => x.days)), e = sum(list.map((x) => x.energy)), counted = sum(list.map((x) => x.counted));
  const pend = list.flatMap((x) => x.pending);
  const out = { period: label, region: regionName, days, weighted: e ? r2(sum(list.map((x) => x.wsum)) / e / 100) : null,
    average: r2(sum(list.map((x) => x.avgsum)) / days / 100), highest: Math.max(...list.map((x) => x.highest)), lowest: Math.min(...list.map((x) => x.lowest)),
    below_0_share_pct: counted ? r2((100 * sum(list.map((x) => x.below || 0))) / (counted * PER_DAY)) : null, native_demand_mwh: e ? r1(e / 10) : null };
  if (pend.length) out.weighted_pending = pend;
  return out;
}
// The whole NEM, when all five regions are asked: the plain average is the average of the regions' averages, as AEMO gives it, and
// the weighted one counts each region by its demand. Only where every region has the same days.
function nemPrices(lists, label) {
  const days = lists.map((l) => sum(l.map((x) => x.days)));
  if (lists.length !== 5 || !days[0] || days.some((d) => d !== days[0])) return null;
  const all = rollPrices(lists.flat(), label, "the NEM"), late = [...new Set(all.weighted_pending || [])].sort();
  const same = late.every((d) => lists.every((l) => l.some((x) => x.pending.includes(d))));   // else the weighted price would leave a region out for a day
  return { ...all, days: days[0], ...(same ? {} : { weighted: null, native_demand_mwh: null }), ...(late.length ? { weighted_pending: late } : {}) };
}
// AEMO's 5-minute prices for some days: a region's month is one file (with the half-hourly trading price before October 2021); a day
// it lacks (the months AEMO's bid archive leaves out, or a day it doesn't hold in full) comes from that day's file,
// and today from the live figures. Both hold AEMO's same 5-minute prices. of(r, d): a whole day from the month file, or null; days: the rest's files.
async function pricesByDay(env, regs, dates, today, seen) {
  const months = {}, days = {};
  await Promise.all(regs.flatMap((r) => [...new Set(dates.filter((d) => d !== today).map((d) => d.slice(0, 7)))]
    .map(async (m) => { months[`${r}/${m}`] = await read(env, `bids/price/${r}/${m}.json`, seen); })));
  const of = (r, d) => {
    const f = d === today ? null : months[`${r}/${d.slice(0, 7)}`];
    if (!f || !f.price) return null;
    const i = daysBetween(f.first_day, d);
    if (i < 0 || i >= f.days) return null;
    const p = f.price.slice(i * PER_DAY, (i + 1) * PER_DAY);
    if (p.length < PER_DAY || p.some((v) => v == null)) return null;
    const tp = f.trading_price && f.trading_price.length ? f.trading_price.slice(i * 48, (i + 1) * 48) : null;
    return { prices: p, trading: tp && tp.length === 48 && tp.every((v) => v != null) ? tp : null };
  };
  await Promise.all(dates.flatMap((d) => regs.filter((r) => !of(r, d)).map(async (r) => { days[`${r}/${d}`] = await read(env, d === today ? `live/day/${r}/${d}.json` : `day/${r}/${d}.json`, seen); })));
  return { of, days };
}
// When the highest and lowest 5-minute prices were, in lists of a day's prices each: [date, prices, region, first interval].
const TIMED_DAYS = 7;   // days whose 5-minute prices rows by day or month are timed from
function timesOf(lists) {
  let hi = null, lo = null;
  for (const [d, p, r, i0 = 0] of lists) (p || []).forEach((v, i) => { if (v == null) return; const x = [v, `${d} ${ending(i0 + i)}`, r]; if (!hi || v > hi[0]) hi = x; if (!lo || v < lo[0]) lo = x; });
  return hi && { hi, lo };
}
// A row with those times beside its highest and lowest (for the NEM, which region each was in).
const timed = (row, t, nem) => (!row || !t ? row : Object.fromEntries(Object.entries(row).flatMap(([k, v]) => { const x = { highest: t.hi, lowest: t.lo }[k]; return x ? [[k, v], [`${k}_at`, x[1]], ...(nem ? [[`${k}_in`, x[2]]] : [])] : [[k, v]]; })));
function nemSoFar(list) {
  if (list.length !== 5 || list.some((x) => x.to !== list[0].to || x.intervals !== list[0].intervals)) return null;
  const mean = (k) => r2(sum(list.map((x) => x[k])) / 5);
  const top = list.reduce((a, b) => (b.highest > a.highest ? b : a)), low = list.reduce((a, b) => (b.lowest < a.lowest ? b : a));
  return { ...list[0], region: "the NEM", average: mean("average"), highest: top.highest, highest_at: top.highest_at, highest_in: top.region, lowest: low.lowest, lowest_at: low.lowest_at, lowest_in: low.region, below_0_share_pct: mean("below_0_share_pct") };
}
function todayPrices(lv, today, regionName) {
  const ps = lv && lv.price ? lv.price.filter((v) => v != null) : [];
  if (!ps.length) return null;
  return { region: regionName, date: today, to: ending(lastWith(lv.price)), intervals: ps.length, average: r2(sum(ps) / ps.length), ...timed({ highest: Math.max(...ps), lowest: Math.min(...ps) }, timesOf([[today, lv.price]])),
    below_0_share_pct: r2((100 * ps.filter((v) => v < 0).length) / ps.length), weighted: null, weighted_pending: [today],
    note: "Today so far, from the live figures as AEMO first publishes them; the weighted price comes with AEMO's figures for the day, a day or two later." };
}
const TIMES_DEFS = { highest_at: "the day and the end of the 5-minute interval with the highest price, NEM time; the first of them, if several", lowest_at: "the same, for the lowest" };
const TO_THE_CENT = "rounded to the cent, so a price of 0 can be a small amount above or below $0";
// Part of each day: optional start and end times for the tools that give 5-minute figures. An interval is in when it ends after start and
// at or before end, so 16:00 to 18:00 is two whole hours. Null when neither is given: the answer is then as it always was.
const partArgs = (what = "intervals ending after it", upto = "intervals ending at or before it") => ({
  start: { type: "string", description: `Optional: only from this time of day, HH:MM NEM time (${what}). Defaults to 00:00.` },
  end: { type: "string", description: `Optional: only to this time of day, HH:MM NEM time (${upto}). Defaults to 24:00.` } });
function partOfDay(args) {
  if (args.start == null && args.end == null) return null;
  const from = args.start == null ? 0 : clock(args.start), to = args.end == null ? 1440 : clock(args.end);
  if (from == null || to == null) throw new AskError("Give start and end as HH:MM, NEM time, for example 16:00 and 18:00.");
  if (to <= from) throw new AskError("end must be later than start. For a time that crosses midnight, ask for each side of it.");
  const i0 = Math.floor(from / 5), i1 = Math.floor(to / 5);  // intervals i0 to i1 - 1 (interval i ends at 5(i + 1) minutes)
  if (i1 <= i0) throw new AskError("start and end are too close together: no 5-minute interval ends between them.");
  return { i0, i1, n: i1 - i0, start: i0 ? ending(i0 - 1) : "00:00", end: ending(i1 - 1) };
}
const PART_DEFS = { start: "the time of day the figures start from: the first interval ends 5 minutes after it", end: "the time of day they go to: the end of the last interval" };
const CUT_HOUR = { end: `${PART_DEFS.end}; an hour that start or end cuts short is averaged over the intervals kept` };
// Checked before anything is read. Rows by day or month hold whole days, so they don't go with part of one.
for (const name of ["prices", "fuel_mix", "day_on_the_grid", "unit_bids", "unit_output", "who_set_the_price"]) {
  const words = CHECK[name];
  CHECK[name] = (a) => { words(a); if (partOfDay(a) && ["daily", "monthly", "fuels"].includes(a.detail)) throw new AskError(`start and end go with the 5-minute detail; detail: ${a.detail} covers whole days. Leave out one or the other.`); };
}
const PRICE_DEFS = {
  weighted: "price weighted by native demand (AEMO's initial supply plus its total intermittent generation), $/MWh before GST, as the AER and AEMO weight it; null when no day in the row has it yet (see weighted_pending)",
  average: "plain average of the 5-minute prices, $/MWh before GST", highest: "highest 5-minute price, $/MWh before GST", lowest: "lowest 5-minute price, $/MWh before GST",
  below_0_share_pct: "share of 5-minute intervals with a price below $0, counted before rounding, %",
  native_demand_mwh: "the native demand the weighted price is weighted by, MWh", days: "days with price figures in the row (days not yet in are left out)",
  weighted_pending: "days with prices but not yet AEMO's native demand figures: the weighted price for them is pending (left out of the weighted figure, kept in the average, highest and lowest) and fills in a day or two later",
  whole_period: "each region's figures over the whole period asked (the same on every page)", rows: "a row for each day or month and region on this page, by date then region",
  today_so_far: "today's prices so far for each region, from the live figures; the weighted price for today is pending",
  newest_complete_day: "the newest whole day on hand, its figures first or final (days_with_first_figures in data_version names the first ones); its weighted price may still be pending",
  page: "this page, from 1", pages: "how many pages the whole answer takes", next_page: "the page to ask for next, or null on the last page",
  prices: "the region's 5-minute prices for the day, $/MWh before GST, in time order: prices[0] is the 5 minutes ending 00:05 and prices[287] the 5 minutes ending 24:00 (NEM time); today's stop at the latest interval so far; " + TO_THE_CENT,
  trading_prices: "before 1 October 2021, where on hand: AEMO's half-hourly trading price, which settled the market until then, $/MWh; trading_prices[0] is the half-hour ending 00:30 and trading_prices[47] the half-hour ending 24:00",
  so_far: "today only: the latest 5-minute interval with a price, from the live figures as AEMO first publishes them",
  days_without_prices: "days in the period with no 5-minute prices on hand for a region (AEMO's own records lack them)",
  source_price: "AEMO's pricing run (the regional reference price; intervention runs left out)",
};

tool("prices", "Wholesale prices",
  "Wholesale electricity prices over any period, for one region, several or all five at once (the default). Full detail by default: "
  + "every 5-minute regional price as a list for each day in time order (the first value is the 5 minutes ending 00:05, the 288th the 5 minutes "
  + "ending 24:00, NEM time), a day for each region at a time, paged (the first page in full, how many pages there are, and the page "
  + "to ask for next), with AEMO's half-hourly trading price as well before 1 October 2021. detail: daily or monthly gives a row for each day "
  + "or month and region, and each region's whole period: the price weighted by native demand (as the AER and AEMO weight it), the plain "
  + "average of 5-minute prices, the highest and lowest 5-minute price (with when, for up to 7 days), and how often the price was below $0, with the whole NEM too when all five are asked. Before GST. From July 2009 to now. "
  + "start and end keep part of each day, each day apart; for one average over chosen hours, weekdays or times something else was true, use interval_stats.",
  { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
    from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
    to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
    detail: { type: "string", enum: ["5min", "daily", "monthly"], description: "Optional: 5min (the default) for every 5-minute price, or daily or monthly for a row for each day or month." },
    ...partArgs(),
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  ["from"], async (env, args, seen, now) => {
    const regs = regionList(args.region);
    let from = args.from, to = args.to || args.from;
    if (isMonth(from)) from = `${from}-01`;
    if (isMonth(to)) to = lastOfMonth(to);
    if (!isDay(from) || !isDay(to) || from > to) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
    if (daysBetween(from, to) > 7320) throw new AskError("Ask for at most 20 years at a time.");
    const detail = args.detail || "5min", page = Math.max(1, args.page || 1);
    const today = nemToday(now);
    const st = await read(env, "status.json", seen);
    const newest = newestDay(st), final = st && st.latest_day;
    const wantToday = from <= today && to >= today;
    // Complete days run from July 2009 to the newest complete day; today comes from the live figures.
    const lo = from < PRICE_FIRST_DAY ? PRICE_FIRST_DAY : from, hi = newest && to > newest ? newest : to;
    const dates = [];
    for (let d = lo; d <= hi && d < today; d = addDays(d, 1)) dates.push(d);
    const names = regs.map((r) => REGIONS[r]);
    const none = () => new AskError(`No price figures for ${names.length === 5 ? "the NEM's regions" : names.join(", ")} from ${from} to ${to}: prices run from July 2009 to the newest complete day (${newest || "see whats_available"}), and today so far from the live figures.`);
    const pagesOf = (n, per) => Math.max(1, Math.ceil(n / per));
    const checkPage = (pages) => { if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`); };
    const link = (last) => (last === today ? `${SITE_URL}/#${regs[0]}/${today}` : `${SITE_URL}/prices#${regs[0]}/${last}`);

    if (detail === "5min") {
      // Pages hold whole days for every region asked, fixed before anything else is read.
      const all = wantToday ? [...dates, today] : dates;
      if (!all.length) throw none();
      // Part of each day takes less room, so a page holds more days: up to a month of all five regions.
      const w = partOfDay(args), regionDays = w ? Math.min(155, Math.floor((PRICE_REGION_DAYS_PER_PAGE * PER_DAY) / (w.n + 15))) : PRICE_REGION_DAYS_PER_PAGE;
      const per = Math.max(1, Math.floor(regionDays / regs.length)), pages = pagesOf(all.length, per);
      checkPage(pages);
      const mine = all.slice((page - 1) * per, page * per);
      const { of: fromMonth, days: daysFiles } = await pricesByDay(env, regs, mine, today, seen);
      const blocks = [], lacking = [];
      for (const d of mine) {
        for (const r of regs) {
          const got = fromMonth(r, d);
          if (got) { blocks.push({ date: d, region: REGIONS[r], prices: got.prices, ...(got.trading ? { trading_prices: got.trading } : {}) }); continue; }
          const f = daysFiles[`${r}/${d}`];
          const last = f && f.price ? lastWith(f.price) : -1;
          if (last < 0) { if (d !== today) lacking.push(`${d} ${REGIONS[r]}`); continue; }
          if (d === today) blocks.push({ date: d, region: REGIONS[r], so_far: ending(last), prices: f.price.slice(0, last + 1) });
          else blocks.push({ date: d, region: REGIONS[r], prices: f.price });
        }
      }
      if (!blocks.length && !lacking.length) throw none();
      // Where in the list a day's highest and lowest are, so nobody has to count along it.
      const extremes = ({ prices, ...b }) => { const t = timesOf([[b.date, prices]]); return { ...b, ...(t ? { highest: t.hi[0], highest_at: t.hi[1], lowest: t.lo[0], lowest_at: t.lo[1] } : {}), prices }; };
      const part = ({ prices, trading_prices: trading, ...b }) => {
        const p = prices.slice(w.i0, w.i1), v = p.filter((x) => x != null);
        return { ...b, ...timed({ average: v.length ? r2(sum(v) / v.length) : null, highest: v.length ? Math.max(...v) : null, lowest: v.length ? Math.min(...v) : null }, timesOf([[b.date, p, b.region, w.i0]])), prices: p,
          ...(trading ? { trading_prices: trading.slice(Math.floor(w.i0 / 6), Math.ceil(w.i1 / 6)) } : {}) };
      };
      return {
        answer: { regions: names, newest_complete_day: newest, detail, from: all[0], to: all[all.length - 1], ...(w ? { start: w.start, end: w.end } : {}), page, pages, next_page: page < pages ? page + 1 : null,
          first_interval_ending: w ? ending(w.i0) : "00:05", ...(w && blocks.some((b) => b.trading_prices) ? { first_half_hour_ending: ending(Math.floor(w.i0 / 6), 30) } : {}), interval_minutes: 5, days: blocks.map(w ? part : extremes), ...(lacking.length ? { days_without_prices: lacking } : {}) },
        definitions: { ...PRICE_DEFS, ...TIMES_DEFS, regions: "the regions asked, in the usual order", from: "first day of the whole answer", to: "last day of the whole answer",
          first_interval_ending: "the end of the first 5-minute interval of each day (NEM time)", days: "a day of prices for each region on this page, by date then region",
          ...(w ? { ...PART_DEFS, first_interval_ending: "the end of the first 5-minute interval given for each day (NEM time)", first_half_hour_ending: "the end of the first half-hour in trading_prices",
            average: "plain average of that day's 5-minute prices from start to end, not of the whole day, $/MWh", highest: "highest of them, $/MWh", lowest: "lowest of them, $/MWh",
            prices: `the region's 5-minute prices from start to end that day, $/MWh, in time order, the first ending at first_interval_ending; today's stop at the latest interval so far; ${TO_THE_CENT}`,
            trading_prices: "before 1 October 2021, where on hand: AEMO's half-hourly trading price, which settled the market until then, $/MWh, for each half-hour that start to end touches" } : {}) },
        page: link(all[all.length - 1]),
      };
    }

    // Daily or monthly rows, with each region's whole period (from the monthly files and at most two price files each).
    const byDay = detail === "daily";
    const keys = byDay ? dates : (dates.length ? monthsFrom(dates[0].slice(0, 7), dates[dates.length - 1].slice(0, 7)) : []);
    const whole5 = regs.length === 5, per = Math.max(1, Math.floor(PRICE_ROWS_PER_PAGE / (regs.length + (whole5 ? 1 : 0)))), pages = pagesOf(keys.length, per);
    checkPage(pages);
    const mine = keys.slice((page - 1) * per, page * per);
    const [wholes, lives, pageUnits] = await Promise.all([
      Promise.all(regs.map((r) => (dates.length ? priceUnits(env, r, dates[0], dates[dates.length - 1], false, newest, seen, final) : []))),
      Promise.all(regs.map((r) => (wantToday ? read(env, `live/day/${r}/${today}.json`, seen) : null))),
      byDay && mine.length ? Promise.all(regs.map((r) => priceUnits(env, r, mine[0], mine[mine.length - 1], true, newest, seen, final))) : null]);
    // The files behind the rows don't say when the highest and lowest were: over a few days, the 5-minute prices do.
    const few = dates.length > 0 && dates.length <= TIMED_DAYS ? await pricesByDay(env, regs, dates, today, seen) : null;
    const lists = (rs, ds) => (few ? timesOf(ds.flatMap((d) => rs.map((r) => { const got = few.of(r, d), f = few.days[`${r}/${d}`]; return [d, got ? got.prices : f && f.price, REGIONS[r]]; }))) : null);
    const daysIn1 = (g) => (byDay ? [g] : dates.filter((d) => d.startsWith(g)));
    const whole = [], rows = [], todays = [], byGroup = new Map();
    regs.forEach((r, k) => {
      const units = wholes[k];
      if (units.length) whole.push({ ...timed(rollPrices(units, "whole period", REGIONS[r]), lists([r], dates)), period: "whole period" });
      const t = todayPrices(lives[k], today, REGIONS[r]);
      if (t) todays.push(t);
      const groups = new Map();
      (byDay ? (pageUnits ? pageUnits[k] : []) : units.filter((x) => mine.includes(x.month))).forEach((x) => {
        const g = byDay ? x.key : x.month;
        if (!groups.has(g)) groups.set(g, []);
        groups.get(g).push(x);
      });
      groups.forEach((list, g) => { rows.push(timed(rollPrices(list, g, REGIONS[r]), lists([r], daysIn1(g)))); byGroup.set(g, [...(byGroup.get(g) || []), list]); });
    });
    if (whole5) {
      const put = (to, x) => { if (x) to.push(x); };
      byGroup.forEach((of5, g) => put(rows, timed(nemPrices(of5, g), lists(regs, daysIn1(g)), true)));
      put(whole, timed(nemPrices(wholes, "whole period"), lists(regs, dates), true));
      put(todays, nemSoFar(todays));
    }
    if (!whole.length && !todays.length) throw none();
    const order = Object.fromEntries([...names, "the NEM"].map((n, i) => [n, i]));
    rows.sort((a, b) => (a.period < b.period ? -1 : a.period > b.period ? 1 : order[a.region] - order[b.region]));
    const firstDay = dates.length ? dates[0] : today, lastDay = dates.length ? dates[dates.length - 1] : today;
    return {
      answer: { regions: names, newest_complete_day: newest, detail, from: firstDay, to: lastDay, page, pages, next_page: page < pages ? page + 1 : null,
        whole_period: whole, ...(dates.length > TIMED_DAYS ? { when_highest_and_lowest: `not in these rows: interval_stats with measure price gives highest_at and lowest_at for any period, as do these rows for up to ${TIMED_DAYS} days` } : {}), rows_by: byDay ? "day" : "month", rows, ...(todays.length ? { today_so_far: todays } : {}) },
      definitions: { ...PRICE_DEFS, ...TIMES_DEFS, regions: "the regions asked, in the usual order", from: "first day of the whole answer", to: "last day of the whole answer",
        period: "the day or month the row covers (whole period for each region's total)",
        ...(whole5 ? { region: "the region, or the NEM: all five. Its average is the plain average of the five regions' averages, its weighted price counts each region by its demand, its highest and lowest are of any region (highest_in and lowest_in say which, where the time is given), and its below_0_share_pct counts every region's intervals" } : {}) },
      // Today alone: the grid page, which shows today so far; otherwise the prices page at the period's last day.
      page: link(dates.length ? lastDay : today),
    };
  });

export const SPIKE_PAGE_BYTES = 60000;    // the most a page of spikes is expected to hold (about 60 KB, like the other tools)
export const SPIKE_FILES_PER_PAGE = 36;    // the most price files a page reads (month files, or day files in the months the bid archive lacks)
// The pages of a spike answer, fixed before any 5-minute price is read: region-days in date order, each costing about
// 100 bytes plus 20 for each interval it may hold above the level (at most its count above $300 from the yearly summary
// when the level is $300 or more, else every interval), until a page reaches about 60 KB or reads 36 price files.
export function spikePages(found, today, noFiles = false) {
  const pages = [];
  let cur = null;
  for (const x of found) {
    const [d, r, bound] = x, m = d.slice(0, 7);
    const file = d === today ? `live/${r}` : isRebuilt(m) ? `day/${r}/${d}` : `${r}/${m}`;
    const cost = 100 + 20 * bound;
    if (!cur || (cur.days.length && (cur.bytes + cost > SPIKE_PAGE_BYTES || (!noFiles && !cur.files.has(file) && cur.files.size >= SPIKE_FILES_PER_PAGE)))) {
      cur = { days: [], bytes: 0, files: new Set() };
      pages.push(cur);
    }
    cur.days.push(x); cur.bytes += cost; cur.files.add(file);
  }
  return pages.map((pg) => pg.days);
}
const SPIKE_FILES = 25;                 // yearly summary files one answer reads at most to find the days
const SPIKE_FILE_LEVEL = 300;           // the yearly spike files hold every interval above this
const SPIKE_LOWEST = 100;               // the lowest level asked for, $/MWh

tool("price_spikes", "Price spikes",
  "Every 5-minute interval with a price above a level you choose (default $300/MWh) over any period of up to 25 region-years an answer "
  + "(25 years for one region, 5 for all five), for one region, several or all five at once (the default): each day that went above it, with "
  + "its highest price, how many intervals were above, and each of those intervals' time and price, in pages of up to about 63 KB of answer "
  + "(a response carries it twice, as structured content and as its text copy, so up to about 127 KB), the first page in full, how many "
  + "pages there are, and the page to ask for next. The days are found "
  + "from each day's highest price, so the count of days above the level covers the whole period on every page. From July 2009 to the "
  + "newest complete day, and today so far from the live figures. who_set_the_price gives which offers set the price in those intervals.",
  { level: { type: "number", description: "Optional: the price level in $/MWh, $100 or more; intervals above it are listed. Defaults to 300." },
    region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
    from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
    to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  ["from"], async (env, args, seen, now) => {
    const level = args.level == null ? 300 : Number(args.level);
    if (!Number.isFinite(level) || typeof args.level === "boolean") throw new AskError("level must be a number of dollars per MWh, for example 300.");
    if (level < SPIKE_LOWEST) throw new AskError(`Give a level of $${SPIKE_LOWEST}/MWh or more (prices gives every 5-minute price for any period).`);
    const regs = regionList(args.region);
    let from = args.from, to = args.to || args.from;
    if (isMonth(from)) from = `${from}-01`;
    if (isMonth(to)) to = lastOfMonth(to);
    if (!isDay(from) || !isDay(to) || from > to) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
    const page = Math.max(1, args.page || 1);
    const today = nemToday(now);
    const st = await read(env, "status.json", seen);
    const newest = newestDay(st);
    const lo = from < PRICE_FIRST_DAY ? PRICE_FIRST_DAY : from, hi = newest && to > newest ? newest : (to >= today ? addDays(today, -1) : to);
    const years = [];
    for (let y = +lo.slice(0, 4); lo <= hi && y <= +hi.slice(0, 4); y++) years.push(y);
    if (regs.length * years.length > SPIKE_FILES) {
      throw new AskError(`One answer looks through at most ${SPIKE_FILES} region-years: ask ${Math.floor(SPIKE_FILES / regs.length)} years or fewer for ${regs.length === 5 ? "all five regions" : `${regs.length} regions`}, or fewer regions.`);
    }
    const wantToday = from <= today && to >= today;
    // At $300 or more, the yearly spike files hold every interval above $300 with its price, so one round of reads
    // answers the whole page; below $300 (or where a year's spike file isn't built yet), the days are found from each
    // day's highest price in the yearly summaries and their prices read from the month files.
    const [spikeDocs, lives] = await Promise.all([
      level >= SPIKE_FILE_LEVEL ? Promise.all(regs.flatMap((r) => years.map(async (y) => [r, await read(env, `summary/spikes/${r}/${y}.json`, seen)]))) : [],
      Promise.all(regs.map(async (r) => [r, wantToday ? await read(env, `live/day/${r}/${today}.json`, seen) : null]))]);
    if (level >= SPIKE_FILE_LEVEL && spikeDocs.every(([, doc]) => doc && doc.dates)) {
      return spikesFromFiles({ spikeDocs, lives, level, regs, lo, hi, today, wantToday, page });
    }
    const sums = await Promise.all(regs.flatMap((r) => years.map(async (y) => [r, await read(env, `summary/${r}/${y}.json`, seen)])));
    const found = [];
    sums.forEach(([r, doc]) => {
      if (!doc || !doc.dates || !doc.price_high) return;
      doc.dates.forEach((d, i) => {
        const h = doc.price_high[i];
        if (d >= lo && d <= hi && h != null && h > level) found.push([d, r, level >= 300 && doc.above_300 && doc.above_300[i] != null ? doc.above_300[i] : PER_DAY]);
      });
    });
    lives.forEach(([r, f]) => { const ps = f && f.price ? f.price.filter((v) => v != null) : []; if (ps.length && Math.max(...ps) > level) found.push([today, r, ps.filter((v) => v > level).length]); });
    const order = Object.fromEntries(Object.keys(REGIONS).map((k, i) => [k, i]));
    found.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : order[a[1]] - order[b[1]]));
    const daysAbove = Object.fromEntries(regs.map((r) => [REGIONS[r], found.filter((x) => x[1] === r).length]));
    const packed = spikePages(found, today), pages = Math.max(1, packed.length);
    if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`);
    const mine = packed.length ? packed[page - 1] : [];
    // Each day's 5-minute prices: the region's month file, or the day's own file where the month file lacks it, or today's live file.
    const months = {}, dayFiles = {};
    await Promise.all([...new Set(mine.filter(([d]) => d !== today).map(([d, r]) => `${r}/${d.slice(0, 7)}`))]
      .map(async (k) => { months[k] = await read(env, `bids/price/${k}.json`, seen); }));
    const fromMonth = (r, d) => {
      const f = months[`${r}/${d.slice(0, 7)}`];
      if (!f || !f.price) return null;
      const i = daysBetween(f.first_day, d);
      const p = i >= 0 && i < f.days ? f.price.slice(i * PER_DAY, (i + 1) * PER_DAY) : [];
      return p.length === PER_DAY && p.every((v) => v != null) ? p : null;
    };
    await Promise.all(mine.filter(([d, r]) => d === today || !fromMonth(r, d)).map(async ([d, r]) => {
      dayFiles[`${r}/${d}`] = await read(env, d === today ? `live/day/${r}/${d}.json` : `day/${r}/${d}.json`, seen);
    }));
    const days = [], lacking = [];
    for (const [d, r] of mine) {
      const f = dayFiles[`${r}/${d}`];
      const p = (d !== today && fromMonth(r, d)) || (f && f.price) || null;
      if (!p) { lacking.push(`${d} ${REGIONS[r]}`); continue; }
      const above = [];
      p.forEach((v, i) => { if (v != null && v > level) above.push([ending(i), v]); });
      days.push({ date: d, region: REGIONS[r], ...(d === today ? { so_far: ending(lastWith(p)) } : {}), highest: Math.max(...p.filter((v) => v != null)),
        intervals_above: above.length, intervals: above });
    }
    const lastDay = found.length ? found[found.length - 1][0] : hi;
    return spikeAnswer({ regs, level, lo, hi, today, wantToday, daysAbove, page, pages, days, lacking, lastDay });
  });

// A price_spikes answer: the same fields however the days were found.
function spikeAnswer({ regs, level, lo, hi, today, wantToday, daysAbove, page, pages, days, lacking, lastDay }) {
    return {
      answer: { regions: regs.map((r) => REGIONS[r]), level, from: lo, to: wantToday ? today : hi, days_above_level: daysAbove, page, pages, next_page: page < pages ? page + 1 : null,
        days, ...(lacking.length ? { days_without_prices: lacking } : {}) },
      definitions: {
        regions: "the regions asked, in the usual order", level: "the price level asked, $/MWh: intervals with a price above it (not equal to it) are listed",
        from: "first day looked through", to: "last day looked through", days_above_level: "for each region, the days in the whole period with at least one 5-minute price above the level (the same on every page)",
        page: "this page, from 1", pages: "how many pages the whole answer takes", next_page: "the page to ask for next, or null on the last page",
        days: "each day on this page that went above the level, by date then region", highest: "the day's highest 5-minute price, $/MWh",
        intervals_above: "how many of the day's 5-minute intervals had a price above the level",
        intervals: "each of those intervals: [the time it ends (NEM time), the 5-minute regional price in $/MWh]",
        so_far: "today only: the latest interval with a price, from the live figures as AEMO first publishes them",
        days_without_prices: "days found above the level whose 5-minute prices aren't on hand (AEMO's own records lack them)",
        source_price: "AEMO's pricing run (the regional reference price; intervention runs left out)",
      },
      page: `${SITE_URL}/prices#${regs[0]}/${lastDay}`,
    };
}

// price_spikes at $300 or more from the yearly spike files (summary/spikes/<region>/<year>.json: each day with a 5-minute
// price above $300, its highest price and every interval above $300 as [index, price]); today from the live figures.
function spikesFromFiles({ spikeDocs, lives, level, regs, lo, hi, today, wantToday, page }) {
  const byDay = new Map();
  spikeDocs.forEach(([r, doc]) => {
    doc.dates.forEach((d, i) => {
      if (d < lo || d > hi || !(doc.highest[i] > level)) return;
      byDay.set(`${d}|${r}`, { date: d, region: r, highest: doc.highest[i], above: doc.intervals[i].filter(([, v]) => v > level) });
    });
  });
  lives.forEach(([r, f]) => {
    const ps = f && f.price ? f.price : [];
    const above = []; ps.forEach((v, i) => { if (v != null && v > level) above.push([i, v]); });
    if (above.length) byDay.set(`${today}|${r}`, { date: today, region: r, highest: Math.max(...ps.filter((v) => v != null)), above, so_far: ending(lastWith(ps)) });
  });
  const order = Object.fromEntries(Object.keys(REGIONS).map((k, i) => [k, i]));
  const found = [...byDay.values()].sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : order[a.region] - order[b.region]));
  const daysAbove = Object.fromEntries(regs.map((r) => [REGIONS[r], found.filter((x) => x.region === r).length]));
  const packed = spikePages(found.map((x) => [x.date, x.region, x.above.length]), today, true), pages = Math.max(1, packed.length);
  if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`);
  const want = new Set((packed.length ? packed[page - 1] : []).map(([d, r]) => `${d}|${r}`));
  const days = found.filter((x) => want.has(`${x.date}|${x.region}`)).map((x) => ({ date: x.date, region: REGIONS[x.region],
    ...(x.so_far ? { so_far: x.so_far } : {}), highest: x.highest, intervals_above: x.above.length, intervals: x.above.map(([i, v]) => [ending(i), v]) }));
  const lastDay = found.length ? found[found.length - 1].date : hi;
  return spikeAnswer({ regs, level, lo, hi, today, wantToday, daysAbove, page, pages, days, lacking: [], lastDay });
}

// The finest detail on hand by default: every 5-minute interval; hourly averages only when asked for.
const DETAIL_ARG = { type: "string", enum: ["5min", "hourly"],
  description: "Optional: 5min (the default) for every 5-minute interval of the day, or hourly for hourly averages." };
const hourly = (args) => args.detail === "hourly";

// A day's 5-minute rows, the one shape day_on_the_grid and fuel_mix give: price, demand, net imports, each fuel's output,
// charging, and rooftop solar (AEMO's half-hourly estimate, the same in each 5 minutes of its half-hour). `cut`: today's
// intervals so far; `from`: the first interval wanted.
function dayRows(d, cut, from = 0) {
  const v = (a, i) => (a && a[i] != null ? a[i] : null);
  const fuelsIn = FUELS.filter((f) => d.output && d.output[f]);
  const roofMw = d.rooftop_solar && d.rooftop_solar.mw ? d.rooftop_solar.mw : null;
  const rows = [];
  for (let i = from; i < cut; i++) {
    const row = { interval_ending: ending(i), price: v(d.price, i), demand: v(d.demand, i), net_imports: v(d.net_imports, i) };
    fuelsIn.forEach((f) => { row[f] = v(d.output[f], i); });
    row.charging = v(d.charging, i);
    row.rooftop = roofMw ? v(roofMw, Math.floor(i / 6)) : null;
    rows.push(row);
  }
  return rows;
}
const OUTPUT_START = "Output (each fuel, and charging) is AEMO's reading at the start of the 5-minute interval, though the row is named by its end; dispatch targets are for its end";
const ROW_DEFINITION = `every 5-minute interval, a row each: price $/MWh (${TO_THE_CENT}); ` + "demand (AEMO's scheduled demand, total demand), net imports "
  + "(above zero imported), each fuel's output and charging (below zero), all in MW. Output and charging are as AEMO measured them; demand and net imports are "
  + "from AEMO's dispatch, and what flowed can differ, most of all when something on the grid fails; rooftop is AEMO's rooftop solar "
  + "estimate, MW, which AEMO makes for each half-hour, so it is the same in each 5 minutes of its half-hour (summing MW/12 over the rows "
  + "still gives its energy); null where AEMO's records have no figure. " + OUTPUT_START;

// A day file's energy from each fuel and its share of generation, from interval a to b - 1 (part: only part of the day was asked).
function dayMix(d, { a, b, covered, span, first, part, n }) {
  const fuelsIn = FUELS.filter((f) => d.output && d.output[f]);
  const has = (i) => fuelsIn.some((f) => d.output[f][i] != null);
  const roofMw = d.rooftop_solar && d.rooftop_solar.mw ? d.rooftop_solar.mw : null;
  const roofAt = (i) => (roofMw ? roofMw[Math.floor(i / 6)] : null);  // the half-hour each 5 minutes falls in
  const roofKnown = (i) => !roofMw || roofAt(i) != null;
  const read_ = (first ? readings(d.output || {}, covered) : Array.from({ length: covered }, (_, i) => [i, i]).filter(([i]) => has(i))).filter(([i]) => i >= a && i < b);
  const withOutput = read_.map(([, at]) => at), both_ = read_.filter(([i]) => roofKnown(i)), withBoth = both_.map(([, at]) => at);
  const scale = first && withOutput.length ? span / withOutput.length : 1;
  const fuels = {};
  const unread = part && !withOutput.length;   // part of a day with no reading at all: missing, not zero
  fuelsIn.forEach((f) => { fuels[f] = unread ? null : r1((sum(withOutput.map((i) => d.output[f][i])) * scale) / 12); });
  const roofHalves = roofMw ? roofMw.slice(Math.floor(a / 6), Math.ceil(b / 6)).filter((v) => v != null) : [];
  const roof = !roofMw || (part && !roofHalves.length) ? null : part ? r1(sum(Array.from({ length: b - a }, (_, k) => roofAt(a + k))) / 12) : r1(sum(roofHalves) / 2);
  const both = Object.fromEntries(fuelsIn.map((f) => [f, sum(withBoth.map((i) => d.output[f][i]))]));
  if (roofMw) both.rooftop = sum(both_.map(([i]) => roofAt(i)));
  const gen = sum(Object.values(both));
  const share = Object.fromEntries(Object.entries(both).map(([k, v]) => [k, gen ? r1((100 * v) / gen) : null]));
  return { withOutput, withBoth, fuels, roof, roofMw, roofHalves, share, unread, scale };
}
const chargingOf = (d, { withOutput, unread, scale }) => (d.charging && !unread ? r1((sum(withOutput.map((i) => d.charging[i])) * scale) / 12) : null);

tool("day_on_the_grid", "A day on the grid",
  "One region's day at full 5-minute detail by default: energy from each fuel and its share, price, demand, net imports, charging and pumping, "
  + "and rooftop solar, with every 5-minute interval (price, demand, net imports, output by fuel, charging, and rooftop solar for its "
  + "half-hour); hourly averages only if asked. Output by fuel covers coal, gas, hydro, wind farms, solar farms, batteries and other. Days "
  + "from November 2010; today is answered from the live figures as AEMO first publishes them. start and end give part of the day only, its totals and averages worked out for that part. For several days or regions, use fuel_mix.",
  { region: REGION_ARG, date: { type: "string", description: "The day, YYYY-MM-DD (NEM time). Defaults to the newest complete day." },
    detail: DETAIL_ARG, ...partArgs() },
  ["region"], async (env, args, seen, now) => {
    const r = region(args.region);
    let date = args.date;
    if (!date) date = newestDay(await read(env, "status.json", seen));
    if (!isDay(date)) throw new AskError("Give the date as YYYY-MM-DD.");
    const live = date === nemToday(now);
    const d = await read(env, live ? `live/day/${r}/${date}.json` : `day/${r}/${date}.json`, seen);
    if (!d) throw new AskError(`No figures for ${REGIONS[r]} on ${date}. Days run from 1 November 2010 to the newest complete day, and today from the live figures; whats_available lists AEMO's gaps.`);
    const n = d.price.length, mwh = (a) => r1(sum(a) / 12);
    // On a day with gaps in AEMO's records each figure counts the intervals it has, as the daily summaries do: unit
    // output (each fuel, and charging) the 5-minute intervals with unit output; rooftop solar the half-hours with
    // AEMO's estimate; net imports every interval. Shares of generation are of the intervals with both unit output and
    // rooftop solar, as on the grid page. For today, and a day of first figures, each fuel's energy is the average of its
    // readings over the time covered: one for each interval, the next nearest where one is missing (src/newest.js readings).
    const first = live || !!d.first_figures;
    const covered = first ? lastWith(d.price) + 1 : n;
    // Part of the day (start and end): everything below counts intervals a to b - 1 only.
    const w = partOfDay(args), a = w ? w.i0 : 0, b = w ? Math.min(w.i1, live ? covered : n) : Infinity, span = Math.min(b, covered) - a;
    if (w && b <= a) throw new AskError(`No figures yet today after ${w.start}: they go to ${ending(covered - 1)} so far.`);
    const { withOutput, withBoth, fuels, roof, roofMw, roofHalves, share, unread, scale } = dayMix(d, { a, b, covered, span, first, part: !!w, n });
    const notes = [...(d.notes || [])];
    const lackOut = (w ? b - a : n) - withOutput.length, lackRoof = roofMw ? (w ? Math.ceil(b / 6) - Math.floor(a / 6) : 48) - roofHalves.length : 0;
    if (!first && (lackOut || lackRoof)) {
      notes.push(`AEMO's own records lack ${[lackOut ? `unit output for ${lackOut} of ${w ? `the ${b - a} intervals from ${w.start} to ${w.end}` : "the day's 288 intervals"}` : "", lackRoof ? `rooftop solar for ${lackRoof} of ${w ? "the half-hours they fall in" : "its 48 half-hours"}` : ""].filter(Boolean).join(" and ")}: `
        + `each figure counts the intervals it has, and the shares of generation are of the ${withBoth.length} intervals with both.`);
    }
    if (live && d.output_minutes !== 5) notes.push("Today so far: the mix is read about every 10 minutes, so each fuel's energy is the average of those readings over the time so far.");
    if (live && !roofMw) notes.push("Rooftop solar isn't included: AEMO's estimate for today isn't on hand yet.");
    if (live && roofMw) notes.push(`Rooftop solar is AEMO's estimate for each half hour, out about 35 minutes after it ends: to ${String(d.rooftop_solar.to || "").slice(11, 16)} so far. Its energy is to then, and the shares are of the intervals with it.`);
    if (live && hourly(args) && !w && covered % 12) notes.push(`The last hour isn't over: its averages are of the 5-minute intervals so far (to ${ending(covered - 1)}).`);

    const charging = chargingOf(d, { withOutput, unread, scale });
    const at = (list, pick) => { let j = -1; list.forEach((v, i) => { if (i >= a && i < b && v != null && (j < 0 || pick(v, list[j]))) j = i; }); return j < 0 ? null : { value: list[j], interval_ending: ending(j) }; };
    const hours = [], intervals = [];
    if (hourly(args)) {
      const to = w ? b : live ? covered : n;
      for (let h = Math.floor(a / 12); h < Math.ceil(to / 12); h++) {  // today: only the hours that have begun
        const lo = Math.max(a, h * 12), hi = w ? Math.min(b, h * 12 + 12) : h * 12 + 12;
        const s = (list) => { const v = list.slice(lo, hi).filter((x) => x != null); return v.length ? r1(sum(v) / v.length) : null; };
        const row = { hour_ending: ending(h * 12 + 11), price: s(d.price), demand: s(d.demand), net_imports: s(d.net_imports), charging: d.charging ? s(d.charging) : null };
        FUELS.forEach((f) => { if (d.output && d.output[f]) row[f] = s(d.output[f]); });
        if (d.rooftop_solar && d.rooftop_solar.mw) { const v = d.rooftop_solar.mw.slice(Math.floor(lo / 6), Math.ceil(hi / 6)).filter((x) => x != null); row.rooftop = v.length ? r1(sum(v) / v.length) : null; }
        hours.push(row);
      }
    } else {
      intervals.push(...dayRows(d, w ? b : live ? covered : n, a));  // every 5-minute interval as the day file holds it (today: those so far)
    }
    const prices = d.price.slice(a, b).filter((v) => v != null), demands = d.demand.slice(a, b).filter((v) => v != null);
    return {
      answer: { region: REGIONS[r], date, ...(w ? { start: w.start, end: ending(b - 1) } : {}), live_so_far: live ? `to ${ending(lastWith(d.price))}, as AEMO first publishes it` : false,
        energy_mwh: { ...fuels, ...(roof != null ? { rooftop: roof } : {}) }, share_of_generation_pct: share,
        price: { average: w && !prices.length ? null : r2(sum(prices) / prices.length), highest: at(d.price, (a, b) => a > b), lowest: at(d.price, (a, b) => a < b) },
        demand: { average: w && !demands.length ? null : r1(sum(demands) / demands.length), highest: at(d.demand, (a, b) => a > b) },
        net_imports_mwh: w && d.net_imports.slice(a, b).every((v) => v == null) ? null : mwh(d.net_imports.slice(a, b)), charging_mwh: charging,
        ...(hourly(args) ? { hourly_averages: hours } : { intervals }), notes },
      definitions: {
        energy_mwh: "energy over the day, MWh: each fuel summed from AEMO's measured output of each unit, read at the start of each 5 minutes (coal, gas, hydro including pumped hydro's generation, wind, solar farms, batteries, other); rooftop solar from AEMO's half-hourly estimate. On a day with gaps in AEMO's records each figure counts the intervals it has: the fuels and charging the 5-minute intervals with unit output, rooftop solar the half-hours with an estimate, net imports every interval (as in /data/summary)",
        share_of_generation_pct: "each fuel's share of the energy generated, rooftop solar included where AEMO's estimate is on hand, %; on a day with gaps, of the intervals with both unit output and rooftop solar (as on the grid page)",
        price: "the 5-minute price from AEMO's pricing run, $/MWh; average is the plain average of the day's intervals; " + TO_THE_CENT,
        demand: "AEMO's scheduled demand (total demand), MW", net_imports_mwh: "net imports over the day, MWh: above zero imported, below zero sent out; AEMO's net interchange with its sign turned round, from its dispatch, not a measurement; from AEMO's physical run during an intervention",
        charging_mwh: "batteries charging and pumped hydro pumping, MWh, below zero", interval_ending: "the time the 5-minute interval ends, NEM time",
        ...(hourly(args) ? { hourly_averages: `average MW in each hour (price in $/MWh). ${OUTPUT_START}` }
          : { intervals: ROW_DEFINITION }),
        ...(w ? { ...PART_DEFS, ...(hourly(args) ? CUT_HOUR : {}), energy_mwh: "energy from start to end only, not the whole day, MWh: each fuel summed from AEMO's measured output of each unit, read at the start of each 5 minutes; rooftop solar from AEMO's half-hourly estimate. Where AEMO's records have a gap each figure counts the intervals it has; null where it has none",
          share_of_generation_pct: "each fuel's share of the energy generated from start to end, rooftop solar included where AEMO's estimate is on hand, %",
          price: `the 5-minute price from AEMO's pricing run, $/MWh: average (plain), highest and lowest from start to end only; ${TO_THE_CENT}`, demand: "AEMO's scheduled demand (total demand), MW: average and highest from start to end only",
          net_imports_mwh: "net imports from start to end, MWh: above zero imported, below zero sent out; from AEMO's dispatch, not a measurement", charging_mwh: "batteries charging and pumped hydro pumping from start to end, MWh, below zero" } : {}),
      },
      page: `${SITE_URL}/#${r}/${date}`,
    };
  });

export const MIX_REGION_DAYS_PER_PAGE = 1;  // region-days of 5-minute rows a page holds (288 rows, about 55 KB)
export const MIX_ROWS_PER_PAGE = 144;       // daily or monthly rows a page holds (about 60 KB)
const MIX_FILES = 25;                       // yearly summary files a page of rows, or a whole period, reads at most
const MIX_FIRST_DAY = "2010-11-01";
const MIX_KEYS = [...FUELS, "rooftop"];

// One day of a yearly summary file (summary/<region>/<year>.json): energy from each fuel (whole MWh, from the day file's
// 5-minute unit output), rooftop solar, charging and pumping (stored above zero; given below zero, as day_on_the_grid
// gives it), net imports and demand. A day with no unit output and no rooftop estimate is left out.
function mixDay(doc, i) {
  const m = doc.mwh || {};
  const mwh = Object.fromEntries(MIX_KEYS.map((k) => [k, m[k] ? m[k][i] : null]));
  if (MIX_KEYS.every((k) => mwh[k] == null)) return null;
  const n = doc.intervals ? doc.intervals[i] : null, out = doc.output_intervals ? doc.output_intervals[i] : null;
  return { date: doc.dates[i], mwh, charging: m.charging && m.charging[i] != null ? -m.charging[i] : null, net: m.net_imports ? m.net_imports[i] : null,
    demand_mwh: doc.demand_mwh ? doc.demand_mwh[i] : null, demand_avg: doc.demand_avg ? doc.demand_avg[i] : null, demand_max: doc.demand_max ? doc.demand_max[i] : null,
    lacking: out == null || (n && out < n) };
}
const sumOrNull = (a) => (a.some((v) => v != null) ? sum(a) : null);
// The daily totals have no rooftop solar for a day whose estimates aren't all out, nor before August 2016: a row's count of
// such days, and the note an answer with any carries, as its shares then leave rooftop solar out.
const ROOF_FROM = "2016-08-01", ROOF_DAYS = 62;   // the first estimate on hand; and how far back the archive can be behind (it comes about 3 weeks after a month ends)
const noRoof = (list) => {
  const days = [...new Set(list.filter((x) => x.mwh.rooftop == null).map((x) => x.date))].sort(), late = days.filter((d) => d >= ROOF_FROM);
  if (!days.length) return {};
  return { days_without_rooftop_solar: days.length, shares_leave_out: late.length ? `rooftop solar${late.length === 1 ? ` on ${late[0]}` : ` for ${late.length} days from ${late[0]} to ${late[late.length - 1]}`}: the other shares read too high` : "rooftop solar before August 2016" };
};
// A yearly file with rooftop solar for any day it lacks, from the day's own file. Only a day with all 48 half hours; the days whose figure is
// AEMO's estimate as first published are in roof_first, for the note.
async function withRoof(env, r, doc, from, to, seen, now = (seen && seen.now) || Date.now()) {
  if (!doc || !doc.dates || !doc.mwh) return doc;
  const since = [from, ROOF_FROM, addDays(nemToday(now), -ROOF_DAYS)].sort().pop(), had = doc.mwh.rooftop || [], quiet = seen && { t: seen.t, gen: seen.gen, ctx: seen.ctx, now, first: seen.first, push() {} };
  const lacking = doc.dates.flatMap((d, i) => (d >= since && d <= to && had[i] == null ? [[d, i]] : []));
  const early = (doc.rooftop_first_published || []).filter((d) => d >= from && d <= to);
  if (!lacking.length) return early.length ? { ...doc, roof_first: early } : doc;
  const roof = doc.dates.map((_, i) => had[i] ?? null), filled = [];
  await Promise.all(lacking.map(async ([d, i]) => {
    const f = await read(env, `day/${r}/${d}.json`, quiet), mw = f && f.rooftop_solar && f.rooftop_solar.mw;
    if (mw && mw.length === 48 && mw.every((v) => v != null)) { roof[i] = Math.round(sum(mw) / 2); filled.push(d); }
  }));
  return { ...doc, mwh: { ...doc.mwh, rooftop: roof }, roof_first: [...early, ...filled] };
}
const roofFirst = (docs) => { const d = [...new Set(docs.flatMap((x) => (x && x.roof_first) || []))].sort(); return d.length ? [`Rooftop solar ${d.length === 1 ? `on ${d[0]}` : `from ${d[0]} to ${d[d.length - 1]}`} is AEMO's estimate as first published, half hour by half hour; its monthly archive replaces it.`] : []; };
const roofNotes = (rows, whole) => {
  const lacking = rows.filter((x) => x.days_without_rooftop_solar), late = [...new Set(lacking.filter((x) => x.period >= "2016-08").map((x) => x.period))], early = lacking.some((x) => x.period < "2016-08");
  const some = late.length || (!early && (whole || []).some((x) => x.days_without_rooftop_solar));
  return [...(some ? [`Rooftop solar isn't in these totals yet for some days${late.length ? ` (in ${late.length > 3 ? `${late[0]} to ${late[late.length - 1]}` : late.join(", ")})` : ""}; days_without_rooftop_solar counts them. The other shares read too high for those days. day_on_the_grid has rooftop solar for each day.`] : []),
    ...(early ? ["AEMO's rooftop solar estimates on hand start in August 2016: before that, shares leave rooftop solar out."] : [])];
};
// Today so far, from the live day file, as day_on_the_grid counts it; and the five regions' files added up, for the NEM's.
function mixSoFar(d, today, regionName, nem) {
  const covered = d && d.output ? Math.max(lastWith(nem ? d.demand : d.price) + 1, 0) : 0;
  if (!covered) return null;
  const m = dayMix(d, { a: 0, b: Infinity, covered, span: covered, first: true, part: false, n: PER_DAY }), dem = d.demand.filter((v) => v != null), net = d.net_imports ? d.net_imports.filter((v) => v != null) : [];
  if (!m.withOutput.length) return null;
  return { region: regionName, date: today, to: ending(covered - 1), energy_mwh: { ...m.fuels, rooftop: m.roof }, rooftop_to: m.roofMw && m.roofHalves.length ? ending(lastWith(m.roofMw), 30) : null,
    share_of_generation_pct: m.share, charging_mwh: chargingOf(d, m), ...(nem ? {} : { net_imports_mwh: net.length ? r1(sum(net) / 12) : null }), demand_mwh: dem.length ? r1(sum(dem) / 12) : null };
}
function addedUp(docs) {
  if (docs.length !== 5 || docs.some((d) => !d || !d.output)) return null;
  const add = (lists, len) => Array.from({ length: len }, (_, i) => (lists.some((l) => l[i] == null) ? null : sum(lists.map((l) => l[i]))));
  const roofs = docs.map((d) => d.rooftop_solar && d.rooftop_solar.mw);
  return { demand: add(docs.map((d) => d.demand), PER_DAY), charging: docs.some((d) => d.charging) ? add(docs.filter((d) => d.charging).map((d) => d.charging), PER_DAY) : null,
    output: Object.fromEntries(FUELS.filter((f) => docs.some((d) => d.output[f])).map((f) => [f, add(docs.filter((d) => d.output[f]).map((d) => d.output[f]), PER_DAY)])),
    rooftop_solar: roofs.every(Boolean) ? { mw: add(roofs, 48) } : null };
}
function rollMix(list, label, regionName, nem) {
  const energy = Object.fromEntries(MIX_KEYS.map((k) => [k, sumOrNull(list.map((x) => x.mwh[k]))]));
  const gen = sum(MIX_KEYS.map((k) => energy[k]));
  const dates = [...new Set(list.map((x) => x.date))];
  const out = { period: label, region: regionName, days: dates.length, energy_mwh: energy,
    share_of_generation_pct: Object.fromEntries(MIX_KEYS.map((k) => [k, gen && energy[k] != null ? r1((100 * energy[k]) / gen) : null])),
    charging_mwh: sumOrNull(list.map((x) => x.charging)), demand_mwh: sumOrNull(list.map((x) => x.demand_mwh)) };
  if (!nem) {
    out.net_imports_mwh = sumOrNull(list.map((x) => x.net));
    const avgs = list.map((x) => x.demand_avg).filter((v) => v != null), maxes = list.map((x) => x.demand_max).filter((v) => v != null);
    out.demand_average_mw = avgs.length ? r1(sum(avgs) / avgs.length) : null;
    out.demand_highest_mw = maxes.length ? Math.max(...maxes) : null;
  }
  const lacking = [...new Set(list.filter((x) => x.lacking).map((x) => x.date))];
  if (lacking.length) out.days_lacking_unit_output = lacking;
  return Object.assign(out, noRoof(list));
}

// What a daily or monthly answer's figures are.
const MIX_DEFS = { days_without_rooftop_solar: "days in the row with no rooftop solar figure in the daily totals: the shares leave it out for those days, so the others read higher than they were",
        shares_leave_out: "what the row's shares don't count: say so with any share quoted from it",
        period: "the day or month the row covers (whole period for the whole answer's total)", region: "the region, or the NEM: the five regions added up",
        days: "days with figures in the row",
        energy_mwh: "energy over the row, MWh: each fuel from AEMO's measured output of each unit, read at the start of each 5 minutes (coal, gas, hydro including pumped hydro's generation, wind farms, solar farms, batteries, other), summed a day at a time to the whole MWh; rooftop solar from AEMO's half-hourly estimate, null where AEMO has none",
        share_of_generation_pct: "each one's share of the row's generation (the fuels and rooftop solar; charging and imports not counted), %",
        charging_mwh: "batteries charging and pumped hydro pumping, MWh, below zero", net_imports_mwh: "energy into the region over its interconnectors, MWh, above zero imported; from AEMO's dispatch, not a measurement",
        demand_mwh: "AEMO's scheduled demand (total demand) added up over the row, MWh", demand_average_mw: "average of the days' average scheduled demand, MW",
        demand_highest_mw: "highest 5-minute scheduled demand in the row, MW",
        days_lacking_unit_output: "days when AEMO's own records lack unit output for some intervals: each fuel counts the intervals it has",
        whole_period: "each region's figures over the whole period asked (the same on every page)", rows: "a row for each day or month and region on this page, by date then region",
        whole_period_note: "why the whole period isn't added up in this answer" };

tool("fuel_mix", "Fuel mix over a period",
  "Output by fuel over any period, for one region, several or all five at once (the default). Full detail by default: a row for every 5-minute "
  + "interval, the same rows as day_on_the_grid (price, demand, net imports, output from coal, gas, hydro, wind farms, solar farms, batteries and "
  + "other, charging and pumping, and AEMO's rooftop solar estimate, which is half-hourly), one region-day a page (the first page in full, how "
  + "many pages there are, and the page to ask for next). detail: daily or monthly gives energy from each fuel and rooftop solar, each one's share of generation, "
  + "charging and pumping, net imports and demand for each day or month and region (and the whole NEM when all five are asked), with each "
  + "region's whole period. Days from November 2010 to the newest complete day, and today so far from the live figures. start and end keep only part of each day, so a page holds more days. For black and brown coal apart, or kinds of gas, use fuel_types; for one day with its own summary, day_on_the_grid.",
  { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
    from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
    to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
    detail: { type: "string", enum: ["5min", "daily", "monthly"], description: "Optional: 5min (the default) for every 5-minute interval, or daily or monthly for a row for each day or month." },
    ...partArgs(),
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  ["from"], async (env, args, seen, now) => {
    const regs = regionList(args.region);
    let from = args.from, to = args.to || args.from;
    if (isMonth(from)) from = `${from}-01`;
    if (isMonth(to)) to = lastOfMonth(to);
    if (!isDay(from) || !isDay(to) || from > to) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
    if (daysBetween(from, to) > 7320) throw new AskError("Ask for at most 20 years at a time.");
    const detail = args.detail || "5min", page = Math.max(1, args.page || 1);
    const today = nemToday(now);
    const st = await read(env, "status.json", seen);
    const newest = newestDay(st);
    const lo = from < MIX_FIRST_DAY ? MIX_FIRST_DAY : from, hi = newest && to > newest ? newest : to;
    const dates = [];
    for (let d = lo; d <= hi && d < today; d = addDays(d, 1)) dates.push(d);
    const wantToday = from <= today && to >= today;
    const names = regs.map((r) => REGIONS[r]), all = regs.length === 5;
    const none = () => new AskError(`No output figures for ${all ? "the NEM's regions" : names.join(", ")} from ${from} to ${to}: days run from 1 November 2010 to the newest complete day (${newest || "see whats_available"}), and today so far from the live figures.`);
    const checkPage = (pages) => { if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`); };
    const common = { regions: names, newest_complete_day: newest, detail };
    const defs = {
      regions: "the regions asked, in the usual order", from: "first day of the whole answer", to: "last day of the whole answer",
      page: "this page, from 1", pages: "how many pages the whole answer takes", next_page: "the page to ask for next, or null on the last page",
      newest_complete_day: "the newest whole day on hand, its figures first or final (days_with_first_figures in data_version names the first ones)",
    };

    if (detail === "5min") {
      // A region-day a page (288 rows, the same rows as day_on_the_grid), by date then region.
      const days = wantToday ? [...dates, today] : dates;
      if (!days.length) throw none();
      const items = days.flatMap((d) => regs.map((r) => [d, r]));
      const w = partOfDay(args);   // part of each day: more region-days a page, a file each
      const per = w ? Math.min(36, Math.floor(PER_DAY / w.n)) : MIX_REGION_DAYS_PER_PAGE, pages = Math.max(1, Math.ceil(items.length / per));
      checkPage(pages);
      const mine = items.slice((page - 1) * per, page * per);
      const files = {};
      await Promise.all(mine.map(async ([d, r]) => { files[`${r}/${d}`] = await read(env, d === today ? `live/day/${r}/${d}.json` : `day/${r}/${d}.json`, seen); }));
      const blocks = [], lacking = [];
      for (const [d, r] of mine) {
        const f = files[`${r}/${d}`];
        const live = d === today, cut = live && f && f.price ? lastWith(f.price) + 1 : PER_DAY;
        if (!f || !f.output || cut <= 0) { if (!live) lacking.push(`${d} ${REGIONS[r]}`); continue; }
        blocks.push({ date: d, region: REGIONS[r], ...(live ? { so_far: ending(cut - 1) } : {}), intervals: w ? dayRows(f, Math.min(cut, w.i1), w.i0) : dayRows(f, cut),
          ...(f.notes && f.notes.length ? { notes: f.notes } : {}) });
      }
      if (!blocks.length && !lacking.length && pages === 1) throw none();
      return {
        answer: { ...common, from: days[0], to: days[days.length - 1], ...(w ? { start: w.start, end: w.end } : {}), page, pages, next_page: page < pages ? page + 1 : null,
          region_days_on_page: mine.length, days: blocks, ...(lacking.length ? { days_without_figures: lacking } : {}) },
        definitions: { ...defs,
          ...(w ? PART_DEFS : {}),
          days: w ? "this page's region-days, by date then region, each with its intervals from start to end" : "this page's region-day (a page holds one: the whole answer runs by date, then region)",
          region_days_on_page: "how many region-days this page covers",
          intervals: ROW_DEFINITION + ". Each fuel's output is AEMO's measured output of each unit added up by fuel (coal, gas, hydro including pumped hydro's generation, wind farms, solar farms, batteries, other). An interval with no reading is null",
          so_far: "today only: the latest 5-minute interval with figures, from the live figures as AEMO first publishes them",
          notes: "AEMO's own gaps on that day", days_without_figures: "region-days on this page with no figures on hand (AEMO's own records lack them)" },
        page: `${SITE_URL}/#${(mine[0] || [null, regs[0]])[1]}/${(mine[0] || [days[0]])[0]}`,
      };
    }

    // Daily or monthly rows from the yearly summary files: a page reads at most MIX_FILES of them.
    const byDay = detail === "daily";
    const lives = wantToday ? await Promise.all(regs.map((r) => read(env, `live/day/${r}/${today}.json`, seen))) : [];
    const todays = [...regs.map((r, k) => (lives[k] ? mixSoFar(lives[k], today, REGIONS[r], false) : null)), wantToday && all ? mixSoFar(addedUp(lives), today, "the NEM", true) : null].filter(Boolean);
    const soFar = todays.length ? { today_so_far: todays } : {};
    const SO_FAR_DEFS = { today_so_far: "today so far for each region, not counted in rows or whole_period: from the live figures as AEMO first publishes them, as day_on_the_grid counts them. Shares are of the time that has a rooftop solar estimate, where there is one", to: "the end of the latest 5-minute interval counted", rooftop_to: "the time rooftop solar is counted to: AEMO's estimate for each half hour is out about 35 minutes after it ends" };
    if (!dates.length) {
      if (!todays.length) throw none();
      checkPage(1);
      return { answer: { ...common, from: today, to: today, page: 1, pages: 1, next_page: null, whole_period: [], rows_by: byDay ? "day" : "month", rows: [], ...soFar },
        definitions: { ...defs, ...MIX_DEFS, ...SO_FAR_DEFS }, page: `${SITE_URL}/#${regs[0]}/${today}` };
    }
    const sets = regs.length + (all ? 1 : 0);
    const keys = byDay ? dates : monthsFrom(dates[0].slice(0, 7), dates[dates.length - 1].slice(0, 7));
    const per = byDay ? Math.max(1, Math.floor(MIX_ROWS_PER_PAGE / sets))
      : Math.max(1, Math.min(Math.floor(MIX_ROWS_PER_PAGE / sets), 12 * (Math.floor(MIX_FILES / regs.length) - 1)));
    const pages = Math.max(1, Math.ceil(keys.length / per));
    checkPage(pages);
    const mine = keys.slice((page - 1) * per, page * per);
    const pageFrom = byDay ? mine[0] : (`${mine[0]}-01` < dates[0] ? dates[0] : `${mine[0]}-01`);
    const pageTo = byDay ? mine[mine.length - 1] : (lastOfMonth(mine[mine.length - 1]) > dates[dates.length - 1] ? dates[dates.length - 1] : lastOfMonth(mine[mine.length - 1]));
    const yearsOf = (a, b) => { const y = []; for (let v = +a.slice(0, 4); v <= +b.slice(0, 4); v++) y.push(v); return y; };
    const wholeYears = yearsOf(dates[0], dates[dates.length - 1]);
    const withWhole = regs.length * wholeYears.length <= MIX_FILES;
    const wanted = new Set(yearsOf(pageFrom, pageTo));
    if (withWhole) wholeYears.forEach((y) => wanted.add(y));
    const docs = {};
    await Promise.all(regs.flatMap((r) => [...wanted].map(async (y) => { docs[`${r}/${y}`] = await withRoof(env, r, await read(env, `summary/${r}/${y}.json`, seen), withWhole ? dates[0] : pageFrom, withWhole ? dates[dates.length - 1] : pageTo, seen, now); })));
    const daysOf = (r, a, b) => {
      const outList = [];
      for (const y of yearsOf(a, b)) {
        const doc = docs[`${r}/${y}`];
        if (!doc || !doc.dates) continue;
        doc.dates.forEach((d, i) => { if (d >= a && d <= b && (!newest || d <= newest)) { const x = mixDay(doc, i); if (x) outList.push(x); } });
      }
      return outList;
    };
    const rows = [], whole = [];
    const pageDays = regs.map((r) => daysOf(r, pageFrom, pageTo));
    const group = (list) => { const g = new Map(); list.forEach((x) => { const k = byDay ? x.date : x.date.slice(0, 7); if (!g.has(k)) g.set(k, []); g.get(k).push(x); }); return g; };
    regs.forEach((r, k) => group(pageDays[k]).forEach((list, g) => rows.push(rollMix(list, g, REGIONS[r], false))));
    if (all) group(pageDays.flat()).forEach((list, g) => rows.push(rollMix(list, g, "the NEM", true)));
    if (withWhole) {
      const wholeDays = regs.map((r) => daysOf(r, dates[0], dates[dates.length - 1]));
      regs.forEach((r, k) => { if (wholeDays[k].length) whole.push(rollMix(wholeDays[k], "whole period", REGIONS[r], false)); });
      if (all && wholeDays.flat().length) whole.push(rollMix(wholeDays.flat(), "whole period", "the NEM", true));
    }
    if (!rows.length && !whole.length && !todays.length && pages === 1) throw none();  // a later or earlier page may hold the figures
    const order = Object.fromEntries([...names, "the NEM"].map((n, i) => [n, i]));
    rows.sort((a, b) => (a.period < b.period ? -1 : a.period > b.period ? 1 : order[a.region] - order[b.region]));
    return {
      answer: { ...common, from: dates[0], to: dates[dates.length - 1], page, pages, next_page: page < pages ? page + 1 : null,
        ...(withWhole ? { whole_period: whole } : { whole_period: null, whole_period_note: `The whole period isn't added up for ${regs.length} regions over ${wholeYears.length} years in one answer: add up the rows, or ask fewer regions or years.` }),
        rows_by: byDay ? "day" : "month", rows, ...soFar, ...((n) => (n.length ? { notes: n } : {}))([...roofFirst(Object.values(docs)), ...roofNotes(rows, whole)]) },
      definitions: { ...defs, ...MIX_DEFS, ...(todays.length ? SO_FAR_DEFS : {}) },
      page: `${SITE_URL}/#${regs[0]}/${dates[dates.length - 1]}`,
    };
  });

// A period's days, from the first the figures start on to the newest complete one, and its bounds.
async function periodDays(env, args, seen, first) {
  let from = args.from, to = args.to || args.from;
  if (isMonth(from)) from = `${from}-01`;
  if (isMonth(to)) to = lastOfMonth(to);
  if (!isDay(from) || !isDay(to) || from > to) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
  if (daysBetween(from, to) > 7320) throw new AskError("Ask for at most 20 years at a time.");
  const st = await read(env, "status.json", seen);
  const newest = st && st.latest_day, dates = [];
  for (let d = from < first ? first : from, hi = newest && to > newest ? newest : to; d <= hi; d = addDays(d, 1)) dates.push(d);
  return { from, to, newest, dates };
}
const checkPage = (page, pages) => { if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`); };
const PAGE_DEFS = {
  regions: "the regions asked, in the usual order", from: "first day of the whole answer", to: "last day of the whole answer",
  page: "this page, from 1", pages: "how many pages the whole answer takes", next_page: "the page to ask for next, or null on the last page",
};
export const YEAR_FILES = 25;  // yearly files a page of rows, or a whole period, reads at most

// Daily or monthly rows, and each region's whole period, from yearly files: file(region, year) is a file's key, dayOf(doc, i)
// one day of it (with its date) or null, and roll(list, label, regionName, wholeNem) a row from a list of days.
async function yearlyRows(env, seen, { regs, dates, byDay, page, rowsPerPage, file, dayOf, roll, fill }) {
  const all = regs.length === 5, sets = regs.length + (all ? 1 : 0);
  const keys = byDay ? dates : monthsFrom(dates[0].slice(0, 7), dates[dates.length - 1].slice(0, 7));
  const per = byDay ? Math.max(1, Math.floor(rowsPerPage / sets))
    : Math.max(1, Math.min(Math.floor(rowsPerPage / sets), 12 * (Math.floor(YEAR_FILES / regs.length) - 1)));
  const pages = Math.max(1, Math.ceil(keys.length / per));
  checkPage(page, pages);
  const mine = keys.slice((page - 1) * per, page * per), end = dates[dates.length - 1], lastKey = mine[mine.length - 1];
  const a = byDay ? mine[0] : (`${mine[0]}-01` < dates[0] ? dates[0] : `${mine[0]}-01`);
  const b = byDay ? lastKey : (lastOfMonth(lastKey) > end ? end : lastOfMonth(lastKey));
  const years = (x, y) => { const o = []; for (let v = +x.slice(0, 4); v <= +y.slice(0, 4); v++) o.push(v); return o; };
  const withWhole = regs.length * years(dates[0], end).length <= YEAR_FILES;
  const wanted = new Set([...years(a, b), ...(withWhole ? years(dates[0], end) : [])]);
  const docs = {};
  await Promise.all(regs.flatMap((r) => [...wanted].map(async (y) => { const doc = await read(env, file(r, y), seen); docs[`${r}/${y}`] = fill ? await fill(r, doc, withWhole ? dates[0] : a, withWhole ? end : b) : doc; })));
  const daysOf = (r, x, y) => years(x, y).flatMap((v) => {
    const doc = docs[`${r}/${v}`];
    return doc && doc.dates ? doc.dates.flatMap((d, i) => { const one = d >= x && d <= y ? dayOf(doc, i) : null; return one ? [one] : []; }) : [];
  });
  const group = (list) => { const g = new Map(); list.forEach((x) => { const k = byDay ? x.date : x.date.slice(0, 7); if (!g.has(k)) g.set(k, []); g.get(k).push(x); }); return g; };
  const rows = [], whole = [], pageDays = regs.map((r) => daysOf(r, a, b));
  regs.forEach((r, k) => group(pageDays[k]).forEach((list, g) => rows.push(roll(list, g, REGIONS[r], false))));
  if (all) group(pageDays.flat()).forEach((list, g) => rows.push(roll(list, g, "the NEM", true)));
  if (withWhole) {
    const w = regs.map((r) => daysOf(r, dates[0], end));
    regs.forEach((r, k) => { if (w[k].length) whole.push(roll(w[k], "whole period", REGIONS[r], false)); });
    if (all && w.flat().length) whole.push(roll(w.flat(), "whole period", "the NEM", true));
  }
  const order = Object.fromEntries([...regs.map((r) => REGIONS[r]), "the NEM"].map((n, i) => [n, i]));
  rows.sort((x, y) => (x.period < y.period ? -1 : x.period > y.period ? 1 : order[x.region] - order[y.region]));
  return { rows, pages, docs: Object.values(docs), whole: withWhole ? whole : null,
    note: withWhole ? null : `The whole period isn't added up for ${regs.length} regions over ${years(dates[0], end).length} years in one answer: add up the rows, or ask fewer regions or years.` };
}

export const REVENUE_REGION_DAYS_PER_PAGE = 1;  // region-days of 5-minute rows a page holds (about 50 KB)
export const REVENUE_ROWS_PER_PAGE = 100;       // daily or monthly rows a page holds
const FIVE_MINUTE_SETTLEMENT = "2021-10-01";
const REVENUE_METHOD = "an estimate of what each fuel earned from the energy market: its output over each 5-minute interval (the average of AEMO's readings "
  + "of each unit at its start and its end, added up by fuel; the reading at its start alone where the next one is missing) times the region's price for it. The price is the 5-minute price from 1 October 2021, and before that the average of the "
  + "half-hour's six 5-minute prices, which is what the market settled at. It is before contracts (which decide what many companies actually "
  + "receive), loss factors, fees and frequency-service payments, and it counts all a station generates, though the part it uses itself "
  + "(about 5 to 10% at a coal station) isn't sold. Rooftop solar isn't paid through this market, so it isn't counted";
const REVENUE_ESTIMATE = "These are estimates: average output over each 5 minutes times price. They leave out contracts, loss factors, fees and frequency-service payments, and include the power stations use themselves, which isn't sold.";
// The price each interval's energy settled at (scripts/display/summary.py, settled).
function settledPrices(price, day) {
  if (day >= FIVE_MINUTE_SETTLEMENT) return price;
  return price.map((_, i) => { const six = price.slice(i - (i % 6), i - (i % 6) + 6); return six.length === 6 && six.every((v) => v != null) ? sum(six) / 6 : null; });
}
// Average output over each interval from readings at each interval's start (scripts/display/summary.py, over_interval).
const overInterval = (starts, after) => starts.map((a, i) => { const b = i + 1 < starts.length ? starts[i + 1] : after; return a == null || b == null ? a : (a + b) / 2; });
function revenueDay(doc, i) {
  return { date: doc.dates[i], rev: Object.fromEntries(FUELS.map((f) => [f, doc.revenue[f][i]])), mwh: Object.fromEntries(FUELS.map((f) => [f, doc.energy_mwh[f][i]])),
    paid: doc.charging_paid[i], took: doc.charging_mwh[i], short: doc.intervals[i] < PER_DAY };
}
function rollRevenue(list, label, regionName) {
  const add = (pick) => Object.fromEntries(FUELS.map((f) => [f, sum(list.map((x) => x[pick][f]))]));
  const rev = add("rev"), mwh = add("mwh"), total = sum(Object.values(rev)), energy = sum(Object.values(mwh));
  const paid = sum(list.map((x) => x.paid)), took = sum(list.map((x) => x.took)), short = [...new Set(list.filter((x) => x.short).map((x) => x.date))];
  return { period: label, region: regionName, days: new Set(list.map((x) => x.date)).size, revenue: { ...rev, total },
    share_of_revenue_pct: Object.fromEntries(FUELS.map((f) => [f, total > 0 ? r1((100 * rev[f]) / total) : null])),
    energy_mwh: { ...Object.fromEntries(FUELS.map((f) => [f, Math.round(mwh[f])])), total: Math.round(energy) },
    average_price_received: { ...Object.fromEntries(FUELS.map((f) => [f, mwh[f] >= 1 ? r2(rev[f] / mwh[f]) : null])), all: energy >= 1 ? r2(total / energy) : null },
    charging: { paid, mwh: Math.round(took), average_price_paid: took >= 1 ? r2(paid / took) : null }, ...(short.length ? { days_lacking_unit_output: short } : {}) };
}

tool("fuel_revenue", "Estimated market revenue by fuel",
  "Estimated energy market revenue by fuel in one region, several or all five (the default), over any period from November 2010: coal, gas, hydro, wind farms, "
  + "solar farms, batteries and other, and what batteries charging and pumped hydro pumping paid. Full detail by default: a row for every 5-minute "
  + "interval with the price and each fuel's dollars, one region-day a page (the first page in full, how many pages there are, and the page to ask "
  + "for next). detail: daily or monthly gives each fuel's revenue, its share, its energy and the average price it received for each day or month "
  + "and region (and the whole NEM when all five are asked), with each region's whole period. Before contracts, loss factors, fees, frequency "
  + "services and what stations use themselves. For one unit's or company's revenue, use unit_history or rank_units.",
  { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
    from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
    to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
    detail: { type: "string", enum: ["5min", "daily", "monthly"], description: "Optional: 5min (the default) for every 5-minute interval, or daily or monthly for a row for each day or month." },
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  ["from"], async (env, args, seen) => {
    const regs = regionList(args.region), names = regs.map((r) => REGIONS[r]), page = args.page || 1, detail = args.detail || "5min";
    const { from, to, newest, dates } = await periodDays(env, args, seen, MIX_FIRST_DAY);
    const none = () => new AskError(`No revenue figures for ${regs.length === 5 ? "the NEM's regions" : names.join(", ")} from ${from} to ${to}: days run from 1 November 2010 to the newest complete day (${newest || "see whats_available"}).`);
    if (!dates.length) throw none();
    const common = { estimate: REVENUE_ESTIMATE, regions: names, from: dates[0], to: dates[dates.length - 1], detail };
    const defs = { ...PAGE_DEFS, estimate: "what kind of figure these are", method: REVENUE_METHOD };
    const link = `${SITE_URL}/#${regs[0]}/${dates[dates.length - 1]}`;

    if (detail === "5min") {
      const items = dates.flatMap((d) => regs.map((r) => [d, r])), pages = Math.ceil(items.length / REVENUE_REGION_DAYS_PER_PAGE);
      checkPage(page, pages);
      const mine = items.slice((page - 1) * REVENUE_REGION_DAYS_PER_PAGE, page * REVENUE_REGION_DAYS_PER_PAGE), days = [], lacking = [];
      for (const [d, r] of mine) {
        const f = await read(env, `day/${r}/${d}.json`, seen);
        if (!f || !f.output || !f.price) { lacking.push(`${d} ${REGIONS[r]}`); continue; }
        const then = (await read(env, `day/${r}/${addDays(d, 1)}.json`, seen)) || {}, first = (v) => (v && v.length ? v[0] : null);
        const out = Object.fromEntries(FUELS.map((k) => [k, f.output[k] ? overInterval(f.output[k], first(then.output && then.output[k])) : null]));
        const took = f.charging ? overInterval(f.charging, first(then.charging)) : null;
        const price = settledPrices(f.price, d), earn = (mw, i) => (mw == null || price[i] == null ? null : Math.round((mw * price[i]) / 12));
        days.push({ date: d, region: REGIONS[r], intervals: price.map((p, i) => ({ interval_ending: ending(i), price: r2(p),
          ...Object.fromEntries(FUELS.map((k) => [k, earn(out[k] ? out[k][i] : null, i)])),
          charging_paid: took && took[i] != null ? earn(-took[i], i) : null })) });
      }
      return {
        answer: { ...common, page, pages, next_page: page < pages ? page + 1 : null, days, ...(lacking.length ? { days_without_figures: lacking } : {}) },
        definitions: { ...defs, days: "this page's region-day (a page holds one: the whole answer runs by date, then region)",
          intervals: "every 5-minute interval, a row each: price, $/MWh, as the energy settled; each fuel's revenue in the 5 minutes, $ (below zero when the price is below $0); charging_paid, what batteries charging and pumped hydro pumping paid in the 5 minutes, $ (below zero when they were paid to take power); null where AEMO's records have no output",
          days_without_figures: "region-days on this page with no figures on hand" },
        page: link,
      };
    }
    const y = await yearlyRows(env, seen, { regs, dates, byDay: detail === "daily", page, rowsPerPage: REVENUE_ROWS_PER_PAGE,
      file: (r, v) => `summary/revenue/${r}/${v}.json`, dayOf: revenueDay, roll: rollRevenue });
    if (!y.rows.length && y.pages === 1) throw none();
    return {
      answer: { ...common, page, pages: y.pages, next_page: page < y.pages ? page + 1 : null, whole_period: y.whole, ...(y.note ? { whole_period_note: y.note } : {}),
        rows_by: detail === "daily" ? "day" : "month", rows: y.rows },
      definitions: { ...defs, period: "the day or month the row covers (whole period for the whole answer's total)", region: "the region, or the NEM: the five regions added up",
        days: "days with figures in the row", revenue: "$ over the row, by fuel, and their total", share_of_revenue_pct: "each fuel's share of the total, %",
        energy_mwh: "the energy that revenue was for, MWh, from the same average of readings (day_on_the_grid and fuel_mix add up the readings at each interval's start, so theirs can differ slightly)", average_price_received: "revenue over energy, $/MWh; null for a fuel with less than 1 MWh",
        charging: "batteries charging and pumped hydro pumping: what they paid ($), the energy they took (MWh) and the average price ($/MWh)",
        days_lacking_unit_output: "days when AEMO's own records lack output for some intervals: the row counts the intervals it has",
        whole_period: "each region's figures over the whole period asked (the same on every page)", rows: "a row for each day or month and region on this page, by date then region",
        whole_period_note: "why the whole period isn't added up in this answer" },
      page: link,
    };
  });

export const EMISSION_REGION_DAYS_PER_PAGE = 2;  // region-days of 5-minute rows a page holds (about 60 KB)
export const EMISSION_ROWS_PER_PAGE = 240;       // daily or monthly rows a page holds
const EMISSION_FIRST_DAY = "2010-12-01";
const EMISSION_FUELS = ["coal", "gas", "other"];
const EMISSION_ESTIMATE = "These are estimates, not measurements: each power station's output times AEMO's registered emission factor for it.";
const EMISSION_METHOD = "an estimate, not a measurement: each unit's output as AEMO measured it at the start of each 5 minutes, less the share a coal, gas or other fuelled station uses itself "
  + "(AEMO's 2018 planning figures; the average for its fuel where they have none), times the unit's emission factor in AEMO's registration "
  + "tables (tonnes of CO2-e per MWh sent out). Only power stations are counted: not rooftop solar, batteries, mining or gas supply, or the "
  + "emissions behind power brought in from other regions";
function emissionDay(doc, i) {
  const t = { coal: doc.coal_t[i], gas: doc.gas_t[i], other: doc.other_t[i] };
  return t.coal == null ? null : { date: doc.dates[i], t, mwh: doc.sent_out_mwh[i], short: doc.intervals[i] < PER_DAY };
}
function rollEmissions(list, label, regionName) {
  const t = Object.fromEntries(EMISSION_FUELS.map((f) => [f, sum(list.map((x) => x.t[f]))]));
  const total = sum(Object.values(t)), mwh = sum(list.map((x) => x.mwh));
  const short = [...new Set(list.filter((x) => x.short).map((x) => x.date))];
  return { period: label, region: regionName, days: new Set(list.map((x) => x.date)).size, tonnes: { ...t, total },
    sent_out_mwh: mwh, intensity: mwh ? r3(total / mwh) : null, ...(short.length ? { days_lacking_unit_output: short } : {}) };
}

tool("emissions", "Estimated emissions",
  "Estimated emissions from the power stations in one region, several or all five (the default), over any period from December 2010. Full detail by "
  + "default: a row for every 5-minute interval with tonnes of CO2-e an hour from coal, gas and other fuels, their total, the MW sent out and the "
  + "emissions intensity (tonnes per MWh), two region-days a page (the first page in full, how many pages there are, and the page to ask for next). "
  + "detail: daily or monthly gives tonnes by fuel, the energy sent out and the intensity for each day or month and region (and the whole NEM when "
  + "all five are asked), with each region's whole period. It is an estimate from AEMO's measured output and its registered emission factors. It counts power where it is made: for the power a state used, imports counted, use emissions_of_power_used.",
  { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
    from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
    to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
    detail: { type: "string", enum: ["5min", "daily", "monthly"], description: "Optional: 5min (the default) for every 5-minute interval, or daily or monthly for a row for each day or month." },
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  ["from"], async (env, args, seen) => {
    const regs = regionList(args.region), names = regs.map((r) => REGIONS[r]), page = args.page || 1, detail = args.detail || "5min";
    const { from, to, newest, dates } = await periodDays(env, args, seen, EMISSION_FIRST_DAY);
    const none = () => new AskError(`No emissions figures for ${regs.length === 5 ? "the NEM's regions" : names.join(", ")} from ${from} to ${to}: days run from 1 December 2010 to the newest complete day (${newest || "see whats_available"}).`);
    if (!dates.length) throw none();
    const common = { estimate: EMISSION_ESTIMATE, regions: names, from: dates[0], to: dates[dates.length - 1], detail };
    const defs = { ...PAGE_DEFS, estimate: "what kind of figure these are", method: EMISSION_METHOD,
      intensity: "tonnes of CO2-e for each MWh the region's power stations sent out (total over energy sent out). It runs a little above AEMO's own published index: about 2% for the NEM and 7% in South Australia in 2026, because AEMO counts more energy sent out" };
    const link = `${SITE_URL}/#${regs[0]}/${dates[dates.length - 1]}`;

    if (detail === "5min") {
      const items = dates.flatMap((d) => regs.map((r) => [d, r]));
      const pages = Math.ceil(items.length / EMISSION_REGION_DAYS_PER_PAGE);
      checkPage(page, pages);
      const mine = items.slice((page - 1) * EMISSION_REGION_DAYS_PER_PAGE, page * EMISSION_REGION_DAYS_PER_PAGE);
      const files = {};
      await Promise.all([...new Set(mine.map(([d, r]) => `${r}/${d.slice(0, 7)}`))].map(async (k) => { files[k] = await read(env, `emissions/${k}.json`, seen); }));
      const days = [], lacking = [];
      for (const [d, r] of mine) {
        const f = files[`${r}/${d.slice(0, 7)}`], at = (+d.slice(8) - 1) * PER_DAY, intervals = [];
        if (f) for (let i = 0; i < PER_DAY; i++) {
          const t = EMISSION_FUELS.map((k) => f[k][at + i]), mw = f.sent_out_mw[at + i];
          const total = t.some((v) => v == null) ? null : r1(sum(t));
          intervals.push({ interval_ending: ending(i), coal: t[0] ?? null, gas: t[1] ?? null, other: t[2] ?? null, total, sent_out_mw: mw ?? null, intensity: total != null && mw ? r3(total / mw) : null });
        }
        if (!intervals.some((x) => x.total != null)) lacking.push(`${d} ${REGIONS[r]}`);
        else days.push({ date: d, region: REGIONS[r], factors_from: f.factors_from, intervals });
      }
      return {
        answer: { ...common, page, pages, next_page: page < pages ? page + 1 : null, days, ...(lacking.length ? { days_without_figures: lacking } : {}) },
        definitions: { ...defs, days: "this page's region-days (a page holds two: the whole answer runs by date, then region)",
          intervals: "every 5-minute interval, a row each: coal, gas, other and total in tonnes of CO2-e an hour (over 12 for the tonnes in the 5 minutes), from the output read at the start of the interval; sent_out_mw, the power stations' output less what they use themselves, MW (batteries and rooftop solar left out); intensity; null where AEMO's records have no output",
          factors_from: "the month of AEMO's registration tables the emission factors came from",
          days_without_figures: "region-days on this page with no emissions figures on hand" },
        page: link,
      };
    }
    const y = await yearlyRows(env, seen, { regs, dates, byDay: detail === "daily", page, rowsPerPage: EMISSION_ROWS_PER_PAGE,
      file: (r, v) => `summary/emissions/${r}/${v}.json`, dayOf: emissionDay, roll: rollEmissions });
    if (!y.rows.length && y.pages === 1) throw none();
    return {
      answer: { ...common, page, pages: y.pages, next_page: page < y.pages ? page + 1 : null, whole_period: y.whole, ...(y.note ? { whole_period_note: y.note } : {}),
        rows_by: detail === "daily" ? "day" : "month", rows: y.rows },
      definitions: { ...defs, period: "the day or month the row covers (whole period for the whole answer's total)", region: "the region, or the NEM: the five regions added up",
        days: "days with figures in the row", tonnes: "tonnes of CO2-e over the row, by fuel, and their total",
        sent_out_mwh: "the power stations' output less what they use themselves, MWh (batteries and rooftop solar left out)",
        days_lacking_unit_output: "days when AEMO's own records lack output for some intervals: the row counts the intervals it has",
        whole_period: "each region's figures over the whole period asked (the same on every page)", rows: "a row for each day or month and region on this page, by date then region",
        whole_period_note: "why the whole period isn't added up in this answer" },
      page: link,
    };
  });

// An interconnector-day's 5-minute rows, the one shape power_flows and interconnector_flows give: the flow, its two limits
// and the price at each end. `upto`: today's intervals so far.
function flowRows(d, upto) {
  const v = (a, i) => (a && a[i] != null ? a[i] : null);
  const rows = [];
  for (let i = 0; i < upto; i++) rows.push({ interval_ending: ending(i), flow: v(d.flow, i), export_limit: v(d.export_limit, i), import_limit: v(d.import_limit, i), price_from: v(d.price_from, i), price_to: v(d.price_to, i) });
  return rows;
}
const FLOW_ROW_DEFINITION = "every 5-minute interval, a row each, by the time it ends (NEM time): the flow and its two limits in MW and the price at each end in $/MWh (rounded to the cent, so 0 can be a small amount above or below $0); null where AEMO's records have no figure";

tool("power_flows", "Power flows between regions",
  "One interconnector's day: how long power flowed each way and how much, the largest flows, time at one of its limits, and every "
  + "5-minute interval of the flow, its two limits and the price at each end (or hourly averages if asked). From July 2009; today from the live figures. For several days or interconnectors, use interconnector_flows.",
  { link: { type: "string", description: "An interconnector as whats_available lists it (for example v-sa, vic1-nsw1, nsw1-qld1, t-v-mnsp1), or its common name (Basslink, Heywood, QNI, Terranora or Directlink, Murraylink, VNI, EnergyConnect)." },
    date: { type: "string", description: "The day, YYYY-MM-DD. Defaults to the interconnector's newest whole day." },
    detail: DETAIL_ARG },
  ["link"], async (env, args, seen, now) => {
    const ix = await read(env, "index.json", seen);  // kept in memory: no wait in most cases
    const links = (ix && ix.links) || {};
    const want = String(args.link || "").trim().toLowerCase();
    const key = linkNamed(links, want);
    if (!key) throw new AskError(`Unknown interconnector "${args.link}". Use one of: ${linkChoices(links)}.`);
    let date = args.date;
    if (!date) date = links[key].last;
    if (!isDay(date)) throw new AskError("Give the date as YYYY-MM-DD.");
    const live = date === nemToday(now);
    const d = await read(env, live ? `live/link/${key}/${date}.json` : `link/${key}/${date}.json`, seen);
    if (!d) throw new AskError(`No figures for ${key} on ${date} (on hand: ${links[key].first} to ${links[key].last}).`);
    const from = REGIONS[RID[d.from]] || d.from, to = REGIONS[RID[d.to]] || d.to;
    const f = d.flow, n = f.length;
    const fwd = f.filter((v) => v != null && v > 0), back = f.filter((v) => v != null && v < 0), still = f.filter((v) => v === 0);
    // At a limit: the flow within 1 MW of a limit or past it, as on the power-flows page. A limit on the far side of
    // zero (the most towards the second region below zero, say) means AEMO's dispatch required power to flow the other
    // way: those intervals are counted as held by a limit, towards the way the power was made to flow.
    const lim = { at: { to: 0, from: 0 }, held: { to: 0, from: 0 } };
    f.forEach((v, i) => {
      if (v == null || v === 0 || !d.export_limit) return;  // no flow at all counts once, as no flow
      const e = d.export_limit[i], m = d.import_limit[i];
      if (e != null && v >= e - 1) { if (e >= 0) lim.at.to += 1; else lim.held.from += 1; }
      else if (m != null && v <= m + 1) { if (m <= 0) lim.at.from += 1; else lim.held.to += 1; }
    });
    const hrs = (k) => r2(k / 12);
    const hours = [], intervals = [];
    const upto = live ? lastWith(f) + 1 : n;
    if (hourly(args)) {
      for (let h = 0; h < Math.ceil(upto / 12); h++) {  // today: only the hours that have begun
        const s = (a) => { if (!a) return null; const v = a.slice(h * 12, h * 12 + 12).filter((x) => x != null); return v.length ? r1(sum(v) / v.length) : null; };
        hours.push({ hour_ending: ending(h * 12 + 11), flow: s(f), export_limit: s(d.export_limit), import_limit: s(d.import_limit), price_from: s(d.price_from), price_to: s(d.price_to) });
      }
    } else {
      intervals.push(...flowRows(d, upto));
    }
    return {
      answer: { interconnector: key, from, to, direction: directionOf(d.from, d.to), date, live_so_far: live ? `to ${ending(lastWith(f))}, as AEMO first publishes it` : false,
        [`hours_${d.from}_to_${d.to}`]: hrs(fwd.length), [`hours_${d.to}_to_${d.from}`]: hrs(back.length), hours_no_flow: hrs(still.length),
        [`mwh_${d.from}_to_${d.to}`]: r1(sum(fwd) / 12), [`mwh_${d.to}_to_${d.from}`]: r1(-sum(back) / 12),
        largest_flow_mw: { [`${d.from}_to_${d.to}`]: fwd.length ? Math.max(...fwd) : 0, [`${d.to}_to_${d.from}`]: back.length ? -Math.min(...back) : 0 },
        hours_at_a_limit: d.export_limit ? { [`towards_${d.to}`]: hrs(lim.at.to), [`towards_${d.from}`]: hrs(lim.at.from) } : null,
        hours_held_by_a_limit: d.export_limit ? { [`towards_${d.to}`]: hrs(lim.held.to), [`towards_${d.from}`]: hrs(lim.held.from) } : null,
        ...(hourly(args) ? { hourly_averages: hours } : { intervals }), notes: d.notes || [] },
      definitions: {
        flow: `AEMO's dispatch target for the interconnector, MW: above zero from ${from} to ${to}, below zero the other way; from AEMO's physical run during an intervention`,
        direction: "which way the link's figures run: above zero from its first region to its second, as AEMO counts it",
        export_limit: `the most AEMO's dispatch would let flow from ${from} to ${to}, MW`, import_limit: `the most the other way, MW, as a number below zero. Both limits are as AEMO's records give them: in a few 5-minute intervals since 2009, one is far more than the link could carry`,
        hours_at_a_limit: "hours when power flowed that way at the most AEMO's dispatch allowed that way: the flow within 1 MW of that limit, or past it",
        hours_held_by_a_limit: "hours when a limit was on the far side of zero, so AEMO's dispatch required power to flow that way, and the flow sat at it (within 1 MW, or past it); with hours_at_a_limit, every hour the link was at one of its limits",
        hours_no_flow: "hours with a flow of exactly zero, counted only here (not as at a limit); with the hours each way, the whole day", price_from: `price in ${from}, $/MWh`, price_to: `price in ${to}, $/MWh`,
        ...(hourly(args) ? { hourly_averages: "average in each hour" } : { intervals: FLOW_ROW_DEFINITION }),
      },
      page: `${SITE_URL}/links#${key}/${date}`,
    };
  });

// The names people use for the interconnectors, beside AEMO's codes.
const LINK_NAMES = { basslink: "t-v-mnsp1", heywood: "v-sa", qni: "nsw1-qld1", terranora: "n-q-mnsp1", directlink: "n-q-mnsp1",
  murraylink: "v-s-mnsp1", vni: "vic1-nsw1", energyconnect: "nsw1-sa1", "project energyconnect": "nsw1-sa1" };
export const LINK_LABELS = { "t-v-mnsp1": "Basslink", "v-sa": "Heywood", "nsw1-qld1": "QNI", "n-q-mnsp1": "Terranora (Directlink)", "v-s-mnsp1": "Murraylink",
  "vic1-nsw1": "VNI", "nsw1-sa1": "EnergyConnect" };
const linkNamed = (links, w) => {
  const want = String(w || "").trim().toLowerCase().replace(/\s+interconnector$/, "");
  return Object.keys(links).find((k) => k === want || String(links[k].id || "").toLowerCase() === want || LINK_NAMES[want] === k);
};
const linkChoices = (links) => Object.keys(links).sort().map((k) => (LINK_LABELS[k] ? `${k} (${LINK_LABELS[k]})` : k)).join(", ");
export const FLOW_LINK_DAYS_PER_PAGE = 2;  // interconnector-days of 5-minute rows a page holds (288 rows each, about 38 KB)
export const FLOW_ROWS_PER_PAGE = 144;     // daily or monthly rows a page holds
const FLOW_FILES = 25;                     // yearly interconnector files a page of rows, or a whole period, reads at most
const FLOW_COLS = ["intervals", "to_intervals", "from_intervals", "still_intervals", "mwh_to", "mwh_from", "max_to", "max_from",
  "at_limit_to", "at_limit_from", "held_to", "held_from"];
function linkList(links, v) {
  const keys = Object.keys(links).sort();
  const s = v == null ? "" : String(v).trim();
  if (!s || s.toLowerCase() === "all") return keys;
  const asked = s.split(/\s*[,;&]\s*|\s+and\s+/i).filter(Boolean).map((w) => {
    const k = linkNamed(links, w);
    if (!k) throw new AskError(`Unknown interconnector "${w}". Use one of: ${linkChoices(links)}, or all.`);
    return k;
  });
  return keys.filter((k) => asked.includes(k));
}
// Which way a link's figures run, said in every answer: above zero is from its first region to its second.
const directionOf = (a, b) => `flow above zero is ${REGIONS[RID[a]] || a} (${a}) to ${REGIONS[RID[b]] || b} (${b}); below zero the other way`;
// The definitions of the names that carry a link's two regions, for each link in an answer.
function flowNameDefs(pairs) {
  const out = {};
  for (const [a, b] of pairs) {
    for (const [x, y] of [[a, b], [b, a]]) {
      out[`hours_${x}_to_${y}`] = `hours with power flowing from ${x} to ${y}`;
      out[`mwh_${x}_to_${y}`] = `energy that flowed from ${x} to ${y}, MWh`;
      out[`${x}_to_${y}`] = `from ${x} to ${y}`;
      out[`towards_${y}`] = `power flowing towards ${y}`;
    }
  }
  return out;
}
function rollFlows(list, label, key, link) {
  const s = (c) => sumOrNull(list.map((x) => x[c]));
  const hrs = (c) => { const v = s(c); return v == null ? null : r2(v / 12); };
  const mx = (c) => { const v = list.map((x) => x[c]).filter((x) => x != null); return v.length ? Math.max(...v) : null; };
  const a = link.from, b = link.to;
  const pair = (x, y) => (x == null && y == null ? null : { [`towards_${b}`]: x, [`towards_${a}`]: y });
  return { period: label, interconnector: key, ...(LINK_LABELS[key] ? { name: LINK_LABELS[key] } : {}), from: REGIONS[RID[a]] || a, to: REGIONS[RID[b]] || b,
    direction: directionOf(a, b), days: list.length,
    [`hours_${a}_to_${b}`]: hrs("to_intervals"), [`hours_${b}_to_${a}`]: hrs("from_intervals"), hours_no_flow: hrs("still_intervals"),
    [`mwh_${a}_to_${b}`]: s("mwh_to") == null ? null : r1(s("mwh_to")), [`mwh_${b}_to_${a}`]: s("mwh_from") == null ? null : r1(s("mwh_from")),
    largest_flow_mw: { [`${a}_to_${b}`]: mx("max_to"), [`${b}_to_${a}`]: mx("max_from") },
    hours_at_a_limit: pair(hrs("at_limit_to"), hrs("at_limit_from")), hours_held_by_a_limit: pair(hrs("held_to"), hrs("held_from")) };
}

tool("interconnector_flows", "Interconnector flows over a period",
  "Power flows between regions over any period, for one interconnector, several or all of them at once (the default). Full detail by "
  + "default: a row for every 5-minute interval (the same rows as power_flows: the flow, its two limits and the price at each end), two "
  + "interconnector-days a page (about 76 KB of answer, which a response carries twice, as structured content and as its text copy), the "
  + "first page in full, how many pages there are, and the page to ask for next. detail: daily or monthly gives, for each day or "
  + "month and interconnector, the hours and energy each way, the largest flow each way, the hours with no flow, and the hours at a limit "
  + "or held by one each way, with each interconnector's whole period. From July 2009 to the newest whole day; "
  + "today so far from the live figures at 5-minute detail. power_flows gives one day with its own summary.",
  { link: { type: "string", description: "Optional: an interconnector as whats_available lists it (for example v-sa, vic1-nsw1, nsw1-qld1, t-v-mnsp1) or by its common name (Basslink, Heywood, QNI, Terranora or Directlink, Murraylink, VNI, EnergyConnect), several separated by commas, or all. Defaults to all." },
    from: { type: "string", description: "First day (YYYY-MM-DD) or month (YYYY-MM)." },
    to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
    detail: { type: "string", enum: ["5min", "daily", "monthly"], description: "Optional: 5min (the default) for every 5-minute interval, or daily or monthly for a row for each day or month." },
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  ["from"], async (env, args, seen, now) => {
    const ix = await read(env, "index.json", seen);  // kept in memory: no wait in most cases
    const links = (ix && ix.links) || {};
    const keys = linkList(links, args.link);
    let from = args.from, to = args.to || args.from;
    if (isMonth(from)) from = `${from}-01`;
    if (isMonth(to)) to = lastOfMonth(to);
    if (!isDay(from) || !isDay(to) || from > to) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
    if (daysBetween(from, to) > 7320) throw new AskError("Ask for at most 20 years at a time.");
    const detail = args.detail || "5min", page = Math.max(1, args.page || 1);
    const today = nemToday(now);
    // Each interconnector's own days on hand (index.json), so a page never waits on a day that isn't in.
    const first = keys.map((k) => links[k].first).sort()[0], last = keys.map((k) => links[k].last).sort().reverse()[0];
    const lo = from < first ? first : from, hi = to > last ? last : to;
    const dates = [];
    for (let d = lo; d <= hi && d < today; d = addDays(d, 1)) dates.push(d);
    const has = (k, d) => d >= links[k].first && d <= links[k].last && !(links[k].missing || []).includes(d);
    const wantToday = detail === "5min" && from <= today && to >= today;
    const none = () => new AskError(`No flow figures for ${keys.length === Object.keys(links).length ? "the interconnectors" : keys.join(", ")} from ${from} to ${to}: on hand from ${first} to ${last}${detail === "5min" ? ", and today so far from the live figures" : "; today so far is in the 5-minute detail"}.`);
    const checkPage = (pages) => { if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`); };
    const common = { interconnectors: keys, detail };
    const defs = {
      interconnectors: "the interconnectors asked", name: "the interconnector's common name", from: "first day of the whole answer, or the region power flows from when the flow is above zero",
      to: "last day of the whole answer, or the region power flows to when the flow is above zero",
      page: "this page, from 1", pages: "how many pages the whole answer takes", next_page: "the page to ask for next, or null on the last page",
    };

    if (detail === "5min") {
      // Interconnector-days by date, then interconnector, FLOW_LINK_DAYS_PER_PAGE a page: the same rows as power_flows.
      const days = wantToday ? [...dates, today] : dates;
      if (!days.length) throw none();
      const items = days.flatMap((d) => keys.filter((k) => d === today || has(k, d)).map((k) => [d, k]));
      const per = FLOW_LINK_DAYS_PER_PAGE, pages = Math.max(1, Math.ceil(items.length / per));
      checkPage(pages);
      const mine = items.slice((page - 1) * per, page * per);
      const files = {};
      await Promise.all(mine.map(async ([d, k]) => {
        files[`${k}/${d}`] = await read(env, d === today ? `live/link/${k}/${d}.json` : `link/${k}/${d}.json`, seen);
      }));
      const blocks = [], lacking = [];
      for (const [d, k] of mine) {
        const f = files[`${k}/${d}`];
        const live = d === today, cut = f && f.flow ? (live ? lastWith(f.flow) + 1 : f.flow.length) : 0;
        if (!f || cut <= 0) { if (!live) lacking.push(`${d} ${k}`); continue; }
        blocks.push({ date: d, interconnector: k, ...(LINK_LABELS[k] ? { name: LINK_LABELS[k] } : {}), from: REGIONS[RID[f.from]] || f.from, to: REGIONS[RID[f.to]] || f.to,
          direction: directionOf(f.from, f.to), ...(live ? { so_far: ending(cut - 1) } : {}), intervals: flowRows(f, cut),
          ...(f.notes && f.notes.length ? { notes: f.notes } : {}) });
      }
      if (!blocks.length && !lacking.length && pages === 1) throw none();
      return {
        answer: { ...common, from: days[0], to: days[days.length - 1], page, pages, next_page: page < pages ? page + 1 : null,
          link_days_on_page: mine.length, days: blocks, ...(lacking.length ? { days_without_figures: lacking } : {}) },
        definitions: { ...defs,
          days: `this page's interconnector-days, by date then interconnector (${FLOW_LINK_DAYS_PER_PAGE} a page)`,
          link_days_on_page: "how many interconnector-days this page covers",
          intervals: FLOW_ROW_DEFINITION + ". flow is AEMO's dispatch target for the interconnector: above zero from the day's from region to its to region (direction says which), below zero the other way, from AEMO's physical run during an intervention; export_limit is the most AEMO's dispatch would let flow from the from region to the to region, import_limit the most the other way (below zero); price_from and price_to are the prices in the from and to regions. The same rows as power_flows",
          direction: "which way the link's figures run: above zero from its first region to its second, as AEMO counts it",
          so_far: "today only: the latest 5-minute interval with a flow, from the live figures as AEMO first publishes them",
          notes: "AEMO's own gaps on that day", days_without_figures: "interconnector-days on this page with no figures on hand (AEMO's own records lack them)" },
        page: `${SITE_URL}/links#${(mine[0] || [null, keys[0]])[1]}/${(mine[0] || [days[days.length - 1]])[0]}`,
      };
    }

    // Daily or monthly rows from the yearly interconnector files: a page reads at most FLOW_FILES of them.
    const byDay = detail === "daily";
    if (!dates.length) throw none();
    const rowKeys = byDay ? dates : monthsFrom(dates[0].slice(0, 7), dates[dates.length - 1].slice(0, 7));
    const per = byDay ? Math.max(1, Math.floor(FLOW_ROWS_PER_PAGE / keys.length))
      : Math.max(1, Math.min(Math.floor(FLOW_ROWS_PER_PAGE / keys.length), 12 * (Math.max(2, Math.floor(FLOW_FILES / keys.length)) - 1)));
    const pages = Math.max(1, Math.ceil(rowKeys.length / per));
    checkPage(pages);
    const mine = rowKeys.slice((page - 1) * per, page * per);
    const pageFrom = byDay ? mine[0] : (`${mine[0]}-01` < dates[0] ? dates[0] : `${mine[0]}-01`);
    const pageTo = byDay ? mine[mine.length - 1] : (lastOfMonth(mine[mine.length - 1]) > dates[dates.length - 1] ? dates[dates.length - 1] : lastOfMonth(mine[mine.length - 1]));
    const yearsOf = (a, b) => { const y = []; for (let v = +a.slice(0, 4); v <= +b.slice(0, 4); v++) y.push(v); return y; };
    const wholeYears = yearsOf(dates[0], dates[dates.length - 1]);
    const withWhole = keys.length * wholeYears.length <= FLOW_FILES;
    const wanted = new Set(yearsOf(pageFrom, pageTo));
    if (withWhole) wholeYears.forEach((y) => wanted.add(y));
    const docs = {};
    await Promise.all(keys.flatMap((k) => [...wanted].filter((y) => `${y}-12-31` >= links[k].first && `${y}-01-01` <= links[k].last)
      .map(async (y) => { docs[`${k}/${y}`] = await read(env, `summary/link/${k}/${y}.json`, seen); })));
    const daysOf = (k, a, b) => {
      const out = [];
      for (const y of yearsOf(a, b)) {
        const doc = docs[`${k}/${y}`];
        if (!doc || !doc.dates) continue;
        doc.dates.forEach((d, i) => { if (d >= a && d <= b) out.push({ date: d, ...Object.fromEntries(FLOW_COLS.map((c) => [c, doc[c] ? doc[c][i] : null])) }); });
      }
      return out;
    };
    const rows = [], whole = [];
    keys.forEach((k) => {
      const g = new Map();
      daysOf(k, pageFrom, pageTo).forEach((x) => { const p = byDay ? x.date : x.date.slice(0, 7); if (!g.has(p)) g.set(p, []); g.get(p).push(x); });
      g.forEach((list, p) => rows.push(rollFlows(list, p, k, links[k])));
      if (withWhole) { const all = daysOf(k, dates[0], dates[dates.length - 1]); if (all.length) whole.push(rollFlows(all, "whole period", k, links[k])); }
    });
    if (!rows.length && !whole.length && pages === 1) throw none();  // a later or earlier page may hold the figures
    rows.sort((a, b) => (a.period < b.period ? -1 : a.period > b.period ? 1 : a.interconnector < b.interconnector ? -1 : 1));
    return {
      answer: { ...common, from: dates[0], to: dates[dates.length - 1], page, pages, next_page: page < pages ? page + 1 : null,
        ...(withWhole ? { whole_period: whole } : { whole_period: null, whole_period_note: `The whole period isn't added up for ${keys.length} interconnectors over ${wholeYears.length} years in one answer: add up the rows, or ask fewer interconnectors or years.` }),
        rows_by: byDay ? "day" : "month", rows },
      definitions: { ...defs,
        period: "the day or month the row covers (whole period for the whole answer's total)", interconnector: "the interconnector, as whats_available lists it",
        days: "days with figures in the row",
        ...flowNameDefs(keys.map((k) => [links[k].from, links[k].to])),
        direction: "which way the link's figures run: above zero from its first region to its second, as AEMO counts it",
        hours_no_flow: "hours with a flow of exactly zero, counted only here (not as at a limit)",
        largest_flow_mw: "the largest 5-minute flow each way, MW",
        hours_at_a_limit: "hours when power flowed that way at the most AEMO's dispatch allowed that way (within 1 MW of that limit, or past it); null where AEMO's records have no limits",
        hours_held_by_a_limit: "hours when a limit sat on the far side of zero, so AEMO's dispatch required power to flow that way, and the flow sat at it; null where AEMO's records have no limits",
        whole_period: "each interconnector's figures over the whole period asked (the same on every page)", rows: "a row for each day or month and interconnector on this page, by date then interconnector",
        whole_period_note: "why the whole period isn't added up in this answer" },
      page: `${SITE_URL}/links#${keys[0]}/${dates[dates.length - 1]}`,
    };
  });

const FUEL_KEYS = { coal: "coal", gas: "gas", hydro: "hydro", wind: "wind", solar: "solar", "solar farms": "solar", battery: "battery", batteries: "battery", other: "other" };
const SEARCH_LONGEST = 200;   // characters: an answer repeats the words asked for, and no unit, station or company has a longer name
const kindName = (type) => (type ? String(type).toLowerCase() : null);   // as every tool gives a unit's kind: generator, load or bidirectional
const KIND_KEYS = { generator: "GENERATOR", load: "LOAD", bidirectional: "BIDIRECTIONAL", battery: "BIDIRECTIONAL" };

tool("search", "Find units, stations or companies, or list a region's units",
  "Find units that make offers in AEMO's market by AEMO unit code, station name or the company AEMO lists for them, or list every unit in a region, "
  + "of a fuel or of a kind. Coal, gas and hydro stations, wind farms, solar farms, batteries and loads that bid are all included; small units "
  + "that don't make offers aren't. Returns each unit's code, station, region, fuel, kind, company and months of bids on hand, in alphabetical "
  + "order (no ranking), up to 250 a page, so a region's units usually come in one call. Use a unit code with unit_bids, or bid_stack for a "
  + "whole region's offers at once.",
  { query: { type: "string", description: `Optional: part of a unit code, station name or company name, for example 'Hornsdale' or 'ER01', up to ${SEARCH_LONGEST} characters.` },
    region: { type: "string", description: "Optional: only units in this region: nsw, qld, sa, tas or vic, or several separated by commas." },
    fuel: { type: "string", enum: ["coal", "gas", "hydro", "wind", "solar", "battery", "other"], description: "Optional: only units of this fuel group (solar: solar farms; battery: batteries)." },
    kind: { type: "string", enum: ["generator", "load", "bidirectional"], description: "Optional: only units of this kind (bidirectional: batteries that both charge and discharge as one unit)." },
    offset: { type: "integer", description: "Optional: how many matches to skip, to see the next page (next_offset in an answer gives it)." } },
  [], async (env, args, seen) => {
    const q = String(args.query || "").trim().toLowerCase();
    const regs = args.region == null ? null : regionList(args.region), reg = regs && regs.join(",");
    const fuel = args.fuel == null ? null : FUEL_KEYS[String(args.fuel).toLowerCase()];
    const kind = args.kind == null ? null : KIND_KEYS[String(args.kind).toLowerCase()];
    if (!reg && !fuel && !kind && q.length < 2) throw new AskError("Give at least two letters to search for, or a region, fuel or kind to list.");
    const u = await read(env, "bids/units.json", seen);
    if (!u) throw new AskError("The unit list isn't on hand right now.");
    const hits = Object.values(u.units).filter((x) => (!plainName(q) || [x.duid, x.station, x.company].some((v) => hasName(v, q)))
        && (!regs || regs.includes(RID[x.region])) && (!fuel || x.fuel === fuel) && (!kind || String(x.type).toUpperCase() === kind))
      .sort((a, b) => String(a.station).localeCompare(String(b.station)) || a.duid.localeCompare(b.duid));
    const offset = Math.max(0, args.offset || 0), page = hits.slice(offset, offset + 250);
    if (offset && offset >= hits.length) throw new AskError(hits.length ? `${hits.length} unit${hits.length === 1 ? " matches" : "s match"}, so there are none after the first ${offset}: ask with offset 0${hits.length > 250 ? ` to ${hits.length - 1}` : ""}.` : "No unit matches.");
    const after = hits.length - offset - page.length;
    return {
      answer: { query: args.query ?? null, region: reg, fuel: fuel, kind: kindName(kind), found: hits.length, offset, units: page.map((x) => ({ unit: x.duid, station: x.station,
        region: REGIONS[RID[x.region]] || x.region, fuel: x.fuel, ...(x.fuel_detail ? { fuel_detail: x.fuel_detail } : {}), kind: kindName(x.type), company: x.company, bids_from: x.first, bids_to: x.last })),
        next_offset: after > 0 ? offset + page.length : null,
        more: after > 0 ? `${after} more: ask again with offset ${offset + page.length}, or narrow the search.` : null },
      definitions: { unit: "AEMO's unit code (DUID)", fuel: `the fuel group the unit is counted under, from AEMO's newest registration records: ${FUEL_WORDS}`,
        kind: "AEMO's dispatch type: generator, load or bidirectional (a battery)", company: "the participant AEMO lists for the unit in its newest month, which may trade the unit for its owners",
        bids_from: "first month with bids on hand", bids_to: "last month with bids on hand",
        found: "how many units match", offset: "how many matches were skipped", next_offset: "the offset that gives the next page of matches (250 a page), or null" },
      page: `${SITE_URL}/stats`,
    };
  });

// A day whose final bids are only partly in (AEMO publishes them the morning after, a trading day at a time) would read as a day with few or none.
const wholeBidDay = async (env, seen, asked) => ((await read(env, "status.json", asked ? { t: seen.t, gen: seen.gen, ctx: seen.ctx, push() {} } : seen)) || {}).latest_day;   // a day asked for doesn't depend on it
const notAllIn = (date, whole) => { if (whole && date > whole) throw new AskError(`The final bids for ${date} aren't all in yet: the newest whole day is ${whole}. AEMO publishes a day's final bids the next morning, and they are on hand here by about 5:30 am NEM time.`); };
tool("unit_bids", "A unit's bids on a day",
  "One unit's final bids for a day as AEMO records them, at full 5-minute detail by default: the ten band prices for each trading day, and "
  + "every 5-minute interval of its maximum availability, the megawatts offered in each band and AEMO's dispatch target (hourly averages only "
  + "if asked), with the energy dispatched. Any unit that bids: coal, gas and hydro, wind farms, solar farms, batteries and loads. From July "
  + "2009 (March 2021 to July 2024 rebuilt from AEMO's record of every bid and rebid). Find unit codes with search; for a whole region's offers at once, use bid_stack; for several days or a station, unit_history; for each rebid and its reason, rebids. start and end keep only part of the day.",
  { unit: { type: "string", description: "AEMO's unit code, for example HPR1 or ER01." },
    date: { type: "string", description: "The day, YYYY-MM-DD. Defaults to the newest complete day." },
    detail: DETAIL_ARG, ...partArgs() },
  ["unit"], async (env, args, seen) => {
    const units = await read(env, "bids/units.json", seen);
    const sl = String(args.unit || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    const info = units && units.units[sl];
    if (!info) throw new AskError(`No bids on hand for a unit "${args.unit}". Use search to find a unit's code.`);
    const wholeDay = (await wholeBidDay(env, seen, args.date)) || units.latest_day, date = args.date || wholeDay;
    if (!isDay(date)) throw new AskError("Give the date as YYYY-MM-DD.");
    notAllIn(date, wholeDay);
    const m = date.slice(0, 7);
    const gap = beingRebuilt(units, m) ? " AEMO's monthly archive doesn't hold the final bids for March 2021 to July 2024; they are being rebuilt from AEMO's record of every bid and rebid, and will be added once that is done." : "";
    const onHand = `on hand: ${info.first} to ${info.last}${(info.missing || []).length ? `, except ${info.missing.length} month${info.missing.length === 1 ? "" : "s"}` : ""}`;
    if (m < info.first || m > info.last || (info.missing || []).includes(m)) throw new AskError(`No bids on hand for ${info.duid} in ${m} (${onHand}).${gap}`);
    const b = await read(env, `bids/unit/${sl}/${m}.json`, seen);
    if (!b) throw new AskError(`No bids on hand for ${info.duid} in ${m} (${onHand}).${gap}`);
    const i0 = daysBetween(b.first_day, date) * PER_DAY;
    if (i0 < 0 || i0 >= b.days * PER_DAY) throw new AskError(`No bids on hand for ${info.duid} on ${date}.`);
    const expand = (runs) => {  // per-interval [availability, band 1..10] for this day, from the change points
      const out = new Array(PER_DAY).fill(null);
      let cur = null, j = 0;
      for (let i = 0; i < i0 + PER_DAY; i++) {
        while (j < runs.length && runs[j][0] === i) { cur = runs[j][1] == null ? null : runs[j].slice(1); j += 1; }
        if (i >= i0) out[i - i0] = cur;
      }
      return out;
    };
    const trading = (k) => (k < 48 ? addDays(date, -1) : date);  // intervals ending up to 04:00 belong to the previous trading day
    const w = partOfDay(args), from = w ? w.i0 : 0, to = w ? w.i1 : PER_DAY;   // part of the day: from `from` up to, not including, `to`
    const hoursIn = Array.from({ length: Math.ceil(to / 12) - Math.floor(from / 12) }, (_, k) => Math.floor(from / 12) + k), inHour = (a, h) => a.slice(Math.max(from, h * 12), Math.min(to, h * 12 + 12));
    const directions = {};
    for (const [dir, bd] of Object.entries(b.bids || {})) {
      const per = expand(bd.runs);
      const prices = Object.fromEntries([addDays(date, -1), date].filter((t) => bd.prices[t] && (!w || (t === date ? to > 48 : from < 48))).map((t) => [t, bd.prices[t]]));
      if (hourly(args)) {
        const hours = [];
        for (const h of hoursIn) {
          const rows = inHour(per, h).filter(Boolean);
          hours.push({ hour_ending: ending(h * 12 + 11), max_availability: rows.length ? r1(sum(rows.map((x) => x[0])) / rows.length) : null,
            mw_by_band: rows.length ? Array.from({ length: 10 }, (_, k) => r1(sum(rows.map((x) => x[k + 1])) / rows.length)) : null });
        }
        directions[dir] = { band_prices_by_trading_day: prices, hourly_averages: hours };
      } else {
        directions[dir] = { band_prices_by_trading_day: prices,
          intervals: per.map((x, i) => ({ interval_ending: ending(i), max_availability: x ? x[0] : null, mw_by_band: x ? x.slice(1, 11) : null })).slice(from, to) };
      }
    }
    const tgt = b.target.slice(i0, i0 + PER_DAY), counted = tgt.slice(from, to);
    return {
      answer: { unit: b.duid, station: b.station, region: REGIONS[RID[b.region]] || b.region, fuel: info.fuel || b.fuel,
        ...((info.fuel_detail || b.fuel_detail) ? { fuel_detail: info.fuel_detail || b.fuel_detail } : {}), kind: kindName(b.type),
        company: b.company, date, ...(w ? { start: w.start, end: w.end } : {}), bids: directions,
        ...(hourly(args)
          ? { dispatch_target_hourly: hoursIn.map((h) => { const v = inHour(tgt, h).filter((x) => x != null); return { hour_ending: ending(h * 12 + 11), mw: v.length ? r1(sum(v) / v.length) : null }; }) }
          : { dispatch_target: tgt.map((x, i) => ({ interval_ending: ending(i), mw: x == null ? null : x })).slice(from, to) }),
        energy_dispatched_mwh: r1(sum(counted.filter((x) => x != null && x > 0)) / 12), energy_consumed_mwh: r1(-sum(counted.filter((x) => x != null && x < 0)) / 12),
        ...(isRebuilt(m) ? { notes: [REBUILT_NOTE] } : {}),
        trading_day_note: "AEMO's trading day runs from 4 am, so a calendar day uses two days' band prices: the earlier until the interval ending 04:00, the later after it." },
      definitions: {
        GEN: "offers to generate", LOAD: "bids to consume (a battery charging, pumped hydro pumping, or a load)",
        band_prices_by_trading_day: "the ten band prices for each trading day, $/MWh, as the unit offered them (before AEMO's dispatch refers them to the region's reference point with the unit's loss factors)",
        ...(hourly(args)
          ? { max_availability: "the most the unit offered in the hour on average, MW", mw_by_band: "average MW offered in each of the ten bands, in band order, MW",
              dispatch_target_hourly: "AEMO's dispatch target, average MW; consumption below zero; from AEMO's physical run during an intervention" }
          : { intervals: "every 5-minute interval, by the time it ends (NEM time)", max_availability: "the most the unit offered in the interval, MW",
              mw_by_band: "MW offered in each of the ten bands, in band order, MW", dispatch_target: "AEMO's dispatch target for the end of each 5-minute interval, MW; consumption below zero; from AEMO's physical run during an intervention" }),
        company: "the participant AEMO lists for the unit at the end of the month, which may trade the unit for its owners",
        ...(w ? { ...PART_DEFS, ...(hourly(args) ? CUT_HOUR : {}), energy_dispatched_mwh: "from start to end only, not the whole day, MWh: dispatch targets above zero, a twelfth of an hour an interval", energy_consumed_mwh: "the same for dispatch targets below zero, MWh" } : {}),
      },
      words: "This shows what was offered and dispatched, as AEMO records it. It says nothing about why.",
      page: `${SITE_URL}/bids#${sl}/${date}`,
    };
  });

// A unit or a station over a period.
export const UNIT_DAYS_PER_PAGE = 2;     // unit-days a page of 5-minute rows holds (about 60 KB)
export const UNIT_DAILY_ROWS = 62;       // unit-days a page of daily rows holds
export const UNIT_MONTHLY_ROWS = 24;     // unit-months a page of monthly rows holds
const dayList = (a, b) => { const out = []; for (let d = a; d <= b && out.length < 4000; d = addDays(d, 1)) out.push(d); return out; };

async function unitsFor(env, args, seen) {
  const u = await read(env, "bids/units.json", seen);
  if (!u) throw new AskError("The unit list isn't on hand right now.");
  if (args.unit) {
    const sl = String(args.unit).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    const info = u.units[sl];
    if (!info) throw new AskError(`No bids on hand for a unit "${args.unit}". Use search to find a unit's code.`);
    return [{ slug: sl, ...info }];
  }
  const q = plainName(args.station);
  if (q.length < 3) throw new AskError("Give a unit code (unit) or at least three letters of a station's name (station).");
  const hits = Object.entries(u.units).filter(([, x]) => hasName(x.station, q)).map(([slug, x]) => ({ slug, ...x }));
  const stations = [...new Set(hits.map((x) => x.station))];
  if (stations.some((s) => plainName(s) === q)) return hits.filter((x) => plainName(x.station) === q).sort((a, b) => a.duid.localeCompare(b.duid));   // its whole name was given
  if (!hits.length) throw new AskError(`No station's name contains "${args.station}". Use search to find it.`);
  if (stations.length > 1) throw new AskError(`"${args.station}" matches ${stations.length} stations: ${stations.slice(0, 12).join("; ")}${stations.length > 12 ? "; ..." : ""}. Give more of the name, or a unit code.`);
  return hits.sort((a, b) => a.duid.localeCompare(b.duid));
}

// The last month as first published (src/recent.js): the day asked, checked; today by default.
const RECENT_WORDS = `From 22 December 2026 (2:05 pm) and for the last ${RECENT_DAYS} days`;
function recentDay(date, now, older) {
  const today = nemToday(now), first = [RECENT_FROM, addDays(today, -RECENT_DAYS)].sort().pop(), d = date || today;
  if (!isDay(d)) throw new AskError("Give the date as YYYY-MM-DD.");
  if (d > today) throw new AskError(`${d} hasn't happened yet: today is ${today}, NEM time.`);
  if (d < first) throw new AskError(`These figures go back to ${first}.${older ? ` ${older}` : ""}`);
  return d;
}
export const UNIT_OUTPUT_CELLS = 1500;   // readings a page of unit output holds (about 40 KB)
const UNIT_OUTPUT_BYTES = 54000;         // several days: what a page's rows may come to (under 60 KB with the rest of the answer)
const UNIT_OUTPUT_DAYS = 20;             // days a page of 5-minute readings reads at most, a file a day
const UNIT_OUTPUT_ROWS = 380;            // unit-days a page of daily rows holds (a year of one unit)
const UNIT_OUTPUT_LONGEST = 366;         // days one question may cover
// Past days come from AEMO's records (units/output/, scripts/display/more/unit_readings.py), which begin here; the last month is
// also held as first published (live/units/, src/recent.js).
const OUTPUT_FROM = "2010-11-01", OUTPUT_FROM_WORDS = "AEMO's readings of each unit's output go back to 1 November 2010.";
const outputLiveFrom = (now) => [RECENT_FROM, addDays(nemToday(now), -RECENT_DAYS)].sort().pop();
function outputDay(d, now) {
  if (d > nemToday(now)) throw new AskError(`${d} hasn't happened yet: today is ${nemToday(now)}, NEM time.`);
  if (d < OUTPUT_FROM) throw new AskError(OUTPUT_FROM_WORDS);
  return d;
}
const readingsIn = (a) => (a ? a.filter((x) => x != null).length : 0);
// One day of a region's units, {unit: 288 readings}, and where they are from: as first published for today and the last month; AEMO's
// records before that, and for any unit the first ones lack readings for (collection began part way through 22 December 2026).
async function outputOn(env, r, d, ids, now, seen) {
  const live = d >= outputLiveFrom(now) ? await read(env, `live/units/${r}/${d}.json`, seen) : null, held = live ? ids.filter((k) => live.units[k]) : [];
  const whole = held.length && held.every((k) => readingsIn(live.units[k]) === PER_DAY);
  const past = d < nemToday(now) && !whole ? await read(env, `units/output/${r}/${d}.json`, seen) : null, units = {};
  let first = false, final = false;
  for (const k of ids) {
    const a = live && live.units[k], b = past && past.units[k];
    if (!readingsIn(a) && !readingsIn(b)) continue;
    const mine = readingsIn(a) >= readingsIn(b);
    units[k] = mine ? a : b;
    if (mine) first = true; else final = true;
  }
  const lacks = (f, list) => f.provisional || list.some((k) => f.units[k] && f.units[k].some((x) => x == null));   // the day's note is about missing readings
  return { units, first, final, any: Boolean(live || past), note: final && past.note && lacks(past, Object.keys(units)) ? past.note : null };
}
const OUTPUT_KINDS = { G: "generator", L: "load", B: "bidirectional" };
const PAST_FIGURES = "The figures are from AEMO's records as they stand now, to one decimal place.";
const MEASURED = "AEMO's measured output of each unit, read every 5 minutes; unit_history gives its dispatch target, what AEMO's dispatch asked of it, which is close but not the same. It is measured at the generator, before a power station's own use.";
const OUTPUT_COMPANY = "the participant AEMO listed for the unit in the newest month it bid, which may not be who had it on an earlier day";
const OUTPUT_ENERGY = "MWh over the readings held: out, generated or discharged; used, by a load or a battery charging, or a generator's readings below zero. A reading that is missing isn't counted; null where there are none";
tool("unit_output", "A unit's or station's measured output",
  "What a unit, or every unit of a station, put out: AEMO's measured output every 5 minutes, for any day from 1 November 2010 to right now "
  + "(a few minutes after each reading). Today so far by default; date for another day; from and to for several days, up to a year at a time, "
  + "every 5 minutes or, with detail: daily, each day's MWh and its highest and lowest reading. Every unit AEMO reads, including small ones that "
  + "don't bid. This is what each unit was measured putting out; unit_history gives what AEMO's dispatch asked of it (its target), with prices, "
  + "availability and offers. Paged. start and end keep only part of each day.",
  { unit: { type: "string", description: "AEMO's unit code, for example ER01 (or give station)." },
    station: { type: "string", description: "Optional instead of unit: part of a station's name, for example Bayswater, for every unit at that station." },
    date: { type: "string", description: "Optional: one day, YYYY-MM-DD (NEM time). Defaults to today so far." },
    from: { type: "string", description: "Optional, for several days: the first day (YYYY-MM-DD) or month (YYYY-MM), from November 2010." },
    to: { type: "string", description: "Optional: the last day or month. Defaults to from (a whole month if from is a month)." },
    detail: { type: "string", enum: ["5min", "daily"], description: "Optional: 5min (the default) for every reading, or daily for one row a day: MWh, highest and lowest." },
    ...partArgs("readings taken at or after it", "readings taken before it"),
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  [], async (env, args, seen, now) => {
    if (!args.unit && !args.station) throw new AskError("Give a unit code (unit), for example ER01, or part of a station's name (station).");
    const several = args.from != null || args.detail === "daily";
    if (args.date) outputDay(args.date, now);
    const asked = several ? outputPeriod(args, now) : null;
    // A unit that bids is in the unit list; a small one that doesn't is known only by its code.
    const map = ((await read(env, "live/units.json", seen)) || {}).units || {};
    const code = String(args.unit || "").trim().toUpperCase();
    const known = args.unit && map[code] ? (((await read(env, "bids/units.json", seen)) || {}).units || {})[code.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")] || { duid: code } : null;
    if (args.unit && !known) throw new AskError(`AEMO's readings have no unit with the code "${args.unit}". Use search to find a unit's code, or give the station's name (station).`);
    const list = known ? [known] : await unitsFor(env, args, seen);
    const mine = list.filter((x) => map[x.duid]), regs = [...new Set(mine.map((x) => map[x.duid][0]))], idsIn = (r) => mine.filter((x) => map[x.duid][0] === r).map((x) => x.duid);
    const load = (k) => map[k][2] === "L", say = args.unit ? `the unit "${args.unit}"` : `"${args.station}"`;
    const about = (x) => withDetail({ region: REGIONS[map[x.duid][0]], fuel: map[x.duid][1], kind: OUTPUT_KINDS[map[x.duid][2]] || null, ...(x.company ? { company: x.company } : {}) }, x.fuel_detail);
    const energy = (k, a) => { const v = a.filter((x) => x != null); if (!v.length) return { out: null, used: null }; const up = sum(v.map((x) => Math.max(0, x))) / 12, down = sum(v.map((x) => Math.max(0, -x))) / 12; return load(k) ? { out: 0, used: r1(up) } : { out: r1(up), used: r1(down) }; };
    // When a unit that has no readings on the day last bid, or first did: most often why.
    const nothing = (when) => { const spans = mine.filter((x) => x.first && x.last); throw new AskError(`AEMO's readings have no output for ${say} ${when}.${spans.length ? ` Its bids run from ${spans.map((x) => x.first).sort()[0]} to ${spans.map((x) => x.last).sort().pop()}.` : ""}`); };
    const total = (row, ids) => (ids.some((k) => row[k] == null) ? null : r2(sum(ids.map((k) => (load(k) ? -row[k] : row[k])))));
    const w = partOfDay(args), page = args.page || 1;
    if (several) return outputOver({ env, args, seen, now, ...asked, mine, regs, idsIn, load, about, energy, nothing, total, w, page });
    const on = (d) => Promise.all(regs.map((r) => outputOn(env, r, d, idsIn(r), now, seen))), early = [];
    let date = args.date || nemToday(now), docs = await on(date);
    // Just after midnight today has no readings yet: someone asking for right now gets the last ones there are.
    if (!args.date && !w && !docs.some((d) => mine.some((x) => (d.units[x.duid] || []).some((v) => v != null)))) {
      const before = addDays(date, -1), last = await on(before);
      if (last.some((d) => Object.keys(d.units).length)) { early.push(`${date} has no readings yet, so these are ${before}'s, the newest there are.`); date = before; docs = last; }
    }
    const series = {};
    mine.forEach((x) => docs.forEach((d) => { if (d.units[x.duid]) series[x.duid] = d.units[x.duid]; }));
    const got = mine.filter((x) => series[x.duid]), ids = got.map((x) => x.duid);
    if (!docs.some((d) => d.any)) throw new AskError(`No readings on hand for ${date}.`);
    if (!got.length) nothing(`on ${date}`);
    // Reading i is taken at 5i minutes, the start of its interval, so start to end is the same intervals as in the other tools.
    const day = Array.from({ length: PER_DAY }, (_, i) => i).filter((i) => ids.some((k) => series[k][i] != null)), held = w ? day.filter((i) => i >= w.i0 && i < w.i1) : day;
    if (w && !held.length && day.some((i) => i < w.i0) && day.some((i) => i >= w.i1)) throw new AskError(`AEMO's records have no readings from ${w.start} to ${w.end} on ${date}, though they have some before and after.`);
    if (w && !held.length) throw new AskError(`No readings from ${w.start} to ${w.end} on ${date}: those on hand run from ${day[0] ? ending(day[0] - 1) : "00:00"} to ${ending(day[day.length - 1] - 1).replace("24:00", "00:00")}.`);
    const per = Math.max(24, Math.floor(UNIT_OUTPUT_CELLS / (ids.length + 1))), pages = Math.max(1, Math.ceil(held.length / per));
    checkPage(page, pages);
    const last = held[held.length - 1], notes = [...early, ...new Set(docs.map((d) => d.note).filter(Boolean))], first = docs.some((d) => d.first), final = docs.some((d) => d.final);
    const row = (i) => { const mw = Object.fromEntries(ids.map((k) => [k, series[k][i]])); return { read_at: readAt(i), mw, ...(ids.length > 1 ? { total: total(mw, ids) } : {}) }; };
    return {
      answer: { unit: args.unit ? ids[0] : null, station: got[0].station || null, date, so_far: date === nemToday(now), ...(w ? { start: w.start, end: w.end } : {}),
        units: Object.fromEntries(got.map((x) => [x.duid, about(x)])),
        newest: row(last), first_reading: readAt(held[0]), readings_held: held.length,
        energy_mwh: Object.fromEntries(ids.map((k) => [k, energy(k, w ? series[k].slice(w.i0, w.i1) : series[k])])), ...(notes.length ? { notes } : {}),
        page, pages, next_page: page < pages ? page + 1 : null, readings: held.slice((page - 1) * per, page * per).map(row) },
      definitions: { ...OUTPUT_DEFS, total: "every unit together, MW, with loads taken off; null where a unit has no reading",
        newest: date === nemToday(now) ? "the newest reading held" : "the day's last reading held", energy_mwh: OUTPUT_ENERGY,
        first_reading: "the day's first reading held", readings: "every 5 minutes; a time with no reading is left out",
        ...(w ? { start: "the time of day the readings start from", end: "the time of day they go up to; a reading taken then is in the next 5 minutes", newest: "the newest reading held from start to end", first_reading: "the first reading held from start to end",
          readings_held: "readings held from start to end", energy_mwh: "MWh over the readings held from start to end only, not the whole day: out, generated or discharged; used, by a load or a battery charging, or a generator's readings below zero. A reading that is missing isn't counted; null where there are none" } : {}),
        method: `${MEASURED} ${first && final ? `${PAST_FIGURES} Those of a unit they lack are as AEMO first published them.` : first ? FIRST_FIGURES : PAST_FIGURES}` },
      page: `${SITE_URL}/#${regs[0]}`,
    };
  });
const readAt = (i) => (i ? ending(i - 1) : "00:00");
const OUTPUT_DEFS = { read_at: "when AEMO read the output, NEM time: each reading is at the start of a 5-minute interval",
  mw: "MW, as AEMO read it: a battery's is below zero while it charges; a load's is what it was using", company: OUTPUT_COMPANY };
// The days asked with from and to (or, for daily rows, one day), up to today.
function outputPeriod(args, now) {
  const today = nemToday(now);
  let from = args.from || args.date || today, to = args.to || args.from || args.date || today;
  if (isMonth(from)) from = `${from}-01`;
  if (isMonth(to)) to = lastOfMonth(to);
  if (from > to) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
  outputDay(from, now);
  if (to > today) to = today;
  if (daysBetween(from, to) >= UNIT_OUTPUT_LONGEST) throw new AskError("Ask for at most a year at a time.");
  return { from, to };
}
// unit_output over several days: which units have readings, and each day's MWh, from the monthly files; the readings from the days' own.
async function outputOver({ env, args, seen, now, from, to, mine, regs, idsIn, load, about, energy, nothing, total, w, page }) {
  const today = nemToday(now), days = dayList(from, to), daily = args.detail === "daily", files = {}, live = {};
  await Promise.all(regs.flatMap((r) => monthsFrom(from.slice(0, 7), to.slice(0, 7)).map(async (m) => { files[`${r}/${m}`] = await read(env, `units/output/month/${r}/${m}.json`, seen); })));
  const inMonth = (r, d) => { const f = files[`${r}/${d.slice(0, 7)}`]; return f && f.days_held.includes(d) ? f : null; };
  // Today, and yesterday until the morning's build brings it in, as first published.
  const fresh = days.filter((d) => d >= addDays(today, -1) && d >= outputLiveFrom(now) && regs.some((r) => !inMonth(r, d)));
  await Promise.all(fresh.flatMap((d) => regs.map(async (r) => { live[`${r}/${d}`] = await read(env, `live/units/${r}/${d}.json`, seen); })));
  const early = new Set(fresh.filter((d) => regs.some((r) => live[`${r}/${d}`]))), regionOf = Object.fromEntries(regs.flatMap((r) => idsIn(r).map((k) => [k, r])));
  for (const f of Object.values(files)) for (const d of (f && f.provisional_days) || []) if (d >= from && d <= to) early.add(d);
  early.forEach((d) => seen.first.add(d));
  // A unit's day: its MWh, highest and lowest, and how many readings there are; null for none.
  const dayOf = (k, d) => {
    const f = inMonth(regionOf[k], d), u = f && f.units[k], a = !f && live[`${regionOf[k]}/${d}`] && live[`${regionOf[k]}/${d}`].units[k];
    if (u) { const i = Number(d.slice(8)) - 1; return u.readings[i] ? { out_mwh: u.out_mwh[i], used_mwh: u.used_mwh[i], highest_mw: u.highest_mw[i], lowest_mw: u.lowest_mw[i], n: u.readings[i] } : null; }
    const v = a ? a.filter((x) => x != null) : [], e = v.length ? energy(k, v) : null;
    return e ? { out_mwh: e.out, used_mwh: e.used, highest_mw: r1(Math.max(...v)), lowest_mw: r1(Math.min(...v)), n: v.length } : null;
  };
  const held = Object.fromEntries(mine.map((x) => [x.duid, days.map((d) => [d, dayOf(x.duid, d)]).filter(([, v]) => v)])), got = mine.filter((x) => held[x.duid].length), ids = got.map((x) => x.duid);
  if (!days.some((d) => regs.some((r) => inMonth(r, d) || live[`${r}/${d}`]))) throw new AskError(`No readings on hand ${from === to ? `for ${from}` : `from ${from} to ${to}`}.`);
  if (!ids.length) nothing(from === to ? `on ${from}` : `from ${from} to ${to}`);
  const period = Object.fromEntries(ids.map((k) => { const v = held[k], of = (f) => v.map(([, x]) => x[f]), n = sum(of("n"));
    return [k, { out_mwh: r1(sum(of("out_mwh"))), used_mwh: r1(sum(of("used_mwh"))), highest_mw: Math.max(...of("highest_mw")), lowest_mw: Math.min(...of("lowest_mw")), days: v.length, first_day: v[0][0], last_day: v[v.length - 1][0], readings_missing: v.length * PER_DAY - n }]; }));
  const head = { unit: args.unit ? ids[0] : null, station: got[0].station || null, from, to, detail: daily ? "daily" : "5min", ...(w ? { start: w.start, end: w.end } : {}), units: Object.fromEntries(got.map((x) => [x.duid, about(x)])), ...(w ? {} : { whole_period: period }) };
  const defs = { ...OUTPUT_DEFS, from: "first day of the whole answer", to: "last day of the whole answer",
    out_mwh: "generated or discharged over the day, MWh: each reading counted for 5 minutes", used_mwh: "used over the day, by a load or a battery charging, or a generator's readings below zero, MWh", highest_mw: "the highest reading, MW", lowest_mw: "the lowest reading, MW; below zero, a battery charging or a generator taking power",
    whole_period: "each unit over the whole period asked (the same on every page): days, the days with readings, from first_day to last_day; readings_missing, the 5-minute readings those days lack (today's still to come among them)",
    method: `${MEASURED} ${PAST_FIGURES}${early.size ? " Those of the days in data_version's days_with_first_figures are as AEMO first published them." : ""}` };
  const shown = days.filter((d) => ids.some((k) => held[k].some(([x]) => x === d))), link = `${SITE_URL}/#${regs[0]}`;
  if (daily) {
    const rows = days.flatMap((d) => ids.map((k) => [d, k])).map(([d, k]) => [d, k, dayOf(k, d)]).filter(([, , v]) => v), pages = Math.max(1, Math.ceil(rows.length / UNIT_OUTPUT_ROWS));
    checkPage(page, pages);
    return { answer: { ...head, page, pages, next_page: page < pages ? page + 1 : null, rows: rows.slice((page - 1) * UNIT_OUTPUT_ROWS, page * UNIT_OUTPUT_ROWS).map(([d, k, { n, ...v }]) => ({ date: d, unit: k, ...v, ...(n < PER_DAY ? { readings: n } : {}) })) },
      definitions: { ...defs, rows: "a row for each day and unit with readings", readings: `given only where fewer than the day's ${PER_DAY} readings are held (today so far, or AEMO's records lack some): how many` }, page: link };
  }
  // A page is whole days: as many as fit.
  const columns = ["read_at", ...ids, ...(ids.length > 1 ? ["total"] : [])], a = w ? w.i0 : 0, b = w ? w.i1 : PER_DAY;
  const per = Math.max(1, Math.min(UNIT_OUTPUT_DAYS, Math.floor(UNIT_OUTPUT_BYTES / ((b - a) * (10 + 7 * (columns.length - 1)) + 120)))), pages = Math.max(1, Math.ceil(shown.length / per));
  checkPage(page, pages);
  const notes = new Set(), out = await Promise.all(shown.slice((page - 1) * per, page * per).map(async (d) => {
    const docs = await Promise.all(regs.map(async (r) => live[`${r}/${d}`] || await read(env, `units/output/${r}/${d}.json`, seen))), series = {};
    docs.forEach((f) => { if (f) { if (f.note && (f.provisional || ids.some((k) => f.units[k] && f.units[k].slice(a, b).some((x) => x == null)))) notes.add(`${d}: ${f.note}`); ids.forEach((k) => { if (f.units[k]) series[k] = f.units[k]; }); } });
    const at = (k, i) => (series[k] ? series[k][i] : null), list = [];
    for (let i = a; i < b; i += 1) if (ids.some((k) => at(k, i) != null)) list.push([readAt(i), ...ids.map((k) => at(k, i)), ...(ids.length > 1 ? [total(Object.fromEntries(Object.keys(series).map((k) => [k, at(k, i)])), Object.keys(series))] : [])]);
    return { date: d, energy_mwh: Object.fromEntries(Object.keys(series).map((k) => [k, energy(k, series[k].slice(a, b))])), readings: list };
  }));
  return { answer: { ...head, page, pages, next_page: page < pages ? page + 1 : null, ...(notes.size ? { notes: [...notes] } : {}), columns, days: out },
    definitions: { ...defs, columns: "what each value in a row of readings is, in order: read_at, then each unit's MW, then total", days: "the days on this page that have readings",
      total: "every unit with readings that day together, MW, with loads taken off; null where one of them has no reading", readings: "every 5 minutes; a time with no reading is left out",
      energy_mwh: w ? "MWh over the day's readings from start to end only, not the whole day: out, generated or discharged; used, by a load or a battery charging, or a generator's readings below zero; null where there are none" : OUTPUT_ENERGY,
      ...(w ? { start: "the time of day the readings start from, each day", end: "the time of day they go up to, each day; a reading taken then is in the next 5 minutes" } : {}) }, page: link };
}

// The two tools below go back to the start of AEMO's records on hand. A day its full records don't have yet is given as first published,
// and named in data_version (days_with_first_figures).
const LONG_FIRST_DAY = "2009-07-01";
function longDay(date, now) {
  const today = nemToday(now), d = date || today;
  if (d > today) throw new AskError(`${d} hasn't happened yet: today is ${today}, NEM time.`);
  if (d < LONG_FIRST_DAY) throw new AskError(`These figures go back to ${LONG_FIRST_DAY}.`);
  return d;
}
const isRecent = (d, now) => d >= RECENT_FROM && d >= addDays(nemToday(now), -RECENT_DAYS);

export const FREQUENCY_DAYS_PER_PAGE = 2;   // region-days a page of frequency prices holds (about 50 KB)
export const FREQUENCY_ROWS_PER_PAGE = 220;  // daily or monthly rows a page holds (about 50 KB)
// One region's day of the ten services' prices: from AEMO's full records (a file for each month), or for a day they don't hold in full
// yet, the figures as first published.
async function frequencyDay(env, r, d, seen, now) {
  const held = (p) => (p ? Array.from({ length: PER_DAY }, (_, i) => i).filter((i) => SERVICE_KEYS.some((k) => p[k][i] != null)) : []);
  const month = d === nemToday(now) ? null : await read(env, `frequency/${r}/${d.slice(0, 7)}.json`, seen), at = month ? daysBetween(month.first_day, d) * PER_DAY : 0;
  const full = month && at < month.days * PER_DAY ? Object.fromEntries(SERVICE_KEYS.map((k) => [k, month.prices[k].slice(at, at + PER_DAY)])) : null, have = held(full);
  if (have.length < PER_DAY && isRecent(d, now)) {
    const f = await read(env, `live/frequency/${r}/${d}.json`, seen), got = held(f && f.prices);
    if (got.length > have.length) { seen.first.add(d); return { prices: f.prices, held: got }; }
  }
  return { prices: full, held: have };
}
tool("frequency_prices", "Frequency service prices",
  "The price of each of the ten frequency services AEMO buys to keep the grid at 50 hertz (raise and lower: 1 second, 6 second, 60 second, "
  + "5 minute and regulation), one region, several or all five, from July 2009 to a few minutes ago. Every 5 minutes by default, for a day (date; "
  + "today so far if none is given) or a period (from and to), paged: two regions' days a page. detail: daily or monthly gives each service's average and "
  + "highest price for each day or month instead: best for long periods. The 1 second services' prices are on hand from August 2024.",
  { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
    date: { type: "string", description: "Optional: one day, YYYY-MM-DD (NEM time). Defaults to today so far." },
    from: { type: "string", description: "Optional instead of date: first day (YYYY-MM-DD) or month (YYYY-MM) of a period." },
    to: { type: "string", description: "Optional: last day (YYYY-MM-DD) or month (YYYY-MM). Defaults to the same as from." },
    detail: { type: "string", enum: ["5min", "daily", "monthly"], description: "Optional: 5min (the default) for every 5-minute price, or daily or monthly for a row for each day or month." },
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  [], async (env, args, seen, now) => {
    const regs = regionList(args.region), today = nemToday(now), page = args.page || 1, detail = args.detail || "5min", names = regs.map((r) => REGIONS[r]);
    const period = args.from != null, whole = (d, end) => (isMonth(d) ? (end ? lastOfMonth(d) : `${d}-01`) : d);
    const from = period ? whole(args.from, false) : args.date || today, to = period ? whole(args.to || args.from, true) : from;
    if (from > to) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
    if (!period) longDay(from, now); else if (from > today || to < LONG_FIRST_DAY) longDay(from > today ? from : to, now);
    const a = from < LONG_FIRST_DAY ? LONG_FIRST_DAY : from, b = to > today ? today : to, dates = Array.from({ length: daysBetween(a, b) + 1 }, (_, i) => addDays(a, i));
    const defs = { raise: "services that lift the frequency when it falls: more power, or less use", lower: "services that bring it down when it rises",
      regulation: "small corrections made all the time; the others stand ready for a sudden change and act within the time in their name",
      prices: "$ for each MW of the service, for an hour, as AEMO's dispatch set it for the region; " + TO_THE_CENT + ". null: no price in AEMO's records. The 1 second services began on 9 October 2023, and AEMO's monthly records have their prices from 1 August 2024" };
    if (detail !== "5min") {
      const byDay = detail === "daily", quiet = { t: seen.t, gen: seen.gen, ctx: seen.ctx, now, push() {} };
      // The newest day the yearly files hold: AEMO's full records are about two days behind.
      const ends = b >= addDays(today, -40) ? (await Promise.all([+b.slice(0, 4) - 1, +b.slice(0, 4)].map((y) => read(env, `frequency/${regs[0]}/${y}.json`, quiet)))).flatMap((d) => (d ? [d.dates[d.dates.length - 1]] : [])) : [b];
      const newest = ends.length ? ends[ends.length - 1] : null, mine = dates.filter((d) => newest && d <= newest);
      if (!mine.length) throw new AskError(`No daily figures for ${a} yet: they come from AEMO's full records, about two days behind${newest ? ` (the newest day on hand is ${newest})` : ""}. Leave out detail for the 5-minute prices.`);
      const roll = (list, label, name, all) => {
        if (all) return { period: label, region: name, skip: true };   // each region has its own prices: there is none for the whole NEM
        const average = [], highest = [];
        for (const k of SERVICE_KEYS) {
          let n = 0, total = 0, top = null;
          for (const { doc, i } of list) { const held = doc.held[k][i]; if (held) { n += held; total += doc.average[k][i] * held; if (top == null || doc.highest[k][i] > top) top = doc.highest[k][i]; } }
          average.push(n ? r2(total / n) : null); highest.push(r2(top));
        }
        return { period: label, region: name, days: list.length, average, highest };
      };
      const got = await yearlyRows(env, seen, { regs, dates: mine, byDay, page, rowsPerPage: FREQUENCY_ROWS_PER_PAGE, file: (r, y) => `frequency/${r}/${y}.json`, roll,
        dayOf: (doc, i) => ({ date: doc.dates[i], doc, i }) });
      const rows = got.rows.filter((x) => !x.skip);
      if (!rows.length && got.pages === 1) throw new AskError(`AEMO's records on hand have no frequency service prices from ${a} to ${b}.`);
      return {
        answer: { regions: names, detail, from: a, to: mine[mine.length - 1], page, pages: got.pages, next_page: page < got.pages ? page + 1 : null, services: SERVICE_KEYS,
          whole_period: got.whole && got.whole.filter((x) => !x.skip), ...(got.note ? { whole_period_note: got.note } : {}), rows_by: byDay ? "day" : "month", rows },
        definitions: { ...PAGE_DEFS, ...defs, to: "last day of the whole answer: AEMO's full records are about two days behind, and the 5-minute detail has the days since", services: "the ten services, in the order of each row's figures",
          period: "the day or month the row covers", days: "days with prices in the row; a day or month AEMO's records lack has no row", average: "each service's plain average 5-minute price over the row's prices on hand, $/MW for an hour, in the order of services; null where it has none. The 1 second services' prices are on hand only from 1 August 2024, so over a period from before then theirs cover fewer days than the others'",
          highest: "each service's highest 5-minute price in the row", rows: "a row for each day or month and region on this page, by date then region", whole_period: "each region's figures over the whole period asked (the same on every page); null where it is too long to add up in one answer",
          whole_period_note: "why the whole period isn't added up in this answer" },
        page: `${SITE_URL}/#${regs[0]}`,
      };
    }
    const all = dates.length * regs.length, pages = Math.ceil(all / FREQUENCY_DAYS_PER_PAGE);
    checkPage(page, pages);
    const mine = Array.from({ length: Math.min(FREQUENCY_DAYS_PER_PAGE, all - (page - 1) * FREQUENCY_DAYS_PER_PAGE) }, (_, i) => (page - 1) * FREQUENCY_DAYS_PER_PAGE + i).map((i) => [dates[Math.floor(i / regs.length)], regs[i % regs.length]]);
    const docs = await Promise.all(mine.map(([d, r]) => frequencyDay(env, r, d, seen, now)));
    const days = docs.map(({ prices, held }, n) => {
      const [date, r] = mine[n];
      if (!held.length) return { region: REGIONS[r], date, newest: null, average: null, highest: null, intervals: [] };
      const vals = (k) => prices[k].filter((v) => v != null), each = (f) => Object.fromEntries(SERVICE_KEYS.map((k) => [k, vals(k).length ? f(vals(k)) : null]));
      return { region: REGIONS[r], date, newest: ending(held[held.length - 1]), average: each((v) => r2(sum(v) / v.length)), highest: each((v) => r2(Math.max(...v))),
        intervals: held.map((i) => [ending(i), ...SERVICE_KEYS.map((k) => r2(prices[k][i]))]) };
    });
    if (!period && !days.some((d) => d.intervals.length)) throw new AskError(isRecent(from, now) ? `No frequency service prices on hand for ${from} yet.` : `AEMO's records on hand have no frequency service prices for ${from}.`);
    return {
      answer: { regions: names, ...(period ? { detail, from: a, to: b } : { date: from, so_far: from === today }), page, pages, next_page: page < pages ? page + 1 : null, columns: ["interval_ending", ...SERVICE_KEYS], days },
      definitions: { ...(period ? PAGE_DEFS : {}), ...defs, columns: "what each number in a row of intervals is, in order: the time the 5 minutes ends, then each service's price",
        average: "the plain average of the day's intervals held", highest: "the day's highest price", newest: "the end of the newest interval held" },
      page: `${SITE_URL}/#${mine[0][1]}`,
    };
  });

export const LIMIT_ROWS_PER_PAGE = 600;   // binding limits a page holds (about 50 KB)
// A day's binding limits: AEMO's full records of it (scripts/display/constraints.py) where they are on hand, else the figures as first published.
async function limitsOf(env, date, seen, now) {
  const full = date === nemToday(now) ? null : await read(env, `constraints/${date}.json`, seen), count = (d) => (d ? d.intervals.filter((x) => x && x.length).length : 0);
  if (count(full) < PER_DAY && isRecent(date, now)) {
    const first = await read(env, `live/limits/${date}.json`, seen);
    if (count(first) > count(full)) { seen.first.add(date); return { doc: first, first: true }; }
  }
  // Where nothing was violated a row stops at what was dispatched, or before it where AEMO's records don't have it.
  return { doc: full && { ...full, intervals: full.intervals.map((rows) => (rows && rows.length ? rows.map(([c, mv, limit = null, dispatched = null, over = 0]) => [c, mv, limit, dispatched, over]) : null)) }, first: false };
}
const PENALTY_NOTE = "One in the hundreds of thousands or more is the penalty AEMO's dispatch puts on breaking a limit, not a price anyone pays, and a few of those can swing an average";
const wholeNem = (v) => /^(?:the |whole )?nem$|^all$|^national$/i.test(String(v).trim());
// How often each limit bound over whole months (scripts/display/more/limit_months.py).
const LIMIT_MONTHS = 24, LIMITS_LISTED = 60;
async function limitMonths(env, args, seen, now) {
  const today = nemToday(now), from = args.from || args.to, to = args.to || args.from;
  if (args.date != null || args.start != null || args.end != null) throw new AskError("from and to are for whole months; date, start and end are for one day.");
  if (![from, to].every((m) => isMonth(m)) || from > to) throw new AskError("Give from and to as months, YYYY-MM, with from no later than to.");
  const months = monthsFrom(from, to > today.slice(0, 7) ? today.slice(0, 7) : to);
  if (months.length > LIMIT_MONTHS) throw new AskError(`Ask for up to ${LIMIT_MONTHS} months at a time.`);
  const docs = (await Promise.all(months.map((m) => read(env, `limits/${m}.json`, seen)))).filter(Boolean), r = args.region == null || wholeNem(args.region) ? null : region(args.region);
  if (!docs.length) throw new AskError(`No binding limits on hand for ${from}${to === from ? "" : ` to ${to}`}: they run from July 2009.`);
  const words = String(args.constraint || "").trim().toLowerCase(), sums = new Map(), held = sum(docs.map((d) => d.intervals)), units = await read(env, "bids/units.json", seen);
  const unitRegion = unitRegions(units && units.units), found = new Map(), nowhere = new Set();
  const about = (code, description) => { const k = `${code}\n${description || ""}`; if (!found.has(k)) found.set(k, statesOf(code, description, unitRegion)); return found.get(k); };
  for (const d of docs) for (const [code, description, type, reason, n, days, total, top, at, broken] of d.constraints) {
    const service = type === "FCAS" || /^F_/.test(code) || /\bfor constraint F_/.test(description || ""), states = service ? [] : about(code, description);
    if (words && ![code, description, reason].some((v) => String(v || "").toLowerCase().includes(words))) continue;
    if (!service && !states.length) nowhere.add(code);
    if (r && !states.includes(r)) continue;
    const x = sums.get(code) || { n: 0, days: 0, sum: 0, top: 0, at: null, broken: 0 };
    x.n += n; x.days += days; x.sum += total; x.broken += broken;
    if (x.at == null || Math.abs(top) > Math.abs(x.top)) { x.top = top; x.at = at; }
    sums.set(code, { ...x, states, description, limit_type: service ? "frequency service" : type, reason });
  }
  if (!sums.size) throw new AskError(`No limit${words ? ` with "${String(args.constraint).trim().slice(0, 60)}" in its code or AEMO's description` : ""}${r ? ` that AEMO's code puts in ${REGIONS[r]}` : ""} was binding then.`);
  // A code that is only a unit's own, with no words from AEMO, holds that unit by itself: it isn't the network's, so it doesn't rank with those.
  const alone = (code, x) => !words && !x.description && /^\$/.test(code) && !!unitRegion(code.slice(1)), ranked = [...sums].sort((a, b) => b[1].n - a[1].n || (a[0] < b[0] ? -1 : 1)), services = words || r ? [] : ranked.filter(([, x]) => x.limit_type === "frequency service"), list = ranked.filter(([c, x]) => !alone(c, x) && !(services.length && x.limit_type === "frequency service")), single = ranked.filter(([c, x]) => alone(c, x)), last = docs.map((d) => d.last_day).sort().pop();
  return { answer: { from: `${docs[0].month}-01`, to: last, ...(r ? { region: REGIONS[r], limits_are: "the network limits AEMO's codes put in that state, with those on flows between it and the next one; frequency services left out", ...(nowhere.size ? { in_no_state: nowhere.size } : {}) } : {}), constraint: args.constraint || null, intervals_held: held, found: list.length, ...(services.length ? { frequency_service_limits: { found: services.length, most_often_binding: services.slice(0, 5).map(([c, x]) => ({ constraint: c, description: x.description, hours_binding: r1(x.n / 12) })) } } : {}), ...(single.length ? { limits_on_one_unit: { found: single.length, most_often_binding: single.slice(0, 3).map(([c, x]) => ({ unit: c.slice(1), hours_binding: r1(x.n / 12) })) } } : {}),
      constraints: list.slice(0, LIMITS_LISTED).map(([code, x]) => ({ constraint: code, ...(x.states.length ? { states: x.states.map((k) => REGIONS[k]) } : {}), description: x.description, ...(/^L_PEC/.test(code) ? { what_it_is: "how flows split round the loop EnergyConnect closes, not a line at its limit" } : {}), limit_type: x.limit_type, reason: x.reason, hours_binding: r1(x.n / 12), share_of_time_pct: r1((100 * x.n) / held), days: x.days, average_marginal_value: r2(x.sum / x.n), largest_marginal_value: x.top, largest_at: x.at, intervals_violated: x.broken })) },
    definitions: { constraint: "AEMO's code for the constraint equation", frequency_service_limits: "limits on the frequency services, which bind most of the time as a matter of course: counted here and not ranked with the network's", what_it_is: "given where AEMO's words alone would mislead", limits_on_one_unit: "limits whose code is a unit's own and that AEMO gives no words for: they hold that unit alone, not the network, so they are counted here and not ranked with the rest", states: "the state its code puts it in, by AEMO's naming rules, or both states for a limit on the flow between two; for one made in AEMO's control room or from a unit's offer, the unit's or the interconnector's; left out for a frequency service and where AEMO names no state", in_no_state: "how many more limits bound that AEMO's code and words put in no state: leave out region to see them", description: "AEMO's own words for it, as of the last month it bound", hours_binding: "hours it was binding or broken", share_of_time_pct: "as a percentage of the intervals held", days: "days it bound on",
      average_marginal_value: `over the time it bound, $/MWh: how much the cost of dispatch would change with one more MW of the limit. ${PENALTY_NOTE}`, largest_marginal_value: `furthest from zero, $/MWh. ${PENALTY_NOTE}`, largest_at: "the end of that interval", intervals_violated: "5-minute intervals it was broken in", found: `how many limits bound; up to ${LIMITS_LISTED} are listed, the most often binding first`, intervals_held: "5-minute intervals with a binding limit on record", to: "the last day counted" },
    words: "This shows which limits were binding, as AEMO records them. It says nothing about why.", page: `${SITE_URL}/links` };
}
tool("network_limits", "Binding network limits",
  "The limits that were binding in AEMO's dispatch in each 5-minute interval of a day, from July 2009 to a few minutes ago: on lines, interconnectors, groups of "
  + "units and frequency services. Each has its marginal value (how much the cost of dispatch would change with one more MW of the limit), "
  + "the limit, what was dispatched against it and how far it was broken, with AEMO's own words for it. A day at a time; today so far by "
  + "default. Paged. detail: constraints gives one row a constraint for the day instead: how often it bound and its marginal values. For the limits "
  + "that bound most over up to 24 months, give from and to as YYYY-MM, for one state if you name it. For how often an interconnector was at its limit, use interconnector_flows.",
  { date: { type: "string", description: "Optional: the day, YYYY-MM-DD (NEM time), from 2009-07-01. Defaults to today so far." },
    start: { type: "string", description: "Optional: from this time, HH:MM NEM time." }, end: { type: "string", description: "Optional: to this time, HH:MM NEM time." },
    constraint: { type: "string", description: "Optional: only constraints with this in their code or AEMO's description, for example Heywood, Murraylink, QNI or a station." },
    from: { type: "string", description: "Optional, instead of date: the first month, YYYY-MM, for how often each limit bound over whole months." }, to: { type: "string", description: "Optional: the last month, YYYY-MM. Defaults to from." },
    region: { type: "string", description: "Optional, with from: only the network limits in this state (nsw, qld, sa, tas or vic) by AEMO's codes for them, with those on flows between it and the next one; frequency services are left out. nem, or leaving it out, gives every limit." },
    detail: { type: "string", enum: ["5min", "constraints"], description: "Optional: 5min (the default) for every interval, or constraints for one row a constraint." },
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  [], async (env, args, seen, now) => {
    if (args.from != null || args.to != null) return limitMonths(env, args, seen, now);
    if (args.region != null && !wholeNem(args.region)) throw new AskError("region goes with from: whole months (YYYY-MM). For a day, use constraint.");
    if (args.date != null && !isDay(args.date)) throw new AskError("Give the date as YYYY-MM-DD.");
    const date = longDay(args.date, now), f = args.start == null ? 0 : clock(args.start), t = args.end == null ? 1440 : clock(args.end);
    if (f == null || t == null || t <= f) throw new AskError("Give start and end as HH:MM, NEM time, with start before end; for example 16:00 and 18:00.");
    const { doc: d, first } = await limitsOf(env, date, seen, now);
    if (!d) throw new AskError(isRecent(date, now) ? `No binding limits on hand for ${date} yet.` : `AEMO's records on hand have no binding limits for ${date}.`);
    const words = String(args.constraint || "").trim().toLowerCase();
    const want = d.constraints.map((c) => !words || c.some((v) => String(v || "").toLowerCase().includes(words)));
    const held = [];
    d.intervals.forEach((rows, i) => { if (rows && i * 5 >= f && (i + 1) * 5 <= t) held.push([i, rows.filter(([c]) => want[c])]); });
    const later = new Set(d.later_words || []), about = (c) => ({ description: d.constraints[c][1], limit_type: d.constraints[c][2], reason: d.constraints[c][3], ...(later.has(d.constraints[c][0]) ? { words_from_later: true } : {}) });
    if (words && !want.some(Boolean)) throw new AskError(`No limit with "${String(args.constraint).trim().slice(0, 60)}" in its code or AEMO's description was binding ${date === nemToday(now) ? "today so far" : `on ${date}`}.`);
    // A constraint AEMO changed during the day is in the file once for each version: one entry here, the last version's words and the others'.
    const versions = new Map();
    d.constraints.forEach(([code], c) => { if (!versions.has(code)) versions.set(code, []); versions.get(code).push(c); });
    const aboutCode = (code) => { const v = versions.get(code), last = v[v.length - 1], others = [...new Set(v.map((c) => d.constraints[c][1]))].filter((x) => x && x !== d.constraints[last][1]); return { ...about(last), ...(others.length ? { other_words: others } : {}) }; };
    const page = args.page || 1, common = { date, so_far: date === nemToday(now), start: args.start || null, end: args.end || null, constraint: args.constraint || null, intervals_held: held.length };
    const check = (pages) => { checkPage(page, pages); return { page, pages, next_page: page < pages ? page + 1 : null }; };
    const defs = { constraint: "AEMO's code for the constraint equation", description: `AEMO's own words for it${first ? "; null for one newer than the descriptions on hand" : ", from the version in force that day or the nearest one on hand; null where there are none"}`, words_from_later: "true where the version in force that day isn't in the records on hand, so its description, limit type and reason are a later version's", limit_type: "AEMO's kind of limit", reason: "AEMO's reason for the constraint equation, in its words",
      marginal_value: "$/MWh: how much the cost of dispatch would change with one more MW of the limit; not zero only when the limit is binding. One in the hundreds of thousands or more is the penalty AEMO's dispatch puts on breaking a limit, not a price anyone pays", limit: "the limit, in the constraint's units, usually MW",
      dispatched: `what was dispatched against it, in the same units${first ? "" : "; null where AEMO's records don't have it, as before November 2010"}`, other_words: "for a constraint AEMO changed during the day: its words for the other versions, which can name another figure; the limit in each row is the one that applied", violated_by: "how far the limit was broken: above zero, over a limit it had to stay under; below zero, short of one it had to reach; 0 if it wasn't",
      intervals_held: `how many 5-minute intervals of the time asked for ${first ? "are on hand" : "have a binding limit on record; any others aren't listed"}` };
    const NOTE = { words: "This shows which limits were binding, as AEMO records them. It says nothing about why.", page: `${SITE_URL}/links` };
    if (args.detail === "constraints") {
      const sums = new Map();
      for (const [i, rows] of held) for (const [c, mv, , , vio] of rows) { const code = d.constraints[c][0], x = sums.get(code) || { n: 0, sum: 0, top: 0, at: null, vio: 0 }; x.n += 1; x.sum += mv || 0; if (Math.abs(mv || 0) > Math.abs(x.top)) { x.top = mv; x.at = i; } if (vio) x.vio += 1; sums.set(code, x); }
      const list = [...sums].sort((a, b) => b[1].n - a[1].n || (a[0] < b[0] ? -1 : 1)), per = 130, p = check(Math.max(1, Math.ceil(list.length / per)));
      return { answer: { ...common, ...p, found: list.length, constraints: list.slice((page - 1) * per, page * per).map(([code, x]) => ({ constraint: code, ...aboutCode(code), intervals_binding: x.n, average_marginal_value: r2(x.sum / x.n),
        largest_marginal_value: x.top, largest_at: x.at == null ? null : ending(x.at), intervals_violated: x.vio })) },
      definitions: { ...defs, intervals_binding: "5-minute intervals it was binding or broken, of those held", average_marginal_value: `over those intervals, $/MWh. ${PENALTY_NOTE}`, largest_marginal_value: `furthest from zero, $/MWh. ${PENALTY_NOTE}`, largest_at: "the end of that interval", intervals_violated: "intervals it was broken" }, ...NOTE };
    }
    const pagesOf = [[]];
    let n = 0;
    for (const x of held) { if (n && n + x[1].length > LIMIT_ROWS_PER_PAGE) { pagesOf.push([]); n = 0; } pagesOf[pagesOf.length - 1].push(x); n += x[1].length; }
    const p = check(pagesOf.length), mine = pagesOf[page - 1], used = [...new Set(mine.flatMap(([, rows]) => rows.map(([c]) => d.constraints[c][0])))];
    return { answer: { ...common, ...p, columns: ["constraint", "marginal_value", "limit", "dispatched", "violated_by"], intervals: mine.map(([i, rows]) => ({ interval_ending: ending(i), limits: rows.map(([c, ...rest]) => [d.constraints[c][0], ...rest]) })),
      constraints: Object.fromEntries(used.map((code) => [code, aboutCode(code)])) },
    definitions: { ...defs, columns: "what each value in a row of limits is, in order", intervals: "each 5-minute interval, the largest marginal value first", constraints: "AEMO's words for each constraint on this page" }, ...NOTE };
  });

tool("price_forecast", "AEMO's price forecast",
  "AEMO's own forecast of what comes next: each region's wholesale price, demand, net imports, wind farm and solar farm output and rooftop solar for every "
  + "half hour from now to 4 am tomorrow, or once AEMO has tomorrow's offers (about 12:30 pm) to 4 am the day after: 16 to 40 hours. One region, several or all five. AEMO runs it "
  + "every half hour on the offers companies have lodged by then, and prices can turn out far from it. For questions about tonight or "
  + "tomorrow. For what prices have been, use prices.",
  { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." } },
  [], async (env, args, seen, now) => {
    const regs = regionList(args.region), docs = await Promise.all(regs.map((r) => read(env, `live/forecast/${r}.json`, seen)));
    const clockNow = nemNow(now).toISOString().slice(0, 16), have = docs.filter(Boolean);
    const next = have.length ? have[0].interval_ends.findIndex((e) => e > clockNow) : -1;
    if (next < 0) throw new AskError("AEMO's price forecast isn't on hand right now. Please try again in half an hour.");
    const ends = have[0].interval_ends.slice(next), columns = ["price", "demand", "net_imports", "wind", "solar"];
    // Rooftop solar is another forecast, made at its own time: its column is there when one is on hand.
    const roof = (have.find((d) => d.rooftop_solar) || {}).rooftop_solar || null, roofHours = roof && Math.floor((Date.parse(`${clockNow}:00Z`) - Date.parse(`${roof.made_at}:00Z`)) / 3600000);
    const roofAt = (d, e) => (d.rooftop_solar ? d.rooftop_solar.mw[(Date.parse(`${e}:00Z`) - Date.parse(`${d.rooftop_solar.first_interval_end}:00Z`)) / 1800000] ?? null : null);
    const pick = (d, high) => { let k = -1; for (let i = next; i < d.price.length; i += 1) if (d.price[i] != null && (k < 0 || (high ? d.price[i] > d.price[k] : d.price[i] < d.price[k]))) k = i; return k < 0 ? null : { price: d.price[k], half_hour_ending: d.interval_ends[k] }; };
    const minutes = Math.round((Date.parse(`${clockNow}:00Z`) - Date.parse(`${have[0].made_at}:00Z`)) / 60000);
    const notes = [...(minutes > 90 ? [`AEMO's newest forecast on hand is ${Math.floor(minutes / 60)} hours old.`] : []),
      ...(!roof ? ["AEMO's rooftop solar forecast isn't on hand right now."] : roofHours >= 3 ? [`AEMO's newest rooftop solar forecast on hand is ${roofHours} hours old.`] : [])];
    return {
      answer: { made_at: have[0].made_at, minutes_old: minutes, ...(roof ? { rooftop_solar_made_at: roof.made_at } : {}), from: ends[0], to: ends[ends.length - 1], columns: ["half_hour_ending", ...columns, ...(roof ? ["rooftop_solar"] : [])],
        regions: regs.map((r, n) => (docs[n] ? { region: REGIONS[r], highest: pick(docs[n], true), lowest: pick(docs[n], false), half_hours: ends.map((e, i) => [e, ...columns.map((c) => docs[n][c][next + i]), ...(roof ? [roofAt(docs[n], e)] : [])]) }
          : { region: REGIONS[r], highest: null, lowest: null, half_hours: [] })),
        ...(notes.length ? { notes } : {}) },
      definitions: { made_at: "when AEMO made this forecast, NEM time; there's a new one about every half hour", minutes_old: "how long ago that was", from: "the end of the first half hour still to come", to: "the end of the last half hour forecast: 4 am, the end of a trading day",
        columns: "what each value in a row of half_hours is, in order: the time the half hour ends, then the forecasts for it; null where AEMO gives none", price: "$/MWh, wholesale", demand: "MW: AEMO's scheduled demand, which leaves out what rooftop solar and smaller generators supply",
        net_imports: "MW: above zero, power coming in from other regions; below zero, going out", wind: "MW from wind farms", solar: "MW from solar farms; rooftop solar isn't in it", highest: "the highest price forecast in the half hours still to come", lowest: "the lowest",
        ...(roof ? { rooftop_solar: "MW from rooftop solar: AEMO's average forecast, not its estimate of what the panels made. Demand already leaves it out", rooftop_solar_made_at: "when AEMO made the rooftop solar forecast, which is separate from the price forecast; also about every half hour" } : {}) },
      words: `This is ${FORECAST_LABEL}`, page: SITE_URL,
    };
  });

// Each state as AEMO's notices write it ("SA Region", "SA1", "South Australian"): whole words, however it was asked for.
const STATE_FORMS = { nsw: "nsw1?|n\\.s\\.w\\.?|new\\s+south\\s+wales", qld: "qld1?|queensland", sa: "sa1?|south\\s+australian?", tas: "tas1?|tasmanian?", vic: "vic1?|victorian?" };
const stateForm = (k, flags, beside = "") => new RegExp(`(?<![a-z0-9${beside}])(?:${STATE_FORMS[k]})(?![a-z0-9${beside}])`, flags);
// Whether a notice is about what was asked: any state named, in any form, and the rest of the words as they stand. A code with a state in it (VIC1-NSW1) is taken as it stands.
function noticeTest(about) {
  const asked = String(about || "").trim().toLowerCase(), states = Object.keys(STATE_FORMS).filter((k) => stateForm(k, "", "_-").test(asked));
  const rest = !states.length ? asked : states.reduce((w, k) => w.replace(stateForm(k, "g", "_-"), " , "), asked).replace(/\b(?:region|state)s?\b/g, " ").replace(/^(?:[\s,.;&/]|\b(?:in|for|of|at|the|and|or)\b)+|(?:[\s,.;&/]|\b(?:in|for|of|at|the|and|or)\b)+$/g, "").replace(/\s+/g, " ");
  const forms = states.map((k) => stateForm(k, "i")), parts = rest.split(/\s*,\s*/).filter(Boolean), whole = (v) => String(v || "").toLowerCase().replace(/\s+/g, " ");
  return { states, has: (x) => { const said = [x.type, x.type_words, x.reference, x.text]; return (!states.length || forms.some((f) => said.some((v) => f.test(String(v || ""))))) && (states.length ? parts : [rest.replace(/\s+/g, " ")]).every((w) => said.some((v) => whole(v).includes(w))); } };
}
export const NOTICES_PAGE_BYTES = 45000;   // the words of the notices a page holds, about
tool("market_notices", "AEMO's market notices",
  "The notices AEMO issues to the market, in its own words, a few minutes after each is made: low reserve, directions to generators, units "
  + "and lines out (for units' outages ahead, planned_outages), constraint changes, prices under review, market suspensions and so on. Newest first, in full. From 22 December 2026; "
  + "today and yesterday by default.",
  { from: { type: "string", description: "Optional: the first day, YYYY-MM-DD (NEM time). Defaults to yesterday, or to the same day as to if only to is given." },
    to: { type: "string", description: "Optional: the last day, YYYY-MM-DD. Defaults to today, or to the same day as from if that is earlier than yesterday." },
    about: { type: "string", description: "Optional: only notices with these words in their type, reference or text, for example RESERVE, a station, or a state in any form (SA, SA1 and South Australia find the same notices)." },
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  [], async (env, args, seen, now) => {
    const today = nemToday(now), yesterday = addDays(today, -1);
    const to = args.to || (args.from && args.from < yesterday ? args.from : today), from = args.from || (args.to ? args.to : yesterday);
    if (!isDay(from) || !isDay(to) || from > to) throw new AskError("Give from and to as YYYY-MM-DD, with from no later than to.");
    if (to < RECENT_FROM) throw new AskError(`Market notices are on hand from ${RECENT_FROM}.`);
    const days = dayList(from < RECENT_FROM ? RECENT_FROM : from, to > today ? today : to);
    if (days.length > 62) throw new AskError("Ask for at most 62 days at a time.");
    const docs = await Promise.all(days.map((d) => read(env, `live/notices/${d}.json`, seen)));
    const about = noticeTest(args.about);
    const all = docs.flatMap((d) => (d ? d.notices : [])).filter(about.has)
      .sort((a, b) => (a.created < b.created ? 1 : a.created > b.created ? -1 : b.id - a.id));
    // Pages by the length of the words, a notice never cut.
    const pagesOf = [[]];
    let size = 0;
    for (const x of all) { const n = String(x.text || "").length + 200; if (size && size + n > NOTICES_PAGE_BYTES) { pagesOf.push([]); size = 0; } pagesOf[pagesOf.length - 1].push(x); size += n; }
    const page = args.page || 1, pages = pagesOf.length;
    if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`);
    return {
      answer: { from: days[0], to: days[days.length - 1], about: args.about || null, found: all.length, on_hand: `Notices are on hand from ${RECENT_FROM}: one made before then, such as a direction, could still apply and wouldn't be here.`,
        page, pages, next_page: page < pages ? page + 1 : null, notices: pagesOf[page - 1] },
      definitions: { notices: "each notice, newest first", id: "AEMO's notice number", created: "when AEMO made it, NEM time", type: "AEMO's type for it", type_words: "AEMO's description of the type",
        reference: "AEMO's one-line reference", text: "the notice in full, in AEMO's words", found: "how many notices match from the first day to the last, over all pages", on_hand: "how far back the notices go",
        ...(about.states.length ? { about: `the words asked for; ${about.states.map((k) => REGIONS[k]).join(" or ")} is found however AEMO wrote it, such as ${about.states[0].toUpperCase()}, ${about.states[0].toUpperCase()}1 or ${REGIONS[about.states[0]]}` } : {}) },
      page: `${SITE_URL}/developers`,
    };
  });

// What a page of rebids holds, about 60 KB: a set number of offers, so only the page asked for is built. A unit's own offers differ
// a great deal in length, so its pages hold offers until the runs of intervals they list (each offer's words count as REBID_WORDS runs)
// reach REBID_RUNS_PER_PAGE, an offer never cut. counts: units a page.
export const REBIDS_PER_PAGE = 150, REBID_RUNS_PER_PAGE = 900, REBID_WORDS = 5, REBID_UNITS_PER_PAGE = 200;
// Past days come from AEMO's monthly archive (scripts/display/more/past_rebids.py), a file a region a day; new days from its next-morning file,
// listed in rebids/index.json. The archive's days, first and last, and how many between them it lacks (20 October 2025); the days after its last
// and before the first new one aren't on hand.
const REBIDS_PAST = { first: "2009-07-01", last: "2026-11-30", missing: 1 };
const newRebidDays = (ix) => ((ix && ix.trading_days) || []).filter((d) => d > REBIDS_PAST.last).sort();
const PAST_REBIDS_NOTE = "For past days the record has no MW by band for each interval; unit_bids has the final offers.";
const REBID_KINDS = { P: "plant or physical change", A: "AEMO forecast or dispatch change", F: "financial or commercial change", E: "to address an error" };
const tradingEnd = (p) => ending((p * 5 + 240 - 5) % 1440 / 5);   // interval 1 to 288 of a trading day, the 5 minutes ending 04:05 to 04:00
tool("rebids", "Every bid and rebid lodged for a day",
  "Every offer companies lodged for a trading day (4 am to 4 am, NEM time), in the order lodged: daily offers and every rebid after them, "
  + "with the time, the unit, the reason the company stated, the unit's ten band prices and what the offer changed. For one unit, in full: "
  + "each run of 5-minute intervals changed, with the new maximum availability and MW in each band. For a region, a company or everything, a row an "
  + "offer: how many intervals it changed, the first and last, and the largest change in availability. Every trading day from 1 July 2009, except "
  + "20 October 2025 and 1 to 21 December 2026; each new day's arrive by about 7 am the next morning. For days before 22 December 2026 one unit's "
  + "offers are a row each too, without MW by band, and what an offer changed is on hand for most days to May 2016 and a few months since, otherwise "
  + "null. Paged. For the final offers only, use unit_bids or bid_stack.",
  { date: { type: "string", description: "Optional: the trading day, YYYY-MM-DD, which runs from 4 am to 4 am the next day. Defaults to the newest on hand." },
    unit: { type: "string", description: "Optional: AEMO's unit code, for example ER01, for its offers in full. Find codes with search." },
    region: { type: "string", description: "Optional: only this region, for example South Australia or SA. Defaults to all five." },
    company: { type: "string", description: "Optional: only units with this in their company or station name." },
    start: { type: "string", description: "Optional: only offers lodged from this time, HH:MM NEM time on the trading day (00:00 to 03:59 is the next morning). Without it, offers lodged on earlier days are included." },
    end: { type: "string", description: "Optional: only offers lodged up to this time, HH:MM, on the same rule." },
    from: { type: "string", description: "Optional: the same as start (its earlier name)." },
    to: { type: "string", description: "Optional: the same as end (its earlier name)." },
    category: { type: "string", enum: Object.keys(REBID_KINDS), description: `Optional: only rebids with this category: ${Object.entries(REBID_KINDS).map(([k, v]) => `${k} (${v})`).join(", ")}.` },
    detail: { type: "string", enum: ["offers", "counts"], description: "Optional: offers (the default), or counts for how many offers and rebids each unit lodged, by category." },
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  [], async (env, args, seen) => {
    const days = newRebidDays(await read(env, "rebids/index.json", seen)), newest = days.length ? days[days.length - 1] : REBIDS_PAST.last;
    const day = args.date == null ? newest : args.date;
    if (!isDay(day)) throw new AskError("Give the date as YYYY-MM-DD.");
    if (day < REBIDS_PAST.first) throw new AskError(`Rebids are on hand from the trading day of ${REBIDS_PAST.first}.`);
    if (day > REBIDS_PAST.last && !days.includes(day)) throw new AskError(days.length && day < days[0] ? `Rebids aren't on hand for the trading days from ${addDays(REBIDS_PAST.last, 1)} to ${addDays(days[0], -1)}: they come from AEMO's monthly archive, which runs to ${REBIDS_PAST.last} here.`
      : `No rebids on hand for the trading day of ${day}. The newest is ${newest}; each day's arrive by about 7 am the next morning.`);
    const at = (v, name) => { if (v == null) return null; const t = clock(v); if (t == null) throw new AskError(`Give ${name} as HH:MM, NEM time; for example 16:00.`); const m = t % 1440; return `${m < 240 ? addDays(day, 1) : day}T${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`; };
    const lo = args.start != null ? at(args.start, "start") : at(args.from, "from"), hi = args.end != null ? at(args.end, "end") : at(args.to, "to");
    if (lo && hi && hi < lo) throw new AskError("Give start no later than end; a trading day runs from 04:00 to 03:59 the next morning.");
    const lodged = (t) => (!lo || t >= lo) && (!hi || t.slice(0, 16) <= hi), page = args.page || 1;
    const NOTE = { words: "This shows what each company lodged and the reason it stated, as AEMO records them. It says nothing about why.", page: `${SITE_URL}/bids` };
    const defs = { trading_day: "4 am to 4 am, NEM time", lodged: "when AEMO received it, NEM time", kind: "daily: an offer for the trading day as a whole; rebid: a change to it", reason: "the reason the company stated to AEMO, in its own words; null where it gave none",
      category: `the category the company gave: ${Object.entries(REBID_KINDS).map(([k, v]) => `${k}, ${v}`).join("; ")}`, event_time: "as the company gave it", aware_time: "when the company said it became aware, as given", decision_time: "when the company said it decided, as given",
      also_changed: "what else the offer changed, other than MW by band", found: "how many offers match, over all pages", band_prices: "the unit's ten band prices, $/MWh, by direction (GEN offers to generate; LOAD bids to consume), as offered, before AEMO's loss factors; for days before 22 December 2026, those of the unit's last offer for the day" };
    const COMPARED = "An offer is compared with the unit's offer before it for the same trading day, over the intervals that start after it was lodged. AEMO's rules fix band prices for the day, so a rebid moves MW between bands";
    const COMPARED_PAST = "An offer is compared with the unit's offer before it for the same trading day, over the whole day, intervals already past when it was lodged included";
    const pageOf = (found, pages) => { checkPage(page, pages); return { found, page, pages, next_page: page < pages ? page + 1 : null }; };
    const asked = { trading_day: day, lodged_from: args.start || args.from || null, lodged_to: args.end || args.to || null, category: args.category || null };
    // One unit's offers in full are in a file of its own. Past days have none: its offers there are rows of its region's file.
    const past = day <= REBIDS_PAST.last;
    let own = null;
    if (args.unit && args.detail !== "counts") {
      const units = await read(env, "bids/units.json", seen), sl = args.unit.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""), info = units && units.units[sl];
      if (!info) throw new AskError(`No unit "${args.unit}". Use search to find a unit's code.`);
      own = { info, f: past ? null : await read(env, `rebids/unit/${sl}/${day}.json`, seen) };
      if (!past && !own.f) throw new AskError(`${info.duid} lodged no offers for the trading day of ${day}. An earlier offer can stay in force: unit_bids has the unit's final bid for the day, if it had one.`);
    }
    if (own && own.f) {
      const { info, f } = own;
      const several = Object.values(f.prices).some((p) => p.length > 1);
      const list = f.offers.filter((o) => lodged(o.at) && (!args.category || o.category === args.category)), dirs = Object.keys(f.prices), starts = [0];
      let n = 0;
      list.forEach((o, i) => { const k = dirs.reduce((x, d) => x + (o[d] ? o[d].changed.length : 0), REBID_WORDS); if (n && n + k > REBID_RUNS_PER_PAGE) { starts.push(i); n = 0; } n += k; });
      const p = pageOf(list.length, starts.length);
      const mine = list.slice(starts[page - 1], starts[page]).map((o) => ({ lodged: o.at, kind: o.kind.toLowerCase(), category: o.category || null, reason: o.reason || null,
        ...(o.event ? { event_time: o.event } : {}), ...(o.aware ? { aware_time: o.aware } : {}), ...(o.decision ? { decision_time: o.decision } : {}),
        changed: Object.fromEntries(dirs.filter((d) => o[d]).map((d) => [d, o[d].changed.map(([a, b, mx, ...mw]) => [tradingEnd(a), tradingEnd(b), mx, Array.from({ length: 10 }, (_, k) => mw[k] || 0)])])),
        ...(several ? { band_prices_set: Object.fromEntries(dirs.filter((d) => o[d]).map((d) => [d, o[d].prices + 1])) } : {}), ...(o.also_changed ? { also_changed: o.also_changed } : {}) }));
      return { answer: { ...asked, unit: f.duid, station: f.station, region: REGIONS[RID[f.region]] || f.region, fuel: info.fuel || f.fuel, ...(info.fuel_detail ? { fuel_detail: info.fuel_detail } : {}), company: f.company, ...p,
        band_prices: several ? f.prices : Object.fromEntries(Object.entries(f.prices).map(([d, x]) => [d, x[0]])), changed_columns: ["first interval ending", "last interval ending", "max_availability", "mw_by_band"], offers: mine },
      definitions: { ...defs, offers: "each offer in the order lodged; the first is the day's opening offer, with every interval it covers", changed: `by direction, each run of intervals whose offer it changed: the ends of the first and last 5 minutes (00:05 to 04:00 are the next morning), the new maximum availability (MW) and the new MW in bands 1 to 10; empty where it changed nothing ahead. ${COMPARED}`,
        band_prices_set: "which of the sets in band_prices it used, from 1, by direction" }, ...NOTE };
    }
    // Only the page asked for is built: the offers that match are found in each region's file without parsing them (src/rebidrows.js).
    const regs = own ? [RID[own.info.region]] : regionList(args.region), docs = (await Promise.all(regs.map((r) => read(env, `rebids/region/${r}/${day}.json`, seen, openRows)))).filter(Boolean);
    const words = String(args.company || "").trim().toLowerCase(), code = own ? own.info.duid : String(args.unit || "").toUpperCase();
    if (past && !docs.length) throw new AskError(`No rebids on hand for the trading day of ${day}${day === "2025-10-20" ? ": the one day missing between July 2009 and November 2026" : ""}.`);
    const notRead = past && !own ? regs.filter((r) => !docs.some((d) => RID[d.region] === r)).map((r) => REGIONS[r]) : [];
    if (own && !docs.some((d) => d.units[code])) throw new AskError(`${code} lodged no offers for the trading day of ${day}. An earlier offer can stay in force: unit_bids has the unit's final bid for the day, if it had one.`);
    const said = past ? { ...NOTE, note: [PAST_REBIDS_NOTE, ...new Set(docs.map((d) => d.note).filter(Boolean)), ...(notRead.length ? [`Not on hand just now: ${notRead.join(", ")}.`] : [])].join(" ") } : NOTE;
    const about = (d, k) => { const u = d.units[k]; return { station: u.station, company: u.company, region: REGIONS[RID[d.region]] || d.region, fuel: u.fuel }; };
    const lists = docs.map((d) => {
      const units = words || code ? new Set(Object.keys(d.units).filter((k) => (!words || [d.units[k].company, d.units[k].station].some((v) => hasName(v, words))) && (!code || k === code))) : null;
      return [d, matching(d, { lo, hi, units, category: args.category || null })];
    });
    const found = lists.reduce((n, [, w]) => n + w.length, 0), where = { ...asked, regions: regs.map((r) => REGIONS[r]), company: args.company || null, unit: args.unit || null };
    if (args.detail === "counts") {
      const rows = [];
      for (const [d, w] of lists) {
        const by = {};
        for (const i of w) { const o = brief(d, i), x = (by[o.unit] = by[o.unit] || { offers: 0, rebids: 0, by_category: {} }); x.offers += 1; if (o.kind === "REBID") { x.rebids += 1; const c = o.category || "none given"; x.by_category[c] = (x.by_category[c] || 0) + 1; } }
        for (const [u, x] of Object.entries(by)) rows.push([u, x, d]);
      }
      rows.sort((a, b) => b[1].rebids - a[1].rebids || (a[0] < b[0] ? -1 : 1));
      const p = pageOf(rows.length, Math.max(1, Math.ceil(rows.length / REBID_UNITS_PER_PAGE)));
      const mine = rows.slice((page - 1) * REBID_UNITS_PER_PAGE, page * REBID_UNITS_PER_PAGE).map(([u, x, d]) => ({ unit: u, ...about(d, u), ...x }));
      return { answer: { ...where, ...p, offers_in_all: found, rebids_in_all: rows.reduce((n, x) => n + x[1].rebids, 0), units: mine },
        definitions: { ...defs, found: "how many units match, over all pages", offers: "offers lodged for the day, the daily one and every rebid", rebids: "of those, the rebids", by_category: `rebids by the category the company gave: ${Object.entries(REBID_KINDS).map(([k, v]) => `${k}, ${v}`).join("; ")}` }, ...said };
    }
    const p = pageOf(found, Math.max(1, Math.ceil(found / REBIDS_PER_PAGE))), units = {};
    const mine = inOrder(lists, (page - 1) * REBIDS_PER_PAGE, page * REBIDS_PER_PAGE).map(([d, o]) => {
      units[o[1]] = units[o[1]] || { ...about(d, o[1]), band_prices: d.units[o[1]].prices };
      return [o[0], o[1], o[2].toLowerCase(), o[3], o[4] == null ? null : d.reasons[o[4]], Object.fromEntries(o[5].map(([dr, n, a, b, mx]) => [dr, n == null ? null : n ? [n, a && tradingEnd(a), b && tradingEnd(b), mx] : [0]])), ...(o[6] ? [o[6]] : [])];
    });
    return { answer: { ...where, ...p, columns: ["lodged", "unit", "kind", "category", "reason", "changed", "also_changed"], offers: mine, units: Object.fromEntries(Object.keys(units).sort().map((u) => [u, units[u]])) },
      definitions: { ...defs, offers: "each offer in the order lodged, its values in the order of columns", changed: `by direction: how many 5-minute intervals it changed, the ends of the first and the last (00:05 to 04:00 are the next morning) and the largest change in maximum availability (MW; null for the day's first offer); ${past ? `[0] where it changed nothing; null where AEMO's record doesn't have it. ${COMPARED_PAST}` : `[0] where it changed nothing ahead. ${COMPARED}. Ask for the unit to see each interval's MW by band`}`,
        units: "each unit on this page" }, ...said };
  });

const PLACEHOLDERS = "AEMO Reserve Trader";   // the company AEMO lists for its own placeholder entries
const UNIT_REVENUE = "estimated market revenue, $: average output over each 5 minutes (the dispatch targets at its start and end, averaged) times the regional price "
  + "(before 1 October 2021, the half-hourly trading price), less what energy consumed cost; energy only, before loss factors, fees, frequency-service income and contracts; not a company's income";
tool("unit_history", "A unit or station over a period",
  "One unit, or every unit of a station, over a period of days or months, at full 5-minute detail by default: for each interval its "
  + "dispatch target, the regional price, its maximum availability and the MW offered in each of its ten bands, with each day's band prices; "
  + "paged (the first page in full, how many pages there are, and the page to ask for next). Summaries only if asked: detail: daily (energy "
  + "dispatched and consumed, hours running, at zero and consuming, average price received, estimated revenue, and how often and how much "
  + "it offered below $0) or monthly (adds capacity factor and capacity offered by price range). Any unit that bids: coal, gas and hydro, "
  + "wind farms, solar farms, batteries and loads. From July 2009 (March 2021 to July 2024 rebuilt from AEMO's record of every bid and rebid). For measured output, use unit_output; for one day's bids, unit_bids; for every rebid and its reason, rebids.",
  { unit: { type: "string", description: "AEMO's unit code, for example BARRON-1 or ER01 (or give station)." },
    station: { type: "string", description: "Optional instead of unit: part of a station's name, for every unit at that station." },
    from: { type: "string", description: "The first day (YYYY-MM-DD) or month (YYYY-MM)." },
    to: { type: "string", description: "Optional: the last day or month. Defaults to from (a whole month if from is a month)." },
    detail: { type: "string", enum: ["5min", "daily", "monthly"], description: "Optional: 5min (the default), or daily or monthly summaries." },
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  ["from"], async (env, args, seen) => {
    let from = args.from, to = args.to || args.from;
    if (isMonth(from)) from = `${from}-01`;
    if (isMonth(to)) to = lastOfMonth(to);
    if (!isDay(from) || !isDay(to) || from > to) throw new AskError("Give from and to as YYYY-MM-DD or YYYY-MM, with from no later than to.");
    const units = await unitsFor(env, args, seen);
    const st = await read(env, "status.json", seen);
    const newest = st && st.latest_day;
    if (newest && to > newest) to = newest;
    if (from > to) throw new AskError(`No complete days from ${from} yet: the newest is ${newest}.`);
    const detail = args.detail || "5min", page = Math.max(1, args.page || 1);
    const info = Object.fromEntries(units.map((x) => [x.duid, withDetail({ station: x.station, company: x.company, fuel: x.fuel, kind: kindName(x.type), region: REGIONS[RID[x.region]] || x.region }, x.fuel_detail)]));
    const head = { unit: args.unit ? units[0].duid : null, station: args.station ? units[0].station : (units[0].station || null), units: info, from, to, detail };
    const pager = (n, per) => { const pages = Math.max(1, Math.ceil(n / per)); if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`); return { pages, lo: (page - 1) * per, hi: page * per }; };
    const credit = { words: "This shows what was offered and dispatched, as AEMO records it. It says nothing about why.", page: `${SITE_URL}/bids` };
    if (detail === "monthly") {
      const months = monthsFrom(from.slice(0, 7), to.slice(0, 7));
      const blocks = []; for (const m of months) for (const x of units) blocks.push([m, x]);
      const { pages, lo, hi } = pager(blocks.length, UNIT_MONTHLY_ROWS);
      const mine = blocks.slice(lo, hi), files = {};
      await Promise.all([...new Set(mine.map(([m]) => m))].map(async (m) => { files[m] = await read(env, `bids/stats/${m}.json`, seen); }));
      let ranges = null;
      const rows = mine.map(([m, x]) => {
        const f = files[m]; if (f && f.ranges) ranges = f.ranges;
        const r = f && (f.units || []).find((y) => y.duid === x.duid);
        if (!r) return { month: m, unit: x.duid, on_hand: false };
        return { month: m, unit: x.duid, energy_mwh: r.energy_mwh, consumed_mwh: r.consumed_mwh, ran_pct: r.ran_pct, consumed_pct: r.consumed_pct, capacity_mw: r.capacity_mw,
          capacity_factor_pct: r.capacity_factor_pct, avg_price_received: r.avg_price_received, avg_price_paid: r.avg_price_paid, revenue: r.revenue, offered_mw_by_range: r.offered_mw, company: r.company };
      });
      const rebuiltHere = rows.some((x) => isRebuilt(x.month) && x.on_hand !== false);
      return { answer: { ...head, page, pages, next_page: page < pages ? page + 1 : null, price_ranges: ranges, ...(rebuiltHere ? { notes: [REBUILT_NOTE] } : {}), rows },
        definitions: { energy_mwh: "energy dispatched (dispatch target above zero, a twelfth of an hour an interval), MWh", consumed_mwh: "energy consumed (target below zero), MWh",
          ran_pct: "share of the month's intervals with a dispatch target of 1 MW or more, %", capacity_factor_pct: "energy dispatched over registered capacity for every hour of the month, %",
          avg_price_received: "estimated revenue from energy dispatched over that energy, $/MWh", revenue: UNIT_REVENUE,
          offered_mw_by_range: "average MW offered in each price range (price_ranges), within the unit's availability", on_hand: "false where the month's figures aren't on hand for the unit",
          company: "the participant AEMO listed for the unit at the end of the month" }, ...credit };
    }
    const days = dayList(from, to);
    const blocks = []; for (const d of days) for (const x of units) blocks.push([d, x]);
    const { pages, lo, hi } = pager(blocks.length, detail === "daily" ? UNIT_DAILY_ROWS : UNIT_DAYS_PER_PAGE);
    const mine = blocks.slice(lo, hi), files = {}, priceFiles = {};
    await Promise.all([...new Set(mine.map(([d, x]) => `${x.slug}/${d.slice(0, 7)}`))].map(async (k) => { files[k] = await read(env, `bids/unit/${k}.json`, seen); }));
    await Promise.all([...new Set(mine.map(([d, x]) => `${RID[x.region]}/${d.slice(0, 7)}`))].map(async (k) => { priceFiles[k] = await read(env, `bids/price/${k}.json`, seen); }));
    const notes = new Set();
    const out = mine.map(([d, x]) => {
      const b = files[`${x.slug}/${d.slice(0, 7)}`], pf = priceFiles[`${RID[x.region]}/${d.slice(0, 7)}`];
      if (!b) { notes.add(`No bids on hand for ${x.duid} in ${d.slice(0, 7)}.`); return { date: d, unit: x.duid, on_hand: false }; }
      if (isRebuilt(d.slice(0, 7))) notes.add(REBUILT_NOTE);
      const i0 = daysBetween(b.first_day, d) * PER_DAY, prev = addDays(d, -1);
      const runsOf = (dir) => { const rs = (b.bids[dir] || {}).runs || []; const per = new Array(PER_DAY).fill(null); let cur = null, j = 0; for (let i = 0; i < i0 + PER_DAY; i += 1) { while (j < rs.length && rs[j][0] === i) { cur = rs[j][1] == null ? null : rs[j].slice(1); j += 1; } if (i >= i0) per[i - i0] = cur; } return per; };
      const dirs = Object.keys(b.bids || {});
      const per = Object.fromEntries(dirs.map((dir) => [dir, runsOf(dir)]));
      const bandPrices = Object.fromEntries(dirs.map((dir) => [dir, Object.fromEntries([prev, d].filter((t) => b.bids[dir].prices[t]).map((t) => [t, b.bids[dir].prices[t]]))]));
      // Before 1 October 2021 energy settled on the half-hourly trading price, as in the monthly statistics.
      const settle = (i) => (pf && pf.trading_price ? pf.trading_price[Math.floor((i0 + i) / 6)] : price[i]);
      const tgt = b.target.slice(i0, i0 + PER_DAY), price = pf ? pf.price.slice(i0, i0 + PER_DAY) : new Array(PER_DAY).fill(null);
      const pricesAt = (dir, i) => (b.bids[dir].prices[i < 48 ? prev : d]) || null;
      if (detail === "daily") {
        let mwh = 0, used = 0, run = 0, zero = 0, consuming = 0, rev = 0, earned = 0, across = 0, below = 0, belowMw = 0, availSum = 0, n = 0;
        for (let i = 0; i < PER_DAY; i += 1) {
          const t = tgt[i], p = settle(i);
          if (t == null) continue;
          n += 1;
          if (t > 0) mwh += t / 12; else if (t < 0) { used += -t / 12; consuming += 1; }
          // A target is for its interval's end: revenue uses the mean of the target before it and its own, each side on its own
          // (scripts/display/stats.py, across).
          const before = i0 + i > 0 && b.target[i0 + i - 1] != null ? b.target[i0 + i - 1] : t;
          const up = (Math.max(before, 0) + Math.max(t, 0)) / 2, down = (Math.max(-before, 0) + Math.max(-t, 0)) / 2;
          across += up / 12;
          if (p != null) { earned += (up * p) / 12; rev += ((up - down) * p) / 12; }
          if (t >= 1) run += 1; else if (t === 0) zero += 1;
          const g = (per.GEN || [])[i], bp = (b.bids.GEN || {}).prices ? pricesAt("GEN", i) : null;
          if (g && bp) { let left = g[0] == null ? Infinity : g[0], mw = 0; for (let k = 0; k < 10; k += 1) { const a = Math.max(0, Math.min(g[k + 1] || 0, left)); left -= a; if (bp[k] < 0) mw += a; } if (mw > 0) { below += 1; belowMw += mw; } availSum += g[0] || 0; }
        }
        return { date: d, unit: x.duid, energy_mwh: r1(mwh), consumed_mwh: r1(used), hours_running: r1(run / 12), hours_at_zero: r1(zero / 12), hours_consuming: r1(consuming / 12),
          avg_price_received: across > 0 ? Math.round((earned / across) * 100) / 100 : null, revenue: Math.round(rev), intervals_offering_below_zero: below,
          share_offered_below_zero_pct: availSum > 0 ? r1((100 * belowMw) / availSum) : null, intervals: n };
      }
      return { date: d, unit: x.duid, band_prices_by_trading_day: bandPrices,
        intervals: tgt.map((t, i) => [ending(i), t, price[i], ...dirs.flatMap((dir) => { const r = per[dir][i]; return [r ? r[0] : null, r ? r.slice(1, 11) : null]; })]),
        interval_columns: ["interval_ending", "dispatch_target", "price", ...dirs.flatMap((dir) => [`${dir.toLowerCase()}_max_availability`, `${dir.toLowerCase()}_mw_by_band`])] };
    });
    return { answer: { ...head, page, pages, next_page: page < pages ? page + 1 : null, [detail === "daily" ? "rows" : "days"]: out, ...(notes.size ? { notes: [...notes] } : {}) },
      definitions: detail === "daily"
        ? { energy_mwh: "energy dispatched (dispatch target above zero, a twelfth of an hour an interval), MWh", consumed_mwh: "energy consumed (target below zero), MWh",
            hours_running: "hours with a dispatch target of 1 MW or more", hours_at_zero: "hours with a dispatch target of exactly zero", hours_consuming: "hours with a target below zero",
            avg_price_received: "estimated revenue from energy dispatched over that energy, $/MWh", revenue: UNIT_REVENUE,
            intervals_offering_below_zero: "intervals in which some of the unit's offer to generate, within its availability, was priced below $0",
            share_offered_below_zero_pct: "MW offered below $0 within availability, over its maximum availability, across the day, %", intervals: "intervals with a dispatch target on hand" }
        : { intervals: "each 5-minute interval, by the time it ends (NEM time), in the order of interval_columns", dispatch_target: "AEMO's dispatch target for the end of the interval, MW; consumption below zero",
            price: "the regional price, $/MWh, " + TO_THE_CENT, gen_mw_by_band: "MW offered to generate in each of the ten bands, in band order", load_mw_by_band: "MW bid to consume in each band",
            band_prices_by_trading_day: "the ten band prices for each trading day the day spans (AEMO's trading day runs from 4 am), $/MWh" },
      ...credit };
  });

// The groups of setters/day/ codes, in bit order (scripts/display/setters.py GROUPS), and their names.
// AEMO's words for each unit outside the main fuel groups (demand response, liquid fuel, AEMO's reserve trader and so on),
// from the unit list (bids/units.json, kept in memory), so every answer that names a unit's fuel carries them.
async function fuelDetails(env, seen) {
  const units = await read(env, "bids/units.json", seen);
  const out = {};
  for (const x of Object.values((units && units.units) || {})) if (x && x.duid && x.fuel_detail) out[x.duid] = x.fuel_detail;
  return out;
}
const withDetail = (o, detail) => (detail ? { ...o, fuel_detail: detail } : o);
export const RANK_ROWS_PER_PAGE = 150;  // units a page of a ranking holds (about 60 KB)
const RANK_MONTHS = 12;                 // monthly statistics files one ranking adds up at most (the Worker's time limit)
const RANK_BY = { energy: "energy_mwh", energy_consumed: "consumed_mwh", capacity: "capacity_mw", capacity_factor: "capacity_factor_pct",
  share_offered_below_zero: "share_offered_below_zero_pct", mw_offered_below_zero: "mw_offered_below_zero", revenue: "revenue",
  avg_price_received: "avg_price_received", ran: "ran_pct" };
// 5-minute intervals from a month's first day to a time in it (NEM time, as the statistics files give it).
const intervalsTo = (first, upto) => (upto ? Math.max(0, Math.round((Date.parse(`${upto}:00Z`) - Date.parse(`${first}T00:00:00Z`)) / 3e5)) : null);
// One unit over the months asked: sums for energy, consumption and revenue; the shares and averages weighted by the
// intervals (or energy) each month covers, so a year adds up as its months do.
function rankUnit(list, details) {
  const last = list[list.length - 1].u;
  const w = (pick, weight) => { let s = 0, n = 0; list.forEach((x) => { const v = pick(x.u), k = weight(x); if (v != null && k) { s += v * k; n += k; } }); return n ? s / n : null; };
  const one = list.length === 1;
  const energy = sum(list.map((x) => x.u.energy_mwh)), consumed = sum(list.map((x) => x.u.consumed_mwh));
  const offered = Array.from({ length: 7 }, (_, k) => (one ? list[0].u.offered_mw[k] : r1(w((u) => (u.offered_mw ? u.offered_mw[k] : null), (x) => x.offers))));
  const tot = sum(offered);
  return { unit: last.duid, station: last.station || null, company: last.company || null, region: REGIONS[RID[last.region]] || last.region || null,
    fuel: last.fuel || null, ...((last.fuel_detail || details[last.duid]) ? { fuel_detail: last.fuel_detail || details[last.duid] } : {}),
    kind: kindName(last.type), months_counted: list.length,
    energy_mwh: energy, consumed_mwh: consumed,
    ran_pct: one ? last.ran_pct : r1(w((u) => u.ran_pct, (x) => x.disp)), consumed_pct: one ? last.consumed_pct : r1(w((u) => u.consumed_pct, (x) => x.disp)),
    capacity_mw: last.capacity_mw == null ? null : last.capacity_mw,
    capacity_factor_pct: one ? last.capacity_factor_pct : r1(w((u) => u.capacity_factor_pct, (x) => x.disp)),
    avg_price_received: one ? last.avg_price_received : r2(w((u) => u.avg_price_received, (x) => x.u.energy_mwh)),
    avg_price_paid: one ? last.avg_price_paid : r2(w((u) => u.avg_price_paid, (x) => x.u.consumed_mwh)),
    revenue: sum(list.map((x) => x.u.revenue)), offered_mw_by_range: offered, mw_offered_below_zero: offered[0],
    share_offered_below_zero_pct: tot ? r1((100 * offered[0]) / tot) : null };
}

tool("rank_units", "Units ranked",
  "Every unit in a region, several regions or the whole NEM (the default), ranked by what you choose over a month or up to 12 months: "
  + "energy dispatched (the default), energy consumed, registered capacity, capacity factor, share or MW offered below $0, estimated "
  + "market revenue, average price received, or how often it ran. Every unit is listed with every figure (station, company, fuel, energy, "
  + "how often it ran, capacity, capacity factor, average price received and paid, revenue, and MW offered in each price range), paged "
  + "(the first page in full, how many pages there are, and the page to ask for next); filters for fuel and kind. Coal, gas, hydro, wind "
  + "farms, solar farms, batteries and loads are all included. From July 2009 (March 2021 to July 2024 rebuilt "
  + "from AEMO's record of every bid and rebid); the newest month so far is included.",
  { region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
    month: { type: "string", description: "Optional: one month, YYYY-MM (or use from and to). Defaults to the newest on hand." },
    from: { type: "string", description: "Optional: the first month, YYYY-MM." },
    to: { type: "string", description: "Optional: the last month, YYYY-MM, at most 12 months after from. Defaults to from." },
    by: { type: "string", enum: Object.keys(RANK_BY), description: "Optional: what to rank by. Defaults to energy." },
    order: { type: "string", enum: ["highest_first", "lowest_first"], description: "Optional: highest_first (the default) or lowest_first." },
    fuel: { type: "string", description: "Optional: only one fuel: coal, gas, hydro, wind, solar, battery or other." },
    kind: { type: "string", description: "Optional: only generators, loads or bidirectional units (batteries)." },
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  [], async (env, args, seen) => {
    const ix = await read(env, "bids/stats/index.json", seen);
    const on = (ix && ix.months) || [];
    const newest = on[on.length - 1];
    let m0 = args.month || args.from, m1 = args.month || args.to || args.from;
    if (!m0) { m0 = newest; m1 = newest; }
    if (!isMonth(m0) || !isMonth(m1)) throw new AskError("Give month, from and to as YYYY-MM.");
    if (m1 < m0) throw new AskError("from is after to: give from no later than to.");
    const asked = monthsFrom(m0, m1);
    if (asked.length > RANK_MONTHS) throw new AskError(`A ranking adds up at most ${RANK_MONTHS} months in one answer: ask for a year or less (for example from 2025-01 to 2025-12).`);
    const months = asked.filter((m) => on.includes(m));
    const inGap = asked.filter((m) => !on.includes(m) && isRebuilt(m));
    if (!months.length) throw new AskError(inGap.length ? `AEMO's monthly archive has no final bids for March 2021 to July 2024, so there are no unit figures for ${m0}${m1 !== m0 ? ` to ${m1}` : ""}.`
      : `No unit figures for ${m0}${m1 !== m0 ? ` to ${m1}` : ""}: they run from July 2009 to ${newest || "the newest month"}.`);
    const regs = regionList(args.region);
    const ids = new Set(REGION_IDS.filter((k) => regs.includes(RID[k])));
    const fuel = args.fuel ? FUEL_KEYS[String(args.fuel).toLowerCase()] : null;
    if (args.fuel && !fuel) throw new AskError(`Unknown fuel "${args.fuel}". Use one of: coal, gas, hydro, wind, solar, battery, other.`);
    const kind = args.kind ? KIND_KEYS[String(args.kind).toLowerCase().replace(/ies$/, "y").replace(/s$/, "")] : null;
    if (args.kind && !kind) throw new AskError(`Unknown kind "${args.kind}". Use one of: generator, load, bidirectional.`);
    const by = args.by || "energy", field = RANK_BY[by], low = args.order === "lowest_first", page = Math.max(1, args.page || 1);
    const [docs, details] = await Promise.all([Promise.all(months.map((m) => read(env, `bids/stats/${m}.json`, seen))), fuelDetails(env, seen)]);
    const per = new Map(), covers = [];
    docs.forEach((d, k) => {
      if (!d || !d.units) return;
      covers.push({ month: months[k], dispatch_to: d.dispatch_to || null, offers_to: d.offers_to || null });
      const disp = intervalsTo(d.first_day, d.dispatch_to), offers = intervalsTo(d.first_day, d.offers_to);
      d.units.forEach((u) => {
        if (!ids.has(u.region) || (fuel && u.fuel !== fuel) || (kind && u.type !== kind) || u.company === PLACEHOLDERS) return;
        if (!per.has(u.duid)) per.set(u.duid, []);
        per.get(u.duid).push({ u, disp, offers });
      });
    });
    const rows = [...per.values()].map((list) => rankUnit(list, details));
    rows.sort((a, b) => {
      const x = a[field], y = b[field];
      if (x == null || y == null) return x == null && y == null ? (a.unit < b.unit ? -1 : 1) : x == null ? 1 : -1;  // no figure: last
      return x === y ? (a.unit < b.unit ? -1 : 1) : low ? x - y : y - x;
    });
    rows.forEach((r, i) => { r.rank = i + 1; });
    const pages = Math.max(1, Math.ceil(rows.length / RANK_ROWS_PER_PAGE));
    if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`);
    const mine = rows.slice((page - 1) * RANK_ROWS_PER_PAGE, page * RANK_ROWS_PER_PAGE).map((r) => ({ rank: r.rank, ...r }));
    const notes = [];
    if (inGap.length) notes.push(`AEMO's monthly archive has no final bids for March 2021 to July 2024, so ${inGap.length === 1 ? inGap[0] : `${inGap.length} of the months asked`} ${inGap.length === 1 ? "isn't" : "aren't"} counted.`);
    if (months.some(isRebuilt)) notes.push(REBUILT_NOTE);
    const part = covers.filter((c) => c.dispatch_to && c.dispatch_to < `${monthAfter(c.month)}-01T00:00`);
    if (part.length) notes.push(`${part.map((c) => c.month).join(", ")} so far: to ${part.map((c) => c.dispatch_to.replace("T", " ")).join(", ")} (NEM time).`);
    return {
      answer: { regions: regs.map((r) => REGIONS[r]), from: months[0], to: months[months.length - 1], months: covers, by, order: low ? "lowest_first" : "highest_first",
        ...(fuel ? { fuel } : {}), ...(kind ? { kind: kindName(kind) } : {}), units_ranked: rows.length, page, pages, next_page: page < pages ? page + 1 : null,
        price_ranges: (ix && ix.ranges) || null, rows: mine, ...(notes.length ? { notes } : {}) },
      definitions: {
        regions: "the regions asked, in the usual order", from: "first month counted", to: "last month counted",
        months: "each month counted, with how far its dispatch figures and its offers go (NEM time)", by: "what the units are ranked by",
        order: "highest_first or lowest_first", units_ranked: "how many units the whole ranking holds. AEMO's own placeholder entries (its reserve trader and dummy generators) are left out", rank: "the unit's place in the ranking, from 1; units with the same figure are in unit-code order, and units with no figure for it come last",
        page: "this page, from 1", pages: "how many pages the whole ranking takes", next_page: "the page to ask for next, or null on the last page",
        unit: "AEMO's unit code (DUID)", station: "the station's name, as AEMO registers it", company: "the participant AEMO lists for the unit at the end of the newest month counted, which may trade the unit for its owners",
        region: "the unit's region", fuel: `the fuel group the unit is counted under: ${FUEL_WORDS}`, fuel_detail: "AEMO's words for a unit outside the main fuel groups (for example demand response, liquid fuel or AEMO's reserve trader)", kind: "AEMO's unit type: generator, load or bidirectional (most batteries)",
        months_counted: "months counted for the unit", energy_mwh: "energy dispatched: dispatch targets above zero, a twelfth of an hour an interval, MWh",
        consumed_mwh: "energy consumed: dispatch targets below zero, MWh", ran_pct: "share of the 5-minute intervals with a dispatch target of 1 MW or more, %",
        consumed_pct: "share of the intervals with the unit consuming, %", capacity_mw: "registered capacity, as AEMO lists it now, MW; for a battery it can be well above the most it may send out (projects_and_closures has AEMO's figure for that)",
        capacity_factor_pct: "energy dispatched over registered capacity for every hour counted, %",
        avg_price_received: "estimated revenue from energy dispatched over that energy, $/MWh", avg_price_paid: "the same for energy consumed, $/MWh",
        revenue: UNIT_REVENUE,
        offered_mw_by_range: "average MW offered to generate in each price range (price_ranges, in order) over every interval counted, up to the maximum availability, cheapest first; none offered counts as zero",
        mw_offered_below_zero: "average MW offered below $0", share_offered_below_zero_pct: "share of the MW offered that was offered below $0, %",
        price_ranges: "the price ranges of offered_mw_by_range, in order", notes: "what the months counted leave out, and any rebuilt from AEMO's bid revisions",
      },
      words: "This shows what was offered and dispatched, as AEMO records it. It says nothing about why.",
      page: `${SITE_URL}/bids`,
    };
  });

const SETTER_GROUPS = ["coal", "gas", "hydro", "other", "battery", "wind", "solar", "basslink", "charging", "loads"];
// What each price-setter group is: a fuel (the same names as everywhere), an interconnector, charging and pumping, or other loads.
const SETTER_KINDS = { coal: "fuel", gas: "fuel", hydro: "fuel", other: "fuel", battery: "fuel", wind: "fuel", solar: "fuel",
  basslink: "interconnector (Basslink, which bids like a unit)", charging: "charging and pumping (batteries charging, pumped hydro pumping)", loads: "other loads (bids to consume)" };
const setterKinds = (keys) => Object.fromEntries([...new Set(keys)].filter((k) => SETTER_KINDS[k]).sort().map((k) => [k, SETTER_KINDS[k]]));
const SETTER_KINDS_DEF = "what each price-setter name is: a fuel (coal, gas, hydro, wind, solar, battery, other: the same names as in every tool), an interconnector (basslink), charging and pumping (charging), or other loads (loads)";
// A month AEMO hasn't published price setters for yet, said as such, with the newest month held.
const notPublished = (months, newest) => `${months.join(", ")}: not published yet; AEMO publishes each month's price setters 2 to 6 weeks after it ends${newest ? `, and the newest month held is ${newest}` : ""}.`;
const B32 = "0123456789abcdefghijklmnopqrstuv";
function setBy(dayCodes, i) {
  if (typeof dayCodes !== "string" || dayCodes.length !== PER_DAY * 2) return null;
  const c = dayCodes.slice(2 * i, 2 * i + 2);
  if (c === "--") return null;
  if (c === "zz") return "adjusted";
  const v = B32.indexOf(c[0]) * 32 + B32.indexOf(c[1]);
  return SETTER_GROUPS.filter((_, k) => (v >> k) & 1);
}
// Price steps for the grouped view (on request).
const STEPS = [[-Infinity, 0, "below $0"], [0, 50, "$0 to $50"], [50, 100, "$50 to $100"], [100, 300, "$100 to $300"], [300, 1000, "$300 to $1,000"],
  [1000, 5000, "$1,000 to $5,000"], [5000, Infinity, "$5,000 and above"]];
const stepOf = (p) => (STEPS.find(([lo, hi]) => p >= lo && p < hi) || STEPS[STEPS.length - 1])[2];
export const PAGE_ROWS = 1200;  // offer rows a page holds (about 60 KB of text): a longer window gets more pages, never less detail
const clock = (v) => { const m = /^(\d{1,2}):(\d{2})$/.exec(String(v || "").trim()); if (!m) return null; const t = +m[1] * 60 + +m[2]; return m[2] < 60 && t <= 1440 ? t : null; };

// One unit-direction's offers for interval i: [band, price, mw_offered, mw_available, mw_dispatched] for each band with MW offered.
// Offers to generate fill cheapest first up to a positive target; bids to consume fill dearest first up to a negative one.
function unitOffers(bid, run, prices, target, consume) {
  if (!run || run[0] == null || !prices) return [];
  const avail = run[0], bands = run.slice(1, 11);
  const want = consume ? (target != null && target < 0 ? -target : 0) : (target != null && target > 0 ? target : 0);
  const order = consume ? [9, 8, 7, 6, 5, 4, 3, 2, 1, 0] : [0, 1, 2, 3, 4, 5, 6, 7, 8, 9];
  let left = avail == null ? Infinity : avail, fill = want;
  const out = [];
  for (const b of order) {
    const mw = bands[b] || 0;
    if (!mw) continue;
    const a = Math.max(0, Math.min(mw, left)); left -= a;
    const d = Math.max(0, Math.min(a, fill)); fill -= d;
    out.push([b + 1, prices[b], mw, r1(a), r1(d)]);
  }
  return out;
}
// The bid in force at each interval of a window, for each unit-direction: runs are change points from midnight.
function runAt(runs, i) { let cur = null; for (const r of runs) { if (r[0] > i) break; cur = r[1] == null ? null : r.slice(1); } return cur; }

tool("bid_stack", "A region's bid stack",
  "A region's offers for each 5-minute interval of a day, unit by unit, at full detail by default: every unit's offers sorted by price (price, "
  + "MW offered, MW available, MW dispatched, unit, band), the bids to consume (batteries charging, pumped hydro, loads), each unit's dispatch "
  + "target, the regional price and the fuel that set it. Every unit that bids is in it: coal, gas and hydro, wind farms, solar farms, "
  + "batteries and loads. Long answers are paged (the first page in full, how many pages there are, and the page to ask for next); hourly "
  + "averages or groups by fuel or price step only if asked. AEMO publishes each unit's dispatch target, not which band was dispatched: "
  + "the dispatched MW fill a unit's offers cheapest first up to its target. Every day from July 2009 (March 2021 to July 2024 rebuilt from AEMO's record of every bid and rebid). For a shorter answer, "
  + "ask for part of the day (start, end), one company or fuel, or offers within a price range (min_price, max_price).",
  { region: REGION_ARG,
    date: { type: "string", description: "The day, YYYY-MM-DD (NEM time). Defaults to the newest complete day." },
    start: { type: "string", description: "Optional: from this time, HH:MM NEM time (intervals ending after it). Defaults to 00:00." },
    end: { type: "string", description: "Optional: to this time, HH:MM NEM time (intervals ending at or before it). Defaults to 24:00." },
    company: { type: "string", description: "Optional: only units with this in their company or station name, for example AGL or Eraring." },
    fuel: { type: "string", enum: FUELS, description: "Optional: only units of this fuel." },
    min_price: { type: "number", description: "Optional: only offers priced at this or more, $/MWh, for example 300." },
    max_price: { type: "number", description: "Optional: only offers priced at this or less, $/MWh, for example 0." },
    detail: DETAIL_ARG,
    group_by: { type: "string", enum: ["unit", "fuel", "price_step", "fuel_and_price_step"], description: "Optional: unit (the default, every offer) or, as a summary, fuel, price_step or both." },
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  ["region"], async (env, args, seen) => {
    const reg = region(args.region);
    const wholeDay = await wholeBidDay(env, seen, args.date), date = args.date || wholeDay;
    if (!isDay(date)) throw new AskError("Give the date as YYYY-MM-DD.");
    notAllIn(date, wholeDay);
    const from = args.start == null ? 0 : clock(args.start), to = args.end == null ? 1440 : clock(args.end);
    if (from == null || to == null) throw new AskError("Give start and end as HH:MM, NEM time, for example 16:00 and 18:00.");
    if (to <= from) throw new AskError("end must be later than start.");
    const st = await read(env, `bids/stack/${reg}/${date}.json`, seen);
    if (!st) {
      const m = date.slice(0, 7);
      if (beingRebuilt(await read(env, "bids/units.json", seen), m)) throw new AskError(`No bid stack yet for ${date}: AEMO's monthly archive doesn't hold the final bids for March 2021 to July 2024, so they are being rebuilt from AEMO's record of every bid and rebid. These days' bid stacks will be added once that is done; until then, who_set_the_price covers them.`);
      throw new AskError(`No bid stack on hand for ${REGIONS[reg]} on ${date}. bid_stack covers every day from July 2009 to the newest complete day.`);
    }
    const set = await read(env, `setters/day/${reg}/${date.slice(0, 7)}.json`, seen);
    const codes = set && set.days ? set.days[date] : null;
    // Only some offers (company, fuel, a price range): the MW dispatched are still worked out from all of a unit's offers.
    const words = String(args.company || "").trim().toLowerCase(), lowest = args.min_price ?? null, highest = args.max_price ?? null, ranged = lowest != null || highest != null, some = Boolean(words || args.fuel || ranged);
    const units = st.units.filter((u) => (!args.fuel || u.fuel === args.fuel) && (!words || [u.company, u.station].some((v) => hasName(v, words))));
    if (!units.length) throw new AskError(`No ${args.fuel ? `${args.fuel} ` : ""}units${words ? ` with "${String(args.company).trim().slice(0, 60)}" in their company or station name` : ""} bid in ${REGIONS[reg]} on ${date}. Use search to find companies, stations and fuels.`);
    const within = (p) => !ranged || (p != null && (lowest == null || p >= lowest) && (highest == null || p <= highest));
    const hr = hourly(args), group = args.group_by && args.group_by !== "unit" ? args.group_by : null;
    const i0 = Math.floor(from / 5), i1 = Math.floor(to / 5);  // intervals i0..i1-1 (interval i ends at 5(i+1) minutes)
    const before = addDays(date, -1);
    const prices = (u, dir, i) => { const p = u.bids[dir].prices; return (i < 48 ? p[before] : p[date]) || null; };
    // Slots: one per interval, or one per hour (the intervals ending in it).
    const slots = [];
    if (hr) { for (let h = Math.floor(i0 / 12); h * 12 < i1; h += 1) slots.push({ label: ending(h * 12 + 11), is: Array.from({ length: 12 }, (_, k) => h * 12 + k).filter((i) => i >= i0 && i < i1) }); }
    else for (let i = i0; i < i1; i += 1) slots.push({ label: ending(i), is: [i] });
    const rowsOf = (slot) => {  // offer and consume rows for a slot, unit by unit (averaged over the hour when hourly)
      const gen = new Map(), use = new Map();
      for (const u of units) for (const dir of Object.keys(u.bids)) {
        const consume = dir === "LOAD";
        for (const i of slot.is) {
          const run = runAt(u.bids[dir].runs, i);
          for (const [band, price, mw, a, d] of unitOffers(u.bids[dir], run, prices(u, dir, i), u.target[i], consume)) {
            if (!within(price)) continue;
            const key = `${u.unit}|${band}|${price}`, m = consume ? use : gen;
            const x = m.get(key) || { price, unit: u.unit, band, mw: 0, a: 0, d: 0 };
            x.mw += mw; x.a += a; x.d += d; m.set(key, x);
          }
        }
      }
      const n = slot.is.length;
      const fin = (m, sign) => [...m.values()].map((x) => [x.price, r1(x.mw / n), r1(x.a / n), r1(x.d / n), x.unit, x.band])
        .sort((p, q) => sign * (p[0] - q[0]) || (p[4] < q[4] ? -1 : p[4] > q[4] ? 1 : p[5] - q[5]));
      return { offers: fin(gen, 1), consume: fin(use, -1) };
    };
    // Pages: whole slots, up to PAGE_ROWS offer rows a page (counted before building, so the pages don't move).
    const counts = slots.map((slot) => { let c = some ? 4 : 0; for (const u of units) for (const dir of Object.keys(u.bids)) { const run = runAt(u.bids[dir].runs, slot.is[0]), p = ranged && prices(u, dir, slot.is[0]); if (run && run[0] != null) c += run.slice(1, 11).filter((v, b) => v && (!ranged || within(p ? p[b] : null))).length; } return group ? 30 : c; });
    const pages = [];
    let cur = [], rows = 0;
    slots.forEach((slot, k) => { if (cur.length && rows + counts[k] > PAGE_ROWS) { pages.push(cur); cur = []; rows = 0; } cur.push(k); rows += counts[k]; });
    if (cur.length) pages.push(cur);
    const page = Math.max(1, args.page || 1);
    if (!pages.length) throw new AskError("No 5-minute interval in that time has offers on hand: give a longer time, in steps of 5 minutes (each interval is named by when it ends).");
    if (page > pages.length) throw new AskError(`There ${pages.length === 1 ? "is 1 page" : `are ${pages.length} pages`} for this window; ask for page 1 to ${pages.length}.`);
    const used = new Set();
    const out = pages[page - 1].map((k) => {
      const slot = slots[k];
      const pv = slot.is.map((i) => st.price[i]).filter((v) => v != null);
      const tg = {}, { offers, consume } = rowsOf(slot), shown = ranged && new Set([...offers, ...consume].map((o) => o[4]));
      for (const u of units) { const v = slot.is.map((i) => u.target[i]).filter((x) => x != null); if (v.length && (!ranged || shown.has(u.unit))) tg[u.unit] = r1(sum(v) / v.length); }
      const row = { [hr ? "hour_ending" : "interval_ending"]: slot.label, price: pv.length ? Math.round((sum(pv) / pv.length) * 100) / 100 : null };
      if (!hr) row.price_set_by = setBy(codes, slot.is[0]);
      if (!group) {
        offers.forEach((o) => used.add(o[4])); consume.forEach((o) => used.add(o[4]));
        Object.assign(row, { dispatch_targets: tg, offers, bids_to_consume: consume });
      } else {
        const fuelOf = Object.fromEntries(st.units.map((u) => [u.unit, u.fuel]));
        // Totals leave out AEMO's own placeholder entries, thousands of MW with none available, unless its reserve trader is what was asked for.
        const aside = new Set(words ? [] : st.units.filter((u) => u.company === PLACEHOLDERS).map((u) => u.unit));
        const roll = (list) => { const m = new Map(); for (const [price, mw, a, d, unit] of list) { if (aside.has(unit)) continue; const k = [group !== "price_step" ? fuelOf[unit] : null, group !== "fuel" ? stepOf(price) : null].filter((x) => x != null).join("|"); const x = m.get(k) || { k, mw: 0, a: 0, d: 0, units: new Set() }; x.mw += mw; x.a += a; x.d += d; x.units.add(unit); m.set(k, x); } return [...m.values()].map((x) => [...x.k.split("|"), r1(x.mw), r1(x.a), r1(x.d), x.units.size]); };
        Object.assign(row, { offers: roll(offers), bids_to_consume: roll(consume) });
      }
      return row;
    });
    const setIx = codes ? null : await read(env, "setters/index.json", seen);
    const setNote = codes ? null : `price_set_by is null for ${date.slice(0, 7)}: ${notPublished([date.slice(0, 7)], setIx && setIx.newest).replace(/^[^:]+: /, "")}`;
    const details = await fuelDetails(env, seen);
    const unitInfo = Object.fromEntries(st.units.filter((u) => used.has(u.unit)).map((u) => [u.unit, { station: u.station, company: u.company,
      fuel: u.fuel, ...((u.fuel_detail || details[u.unit]) ? { fuel_detail: u.fuel_detail || details[u.unit] } : {}), kind: kindName(u.kind) }]));
    const gcols = group === "fuel" ? ["fuel"] : group === "price_step" ? ["price_step"] : ["fuel", "price_step"];
    return {
      answer: { region: REGIONS[reg], date, start: i0 ? ending(i0 - 1) : "00:00", end: ending(i1 - 1),
        detail: hr ? "hourly" : "5min", group_by: group || "unit",
        ...(some ? { only: { ...(words ? { company: String(args.company).trim() } : {}), ...(args.fuel ? { fuel: args.fuel } : {}), ...(lowest != null ? { min_price: lowest } : {}), ...(highest != null ? { max_price: highest } : {}), ...(words || args.fuel ? { units_matching: units.length } : {}) } } : {}), page, pages: pages.length, next_page: page < pages.length ? page + 1 : null,
        [hr ? "hours_in_window" : "intervals_in_window"]: slots.length, [hr ? "hours_on_page" : "intervals_on_page"]: out.length,
        offer_columns: group ? [...gcols, "mw_offered", "mw_available", "mw_dispatched", "units"] : ["price", "mw_offered", "mw_available", "mw_dispatched", "unit", "band"],
        ...(group ? {} : { units: unitInfo }),
        ...((() => { const n = [...(isRebuilt(date.slice(0, 7)) ? [REBUILT_NOTE] : []), ...(setNote && !hr ? [setNote] : []), ...(group && !words && st.units.some((u) => u.company === PLACEHOLDERS) ? ["AEMO's own placeholder entries (its reserve trader and dummy generators, thousands of MW with none available) are left out of these totals."] : [])]; return n.length ? { notes: n } : {}; })()),
        ...(hr ? {} : (() => { const k = setterKinds(out.flatMap((row) => (Array.isArray(row.price_set_by) ? row.price_set_by : []))); return Object.keys(k).length ? { setter_kinds: k } : {}; })()),
        [hr ? "hours" : "intervals"]: out },
      definitions: {
        offers: group ? "offers to generate, added up by " + gcols.join(" and ").replace("_", " ") : "every band with megawatts offered, of every unit, sorted by price from lowest (then by unit and band)",
        bids_to_consume: "bids to consume (batteries charging, pumped hydro pumping, loads), sorted by price from highest" + (group ? ", added up the same way" : ""),
        price: "the band's price as the unit bid it, $/MWh, for the trading day the interval falls in (AEMO's trading day runs from 4 am)",
        mw_offered: "MW the unit offered in the band", mw_available: "MW of the band within the unit's maximum availability for the interval (for wind and solar farms, the availability they offered)",
        mw_dispatched: "MW of the band dispatched: each unit's offers filled cheapest first up to its dispatch target (bids to consume, dearest first)",
        dispatch_targets: "AEMO's dispatch target for each unit with bids that day, MW; consumption below zero; intervention runs left out. Units that don't bid (small non-scheduled generators) have no target here, so the targets add up to less than the region's output",
        price_set_by: "the groups whose offers set the regional price, as AEMO's records give it (setter_kinds says which are fuels); \"adjusted\" where the price was changed after dispatch; null for a month AEMO hasn't published yet (see notes), or an interval missing from AEMO's record",
        setter_kinds: SETTER_KINDS_DEF,
        ...(some ? { only: "what the offers are limited to: company (in a unit's company or station name), fuel, and band prices from min_price to max_price, both included. Every offer and total here is of those alone, not the whole region's stack; units_matching: the units of that company and fuel with bids that day",
          mw_dispatched: "MW of the band dispatched: each unit's offers, those outside the price range included, filled cheapest first up to its dispatch target (bids to consume, dearest first)",
          dispatch_targets: "AEMO's dispatch target for each unit given in the interval, for all its bands together, MW; consumption below zero; intervention runs left out" } : {}),
        units: "each unit on the page: station, company (the participant AEMO lists for it, which may trade it for its owners), fuel group and kind",
        page: "this page, of pages; next_page: the page to ask for next, or null", ...(hr ? { hours: "hourly averages of the 5-minute figures, by the hour they end in" } : { intervals: "each 5-minute interval, by the time it ends (NEM time)" }),
      },
      method: "From AEMO's final bids and dispatch targets for the day. AEMO publishes each unit's dispatch target, not which of its bands was dispatched, so "
        + "the MW dispatched fill each unit's bands cheapest first up to its target (bids to consume dearest first). Band prices are as each unit bid them; "
        + "AEMO's dispatch engine refers them to the region's reference point with each unit's loss factors, and imports, exports and network limits "
        + "also shape dispatch, so the price can sit away from where this region's stack alone would put it, and some cheaper offers can go undispatched.",
      words: "This shows what was offered and dispatched, as AEMO records it. It says nothing about why.",
      page: `${SITE_URL}/bids`,
    };
  });

const monthAfter = (m) => { const [y, mo] = m.split("-").map(Number); return `${mo === 12 ? y + 1 : y}-${String(mo === 12 ? 1 : mo + 1).padStart(2, "0")}`; };
const monthsFrom = (a, b) => { const out = []; for (let m = a; m <= b && out.length < 1000; m = monthAfter(m)) out.push(m); return out; };
const daysIn = (m) => new Date(Date.UTC(+m.slice(0, 4), +m.slice(5, 7), 0)).getUTCDate();
const REGION_IDS = Object.keys(RID);  // NSW1 ... VIC1
export const SETTER_DAYS_PER_PAGE = 4;   // region-days a page of 5-minute price setters holds (about 60 KB)
export const SETTER_MONTHS_PER_PAGE = 3;  // region-months a page of monthly counts holds (about 60 KB with the units named)
export const SETTER_FUEL_ROWS_PER_PAGE = 72;  // region-months a page of fuel counts alone holds: a year of all five regions and the NEM

tool("who_set_the_price", "Who set the price",
  "Which offers set each region's 5-minute price, over any range of months, all regions at once by default. Full detail by default: every "
  + "5-minute interval's price-setting offers, each with its unit (station, company and fuel named once a page) and its offer price, paged "
  + "(the first page in full, how many pages there are, and the page to ask for next). detail: monthly gives, for each month and region and "
  + "the whole NEM, each fuel's share as the AER counts it, its share by hour of day and average price offered, and the intervals in which "
  + "each unit and each company set the price (alphabetical, no ranking); detail: fuels gives each fuel's share and average price offered "
  + "alone, so a year of all regions fits on one page. Coal, gas, hydro, wind farms, solar farms, batteries and loads "
  + "are all included. start and end keep only part of each day, at 5-minute detail. From July 2009, to the newest month AEMO has published (usually 2 to 6 weeks after a month ends).",
  { month: { type: "string", description: "Optional: one month, YYYY-MM (or use from and to). Defaults to the newest on hand." },
    from: { type: "string", description: "Optional: the first month, YYYY-MM." },
    to: { type: "string", description: "Optional: the last month, YYYY-MM. Defaults to from, or the newest on hand." },
    region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic (names such as Victoria work too), several separated by commas, or all. Defaults to all." },
    ...partArgs(),
    detail: { type: "string", enum: ["5min", "monthly", "fuels"], description: "Optional: 5min (the default) for every interval's price-setting offers, monthly for counts by fuel (with share by hour), unit and company, or fuels for each fuel's share and average price offered alone." },
    page: { type: "integer", description: "Optional: the page to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  [], async (env, args, seen) => {
    const ix = await read(env, "setters/index.json", seen);
    const newest = ix && ix.newest;
    let m0 = args.month || args.from, m1 = args.month || args.to || args.from;
    if (!m0) { m0 = newest; m1 = newest; }
    if (!isMonth(m0) || !isMonth(m1)) throw new AskError("Give month, from and to as YYYY-MM.");
    if (m1 < m0) throw new AskError("from is after to: give from no later than to.");
    if (newest && m0 > newest) throw new AskError(`No price-setter figures for ${m0}: ${notPublished([m0], newest).replace(/^[^:]+: /, "")}`);
    const unpublished = newest && m1 > newest ? monthsFrom(monthAfter(newest), m1) : [];
    if (unpublished.length) m1 = newest;
    if (m0 < "2009-07") throw new AskError("Price-setter figures run from July 2009.");
    const regs = regionList(args.region), r = regs.length === REGION_IDS.length ? "all" : regs;
    const ids = r === "all" ? REGION_IDS : regs.map((x) => REGION_IDS.find((k) => RID[k] === x));
    const months = monthsFrom(m0, m1);
    const page = Math.max(1, args.page || 1);
    const common = { from: m0, to: m1, region: r === "all" ? "all five regions" : regs.map((x) => REGIONS[x]).join(", ") };
    if (args.detail === "monthly" || args.detail === "fuels") {
      const fuelsOnly = args.detail === "fuels", per = fuelsOnly ? SETTER_FUEL_ROWS_PER_PAGE : SETTER_MONTHS_PER_PAGE;
      const blocks = [];
      for (const m of months) { for (const id of ids) blocks.push([m, id]); if (r === "all") blocks.push([m, "all"]); }
      const pages = Math.max(1, Math.ceil(blocks.length / per));
      if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`);
      const mine = blocks.slice((page - 1) * per, page * per);
      const files = {};
      const details = fuelsOnly ? {} : await fuelDetails(env, seen);
      await Promise.all([...new Set(mine.map(([m]) => m))].map(async (m) => { files[m] = await read(env, `setters/${m}.json`, seen); }));
      const gone = [...new Set(mine.map(([m]) => m))].filter((m) => !files[m]);
      if (gone.length) throw new AskError(`Price-setter figures for ${gone.join(", ")} aren't on hand, though they should be. Ask for other months, or try again later.`);
      const unitInfo = {}, notes = new Set();
      const rows = mine.map(([m, id]) => {
        const s = files[m], g = s.regions[id] || {}, name = (k) => k;
        if (!g.units && !fuelsOnly) notes.add("Counts by unit and company aren't in this month's file yet; the fuel counts are.");
        if (!fuelsOnly) for (const u of Object.keys(g.units || {})) if (s.unit_info && s.unit_info[u]) unitInfo[u] = withDetail({ station: s.unit_info[u][0], company: s.unit_info[u][1], fuel: s.unit_info[u][2] }, details[u]);
        return { month: m, region: id === "all" ? "the NEM" : REGIONS[RID[id]], intervals: g.intervals ?? null,
          share_pct: Object.fromEntries(Object.entries(g.share || {}).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]).map(([k, v]) => [name(k), v])),
          average_price_offered: Object.fromEntries(Object.entries(g.avg_offer || {}).map(([k, v]) => [name(k), v])),
          ...(fuelsOnly ? {} : { share_by_hour_pct: Object.fromEntries(Object.entries(g.by_hour || {}).map(([k, v]) => [name(k), v])) }),
          ...(g.units && !fuelsOnly ? { units: g.units, companies: g.companies } : {}),
          intervals_without_an_offer: g.no_offer ?? null, intervals_adjusted: g.adjusted ?? null, intervals_missing: g.missing ?? null };
      });
      if (unpublished.length) notes.add(notPublished(unpublished, newest));
      return {
        answer: { ...common, detail: fuelsOnly ? "fuels" : "monthly", page, pages, next_page: page < pages ? page + 1 : null, months_in_range: months.length,
          setter_kinds: setterKinds(rows.flatMap((x) => Object.keys(x.share_pct))), rows,
          ...(Object.keys(unitInfo).length ? { unit_info: unitInfo } : {}), ...(notes.size ? { notes: [...notes] } : {}) },
        definitions: {
          share_pct: "each group's share of the times its offers set the price, counted as the AER counts it: energy offers only; each group among an interval's price-setting offers counts once; % (setter_kinds says which groups are fuels)",
          setter_kinds: SETTER_KINDS_DEF,
          average_price_offered: "the average price of that fuel's price-setting offers, as AEMO refers them to the region, $/MWh", share_by_hour_pct: "the share in each hour of day, hour 0 being midnight to 1 am, %",
          units: "for each unit, the region-intervals in which its offer was among those that set the price (setting it jointly with others counts for each); alphabetical",
          companies: "the same for each company (the participant AEMO listed for the unit at the end of the month), counted once a region-interval however many of its units set it; alphabetical",
          "the NEM": "the five regions' shares averaged; unit and company counts added up",
        },
        words: "This shows which offers set the price, as AEMO records them. It says nothing about why.",
        page: `${SITE_URL}/setters#${m1}`,
      };
    }
    // Full detail: each region-day's 5-minute price setters, a fixed number of region-days a page.
    const blocks = [];
    for (const m of months) for (let d = 1; d <= daysIn(m); d += 1) for (const id of ids) blocks.push([`${m}-${String(d).padStart(2, "0")}`, id]);
    // Part of each day takes less room, so a page holds more region-days: up to a month of all five regions.
    const w = partOfDay(args), per = w ? Math.min(155, Math.max(1, Math.floor(680 / (w.n + 2)))) : SETTER_DAYS_PER_PAGE;
    const pages = Math.max(1, Math.ceil(blocks.length / per));
    if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`);
    const mine = blocks.slice((page - 1) * per, page * per);
    const files = {};
    await Promise.all([...new Set(mine.map(([d, id]) => `${RID[id]}/${d.slice(0, 7)}`))].map(async (k) => { files[k] = await read(env, `setters/units/${k}.json`, seen); }));
    // A file, or a day in one, that isn't there is an error: an empty day would read as a day on which nothing set the price.
    const gone = [...new Set(mine.filter(([d, id]) => { const f = files[`${RID[id]}/${d.slice(0, 7)}`]; return !(f && f.days && f.days[d] && f.days[d].some((x) => x !== null)); }).map(([d, id]) => `${REGIONS[RID[id]]} in ${d.slice(0, 7)}`))];
    if (gone.length) throw new AskError(`The 5-minute price setters for ${gone.join(", ")} aren't on hand, though they should be. detail: monthly gives each month's counts; or try again later.`);
    const unitInfo = {}, notes = new Set(), details = await fuelDetails(env, seen);
    if (unpublished.length) notes.add(notPublished(unpublished, newest));
    const days = mine.map(([d, id]) => {
      const f = files[`${RID[id]}/${d.slice(0, 7)}`];
      const all = f.days[d].map((x, i) => [ending(i), x]), intervals = (w ? all.slice(w.i0, w.i1) : all).filter(([, x]) => x !== null);
      for (const [, x] of intervals) if (Array.isArray(x)) for (const [u] of x) if (!unitInfo[u] && f.units && f.units[u]) unitInfo[u] = withDetail({ station: f.units[u][0], company: f.units[u][1], fuel: f.units[u][2] }, details[u]);
      return { date: d, region: REGIONS[RID[id]], intervals };
    });
    return {
      answer: { ...common, ...(w ? { start: w.start, end: w.end } : {}), detail: "5min", page, pages, next_page: page < pages ? page + 1 : null, region_days_on_page: days.length,
        interval_columns: ["interval_ending", "set_by"], set_by_columns: ["unit", "offer_price", "side"], days,
        unit_info: unitInfo, setter_kinds: setterKinds(Object.values(unitInfo).map((x) => x.fuel)), ...(notes.size ? { notes: [...notes] } : {}) },
      definitions: {
        setter_kinds: SETTER_KINDS_DEF,
        days: "each region-day on this page, in date then region order", intervals: "each 5-minute interval, by the time it ends (NEM time), with the offers that set the region's price",
        set_by: "the energy offers that set the price: [unit, offer price as AEMO refers it to the region in $/MWh, gen (an offer to generate) or load (a bid to consume)]; [] none recorded; \"adjusted\" left out as the AER leaves it out (price changed after dispatch, or market suspended); intervals not in AEMO's records are left out",
        unit_info: "each unit on the page: station, company (the participant AEMO listed for it at the end of the month) and its group (fuel, or basslink; setter_kinds says which)",
        page: "this page, of pages; next_page: the page to ask for next, or null", ...(w ? PART_DEFS : {}),
      },
      words: "This shows which offers set the price, as AEMO records them. It says nothing about why.",
      page: `${SITE_URL}/setters#${m1}`,
    };
  });

tool("whats_been_built", "What's been built",
  "Generating and storage capacity that first sent power to the grid each year since 2011, by kind of plant, for the NEM or a region, with "
  + "each unit. From AEMO's registration and output records. For closures and projects to come, use projects_and_closures.",
  { kind: { type: "string", description: "Optional: black_coal, brown_coal, gas, hydro, wind, solar, battery or other." },
    region: { type: "string", description: "Optional: nsw, qld, sa, tas or vic. Defaults to the whole NEM." },
    from_year: { type: "integer", description: "Optional first year (from 2011)." }, to_year: { type: "integer", description: "Optional last year." },
    page: { type: "integer", description: "Optional: the page of units to give, from 1 (next_page in an answer gives the next). Defaults to 1." } },
  [], async (env, args, seen) => {
    const b = await read(env, "record/built.json", seen);
    const page = args.page || 1;
    if (!b) throw new AskError("The record of what's built isn't on hand right now.");
    const r = args.region ? region(args.region) : null;
    if (args.kind && !b.kinds.includes(args.kind)) throw new AskError(`Unknown kind "${args.kind}". Use one of: ${b.kinds.join(", ")}.`);
    const y0 = Number(args.from_year) || b.first_year, y1 = Number(args.to_year) || 9999;
    const units = b.units.filter((u) => (!r || RID[u.region] === r) && (!args.kind || u.kind === args.kind)
      && Number(u.first_generated.slice(0, 4)) >= y0 && Number(u.first_generated.slice(0, 4)) <= y1);
    const byYear = {};
    units.forEach((u) => { const y = u.first_generated.slice(0, 4); byYear[y] = byYear[y] || {}; byYear[y][u.kind] = r1((byYear[y][u.kind] || 0) + (u.added_mw || 0)); });
    const per = 150, pages = Math.max(1, Math.ceil(units.length / per));
    if (page > pages) throw new AskError(`There ${pages === 1 ? "is 1 page" : `are ${pages} pages`}; ask for page 1 to ${pages}.`);
    return {
      answer: { region: r ? REGIONS[r] : "the NEM", kind: args.kind || "every kind", mw_added_by_year: byYear,
        total_mw_added: r1(sum(units.map((u) => u.added_mw))), units_count: units.length, page, pages, next_page: page < pages ? page + 1 : null,
        units: units.slice((page - 1) * per, page * per).map((u) => ({ unit: u.duid, station: u.station, region: REGIONS[RID[u.region]] || u.region, kind: u.kind,
          capacity_mw: u.capacity_mw, added_mw: u.added_mw, first_generated: u.first_generated })),
        newest_reading: b.newest_reading },
      definitions: { kind: "the kind of plant: black_coal, brown_coal (together, coal in the other tools), gas, hydro, wind, solar, battery, other; the same names as everywhere else",
        units: "each unit on this page, 150 a page, in the order they first sent power", page: "this page, from 1", pages: "how many pages of units", next_page: "the page to ask for next, or null on the last page", mw_added_by_year: "registered capacity added in the year each unit first sent 1 MW or more to the grid, MW", added_mw: "capacity the unit added (a unit that takes over from another at the same station counts only for any capacity it adds), MW",
        capacity_mw: "the unit's registered capacity, MW; for a battery it can be well above the most it may send out (projects_and_closures has AEMO's figure for that)", first_generated: "the day the unit first sent 1 MW or more to the grid", method: b.method },
      page: `${SITE_URL}/record`,
    };
  });

// Definitions for the fields an answer holds (keys anywhere in it), and the few that explain the answer as a whole.
// Definitions any tool's answer may need, added only where the answer holds the field.
const SHARED_DEFS = { fuel: `the fuel group: ${FUEL_WORDS}`, fuel_detail: "AEMO's words for a unit outside the main fuel groups, from AEMO's registration list (for example demand response, liquid fuel (diesel), a battery's old charging half, or AEMO's reserve trader)" };
const ALWAYS = new Set(["source_price", "groups", "method"]);
export function onlyPresent(defs, answer) {
  const keys = new Set();
  const walk = (v) => { if (Array.isArray(v)) v.forEach(walk); else if (v && typeof v === "object") for (const [k, x] of Object.entries(v)) { keys.add(k); if (/(^|_)columns$/.test(k) && Array.isArray(x)) x.forEach((c) => keys.add(c)); walk(x); } };   // rows given as lists: their columns' names too
  walk(answer);
  return Object.fromEntries(Object.entries(defs).filter(([k]) => ALWAYS.has(k) || keys.has(k)));
}

// ---- the tools in files of their own (src/more/) ----
// What only this Worker's own code may ask, for a picture (src/botstats.js): not one of the server's tools, so never listed or
// answered at /mcp. It takes the arguments of the tool it's like.
const INSIDE = {};
const inside = (name, like, run) => { INSIDE[name] = { like, run }; };
addTools({ tool, inside, CHECK, AskError, read, shared, remembered, REGIONS, RID, REGION_IDS, REGION_ARG, DETAIL_ARG, FUELS, NUM, TIME, SITE_URL, SHARED_DEFS, PAGE_DEFS, TO_THE_CENT,
  region, regionList, linkNamed, linkChoices, linkList, LINK_LABELS, clock, hourly, checkPage, r1, r2, r3, sum, sumOrNull, nemNow, nemToday, addDays, daysBetween, isDay, isMonth,
  lastOfMonth, nextMonth, monthsFrom, daysIn, dayList, dayOrMonth, ending, lastWith, newestDay, periodDays, yearlyRows, dayRows, unitsFor, fuelDetails, withDetail, setBy, setterKinds,
  priceUnits, rollPrices, runAt, unitOffers, stepOf, settledPrices, overInterval, isRebuilt, beingRebuilt, REBUILT_NOTE, REBID_KINDS, tradingEnd, FUEL_KEYS, KIND_KEYS,
  UNIT_REVENUE, PLACEHOLDERS, noRoof, roofNotes, withRoof, roofFirst, plainName, hasName });

// ---- keeping answers ----
export const ANSWER_CACHE = 1;  // raise to drop every kept answer at once
const datedMonth = (file) => { const m = /(?:^|\/)(\d{4}-\d{2})(?:-\d{2})?\.json$/.exec(file); return m ? m[1] : null; };
export function keepFor(files, now) {
  if (files.some((f) => f.file.startsWith("/data/live/"))) return 60;
  const finished = (m) => { const end = new Date(`${m}-01T00:00:00Z`); end.setUTCMonth(end.getUTCMonth() + 1); return Date.parse(`${nemToday(now)}T00:00:00Z`) - end.getTime() > 35 * 864e5; };
  return files.length && files.every((f) => { const m = datedMonth(f.file); return m && finished(m); }) ? 3600 : 300;
}
const canonical = (v) => (Array.isArray(v) ? `[${v.map(canonical).join(",")}]` : v && typeof v === "object"
  ? `{${Object.keys(v).sort().map((k) => `${JSON.stringify(k)}:${canonical(v[k])}`).join(",")}}` : JSON.stringify(v));

// ---- JSON-RPC ----
const TOOL_BY_NAME = Object.fromEntries(TOOLS.map((t) => [t.name, t]));

export function toolList() {
  return TOOLS.map(({ name, title, description, inputSchema, outputSchema, annotations }) => ({ name, title, description, inputSchema: listed(inputSchema), outputSchema, annotations }));
}

const ON_WORKERS = typeof navigator !== "undefined" && navigator.userAgent === "Cloudflare-Workers";
// The small files most answers read (what's on hand, the units, the version), asked for as soon as the data generation is known, beside the
// tool's own files: a file takes about 0.3 seconds from the bucket the first time, and one after another they made an idle server slow.
// read() and dataVersion() then find each in memory, or on its way (shared). A failure here is left for them to meet.
const EARLY = ["status.json", "version.json", "index.json", "bids/units.json"];
function askEarly(env, gen, ctx, files) {
  const all = Promise.all(files.map((k) => remembered(`${gen || "0"}:${k}`, IN_MEMORY[k], () => fetchDoc(env, k, { gen, ctx })).catch(() => null)));
  if (ctx && ctx.waitUntil) ctx.waitUntil(all);
}
async function callTool(env, name, args, now, ctx, note = {}) {
  const started = Date.now();
  const timing = { metadata: 0, storage: 0, cache: "miss" };
  note.timing = timing;
  args = wholeYears(TOOL_BY_NAME[name], args || {});
  try {
    checkArguments(TOOL_BY_NAME[name], args || {});
    if (CHECK[name]) CHECK[name](args || {});
  } catch (e) {
    if (!(e instanceof AskError)) throw e;
    timing.cache = "none";
    // The generation and version come from memory or the edge (no file from the bucket in most cases).
    const g = await generation(env, now);
    const asked = Object.fromEntries(Object.entries(args || {}).map(([k, v]) => [k.slice(0, 60), typeof v === "string" && v.length > SEARCH_LONGEST ? `${v.slice(0, SEARCH_LONGEST)}...` : v]));   // a refusal never repeats a very long one
    const data = await dataVersion(env, { t: timing, gen: g, ctx, push() {} });
    const body = { tool: name, asked, error: e.message, note: noteFor(name), ...named(data), data_version: { ...data, generation: g }, credit: creditFor(name) };
    timing.total = Date.now() - started; settle(timing);
    return { content: [{ type: "text", text: JSON.stringify(body) }], isError: true };
  }
  const g0 = Date.now();
  const gen = await generation(env, now);
  span(timing, "metadata", g0, Date.now());
  const edge = typeof caches !== "undefined" ? caches.default : null;
  // The data generation changes whenever a build writes files, so a rebuilt or corrected answer is never served old.
  // The server's version too, so a new release never answers from the old code's copies.
  // Under the site's own address, so the development site (same zone, same cache) never shares an answer with production.
  const key = `${edgeOrigin(env)}/mcp-answers/${ANSWER_CACHE}-${SERVER.version}-${encodeURIComponent(gen)}/${name}?a=${encodeURIComponent(canonical(args || {}))}`;
  if (edge) {
    const c0 = Date.now();
    const kept = await edge.match(key);
    span(timing, "storage", c0, Date.now());
    if (kept) { timing.cache = "hit"; timing.total = Date.now() - started; settle(timing); return kept.json(); }
  }
  const t = TOOL_BY_NAME[name];
  // The tool's name, and nothing more, in the run's own log: if Cloudflare cuts the run off, that is all there is to say which (cutoff.js).
  if (ON_WORKERS) console.log(`tool ${name}`);
  const seen = [];
  seen.t = timing; seen.gen = gen; seen.ctx = ctx; seen.now = now; seen.first = new Set();
  askEarly(env, gen, ctx, name === "model_2050" ? ["version.json"] : EARLY);   // the model reads no data files
  let result, ttl = 300;
  try {
    const out = await t.run(env, args || {}, seen, now);
    if (out.definitions) out.definitions = onlyPresent({ ...SHARED_DEFS, ...out.definitions }, out.answer);
    const first = await firstDays(env, name, out.answer || {}, seen, now);
    const data = await dataVersion(env, seen);
    const body = { tool: name, asked: args || {}, ...out, time: TIME, note: out.note || noteFor(name), ...named(data),
      data_version: { ...data, generation: gen, ...(first.length ? { days_with_first_figures: first, first_and_final: FIRST_FINAL } : {}), files_read: [...seen] }, credit: creditFor(name), developers: `${SITE_URL}/developers` };
    result = { content: [{ type: "text", text: JSON.stringify(body) }], structuredContent: body, isError: false };
    ttl = keepFor(seen, now);
  } catch (e) {
    if (!(e instanceof AskError)) throw e;
    const data = await dataVersion(env, seen);
    const body = { tool: name, asked: args || {}, error: e.message, note: noteFor(name), ...named(data),
      data_version: { ...data, generation: gen, files_read: [...seen] }, credit: creditFor(name) };
    result = { content: [{ type: "text", text: JSON.stringify(body) }], isError: true };
    ttl = 60;   // what was missing may have come in since
  }
  if (edge) {
    const put = edge.put(key, new Response(JSON.stringify(result), { headers: { "Content-Type": "application/json", "Cache-Control": `public, max-age=${ttl}` } }));
    if (ctx && ctx.waitUntil) ctx.waitUntil(put); else await put;
  }
  timing.total = Date.now() - started;
  settle(timing);
  return result;
}

// A tool run from inside this Worker (src/bot.js): the same answer the MCP server gives.
export const runTool = (env, name, args, now, ctx) => (INSIDE[name] ? runInside(env, name, args || {}, now, ctx) : callTool(env, name, args, now, ctx, {}));
async function runInside(env, name, args, now, ctx) {
  const { like, run } = INSIDE[name], seen = Object.assign([], { t: { metadata: 0, storage: 0 }, ctx, now, first: new Set() });
  try {
    checkArguments(TOOL_BY_NAME[like], args);
    if (CHECK[like]) CHECK[like](args);
    seen.gen = await generation(env, now);
    return { structuredContent: await run(env, args, seen) };
  } catch (e) {
    if (!(e instanceof AskError)) throw e;
    return { structuredContent: { error: e.message } };
  }
}

function settle(timing) {
  timing.metadata = waited(timing.spans || [], "metadata");
  timing.storage = waited(timing.spans || [], "storage");
}

const INSTRUCTIONS = "Figures for Australia's National Electricity Market (NSW, Queensland, South Australia, Tasmania and Victoria) from AEMO's "
  + "public records, as the NEM 2050 explorer's data site publishes them. Times are NEM time (AEST, no daylight saving), and prices and revenue are before GST. Start with "
  + "whats_available. Each answer gives its definitions, this server's version (mcp_server_version) and the data files' own (data_files_version), the AEMO credit and a link to the page with the same figures. "
  + "The figures show what happened, as AEMO records it; they say nothing about why, so don't add reasons the data doesn't give. Some tools' "
  + "answers aren't a record of what happened (a forecast, a model's answer, owners' plans, an estimate): each answer's note says which, so say so when "
  + "you pass it on. When you pass figures on, give the credit line.";

// One JSON-RPC message. Returns [HTTP status, the reply] (null for a notification).
async function handle(env, msg, now, note, ctx, modern, extra = null) {
  const id = msg && Object.prototype.hasOwnProperty.call(msg, "id") ? msg.id : undefined;
  // resultType is part of the 2026-07-28 protocol; earlier clients get the results they expect (ping's is {}).
  const reply = (result) => [200, { jsonrpc: "2.0", id, result: modern ? { resultType: "complete", ...result } : result }];
  const fail = (code, message, status = 200, data) => [status, { jsonrpc: "2.0", id: id === undefined ? null : id, error: { code, message, ...(data ? { data } : {}) } }];
  if (!msg || typeof msg !== "object" || msg.jsonrpc !== "2.0" || typeof msg.method !== "string") return fail(-32600, "Invalid request", 400);
  if (msg.params !== undefined && (msg.params === null || typeof msg.params !== "object" || Array.isArray(msg.params))) return fail(-32602, "params must be an object", 400);
  if (id === undefined) return [202, null];  // a notification (initialized, cancelled): nothing to answer
  if (note) {
    note.what = msg.method === "tools/call" && msg.params && TOOL_BY_NAME[msg.params.name] ? msg.params.name : msg.method;
    if (msg.method === "tools/call" && msg.params) note.args = msg.params.arguments || {};
  }
  switch (msg.method) {
    case "initialize": {
      const asked = msg.params && msg.params.protocolVersion;
      if (typeof asked !== "string" || !asked) return fail(-32602, "initialize needs params.protocolVersion, the protocol version the client speaks");
      return reply({ protocolVersion: LEGACY.includes(asked) ? asked : LEGACY[0], capabilities: { tools: { listChanged: false } },
        serverInfo: SERVER, instructions: INSTRUCTIONS });
    }
    case "server/discover":
      return reply({ supportedVersions: PROTOCOLS, capabilities: { tools: { listChanged: false } }, serverInfo: SERVER,
        _meta: { "io.modelcontextprotocol/serverInfo": SERVER }, instructions: INSTRUCTIONS, ttlMs: 3600000, cacheScope: "public" });
    case "ping": return reply({});
    case "tools/list": { const tools = [...toolList(), ...(extra ? extra.list() : [])]; return reply(modern ? { tools, ttlMs: 3600000, cacheScope: "public" } : { tools }); }
    case "tools/call": {
      const p = msg.params || {};
      if (extra && extra.has(p.name) && (p.arguments == null || (typeof p.arguments === "object" && !Array.isArray(p.arguments)))) return reply(await extra.run(env, p.name, p.arguments || {}, now, ctx));
      if (!TOOL_BY_NAME[p.name]) return fail(-32602, `Unknown tool: ${p.name}. Tools: ${TOOLS.map((t) => t.name).join(", ")}.`);
      if (p.arguments != null && (typeof p.arguments !== "object" || Array.isArray(p.arguments))) return fail(-32602, "arguments must be an object");
      const result = await callTool(env, p.name, p.arguments, now, ctx, note || {});
      if (note && result && result.isError) note.toolError = true;  // logged as outcome tool_error (the usage page, the alerts)
      return reply(result);
    }
    case "resources/list": return reply({ resources: [] });
    case "prompts/list": return reply({ prompts: [] });
    default: return fail(-32601, `Method not found: ${msg.method}`, modern ? 404 : 200);
  }
}

function json(status, body, extra = {}) {
  return new Response(body == null ? null : JSON.stringify(body), { status, headers: { ...COMMON, ...(body == null ? {} : { "Content-Type": "application/json" }), ...extra } });
}

// Legacy session numbers: "nem1-" and a random UUID, then a check worked out from them, so a number this server didn't
// give is recognised (and gets 404) without anything being stored. Not a secret: anyone can start a session anyway.
async function sessionCheck(u) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(`nemdata-session:${u}`));
  return [...new Uint8Array(h)].slice(0, 6).map((b) => b.toString(16).padStart(2, "0")).join("");
}
export async function newSession() { const u = crypto.randomUUID(); return `nem1-${u}-${await sessionCheck(u)}`; }
export async function knownSession(sid) {
  const m = /^nem1-([0-9a-f-]{36})-([0-9a-f]{12})$/.exec(sid || "");
  return !!m && (await sessionCheck(m[1])) === m[2];
}

// A Base64 header value in MCP's sentinel form (=?base64?...?=), decoded; others as they are.
function headerValue(v) {
  const m = /^=\?base64\?(.*)\?=$/.exec(v || "");
  if (!m) return v;
  try { return new TextDecoder().decode(Uint8Array.from(atob(m[1]), (c) => c.charCodeAt(0))); } catch { return null; }
}

// extra: tools beside the server's own, { list(), has(name), run(env, name, args, now, ctx) }: on the development site, the bot's (botextra.js).
export async function serveMcp(request, env, now = Date.now(), note = {}, ctx = null, extra = null) {
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: { ...COMMON, Allow: "POST, OPTIONS" } });
  // Someone who opens the address in a browser wants to know what to do with it, so they get the page that says.
  const accept = request.headers.get("Accept") || "";
  // The same for the preview a chat app shows of a link someone sends.
  const preview = /WhatsApp|LinkedInBot|Slackbot|facebookexternalhit|Twitterbot|TelegramBot|Discordbot/i.test(request.headers.get("User-Agent") || "");
  if ((request.method === "GET" || request.method === "HEAD") && (preview || accept.includes("text/html")) && !accept.includes("text/event-stream"))
    return new Response(null, { status: 302, headers: { ...COMMON, Location: new URL("/connect", request.url).href, Vary: "Accept" } });
  if (request.method !== "POST") return new Response("This MCP server answers POST requests (streamable HTTP, no event stream).\n",
    { status: 405, headers: { ...COMMON, Allow: "POST, OPTIONS", "Content-Type": "text/plain; charset=utf-8" } });
  const rpcError = (status, id, code, message, data, extra = {}) => json(status, { jsonrpc: "2.0", id: id === undefined ? null : id, error: { code, message, ...(data ? { data } : {}) } }, extra);
  const text = await request.text();
  if (text.length > 64 * 1024) return rpcError(413, null, -32600, "Request too large");
  let msg;
  try { msg = JSON.parse(text); } catch { return rpcError(400, null, -32700, "Parse error"); }
  if (Array.isArray(msg)) { note.what = "batch"; return rpcError(400, null, -32600, "Batches aren't supported: send one JSON-RPC message per request."); }
  if (!msg || typeof msg !== "object") return rpcError(400, null, -32600, "Invalid request");
  const id = msg.id;

  // Which era of the protocol, and whether its version is one this server supports.
  const hv = request.headers.get("MCP-Protocol-Version");
  const meta = msg && msg.params && typeof msg.params === "object" && msg.params._meta && typeof msg.params._meta === "object" ? msg.params._meta : null;
  const mv = meta ? meta[META_VERSION] : undefined;
  const unsupported = (v) => rpcError(400, id, -32022, "Unsupported protocol version", { supported: PROTOCOLS, requested: v });
  if (hv != null && !PROTOCOLS.includes(hv)) return unsupported(hv);
  if (mv != null && !PROTOCOLS.includes(mv)) return unsupported(mv);
  const modern = msg && msg.method !== "initialize" && (MODERN.includes(hv) || MODERN.includes(mv));
  if (modern) {
    const mismatch = (why) => rpcError(400, id, -32020, `Header mismatch: ${why}`);
    if (hv == null) return mismatch("the MCP-Protocol-Version header is missing");
    if (mv !== hv) return mismatch(`MCP-Protocol-Version header ${hv} does not match _meta's ${mv == null ? "(none)" : mv}`);
    const mh = request.headers.get("Mcp-Method");
    if (mh !== msg.method) return mismatch(mh == null ? "the Mcp-Method header is missing" : `Mcp-Method header '${mh}' does not match body value '${msg.method}'`);
    if (msg.method === "tools/call") {
      const nh = request.headers.get("Mcp-Name"), name = msg.params && msg.params.name;
      if (nh == null) return mismatch("the Mcp-Name header is missing");
      if (headerValue(nh) !== name) return mismatch(`Mcp-Name header value '${nh}' does not match body value '${name}'`);
    }
  }
  // The limits: the address first, then (legacy) whether the session is one this server gave, and its own limit.
  const slow = (why) => rpcError(429, id, -32000, `Too many requests ${why}: please wait a minute and try again.`, { retry_after_seconds: 60 }, { "Retry-After": "60" });
  const address = env.MCP_ADDRESS || env.SCRAPE;
  if (address) {
    const { success } = await address.limit({ key: request.headers.get("CF-Connecting-IP") || "unknown" });
    if (!success) { note.limit = "address"; return slow("from this address"); }
  }
  const session = modern || !msg || msg.method === "initialize" ? null : request.headers.get("Mcp-Session-Id");
  if (session && !(await knownSession(session))) return rpcError(404, id, -32001, "Session not found: start a new one with initialize.");
  if (session && env.MCP_SESSION) {
    const { success } = await env.MCP_SESSION.limit({ key: session });
    if (!success) { note.limit = "session"; return slow("in this session"); }
  }
  if (!env.SITE) return rpcError(503, id, -32000, "The data isn't reachable right now.");

  const [status, out] = await handle(env, msg, now, note, ctx, modern, extra);
  const tm = note.timing;
  const timingHeader = tm ? { "Server-Timing": [`cache;desc="${tm.cache}"`, `metadata;dur=${tm.metadata}`, `storage;dur=${tm.storage}`,
    `compute;dur=${Math.max(0, (tm.total || 0) - tm.metadata - tm.storage)}`, `total;dur=${tm.total || 0}`].join(", ") } : {};
  // A legacy conversation's session number, given when it connects; clients send it back with every request.
  const fresh = !modern && msg.method === "initialize" && out && out.result ? { "Mcp-Session-Id": await newSession() } : {};
  return out ? json(status, out, { ...fresh, ...timingHeader }) : json(status, null);
}
