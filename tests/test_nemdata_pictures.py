"""The pictures a reply on X can carry (nemdata/src/botchart.js, botstats.js, bottable.js), on made-up figures: every figure in a
table comes from the tool's answer, and nothing on a picture runs over its edge or into its neighbour."""
import csv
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
const keep = (name, r) => { if (r.error) { out[name] = { error: r.error }; return; } const c = crowded(r.chart.svg); out.pictures[name] = c.bad; out[name] = { texts: c.texts, answer: r.answer, alt: r.chart.alt, size: r.chart.svg.length, circles: (r.chart.svg.match(/<circle /g) || []).length, svg: r.chart.svg.length < 300000 ? r.chart.svg : "" }; };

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
// One time beside another, a duration curve, and any tool's list as bars.
const spanned = (rows, by) => async (n, a) => ({ structuredContent: { answer: { from: a.from, to: a.to, group_by: by, rows: rows(a.from.slice(0, 4)) } } }), hourly = (y) => Array.from({ length: 24 }, (_, h) => price("Victoria", `${String(h).padStart(2, "0")}:00-${String(h + 1).padStart(2, "0")}:00`, (y === "2025" ? 50 : 70) + h));
keep("beside", await chartStats({ kind: "lines", inputs: { measure: "price", region: "vic", from: "2026-12-01", to: "2026-12-26", group_by: "hour" }, against: { from: "2025-12-01", to: "2025-12-31" } }, spanned(hourly, "hour"), 0));
keep("besideMonths", await chartStats({ kind: "bars", inputs: { measure: "price", region: "vic", from: "2026-01-01", to: "2026-12-31", group_by: "month" }, against: { from: "2025-01-01", to: "2025-12-31" } }, spanned((y) => Array.from({ length: 12 }, (_, m) => price("Victoria", `${y}-${String(m + 1).padStart(2, "0")}`, 50 + m)), "month"), 0));
out.besideBad = [(await chartStats({ kind: "bars", inputs: { measure: "price", region: "vic", from: "2026-12-01", to: "2026-12-26", group_by: "week" }, against: { from: "2025-12-01" } }, spanned(hourly, "week"), 0)).error, (await chartStats({ kind: "bars", inputs: { measure: "price", region: "vic", from: "2025-07-01", to: "2026-06-30", group_by: "month" }, against: { from: "2024-07-01", to: "2025-06-30" } }, spanned(hourly, "month"), 0)).error];
const curve = (v) => async (n, a) => { asked.push([n, a]); return { structuredContent: { answer: pairs(8640, () => 1, { from: "2026-11-01", to: "2026-11-30", of: [{ measure: "price", kind: "price", region: "Queensland" }, { measure: "demand", kind: "mw", region: "Queensland" }], xs: Float64Array.from({ length: 8640 }, (_, i) => v(i)) }) } }; };
keep("duration", await chartStats({ kind: "duration", inputs: { measure: "price", region: "qld", from: "2026-11", to: "2026-11", group_by: "hour" } }, curve((i) => (i * 7919) % 8640 / 40 - 16), 0)); out.durationAsked = asked.at(-1)[1];
keep("durationAll", await chartStats({ kind: "duration", inputs: { measure: "price", region: "all", from: "2026-11", to: "2026-11" } }, curve((i) => (i === 9 ? 23200 : (i * 7919) % 8640 / 40 - 16)), 0));
const windy = { fuel: "wind", region: "South Australia", from: "2026", units_ranked: 26, order: "highest_first", rows: Array.from({ length: 15 }, (_, i) => ({ rank: i + 1, unit: `WF${i}`, station: `Wind Farm Number ${i} With a Rather Long Name Indeed`, region: "South Australia", fuel: "wind", capacity_factor_pct: 40 - i, capacity_mw: 100 })) };
keep("asBars", await drawTable({ tool: "rank_units", inputs: { by: "capacity_factor" }, as: "bars", rows: 10 }, from(windy))); keep("fallsAsBars", await drawTable({ tool: "rank_units", inputs: {}, as: "bars", columns: ["station", "change"] }, from({ ...windy, rows: windy.rows.slice(0, 5).map((x, i) => ({ ...x, change: -5 + i * 2 })) })));
out.tooMany = (await chartStats({ kind: "scatter", inputs: { measure: "a, b" } }, from(pairs(110001, plain)))).error; out.tooFew = (await chartStats({ kind: "scatter", inputs: { measure: "a, b" } }, from(pairs(2, plain)))).error;
const now = Date.parse("2026-12-25T10:00:00Z"), day = async (name, a) => ({ structuredContent: { answer: { intervals: many(200, (i) => ({ interval_ending: `${String(Math.floor((i + 1) / 12)).padStart(2, "0")}:${String(((i + 1) % 12) * 5).padStart(2, "0")}`, price: i, demand: 5000 + i })) } } });
keep("over", await drawChart({ what: "price_and_demand", regions: ["qld"], period: "today" }, day, now));
const monthly = async (name) => ({ structuredContent: { answer: { rows: ["2026-01", "2026-02", "2026-03"].flatMap((period) => ["Queensland", "Victoria"].map((region) => (name === "prices" ? { period, region, average: 80 } : { period, region, days: 30, demand_average_mw: 6000 }))), next_page: null } } });
keep("overMonths", await drawChart({ what: "price_and_demand", regions: ["qld", "vic"], from: "2026-01-01", to: "2026-03-31" }, monthly, now));
out.noNem = (await drawChart({ what: "price_and_demand", regions: ["nem"], period: "today" }, day, now)).error;

