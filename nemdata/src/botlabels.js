// The words and sizes on the pictures that go with replies on X (botchart.js, botstats.js, bottable.js): how wide a text is in
// their font, names and dates a stranger can read, and each figure's heading, unit and rounding.

export const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
export const STATES = { "New South Wales": "NSW", Queensland: "Qld", "South Australia": "SA", Tasmania: "Tas", Victoria: "Vic", "the NEM": "NEM" };

// ---- Text ----
// How wide Inter draws each character from space to ~, in hundredths of the text's size: regular, then semibold.
const WIDE = ["28 29 47 63 64 98 64 30 36 36 50 66 29 46 29 36 63 41 61 62 65 61 62 57 62 62 29 30 66 66 66 51 97 69 65 73 72 60 59 75 74 27 57 67 57 90 75 76 64 76 64 64 65 74 69 99 68 68 63 36 36 36 47 46 32 56 61 57 61 58 37 61 59 24 24 55 24 88 59 60 61 61 38 53 33 59 56 82 55 56 55 43 33 43 66",
  "25 32 52 64 65 100 66 33 37 37 54 67 32 47 32 38 66 42 62 64 67 63 64 58 64 64 32 33 67 67 67 54 100 73 66 74 72 61 59 75 75 28 58 70 57 92 76 77 65 77 65 65 66 74 73 102 72 71 65 37 38 37 48 47 35 57 62 58 62 59 39 63 61 26 26 57 26 90 61 61 62 62 40 55 35 61 59 84 57 59 57 45 36 45 67"].map((s) => s.split(" ").map(Number));
const ELSE = { "·": 31, "–": 50, "−": 67, "’": 29 };
export const widthOf = (text, size, bold = false) => (size / 100) * [...String(text)].reduce((w, c) => w + (ELSE[c] || WIDE[bold ? 1 : 0][c.charCodeAt(0) - 32] || 70), 0);
// The font is cut down to plain letters and a few signs: anything else would be drawn as an empty box.
export const inFont = (s) => String(s ?? "").replace(/[“”]/g, '"').replace(/‘/g, "'").replace(/…/g, "...").replace(/—/g, "–").replace(/→/g, "to").replace(/≥/g, ">=").replace(/≤/g, "<=").replace(/₂/g, "2").replace(/£|€/g, "")
  .normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^\x20-\x7e·–−’]/g, " ");
export function fit(text, size, width, bold = false) {
  if (widthOf(text, size, bold) <= width) return text;
  let s = String(text);
  while (s && widthOf(`${s}...`, size, bold) > width) s = s.slice(0, -1);
  return `${s.replace(/[\s,.;(/-]+$/, "")}...`;
}
// On up to so many lines, broken between words; what still doesn't fit ends in dots.
export function wrap(text, size, width, most = 2, bold = false) {
  const words = String(text).split(/\s+/).filter(Boolean), lines = [];
  while (words.length && lines.length < most) {
    if (lines.length === most - 1) { lines.push(fit(words.join(" "), size, width, bold)); break; }
    let line = words.shift();
    while (words.length && widthOf(`${line} ${words[0]}`, size, bold) <= width) line += ` ${words.shift()}`;
    lines.push(fit(line, size, width, bold));
  }
  return lines.length ? lines : [""];
}
export const capital = (s) => (s ? s[0].toUpperCase() + s.slice(1) : "");

