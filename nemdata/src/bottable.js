// A table as a picture, for replies on X: rows and columns filled in from one of the server's own tools. The model names the
// tool, its inputs and the columns; this asks the tool and writes every figure, so none in a table ever comes from the model.
import { BLUE, FUELS, GREY, LINES, REGIONS, T, W, sheet } from "./botchart.js";
import { edgeOf, measureColour } from "./botcolours.js";
import { STATES, asObject, capital, figure, fit, headOf, hoursSaid, inFont, periodSaid, placesFor, plant, sized, spanSaid, titleOf, unitOf, widthOf, words, wrap } from "./botlabels.js";
import { MAIN, covers, dataOf, inDollars, inOrder, measureSaid, shareSaid } from "./botstats.js";

export const MOST_ROWS = 12, MOST_COLUMNS = 6;
const LONG_ROWS = 10;      // where each row is a sentence
export const TABLE_TOOL = { type: "function", function: { name: "draw_table",
  description: "Draw a table from any tool's figures (or, with as: bars, a bar chart of one), attached to your reply as a picture: for a table, a list or a ranking, or more figures than a post holds. You say which tool, its inputs and the columns, and it's filled in for you, so you needn't call that tool as well. "
    + "interval_stats gives a row for each state, month, year, hour or span of hours, with a column for each measure, state or year: averages, highs, lows, shares, counts. sudden_stops gives its list of trips, loss_factors its units, network_limits the limits that bound (give from, a month), rank_units its ranking, batteries its ranking; records, right_now, trading_day_prices and others work too. "
    + "Up to 12 rows (24 with one or two columns of figures) and 6 columns: group by something longer, or use the tool's sort and limit. Its answer has the figures. Then call send_reply with one short sentence that gives the main figure.",
  parameters: { type: "object", required: ["tool", "inputs"], properties: {
    tool: { type: "string", description: "The tool whose answer fills the table, such as interval_stats." },
    inputs: { type: "object", description: "That tool's inputs, as you'd give them to it, such as {\"measure\": \"price\", \"region\": \"all\", \"from\": \"2022\", \"to\": \"2025\", \"group_by\": \"year\"}, or {\"from\": \"2026\", \"limit\": 10} for sudden_stops." },
    columns: { type: "array", items: { type: "string" }, description: "Optional: the figures to show, as the tool's rows name them, such as [\"average_price\", \"highest_price\"], [\"hours\"] or [\"intervals\"] for how often a condition held, or [\"station\", \"mw_lost\"]. Leave out for the usual ones." },
    against: { type: "object", description: "Optional, with interval_stats: a second time to set beside the first, such as {\"from\": \"2025-12-01\", \"to\": \"2025-12-26\"}.", properties: { from: { type: "string" }, to: { type: "string" } } },
    rows: { type: "integer", description: "Optional: how many rows, such as 10 for a top 10. Up to 12." },
    list: { type: "string", description: "Optional: which list of the answer, where it has several, such as by_station." },
    only: { type: "string", description: "Optional: only the rows with this in their words, such as rooftop with records." },
    as: { type: "string", enum: ["table", "bars"], description: "Optional: bars draws the first figure in columns as a bar chart, a bar for each row, for a chart of a ranking or of any tool's list; table is the usual." },
    title: { type: "string", description: "A plain title of up to 60 characters, without figures, such as: Average wholesale price by state." } } } } };