// ---- Generation by fuel: the tool's figures, and the parts of them that units' readings tell apart ----
const NAMES5 = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria" }, asks = [];
const made = { coal: 3000, gas: 400, hydro: 500, wind: 600, solar: 700, battery: 300, other: 200, charging: -900, rooftop: 1000 }, parted = { pumped_hydro: 150, pumping: 350, biomass: 120, diesel: 60 };
const grid = (withParts, gap = () => false) => async (name, a) => {
  asks.push([name, a]);
  const states = a.region === "all" ? Object.keys(NAMES5) : String(a.region).split(",");
  if (name === "fuel_parts") return { structuredContent: withParts ? { answer: { rows: states.flatMap((r) => (a.detail === "5min" ? [{ region: NAMES5[r], date: a.from, ...Object.fromEntries(Object.entries(parted).map(([k, v]) => [k, new Array(288).fill(v)])) }] : ["2026-01", "2026-02", "2026-03", "2026-04"].map((period) => ({ region: NAMES5[r], period, ...Object.fromEntries(Object.entries(parted).map(([k, v]) => [k, v * 1000])) })))) } } : { error: "none" } };
  if (name === "day_on_the_grid") return { structuredContent: { answer: { intervals: many(288, (i) => ({ interval_ending: `${String(Math.floor((i + 1) / 12)).padStart(2, "0")}:${String(((i + 1) % 12) * 5).padStart(2, "0")}`, price: 50, demand: 5000, ...(gap(i) ? Object.fromEntries(Object.keys(made).map((k) => [k, null])) : made) })) } } };
  const energy = Object.fromEntries(Object.entries(made).filter(([k]) => k !== "charging").map(([k, v]) => [k, v * 1000])), times = (n) => Object.fromEntries(Object.entries(energy).map(([k, v]) => [k, v * n]));
  return { structuredContent: { answer: { rows: ["2026-01", "2026-02", "2026-03", "2026-04"].flatMap((period) => [...states.map((r) => ({ period, region: NAMES5[r], energy_mwh: energy, charging_mwh: made.charging * 1000 })), ...(a.region === "all" ? [{ period, region: "the NEM", energy_mwh: times(5), charging_mwh: made.charging * 5000 }] : [])]), next_page: null } } };
};
const one = { what: "generation", regions: ["nsw"], period: "dates", from: "2026-12-20" }, year = { ...one, from: "2026-01-01", to: "2026-04-30" };
keep("byFuel", await drawChart(one, grid(true), now)); keep("byFuelVic", await drawChart({ ...one, regions: ["vic"] }, grid(true), now)); keep("byFuelNem", await drawChart({ ...one, regions: ["nem"] }, grid(true), now));
keep("notApart", await drawChart(one, grid(false), now)); keep("gappy", await drawChart(one, grid(true, (i) => i > 99 && i < 120), now));
keep("fuelMonths", await drawChart(year, grid(true), now)); keep("fuelMonthsNem", await drawChart({ ...year, regions: ["nem"] }, grid(true), now)); keep("monthsNotApart", await drawChart(year, grid(false), now));
out.partsAsked = asks.filter(([n]) => n === "fuel_parts").map(([, a]) => a).slice(0, 3);
const c = await at("botcolours.js"), { PART_OF } = await at("more/fuel_parts.js"), { runTool } = await at("mcp.js");
out.colours = { bands: Object.fromEntries([...c.BANDS, ...c.USED].map(([k, , v]) => [k, v])), load: c.LOAD, links: Object.fromEntries(["Terranora", "QNI", "Basslink", "Murraylink", "Heywood", "VNI", "EnergyConnect"].map((k) => [k, c.linkColour(k)])), edged: ["#8B4513", "#666666", "#473593", "#600060", "#008000", "#FFA500"].filter((x) => c.edgeOf(x)) };
out.partOf = PART_OF;
// The parts as they're read from the units' files, by day and by month.
const unit = (fuel, kind, out_mwh, used_mwh) => ({ fuel, kind, out_mwh, used_mwh }), FILES = { "status.json": { latest_day: "2026-12-24", newest_day: "2026-12-24" },
  "units/output/month/nsw/2026-11.json": { dates: ["2026-11-01", "2026-11-02", "2026-11-03"], days_held: ["2026-11-01", "2026-11-02"], units: { SHGEN: unit("hydro", "generator", [10, 20, 99], [0, 0, 0]), TUMUT3: unit("hydro", "generator", [500, 500, 500], [0, 0, 0]), SNOWYP: unit("hydro", "load", [0, 0, 0], [70, null, 9]), BWTR1: unit("other", "generator", [5, 6, 7], [0, 0, 0]), HPR1: unit("battery", "bidirectional", [40, 40, 40], [50, 50, 50]) } },
  "units/output/nsw/2026-11-20.json": { about: { SHGEN: unit("hydro", "generator"), SHPUMP: unit("hydro", "load"), SNOWYP: unit("hydro", "load"), ERGT01: unit("other", "generator"), ER01: unit("coal", "generator") }, units: { SHGEN: many(288, (i) => (i ? 100 : null)), SHPUMP: many(288, () => 40), SNOWYP: many(288, () => 200), ERGT01: many(288, () => 3), ER01: many(288, () => 600) } } };
