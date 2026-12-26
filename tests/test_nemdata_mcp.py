"""The data site's MCP server (nemdata/src/mcp.js), run in Node against a small made-up bucket: the protocol
(initialize, tools/list, tools/call, notifications, errors), what every answer carries (definitions, the data
version, NEM time, the AEMO credit and the what-not-why line), each tool's figures, the wording rules, and the
per-address limit."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from display import audit, build  # noqa: E402

HARNESS = r"""
const worker = (await import(process.argv[1])).default;
const mcp = await import(process.argv[2]);
const today = new Date(Date.now() + 10 * 3600e3).toISOString().slice(0, 10);
const arr = (n, f) => Array.from({ length: n }, (_, i) => f(i));
const objects = {
  "version.json": { version: "1.0.0" },
  "status.json": { latest_day: "2026-12-17", built_at: "2026-12-18T20:45:00+00:00" },
  "index.json": { built_at: "2026-12-18T20:45:00+00:00",
    regions: { sa: { first: "2010-11-01", last: "2026-12-17", missing: [] } }, prices: { sa: { first: "2009-07", last: "2026-12", missing: [] } },
    links: { "v-sa": { id: "V-SA", from: "VIC1", to: "SA1", first: "2009-07-01", last: "2026-12-17", missing: [] } },
    gaps: { "2024-09-05": "AEMO's own records have no output figures for some units." } },
  "setters/index.json": { months: ["2026-10", "2026-11"], newest: "2026-11", built_at: "x" },
  "bids/stats/index.json": { months: ["2009-07", "2026-10", "2026-11", "2026-12"], built_at: "x", ranges: ["Below $0", "$0 to $50", "$50 to $100", "$100 to $300", "$300 to $1,000", "$1,000 to $5,000", "$5,000 and above"] },
  "bids/stats/2026-10.json": { built_at: "bs0", month: "2026-10", first_day: "2026-10-01", days: 31, dispatch_to: "2026-11-01T00:00", offers_to: "2026-11-01T00:00", units: [
    { duid: "HPR1", station: "Hornsdale Power Reserve", region: "SA1", type: "BIDIRECTIONAL", company: "An Example Pty Ltd", fuel: "battery", energy_mwh: 3000, consumed_mwh: 4000, ran_pct: 10, consumed_pct: 15,
      capacity_mw: 150, capacity_factor_pct: 2.7, avg_price_received: 100, avg_price_paid: 30, revenue: 300000, offered_mw: [30, 0, 0, 5, 20, 30, 15] },
    { duid: "AAA1", station: "Ararat Wind Farm", region: "VIC1", type: "GENERATOR", company: "Another Co", fuel: "wind", energy_mwh: 7000, consumed_mwh: 0, ran_pct: 60, consumed_pct: 0,
      capacity_mw: 240, capacity_factor_pct: 3.9, avg_price_received: 40, avg_price_paid: null, revenue: 280000, offered_mw: [60, 0, 0, 0, 0, 0, 0] }] },
  // November: 30 days at $100 weighted on 1,000 MWh, except day 2 at $200 on 3,000 MWh; October: 31 days at $50.
  "price/sa/2026-11.json": { first_day: "2026-11-01", days: 30, built_at: "b1", weighted: arr(30, (i) => (i === 1 ? 200 : 100)), energy: arr(30, (i) => (i === 1 ? 3000 : 1000)),
    avg5: arr(30, () => 90), max5: arr(30, (i) => (i === 4 ? 15000 : 300)), min5: arr(30, (i) => (i === 7 ? -1000 : -10)), below_0: arr(30, () => 2.88 * 10), at_or_below_0: arr(30, () => 30) },
  "price/sa/2026-10.json": { first_day: "2026-10-01", days: 31, built_at: "b0", weighted: arr(31, () => 50), energy: arr(31, () => 1000),
    avg5: arr(31, () => 50), max5: arr(31, () => 100), min5: arr(31, () => 0), below_0: arr(31, () => 0), at_or_below_0: arr(31, () => 0) },
  // The monthly file holds each month's figures from the price files (for periods over a month).
  "monthly/sa.json": { built_at: "m1", months: ["2026-10", "2026-11"], days: [31, 30], weighted: [50, Math.round(((29 * 100 * 1000 + 200 * 3000) / 32000) * 100) / 100],
    energy: [31000, 32000], average: [50, 90], highest: [100, 15000], lowest: [0, -1000], below_0: [0, 864], at_or_below_0: [0, 900], counted_days: [31, 30], pending: {},
    newest_complete_day: "2026-12-17",
    // the same sums in whole numbers: cents times tenths of a MWh, tenths of a MWh, cents
    exact: { weighted_energy: [31 * 5000 * 10000, 29 * 10000 * 10000 + 20000 * 30000], energy: [310000, 320000], average: [31 * 5000, 30 * 9000] } },
  // The yearly summary holds the same daily prices as the month files.
  "summary/sa/2026.json": { built_at: "y1", dates: [...arr(31, (i) => `2026-10-${String(i + 1).padStart(2, "0")}`), ...arr(30, (i) => `2026-11-${String(i + 1).padStart(2, "0")}`)],
    price_weighted: [...arr(31, () => 50), ...arr(30, (i) => (i === 1 ? 200 : 100))], price_energy: [...arr(31, () => 1000), ...arr(30, (i) => (i === 1 ? 3000 : 1000))],
    price_avg: [...arr(31, () => 50), ...arr(30, () => 90)], price_high: [...arr(31, () => 100), ...arr(30, (i) => (i === 4 ? 15000 : 300))],
    price_low: [...arr(31, () => 0), ...arr(30, (i) => (i === 7 ? -1000 : -10))], below_0: [...arr(31, () => 0), ...arr(30, () => 28.8)],
    // energy by fuel a day: gas 10,000 MWh (12,000 on 2 November), wind 8,000, solar farms 2,000, batteries 500, rooftop 3,000;
    // charging 600 (stored above zero); unit output lacking for 9 intervals on 3 November
    intervals: arr(61, () => 288), output_intervals: arr(61, (i) => (i === 33 ? 279 : 288)), demand_avg: arr(61, () => 1000),
    demand_max: arr(61, (i) => (i === 35 ? 2500 : 1500)), demand_mwh: arr(61, () => 24000),
    mwh: { coal: arr(61, () => 0), gas: arr(61, (i) => (i === 32 ? 12000 : 10000)), hydro: arr(61, () => 0), wind: arr(61, () => 8000), solar: arr(61, () => 2000),
      battery: arr(61, () => 500), other: arr(61, () => 0), charging: arr(61, () => 600), net_imports: arr(61, () => 1000), rooftop: arr(61, () => 3000) } },
  "day/sa/2026-12-17.json": { built_at: "d1", price: arr(288, (i) => (i === 200 ? 500 : 100)), demand: arr(288, (i) => (i === 220 ? 2500 : 1500)),
    net_imports: arr(288, () => 120), charging: arr(288, () => -24),
    output: { coal: arr(288, () => 0), gas: arr(288, () => 600), hydro: arr(288, () => 0), wind: arr(288, () => 600), solar: arr(288, () => 0), battery: arr(288, () => 0), other: arr(288, () => 0) },
    rooftop_solar: { interval_minutes: 30, mw: arr(48, () => 240) }, notes: [] },
  // Today so far: the day's 288 places, figures in the first 100.
  [`live/day/sa/${today}.json`]: { built_at: "l1", price: arr(288, (i) => (i < 100 ? 80 : null)), demand: arr(288, (i) => (i < 100 ? 1400 : null)),
    net_imports: arr(288, (i) => (i < 100 ? 0 : null)), charging: arr(288, (i) => (i < 100 ? 0 : null)),
    // the mix read every other interval (about every 10 minutes), as the live panel reads it
    output: { gas: arr(288, (i) => (i < 100 && i % 2 === 0 ? 700 : null)), wind: arr(288, (i) => (i < 100 && i % 2 === 0 ? 700 : null)) }, rooftop_solar: null, notes: [] },
  // December so far: two days with every figure, a third with prices but not yet the weighted price, the rest not in.
  "price/sa/2026-12.json": { first_day: "2026-12-01", days: 31, built_at: "b2", weighted: arr(31, (i) => (i < 2 ? 80 : null)), energy: arr(31, (i) => (i < 2 ? 1000 : null)),
    avg5: arr(31, (i) => (i < 3 ? 70 : null)), max5: arr(31, (i) => (i < 3 ? 200 : null)), min5: arr(31, (i) => (i < 3 ? 5 : null)), below_0: arr(31, (i) => (i < 3 ? 0 : null)), at_or_below_0: arr(31, (i) => (i < 3 ? 0 : null)) },
  // A day when AEMO's records lack unit output for 9 intervals (13:30 to 14:10), and its rooftop estimate two half-hours.
  "day/sa/2024-09-05.json": { built_at: "g1", price: arr(288, () => 50), demand: arr(288, () => 1500), net_imports: arr(288, () => 0), charging: arr(288, () => 0),
    output: { gas: arr(288, (i) => (i >= 161 && i <= 169 ? null : 600)), wind: arr(288, (i) => (i >= 161 && i <= 169 ? null : 600)) },
    rooftop_solar: { interval_minutes: 30, mw: arr(48, (k) => (k === 30 || k === 31 ? null : 120)) }, notes: ["AEMO's own records have no output figures for some intervals."] },
  // Flow 300 MW towards SA for the first 12 hours (at the 300 MW limit for 6 of them), 200 MW back for the rest.
  "link/v-sa/2026-12-17.json": { built_at: "k1", from: "VIC1", to: "SA1", flow: arr(288, (i) => (i < 144 ? 300 : -200)),
    export_limit: arr(288, (i) => (i < 72 ? 300 : 600)), import_limit: arr(288, () => -500), price_from: arr(288, () => 90), price_to: arr(288, () => 110), notes: [] },
  // A day with the limit towards SA below zero for 8 hours (AEMO's dispatch made power flow towards Vic), a tiny flow
  // towards SA and a zero: 4 hours at the 100 MW limit towards SA, 8 hours held towards Vic, the rest 50 MW towards Vic.
  "link/v-sa/2026-12-16.json": { built_at: "k0", from: "VIC1", to: "SA1",
    flow: arr(288, (i) => (i < 48 ? 100 : i < 144 ? -150 : i === 144 ? 0.3 : i === 145 ? 0 : -50)),
    export_limit: arr(288, (i) => (i < 48 ? 100 : i < 144 ? -150 : i === 145 ? 0 : 600)), import_limit: arr(288, () => -500), price_from: arr(288, () => 90), price_to: arr(288, () => 110), notes: [] },
  // The two link days above, a value per day as the build counts them (scripts/display/summary.py link_day).
  "summary/link/v-sa/2026.json": { built_at: "sl1", link: "v-sa", year: 2026, from: "VIC1", to: "SA1", dates: ["2026-12-16", "2026-12-17"],
    intervals: [288, 288], to_intervals: [49, 144], from_intervals: [238, 144], still_intervals: [1, 0], mwh_to: [400, 3600], mwh_from: [1791.7, 2400],
    max_to: [100, 300], max_from: [150, 200], at_limit_to: [48, 72], at_limit_from: [0, 0], held_to: [0, 0], held_from: [96, 0] },
  // June 2022: rebuilt from AEMO's bid revisions; the unit list still names the gap (as before every month was in).
  "bids/unit/hpr1/2022-06.json": { built_at: "h0", duid: "HPR1", station: "Hornsdale Power Reserve", region: "SA1", fuel: "battery", type: "GENERATOR", company: "An Example Pty Ltd",
    first_day: "2022-06-01", days: 30, rebuilt: true, bids: { GEN: { prices: { "2022-06-13": arr(10, (k) => k * 10), "2022-06-14": arr(10, (k) => k * 10) }, runs: [[0, 100, 60, 0, 0, 0, 0, 0, 0, 0, 0, 40]] } },
    target: arr(30 * 288, () => 60) },
  "bids/price/sa/2022-06.json": { built_at: "bp6", region: "SA1", month: "2022-06", first_day: "2022-06-01", days: 30, price: arr(30 * 288, () => 300) },
  "bids/stack/sa/2022-06-14.json": { built_at: "s6", region: "SA1", date: "2022-06-14", price: arr(288, () => 300), rebuilt: true, units: [{ unit: "HPR1", station: "Hornsdale Power Reserve",
    company: "An Example Pty Ltd", fuel: "battery", kind: "GENERATOR", demand_response: false, bids: { GEN: { prices: { "2022-06-13": arr(10, (k) => k * 10), "2022-06-14": arr(10, (k) => k * 10) }, runs: [[0, 100, 60, 0, 0, 0, 0, 0, 0, 0, 0, 40]] } }, target: arr(288, () => 60) }] },
  "bids/units.json": { built_at: "u1", latest_day: "2026-12-17", gap: ["2021-03", "2024-07"], units: {
    hpr1: { duid: "HPR1", station: "Hornsdale Power Reserve", region: "SA1", fuel: "battery", type: "BIDIRECTIONAL", company: "An Example Pty Ltd", first: "2017-11", last: "2026-12", missing: ["2021-03"] },
    aaa1: { duid: "AAA1", station: "Ararat Wind Farm", region: "VIC1", fuel: "wind", type: "GENERATOR", company: "Another Co", first: "2017-01", last: "2026-12", missing: [] },
    dies1: { duid: "DIES1", station: "A Diesel Station", region: "QLD1", fuel: "other", fuel_detail: "liquid fuel (diesel)", type: "GENERATOR", company: "Diesel Co", first: "2020-01", last: "2026-12", missing: [] } } },
  // HPR1 in December: 100 MW available all month; 60 MW in band 1 and 40 in band 10 until 06:00 on the 17th, then 100 in band 10.
  "bids/unit/hpr1/2026-12.json": { built_at: "h1", duid: "HPR1", station: "Hornsdale Power Reserve", region: "SA1", fuel: "battery", type: "BIDIRECTIONAL",
    company: "An Example Pty Ltd", first_day: "2026-12-01", days: 31,
    bids: { GEN: { prices: { "2026-12-16": [-1000, 0, 50, 100, 200, 300, 500, 1000, 5000, 15000], "2026-12-17": [-999, 0, 50, 100, 200, 300, 500, 1000, 5000, 16000] },
      runs: [[0, 100, 60, 0, 0, 0, 0, 0, 0, 0, 0, 40], [16 * 288 + 72, 100, 0, 0, 0, 0, 0, 0, 0, 0, 0, 100]] } },
    target: arr(31 * 288, (i) => (i >= 16 * 288 && i < 16 * 288 + 12 ? 60 : i >= 16 * 288 + 12 && i < 16 * 288 + 24 ? -30 : 0)) },
  // November's 5-minute prices: $100, except on the 5th $15,000 from 16:45 to 17:10 and $500 at 17:15.
  "bids/price/sa/2026-11.json": { built_at: "bp0", region: "SA1", month: "2026-11", first_day: "2026-11-01", days: 30,
    price: arr(30 * 288, (k) => (k >= 4 * 288 + 200 && k <= 4 * 288 + 205 ? 15000 : k === 4 * 288 + 206 ? 500 : 100)) },
  // Every interval above $300 in SA's 2026 (the same as the month file's 5 November).
  "summary/spikes/sa/2026.json": { built_at: "sk1", region: "SA1", year: 2026, level: 300, dates: ["2026-11-05"], highest: [15000],
    intervals: [[[200, 15000], [201, 15000], [202, 15000], [203, 15000], [204, 15000], [205, 15000], [206, 500]]] },
  "bids/price/sa/2026-12.json": { built_at: "bp1", region: "SA1", month: "2026-12", first_day: "2026-12-01", days: 31, price: arr(31 * 288, () => 100) },
  "bids/stats/2026-11.json": { built_at: "bs1", month: "2026-11", ranges: ["Below $0", "$0 to $50", "$50 to $100", "$100 to $300", "$300 to $1,000", "$1,000 to $5,000", "$5,000 and above"],
    first_day: "2026-11-01", days: 30, dispatch_to: "2026-12-01T00:00", offers_to: "2026-12-01T00:00",
    units: [{ duid: "HPR1", station: "Hornsdale Power Reserve", region: "SA1", type: "BIDIRECTIONAL", company: "An Example Pty Ltd", fuel: "battery", energy_mwh: 5000, consumed_mwh: 6000, ran_pct: 20.5, consumed_pct: 25,
      capacity_mw: 150, capacity_factor_pct: 4.6, avg_price_received: 210.5, avg_price_paid: 40.1, revenue: 1052500, offered_mw: [10, 0, 0, 5, 20, 30, 35] },
      { duid: "AAA1", station: "Ararat Wind Farm", region: "VIC1", type: "GENERATOR", company: "Another Co", fuel: "wind", energy_mwh: 9000, consumed_mwh: 0, ran_pct: 70, consumed_pct: 0,
        capacity_mw: 240, capacity_factor_pct: 5.2, avg_price_received: 30, avg_price_paid: null, revenue: 270000, offered_mw: [50, 10, 0, 0, 0, 0, 0] },
      { duid: "GAS1", station: "A Gas Station", region: "SA1", type: "GENERATOR", company: "Gas Co", fuel: "gas", energy_mwh: 2000, consumed_mwh: 0, ran_pct: 5, consumed_pct: 0,
        capacity_mw: 200, capacity_factor_pct: 1.4, avg_price_received: 300, avg_price_paid: null, revenue: 600000, offered_mw: [0, 0, 20, 50, 30, 0, 100] },
      { duid: "DIES1", station: "A Diesel Station", region: "QLD1", type: "GENERATOR", company: "Diesel Co", fuel: "other", fuel_detail: null, energy_mwh: 100, consumed_mwh: 0, ran_pct: 1, consumed_pct: 0,
        capacity_mw: 50, capacity_factor_pct: 0.3, avg_price_received: 900, avg_price_paid: null, revenue: 90000, offered_mw: [0, 0, 0, 0, 0, 10, 40] }] },
  // SA's bid stack on the 17th: HPR1 as its unit file (plus bids to consume), a wind farm whose availability is below
  // its offer, and 48 gas units of ten 5 MW bands ($10 to $100) each with 50 MW available and a 20 MW target: 482
  // offer rows an interval, so 4 intervals to a page.
  "bids/stack/sa/2026-12-17.json": { built_at: "st1", region: "SA1", date: "2026-12-17", price: arr(288, (i) => 100 + i),
    units: [
      { unit: "HPR1", station: "Hornsdale Power Reserve", company: "An Example Pty Ltd", fuel: "battery", kind: "BIDIRECTIONAL", demand_response: false,
        bids: { GEN: { prices: { "2026-12-16": [-1000, 0, 50, 100, 200, 300, 500, 1000, 5000, 15000], "2026-12-17": [-999, 0, 50, 100, 200, 300, 500, 1000, 5000, 16000] },
                       runs: [[0, 100, 60, 0, 0, 0, 0, 0, 0, 0, 0, 40], [72, 100, 0, 0, 0, 0, 0, 0, 0, 0, 0, 100]] },
                LOAD: { prices: { "2026-12-16": [-500, -100, 0, 10, 20, 30, 40, 50, 60, 70], "2026-12-17": [-500, -100, 0, 10, 20, 30, 40, 50, 60, 80] },
                        runs: [[0, 50, 0, 0, 0, 0, 0, 0, 0, 0, 20, 30]] } },
        target: arr(288, (i) => (i < 12 ? 60 : i < 24 ? -30 : 0)) },
      { unit: "W1", station: "One Wind Farm", company: "Wind Co", fuel: "wind", kind: "GENERATOR", demand_response: false,
        bids: { GEN: { prices: { "2026-12-16": [-40, 0, 0, 0, 0, 0, 0, 0, 0, 20000], "2026-12-17": [-40, 0, 0, 0, 0, 0, 0, 0, 0, 20000] }, runs: [[0, 80, 200, 0, 0, 0, 0, 0, 0, 0, 0, 0]] } },
        target: arr(288, () => 75) },
      ...Array.from({ length: 48 }, (_, k) => ({ unit: `G${String(k + 1).padStart(2, "0")}`, station: `Gas ${k + 1}`, company: "Gas Co", fuel: "gas", kind: "GENERATOR", demand_response: false,
        bids: { GEN: { prices: { "2026-12-16": arr(10, (b) => 10 * (b + 1)), "2026-12-17": arr(10, (b) => 10 * (b + 1)) }, runs: [[0, 50, ...arr(10, () => 5)]] } },
        target: arr(288, () => 20) })),
    ] },
  // A day before five-minute settlement: the first half-hour's six prices average $100 (one of $600), the rest $50. The battery
  // reads 60 MW at the start of the day's last interval and 180 MW at the start of the next day.
  "day/sa/2019-01-24.json": { built_at: "d9", price: arr(288, (i) => (i < 5 ? 0 : i === 5 ? 600 : 50)), demand: arr(288, () => 1500), net_imports: arr(288, () => 0), charging: arr(288, () => -12),
    output: Object.fromEntries(["coal", "gas", "hydro", "wind", "solar", "battery", "other"].map((f) => [f, arr(288, (i) => (f === "gas" ? 120 : f === "battery" && i === 287 ? 60 : 0))])), notes: [] },
  "day/sa/2019-01-25.json": { built_at: "d9b", price: arr(288, () => 50), demand: arr(288, () => 1500), net_imports: arr(288, () => 0), charging: arr(288, () => -12),
    output: Object.fromEntries(["coal", "gas", "hydro", "wind", "solar", "battery", "other"].map((f) => [f, arr(288, () => (f === "gas" ? 120 : f === "battery" ? 180 : 0))])), notes: [] },
  // What each fuel earned on two days: gas and wind in SA, coal in the others.
  ...Object.fromEntries(["nsw", "qld", "sa", "tas", "vic"].map((r) => [`summary/revenue/${r}/2026.json`, { built_at: "rv1", region: r, year: 2026, dates: ["2026-11-01", "2026-11-02"], intervals: [288, 287],
    revenue: Object.fromEntries(["coal", "gas", "hydro", "wind", "solar", "battery", "other"].map((f) => [f, f === "wind" ? [-500, 1500] : f === (r === "sa" ? "gas" : "coal") ? [4000, 6000] : [0, 0]])),
    energy_mwh: Object.fromEntries(["coal", "gas", "hydro", "wind", "solar", "battery", "other"].map((f) => [f, f === "wind" ? [50, 50] : f === (r === "sa" ? "gas" : "coal") ? [40, 60] : [0, 0]])),
    charging_paid: [-20, 120], charging_mwh: [2, 2] }])),
  // Emissions: SA in December (its 17th from the third interval on; the 1st to 16th empty here), and two regions' yearly files.
  "emissions/sa/2026-12.json": { built_at: "em1", region: "SA1", month: "2026-12", factors_from: "2026-11", coal: arr(31 * 288, (i) => (i < 16 * 288 + 2 || i >= 17 * 288 ? null : 0)),
    gas: arr(31 * 288, (i) => (i < 16 * 288 + 2 || i >= 17 * 288 ? null : 250)), other: arr(31 * 288, (i) => (i < 16 * 288 + 2 || i >= 17 * 288 ? null : 1.5)),
    sent_out_mw: arr(31 * 288, (i) => (i < 16 * 288 + 2 || i >= 17 * 288 ? null : 1000)) },
  ...Object.fromEntries(["nsw", "qld", "sa", "tas", "vic"].map((r, k) => [`summary/emissions/${r}/2026.json`, { built_at: "ey1", region: r, year: 2026,
    dates: ["2026-10-31", "2026-11-01", "2026-11-02"], coal_t: [100 * k, 200 * k, 300 * k], gas_t: [10, 20, 30], other_t: [1, 2, 3], sent_out_mwh: [1000, 1000, 2000], intervals: [288, 288, 280],
    factors_from: { "2026-10": "2026-10", "2026-11": "2026-11" } }])),
  "setters/day/sa/2026-12.json": { built_at: "sd1", days: { "2026-12-17": "zz--" + "02".repeat(286) } },
  "setters/2026-11.json": { built_at: "s1", month: "2026-11", labels: { coal: "Coal", gas: "Gas", battery: "Batteries" }, words: "This shows which offers set the price, as AEMO records them. It says nothing about why.",
    regions: { all: { intervals: 8640, no_offer: 0, adjusted: 0, missing: 0, share: { coal: 50, gas: 30, battery: 20 }, by_hour: { coal: arr(24, () => 50) }, avg_offer: { coal: 80, gas: 120, battery: 150 } },
               SA1: { intervals: 8640, no_offer: 0, adjusted: 0, missing: 0, share: { gas: 70, battery: 30 }, by_hour: {}, avg_offer: { gas: 130, battery: 160 },
                      units: { GAS1: 6048, HPR1: 2592 }, companies: { "An Example Pty Ltd": 2592, "Gas Co": 6048 } } },
    unit_info: { GAS1: ["Gas Town", "Gas Co", "gas"], HPR1: ["Hornsdale Power Reserve", "An Example Pty Ltd", "battery"] } },
  // SA's 1 November, interval by interval: adjusted, none recorded, a battery, a battery and gas together; the rest not built.
  "setters/units/sa/2026-11.json": { built_at: "su1", region: "SA1", month: "2026-11",
    units: { GAS1: ["Gas Town", "Gas Co", "gas"], HPR1: ["Hornsdale Power Reserve", "An Example Pty Ltd", "battery"] },
    days: { "2026-11-01": ["adjusted", [], [["HPR1", 150.5, "gen"]], [["GAS1", 120, "gen"], ["HPR1", 120, "gen"]], ...arr(284, () => null)] } },
  "record/built.json": { built_at: "r1", first_year: 2011, kinds: ["black_coal", "gas", "wind", "solar", "battery"], method: "A unit counts in the calendar year it first sent 1 MW or more.",
    labels: { black_coal: "Black coal", gas: "Gas", wind: "Wind", solar: "Solar farms", battery: "Batteries" }, newest_reading: "2026-12-17T04:00",
    units: [{ duid: "W1", station: "One Wind Farm", region: "SA1", kind: "wind", capacity_mw: 100, added_mw: 100, first_generated: "2015-03-01" },
            { duid: "W2", station: "Two Wind Farm", region: "VIC1", kind: "wind", capacity_mw: 200, added_mw: 200, first_generated: "2020-03-01" },
            { duid: "S1", station: "Sun Farm", region: "SA1", kind: "solar", capacity_mw: 50, added_mw: 50, first_generated: "2020-06-01" }] },
};
// October's counts, and the rest of November's price setters: an interval with none recorded, the rest not built. September has no files.
objects["setters/2026-10.json"] = { ...objects["setters/2026-11.json"], month: "2026-10" };
for (const r of ["nsw", "qld", "sa", "tas", "vic"]) {
  const f = (objects[`setters/units/${r}/2026-11.json`] = objects[`setters/units/${r}/2026-11.json`] || { built_at: "su1", month: "2026-11", units: {}, days: {} });
  for (let d = 1; d <= 30; d += 1) f.days[`2026-11-${String(d).padStart(2, "0")}`] ||= [[], ...arr(287, () => null)];
}
objects["setters/units/tas/2026-11.json"].days["2026-11-30"] = arr(288, () => null);   // a day with nothing in it
objects["bids/stack/sa/2026-12-16.json"] = { ...objects["bids/stack/sa/2026-12-17.json"], date: "2026-12-16" };
let reads = 0;
const SITE = { async get(k) { reads += 1; return k in objects ? { text: async () => JSON.stringify(objects[k]) } : null; } };
// Cloudflare's edge cache, as a map; and the usage counter, as a list of data points.
const edge = new Map();
globalThis.caches = { default: { async match(k) { const r = edge.get(typeof k === "string" ? k : k.url); return r ? r.clone() : undefined; },
                                 async put(k, r) { edge.set(typeof k === "string" ? k : k.url, r.clone()); } } };