// ---- Drawing ----
const LEFT = 40, FULL = W - 2 * LEFT, HEAD = 24, SMALL = 22, GAP = 30;
const wordsWide = (t, size, bold) => Math.max(0, ...String(t).split(/\s+/).map((w) => widthOf(w, size, bold)));
// columns: { head: [{ t, strong }], right, cells: [{ t, after }], long }. after is a unit's code, in grey after its name; long is
// for sentences. over is what all the figures are, above their headings. Two blocks go side by side where halves is true.
export function table({ title, sub, note = "", over = "", columns, halves = false, data }) {
  const rows = columns[0].cells.length, per = halves ? Math.ceil(rows / 2) : rows, room = halves ? (FULL - 70) / 2 : FULL;
  for (const c of columns) { c.head = c.head.map((h) => ({ ...h, t: inFont(h.t) })); c.cells = c.cells.map((x) => ({ ...x, t: inFont(x.t), after: x.after ? inFont(x.after) : "" })); }
  const cellWide = (c, s) => Math.max(...c.cells.map((x) => widthOf(x.t, c.long ? HEAD : s) + (x.after ? 10 + widthOf(x.after, SMALL) : 0)));
  const least = (c, s) => Math.max(c.long ? 420 : cellWide(c, s), ...c.head.map((h) => Math.max(wordsWide(h.t, HEAD, h.strong), widthOf(h.t, HEAD, h.strong) / 2 + 14)));
  let size = 26, widths = [];
  for (const s of [36, 34, 32, 30, 28, 26]) { size = s; widths = columns.map((c) => least(c, s)); if (widths.reduce((a, w) => a + w, 0) + GAP * (columns.length - 1) <= room) break; }
  // Too wide even so: the widest column of words gives way, on to a second line.
  let spare = room - widths.reduce((a, w) => a + w, 0) - GAP * (columns.length - 1);
  while (spare < -0.5) { const k = columns.reduce((b, c, i) => (!c.right && (b < 0 || widths[i] > widths[b]) ? i : b), -1), cut = k < 0 ? 0 : Math.min(-spare, Math.max(0, widths[k] - 150)); if (!cut) break; widths[k] -= cut; spare += cut; }
  const long = columns.findIndex((c) => c.long);
  if (long >= 0) { widths[long] += Math.max(0, spare); spare = 0; }
  const gap = GAP + Math.max(0, spare) / Math.max(1, columns.filter((c) => !c.tight).length - 1), starts = widths.map((w, i) => widths.slice(0, i).reduce((a, x, k) => a + x + (columns[k].tight ? GAP : gap), 0));
  const text = (c, i) => c.cells.map((x) => (c.right ? [x.t] : wrap(x.t, c.long ? HEAD : size, widths[i] - (x.after ? 10 + widthOf(x.after, SMALL) : 0), 2)));
  const cells = columns.map(text), heads = columns.map((c, i) => c.head.flatMap((h) => wrap(h.t, HEAD, Math.max(widths[i], Math.min(widths[i] + gap - 16, widthOf(h.t, HEAD, h.strong))), 2, h.strong).filter(Boolean).map((t) => ({ ...h, t }))));
  const deep = Math.max(...heads.map((h) => h.length)), top = 128 + (over ? 34 : 0), under = top + deep * 30 + 8;
  const tallest = Array.from({ length: rows }, (_, r) => Math.max(...cells.map((c) => c[r].length))), line = Math.round((long >= 0 ? HEAD : size) * 1.2), base = Math.round(size * (rows > 8 || halves ? 1.62 : 1.9));
  const high = Array.from({ length: per }, (_, r) => base + (Math.max(tallest[r], halves && tallest[r + per] ? tallest[r + per] : 1) - 1) * line), from = high.map((h, r) => high.slice(0, r).reduce((a, x) => a + x, under)), foot = from[per - 1] + high[per - 1];
  const notes = note ? wrap(inFont(note), 20, FULL - 420, 3) : [], tall = Math.max(600, foot + 62 + Math.max(0, notes.length - 1) * 26);
  let out = "";
  for (let b = 0; b < (halves ? 2 : 1); b++) {
    const x0 = LEFT + b * (room + 70), mine = b ? rows - per : per;
    if (over) { const first = columns.findIndex((c) => c.right); out += T(x0 + room, 126, HEAD, over, { fill: GREY, anchor: "end" }) + (columns.length > 2 ? `<line x1="${x0 + starts[first]}" x2="${x0 + room}" y1="137" y2="137" stroke="#3a4146" stroke-width="1.5"/>` : ""); }
    columns.forEach((c, i) => heads[i].forEach((h, l) => { const x = x0 + starts[i] + (c.right ? widths[i] : 0); out += T(x, under - 16 - (heads[i].length - 1 - l) * 30, HEAD, h.t, { anchor: c.right ? "end" : "start", fill: h.strong ? "#ffffff" : GREY, weight: h.strong ? 600 : 400 }); }));
    for (let r = 0; r < mine; r++) if (r % 2 === 0) out += `<rect x="${x0 - 14}" y="${from[r]}" width="${room + 28}" height="${high[r]}" rx="6" fill="#1a1e21"/>`;
    out += `<line x1="${x0 - 14}" x2="${x0 + room + 14}" y1="${under - 2}" y2="${under - 2}" stroke="#7d858b" stroke-width="2"/>`;
    for (let r = 0; r < mine; r++) columns.forEach((c, i) => {
      const lines = cells[i][r + b * per], s = c.long ? HEAD : size, x = x0 + starts[i] + (c.right ? widths[i] : 0), y = from[r] + high[r] / 2 + s * 0.36 - ((lines.length - 1) * line) / 2;
      lines.forEach((t, l) => { out += T(x, y + l * line, s, t, { anchor: c.right ? "end" : "start", fill: t === NONE ? GREY : i === 0 ? "#ffffff" : "#e8eaed" }); });
      const after = c.cells[r + b * per].after;
      if (after) out += T(x + widthOf(lines[lines.length - 1], s) + 10, y + (lines.length - 1) * line, SMALL, after, { fill: GREY });
    });
  }
  return sheet({ title, sub, data, height: tall, body: `${out}${notes.map((l, i) => T(LEFT, tall - 18 - (notes.length - 1 - i) * 26, 20, l, { fill: GREY })).join("")}` });
}
const NONE = "–";

// ---- What goes in it ----
const RANKED = { energy: ["energy_mwh", "capacity_factor_pct"], energy_consumed: ["consumed_mwh", "avg_price_paid"], capacity: ["capacity_mw", "energy_mwh"], capacity_factor: ["capacity_factor_pct", "capacity_mw"], share_offered_below_zero: ["share_offered_below_zero_pct", "mw_offered_below_zero"],
  mw_offered_below_zero: ["mw_offered_below_zero", "capacity_mw"], revenue: ["revenue", "energy_mwh"], avg_price_received: ["avg_price_received", "energy_mwh"], ran: ["ran_pct", "energy_mwh"] };
// The list a table is made from and its usual columns, for the tools people ask tables of.
const USUAL = {
  sudden_stops: { list: ["unit", "region", "last_reading_before", "mw_lost", "hours_off"], by_unit: ["unit", "region", "stops", "biggest_mw_lost", "hours_off"], by_station: ["station", "region", "stops", "biggest_mw_lost", "hours_off"] },
  loss_factors: { units: ["unit", "region", "mlf_year_before", "mlf", "mlf_change"] },
  network_limits: { constraints: ["description", "hours_binding", "intervals_binding", "share_of_time_pct"] },
  rank_units: { rows: (inputs) => ["rank", "unit", "region", ...(RANKED[inputs.by] || RANKED.energy)] },
  batteries: { ranking: ["battery", "region", "sold_mwh", "average_price_received", "net_revenue"] },
  records: { records: ["region", "record", "value", "date"] },
  trading_day_prices: { regions: ["region", "volume_weighted_price", "average_price", "highest_price", "lowest_price"] },
  right_now: { regions: ["region", "price", "demand_mw", "net_imports_mw", "rooftop_solar_mw"] },
  prices: { rows: ["average"] }, emissions: { rows: ["intensity"] }, fleet_capacity_factor: { periods: ["fleet_capacity_factor_pct"] },
};
const TITLES = { whats_been_built: "What's been built", batteries: "Batteries", sudden_stops: "Coal units that stopped suddenly", loss_factors: "Marginal loss factors", network_limits: "The network limits reached most often", rank_units: "Power stations ranked", records: "Records", right_now: "The grid right now", trading_day_prices: "Prices by market day", fleet_capacity_factor: "Capacity factor of a whole fleet" };
const FLEET = { wind: "Wind farms", solar: "Solar farms", battery: "Batteries", coal: "Coal", gas: "Gas", hydro: "Hydro" };
const LABELS = { year: "Year", financial_year: "Financial year", quarter: "Quarter", season: "Season", month: "Month", day: "Day", each_hour: "Hour", hour: "Hour", day_of_week: "Day", weekday_or_weekend: "Days" };
const scalars = (x) => Object.fromEntries(Object.entries(x).filter(([, v]) => v === null || typeof v !== "object"));
const at = (x, field) => String(field).split(".").reduce((v, k) => (v && typeof v === "object" ? v[k] : undefined), x);
const isDate = (v) => typeof v === "string" && /^\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2})?$/.test(v);