// ---- Names ----
const GENERIC = /\s+(?:Power (?:Station|Plant)|Gas Turbine(?: Station)?)\b/g;
// "YALLOURN 'W' POWER STATION" as "Yallourn W"; "Blyth Battery Energy Storage System" as "Blyth Battery".
export function plant(name) {
  let s = inFont(name).replace(/\s*NETT OFF$/i, "").replace(/['"]([A-Z])['"]/g, "$1").trim();
  if (!/[a-z]/.test(s) && !/^DR/.test(s)) s = s.replace(/[A-Z]+/g, (w) => (w.length === 1 ? w : w[0] + w.slice(1).toLowerCase()));
  s = s.replace(/\s*\(BESS\)/, "").replace(/\s+(?:Battery )?Energy Storage System\b/, " Battery").replace(/\bBESS\b/i, "Battery").replace(/\s*\([^)]{25,}\)/, "");
  return s.replace(GENERIC, "").trim() || s;
}
const SAID = { price: "Price", demand: "Demand", rooftop: "Rooftop solar", solar: "Solar farms", battery: "Batteries", net_imports: "Net imports", wind_and_solar: "Wind and solar farms", all_solar: "Solar farms and rooftop", coal_and_gas: "Coal and gas", wind_solar_and_rooftop: "Wind and all solar",
  underlying_demand: "Demand with rooftop added back", residual_demand: "Demand less wind and solar farms", generation: "All generation", price_above_300: "Price above $300", price_gap: "Price gap", price_gap_either_way: "Price gap, either way", emissions_intensity: "Emissions intensity", charging: "Charging and pumping", battery_charging: "Batteries charging", pumping: "Pumped hydro pumping" };
export const words = (m) => SAID[m] || (/_available$/.test(m) ? `${words(m.replace(/_available$/, ""))} available (MAXAVAIL)` : "") || capital(String(m)).replace(/_/g, " ");

// ---- Dates ----
const hourOf = (h) => (h % 24 === 0 ? "midnight" : h === 12 ? "noon" : `${h % 12 || 12} ${h < 12 ? "am" : "pm"}`);
export const clock = (min) => { const h = Math.floor(min / 60) % 24, m = min % 60; return `${h % 12 || 12}${m ? `:${String(m).padStart(2, "0")}` : ""} ${h < 12 ? "am" : "pm"}`; };
// A span such as 17:00-20:00 as "5 pm to 8 pm"; an hour as "5 to 6 pm".
export function hoursSaid(span) {
  const m = /^(\d{2}):(\d{2})-(\d{2}):(\d{2})$/.exec(span);
  if (!m) return String(span);
  const [a, b, c, d] = m.slice(1).map(Number), one = (h, x) => (x ? clock(h * 60 + x) : hourOf(h)), from = one(a, b), to = one(c, d), half = / [ap]m$/;
  return half.test(from) && half.test(to) && from.slice(-2) === to.slice(-2) ? `${from.replace(half, "")} to ${to}` : `${from} to ${to}`;
}
// A period as the tools name it, in words: 2026-03 as March 2026 (or Mar 2026), 2026 Q3 as Q3 2026, 2026-03-14 17:55 as 14 Mar 2026, 5:55 pm.
export function periodSaid(p, { long = false, year = true } = {}) {
  const s = String(p), month = (k) => (long ? MONTHS[k - 1] : MONTHS[k - 1].slice(0, 3));
  let m;
  if ((m = /^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2}))?$/.exec(s))) return `${Number(m[3])} ${MONTHS[m[2] - 1].slice(0, 3)}${year ? ` ${m[1]}` : ""}${m[4] ? `, ${m[4] === "24" ? "midnight" : clock(m[4] * 60 + Number(m[5]))}` : ""}`;
  if ((m = /^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}-\d{2}:\d{2})$/.exec(s))) return `${periodSaid(m[1], { year })}, ${hoursSaid(m[2])}`;
  if ((m = /^(\d{4})-(\d{2})$/.exec(s)) && m[2] > 0 && m[2] < 13) return `${month(m[2])} ${m[1]}`;
  if (/^\d{2}:\d{2}-\d{2}:\d{2}$/.test(s)) return capital(hoursSaid(s));
  if ((m = /^(\d{4}) (Q\d)$/.exec(s))) return `${m[2]} ${m[1]}`;
  if ((m = /^week from (\d{4}-\d{2}-\d{2})$/.exec(s))) return `Week from ${periodSaid(m[1], { year })}`;
  return capital(s.replace(/^financial year /, ""));
}
// From one day to another, as short as it can be: 2025, March 2026, 1 to 26 December 2026, 1 October to 25 December 2026.
export function spanSaid(from, to, short = false) {
  const whole = (v, end) => String(v).replace(/^(\d{4})-(\d{2})(?!-)/, (x, y, m) => `${x}-${end ? new Date(Date.UTC(+y, +m, 0)).getUTCDate() : "01"}`), read = (v) => /^(\d{4})-(\d{2})-(\d{2})(?: (\d{2}):(\d{2}))?/.exec(v), a = read(whole(from, false)), b = read(whole(to, true)), soFar = /so far/.test(String(to)) ? " so far" : "";
  if (!a || !b) return String(from) === String(to) ? String(from) : `${from} to ${to}`;
  const name = (m) => (short ? MONTHS[m - 1].slice(0, 3) : MONTHS[m - 1]), last = new Date(Date.UTC(+b[1], +b[2], 0)).getUTCDate(), at = (m) => (m[4] ? `${m[4] === "24" ? "midnight" : clock(m[4] * 60 + Number(m[5]))}, ` : "");
  const day = (m, y = true) => `${at(m)}${Number(m[3])} ${name(m[2])}${y ? ` ${m[1]}` : ""}`;
  if (a[4] || b[4]) return `${day(a, a[1] !== b[1])} to ${b[4] ? "" : "the end of "}${day(b)}${soFar}`;
  if (a[0] === b[0]) return `${day(a)}${soFar}`;
  if (a[3] === "01" && (+b[3] === last || soFar)) {
    const done = +b[3] === last;
    if (a[2] === "01" && a[1] === b[1] && b[2] === "12" && done) return a[1];
    if (a[1] === b[1] && a[2] === b[2] && done) return `${name(a[2])} ${a[1]}`;
    if (a[2] === "01" && b[2] === "12" && done) return `${a[1]} to ${b[1]}`;
    if (done) return `${name(a[2])}${a[1] === b[1] ? "" : ` ${a[1]}`} to ${name(b[2])} ${b[1]}`;
  }
  return a[1] === b[1] && a[2] === b[2] ? `${Number(a[3])} to ${day(b)}${soFar}` : `${day(a, a[1] !== b[1])} to ${day(b)}${soFar}`;
}