const points = [];
const USAGE = { writeDataPoint(p) { points.push(p); } };
const ASSETS = { fetch: async () => new Response("static", { status: 200 }) };
let n = 0;
async function rpc(body, { method = "POST", env = { SITE, ASSETS }, headers = {} } = {}) {
  const res = await worker.fetch(new Request("https://nemdata.test/mcp", { method, headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream", ...headers },
    body: method === "POST" ? (typeof body === "string" ? body : JSON.stringify(body)) : undefined }), env, { waitUntil() {} });
  const text = await res.text();
  return { status: res.status, type: res.headers.get("content-type"), allow: res.headers.get("allow"), location: res.headers.get("location"), retry: res.headers.get("retry-after"), session: res.headers.get("mcp-session-id"), timing: res.headers.get("server-timing"), body: text && (res.headers.get("content-type") || "").startsWith("application/json") ? JSON.parse(text) : null, raw: text };
}
const call = async (name, args) => (await rpc({ jsonrpc: "2.0", id: ++n, method: "tools/call", params: { name, arguments: args } })).body.result;
const out = {};
out.init = await rpc({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "t", version: "1" } } });
out.initOld = await rpc({ jsonrpc: "2.0", id: 2, method: "initialize", params: { protocolVersion: "2024-11-05" } });
out.initOdd = await rpc({ jsonrpc: "2.0", id: 3, method: "initialize", params: { protocolVersion: "1999-01-01" } });
out.notified = await rpc({ jsonrpc: "2.0", method: "notifications/initialized" });
out.ping = await rpc({ jsonrpc: "2.0", id: 4, method: "ping" });
out.list = await rpc({ jsonrpc: "2.0", id: 5, method: "tools/list" });
out.calls = {
  whats_available: await call("whats_available", {}),
  prices_days: await call("prices", { region: "South Australia", from: "2026-11-01", to: "2026-11-30", detail: "daily" }),
  prices_audit: await call("prices", JSON.parse(process.argv[3])),
  prices_months: await call("prices", { region: "sa", from: "2026-10", to: "2026-11", detail: "monthly" }),
  prices_years: await call("prices", { region: "sa", from: "2023-11", to: "2026-11", detail: "monthly" }),
  prices_part: await call("prices", { region: "sa", from: "2026-10", to: "2026-11-10", detail: "monthly" }),
  prices_so_far: await call("prices", { region: "sa", from: "2026-12", detail: "monthly" }),
  prices_5: await call("prices", { region: "sa", from: "2026-12-16", to: "2026-12-17" }),
  prices_5_all: await call("prices", { from: "2026-12-01", to: "2026-12-17" }),
  prices_5_gap: await call("prices", { region: "sa, vic", from: "2024-09-05" }),
  prices_5_year: await call("prices", { region: "sa", from: "2026-01-01", to: "2026-12-17", page: 2 }),
  prices_daily_two: await call("prices", { region: "sa,vic", from: "2026-10-30", to: "2026-11-02", detail: "daily" }),
  gap_day: await call("day_on_the_grid", { region: "sa", date: "2024-09-05" }),
  mix_5: await call("fuel_mix", { region: "sa", from: "2026-12-17" }),
  mix_5_all: await call("fuel_mix", { from: "2026-12-16", to: "2026-12-17", page: 8 }),
  mix_5_gap: await call("fuel_mix", { from: "2026-12-16", to: "2026-12-17", page: 2 }),
  rev_5: await call("fuel_revenue", { region: "sa", from: "2026-12-17" }),
  rev_5_old: await call("fuel_revenue", { region: "sa", from: "2019-01-24" }),
  rev_monthly: await call("fuel_revenue", { from: "2026-11", detail: "monthly" }),
  em_5: await call("emissions", { region: "sa", from: "2026-12-16", to: "2026-12-17" }),
  em_daily: await call("emissions", { region: "vic, sa", from: "2026-11", detail: "daily" }),
  em_monthly_all: await call("emissions", { from: "2026-10", to: "2026-11", detail: "monthly" }),
  mix_today: await call("fuel_mix", { region: "sa", from: today }),
  mix_daily: await call("fuel_mix", { region: "sa", from: "2026-11", detail: "daily" }),
  mix_monthly_all: await call("fuel_mix", { from: "2026-10", to: "2026-11", detail: "monthly" }),
  mix_long_all: await call("fuel_mix", { from: "2015-01", to: "2026-11", detail: "monthly", page: 6 }),
  mix_long_first: await call("fuel_mix", { from: "2015-01", to: "2026-11", detail: "monthly" }),
  prices_today: await call("prices", { region: "sa", from: today, detail: "daily" }),
  prices_today_5: await call("prices", { region: "sa", from: today }),
  day: await call("day_on_the_grid", { region: "sa", date: "2026-12-17" }),
  day_default: await call("day_on_the_grid", { region: "sa" }),
  today: await call("day_on_the_grid", { region: "sa", date: today }),
  day_hourly: await call("day_on_the_grid", { region: "sa", date: "2026-12-17", detail: "hourly" }),
  today_hourly: await call("day_on_the_grid", { region: "sa", date: today, detail: "hourly" }),
  flows_hourly: await call("power_flows", { link: "v-sa", date: "2026-12-17", detail: "hourly" }),
  bids_hourly: await call("unit_bids", { unit: "hpr1", date: "2026-12-17", detail: "hourly" }),
  day_null: await call("day_on_the_grid", { region: "sa", date: "2026-12-17", detail: null }),
  sp: await call("price_spikes", { region: "sa", from: "2026-11" }),
  fl_named: await call("interconnector_flows", { link: "Heywood", from: "2026-12-17", detail: "daily" }),
  pf_named: await call("power_flows", { link: "heywood interconnector", date: "2026-12-17", detail: "hourly" }),
  setters_fuels: await call("who_set_the_price", { from: "2026-10", to: "2026-11", detail: "fuels" }),
  search_diesel: await call("search", { query: "diesel" }),
  sp_low: await call("price_spikes", { region: "sa", from: "2026-11", level: 299, page: 3 }),
  sp_all: await call("price_spikes", { from: "2026-10", to: "2026-11", level: 1000 }),
  rk: await call("rank_units", { month: "2026-11" }),
  rk_below: await call("rank_units", { region: "sa", month: "2026-11", by: "share_offered_below_zero" }),
  rk_two: await call("rank_units", { region: "sa, vic", from: "2026-10", to: "2026-11" }),
  rk_wind: await call("rank_units", { month: "2026-11", fuel: "wind" }),
  rk_low: await call("rank_units", { month: "2026-11", by: "capacity", order: "lowest_first" }),
  uh_5: await call("unit_history", { unit: "hpr1", from: "2026-12-16", to: "2026-12-17" }),
  uh_daily: await call("unit_history", { unit: "HPR1", from: "2026-12-16", to: "2026-12-17", detail: "daily" }),
  uh_station: await call("unit_history", { station: "hornsdale", from: "2026-12-17", detail: "daily" }),
  uh_monthly: await call("unit_history", { unit: "HPR1", from: "2026-11", detail: "monthly" }),
  uh_long: await call("unit_history", { unit: "HPR1", from: "2026-12-01", to: "2026-12-17" }),
  stack: await call("bid_stack", { region: "sa", date: "2026-12-17", start: "16:00", end: "18:00" }),
  stack_p6: await call("bid_stack", { region: "sa", date: "2026-12-17", start: "16:00", end: "18:00", page: 12 }),
  stack_night: await call("bid_stack", { region: "sa", date: "2026-12-17", start: "00:00", end: "02:00" }),
  stack_charging: await call("bid_stack", { region: "sa", date: "2026-12-17", start: "01:00", end: "01:10" }),
  stack_hourly: await call("bid_stack", { region: "sa", date: "2026-12-17", start: "16:00", end: "18:00", detail: "hourly" }),
  stack_fuel: await call("bid_stack", { region: "sa", date: "2026-12-17", start: "16:00", end: "16:10", group_by: "fuel" }),
  stack_steps: await call("bid_stack", { region: "sa", date: "2026-12-17", start: "16:00", end: "16:05", group_by: "fuel_and_price_step" }),
  stack_day: await call("bid_stack", { region: "sa", date: "2026-12-17" }),
  stack_nosetters: await call("bid_stack", { region: "sa", date: "2026-12-16", start: "16:00", end: "16:05" }),
  search_region: await call("search", { region: "sa" }),
  search_fuel: await call("search", { fuel: "wind" }),
  flows: await call("power_flows", { link: "V-SA", date: "2026-12-17" }),
  fl_5: await call("interconnector_flows", { link: "v-sa", from: "2026-12-16", to: "2026-12-17" }),
  fl_5_all: await call("interconnector_flows", { from: "2026-12-17" }),
  fl_daily: await call("interconnector_flows", { link: "V-SA", from: "2026-12-16", to: "2026-12-17", detail: "daily" }),
  fl_monthly: await call("interconnector_flows", { from: "2026-12", detail: "monthly" }),
  flows_held: await call("power_flows", { link: "v-sa", date: "2026-12-16" }),
  search: await call("search", { query: "farm" }),
  search_company: await call("search", { query: "example" }),
  bids: await call("unit_bids", { unit: "hpr1", date: "2026-12-17" }),
  setters: await call("who_set_the_price", {}),
  setters_sa: await call("who_set_the_price", { month: "2026-11", region: "sa", detail: "monthly" }),
  setters_nem: await call("who_set_the_price", { month: "2026-11", detail: "monthly" }),
  setters_nem_2: await call("who_set_the_price", { month: "2026-11", detail: "monthly", page: 2 }),
  setters_range: await call("who_set_the_price", { from: "2026-10", to: "2026-11", detail: "monthly" }),
  setters_beyond: await call("who_set_the_price", { from: "2026-11", to: "2027-01", detail: "fuels" }),
  setters_beyond_5: await call("who_set_the_price", { from: "2026-11", to: "2026-12", region: "sa" }),
  built_p2: await call("whats_been_built", { page: 1 }),
  setters_sa_5: await call("who_set_the_price", { month: "2026-11", region: "sa" }),
  built: await call("whats_been_built", { kind: "wind" }),
  built_sa: await call("whats_been_built", { region: "sa", from_year: 2016 }),
};
out.timingCold = (await rpc({ jsonrpc: "2.0", id: 70, method: "tools/call", params: { name: "who_set_the_price", arguments: { month: "2026-11", region: "all" } } })).timing;
out.timingWarm = (await rpc({ jsonrpc: "2.0", id: 71, method: "tools/call", params: { name: "who_set_the_price", arguments: { month: "2026-11", region: "all" } } })).timing;
out.stackErrors = { early: await call("bid_stack", { region: "sa", date: "2026-12-18" }), earlyUnit: await call("unit_bids", { unit: "hpr1", date: "2026-12-18" }), page: await call("bid_stack", { region: "sa", date: "2026-12-17", start: "16:00", end: "18:00", page: 13 }),
  order: await call("bid_stack", { region: "sa", date: "2026-12-17", start: "18:00", end: "16:00" }),
  time: await call("bid_stack", { region: "sa", date: "2026-12-17", start: "4pm" }),
  missing: await call("bid_stack", { region: "nsw", date: "2026-12-17" }),
  gap: await call("bid_stack", { region: "sa", date: "2022-06-13" }) };