// Every list of rows in an answer, by name; a row in a list inside another carries that one's words (a state's records, its name).
export function listsIn(answer) {
  const out = new Map();
  const walk = (list, name, above, deep) => {
    if (!Array.isArray(list) || !list.length || !list.every((x) => x && typeof x === "object" && !Array.isArray(x))) return;
    out.set(name, [...(out.get(name) || []), ...list.map((x) => ({ ...above, ...x }))]);
    if (deep < 2) for (const x of list) for (const [k, v] of Object.entries(x)) walk(v, k, { ...above, ...Object.fromEntries(Object.entries(scalars(x)).filter(([, v2]) => typeof v2 === "string")) }, deep + 1);
  };
  for (const [k, v] of Object.entries(answer)) walk(v, k, {}, 0);
  return out;
}
const numbersIn = (x, before = "") => Object.entries(x).flatMap(([k, v]) => (typeof v === "number" ? [`${before}${k}`] : v && typeof v === "object" && !Array.isArray(v) && !before ? numbersIn(v, `${k}.`) : []));

// A cell that is a thing with a figure, such as the farm with the highest capacity factor: 41.4%, Dundonnell.
function thingSaid(v) {
  const [k, n] = Object.entries(v).find(([, x]) => typeof x === "number") || [], [unit, dollars] = k ? unitOf(k) : [""], name = v.station || v.name || v.unit;
  return [k ? `${figure(n, unit === "%" ? 1 : placesFor([n], { dollars }), { dollars })}${unit === "%" ? "%" : unit && !dollars ? ` ${unit}` : ""}` : "", name ? plant(name) : ""].filter(Boolean).join(", ") || NONE;
}
// Columns of figures as text: each unit in a size that suits it, and each kind of figure to the same number of places.
function written(columns) {
  const by = (list, key) => list.reduce((m, c) => m.set(key(c), [...(m.get(key(c)) || []), c]), new Map()), nums = (list) => list.flatMap((c) => c.values.filter((v) => typeof v === "number"));
  for (const c of columns) [c.unit, c.dollars] = c.unit === undefined ? unitOf(c.field, c.tool) : [c.unit, false];
  for (const [unit, list] of by(columns, (c) => c.unit)) { const [k, named] = sized(unit, nums(list)); for (const c of list) { c.values = c.values.map((v) => (typeof v === "number" ? v / k : v)); c.unit = named; if (named === "$ million") c.dollars = true; } }
  const groups = [...by(columns, (c) => `${c.field}|${c.unit}`).values()].map((list) => ({ list, places: placesFor(nums(list), list[0]) })), prices = groups.filter((g) => g.list[0].dollars && Math.max(0, ...nums(g.list).map(Math.abs)) < 1000);
  for (const g of prices) g.places = Math.max(...prices.map((x) => x.places));   // cents in one column of prices, cents in them all
  for (const { list, places } of groups) {
    const signed = /change/.test(list[0].field);
    for (const c of list) c.cells = c.values.map((v) => ({ t: typeof v === "number" ? figure(v, places, { dollars: c.dollars, signed }) : v == null ? NONE : typeof v === "object" ? thingSaid(v) : c.date ? periodSaid(v, { year: c.date !== "same year" }) : capital(String(v).replace(/_/g, " ")) }));
  }
  return columns;
}
const sameYear = (list) => (new Set(list.filter(isDate).map((d) => d.slice(0, 4))).size === 1 ? "same year" : "years");
const unitLine = (c) => (c.unit && !c.dollars ? c.unit : c.dollars ? (c.unit === "$" ? "" : c.unit) : "");

// A list: a row for each unit, station, state or limit, and the fields named.
function listed(rows, fields, answer, tool) {
  const has = (f) => rows.some((x) => at(x, f) !== undefined), missing = fields.filter((f) => !has(f));
  if (missing.length) return { error: `The rows have no ${missing.join(", ")}. They have: ${[...new Set([...Object.keys(rows[0]).filter((k) => typeof rows[0][k] === "string"), ...numbersIn(rows[0])])].join(", ")}.` };
  const said = [], both = rows.some((x) => x.unit !== undefined && x.station !== undefined) && fields.some((f) => f === "unit" || f === "station"), columns = [];
  let named = false;
  fields.forEach((f, k) => {
    const v = rows.map((x) => at(x, f) ?? null);
    if (both && (f === "unit" || f === "station")) {   // one column: the station's name, and the unit's code where it's needed to tell them apart
      if (named) return;
      named = true;
      const names = rows.map((x) => plant(x.station || x.unit)), coded = (i) => tool === "sudden_stops" || names.indexOf(names[i]) !== names.lastIndexOf(names[i]), codes = names.some((x, i) => coded(i));
      columns.push({ head: [{ t: codes ? "Station and unit" : "Station", strong: true }], cells: rows.map((x, i) => ({ t: names[i], after: coded(i) && x.station ? x.unit : "" })) });
    } else if (f === "region" || f === "fuel") {
      if (k > 0 && rows.length > 1 && new Set(v).size === 1) { said.push(f === "region" ? v[0] : FLEET[v[0]] || capital(v[0])); return; }   // all the same: said above the table instead
      columns.push({ head: [{ t: headOf(f), strong: true }], cells: v.map((x) => ({ t: f === "region" && fields.length > 2 ? STATES[x] || x : capital(x || NONE) })) });
    } else if (f === "station") columns.push({ head: [{ t: "Station", strong: true }], cells: v.map((x) => ({ t: plant(x || NONE) })) });
    else if (f === "description") columns.push({ long: true, head: [{ t: headOf(f), strong: true }], cells: v.map((x, i) => ({ t: x || rows[i].constraint || NONE })) });
    else if (f === "rank") columns.push({ head: [{ t: "", strong: true }], tight: true, cells: v.map((x) => ({ t: String(x) })) });
    else columns.push({ field: f, tool, values: v, date: v.some(isDate) ? (answer.from ? sameYear(v) : "years") : "", ...(f === "value" && rows[0].record ? { unit: rows.every((x) => x.unit === rows[0].unit) ? rows[0].unit : "" } : {}) });
  });
  written(columns.filter((c) => c.values));
  if (rows[0].record && new Set(rows.map((x) => x.unit)).size > 1) for (const c of columns) if (c.field === "value") c.cells = c.cells.map((x, i) => ({ t: `${x.t} ${rows[i].unit}` }));
  const fy = tool === "loss_factors" && answer.year, heads = fy ? { mlf: fy, mlf_year_before: `${+fy.slice(0, 4) - 1}-${fy.slice(2, 4)}` } : {};
  for (const c of columns) if (c.values) { c.right = !c.date && c.values.some((v) => typeof v === "number"); c.head = [{ t: heads[c.field] || headOf(c.field), strong: true }, ...(unitLine(c) && !headOf(c.field).includes(c.unit) ? [{ t: unitLine(c) }] : [])]; if (c.field === "hours_off") c.cells = c.cells.map((x, i) => (c.values[i] === null ? { t: "still off" } : x)); }
  return { columns, said };
}