// ---- Figures ----
const DOLLARS = /price|^cap_payout_average|_gap$|_gap_|^(widest|narrowest)_gap|^average_daily|^(standard_deviation|sum_of_prices|weighted_average|price_received)$|marginal_value/;
const UNIT = [[/^mlf|^dlf|_mlf$/, ""], [DOLLARS, "$/MWh", true], [/dollars|revenue|earnings|income|_cost$/, "$", true], [/^cap_payout_total/, "$ a MW", true], [/pct_points/, "points"], [/pct/, "%"], [/temperature/, "Celsius"], [/tonnes_per|intensity/, "t CO2-e/MWh"], [/tonnes/, "tonnes"], [/mwh/, "MWh"], [/(^|_)mw(_|$)/, "MW"]];
const OF_PRICES = /^(average|highest|lowest|weighted)$/;      // the prices tool's own names
// The unit of a field: [unit, whether it's written with a $].
export const unitOf = (field, tool = "") => { const f = String(field); if (tool === "prices" && OF_PRICES.test(f)) return ["$/MWh", true]; const u = UNIT.find(([re]) => re.test(f)); return u ? [u[1], !!u[2]] : ["", false]; };
const HEADS = { average_price: "Average price", highest_price: "Highest price", lowest_price: "Lowest price", sum_of_prices: "Prices added up", share_pct: "Share", share_of_time_pct: "Share of the time", average_mw: "Average", highest_mw: "Highest", lowest_mw: "Lowest", tonnes_per_mwh: "Emissions intensity",
  intervals: "5-minute intervals", intervals_above_300: "5-minute intervals above $300", cap_payout_average: "Average above $300", cap_payout_total: "Total above $300", mw_lost: "MW lost", biggest_mw_lost: "Most MW lost", hours_off: "Hours off", stops: "Stops", last_reading_before: "When", running_again: "Running again",
  mlf: "Loss factor", dlf: "Distribution loss factor", mlf_year_before: "Year before", mlf_change: "Change", hours_binding: "Hours at the limit", intervals_binding: "5-minute intervals at the limit", description: "The limit, in AEMO's words", region: "State", station: "Name", unit: "Unit", rank: "", interval_ending: "When", highest_at: "When it was highest", lowest_at: "When it was lowest", capacity_mw: "Capacity",
  capacity_factor_pct: "Capacity factor", fleet_capacity_factor_pct: "Capacity factor", energy_mwh: "Energy", revenue: "Market revenue", avg_price_received: "Average price received", ran_pct: "Share of time it ran", weighted_as_pct_of_average: "Received, against the plain average", weighted_average: "Weighted average", value_dollars: "Price times output", volume_weighted_price: "Weighted by demand", value: "Value", date: "Date" };