const files = { SITE_ENV: "dev", SITE: { get: async (k) => (FILES[k] ? { text: async () => JSON.stringify(FILES[k]) } : null), head: async () => null } }, parts = async (a) => (await runTool(files, "fuel_parts", a, now, null)).structuredContent;
out.partsByDay = (await parts({ region: "nsw", from: "2026-11-01", to: "2026-11-03", detail: "daily" })).answer.rows; out.partsByMonth = (await parts({ region: "nsw,vic", from: "2026-11-01", to: "2026-11-02", detail: "monthly" })).answer.rows;
FILES["units/output/month/sa/2026-11.json"] = { dates: ["2026-11-01"], days_held: ["2026-11-01"], units: { ANGAST1: unit("other", "generator", [44], [0]) } };
out.partsOfOne = (await parts({ region: "sa", from: "2026-11-01", to: "2026-11-01", detail: "monthly" })).answer; out.partsOfAll = (await parts({ region: "nsw,sa", from: "2026-11-01", to: "2026-11-01", detail: "monthly" })).answer;
FILES["units/output/nsw/2026-12-24.json"] = { about: {}, units: {} };
out.forecasts = await (async () => { const f = { ...files, SITE: { ...files.SITE, get: async (k) => (k === "_collect/forecast/latest.json" ? { text: async () => JSON.stringify({ made_at: "2026-12-25T20:01", ends: ["2026-12-25T20:30"], regions: { nsw: { price: [1], demand: [1], net_imports: [1], wind: [1], solar: [1] } } }) } : k === "_collect/forecast/rooftop.json" ? { text: async () => JSON.stringify({ made_at: "2026-12-25T19:30", ends: ["2026-12-24T19:30", "2026-12-24T20:00", "2026-12-24T20:30"], regions: { nsw: [30, 20, 10] } }) } : files.SITE.get(k)) } };
  const at = async (from) => { const r = (await runTool(f, "fuel_parts", { region: "nsw", from, detail: "5min" }, now, null)).structuredContent.answer.rows[0]; return r && r.rooftop_forecast ? r.rooftop_forecast.flatMap((v, i) => (v === null ? [] : [[i, v]])) : null; }; return { yesterday: await at("2026-12-24"), past: await at("2026-11-20") }; })();
const fives = (await parts({ region: "nsw", from: "2026-11-20", detail: "5min" })).answer.rows[0]; out.partsByFive = Object.fromEntries(Object.entries(fives).map(([k, v]) => [k, Array.isArray(v) ? [v.length, v[0], v[1]] : v]));

// ---- Today so far: 11:50 am, with AEMO's rooftop solar estimate to 11 am and its forecast from there ----
const noon = Date.parse("2026-12-20T01:52:00Z"), soFar = (lacks = [], forecast = 1100) => async (name, a) => {
  if (name === "fuel_parts") { const r = (await grid(true)(name, a)).structuredContent.answer.rows; return { structuredContent: { answer: { rows: r.map((x) => (forecast === null || lacks.includes(x.region) ? x : { ...x, rooftop_forecast: many(288, (i) => (i >= 126 ? forecast : null)) })) } } }; }
  const r = (await grid(true)(name, a)).structuredContent.answer.intervals;
  return { structuredContent: { answer: { intervals: a.date === "2026-12-20" ? r.slice(0, 142).map((x, i) => (i >= 132 ? { ...x, rooftop: null } : x)) : r } } };
};
const nowOn = { what: "generation", regions: ["nsw"], period: "today" };
keep("today", await drawChart(nowOn, soFar(), noon)); keep("todayNone", await drawChart(nowOn, soFar([], null), noon)); keep("todayDark", await drawChart(nowOn, soFar([], 0), noon));
keep("todayNem", await drawChart({ ...nowOn, regions: ["nem"] }, soFar(), noon)); keep("todayNemLacks", await drawChart({ ...nowOn, regions: ["nem"] }, soFar(["Tasmania"]), noon));
const traded = (net) => async (n, a) => { const r = await (n === "fuel_mix" ? grid(true) : soFar())(n, a), x = r.structuredContent.answer; if (n === "day_on_the_grid") x.intervals = x.intervals.map((y, i) => ({ ...y, net_imports: net[i % 2] })); else if (x.rows && n !== "fuel_parts") x.rows = x.rows.map((y, i) => ({ ...y, net_imports_mwh: 1000 * net[y.period === "2026-02" ? 1 : 0] })); return r; };
keep("imports", await drawChart({ ...year, imports: true }, traded([500, -200]), now)); keep("importsDay", await drawChart({ ...nowOn, imports: true }, traded([500, -200]), noon)); keep("importsNem", await drawChart({ ...nowOn, regions: ["nem"], imports: true }, soFar(), noon));
keep("marketDay", await drawChart({ ...nowOn, period: "trading_day" }, soFar(), noon)); const between = async (n, a) => { const r = await soFar()(n, a), x = r.structuredContent.answer; if (x.intervals) x.intervals = x.intervals.filter((y) => y.interval_ending > a.start && y.interval_ending <= a.end); return r; };
keep("marketDayPast", await drawChart({ ...nowOn, period: "trading_day", from: "2026-12-18" }, between, noon)); keep("todayPrice", await drawChart({ what: "price_and_demand", regions: ["qld"], period: "today" }, soFar(), noon));
const early = async (name, a) => { const r = await grid(true)(name, a); if (r.structuredContent.answer.intervals) r.structuredContent.answer.intervals.length = 20; return r; };
keep("earlyPrice", await drawChart({ what: "price", regions: ["qld"], period: "today" }, early, Date.parse("2026-12-19T15:42:00Z")));