out.rebuilt = { bids: await call("unit_bids", { unit: "HPR1", date: "2022-06-14" }), stack: await call("bid_stack", { region: "sa", date: "2022-06-14", start: "16:00", end: "16:30" }),
  daily: await call("unit_history", { unit: "HPR1", from: "2022-06-14", detail: "daily" }), five: await call("unit_history", { unit: "HPR1", from: "2022-06-14" }),
  now: await call("unit_bids", { unit: "HPR1", date: "2026-12-17" }) };
// A question the words alone rule out reads no file.
const r1_ = reads;
out.checkAnswer = await call("search", { query: "h" });
out.checkReads = reads - r1_;
// A repeated question reads no files.
const r0 = reads;
out.repeat = await call("prices", { from: "2026-11-01", region: "South Australia", to: "2026-11-30", detail: "daily" });
out.repeatReads = reads - r0;
// The same long periods with no monthly file (the price files, day by day): exactly the same figures.
{
  const cache = await import(process.argv[2].replace(/mcp\.js$/, "cache.js"));
  const kept = objects["monthly/sa.json"];
  delete objects["monthly/sa.json"]; edge.clear(); cache.forget();
  out.calls.prices_years_files = await call("prices", { region: "sa", from: "2023-11", to: "2026-11", detail: "monthly" });
  out.calls.prices_part_files = await call("prices", { region: "sa", from: "2026-10", to: "2026-11-10", detail: "monthly" });
  // a monthly file written against another newest day is passed over for the price files
  objects["monthly/sa.json"] = { ...kept, newest_complete_day: "2026-12-16" }; edge.clear(); cache.forget();
  out.calls.prices_other_newest = await call("prices", { region: "sa", from: "2023-11", to: "2026-11", detail: "monthly" });
  objects["monthly/sa.json"] = kept; edge.clear(); cache.forget();
  // a unit file built before a unit was regrouped: the unit list's group is given
  const unitKept = objects["bids/unit/hpr1/2026-12.json"];
  objects["bids/unit/hpr1/2026-12.json"] = { ...unitKept, fuel: "other" }; edge.clear(); cache.forget();
  out.calls.ub_regrouped = await call("unit_bids", { unit: "hpr1", date: "2026-12-17" });
  objects["bids/unit/hpr1/2026-12.json"] = unitKept; edge.clear(); cache.forget();
}
// Spike pages: 40 months of one interval a day fill 36 price files, then a second page; days in the bid archive's gap
// read a file each; a day that may hold all 288 intervals costs about 5.9 KB.
{
  const months = Array.from({ length: 40 }, (_, i) => `${2015 + Math.floor(i / 12)}-${String(1 + (i % 12)).padStart(2, "0")}-01`);
  out.spikePages = { months: mcp.spikePages(months.map((d) => [d, "sa", 1]), today).map((p) => p.length),
    gap: mcp.spikePages(Array.from({ length: 40 }, (_, i) => [`2022-01-${String(1 + (i % 28)).padStart(2, "0")}`, i < 28 ? "sa" : "vic", 1]), today).map((p) => p.length),
    full: mcp.spikePages(Array.from({ length: 25 }, (_, i) => [`2026-11-${String(1 + i).padStart(2, "0")}`, "sa", 288]), today).map((p) => p.length) };
}
out.keep = { live: mcp.keepFor([{ file: "/data/live/day/sa/2026-12-19.json" }], Date.now()),
  finished: mcp.keepFor([{ file: "/data/price/sa/2015-06.json" }, { file: "/data/setters/2015-06.json" }], Date.now()),
  index: mcp.keepFor([{ file: "/data/price/sa/2015-06.json" }, { file: "/data/status.json" }], Date.now()),
  current: mcp.keepFor([{ file: `/data/day/sa/${today}.json` }], Date.now()) };