export const headOf = (field) => HEADS[field] ?? capital(String(field).split(".").pop().replace(/_(mwh|mw|pct)(?=_|$)/, "").replace(/_/g, " ")).trim();

// Energy and tonnes in the size of unit that suits the biggest of them: [divide by, unit].
export function sized(unit, values) {
  const top = Math.max(0, ...values.map(Math.abs));
  if (unit === "MWh") return top >= 2e6 ? [1e6, "TWh"] : top >= 2e4 ? [1e3, "GWh"] : [1, unit];
  if (unit === "tonnes") return top >= 2e6 ? [1e6, "million tonnes"] : [1, unit];
  if (unit === "$") return top >= 2e6 ? [1e6, "$ million"] : [1, unit];
  return [1, unit];
}
// How many decimal places a column of figures wants: as few as keep each within about 2%, and never more than four digits on
// the biggest. Dollars have none or two.
export function placesFor(values, { field = "", dollars = false } = {}) {
  if (/mlf|dlf/.test(field)) return 4;
  const v = values.filter((x) => typeof x === "number" && x !== 0).map(Math.abs);
  if (!v.length || v.every(Number.isInteger)) return 0;
  const most = Math.max(0, 4 - String(Math.floor(Math.max(...v))).length), close = (d) => v.every((x) => Math.abs(Math.round(x * 10 ** d) / 10 ** d - x) <= 0.021 * x);
  const least = /pct/.test(field) ? 1 : /tonnes_per|intensity/.test(field) ? 2 : 0;
  if (dollars) return v.filter((x) => x >= 10).length >= 0.8 * v.length && !(v.length <= 12 && new Set(v).size > new Set(v.map((x) => Math.round(x))).size) ? 0 : most ? 2 : 0;   // whole, unless most are under $10 or two that differ would look the same
  for (let d = Math.min(least, most || least); d < most; d++) if (close(d)) return d;
  return Math.max(Math.min(least, 2), most);
}
export function figure(v, places = 0, { dollars = false, signed = false } = {}) {
  const s = Math.abs(v).toFixed(places), [whole, part] = s.split("."), n = `${whole.replace(/\B(?=(\d{3})+$)/g, ",")}${part ? `.${part}` : ""}`, zero = Number(s) === 0;
  return `${v < 0 && !zero ? "−" : signed && !zero ? "+" : ""}${dollars ? "$" : ""}${n}`;
}

// A title the model gave, if every number in it is one it asked with (a year, a level, how many); otherwise the plain one.
export function titleOf(given, asked, plainOne, most = 70) {
  const t = inFont(given).replace(/[<>]/g, "").replace(/\s+/g, " ").trim(), had = JSON.stringify(asked);
  const known = [had, "5-minute", ...[...had.matchAll(/(\d{2}):\d{2}/g)].map((m) => m[1] % 12 || 12), ...[...had.matchAll(/\b20(\d{2})\b/g)].map((m) => m[1])].join(" ").replace(/(\d),(?=\d{3})/g, "$1");
  const own = (t.replace(/(\d),(?=\d{3})/g, "$1").match(/\d+(?:\.\d+)?/g) || []).every((n) => new RegExp(`(?<![\\d.])0*${n.replace(".", "\\.")}(?![\\d.]*\\d)`).test(known));
  return t && own ? fitWords(t, most) : plainOne;
}
const fitWords = (s, n) => (s.length <= n ? s : s.slice(0, n + 1).replace(/\s+\S*$/, ""));
// A tool's inputs as the model gave them, which now and then is an object written out as text.
export function asObject(v) {
  if (typeof v === "string") { try { v = JSON.parse(v); } catch { return null; } }
  return v && typeof v === "object" && !Array.isArray(v) ? { ...v } : null;
}