// ---- What was on offer at a time ----
const offered = async (name, a) => { asked.push([name, a]); return { structuredContent: { answer: { region: "Queensland", date: a.date || "2026-12-24", units: { "W/HOE#1": { fuel: "hydro" }, "BARRON-1": { fuel: "hydro" }, CPP_3: { fuel: "coal" }, MSTUART1: { fuel: "other" }, WDBESS1: { fuel: "battery" }, PUMP1: { fuel: "hydro" }, DR1: { fuel: "other" } },
  intervals: [{ interval_ending: a.end, price: 76.2, offers: [[-1000, 700, 600, 600, "CPP_3", 1], [49.99, 100, 90, 0, "CPP_3", 2], [50, 60, 55, 0, "BARRON-1", 1], [60, 285, 250, 0, "W/HOE#1", 3], [15000, 400, 380, 0, "MSTUART1", 10], [300, 200, 0, 0, "WDBESS1", 5]], bids_to_consume: [[40, 200, 150, 0, "WDBESS1", 2], [60, 240, 240, 0, "PUMP1", 1], [300, 30, 25, 0, "DR1", 1]] }] } } }; };
keep("bids", await drawChart({ what: "bid_stack", regions: ["qld"], from: "2026-12-24", at: "17:32" }, offered, now)); out.bidsAsked = asked.at(-1); await drawChart({ what: "bid_stack", regions: ["qld"] }, offered, now); out.bidsUsual = asked.at(-1)[1];
out.bidErrors = [await drawChart({ what: "bid_stack", regions: ["nem"] }, offered, now), await drawChart({ what: "bid_stack", regions: ["qld"], at: "6pm" }, offered, now), await drawChart({ what: "bid_stack", regions: ["qld"] }, async () => ({ structuredContent: { error: "The final bids aren't all in yet." } }), now)].map((r) => r.error);

// ---- Colours of lines and bars: by fuel, a station's by its fuel, an interconnector's ----
const UNITS = [["LYA1", "LOY YANG A POWER STATION", "Victoria", "coal", "generator"], ["BW01", "BAYSWATER POWER STATION", "New South Wales", "coal", "generator"], ["ER01", "ERARING POWER STATION", "New South Wales", "coal", "generator"], ["VP5", "VALES POINT", "New South Wales", "coal", "generator"], ["MP1", "MT PIPER", "New South Wales", "coal", "generator"],
  ["WTAHB1", "Waratah Super Battery", "New South Wales", "battery", "bidirectional"], ["PUMP1", "WIVENHOE POWER STATION", "Queensland", "hydro", "load"], ["W/HOE#1", "WIVENHOE POWER STATION", "Queensland", "hydro", "generator"]].map(([unit, station, region, fuel, kind]) => ({ unit, station, region, fuel, kind }));