out.errors = {
  region: await call("prices", { region: "wa", from: "2026-11" }),
  date: await call("day_on_the_grid", { region: "sa", date: "2026-02-30" }),
  detail: await call("day_on_the_grid", { region: "sa", date: "2026-12-17", detail: "minute" }),
  missing: await call("day_on_the_grid", { region: "sa", date: "2026-12-01" }),
  link: await call("power_flows", { link: "nowhere" }),
  flLink: await call("interconnector_flows", { link: "v-sa, nowhere", from: "2026-12-16" }),
  rkLong: await call("rank_units", { from: "2025-01", to: "2026-01" }),
  page0: await call("prices", { region: "nsw", from: "2026-12-01", page: 0 }),
  page0b: await call("bid_stack", { region: "sa", date: "2026-12-17", page: 0 }),
  pageNeg: await call("rank_units", { month: "2026-11", page: -2 }),
  setters2026_12: await call("who_set_the_price", { month: "2026-12" }),
  settersGone: await call("who_set_the_price", { month: "2026-09" }),
  settersEmpty: await call("who_set_the_price", { month: "2026-11", region: "tas", page: 8 }),
  settersGoneMonthly: await call("who_set_the_price", { from: "2026-09", to: "2026-10", detail: "monthly" }),
  searchLong: await call("search", { query: "x".repeat(20000) }),
  companyLong: await call("rebids", { company: "x".repeat(20000), region: "nsw" }), aboutLong: await call("market_notices", { about: "x".repeat(20000) }), unitsLong: await call("interval_stats", { from: "2026-12-01", measure: "x".repeat(20000) }), namesLong: await call("prices", { ["x".repeat(20000)]: 1 }),
  spLow: await call("price_spikes", { from: "2026-11", level: 50 }),
  spLong: await call("price_spikes", { from: "2015-01", to: "2026-11" }),
  rkGap: await call("rank_units", { from: "2022-01", to: "2022-06" }),
  unit: await call("unit_bids", { unit: "NOPE1" }),
  gap: await call("unit_bids", { unit: "HPR1", date: "2021-03-10" }),
};
out.unknownTool = await rpc({ jsonrpc: "2.0", id: 90, method: "tools/call", params: { name: "drop_tables", arguments: {} } });
out.unknownMethod = await rpc({ jsonrpc: "2.0", id: 91, method: "sampling/createMessage" });
out.parse = await rpc("{not json");
out.get = await rpc(null, { method: "GET" });
out.getAny = await rpc(null, { method: "GET", headers: { Accept: "*/*" } });
out.getPreview = await rpc(null, { method: "GET", headers: { Accept: "*/*", "User-Agent": "WhatsApp/2.2649.103 W" } });
out.getBrowser = await rpc(null, { method: "GET", headers: { Accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" } });
out.batch = await rpc([{ jsonrpc: "2.0", id: 92, method: "ping" }, { jsonrpc: "2.0", method: "notifications/initialized" }]);
out.badParams = await rpc({ jsonrpc: "2.0", id: 94, method: "tools/list", params: [1, 2] });
out.initNoVersion = await rpc({ jsonrpc: "2.0", id: 95, method: "initialize", params: { capabilities: {} } });
// The modern era (2026-07-28): no handshake; the version in the header and in _meta; Mcp-Method and Mcp-Name mirrored.
const M = "2026-07-28", meta = { "io.modelcontextprotocol/protocolVersion": M, "io.modelcontextprotocol/clientInfo": { name: "t", version: "1" }, "io.modelcontextprotocol/clientCapabilities": {} };
const modern = (method, params, h = {}) => rpc({ jsonrpc: "2.0", id: 100, method, params: { ...params, _meta: { ...meta, ...(params._meta || {}) } } },
  { headers: { "MCP-Protocol-Version": M, "Mcp-Method": method, ...(method === "tools/call" ? { "Mcp-Name": params.name } : {}), ...h } });
out.modern = {
  discover: await modern("server/discover", {}),
  list: await modern("tools/list", {}),
  call: await modern("tools/call", { name: "who_set_the_price", arguments: { month: "2026-11" } }),
  base64Name: await modern("tools/call", { name: "who_set_the_price", arguments: { month: "2026-11" } }, { "Mcp-Name": `=?base64?${btoa("who_set_the_price")}?=` }),
  nameMismatch: await modern("tools/call", { name: "who_set_the_price", arguments: {} }, { "Mcp-Name": "search" }),
  noMethodHeader: await rpc({ jsonrpc: "2.0", id: 101, method: "tools/list", params: { _meta: meta } }, { headers: { "MCP-Protocol-Version": M } }),
  metaMismatch: await rpc({ jsonrpc: "2.0", id: 102, method: "tools/list", params: { _meta: { ...meta, "io.modelcontextprotocol/protocolVersion": "2025-11-25" } } }, { headers: { "MCP-Protocol-Version": M, "Mcp-Method": "tools/list" } }),
  unknownMethod: await modern("sampling/createMessage", {}),
  unsupported: await rpc({ jsonrpc: "2.0", id: 103, method: "tools/list" }, { headers: { "MCP-Protocol-Version": "1999-01-01" } }),
  legacyHeader: await rpc({ jsonrpc: "2.0", id: 104, method: "tools/list" }, { headers: { "MCP-Protocol-Version": "2025-11-25" } }),
  sessionIgnored: await modern("tools/list", {}, { "Mcp-Session-Id": "not-one-of-ours-0001" }),
};
// Arguments checked against each tool's schema, naming what's wrong; errors carry the data version.
out.args = {
  missingRegion: await call("day_on_the_grid", { date: "2026-11-01" }),
  missingUnit: await call("unit_bids", {}),
  unknown: await call("whats_available", { foo: 1 }),
  misspelt: await call("prices", { region: "sa", form: "2026-11" }),
  years: await call("whats_been_built", { from_year: 2020, to_year: 2015 }),
  yearText: await call("whats_been_built", { from_year: "2016" }),
  page2: await call("search", { query: "an", offset: 1 }),
};
const counts = {};
const SCRAPE = { async limit({ key }) { counts[key] = (counts[key] || 0) + 1; return { success: counts[key] <= 1 }; } };
out.limited = [];
for (let i = 0; i < 2; i++) out.limited.push(await rpc({ jsonrpc: "2.0", id: 93, method: "ping" }, { env: { SITE, ASSETS, SCRAPE }, headers: { "CF-Connecting-IP": "203.0.113.5" } }));
// The MCP limits: 2 a session and 6 an address here, the address checked first; SCRAPE not used where MCP_ADDRESS is bound.
const used = { address: {}, session: {}, scrape: 0 };
const MCP_ADDRESS = { async limit({ key }) { used.address[key] = (used.address[key] || 0) + 1; return { success: used.address[key] <= 6 }; } };
const MCP_SESSION = { async limit({ key }) { used.session[key] = (used.session[key] || 0) + 1; return { success: used.session[key] <= 2 }; } };
const SCRAPE2 = { async limit() { used.scrape += 1; return { success: true }; } };
const env2 = { SITE, ASSETS, SCRAPE: SCRAPE2, MCP_ADDRESS, MCP_SESSION, USAGE };
const ip = { "CF-Connecting-IP": "198.51.100.7" };
const opened = await rpc({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-06-18" } }, { env: env2, headers: ip });
const sid = opened.session;
out.sessions = { first: sid, second: (await rpc({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-11-25" } }, { env: env2, headers: ip })).session,
  inSession: [] };
for (let i = 0; i < 3; i++) out.sessions.inSession.push((await rpc({ jsonrpc: "2.0", id: 2, method: "ping" }, { env: env2, headers: { ...ip, "Mcp-Session-Id": sid } })).status);
out.sessions.limitedBody = (await rpc({ jsonrpc: "2.0", id: 9, method: "ping" }, { env: { ...env2, MCP_ADDRESS: { async limit() { return { success: true }; } } }, headers: { ...ip, "Mcp-Session-Id": sid } })).body;
out.sessions.newSession = (await rpc({ jsonrpc: "2.0", id: 3, method: "ping" }, { env: env2, headers: { ...ip, "Mcp-Session-Id": out.sessions.second } })).status;
out.sessions.addressAfter = (await rpc({ jsonrpc: "2.0", id: 4, method: "initialize", params: { protocolVersion: "2025-11-25" } }, { env: env2, headers: ip })).status;
out.sessions.unknown = await rpc({ jsonrpc: "2.0", id: 5, method: "ping" }, { headers: { "Mcp-Session-Id": "another-session-0001" } });
out.sessions.forged = (await rpc({ jsonrpc: "2.0", id: 6, method: "ping" }, { headers: { "Mcp-Session-Id": sid.slice(0, -1) + (sid.endsWith("0") ? "1" : "0") } })).status;
out.sessions.scrapeUsed = used.scrape;
// Usage counts: one data point per /data/ and /mcp request, with no address in it.
points.length = 0;
await worker.fetch(new Request("https://nemdata.test/data/status.json", { headers: ip }), { SITE, ASSETS, USAGE }, { waitUntil() {} });
await worker.fetch(new Request("https://nemdata.test/data/nope.json", { headers: ip }), { SITE, ASSETS, USAGE }, { waitUntil() {} });
await rpc({ jsonrpc: "2.0", id: 5, method: "tools/call", params: { name: "whats_available", arguments: {} } }, { env: { SITE, ASSETS, USAGE }, headers: ip });
await worker.fetch(new Request("https://nemdata.test/health", { headers: ip }), { SITE, ASSETS, USAGE }, { waitUntil() {} });
await worker.fetch(new Request("https://nemdata.test/prices", { headers: ip }), { SITE, ASSETS, USAGE }, { waitUntil() {} });
const refuse = { async limit() { return { success: false }; } };
await rpc({ jsonrpc: "2.0", id: 6, method: "ping" }, { env: { SITE, ASSETS, USAGE, MCP_ADDRESS: refuse }, headers: ip });
out.points = points;
out.waited = [mcp.waited([["storage", 0, 100], ["storage", 50, 150], ["storage", 200, 210], ["metadata", 0, 500]], "storage"), mcp.waited([], "storage")];
out.credit = mcp.CREDIT; out.whatNotWhy = mcp.WHAT_NOT_WHY; out.today = today;
out.answerKeys = [...edge.keys()].filter((k) => k.includes("/mcp-answers/")).slice(0, 3);
process.stdout.write(JSON.stringify(out));
"""

BANNED = re.compile(r"\b(gaming|withholding|manipulat\w*|gouging|strategic|exploit\w*|collusion|rort\w*|profiteer\w*|suspicious|deliberately)\b"
                    r"|in order to|to drive up prices", re.I)


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Mcp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        site = ROOT / "nemdata" / "src"
        run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (site / "index.js").as_uri(), (site / "mcp.js").as_uri(),
                              json.dumps(audit.period_question("sa", "2026-10-05", "2026-11-10"))],
                             capture_output=True, text=True, timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.r = json.loads(run.stdout)
        cls.c = {k: (v["structuredContent"] if v and "structuredContent" in v else json.loads(v["content"][0]["text"])) for k, v in cls.r["calls"].items()}

    def test_initialize(self):
        res = self.r["init"]["body"]["result"]
        self.assertEqual(res["protocolVersion"], "2025-06-18")
        self.assertEqual(res["serverInfo"]["name"], "nemdata")
        self.assertIn("tools", res["capabilities"])
        self.assertIn("nothing about why", res["instructions"])
        self.assertEqual(self.r["initOld"]["body"]["result"]["protocolVersion"], "2024-11-05", "an older client's version is kept")
        self.assertEqual(self.r["initOdd"]["body"]["result"]["protocolVersion"], "2025-11-25", "else the newest of the handshake era")
        self.assertEqual((self.r["notified"]["status"], self.r["notified"]["raw"]), (202, ""), "a notification gets 202 and no body")
        self.assertEqual(self.r["ping"]["body"]["result"], {}, "no resultType for clients before 2026-07-28")

    def test_eight_read_only_tools(self):
        tools = self.r["list"]["body"]["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], ["whats_available", "prices", "price_spikes", "day_on_the_grid", "fuel_mix", "fuel_revenue", "emissions", "power_flows", "interconnector_flows", "search", "unit_bids",
                                                       "unit_output", "frequency_prices", "network_limits", "price_forecast", "market_notices", "rebids", "unit_history", "rank_units", "bid_stack", "who_set_the_price", "whats_been_built",
                                                       "records", "price_spike_detail", "emissions_of_power_used", "curtailment", "fuel_types", "batteries", "bid_changes", "model_2050", "prices_in_todays_dollars", "projects_and_closures", "temperature", "forecast_record", "frequency_earnings", "interval_stats", "sudden_stops", "loss_factors", "planned_outages"])
        for t in tools:
            self.assertTrue(t["annotations"]["readOnlyHint"] and not t["annotations"]["destructiveHint"], t["name"])
            self.assertEqual(t["inputSchema"]["type"], "object")
            self.assertTrue(t["description"])

    def test_every_answer_carries_definitions_version_time_credit_and_what_not_why(self):
        self.assertEqual(self.r["credit"], build.CREDIT, "the same credit as the files")
        for k, raw in self.r["calls"].items():
            self.assertFalse(raw["isError"], f"{k}: {raw['content'][0]['text'][:200]}")
            c = self.c[k]
            self.assertTrue(c["definitions"], k)
            self.assertEqual(c["data_version"]["version"], "1.0.0", k)
            self.assertEqual((c["mcp_server_version"], c["data_files_version"]), (self.r["init"]["body"]["result"]["serverInfo"]["version"], "1.0.0"), k)
            self.assertIn("the one to give when asked which version this is", c["versions_note"], k)
            self.assertTrue(c["data_version"]["files_read"], k)
            self.assertEqual(c["time"], "NEM time (AEST, no daylight saving)", k)
            self.assertEqual(c["credit"], build.CREDIT, k)
            self.assertEqual(c["note"], "These are estimates worked out from AEMO's records. They say nothing about why." if k.startswith(("em_", "rev_"))
                             else "This shows what happened, as AEMO records it. It says nothing about why.", k)
            self.assertTrue(c["page"].startswith("https://nemdata.gencost2050.au/"), k)
            self.assertEqual(json.loads(raw["content"][0]["text"]), c, "the text and the structured answer are the same")

    def test_prices(self):
        d = self.c["prices_days"]["answer"]
        self.assertEqual((d["regions"], d["detail"], d["rows_by"], len(d["rows"]), d["pages"]), (["South Australia"], "daily", "day", 30, 1))
        w = d["whole_period"][0]
        self.assertEqual((w["region"], w["period"]), ("South Australia", "whole period"))
        self.assertEqual(w["weighted"], round((29 * 100 * 1000 + 200 * 3000) / (29 * 1000 + 3000), 2), "weighted by native demand")
        self.assertEqual((w["highest"], w["lowest"]), (15000, -1000))
        self.assertEqual(w["below_0_share_pct"], round(100 * 28.8 * 30 / (30 * 288), 2))
        self.assertEqual(round(sum(r["weighted"] * r["native_demand_mwh"] for r in d["rows"]) / sum(r["native_demand_mwh"] for r in d["rows"]), 2), w["weighted"], "the days add up to the whole period")
        checked = audit.whole_period(self.c["prices_audit"]["answer"])
        self.assertEqual(checked["days"], 37)
        self.assertFalse([k for k in audit.LONG_FIELDS if k not in checked and k != "weighted_pending"], "the daily audit's question gets the figures it compares")
        m = self.c["prices_months"]["answer"]
        self.assertEqual((m["rows_by"], [r["period"] for r in m["rows"]]), ("month", ["2026-10", "2026-11"]))
        self.assertEqual(m["rows"][0]["weighted"], 50)
        so = self.c["prices_so_far"]["answer"]["whole_period"][0]
        self.assertEqual((so["days"], so["weighted"], so["lowest"], so["average"]), (3, 80, 5, 70), "days not yet in are left out, never counted as $0")
        self.assertEqual(so["weighted_pending"], ["2026-12-03"], "a day with prices but not yet the weighted price is named as pending")
        self.assertEqual(self.c["prices_so_far"]["answer"]["newest_complete_day"], "2026-12-17")
        t = self.c["prices_today"]["answer"]
        ts = t["today_so_far"][0]
        self.assertEqual((t["whole_period"], ts["average"], ts["to"], ts["weighted"], ts["weighted_pending"]),
                         ([], 80, "08:20", None, [ts["date"]]), "today so far from the live figures; the weighted price null, named as pending")
        self.assertTrue(self.c["prices_today"]["page"].startswith("https://nemdata.gencost2050.au/#sa/"), "today alone: the grid page's today")
        y = self.c["prices_years"]["answer"]
        self.assertEqual(y["rows"], m["rows"], "whole months from the monthly file: the same figures as from the price files")
        read_years = [f["file"] for f in self.c["prices_years"]["data_version"]["files_read"]]
        self.assertIn("/data/monthly/sa.json", read_years)
        self.assertFalse([f for f in read_years if f.startswith("/data/price/")], "no price file for whole months")
        months_read = [f["file"] for f in self.c["prices_months"]["data_version"]["files_read"]]
        self.assertIn("/data/monthly/sa.json", months_read)
        self.assertFalse([f for f in months_read if f.startswith("/data/price/")], "two whole months: one read")
        for long in ("prices_years", "prices_part"):
            a, f = self.c[long]["answer"], self.c[f"{long}_files"]["answer"]
            self.assertEqual((a["whole_period"], a["rows"]), (f["whole_period"], f["rows"]), f"{long}: a long period adds up exactly as its days do")
        self.assertIn("/data/price/sa/2026-10.json", [x["file"] for x in self.c["prices_years_files"]["data_version"]["files_read"]])
        other = [x["file"] for x in self.c["prices_other_newest"]["data_version"]["files_read"]]
        self.assertIn("/data/price/sa/2026-10.json", other, "a monthly file from another newest day isn't used")
        self.assertEqual(self.c["prices_other_newest"]["answer"]["rows"], y["rows"])
        part = self.c["prices_part"]["answer"]
        self.assertEqual([r["period"] for r in part["rows"]], ["2026-10", "2026-11"])
        self.assertEqual(part["rows"][1]["days"], 10, "a month the period ends part way through comes from its own file")
        self.assertIn("/data/price/sa/2026-11.json", [f["file"] for f in self.c["prices_part"]["data_version"]["files_read"]])
        two = self.c["prices_daily_two"]["answer"]
        self.assertEqual([(r["period"], r["region"]) for r in two["rows"]], [("2026-10-30", "South Australia"), ("2026-10-31", "South Australia"),
                         ("2026-11-01", "South Australia"), ("2026-11-02", "South Australia")], "rows by date then region; Victoria has no figures here")
        self.assertEqual(two["regions"], ["South Australia", "Victoria"])

    def test_interconnector_flows_over_a_period(self):
        a = self.c["fl_5"]["answer"]
        self.assertEqual((a["interconnectors"], a["detail"], a["pages"], [(d["date"], d["interconnector"], d["from"], d["to"]) for d in a["days"]]),
                         (["v-sa"], "5min", 1, [("2026-12-16", "v-sa", "Victoria", "South Australia"), ("2026-12-17", "v-sa", "Victoria", "South Australia")]))
        d = a["days"][1]
        iv = d["intervals"]
        self.assertEqual((iv[0]["flow"], iv[287]["flow"], iv[0]["export_limit"], iv[0]["import_limit"], iv[0]["price_from"], iv[0]["price_to"], len(iv)), (300, -200, 300, -500, 90, 110, 288))
        self.assertEqual(a["link_days_on_page"], 2)
        # One shape: the same rows as power_flows for the same day.
        self.assertEqual(iv, self.c["flows"]["answer"]["intervals"])
        self.assertIn("The same rows as power_flows", self.c["fl_5"]["definitions"]["intervals"])
        self.assertEqual(self.c["fl_5_all"]["answer"]["interconnectors"], ["v-sa"], "all: every interconnector on hand")
        rows = self.c["fl_daily"]["answer"]["rows"]
        for row, k in zip(rows, ("flows_held", "flows")):
            p = self.c[k]["answer"]
            same = ("hours_VIC1_to_SA1", "hours_SA1_to_VIC1", "hours_no_flow", "mwh_VIC1_to_SA1", "mwh_SA1_to_VIC1", "largest_flow_mw", "hours_at_a_limit", "hours_held_by_a_limit", "direction")
            self.assertEqual({x: row[x] for x in same}, {x: p[x] for x in same}, f"{k}: the same day, the same names and figures as power_flows")
        self.assertEqual(rows[0]["direction"], "flow above zero is Victoria (VIC1) to South Australia (SA1); below zero the other way")
        self.assertIn("hours_SA1_to_VIC1", self.c["fl_daily"]["definitions"])
        self.assertEqual(a["days"][0]["direction"], rows[0]["direction"], "the 5-minute detail says the direction too")
        self.assertFalse([k for r in rows for k in r if "towards_to" in k or "towards_from" in k], "no to/from names left")
        m = self.c["fl_monthly"]["answer"]
        self.assertEqual((m["rows_by"], len(m["rows"]), m["rows"][0]["period"], m["rows"][0]["days"], m["rows"][0]["hours_at_a_limit"]["towards_SA1"], m["rows"][0]["hours_held_by_a_limit"]["towards_VIC1"]),
                         ("month", 1, "2026-12", 2, 10, 8))
        self.assertEqual(m["whole_period"][0]["mwh_VIC1_to_SA1"], 4000)
        self.assertIn("/data/summary/link/v-sa/2026.json", [f["file"] for f in self.c["fl_monthly"]["data_version"]["files_read"]])

    def test_what_each_fuel_earned(self):
        a = self.c["rev_5"]["answer"]
        rows = a["days"][0]["intervals"]
        self.assertEqual((a["pages"], len(rows)), (1, 288))
        self.assertEqual(rows[200], {"interval_ending": "16:45", "price": 500, "coal": 0, "gas": 25000, "hydro": 0, "wind": 25000, "solar": 0, "battery": 0, "other": 0, "charging_paid": 1000})
        old = self.c["rev_5_old"]["answer"]["days"][0]["intervals"]
        self.assertEqual([(old[i]["price"], old[i]["gas"], old[i]["charging_paid"]) for i in (0, 5, 6)], [(100, 1000, 100), (100, 1000, 100), (50, 500, 50)],
                         "settled on the half-hour's average before October 2021")
        self.assertEqual([old[i]["battery"] for i in (285, 286, 287)], [0, 125, 500], "30 MW and 120 MW on average at $50: output is the mean of the readings at the interval's start and end")
        rows = {r["region"]: r for r in self.c["rev_monthly"]["answer"]["rows"]}
        sa, nem = rows["South Australia"], rows["the NEM"]
        self.assertEqual((sa["revenue"]["gas"], sa["revenue"]["wind"], sa["revenue"]["total"], sa["share_of_revenue_pct"]["wind"]), (10000, 1000, 11000, 9.1))
        self.assertEqual((sa["average_price_received"]["gas"], sa["average_price_received"]["wind"], sa["average_price_received"]["coal"], sa["average_price_received"]["all"]), (100, 10, None, 55))
        self.assertEqual(sa["charging"], {"paid": 100, "mwh": 4, "average_price_paid": 25})
        self.assertEqual((nem["revenue"]["coal"], nem["revenue"]["total"], nem["days"], nem["days_lacking_unit_output"]), (40000, 55000, 2, ["2026-11-02"]))
        self.assertIn("before contracts", self.c["rev_5"]["definitions"]["method"])
        for k in ("rev_5", "rev_monthly"):
            self.assertRegex(self.c[k]["answer"]["estimate"], "^These are estimates: .*contracts, loss factors, fees and frequency-service payments.*use themselves")
        for k in ("em_5", "em_daily", "em_monthly_all"):
            self.assertIn("estimates, not measurements", self.c[k]["answer"]["estimate"])

    def test_emissions(self):
        a = self.c["em_5"]["answer"]
        self.assertEqual((a["page"], a["pages"], a["next_page"], a["days_without_figures"], len(a["days"])), (1, 1, None, ["2026-12-16 South Australia"], 1),
                         "two region-days a page; a day without output is named, never shown as zero")
        rows = a["days"][0]["intervals"]
        self.assertEqual((len(rows), rows[1]["total"], rows[1]["intensity"]), (288, None, None))
        self.assertEqual(rows[2], {"interval_ending": "00:15", "coal": 0, "gas": 250, "other": 1.5, "total": 251.5, "sent_out_mw": 1000, "intensity": 0.252})
        self.assertIn("an estimate, not a measurement", self.c["em_5"]["definitions"]["method"])
        for k in ("em_5", "em_monthly_all"):
            self.assertIn("a little above AEMO's own published index: about 2% for the NEM and 7% in South Australia", self.c[k]["definitions"]["intensity"])
        d = self.c["em_daily"]["answer"]
        self.assertEqual([(r["period"], r["region"], r["tonnes"]["total"]) for r in d["rows"]], [("2026-11-01", "South Australia", 422), ("2026-11-01", "Victoria", 822),
                                                                                                ("2026-11-02", "South Australia", 633), ("2026-11-02", "Victoria", 1233)])
        self.assertEqual(d["rows"][2]["days_lacking_unit_output"], ["2026-11-02"])
        m = self.c["em_monthly_all"]["answer"]
        nem = [r for r in m["rows"] if r["region"] == "the NEM"]
        self.assertEqual([(r["period"], r["days"], r["tonnes"], r["sent_out_mwh"], r["intensity"]) for r in nem],
                         [("2026-10", 1, {"coal": 1000, "gas": 50, "other": 5, "total": 1055}, 5000, 0.211),
                          ("2026-11", 2, {"coal": 5000, "gas": 250, "other": 25, "total": 5275}, 15000, 0.352)])
        whole = [r for r in m["whole_period"] if r["region"] == "the NEM"][0]
        self.assertEqual((whole["tonnes"]["total"], whole["days"]), (6330, 3), "the regions and the days add up")

    def test_fuel_mix_over_a_period(self):
        a = self.c["mix_5"]["answer"]
        self.assertEqual((a["detail"], a["pages"], len(a["days"]), a["region_days_on_page"]), ("5min", 1, 1, 1))
        d = a["days"][0]
        iv = d["intervals"]
        self.assertEqual((d["date"], d["region"], len(iv), iv[0]["gas"], iv[287]["wind"], iv[0]["charging"], iv[220]["demand"], iv[0]["net_imports"]),
                         ("2026-12-17", "South Australia", 288, 600, 600, -24, 2500, 120))
        # One shape: the same rows as day_on_the_grid, rooftop solar given for each 5 minutes of its half-hour.
        self.assertEqual(iv, self.c["day"]["answer"]["intervals"])
        self.assertIn("same in each 5 minutes of its half-hour", self.c["mix_5"]["definitions"]["intervals"])
        al = self.c["mix_5_all"]["answer"]
        self.assertEqual((al["pages"], al["page"], al["next_page"], [(x["date"], x["region"]) for x in al["days"]]),
                         (10, 8, 9, [("2026-12-17", "South Australia")]), "all five regions: a region-day a page, by date then region")
        gp = self.c["mix_5_gap"]["answer"]
        self.assertEqual((gp["days"], gp["days_without_figures"]), ([], ["2026-12-16 Queensland"]), "a region-day without figures: named, not refused")
        t = self.c["mix_today"]["answer"]["days"][0]
        self.assertEqual((t["so_far"], len(t["intervals"]), t["intervals"][0]["gas"], t["intervals"][1]["gas"]), ("08:20", 100, 700, None), "today: read every other interval")
        dl = self.c["mix_daily"]["answer"]
        self.assertEqual((dl["rows_by"], len(dl["rows"]), dl["pages"]), ("day", 30, 1))
        r = dl["rows"][1]
        self.assertEqual((r["period"], r["energy_mwh"]["gas"], r["charging_mwh"], r["net_imports_mwh"], r["demand_highest_mw"]), ("2026-11-02", 12000, -600, 1000, 1500))
        self.assertEqual(r["share_of_generation_pct"]["gas"], round(100 * 12000 / 25500, 1), "share of the fuels and rooftop solar")
        self.assertEqual(dl["rows"][2]["days_lacking_unit_output"], ["2026-11-03"])
        w = dl["whole_period"][0]
        self.assertEqual((w["days"], w["energy_mwh"]["gas"], w["energy_mwh"]["rooftop"], w["demand_highest_mw"]), (30, 29 * 10000 + 12000, 90000, 2500))
        m = self.c["mix_monthly_all"]["answer"]
        self.assertEqual([(x["period"], x["region"]) for x in m["rows"]], [("2026-10", "South Australia"), ("2026-10", "the NEM"), ("2026-11", "South Australia"), ("2026-11", "the NEM")])
        self.assertNotIn("net_imports_mwh", m["rows"][1], "the NEM's imports add up to nothing but losses: not given")
        self.assertEqual(m["rows"][3]["energy_mwh"], m["rows"][2]["energy_mwh"])
        self.assertEqual([x["region"] for x in m["whole_period"]], ["South Australia", "the NEM"])
        lg = self.c["mix_long_all"]["answer"]
        self.assertEqual((lg["pages"], lg["page"], lg["whole_period"]), (6, 6, None), "12 years, 5 regions and the NEM: 24 months a page")
        self.assertIn("add up the rows", lg["whole_period_note"])
        self.assertEqual([x["period"] for x in lg["rows"]], ["2026-10", "2026-10", "2026-11", "2026-11"])
        self.assertEqual(self.c["mix_long_first"]["answer"]["rows"], [], "an early page with no figures is empty, not refused")
        self.assertLessEqual(len([f for f in self.c["mix_long_all"]["data_version"]["files_read"] if "/summary/" in f["file"]]), 25)

    def test_prices_at_full_detail(self):
        a = self.c["prices_5"]["answer"]
        self.assertEqual((a["detail"], a["from"], a["to"], a["page"], a["pages"], a["next_page"], a["first_interval_ending"]), ("5min", "2026-12-16", "2026-12-17", 1, 1, None, "00:05"))
        self.assertEqual([(x["date"], x["region"], len(x["prices"])) for x in a["days"]], [("2026-12-16", "South Australia", 288), ("2026-12-17", "South Australia", 288)])
        self.assertEqual(a["days"][1]["prices"][0], 100)
        self.assertIn("/data/bids/price/sa/2026-12.json", [f["file"] for f in self.c["prices_5"]["data_version"]["files_read"]], "a month of 5-minute prices in one read")
        self.assertIn("prices[0] is the 5 minutes ending 00:05", self.c["prices_5"]["definitions"]["prices"])
        al = self.c["prices_5_all"]["answer"]
        self.assertEqual((al["regions"], al["pages"], al["next_page"]), (["New South Wales", "Queensland", "South Australia", "Tasmania", "Victoria"], 4, 2), "17 days, 5 regions, 5 days a page")
        self.assertEqual([x["region"] for x in al["days"]], ["South Australia"] * 5, "only regions with figures; the rest named")
        self.assertIn("2026-12-01 New South Wales", al["days_without_prices"])
        g = self.c["prices_5_gap"]["answer"]
        self.assertEqual([(x["date"], x["region"], x["prices"][0]) for x in g["days"]], [("2024-09-05", "South Australia", 50)], "a month with no 5-minute price file: the day's own file")
        self.assertIn("/data/day/sa/2024-09-05.json", [f["file"] for f in self.c["prices_5_gap"]["data_version"]["files_read"]])
        yr = self.c["prices_5_year"]["answer"]
        self.assertEqual((yr["pages"], yr["page"], yr["next_page"]), (13, 2, 3), "351 days, 28 a page: paged, not cut")
        t = self.c["prices_today_5"]["answer"]["days"][0]
        self.assertEqual((t["so_far"], len(t["prices"]), t["prices"][-1]), ("08:20", 100, 80), "today so far, to the latest interval")

    def test_a_day_on_the_grid(self):
        d = self.c["day"]["answer"]
        self.assertEqual(d["energy_mwh"], {"coal": 0, "gas": 14400, "hydro": 0, "wind": 14400, "solar": 0, "battery": 0, "other": 0, "rooftop": 5760})
        self.assertEqual(d["share_of_generation_pct"]["rooftop"], round(100 * 5760 / 34560, 1))
        self.assertEqual(d["price"]["highest"], {"value": 500, "interval_ending": "16:45"})
        self.assertEqual(d["demand"]["highest"]["interval_ending"], "18:25")
        self.assertEqual((d["net_imports_mwh"], d["charging_mwh"]), (2880, -576))
        # The finest detail by default: all 288 five-minute intervals as the day file holds them.
        iv = d["intervals"]
        self.assertEqual(len(iv), 288)
        self.assertNotIn("hourly_averages", d)
        self.assertEqual((iv[0]["interval_ending"], iv[-1]["interval_ending"]), ("00:05", "24:00"))
        self.assertEqual(set(iv[0]), {"interval_ending", "price", "demand", "net_imports", "coal", "gas", "hydro", "wind", "solar", "battery", "other", "charging", "rooftop"})
        self.assertEqual(max(x["price"] for x in iv), 500)
        self.assertEqual(next(x for x in iv if x["price"] == 500)["interval_ending"], "16:45", "the same interval as the day's highest price")
        self.assertIn("rooftop is AEMO's rooftop solar estimate, MW, which AEMO makes for each half-hour", self.c["day"]["definitions"]["intervals"])
        self.assertIn("scheduled demand", self.c["day"]["definitions"]["intervals"])
        h = self.c["day_hourly"]["answer"]
        self.assertEqual(len(h["hourly_averages"]), 24, "hourly averages when asked for")
        self.assertNotIn("intervals", h)
        self.assertEqual({k: v for k, v in h.items() if k not in ("hourly_averages",)}, {k: v for k, v in d.items() if k != "intervals"}, "the rest of the answer is the same")
        self.assertIn("must be one of: 5min, hourly", json.loads(self.r["errors"]["detail"]["content"][0]["text"])["error"])
        self.assertEqual(self.c["day_default"]["answer"]["date"], "2026-12-17", "the newest complete day by default")
        t = self.c["today"]["answer"]
        self.assertTrue(t["live_so_far"].startswith("to 08:20"), "today from the live figures, to the last interval on hand")
        self.assertEqual(t["energy_mwh"], {"gas": round(700 * 100 / 12, 1), "wind": round(700 * 100 / 12, 1)},
                         "the mix read every 10 minutes: its average over the time so far, not half of it")
        self.assertTrue(any("isn't on hand yet" in n for n in t["notes"]), "says rooftop solar isn't in today's figures")
        self.assertEqual(len(t["intervals"]), 100, "only the intervals so far (to 08:20)")
        self.assertEqual(t["intervals"][-1]["interval_ending"], "08:20")
        self.assertIsNone(t["intervals"][0]["rooftop"], "no rooftop solar in today's figures yet: null, the same keys as any day")
        self.assertEqual(len(self.c["today_hourly"]["answer"]["hourly_averages"]), 9, "hourly: only the hours that have begun (to 08:20)")

    def test_a_day_with_aemos_gaps_and_part_of_its_rooftop_estimate(self):
        g = self.c["gap_day"]["answer"]
        # AEMO's gaps: unit output in 161-169, rooftop solar in half-hours 30 and 31 (intervals 180-191). Each figure counts
        # the intervals it has, as /data/summary does; the shares are of the intervals with both, as on the grid page.
        both = [i for i in range(288) if not (161 <= i <= 169) and i // 6 not in (30, 31)]
        self.assertEqual(g["energy_mwh"]["gas"], round(600 * 279 / 12, 1), "unit output: the 279 intervals that have it")
        self.assertEqual(g["energy_mwh"]["rooftop"], round(120 * 46 / 2, 1), "rooftop solar: the 46 half-hours with an estimate")
        gen = (600 + 600 + 120) * len(both)
        self.assertEqual(g["share_of_generation_pct"]["rooftop"], round(100 * 120 * len(both) / gen, 1))
        self.assertTrue(any(f"unit output for 9 of the day's 288 intervals and rooftop solar for 2 of its 48 half-hours" in n
                            and f"of the {len(both)} intervals with both" in n for n in g["notes"]), g["notes"])
        self.assertIn("each figure counts the intervals it has", self.c["gap_day"]["definitions"]["energy_mwh"])

    def test_power_flows(self):
        f = self.c["flows"]["answer"]
        self.assertEqual((f["from"], f["to"]), ("Victoria", "South Australia"))
        self.assertEqual((f["hours_VIC1_to_SA1"], f["hours_SA1_to_VIC1"]), (12, 12))
        self.assertEqual((f["mwh_VIC1_to_SA1"], f["mwh_SA1_to_VIC1"]), (3600, 2400))
        self.assertEqual(f["hours_at_a_limit"], {"towards_SA1": 6, "towards_VIC1": 0})
        h = self.c["flows_held"]["answer"]
        self.assertEqual((h["hours_VIC1_to_SA1"], h["hours_SA1_to_VIC1"], h["hours_no_flow"]), (round(49 / 12, 2), round(238 / 12, 2), round(1 / 12, 2)))
        self.assertAlmostEqual(h["hours_VIC1_to_SA1"] + h["hours_SA1_to_VIC1"] + h["hours_no_flow"], 24, delta=0.02, msg="the whole day, a small flow included")
        self.assertEqual(h["hours_at_a_limit"], {"towards_SA1": 4, "towards_VIC1": 0}, "never more than the time power flowed that way")
        self.assertEqual(h["hours_held_by_a_limit"], {"towards_SA1": 0, "towards_VIC1": 8}, "a limit below zero: power made to flow towards Vic")
        self.assertIn("within 1 MW of that limit, or past it", self.c["flows_held"]["definitions"]["hours_at_a_limit"])
        iv = f["intervals"]
        self.assertEqual(len(iv), 288)
        self.assertEqual(set(iv[0]), {"interval_ending", "flow", "export_limit", "import_limit", "price_from", "price_to"})
        self.assertEqual(round(sum(x["flow"] for x in iv if x["flow"] > 0) / 12, 1), f["mwh_VIC1_to_SA1"], "the intervals add up to the day's figures")
        self.assertEqual(len(self.c["flows_hourly"]["answer"]["hourly_averages"]), 24)
        self.assertNotIn("intervals", self.c["flows_hourly"]["answer"])
        # the zero-flow interval sits at a limit of 0 too, but counts once, as no flow (and not as at a limit)

    def test_a_very_long_search_is_refused(self):
        text = self.r["errors"]["searchLong"]["content"][0]["text"]
        self.assertIn("give up to 200 characters", json.loads(text)["error"])
        self.assertLess(len(text), 1500, "and isn't sent back in full")

    def test_nothing_very_long_is_repeated(self):
        """An answer repeats what was asked, so a very long company, about or list is refused and cut short."""
        for k, words in (("companyLong", "company is too long: give up to 200 characters."), ("aboutLong", "about is too long: give up to 200 characters."),
                         ("unitsLong", "measure is too long: give up to 2000 characters."), ("namesLong", "Unknown argument: " + "x" * 60 + ". prices takes:")):
            a = self.r["errors"][k]
            self.assertTrue(a["isError"], k)
            self.assertIn(words, a["structuredContent"]["error"] if a.get("structuredContent") else a["content"][0]["text"], k)
            self.assertLess(len(a["content"][0]["text"]), 3000, k)

    def test_search_in_alphabetical_order(self):
        s = self.c["search"]["answer"]
        self.assertEqual([u["unit"] for u in s["units"]], ["AAA1"], "station names containing the words")
        self.assertEqual([u["unit"] for u in self.c["search_company"]["answer"]["units"]], ["HPR1"], "the company AEMO lists for the unit")

    def test_kept_answers_are_keyed_by_the_servers_version(self):
        version = self.r["init"]["body"]["result"]["serverInfo"]["version"]
        self.assertTrue(self.r["answerKeys"])
        for k in self.r["answerKeys"]:
            self.assertIn(f"-{version}-", k, "a new release never answers from an older version's copies")

    def test_the_names_and_shapes_fixed_before_release(self):
        err = lambda k: json.loads(self.r["errors"][k]["content"][0]["text"])["error"]  # noqa: E731
        for k in ("page0", "page0b", "pageNeg"):
            self.assertEqual(err(k), "page starts at 1.", k)
        self.assertIn("not published yet; AEMO publishes each month's price setters 2 to 6 weeks after it ends, and the newest month held is 2026-11", err("setters2026_12"))
        b = self.c["setters_beyond"]["answer"]
        self.assertEqual((b["to"], b["months_in_range"]), ("2026-11", 1))
        self.assertIn("2026-12, 2027-01: not published yet; AEMO publishes each month's price setters 2 to 6 weeks after it ends, and the newest month held is 2026-11.", b["notes"])
        self.assertIn("2026-12: not published yet", " ".join(self.c["setters_beyond_5"]["answer"]["notes"]))
        self.assertEqual(self.c["setters_beyond_5"]["answer"]["setter_kinds"], {"battery": "fuel", "gas": "fuel"})
        self.assertIn("setter_kinds", self.c["setters_beyond_5"]["definitions"])
        self.assertEqual(self.c["stack"]["answer"]["setter_kinds"], {"gas": "fuel"})
        bp = self.c["built_p2"]["answer"]
        self.assertEqual((bp["page"], bp["pages"], bp["next_page"], bp["kind"]), (1, 1, None, "every kind"))
        self.assertNotIn("more", bp)
        self.assertIn("the same names in every tool", self.c["search_diesel"]["definitions"]["fuel"])

    def test_the_fixes_of_21_december(self):
        self.assertEqual(self.c["ub_regrouped"]["answer"]["fuel"], "battery", "the unit list's group, not an older unit file's")
        self.assertEqual(self.r["spikePages"], {"months": [36, 4], "gap": [36, 4], "full": [10, 10, 5]}, "pages of about 60 KB, at most 36 price files")
        fl = self.c["fl_named"]["answer"]
        self.assertEqual((fl["interconnectors"], fl["rows"][0]["name"], fl["rows"][0]["hours_VIC1_to_SA1"]), (["v-sa"], "Heywood", 12), "a common name works")
        self.assertEqual(self.c["pf_named"]["answer"]["interconnector"], "v-sa")
        sf = self.c["setters_fuels"]["answer"]
        self.assertEqual((sf["detail"], sf["pages"], sf["months_in_range"], len(sf["rows"])), ("fuels", 1, 2, 12), "both months on one page")
        self.assertFalse([r for r in sf["rows"] if "units" in r or "companies" in r or "share_by_hour_pct" in r])
        self.assertEqual(sf["rows"][-1]["share_pct"], {"coal": 50, "gas": 30, "battery": 20})
        self.assertEqual(sf["setter_kinds"], {"battery": "fuel", "coal": "fuel", "gas": "fuel"})
        self.assertNotIn("unit_info", sf)
        d = self.c["search_diesel"]["answer"]["units"][0]
        self.assertEqual((d["unit"], d["fuel"], d["fuel_detail"]), ("DIES1", "other", "liquid fuel (diesel)"))
        self.assertIn("fuel_detail", self.c["search_diesel"]["definitions"])
        self.assertIn("Units that don't bid", self.c["stack"]["definitions"]["dispatch_targets"])

    def test_price_spikes(self):
        a = self.c["sp"]["answer"]
        self.assertEqual((a["level"], a["days_above_level"], a["pages"], len(a["days"])), (300, {"South Australia": 1}, 1, 1), "days found from each day's highest price")
        d = a["days"][0]
        self.assertEqual((d["date"], d["region"], d["highest"], d["intervals_above"], d["intervals"][0], d["intervals"][-1]),
                         ("2026-11-05", "South Australia", 15000, 7, ["16:45", 15000], ["17:15", 500]))
        read = [f["file"] for f in self.c["sp"]["data_version"]["files_read"]]
        self.assertIn("/data/summary/spikes/sa/2026.json", read)
        self.assertFalse([f for f in read if "/bids/price/" in f or f.startswith("/data/summary/sa/")], "at $300 or more: the spike file alone, one round of reads")
        lo = self.c["sp_low"]["answer"]
        self.assertEqual((lo["days_above_level"], lo["pages"], lo["page"], [x["date"] for x in lo["days"]][0]), ({"South Australia": 30}, 3, 3, "2026-11-21"), "10 days a page")
        al = self.c["sp_all"]["answer"]
        self.assertEqual(al["days_above_level"], {"New South Wales": 0, "Queensland": 0, "South Australia": 1, "Tasmania": 0, "Victoria": 0})
        self.assertEqual(al["days"][0]["intervals_above"], 6, "above $1,000: the six at $15,000")
        err = lambda k: json.loads(self.r["errors"][k]["content"][0]["text"])["error"]  # noqa: E731
        self.assertIn("$100/MWh or more", err("spLow"))
        self.assertIn("at most 25 region-years", err("spLong"))

    def test_units_ranked(self):
        a = self.c["rk"]["answer"]
        self.assertEqual((a["by"], a["order"], a["units_ranked"], a["pages"], [(r["rank"], r["unit"], r["energy_mwh"]) for r in a["rows"]]),
                         ("energy", "highest_first", 4, 1, [(1, "AAA1", 9000), (2, "HPR1", 5000), (3, "GAS1", 2000), (4, "DIES1", 100)]))
        self.assertEqual((a["rows"][3]["fuel"], a["rows"][3]["fuel_detail"]), ("other", "liquid fuel (diesel)"), "AEMO's words from the unit list")
        self.assertIn("fuel_detail", self.c["rk"]["definitions"])
        r = a["rows"][1]
        self.assertEqual((r["station"], r["company"], r["region"], r["fuel"], r["kind"], r["share_offered_below_zero_pct"], r["mw_offered_below_zero"]),
                         ("Hornsdale Power Reserve", "An Example Pty Ltd", "South Australia", "battery", "bidirectional", 10, 10))
        self.assertEqual(a["price_ranges"][0], "Below $0")
        self.assertEqual([(x["unit"], x["share_offered_below_zero_pct"]) for x in self.c["rk_below"]["answer"]["rows"]], [("HPR1", 10), ("GAS1", 0)])
        two = self.c["rk_two"]["answer"]
        aaa = two["rows"][0]
        self.assertEqual((aaa["unit"], aaa["months_counted"], aaa["energy_mwh"], aaa["revenue"]), ("AAA1", 2, 16000, 550000))
        self.assertEqual(aaa["ran_pct"], round((60 * 8928 + 70 * 8640) / (8928 + 8640), 1), "weighted by each month's intervals")
        self.assertEqual(aaa["avg_price_received"], round((40 * 7000 + 30 * 9000) / 16000, 2), "weighted by energy")
        self.assertEqual([x["unit"] for x in self.c["rk_wind"]["answer"]["rows"]], ["AAA1"])
        self.assertEqual([x["unit"] for x in self.c["rk_low"]["answer"]["rows"]], ["DIES1", "HPR1", "GAS1", "AAA1"])
        err = lambda k: json.loads(self.r["errors"][k]["content"][0]["text"])["error"]  # noqa: E731
        self.assertIn("at most 12 months", err("rkLong"))
        self.assertIn("no final bids for March 2021 to July 2024", err("rkGap"))
        self.assertEqual(self.c["rk"]["words"], "This shows what was offered and dispatched, as AEMO records it. It says nothing about why.")

    def test_a_unit_over_a_period_at_full_detail(self):
        a = self.c["uh_5"]["answer"]
        self.assertEqual((a["unit"], a["from"], a["to"], a["detail"], a["page"], a["pages"]), ("HPR1", "2026-12-16", "2026-12-17", "5min", 1, 1))
        d = a["days"][1]
        self.assertEqual((d["date"], len(d["intervals"]), d["interval_columns"]), ("2026-12-17", 288, ["interval_ending", "dispatch_target", "price", "gen_max_availability", "gen_mw_by_band"]))
        self.assertEqual(d["intervals"][0], ["00:05", 60, 100, 100, [60, 0, 0, 0, 0, 0, 0, 0, 0, 40]])
        self.assertEqual(d["intervals"][72], ["06:05", 0, 100, 100, [0, 0, 0, 0, 0, 0, 0, 0, 0, 100]])
        self.assertEqual(set(d["band_prices_by_trading_day"]["GEN"]), {"2026-12-16", "2026-12-17"})
        self.assertEqual(a["units"]["HPR1"]["fuel"], "battery")
        self.assertEqual((self.c["uh_long"]["answer"]["pages"], self.c["uh_long"]["answer"]["next_page"]), (9, 2), "17 days, 2 a page: paged, not cut")

    def test_a_unit_over_a_period_in_daily_and_monthly_summaries(self):
        r = self.c["uh_daily"]["answer"]["rows"][1]
        self.assertEqual((r["date"], r["energy_mwh"], r["consumed_mwh"], r["hours_running"], r["hours_consuming"], r["hours_at_zero"]), ("2026-12-17", 60, 30, 1, 1, 22))
        self.assertEqual((r["avg_price_received"], r["revenue"]), (100, 3000), "60 MWh sold and 30 bought at $100, as in the monthly statistics")
        self.assertEqual((r["intervals_offering_below_zero"], r["share_offered_below_zero_pct"]), (72, 15), "60 MW below $0 until 6 am, of 100 MW available")
        st = self.c["uh_station"]["answer"]
        self.assertEqual((st["station"], list(st["units"]), [x["unit"] for x in st["rows"]]), ("Hornsdale Power Reserve", ["HPR1"], ["HPR1"]))
        m = self.c["uh_monthly"]["answer"]
        self.assertEqual((m["rows"][0]["month"], m["rows"][0]["energy_mwh"], m["rows"][0]["avg_price_received"], m["rows"][0]["offered_mw_by_range"][0]), ("2026-11", 5000, 210.5, 10))
        self.assertEqual(m["price_ranges"][0], "Below $0")

    def test_search_lists_a_region_fuel_or_kind(self):
        self.assertEqual([u["unit"] for u in self.c["search_region"]["answer"]["units"]], ["HPR1"])
        self.assertEqual(self.c["search_region"]["answer"]["region"], "sa")
        self.assertEqual([u["unit"] for u in self.c["search_fuel"]["answer"]["units"]], ["AAA1"])
        self.assertIsNone(self.c["search_region"]["answer"]["next_offset"])

    def test_a_regions_bid_stack_unit_by_unit_and_paged(self):
        a = self.c["stack"]["answer"]
        self.assertEqual((a["start"], a["end"], a["detail"], a["group_by"]), ("16:00", "18:00", "5min", "unit"))
        self.assertEqual((a["intervals_in_window"], a["page"], a["pages"], a["next_page"], a["intervals_on_page"]), (24, 1, 12, 2, 2), "483 rows an interval, 1,200 a page")
        self.assertEqual(a["offer_columns"], ["price", "mw_offered", "mw_available", "mw_dispatched", "unit", "band"])
        iv = a["intervals"][0]
        self.assertEqual((iv["interval_ending"], iv["price"], iv["price_set_by"]), ("16:05", 292, ["gas"]))
        prices = [o[0] for o in iv["offers"]]
        self.assertEqual(prices, sorted(prices), "sorted by price")
        self.assertEqual(len(iv["offers"]), 48 * 10 + 1 + 1)
        self.assertIn([-40, 200, 80, 75, "W1", 1], iv["offers"], "a wind farm's offer within its availability, dispatched to its target")
        self.assertEqual([o for o in iv["offers"] if o[4] == "G01"], [[10 * b, 5, 5, 5 if b <= 4 else 0, "G01", b] for b in range(1, 11)], "filled cheapest first up to the 20 MW target")
        self.assertEqual([o for o in iv["offers"] if o[4] == "HPR1"], [[16000, 100, 100, 0, "HPR1", 10]], "the later trading day's price after 4 am")
        self.assertEqual((iv["dispatch_targets"]["W1"], iv["dispatch_targets"]["G01"], iv["dispatch_targets"]["HPR1"]), (75, 20, 0))
        self.assertEqual(iv["bids_to_consume"][0], [80, 30, 30, 0, "HPR1", 10], "bids to consume, dearest first")
        self.assertEqual(a["units"]["W1"], {"station": "One Wind Farm", "company": "Wind Co", "fuel": "wind", "kind": "generator"})
        last = self.c["stack_p6"]["answer"]
        self.assertEqual((last["page"], last["next_page"], last["intervals"][-1]["interval_ending"]), (12, None, "18:00"))
        self.assertIn("cheapest first", self.c["stack"]["method"])
        self.assertIn("imports, exports and network limits", self.c["stack"]["method"])
        self.assertNotIn("notes", a, "the price-setter records are on hand for this month")
        self.assertEqual(self.c["stack_nosetters"]["answer"]["notes"][0], "price_set_by is null for 2026-12: not published yet; AEMO publishes each month's price setters 2 to 6 weeks after it ends, and the newest month held is 2026-11.")
        self.assertIn("a month AEMO hasn't published yet", self.c["stack_nosetters"]["definitions"]["price_set_by"])

    def test_the_bid_stack_at_night_and_its_records(self):
        a = self.c["stack_night"]["answer"]
        first, second = a["intervals"][0], a["intervals"][1]
        self.assertEqual((first["price_set_by"], second["price_set_by"]), ("adjusted", None))
        self.assertEqual([o for o in first["offers"] if o[4] == "HPR1"], [[-1000, 60, 60, 60, "HPR1", 1], [15000, 40, 40, 0, "HPR1", 10]],
                         "before 4 am the earlier trading day's prices; the battery's 60 MW target from its cheapest band")
        late = self.c["stack_charging"]["answer"]["intervals"][0]
        self.assertEqual(late["interval_ending"], "01:05")
        self.assertEqual(late["dispatch_targets"]["HPR1"], -30)
        self.assertEqual(late["bids_to_consume"][:2], [[70, 30, 30, 30, "HPR1", 10], [60, 20, 20, 0, "HPR1", 9]], "charging fills the dearest bid to consume first")

    def test_the_bid_stack_summaries_only_on_request(self):
        h = self.c["stack_hourly"]["answer"]
        self.assertEqual((h["detail"], h["hours_in_window"], [x["hour_ending"] for x in h["hours"]]), ("hourly", 2, ["17:00", "18:00"]))
        self.assertIn([-40, 200, 80, 75, "W1", 1], h["hours"][0]["offers"])
        f = self.c["stack_fuel"]["answer"]
        self.assertEqual(f["offer_columns"], ["fuel", "mw_offered", "mw_available", "mw_dispatched", "units"])
        gas = next(r for r in f["intervals"][0]["offers"] if r[0] == "gas")
        self.assertEqual(gas, ["gas", 2400, 2400, 960, 48])
        steps = self.c["stack_steps"]["answer"]["intervals"][0]["offers"]
        self.assertIn(["gas", "$0 to $50", 960, 960, 960, 48], steps)
        self.assertIn(["wind", "below $0", 200, 80, 75, 1], steps)
        self.assertNotIn("units", self.c["stack_fuel"]["answer"])

    def test_a_whole_day_comes_in_pages_not_cut(self):
        d = self.c["stack_day"]["answer"]
        self.assertEqual((d["intervals_in_window"], d["pages"], d["intervals_on_page"]), (288, 144, 2))

    def test_the_bid_stack_refuses_clearly(self):
        e = {k: v["content"][0]["text"] for k, v in self.r["stackErrors"].items()}
        self.assertIn("are 12 pages", e["page"])
        self.assertIn("end must be later than start", e["order"])
        self.assertIn("HH:MM", e["time"])
        self.assertIn("No bid stack on hand for New South Wales on 2026-12-17", e["missing"])
        self.assertIn("No bid stack yet for 2022-06-13", e["gap"])
        self.assertIn("being rebuilt from AEMO's record of every bid and rebid", e["gap"])
        self.assertTrue(all(v["isError"] for v in self.r["stackErrors"].values()))
        for k in ("early", "earlyUnit"):   # a day only partly in isn't given as if it were whole
            self.assertIn("The final bids for 2026-12-18 aren't all in yet: the newest whole day is 2026-12-17.", e[k])

    def test_a_units_bids(self):
        b = self.c["bids"]["answer"]
        g = b["bids"]["GEN"]
        self.assertEqual(sorted(g["band_prices_by_trading_day"]), ["2026-12-16", "2026-12-17"], "a calendar day uses two trading days' prices")
        iv = g["intervals"]
        self.assertEqual(len(iv), 288)
        self.assertEqual(iv[0]["mw_by_band"][0], 60)
        self.assertEqual(iv[71]["interval_ending"], "06:00")
        self.assertEqual(iv[72]["mw_by_band"], [0, 0, 0, 0, 0, 0, 0, 0, 0, 100], "from the change point: the interval ending 06:05")
        self.assertEqual(len(b["dispatch_target"]), 288)
        self.assertEqual(round(sum(x["mw"] for x in b["dispatch_target"] if x["mw"] and x["mw"] > 0) / 12, 1), b["energy_dispatched_mwh"])
        h = self.c["bids_hourly"]["answer"]["bids"]["GEN"]["hourly_averages"]
        self.assertEqual(h[0]["mw_by_band"][0], 60)
        self.assertEqual(h[6]["mw_by_band"], [0, 0, 0, 0, 0, 0, 0, 0, 0, 100], "from the change point at 06:00 (interval ending 06:05)")
        self.assertEqual(h[5]["max_availability"], 100)
        self.assertEqual(len(self.c["bids_hourly"]["answer"]["dispatch_target_hourly"]), 24)
        self.assertEqual((b["energy_dispatched_mwh"], b["energy_consumed_mwh"]), (60, 30), "60 MW for an hour, then 30 MW charging for an hour")
        self.assertEqual(b["company"], "An Example Pty Ltd")
        self.assertIn("says nothing about why", self.c["bids"]["words"])

    def test_who_set_the_price_interval_by_interval_by_default(self):
        s = self.c["setters_sa_5"]["answer"]
        self.assertEqual((s["from"], s["to"], s["region"], s["detail"], s["page"], s["pages"], s["next_page"]), ("2026-11", "2026-11", "South Australia", "5min", 1, 8, 2), "30 days, 4 a page")
        day = s["days"][0]
        self.assertEqual((day["date"], day["region"]), ("2026-11-01", "South Australia"))
        self.assertEqual(day["intervals"], [["00:05", "adjusted"], ["00:10", []], ["00:15", [["HPR1", 150.5, "gen"]]], ["00:20", [["GAS1", 120, "gen"], ["HPR1", 120, "gen"]]]],
                         "every interval's price-setting offers; intervals not in the records left out")
        self.assertEqual(s["unit_info"]["HPR1"], {"station": "Hornsdale Power Reserve", "company": "An Example Pty Ltd", "fuel": "battery"})
        nem = self.c["setters"]["answer"]
        self.assertEqual((nem["from"], nem["region"], nem["detail"], nem["pages"]), ("2026-11", "all five regions", "5min", 38), "the newest month, all regions, 150 region-days")
        self.assertEqual([(d["region"], len(d["intervals"])) for d in nem["days"]], [("New South Wales", 1), ("Queensland", 1), ("South Australia", 4), ("Tasmania", 1)])

    def test_price_setters_that_should_be_there_and_arent_are_an_error(self):
        err = lambda k: json.loads(self.r["errors"][k]["content"][0]["text"])["error"]  # noqa: E731
        self.assertIn("The 5-minute price setters for New South Wales in 2026-09, Queensland in 2026-09, South Australia in 2026-09, Tasmania in 2026-09 aren't on hand", err("settersGone"), "a file that isn't there")
        self.assertIn("The 5-minute price setters for Tasmania in 2026-11 aren't on hand", err("settersEmpty"), "nor is an empty day ever an answer")
        self.assertIn("Price-setter figures for 2026-09 aren't on hand", err("settersGoneMonthly"))

    def test_who_set_the_price_monthly_counts_on_request(self):
        sa = self.c["setters_sa"]["answer"]
        self.assertEqual((sa["detail"], sa["pages"], len(sa["rows"])), ("monthly", 1, 1))
        row = sa["rows"][0]
        self.assertEqual((row["month"], row["region"], row["share_pct"]), ("2026-11", "South Australia", {"gas": 70, "battery": 30}), "the AER-style fuel counts as before")
        self.assertEqual(row["units"], {"GAS1": 6048, "HPR1": 2592})
        self.assertEqual(list(row["companies"]), ["An Example Pty Ltd", "Gas Co"], "alphabetical, no ranking")
        self.assertEqual(sa["unit_info"]["GAS1"]["station"], "Gas Town")
        nem = self.c["setters_nem"]["answer"]
        nem2 = self.c["setters_nem_2"]["answer"]
        self.assertEqual((nem["pages"], nem["next_page"]), (2, 2), "3 region-months a page")
        self.assertEqual([r["region"] for r in nem["rows"] + nem2["rows"]], ["New South Wales", "Queensland", "South Australia", "Tasmania", "Victoria", "the NEM"])
        self.assertEqual(nem2["rows"][-1]["share_pct"], {"coal": 50, "gas": 30, "battery": 20})
        rng = self.c["setters_range"]["answer"]
        self.assertEqual((rng["from"], rng["to"], rng["months_in_range"], rng["pages"]), ("2026-10", "2026-11", 2, 4))
        self.assertEqual({r["month"] for r in rng["rows"]}, {"2026-10"}, "3 region-months a page")

    def test_whats_been_built(self):
        self.assertEqual(self.c["built"]["answer"]["mw_added_by_year"], {"2015": {"wind": 100}, "2020": {"wind": 200}})
        sa = self.c["built_sa"]["answer"]
        self.assertEqual((sa["total_mw_added"], [u["unit"] for u in sa["units"]]), (50, ["S1"]))

    def test_every_answer_fits_its_tools_output_schema(self):
        import jsonschema
        schemas = {t["name"]: t["outputSchema"] for t in self.r["list"]["body"]["result"]["tools"]}
        for k, v in self.r["calls"].items():
            if not v or v.get("isError"):
                continue
            sc = self.c[k]
            jsonschema.Draft202012Validator(schemas[sc["tool"]]).validate(sc)
        # the answer of each 5-minute tool is described, rows and all
        for name, rows in (("day_on_the_grid", ("intervals", "hourly_averages")), ("power_flows", ("intervals", "hourly_averages")),
                           ("unit_bids", ("dispatch_target", "dispatch_target_hourly"))):
            props = schemas[name]["properties"]["answer"]["properties"]
            for r in rows:
                self.assertEqual(props[r]["type"], "array", f"{name} {r}")
                self.assertIn("interval_ending" if "hour" not in r else "hour_ending", props[r]["items"]["properties"])
        bid = schemas["unit_bids"]["properties"]["answer"]["properties"]["bids"]["properties"]["GEN"]["properties"]
        self.assertEqual(bid["intervals"]["items"]["properties"]["mw_by_band"]["maxItems"], 10)
        # a wrong row is caught: an interval with a figure as text
        bad = json.loads(json.dumps(self.c["day"]))
        bad["answer"]["intervals"][0]["price"] = "96"
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.Draft202012Validator(schemas["day_on_the_grid"]).validate(bad)

    def test_an_optional_argument_given_as_null_counts_as_not_given(self):
        tools = {t["name"]: t["inputSchema"] for t in self.r["list"]["body"]["result"]["tools"]}
        self.assertEqual(tools["day_on_the_grid"]["properties"]["detail"]["type"], ["string", "null"])
        self.assertEqual(tools["day_on_the_grid"]["properties"]["detail"]["enum"], ["5min", "hourly", None])
        self.assertEqual(tools["day_on_the_grid"]["properties"]["region"]["type"], "string", "a required argument can't be null")
        self.assertEqual(self.c["day_null"]["answer"], self.c["day"]["answer"], "detail: null gives the 5-minute default")

    def test_a_wrong_question_says_why_it_cant_be_answered(self):
        for k, raw in self.r["errors"].items():
            self.assertTrue(raw["isError"], k)
            body = json.loads(raw["content"][0]["text"])
            self.assertTrue(body["error"], k)
            self.assertEqual(body["credit"], build.CREDIT, k)
        self.assertIn("nsw, qld, sa, tas, vic", json.loads(self.r["errors"]["region"]["content"][0]["text"])["error"])
        self.assertTrue(json.loads(self.r["errors"]["flLink"]["content"][0]["text"])["error"].startswith('Unknown interconnector "nowhere". Use one of: v-sa (Heywood), or all.'))
        self.assertIn("2021-03", json.loads(self.r["errors"]["gap"]["content"][0]["text"])["error"])

    def test_protocol_errors(self):
        self.assertEqual(self.r["unknownTool"]["body"]["error"]["code"], -32602)
        self.assertEqual(self.r["unknownMethod"]["body"]["error"]["code"], -32601)
        self.assertEqual((self.r["parse"]["status"], self.r["parse"]["body"]["error"]["code"]), (400, -32700))
        self.assertEqual((self.r["get"]["status"], self.r["get"]["allow"]), (405, "POST, OPTIONS"), "no event stream")
        self.assertEqual(self.r["getAny"]["status"], 405, "a program's GET")
        self.assertEqual((self.r["getBrowser"]["status"], self.r["getBrowser"]["location"]), (302, "https://nemdata.test/connect"), "a browser goes to the Connect page")
        self.assertEqual((self.r["getPreview"]["status"], self.r["getPreview"]["location"]), (302, "https://nemdata.test/connect"), "and so does a chat app's preview of the link")
        self.assertEqual((self.r["batch"]["status"], self.r["batch"]["body"]["error"]["code"]), (400, -32600), "batches are refused")
        self.assertEqual((self.r["badParams"]["status"], self.r["badParams"]["body"]["error"]["code"]), (400, -32602), "params must be an object")

    def test_the_modern_era(self):
        m = self.r["modern"]
        d = m["discover"]
        self.assertEqual((d["status"], d["session"]), (200, None), "no session numbers")
        self.assertEqual(d["body"]["result"]["resultType"], "complete")
        self.assertEqual(d["body"]["result"]["supportedVersions"], ["2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"])
        self.assertEqual(d["body"]["result"]["_meta"]["io.modelcontextprotocol/serverInfo"]["name"], "nemdata")
        self.assertEqual(m["list"]["body"]["result"]["resultType"], "complete")
        self.assertEqual((m["list"]["body"]["result"]["ttlMs"], m["list"]["body"]["result"]["cacheScope"]), (3600000, "public"))
        self.assertNotIn("ttlMs", self.r["list"]["body"]["result"], "earlier clients get the list as before")
        self.assertNotIn("resultType", self.r["list"]["body"]["result"])
        self.assertEqual((self.r["initNoVersion"]["status"], self.r["initNoVersion"]["body"]["error"]["code"]), (200, -32602))
        self.assertTrue(all("outputSchema" in t for t in m["list"]["body"]["result"]["tools"]))
        c = m["call"]["body"]["result"]
        self.assertEqual((c["resultType"], c["isError"], c["structuredContent"]["tool"]), ("complete", False, "who_set_the_price"))
        self.assertEqual(m["base64Name"]["status"], 200, "Mcp-Name in MCP's Base64 form is decoded")
        for k in ("nameMismatch", "noMethodHeader", "metaMismatch"):
            self.assertEqual((m[k]["status"], m[k]["body"]["error"]["code"]), (400, -32020), k)
        self.assertEqual((m["unknownMethod"]["status"], m["unknownMethod"]["body"]["error"]["code"]), (404, -32601))
        u = m["unsupported"]
        self.assertEqual((u["status"], u["body"]["error"]["code"], u["body"]["error"]["data"]["requested"]), (400, -32022, "1999-01-01"))
        self.assertIn("2026-07-28", u["body"]["error"]["data"]["supported"])
        self.assertEqual(m["legacyHeader"]["status"], 200, "a supported legacy version in the header is served")
        self.assertEqual((m["sessionIgnored"]["status"], m["sessionIgnored"]["session"]), (200, None), "modern requests ignore session numbers")

    def test_arguments_are_checked(self):
        a = {k: json.loads(v["content"][0]["text"]) for k, v in self.r["args"].items()}
        self.assertTrue(all(v["isError"] for k, v in self.r["args"].items() if k != "page2"))
        self.assertTrue(a["missingRegion"]["error"].startswith("Missing region (A NEM region"), a["missingRegion"]["error"])
        self.assertTrue(a["missingUnit"]["error"].startswith("Missing unit (AEMO's unit code"))
        self.assertEqual(a["unknown"]["error"], "Unknown argument: foo. whats_available takes no arguments.")
        self.assertTrue(a["misspelt"]["error"].startswith("Unknown argument: form. prices takes: region, from, to"), a["misspelt"]["error"])
        self.assertIn("from_year is after to_year", a["years"]["error"])
        self.assertEqual(a["yearText"]["error"], "from_year must be a whole number.")
        for k, v in a.items():
            if k != "page2":
                self.assertIn("generation", v["data_version"], f"{k}: errors carry the data version")
                self.assertIn("version", v["data_version"])
                self.assertRegex(v["mcp_server_version"], r"^\d+\.\d+\.\d+$", f"{k}: errors carry both versions")
                self.assertIn("data_files_version", v)
        p = self.r["args"]["page2"]["structuredContent"]["answer"]
        self.assertEqual((p["found"], p["offset"], len(p["units"]), p["next_offset"]), (2, 1, 1, None), "the next page of matches")

    def test_the_same_per_address_limit(self):
        self.assertEqual([x["status"] for x in self.r["limited"]], [200, 429])
        self.assertEqual(self.r["limited"][1]["retry"], "60")

    def test_definitions_only_for_what_the_answer_holds(self):
        self.assertNotIn("weighted_pending", self.c["prices_days"]["definitions"], "no day pending in November")
        self.assertNotIn("trading_prices", self.c["prices_5"]["definitions"], "no trading prices after October 2021")
        self.assertIn("weighted_pending", self.c["prices_so_far"]["definitions"])
        self.assertNotIn("today_so_far", self.c["prices_days"]["definitions"])
        self.assertIn("source_price", self.c["prices_days"]["definitions"], "the source is always said")
        for k, c in self.c.items():
            for field in ("weighted", "average", "energy_mwh", "share_pct"):
                if field in json.dumps(c["answer"]):
                    pass
            self.assertTrue(c["definitions"], k)

    def test_a_question_that_cant_be_answered_reads_nothing(self):
        self.assertEqual(self.r["checkReads"], 0)
        self.assertTrue(self.r["checkAnswer"]["isError"])

    def test_demand_is_called_scheduled_demand_everywhere(self):
        for k in ("mix_5", "mix_daily", "mix_monthly_all", "day"):
            self.assertNotIn("operational demand", json.dumps(self.c[k]["definitions"]), k)
        self.assertIn("scheduled demand", self.c["mix_daily"]["definitions"]["demand_mwh"])

    def test_rebuilt_months_say_so(self):
        got = {k: v["structuredContent"]["answer"] for k, v in self.r["rebuilt"].items()}
        for k in ("bids", "stack", "daily", "five"):
            self.assertTrue(any("rebuilt here from AEMO's record of every bid and rebid" in n for n in got[k]["notes"]), k)
        self.assertNotIn("notes", got["now"])
        self.assertEqual(got["daily"]["rows"][0]["revenue"], 60 * 24 * 300)
        self.assertEqual(got["bids"]["energy_dispatched_mwh"], 1440)

    def test_bid_gap_named(self):
        g = json.loads(self.r["errors"]["gap"]["content"][0]["text"])["error"]
        self.assertIn("except 1 month)", g)
        self.assertIn("doesn't hold the final bids for March 2021 to July 2024; they are being rebuilt", g)

    def test_server_timing(self):
        for k in ("timingCold", "timingWarm"):
            self.assertRegex(self.r[k], r'^cache;desc="(hit|miss)", metadata;dur=\d+, storage;dur=\d+, compute;dur=\d+, total;dur=\d+$', k)
        self.assertIn('cache;desc="miss"', self.r["timingCold"])
        self.assertIn('cache;desc="hit"', self.r["timingWarm"])

    def test_reads_side_by_side_are_timed_as_wall_time(self):
        self.assertEqual(self.r["waited"], [160, 0], "overlapping reads merged, not added")

    def test_a_repeated_question_reads_no_files(self):
        self.assertEqual(self.r["repeatReads"], 0)
        self.assertEqual(self.r["repeat"], self.r["calls"]["prices_days"], "the same answer, argument order aside")
        self.assertEqual(self.r["keep"], {"live": 60, "finished": 3600, "index": 300, "current": 300})

    def test_a_session_for_each_conversation_and_a_higher_limit_for_the_address(self):
        s = self.r["sessions"]
        self.assertRegex(s["first"], r"^nem1-[0-9a-f-]{36}-[0-9a-f]{12}$")
        self.assertNotEqual(s["first"], s["second"], "a new number for each conversation")
        self.assertEqual(s["inSession"], [200, 200, 429], "two a session here")
        self.assertEqual(s["newSession"], 200, "a new session starts again")
        self.assertEqual(s["addressAfter"], 429, "but the address limit still holds")
        self.assertEqual((s["unknown"]["status"], s["unknown"]["body"]["error"]["code"]), (404, -32001), "a session number this server didn't give")
        self.assertEqual(s["forged"], 404, "nor one changed by a character")
        b = s["limitedBody"]
        self.assertEqual((b["id"], b["error"]["code"], b["error"]["data"]), (9, -32000, {"retry_after_seconds": 60}), "the refusal names the request and when to retry")
        self.assertEqual(s["scrapeUsed"], 0, "the data route's limit isn't used where the MCP address limit is bound")

    def test_usage_counted(self):
        pts = self.r["points"]
        self.assertEqual([p["blobs"][:3] for p in pts], [["data", "/data/status.json", "answered"], ["data", "/data/nope.json", "not_found"],
                                                         ["mcp", "/mcp", "answered"], ["page", "/prices", "answered"], ["mcp", "/mcp", "refused"]],
                         "every request but /health")
        self.assertEqual(pts[2]["blobs"][3], "whats_available", "the tool asked for")
        self.assertEqual(pts[0]["blobs"][4], "198.51.100.7", "the visitor's address, for counting different addresses (private)")
        self.assertEqual([p["indexes"] for p in pts], [["data"], ["data"], ["mcp"], ["page"], ["mcp"]])

    def test_wording_rules(self):
        texts = [json.dumps(self.r["list"]), json.dumps(self.r["init"])] + [json.dumps(v) for v in self.r["calls"].values()]
        for t in texts:
            self.assertIsNone(BANNED.search(t), BANNED.search(t) and BANNED.search(t).group(0))


if __name__ == "__main__":
    unittest.main()


GENERATION = r"""
const cache = await import(process.argv[1]);
const puts = [];
const edge = new Map();
globalThis.caches = { default: { async match(k) { const r = edge.get(k); return r ? r.clone() : undefined; },
                                 async put(k, r) { puts.push({ key: k, cc: r.headers.get("cache-control"), tag: r.headers.get("cache-tag") }); edge.set(k, r.clone()); } } };
let value = "g1", reads = 0;
const env = { SITE: { async get(k) { reads += 1; return k === "generation.json" ? { text: async () => JSON.stringify({ generation: value }) } : null; } } };
const t = 1_000_000;
const out = { first: await cache.generation(env, t) };
value = "g2";  // a build writes a new generation
out.within5s = await cache.generation(env, t + 4000);   // this instance's memory
out.after5s = await cache.generation(env, t + 6000);    // the edge copy, until it expires or is purged
edge.clear();                                            // the build's purge
out.afterPurge = await cache.generation(env, t + 12000);
out.puts = puts; out.reads = reads;
out.limits = [cache.GENERATION_MEMORY_MS, cache.GENERATION_EDGE_S, cache.GENERATION_TAG];
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Generation(unittest.TestCase):
    """How stale the Worker's copy of the data generation can be: 5 seconds in memory, 55 at the edge (60 at the most),
    and a build's purge of the edge copy (by its Cache-Tag) makes a new one show within the 5 seconds."""

    def test_how_long_a_generation_can_be_stale(self):
        run = subprocess.run(["node", "--input-type=module", "-e", GENERATION, (ROOT / "nemdata" / "src" / "cache.js").as_uri()],
                             capture_output=True, text=True, timeout=60)
        self.assertFalse(run.returncode, run.stderr)
        r = json.loads(run.stdout)
        self.assertEqual(r["limits"], [5000, 55, build.GENERATION_TAG])
        self.assertLessEqual(r["limits"][0] / 1000 + r["limits"][1], 60, "a new generation shows within a minute at the most")
        self.assertEqual((r["first"], r["within5s"], r["after5s"], r["afterPurge"]), ("g1", "g1", "g1", "g2"))
        self.assertEqual(r["puts"][0], {"key": "https://nemdata.gencost2050.au/data/generation.json?edge=generation",
                                        "cc": "public, max-age=55", "tag": build.GENERATION_TAG})
        self.assertEqual(r["reads"], 2, "the bucket read once, then again after the purge")


class Purge(unittest.TestCase):
    """The build's purge of the generation's edge copies (build.purge_generation), with Cloudflare's API faked."""

    def test_purge_by_tag_twice(self):
        calls = []

        def post(url, body):
            calls.append((url, body))
            return {"result": [{"id": "z1"}]} if body is None else {"success": True}
        import unittest.mock as mock
        with mock.patch("time.sleep"):
            said = build.purge_generation("t0ken", post=post)
        self.assertEqual(said, "purged from the edge")
        self.assertEqual(calls, [("https://api.cloudflare.com/client/v4/zones?name=gencost2050.au", None),
                                 ("https://api.cloudflare.com/client/v4/zones/z1/purge_cache", {"tags": [build.GENERATION_TAG]}),
                                 ("https://api.cloudflare.com/client/v4/zones/z1/purge_cache", {"tags": [build.GENERATION_TAG]})])

    def test_without_a_token_or_when_refused(self):
        self.assertEqual(build.purge_generation(""), "not purged (no CF_CACHE_PURGE_TOKEN): shows within a minute")
        refused = build.purge_generation("t", post=lambda u, b: {"result": []} if b is None else {"success": False})
        self.assertIn("can't see the gencost2050.au zone", refused)
        no = build.purge_generation("t", post=lambda u, b: {"result": [{"id": "z"}]} if b is None else {"success": False, "errors": [{"message": "Authentication error"}]})
        self.assertEqual(no, "not purged: Cloudflare said Authentication error: shows within a minute")

    def test_bump_moves_the_generation_on_as_soon_as_files_are_in(self):
        class Bucket:
            def __init__(self): self.puts = []
            def put_bytes(self, k, data): self.puts.append(k)
            def delete(self, keys): self.puts.append(("delete", tuple(keys)))
        import unittest.mock as mock
        with mock.patch("atexit.register"), mock.patch.dict("os.environ", {"CF_CACHE_PURGE_TOKEN": ""}):
            b = build.counting(Bucket())
            self.assertIsNone(b.bump(), "nothing written: no new generation")
            b.put_bytes("price/sa/2026-12.json", b"{}")
            self.assertIn("not purged", b.bump())
            self.assertIsNone(b.bump(), "nothing more written since")
            b.delete(["monthly/sa.json"])
            b.bump()
        self.assertEqual(b.puts, ["price/sa/2026-12.json", "generation.json", ("delete", ("monthly/sa.json",)), "generation.json"])


BURST = r"""
const cache = await import(process.argv[1]);
const mcp = await import(process.argv[2]);
const edge = new Map();
globalThis.caches = { default: { async match(k) { const r = edge.get(k); return r ? r.clone() : undefined; }, async put(k, r) { edge.set(k, r.clone()); } } };
const reads = {};
const files = { "generation.json": JSON.stringify({ generation: "g9" }), "version.json": JSON.stringify({ version: "1.3.0" }),
  "status.json": JSON.stringify({ latest_day: "2026-12-17", built_at: "s" }),
  "price/sa/2026-11.json": JSON.stringify({ first_day: "2026-11-01", days: 30, avg5: Array(30).fill(90), weighted: Array(30).fill(95), energy: Array(30).fill(1000), max5: Array(30).fill(300), min5: Array(30).fill(-5), below_0: Array(30).fill(10), built_at: "p" }) };
const env = { SITE: { async get(k) { reads[k] = (reads[k] || 0) + 1; await new Promise((r) => setTimeout(r, 60)); return files[k] ? { text: async () => files[k] } : null; } } };
const ask = () => mcp.serveMcp(new Request("https://x/mcp", { method: "POST", headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "prices", arguments: { region: "sa", from: "2026-11-02", to: "2026-11-20" } } }) }), env);
const t0 = Date.now();
const answers = await Promise.all(Array.from({ length: 20 }, ask));
const out = { ms: Date.now() - t0, statuses: [...new Set(answers.map((r) => r.status))], reads };
// A read that fails: each waiting request then reads for itself.
cache.forget();
let calls = 0;
const flaky = () => cache.shared("k", async () => { calls += 1; await new Promise((r) => setTimeout(r, 30)); if (calls === 1) throw new Error("x"); return "ok"; });
out.flaky = await Promise.allSettled([flaky(), flaky(), flaky()]).then((rs) => rs.map((r) => r.status === "fulfilled" ? r.value : "failed"));
out.flakyCalls = calls;
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class ColdBurst(unittest.TestCase):
    """Twenty requests at once on a fresh Worker read each file once."""

    def test_a_burst_reads_each_file_once(self):
        run = subprocess.run(["node", "--input-type=module", "-e", BURST, (ROOT / "nemdata" / "src" / "cache.js").as_uri(),
                              (ROOT / "nemdata" / "src" / "mcp.js").as_uri()], capture_output=True, text=True, timeout=60)
        self.assertFalse(run.returncode, run.stderr)
        r = json.loads(run.stdout)
        self.assertEqual(r["statuses"], [200])
        self.assertTrue(r["reads"], "the bucket was read")
        self.assertEqual(set(r["reads"].values()), {1}, f"one read per file for 20 requests: {r['reads']}")
        self.assertEqual(r["flaky"], ["failed", "ok", "ok"], "when the shared read fails, the others read for themselves")
        self.assertEqual(r["flakyCalls"], 3)

    def test_the_server_version_is_the_newest_release(self):
        run = subprocess.run(["node", "--input-type=module", "-e",
                              "const m = await import(process.argv[1]); process.stdout.write(JSON.stringify([m.SERVER.version, m.RELEASES.at(-1)[0], m.RELEASES.length]));",
                              (ROOT / "nemdata" / "src" / "mcp.js").as_uri()], capture_output=True, text=True, timeout=60)
        v, last, n = json.loads(run.stdout)
        self.assertEqual(v, last)
        self.assertGreaterEqual(n, 3)