// What a figure of a measure is called over its column: Average price, $/MWh; Highest demand, MW; Coal, % of generation.
function valueHead(x, field) {
  const m = x.measure ? measureSaid(x) : "", how = /^(average|highest|lowest)_(mw|share_pct)$/.exec(field);
  if (m && x.prices_are && /_price$/.test(field)) return `${headOf(field).replace(/ price$/, "")} ${m[0].toLowerCase()}${m.slice(1)} price`;   // Average raise 6 second price
  if (!m || /_price$|^tonnes_per/.test(field)) return headOf(field);
  if (how) return `${capital(how[1])} ${m[0].toLowerCase()}${m.slice(1)}${how[2] === "share_pct" ? " share" : ""}`;
  return /^(share_pct|energy_mwh|average_gap)$/.test(field) ? m : headOf(field);
}
const valueUnit = (x, c) => (c.field === "share_pct" ? `% of ${shareSaid(x).slice(9)}` : x.prices_are && c.unit === "$/MWh" ? "$/MW" : c.unit);   // a frequency service is priced for each MW

// Which days of a period are on hand: "to 26 Dec 2026", "from 24 Jul 2025", or both ends.
const FIRST_MONTHS = { year: ["01"], month: null, quarter: ["01", "04", "07", "10"], financial_year: ["07"], season: ["12", "03", "06", "09"] };
function partSaid(part, by) {
  const [a, b] = part.split(" to "), next = new Date(Date.parse(`${b}T00:00:00Z`) + 864e5).toISOString(), starts = (d) => by in FIRST_MONTHS && d.slice(8, 10) === "01" && (!FIRST_MONTHS[by] || FIRST_MONTHS[by].includes(d.slice(5, 7)));
  return starts(a) ? `to ${periodSaid(b)}` : starts(next) ? `from ${periodSaid(a)}` : spanSaid(a, b, true);
}