const statsOf = (rows, more = {}) => async (name, a) => (name === "search" ? { structuredContent: { answer: { units: UNITS.filter((u) => u.unit === a.query || u.station === a.query) } } } : { structuredContent: { answer: stats(typeof rows === "function" ? rows(a) : rows, more) } });
const days = ["2026-12-01", "2026-12-02", "2026-12-03"], made3 = (who, v) => days.map((period, i) => ({ ...who, period, average_mw: Array.isArray(v) ? v[i] : v, energy_mwh: 24 * (Array.isArray(v) ? v[i] : v) })), of = (code, measure = "output") => { const u = UNITS.find((x) => x.unit === code); return { region: u.region, station: u.station, units: UNITS.filter((x) => x.station === u.station).map((x) => x.unit), measure }; };
const line = (interconnector, towards) => ({ interconnector, towards, measure: "flow" }), draw = (kind, rows, more = { group_by: "day" }, inputs = {}) => chartStats({ kind, inputs: { measure: "output", ...inputs } }, statsOf(rows, more));
keep("coalStations", await draw("lines", [...made3(of("LYA1"), 1500), ...made3(of("BW01"), 1400), ...made3(of("ER01"), 1300), ...made3(of("VP5"), 800)]));
keep("alike", await draw("lines", ["BW01", "ER01", "VP5", "MP1"].flatMap((u, i) => made3(of(u), 1000 + i))));
keep("battery", await draw("lines", made3(of("WTAHB1"), [100, -200, 50]))); keep("pumped", await draw("bars", made3(of("PUMP1"), [100, -200, 50])));
keep("flows", await draw("lines", [...made3(line("Basslink", "Victoria"), [300, -100, 5]), ...made3(line("QNI", "Queensland"), -400)]));
keep("eachFuel", await draw("bars", ["coal", "hydro", "wind", "battery"].map((measure) => ({ region: "the NEM", measure, period: "whole period", average_mw: 500 })), { group_by: "none" }));
keep("hours2", await draw("lines", ["06:00-09:00", "16:00-19:00"].flatMap((hours_of_day) => made3({ region: "Victoria", measure: "wind", hours_of_day }, 700))));
keep("charged", await draw("bars", (a) => a.measure.split(", ").flatMap((m) => ["New South Wales", "Victoria"].flatMap((region) => made3({ region, measure: m }, m === "charging" ? 300 : region === "Victoria" ? 300 : 210))), { group_by: "day" }, { measure: "charging" }));
{ // Part of a day that isn't over: the picture says when its figures stop; one that is over, or another day's, is as it was.
  const { covers } = await at("botstats.js"), now = Date.parse("2026-12-26T01:18:00Z"), row = (h, intervals) => ({ period: `2026-12-26 ${h}:00-${Number(h) + 1}:00`, intervals }), hours = [row("10", 12), row("11", 3)], day = (from, to, rows = hours) => ({ from, to, rows });
  out.runsTo = [covers(day("2026-12-26 06:00", "2026-12-26 18:00"), "06:00-18:00", now), covers(day("2026-12-26", "2026-12-26 (so far)"), "06:00-18:00", now), covers(day("2026-12-26 06:00", "2026-12-26 18:00", []), "", now), covers(day("2026-12-26 06:00", "2026-12-26 10:00"), "", now), covers(day("2026-12-25 06:00", "2026-12-25 18:00"), "06:00-18:00", now), covers(day("2026-12-01", "2026-12-26 (so far)"), "17:00-19:00", now), covers(day("2026-12-26", "2026-12-26 (so far)"), "17:00-19:00", now)].map((x) => x.join(". "));
}
keep("batteryDots", await chartStats({ kind: "scatter", inputs: { measure: "price, output" } }, async (name, a) => (name === "search" ? statsOf([])(name, a) : { structuredContent: { answer: pairs(100, (i) => i - 50, { of: [{ measure: "price", kind: "price", region: "New South Wales" }, { ...of("WTAHB1"), kind: "mw" }] }) } })));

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

    def test_one_time_beside_another(self):
        self.assertIn("Dec 2025", self.texts("beside")); self.assertIn("1 to 26 Dec 2026", self.texts("beside"))
        rows = self.out["beside"]["answer"]["rows"]
        self.assertEqual(([x["time"] for x in rows].count("Dec 2025"), len(rows)), (24, 48))
        self.assertEqual([x for x in self.texts("besideMonths") if len(x) == 3 and x.isalpha()], ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], "months lie over each other")
        self.assertIn("not week", self.out["besideBad"][0]); self.assertIn("within one year", self.out["besideBad"][1])

    def test_a_duration_curve(self):
        r = self.out["duration"]["answer"]["regions"][0]
        self.assertEqual((r["highest"], r["lowest"], r["intervals"]), (199.98, -16, 8640))
        self.assertAlmostEqual(r["above_this_for_that_share_of_the_time"]["50%"], 92, delta=0.5)
        self.assertAlmostEqual(r["below_zero_share_of_time_pct"], 7.4, delta=0.1)
        self.assertEqual((self.out["durationAsked"]["measure"], self.out["durationAsked"].get("group_by")), ("price, demand", None), "every 5 minutes")
        self.assertIn("Off the picture: the highest, $23,200", " ".join(self.texts("durationAll")))
        self.assertIn("100% of the time", self.texts("duration"))

    def test_a_list_as_bars(self):
        t = self.texts("asBars")
        self.assertEqual([x for x in t if x.startswith("Wind Farm Number")].__len__(), 10)
        self.assertIn("40", t)
        self.assertEqual(self.out["asBars"]["svg"].count('fill="#008000"'), 10, "wind's own colour")
        self.assertIn("\u22125", self.texts("fallsAsBars"))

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

    def test_the_colours_are_the_ones_in_common_use(self):
        self.assertEqual(self.out["colours"]["bands"], {"brown_coal": "#8B4513", "black_coal": "#666666", "gas": "#FFA500", "biomass": "#FFA500", "diesel": "#FF6600", "hydro": "#4682B4", "pumped_hydro": "#473593", "other": "#8a8f93",
            "battery": "#00FFFF", "wind": "#008000", "solar": "#FFFF00", "rooftop": "#FFF799", "battery_charging": "#009999", "pumping": "#66C2C2", "loads": "#06C2C2", "imports": "#b79cf2", "exports": "#927BAD"})
        self.assertEqual(self.out["colours"]["links"], {"Terranora": "#ff69b4", "QNI": "#9f339f", "Basslink": "#600060", "Murraylink": "#dd99dd", "Heywood": "#A050A0", "VNI": "#C080C0", "EnergyConnect": "#E6D6E6"})
        self.assertEqual(self.out["colours"]["load"], "#06C2C2")
        self.assertEqual(self.out["colours"]["edged"], ["#8B4513", "#666666", "#473593", "#600060"], "the dark ones get a light edge")

    def test_batteries_and_pumped_hydro_are_apart_and_below_zero_when_they_take_power(self):
        t, svg = self.texts("byFuel"), self.out["byFuel"]["svg"]
        for words in ("Black coal", "Gas", "Biomass", "Diesel and kerosene", "Hydro", "Pumped hydro", "Batteries", "Wind", "Solar farms", "Rooftop solar", "Batteries charging", "Pumped hydro pumping"):
            self.assertIn(words, t)
        self.assertIn("Hydro includes Tumut 3, which also pumps", " ".join(t))
        self.assertNotIn("Brown coal", t)
        path = lambda colour: [[float(y) for y in re.findall(r"[ML][-\d.]+ ([-\d.]+)", d)] for d in re.findall(rf'<path fill="{re.escape(colour)}" d="([^"]+)"', svg)]
        zero = min(path("#009999")[0])
        self.assertEqual(zero, max(path("#666666")[0]), "charging starts where coal stands")
        self.assertGreater(min(path("#66C2C2")[0]), zero, "pumping below that")
        self.assertLess(max(path("#473593")[0]), min(path("#666666")[0]), "pumped hydro's output is above the coal")
        self.assertIn('fill="url(#p1ffa500)"', svg, "biomass is striped, as it shares gas's orange")
        self.assertIn('<pattern id="p1ffa500"', svg)
        self.assertRegex(svg, r'fill="#473593" stroke="#d3d9dd"', "its square in the key has a light edge")

    def test_the_bands_add_up_to_the_tools_figures(self):
        a = self.out["byFuel"]["answer"]
        self.assertEqual(a["energy_mwh"], {k: v * 24 for k, v in {"coal": 3000, "gas": 400, "hydro": 500, "other": 200, "battery": 300, "wind": 600, "solar": 700, "rooftop": 1000}.items()} | {"batteries_charging": 13200, "pumped_hydro_pumping": 8400}, "each by itself, as in the picture")
        self.assertEqual(a["of_which_mwh"], {"black_coal": 72000, "brown_coal": 0, "pumped_hydro_generating": 3600})
        self.assertIn("each by itself", a["about"])
        self.assertEqual(self.out["byFuelVic"]["answer"]["of_which_mwh"]["brown_coal"], 72000)
        nem = self.out["byFuelNem"]["answer"]
        self.assertEqual((nem["energy_mwh"]["coal"], nem["of_which_mwh"]["black_coal"], nem["of_which_mwh"]["brown_coal"]), (360000, 216000, 144000))
        months = self.out["fuelMonthsNem"]["answer"]
        made = {k: v for k, v in months["energy_mwh_in_all"].items() if k in ("coal", "gas", "hydro", "other", "battery", "wind", "solar", "rooftop") and v > 0}
        self.assertEqual(months["biggest_first"].split(", "), [{"solar": "solar farms", "rooftop": "rooftop solar", "battery": "batteries"}.get(k, k) for k in sorted(made, key=made.get, reverse=True)])
        self.assertEqual(("charging" in months["energy_mwh_in_all"], months["energy_mwh_in_all"]["batteries_charging"], months["energy_mwh_in_all"]["pumped_hydro_pumping"]), (False, 11000000, 7000000))
        self.assertEqual(self.out["partsAsked"], [{"region": "nsw", "from": "2026-12-20", "to": "2026-12-20", "detail": "5min"}, {"region": "vic", "from": "2026-12-20", "to": "2026-12-20", "detail": "5min"}, {"region": "nsw,qld,sa,tas,vic", "from": "2026-12-20", "to": "2026-12-20", "detail": "5min"}])

    def test_where_units_readings_are_missing_the_picture_says_what_is_together(self):
        for name in ("notApart", "monthsNotApart"):
            t = self.texts(name)
            self.assertIn("Hydro, pumped hydro included", t)
            self.assertIn("Batteries charging and hydro pumping", t)
            self.assertNotIn("Pumped hydro pumping", t)
            a = self.out[name]["answer"]
            self.assertTrue("charging" in (a.get("energy_mwh") or a["energy_mwh_in_all"]) and "together, in the picture too" in a["about"])
        self.assertEqual(len(re.findall(r'<path fill="#666666"', self.out["gappy"]["svg"])), 2, "a gap in the output isn't drawn over, or as nothing")
        self.assertEqual(self.out["gappy"]["answer"]["energy_mwh"]["coal"], round(3000 * (288 - 20) / 12))

    def test_the_parts_come_from_units_readings(self):
        self.assertEqual(self.out["partsByDay"], [{"region": "New South Wales", "period": "2026-11-01", "pumped_hydro": 10, "pumping": 70, "biomass": 5, "diesel": 0}, {"region": "New South Wales", "period": "2026-11-02", "pumped_hydro": 20, "pumping": 0, "biomass": 6, "diesel": 0}])
        self.assertEqual(self.out["partsByMonth"], [{"region": "New South Wales", "period": "2026-11", "pumped_hydro": 30, "pumping": 70, "biomass": 11, "diesel": 0}])
        self.assertEqual((self.out["partsOfOne"]["rows"][0]["diesel"], self.out["partsOfOne"]["split"][-1]), (44, "diesel"), "one state's months have its diesel")
        self.assertEqual(({x["region"] for x in self.out["partsOfAll"]["rows"]}, self.out["partsOfAll"]["split"]), ({"New South Wales"}, ["pumped_hydro", "pumping"]), "for several, only the states with pumps are read")
        self.assertEqual(self.out["partsByFive"], {"region": "New South Wales", "date": "2026-11-20", "pumped_hydro": [288, 0, 100], "pumping": [288, 240, 240], "biomass": [288, 0, 0], "diesel": [288, 3, 3]})
        with open(ROOT / "data" / "display" / "other-units.csv", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(line for line in f if not line.startswith("#")) if r["group"] == "other"]
        for part, words in (("biomass", "bioenergy"), ("diesel", "liquid fuel")):
            self.assertEqual(sorted(k for k, v in self.out["partOf"].items() if v == part), sorted(r["duid"] for r in rows if r["detail"].startswith(words)), part)

    def test_lines_and_bars_take_their_fuels_colours(self):
        strokes = lambda name: re.findall(r'fill="none" stroke="([^"]+)" stroke-width="[\d.]+" stroke-linejoin="round" stroke-linecap="round"( stroke-dasharray="[^"]+")?', self.out[name]["svg"])
        light = "#d3d9dd"
        self.assertEqual([(c, bool(d)) for c, d in strokes("coalStations")], [(light, False), ("#8B4513", False), (light, False), ("#666666", False), (light, True), ("#666666", True), (light, True), ("#666666", True)], "stations of one fuel are told apart by dashes")
        self.assertEqual(len({d for c, d in strokes("coalStations")}), 3)
        self.assertTrue({"Loy Yang A (LYA1)", "Bayswater (BW01)"} <= set(self.texts("coalStations")), "the state isn't said beside a station")
        four = [c for c, d in strokes("alike")]
        self.assertEqual(len(set(four)), 4)
        self.assertNotIn("#666666", four, "past three of a fuel, a colour each")
        self.assertEqual([c for c, d in strokes("flows")], [light, "#600060", "#9f339f"])
        self.assertTrue({"Basslink to Vic", "QNI to Qld"} <= set(self.texts("flows")))
        self.assertIn("Below zero is the other way", " ".join(self.texts("flows")))
        self.assertEqual([(c, bool(d)) for c, d in strokes("hours2")], [("#008000", False), ("#008000", True)])
        fills = lambda name: re.findall(r'<rect x="[\d.]+" y="[\d.]+" width="[\d.]+" height="[\d.]+" fill="([^"]+)"', self.out[name]["svg"])
        self.assertEqual(fills("eachFuel"), ["#666666", "#4682B4", "#008000", "#00FFFF"])
        self.assertTrue({"Coal", "Hydro", "Wind", "Batteries"} <= set(self.texts("eachFuel")))
        said = " ".join(self.texts("eachFuel"))
        self.assertIn("Hydro includes pumped hydro's output. Coal is black and brown together", said)

    def test_a_battery_or_pumped_hydro_is_another_colour_when_it_takes_power(self):
        self.assertRegex(self.out["battery"]["svg"], r'<linearGradient id="z00FFFF009999y\d+"')
        self.assertRegex(self.out["battery"]["svg"], r'stroke="url\(#z00FFFF009999y\d+\)"')
        self.assertTrue({"Discharging", "Charging"} <= set(self.texts("battery")))
        self.assertTrue({"Generating", "Pumping"} <= set(self.texts("pumped")))
        self.assertEqual(re.findall(r'<rect x="[\d.]+" y="[\d.]+" width="[\d.]+" height="[\d.]+" fill="([^"]+)"', self.out["pumped"]["svg"])[:3], ["#473593", "#66C2C2", "#473593"])
        self.assertEqual(re.findall(r'<g fill="([^"]+)" stroke', self.out["batteryDots"]["svg"]), ["#00FFFF", "#009999"])

    def test_a_picture_of_part_of_today_says_when_it_stops(self):
        self.assertEqual(self.out["runsTo"], ["6 am, 26 December to 11:15 am, 26 December 2026 so far", "26 December 2026. 6 to 11:15 am so far", "6 am, 26 December to 11:15 am, 26 December 2026 so far",
            "6 am, 26 December to 10 am, 26 December 2026", "6 am, 25 December to 6 pm, 25 December 2026", "1 to 26 December 2026 so far. 5 to 7 pm", "26 December 2026 so far. 5 to 7 pm"])

    def test_batteries_charging_is_apart_from_pumping(self):
        rows = self.out["charged"]["answer"]["rows"]
        self.assertEqual({(x["region"], x["measure"], x["average_mw"]) for x in rows}, {("New South Wales", "battery_charging", 210), ("New South Wales", "pumping", 90), ("Victoria", "battery_charging", 300)})
        self.assertTrue({"New South Wales, Batteries charging", "New South Wales, Pumped hydro pumping", "Victoria, Batteries charging"} <= set(self.texts("charged")))

    def test_a_stack_of_bids_is_by_price_and_fuel(self):
        self.assertEqual(self.out["bidsAsked"], ["bid_stack", {"region": "qld", "date": "2026-12-24", "start": "17:25", "end": "17:30"}])
        self.assertEqual(self.out["bidsUsual"], {"region": "qld", "start": "17:55", "end": "18:00"}, "the newest day with bids, at 6 pm")
        a = self.out["bids"]["answer"]
        self.assertEqual([x["total_mw"] for x in a["mw_available_by_price"]], [600, 90, 305, 0, 0, 0, 380], "what was available, not all that was offered")
        self.assertEqual(a["mw_available_by_price"][2], {"price_step": "$50 to $100", "total_mw": 305, "hydro": 55, "pumped_hydro": 250, "pumping": 240})
        self.assertEqual((a["mw_available_by_price"][1]["battery_charging"], a["mw_available_by_price"][4]["loads"], a["price"]), (150, 25, 76.2))
        t = self.texts("bids")
        for words in ("Below $0", "$0 to", "and over", "Black coal", "Diesel and kerosene", "Pumped hydro", "Pumped hydro pumping", "Batteries charging", "Other loads"):
            self.assertIn(words, t)
        self.assertNotIn("Batteries", t, "none of it was available")
        self.assertIn("The price was $76/MWh", " ".join(t))
        self.assertEqual(self.out["bidErrors"], ["A bid stack is one state's: name it.", "at is a time of day, HH:MM, such as 18:00.", "The final bids aren't all in yet."])

    def test_the_last_part_of_today_has_aemos_forecast_of_rooftop_solar(self):
        svg, a, t = self.out["today"]["svg"], self.out["today"]["answer"], self.texts("today")
        self.assertIn("Rooftop solar (includes AEMO's forecast from 11 am)", t)
        self.assertNotIn("Rooftop solar", t)
        self.assertNotIn("url(#p1fff799)", svg, "one colour: the key says it")
        rest = self.out["todayNone"]["answer"]["energy_mwh"]
        self.assertEqual((a["energy_mwh"]["rooftop"], rest["rooftop"]), (round((1000 * 132 + 1100 * 10) / 12), 1000 * 11), "the figures are the picture's: to 11:50, and to 11:00 without a forecast")
        self.assertEqual({k: v for k, v in a["energy_mwh"].items() if k != "rooftop"}, {k: v for k, v in rest.items() if k != "rooftop"})
        self.assertIn('says "including AEMO\'s forecast from 11 am"', a["rooftop_solar"])
        for name in ("todayNone", "todayDark", "todayNemLacks", "byFuel"):
            self.assertNotIn("forecast", " ".join(self.texts(name)), name)
            self.assertNotIn("forecast", json.dumps(self.out[name]["answer"]), name)
        self.assertIn("rooftop solar to 11 am", " ".join(self.texts("todayNone")))
        self.assertIn("Rooftop solar (includes AEMO's forecast from 11 am)", self.texts("todayNem"))
        self.assertEqual(self.out["todayNem"]["answer"]["energy_mwh"]["rooftop"], round(5 * (1000 * 132 + 1100 * 10) / 12))

    def test_imports_only_where_they_were_asked_for(self):
        a, day = self.out["imports"]["answer"], self.out["importsDay"]["answer"]
        self.assertIn("generation by fuel, and imports", a["shows"])
        self.assertEqual((a["net_imports_mwh"], a["first"]["net_imports_mwh"], (a["from"], a["to"])), (3 * 500000 - 200000, 500000, ("2026-01-01", "2026-04-30")), "four months, one of them with more going out")
        self.assertEqual(day["net_imports_mwh"], round(71 * (500 - 200) / 12), "142 readings, in and out by turns")
        self.assertEqual((day["from"], day["to"]), ("2026-12-20 00:00", "2026-12-20 11:50"))
        for name in ("imports", "importsDay"):
            self.assertIn("Net imports from other states", self.texts(name)); self.assertIn("Net exports", self.texts(name))
        for name in ("fuelMonths", "today", "importsNem"):
            self.assertNotIn("Net imports", " ".join(self.texts(name)), name)
            self.assertNotIn("net_imports_mwh", self.out[name]["answer"], name)

    def test_the_forecast_goes_with_the_right_half_hours(self):
        # The half hours that end at 7:30 pm, 8 pm and 8:30 pm are intervals 228 to 245, counted from 0.
        self.assertEqual(self.out["forecasts"], {"yesterday": [[i, 30 - 10 * ((i - 228) // 6)] for i in range(228, 246)], "past": None})

    def test_a_day_so_far_ends_at_the_next_hour(self):
        self.assertEqual([x for x in self.texts("today") if re.fullmatch(r"\d+ [ap]m", x)], ["12 am", "2 am", "4 am", "6 am", "8 am", "10 am", "12 pm"])
        past = self.out["marketDayPast"]["answer"]
        self.assertEqual((past["from"], past["to"]), ("2026-12-18 04:00", "2026-12-19 04:00"), "an earlier one, by its date")
        self.assertNotIn("so far", past["shows"])
        self.assertEqual([x for x in self.texts("marketDay") if re.fullmatch(r"\d+ [ap]m", x)], ["4 am", "6 am", "8 am", "10 am", "12 pm"])
        self.assertEqual([x for x in self.texts("todayPrice") if re.fullmatch(r"\d+ [ap]m", x)][-1], "12 pm")
        self.assertEqual([x for x in self.texts("earlyPrice") if re.fullmatch(r"\d+ [ap]m", x)], ["12 am", "1 am", "2 am", "3 am", "4 am", "5 am", "6 am"], "six hours at the least")
        self.assertEqual([x for x in self.texts("byFuel") if re.fullmatch(r"\d+ [ap]m", x)][-1], "12 am", "a whole day is as it was")


if __name__ == "__main__":
    unittest.main()