const isPlant = (x) => !!x.station || (Array.isArray(x.units) && x.units.length > 0);
// Rows with a period, a place and a measure, turned into the plainest table that holds them: the longest of those down the
// side (12 at most, or 24 in two halves), and the others side by side.
function turned(list, fields, { by, tool, sorted }) {
  const wholeNem = (x) => x.region === "the NEM" && x.measure === "price", places = new Map();
  for (const x of list) { const p = isPlant(x) ? plant(x.station || x.units[0]) : null; if (p) places.set(p, (places.get(p) || new Set()).add((x.units || []).join(" "))); }
  const whoOf = (x) => { if (isPlant(x)) { const p = plant(x.station || x.units[0]); return places.get(p).size > 1 ? `${p} ${(x.units || []).join(" ")}` : p; } return x.interconnector ? `${x.interconnector}${x.towards && x.towards !== "either way" ? ` towards ${STATES[x.towards] || x.towards}` : ""}` : x.region || ""; };
  const kindOf = (x) => `${x.measure || ""}|${x.share_of || ""}|${x.less || x.and || ""}`, kinds = [...new Set(list.map(kindOf))], whosOf = (k) => new Set(list.filter((x) => kindOf(x) === k).map(whoOf));
  const dimension = kinds.some((k) => whosOf(k).size > 1), mixed = !dimension && new Set(list.map(whoOf)).size > 1;   // a station's output beside its state's price isn't two places
  // Each measure's figures: those asked for that it has, or its average or share.
  const usual = list.some((x) => x.measure) ? MAIN : USUAL[tool] && Array.isArray(USUAL[tool].rows || USUAL[tool].periods) ? USUAL[tool].rows || USUAL[tool].periods : [];
  const values = kinds.flatMap((k) => {
    const mine = list.filter((x) => kindOf(x) === k), has = (f) => mine.some((x) => at(x, f) != null), asked = (fields || []).filter(has), own = asked.length ? asked : [usual.find(has)].filter(Boolean);
    return own.map((field) => ({ kind: k, field, x: mine[0], head: `${mixed ? `${whoOf(mine[0])}: ${valueHead(mine[0], field).toLowerCase()}` : valueHead(mine[0], field)}` }));
  });
  if (!values.length || (fields && !fields.some((f) => values.some((v) => v.field === f)))) return { error: `The rows have no ${(fields || ["figures"]).join(", ")}. They have: ${numbersIn(list[0]).join(", ")}.` };
  const order = (k, v) => (k === "period" && !sorted ? inOrder(v) : v), dims = [["period", (x) => x.period || ""], ["who", dimension ? whoOf : () => ""], ["hours", (x) => x.hours_of_day || ""], ["time", (x) => x.time || ""]].map(([k, of]) => ({ k, of, all: order(k, [...new Set(list.map(of))]) })).filter((d) => d.all.length > 1);
  const alike = kinds.length > 1 && new Set(kinds.map((k) => values.filter((v) => v.kind === k).map((v) => `${v.field}${v.x.prices_are ? " a MW" : ""}`).join())).size === 1, perKind = values.length / kinds.length;
  const ways = [...dims.map((d) => ({ d, rows: d.all.length, columns: dims.filter((e) => e !== d).reduce((n, e) => n * e.all.length, values.length) })), ...(alike ? [{ d: { k: "measure", all: kinds, of: kindOf }, rows: kinds.length, columns: dims.reduce((n, e) => n * e.all.length, perKind) }] : [])];
  if (!ways.length) ways.push({ d: { k: "who", all: [whoOf(list[0])], of: whoOf }, rows: 1, columns: values.length });
  const fits = ways.filter((w) => (w.rows <= MOST_ROWS && w.columns <= MOST_COLUMNS) || (w.rows <= 2 * MOST_ROWS && w.columns <= 2)).sort((a, b) => b.rows - a.rows)[0];
  if (!fits) return { error: `That would be ${ways.map((w) => `${w.rows} rows by ${w.columns} columns`).join(", or ")}. A table holds ${MOST_ROWS} rows and ${MOST_COLUMNS} columns of figures (or ${2 * MOST_ROWS} rows with one or two): group by something longer, ask for fewer states or measures, or use sort and limit. For many points over time, draw a chart.` };
  const { d } = fits, across = dims.filter((e) => e !== d), shown = d.k === "measure" ? values.filter((v) => v.kind === kinds[0]) : values;
  // The states in the order they're always given, unless the rows were ranked.
  const name = (k, v, side) => (k === "who" ? (v === "the NEM" ? (list.some(wholeNem) ? (side ? "All five, averaged" : "Average") : side ? "The NEM" : "NEM") : side ? v : STATES[v] || v) : k === "hours" ? capital(hoursSaid(v)) : k === "period" ? periodSaid(v, { long: side }) : v);
  const combos = across.reduce((all, e) => all.flatMap((c) => e.all.map((v) => [...c, [e, v]])), [[]]), key = (x, v) => [d.of(x), ...across.map((e) => e.of(x)), v.kind === undefined ? "" : d.k === "measure" ? "" : kindOf(x)].join("|"), found = new Map(list.map((x) => [key(x, { kind: "" }), x]));
  const columns = combos.flatMap((c) => shown.map((v) => ({ v, c, field: v.field, tool, right: true, rowsOf: d.all.map((r) => found.get([r, ...c.map(([, q]) => q), d.k === "measure" ? "" : v.kind].join("|"))) })));
  for (const c of columns) { c.values = c.rowsOf.map((x) => (x ? at(x, c.field) ?? null : null)); if (c.values.some(isDate)) { c.date = sameYear(c.values); c.right = false; } }
  written(columns);
  // What all the columns have in common goes above them once.
  const one = shown.length === 1 && combos.length > 1, first = columns[0], over = one ? [d.k === "measure" ? "" : first.v.head, valueUnit(first.v.x, first)].filter(Boolean).join(", ") : "";
  const partOf = (x) => (x && x.part_of_period ? x.part_of_period.replace(/ only$/, "") : ""), cellParts = columns.map((c) => c.rowsOf.map(partOf)), all = list.filter((x) => at(x, first.field) != null || x.hours === 0), every = all.length && all.every(partOf) && new Set(all.map(partOf)).size === 1 && !dims.some((e) => e.k === "period");
  const star = (e, v) => (!every && e.k === "period" ? [...new Set(list.filter((x) => e.of(x) === v).map(partOf).filter(Boolean))] : []), notes = new Map(), mark = (e, v) => { const p = star(e, v); if (!p.length) return ""; notes.set(v, p[0]); return "*"; };
  for (const c of columns) c.head = [...c.c.map(([e, v]) => ({ t: `${name(e.k, v, false)}${mark(e, v)}`, strong: true })), ...(one ? [] : [{ t: d.k === "measure" ? headOf(c.field) : c.v.head, strong: !c.c.length }, ...(c.date ? [] : [{ t: valueUnit(c.v.x, c) }])])].filter((h) => h.t);
  if (d.k === "measure" && !one) for (const c of columns) c.head = [...c.c.map(([e, v]) => ({ t: `${name(e.k, v, false)}${mark(e, v)}`, strong: true })), ...(c.field === "share_pct" ? [{ t: valueUnit(c.v.x, c), strong: !c.c.length }] : [{ t: headOf(c.field), strong: !c.c.length }, { t: c.date ? "" : valueUnit(c.v.x, c) }])].filter((h) => h.t);
  const side = { head: [{ t: d.k === "period" ? LABELS[by] || "Period" : d.k === "hours" ? "Hours" : d.k === "time" ? "" : d.k === "measure" ? "" : list.some(isPlant) ? "Station" : list.some((x) => x.interconnector) ? "Interconnector" : "State", strong: true }],
    cells: d.all.map((v) => ({ t: d.k === "measure" ? measureSaid(list.find((x) => kindOf(x) === v)) : `${name(d.k, v, true)}${mark(d, v)}` })) };
  const note = [notes.size ? `* Part only: ${[...new Set([...notes].map(([, p]) => partSaid(p, by)))].slice(0, 3).join("; ")}` : "", list.some((x) => x.missing) ? "A few 5-minute figures aren't in AEMO's records and are left out" : ""];
  const alone = !dimension && !mixed ? whoOf(list[0]) : "", hoursAlone = dims.some((e) => e.k === "hours") ? "" : list[0].hours_of_day || "";
  return { columns: [side, ...columns], over, note, alone: alone === "the NEM" ? "The NEM" : alone, hours: hoursAlone, halves: d.all.length > MOST_ROWS, byState: dimension && !list.some((x) => isPlant(x) || x.interconnector), fields: [...new Set(values.map((v) => v.field))], measures: [...new Set(values.map((v) => (v.x.measure ? measureSaid(v.x) : headOf(v.field))))] };
}

const FUEL_NAMES = new Set(FUELS.map(words));
const lower = (m) => (/^[A-Z]{2}/.test(m) ? m : `${m[0].toLowerCase()}${m.slice(1)}`);
const brief = (measures, first) => { const said = measures.length > 2 ? (measures.every((m) => FUEL_NAMES.has(m)) ? "generation by fuel" : `${measures.slice(0, 2).map(lower).join(", ")} and more`) : measures.map(lower).join(" and "); return first ? capital(said) : said; };

// One row with several figures reads better down the page: a line for each.
function upright(all, alone) {
  if (all.length < 3 || all[0].cells.length !== 1) return all;
  const columns = (alone ? all.slice(1) : all).filter((c) => !c.tight);
  const line = (c) => c.head.map((h) => h.t).join(", ") || " ";
  return [{ head: [{ t: "", strong: true }], cells: columns.map((c) => ({ t: line(c) })) }, { right: true, head: [{ t: "", strong: true }], cells: columns.map((c) => ({ t: [c.cells[0].t, c.cells[0].after].filter(Boolean).join(" ") })) }];
}

// Bars across the picture, a row each, with the figure at the end of each bar. A state's are its own colour, and a fuel's or a station's its fuel's.
const ONLY = { batteries: { fuel: "battery" }, sudden_stops: { fuel: "coal" } };   // tools whose lists are all one fuel
const BAR = { top: 118, high: 38, most: 430 };
const barColour = (x, name) => { const state = Object.entries(REGIONS).find(([k, v]) => v === name || STATES[v] === name); return state ? LINES[state[0]] : measureColour(x.fuel, x.region) || BLUE; };
function across({ title, sub, note, rows, data }) {
  const size = 22, wide = Math.min(BAR.most, Math.max(...rows.map((r) => widthOf(inFont(r.name), size)))), figures = Math.max(...rows.map((r) => widthOf(r.t, size))), left = LEFT + wide + 18, right = W - LEFT - figures - 14, all = rows.map((r) => (typeof r.v === "number" ? r.v : 0)), lo = Math.min(0, ...all), hi = Math.max(0, ...all), x = (v) => left + (lo < 0 ? figures + 14 : 0) + ((v - lo) / (hi - lo || 1)) * (right - left - (lo < 0 ? figures + 14 : 0));
  const body = rows.map((r, i) => {
    const y = BAR.top + i * BAR.high, mid = y + BAR.high / 2 + 8, v = typeof r.v === "number" ? r.v : 0, a = Math.min(x(0), x(v)), b = Math.max(x(0), x(v)), light = edgeOf(r.fill);
    return `${T(left - 14, mid, size, fit(inFont(r.name), size, wide), { anchor: "end" })}<rect x="${a.toFixed(1)}" y="${y + 5}" width="${Math.max(1, b - a).toFixed(1)}" height="${BAR.high - 10}" rx="3" fill="${r.fill}"${light ? ` stroke="${light}" stroke-width="1.5"` : ""}/>${T(v < 0 ? a - 10 : b + 10, mid, size, r.t, { anchor: v < 0 ? "end" : "start", fill: "#ffffff", weight: 600 })}`;
  }).join("");
  const foot = BAR.top + rows.length * BAR.high;
  return sheet({ title, sub, data, height: Math.max(420, foot + 58), body: `<line x1="${x(0).toFixed(1)}" x2="${x(0).toFixed(1)}" y1="${BAR.top}" y2="${foot}" stroke="#7d858b" stroke-width="2"/>${body}${note ? T(LEFT, foot + 24, 18, fit(inFont(note), 18, FULL), { fill: GREY }) : ""}` });
}
const NAMED_BY = ["battery", "unit", "station", "name", "record", "interconnector", "description", "constraint", "company", "interval_ending", "date", "year"];
// ---- The tool ----
export async function drawTable(args, call) {
  const inputs = asObject(args.inputs), tool = String(args.tool || (inputs && inputs.measure ? "interval_stats" : ""));
  if (!tool || !inputs) return { error: "Give tool (the tool whose figures fill the table) and inputs (an object with that tool's inputs)." };
  const asked1 = (Array.isArray(args.columns) ? args.columns : String(args.columns || "").split(",")).map((x) => String(x).trim()).filter(Boolean), fields = asked1.length ? [...new Set(asked1)] : null, get = async (a) => { const r = await call(tool, a); return (r && r.structuredContent) || (r && r.content ? JSON.parse(r.content[0].text) : r) || {}; };
  if (["sudden_stops", "loss_factors"].includes(tool) && !(inputs.unit && tool === "loss_factors")) inputs.limit = Math.min(MOST_ROWS, inputs.limit || MOST_ROWS);
  if (tool === "interval_stats" && inputs.sort && !inputs.limit) inputs.limit = MOST_ROWS;
  let b = await get(inputs), most = Math.max(1, Math.round(Number(args.rows)) || MOST_ROWS);
  if (/^Unknown argument: limit\b/.test(b.error || "")) { if (!args.rows) most = Math.max(1, Number(inputs.limit) || MOST_ROWS); delete inputs.limit; b = await get(inputs); }   // a tool with no limit of its own
  // The highest few of a grid of states and months would leave holes in it: that's asked for whole, and unranked.
  const varies = (f) => new Set(b.answer.rows.map((x) => JSON.stringify(f(x)))).size > 1;
  if (tool === "interval_stats" && b.answer && b.answer.rows_in_all && [(x) => [x.region, x.units, x.interconnector], (x) => x.period, (x) => x.hours_of_day, (x) => [x.measure, x.share_of]].filter(varies).length > 1) { delete inputs.sort; delete inputs.limit; b = await get(inputs); }
  if (b.error || !b.answer) return { error: String(b.error || "no figures").slice(0, 500) };
  const a = b.answer, lists = listsIn(a), usual = USUAL[tool] || {};
  const name = args.list || (tool === "interval_stats" && a.top && a.group_by === "none" ? "listed" : Object.keys(usual).find((k) => lists.has(k)) || (lists.has("rows") ? "rows" : [...lists.keys()][0]));
  let rows = lists.get(name);
  if (!rows) return { error: lists.size ? `The answer has no list called ${name}. It has: ${[...lists.keys()].join(", ")}.` : "That answer has no list of rows to make a table of." };
  if (args.only) { const w = String(args.only).toLowerCase(); rows = rows.filter((x) => Object.values(x).some((v) => typeof v === "string" && v.toLowerCase().includes(w))); if (!rows.length) return { error: `None of the rows in ${name} has "${args.only}" in its words.` }; }
  let by = a.group_by || a.rows_by || "", spans = [], made, answer, sub, shown = rows.length, total = rows.length;
  if (tool === "loss_factors" && (inputs.unit || inputs.station) && !fields && rows.length <= MOST_COLUMNS && rows.some((x) => x.every_year)) {   // a station's factors over the years
    rows = rows.filter((x) => Object.keys(x.every_year || {}).length).flatMap((x) => Object.entries(x.every_year).map(([y, mlf]) => ({ station: x.station, units: [x.unit], region: x.region, period: `financial year ${y}`, mlf }))); by = "financial_year";
  }
  if (rows.some((x) => x.period !== undefined)) {
    let more = null;
    if (args.against && args.against.from) {
      if (tool !== "interval_stats") return { error: "against goes with interval_stats." };
      const second = await get({ ...inputs, from: args.against.from, to: args.against.to || args.against.from });
      if (second.error || !second.answer) return { error: `For against: ${String(second.error || "no figures").slice(0, 400)}` };
      more = second.answer; spans = [a, more].sort((p, q) => (p.from < q.from ? -1 : 1));
      rows = spans.flatMap((p) => p.rows.map((x) => { const time = spanSaid(p.from, p.to, true); return by === "none" ? { ...x, period: time } : ["hour", "day_of_week", "weekday_or_weekend"].includes(by) ? { ...x, time } : x; }));
    }
    made = turned(rows, fields || (rows[0].mlf !== undefined ? ["mlf"] : null), { by, tool, sorted: !!inputs.sort || spans.length > 0 });
    if (made.error) return made;
    shown = rows.length;
    const few = a.rows_in_all ? `${rows.length} of ${a.rows_in_all.toLocaleString("en-AU")}, ${inputs.sort === "lowest" ? "lowest" : "highest"} first` : "";
    sub = [...(spans.length ? [capital(spans.map((p) => spanSaid(p.from, p.to)).join(" and ")), ...covers(a, made.hours).slice(1)] : tool === "loss_factors" ? ["A unit is paid its state's price times its factor"] : covers(a, made.hours)), made.alone, tool === "fleet_capacity_factor" ? `${FLEET[a.fuel]} in ${REGIONS[a.region] || "the NEM"}` : "", few];
    answer = { ...(more ? { ...a, from: undefined, to: undefined, whole_period: undefined, times: spans.map((p) => ({ from: p.from, to: p.to })) } : a), rows: [] };
    const keep = new Set(["region", "station", "units", "interconnector", "towards", "measure", "share_of", "less", "and", "period", "hours_of_day", "time", "part_of_period", "missing", ...made.fields.map((f) => f.split(".")[0])]);
    answer.rows = rows.map((x) => Object.fromEntries(Object.entries(x).filter(([k]) => keep.has(k))));
  } else {
    total = [a.stops, a.units_found, a.units_ranked, a.found, a.rows_in_all].find((v) => typeof v === "number" && v >= rows.length) || rows.length;
    if (args.list === "by_station" || args.list === "by_unit") total = rows.length;
    rows = rows.slice(0, Math.min(tool === "network_limits" ? LONG_ROWS : MOST_ROWS, inputs.limit || MOST_ROWS, most)); shown = rows.length;
    const own = usual[name], wanted = (fields || (typeof own === "function" ? own(inputs) : own) || [...Object.keys(rows[0]).filter((k) => typeof rows[0][k] === "string").slice(0, 2), ...numbersIn(rows[0]).slice(0, 4)]).filter((f) => fields || rows.some((x) => at(x, f) != null));
    if (name === "listed") { const size = inputs.top_by || "5min"; rows = rows.map((x) => { const { value, ...y } = x, end = y.interval_ending; return { ...y, ...(Object.values(y).includes(value) ? {} : { value }), interval_ending: size === "day" ? end.slice(0, 10) : end }; }); if (!fields) wanted.splice(0, wanted.length, ...(new Set(rows.map((x) => x.region)).size > 1 ? ["region"] : []), "interval_ending", ...numbersIn(rows[0])); }
    // Each row says what it's of: its state only where that tells the rows apart as well as its name would.
    const has = (f) => rows.some((x) => x[f] !== undefined), kinds = (f) => new Set(rows.map((x) => x[f])).size, own1 = NAMED_BY.find(has);
    if (!wanted.some((f) => NAMED_BY.includes(f)) && (own1 ? !wanted.includes("region") || kinds(own1) > kinds("region") : !wanted.includes("region"))) wanted.unshift(own1 || (has("region") ? "region" : Object.keys(rows[0])[0]));
    if (wanted.length > MOST_COLUMNS + 1 && wanted.includes("region") && wanted[0] !== "region") wanted.splice(wanted.indexOf("region"), 1);
    if (wanted.length > MOST_COLUMNS + 1) return { error: `That is ${wanted.length} columns; a table holds ${MOST_COLUMNS + 1}, the names included.` };
    made = listed(rows, wanted, a, tool);
    if (made.error) return made;
    const theirs = rows.map((x) => x.description || "").join(" ");   // the two of AEMO's shorthands nearly every limit has
    if (wanted.includes("description")) made.note = [/\bO\/L\b/.test(theirs) ? "O/L: overload" : "", /Out ?= ?Nil/i.test(theirs) ? "Out= Nil: with nothing out of service" : ""];
    const byState = made.columns.some((c) => c.head[0].t === "State"), order = { sudden_stops: { list: { newest: "newest first", longest: "longest off first" }[inputs.sort] || "most MW lost first" }, loss_factors: { units: { highest: "highest first", biggest_fall: "biggest falls first", biggest_rise: "biggest rises first" }[inputs.sort] || "lowest first" }, network_limits: { constraints: "most often first" }, rank_units: { rows: a.order === "lowest_first" ? "lowest first" : "highest first" },
      batteries: { ranking: `${inputs.order === "lowest_first" ? "lowest" : "highest"} ${{ sold: "energy sold", bought: "energy bought", price_received: "price received", price_paid: "price paid", registered_mw: "capacity" }[inputs.sort_by] || String(inputs.sort_by || "net_revenue").replace(/_/g, " ")} first` } }[tool]?.[name];
    const top = name === "listed" && /^\s*(\d+)?\s*(highest|lowest)?\s*(.*)$/i.exec(String(inputs.top)), slot = /^half hours|^hours/.exec((a.top && a.top[0] && a.top[0].ranked) || ""), each = (slot && slot[0]) || { "30min": "half hours", hour: "hours", day: "days" }[inputs.top_by] || "5-minute intervals";
    const ends = [...new Set(rows.map((x) => x.interval_ending).filter(isDate))].sort(), clockOf = (t) => periodSaid(t).split(", ")[1];
    sub = [a.trading_day ? `Market day from 4 am, ${periodSaid(a.trading_day)}${a.finished ? "" : `, so far: to ${clockOf(a.to)}`}` : a.from && a.to ? spanSaid(a.from, a.to) : a.date ? periodSaid(a.date) : a.year ? `Financial year ${a.year}, beside the year before` : tool === "records" && a.to ? `To ${periodSaid(a.to)}` : ends.length && !wanted.includes("interval_ending") ? `At ${periodSaid(ends[0])}${ends.length > 1 ? ` to ${clockOf(ends[ends.length - 1])}` : ""}` : "", ...(name === "listed" ? covers(a).slice(1) : []), ...made.said, !byState && typeof a.region === "string" ? capital(a.region) : !byState && (a.regions || []).length === 1 ? a.regions[0] : "", a.station ? plant(a.station) : "", a.fuel && !wanted.includes("fuel") ? FLEET[a.fuel] || capital(a.fuel) : "",
      tool === "loss_factors" ? "A unit is paid its state's price times its factor" : "", tool === "sudden_stops" ? capital(a.what) : tool === "network_limits" ? "How long AEMO's dispatch was at each limit" : top ? `${inputs.top_by === "one_a_day" ? `Each day's ${(top[2] || "highest").toLowerCase()} ${slot ? slot[0].slice(0, -1) : "5 minutes"}, for the ${rows.length} ${(top[2] || "highest").toLowerCase()} days` : `The ${rows.length} ${(top[2] || "highest").toLowerCase()} ${each}`}${rows[0].region && new Set(rows.map((x) => x.region)).size === 1 ? ` in ${rows[0].region}` : ""}` : "", total > shown ? `${shown} of ${total.toLocaleString("en-AU")}${order ? `, ${order}` : ""}` : order ? capital(order) : ""];
    const { [name]: gone, ...rest } = Object.fromEntries(Object.entries(a).filter(([, v]) => v === null || typeof v !== "object" || (Array.isArray(v) && v.every((x) => typeof x !== "object"))));
    answer = { ...rest, [name]: rows.map(scalars) };
  }
  const region = rows[0].region && new Set(rows.map((x) => x.region)).size === 1 ? capital(rows[0].region) : "", ranked = /^\s*\d*\s*(highest|lowest)?\s*(.*)$/i.exec(String(inputs.top || "")), often = made.measures && a.counted_only_when && made.fields.every((f) => /^(hours|intervals|days|share_of_time_pct)$/.test(f));
  const named = name === "listed" ? `${region ? `${region}: ` : ""}${(ranked[1] || "highest").toLowerCase()} ${lower(words(ranked[2].replace(/\b(nsw|qld|sa|tas|vic|nem)\b/gi, "").trim().replace(/ /g, "_") || String(inputs.measure).split(",")[0]))}` : often ? `${region ? `${region}: how` : "How"} often: ${a.counted_only_when.map(inDollars).join(" and ")}`
    : tool === "rank_units" ? `${FLEET[a.fuel] || "Power stations and batteries"} by ${lower(headOf((RANKED[inputs.by] || RANKED.energy)[0]))}` : tool === "loss_factors" && (inputs.station || inputs.unit) ? `${TITLES.loss_factors}: ${new Set(rows.map((x) => x.station)).size === 1 ? plant(rows[0].station) : capital(String(inputs.station))}` : TITLES[tool];
  const covered = [...new Set(sub.filter(Boolean))].map(capital).join(". "), timed = /interval_stats|sudden_stops|trading_day|right_now|network_limits/.test(tool);
  const columns = upright(made.columns, made.alone), body = columns[0].cells.length, plainOne = named || (made.measures ? `${made.alone ? `${made.alone}: ` : ""}${brief(made.measures, !made.alone)}${made.alone || !made.byState ? "" : " by state"}` : headOf(tool)), title = titleOf(args.title, [inputs, args.against || "", body, shown], plainOne);
  const dashes = columns.some((c) => c.cells.some((x) => x.t === NONE)), note = [...(made.note || []), dashes ? `${NONE} means no figure` : ""].filter(Boolean).join(". ");
  if (args.as === "bars") {
    const c = columns.find((x) => x.right && x.values && x.values.some((v) => typeof v === "number"));
    if (!c || columns !== made.columns) return { error: "There's no list of figures there to draw as bars: ask for a table." };
    const names = columns.filter((x) => !x.right && !x.tight && x !== c), what = [...c.head.map((h) => h.t).filter(Boolean)].join(", ");
    const drawnBars = across({ title, sub: `${covered}${covered ? ". " : ""}${what}${timed ? ". NEM time" : ""}`, note, column: c, data: dataOf(a), rows: c.values.map((v, i) => ({ v, t: c.cells[i].t, name: names.slice(0, 2).map((x) => [x.cells[i].t, x.cells[i].after].filter(Boolean).join(" ")).filter((x) => x && x !== NONE).join(", ").replace(/Battery Energy Storage System(?: \(BESS\))?/gi, "BESS"), fill: barColour(made.measures ? { fuel: (rows.find((r) => r.measure && names.length && measureSaid(r) === names[0].cells[i].t) || rows[0]).measure, region: rows[0].region } : { ...ONLY[tool], ...rows[i] }, names.length ? names[0].cells[i].t : "") })) });
    return { chart: { svg: drawnBars, alt: `${title}. ${covered}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${covered}. A bar for each of ${c.values.length} rows: ${what}`, ...answer }, ...(b.definitions ? { definitions: b.definitions } : {}) };
  }
  const svg = table({ title, sub: `${covered}${timed ? `${covered ? ". " : ""}NEM time` : ""}`, note, over: columns === made.columns ? made.over || "" : "", columns, halves: !!made.halves, data: dataOf(a) });
  const heads = made.columns.map((c) => c.head.map((h) => h.t).filter(Boolean).join(" ")).filter(Boolean);
  return { chart: { svg, alt: `${title}. ${covered}.` }, answer: { table: "drawn, and attached to the reply", shows: `${title}. ${covered}. ${made.columns[0].cells.length} row${made.columns[0].cells.length === 1 ? "" : "s"}; columns: ${heads.join("; ")}${made.over ? `. All are: ${made.over}` : ""}`, ...answer }, ...(b.definitions ? { definitions: b.definitions } : {}) };
}
