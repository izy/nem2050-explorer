// Charts for replies on X (src/bot.js): the model says what to draw and for when, and this gets the figures from the
// server's own tools and draws them, so no number on a chart ever comes from the model. The colours are the ones in common
// use for the market (src/botcolours.js). SVG here; src/botpng.js makes the picture.
import { BACK, BANDS, EDGE, LOAD, TOGETHER, USED, bandOfUnit, bandsOf, edgeOf, fillOf, hasPumps, patternsIn, sumBands, twoTone } from "./botcolours.js";
import { MONTHS, clock, fit, inFont, widthOf, wrap } from "./botlabels.js";

export const REGIONS = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria", nem: "the NEM" };
export const FUELS = ["coal", "gas", "hydro", "other", "battery", "wind", "solar", "rooftop"];   // as the tools name them
export const LINES = { nsw: "#7fa6e3", qld: "#e05c8a", sa: "#eea23a", tas: "#6dd3bd", vic: "#b79cf2", nem: "#f4f5f6" };
export const DAY = 864e5, W = 1200, H = 675, BOX = { l: 104, r: 36, t: 136, b: 142 };

const ms = (date) => Date.parse(`${date}T00:00:00Z`);
const iso = (t) => new Date(t).toISOString().slice(0, 10);
const words = (date) => { const [y, m, d] = date.split("-").map(Number); return `${d} ${MONTHS[m - 1]} ${y}`; };
// Words in a picture. One with a piece missing (undefined, NaN, an object where a figure should be) is never drawn.
const esc = (s) => { if (/\[object |\bundefined\b|\bNaN\b/.test(s)) throw new Error("part of the picture had no figure"); return plain(s); };
const plain = (s) => inFont(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
export const f1 = (v) => (Math.round(v * 10) / 10).toString();
export const round = (v, n = 2) => Math.round(v * 10 ** n) / 10 ** n;

export const CHART_TOOL = { type: "function", function: { name: "draw_chart",
  description: "Draw a chart, which is attached to your reply as a picture. Use it when the post asks for a chart, graph or plot, or to be shown something over time. It draws generation (stacked by fuel, with rooftop solar, and batteries charging and pumped hydro pumping below zero, each by itself, for one region or the NEM), price or demand (a line for each region), or price_and_demand, one above the other. "
    + "Up to two days is drawn every 5 minutes; up to two months, by day; longer, by month. Its answer gives the main figures on it. Then call send_reply with one short sentence to go with the picture: don't list what it shows. For anything else (by week, shares, one fuel, a power station, hours below zero, an average day, only some hours) use chart_stats; so too for batteries alone, charging and discharging: measure \"battery, battery_charging\", with group_by each_hour for a day or two.",
  parameters: { type: "object", required: ["what", "regions"], properties: {
    what: { type: "string", enum: ["generation", "price", "demand", "price_and_demand", "bid_stack"], description: "bid_stack: what was on offer at one moment, by price and fuel, in one state: give the day in from, and at." },
    regions: { type: "array", items: { type: "string", enum: Object.keys(REGIONS) }, description: "One for generation; one to five for the others. nem is all five added up (not for price)." },
    imports: { type: "boolean", description: "For one state's generation: true when the post asks where its power came from, or for its consumption or supply by source. Adds what it bought from other states on top, and what it sent them below zero." },
    period: { type: "string", enum: ["trading_day", "today", "last_24_hours", "dates"], description: "trading_day: the market day so far, from 4 am, or an earlier one, 4 am to 4 am, with its date in from. today: from midnight. dates: use from and to." },
    from: { type: "string", description: "First day, YYYY-MM-DD, when period is dates; or an earlier trading_day's date." },
    to: { type: "string", description: "Last day, YYYY-MM-DD, when period is dates." },
    at: { type: "string", description: "Only for bid_stack: the time, HH:MM (NEM time). Defaults to 18:00." } } } } };

const body = (r) => (r && r.structuredContent) || JSON.parse(r.content[0].text);

// Every 5 minutes between two times: { t (ms, NEM time), price, demand, each fuel }, for one region.
async function fine(call, region, start, end) {
  const out = [];
  for (let d = ms(iso(start)); d < end; d += DAY) {
    const from = Math.max(start, d), to = Math.min(end, d + DAY), hm = (t) => (t === d + DAY ? "24:00" : new Date(t).toISOString().slice(11, 16));
    if (to - from < 5 * 60e3) continue;
    const a = body(await call("day_on_the_grid", { region, date: iso(d), detail: "5min", start: hm(from), end: hm(to) }));
    if (a.error || !a.answer) { if (out.length || d + DAY < end) continue; throw new Error(a.error || "no figures"); }
    for (const x of a.answer.intervals || []) { const [h, m] = x.interval_ending.split(":").map(Number); out.push({ ...x, t: d + (h * 60 + m) * 60e3 }); }
  }
  return out;
}
// The parts of a state's hydro, charging and "other" that units' readings tell apart (src/more/fuel_parts.js), by state and day or
// month; and whether every state with pumped hydro has them for all of keys. Without them the picture says they're together.
async function partsOf(call, regions, from, to, detail) {
  try {
    const a = body(await call("fuel_parts", { region: regions.join(","), from, to, detail })).answer;
    return new Map(((a && a.rows) || []).map((x) => [`${x.region}|${x.period || x.date}`, x]));
  } catch { return new Map(); }
}
const dayOf = (t) => iso(t - 1), FIVE = ["nsw", "qld", "sa", "tas", "vic"];   // an interval that ends at midnight is the day before's
const ran = (p) => FUELS.some((k) => k !== "rooftop" && typeof p[k] === "number");
const sumOf = (list, key) => (list.some((x) => typeof x[key] !== "number") ? null : list.reduce((s, x) => s + x[key], 0));

// By day or month, from the tools that hold whole days.
async function coarse(call, tool, args) {
  const rows = [], today = [];
  for (let page = 1; page && page <= 15;) {
    const a = body(await call(tool, { ...args, ...(page > 1 ? { page } : {}) }));
    if (a.error || !a.answer) throw new Error(a.error || "no figures");
    rows.push(...(a.answer.rows || [])); if (page === 1) today.push(...(a.answer.today_so_far || []));
    page = a.answer.next_page;
  }
  return { rows, today };
}

// ---- Drawing ----
export function ticks(lo, hi, n = 5) {
  const raw = (hi - lo) / n || 1, mag = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map((k) => k * mag).find((s) => s >= raw * 0.999);
  const out = [];
  for (let v = Math.floor(lo / step + 1e-9) * step; ; v += step) { out.push(round(v, 6)); if (v >= hi - 1e-9) break; }
  return out;
}
export const T = (x, y, size, text, { fill = "#e8eaed", anchor = "start", weight = 400 } = {}) => `<text x="${f1(x)}" y="${f1(y)}" font-family="Inter" font-size="${size}" font-weight="${weight}" fill="${fill}" text-anchor="${anchor}">${esc(text)}</text>`;
const shown = (v) => (Math.abs(v) >= 1000 ? Math.round(v).toString().replace(/\B(?=(\d{3})+$)/g, ",") : String(round(v)));
export const GREY = "#b4bbc0";
const right = W - BOX.r;

// What every picture has: a title that fits, a line or more under it, and where the figures are from. extra is how far a long
// second line pushes the rest down; the picture is that much taller.
export function sheet({ title, sub, height = H, body, data = "AEMO" }) {
  const lines = wrap(inFont(sub), 22, right - 40, 3), extra = (lines.length - 1) * 28, size = [36, 34, 32, 30, 28].find((s) => widthOf(inFont(title), s, true) <= right - 40) || 28, tall = height + extra, site = "nemdata.gencost2050.au";
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${tall}" width="${W}" height="${tall}">${patternsIn(body)}<rect width="${W}" height="${tall}" fill="${BACK}"/>${T(40, 54, size, fit(inFont(title), size, right - 40, true), { weight: 600, fill: "#ffffff" })}${lines.map((l, i) => T(40, 89 + i * 28, 22, l, { fill: GREY })).join("")}`
    + `${T(right, tall - 18, 20, site, { fill: "#f5b841", anchor: "end", weight: 600 })}${T(right - widthOf(site, 20, true) - 14, tall - 18, 20, `Data: ${data}`, { fill: GREY, anchor: "end" })}${extra ? `<g transform="translate(0 ${extra})">${body}</g>` : body}</svg>`;
}
const money = (v, dollars) => (dollars ? `${v < 0 ? "\u2212" : ""}$${shown(Math.abs(v))}` : shown(v).replace("-", "\u2212"));
export const rules = (ys, y, dollars) => ys.map((v) => `<line x1="${BOX.l}" x2="${right}" y1="${f1(y(v))}" y2="${f1(y(v))}" stroke="${v === 0 ? "#7d858b" : "#2b3034"}" stroke-width="${v === 0 ? 2 : 1.5}"/>${T(BOX.l - 12, y(v) + 7, 22, money(v, dollars), { fill: GREY, anchor: "end" })}`).join("");
export const along = (xs, y) => xs.map(([x, label, anchor]) => { const over = anchor !== "end" && x + Math.max(...label.split("\n").map((l) => widthOf(l, 22))) / 2 > W - 8; return label.split("\n").map((l, i) => T(over ? W - 8 : x, y + 26 * i, 22, l, { fill: GREY, anchor: over ? "end" : anchor || "middle" })).join(""); }).join("");
// A colour's square in a key, or a piece of its line where it's dashed. Two colours, [above zero, below it], share the square.
export const swatch = (colour, x, y, dash = 0) => (Array.isArray(colour) && !dash ? `<path d="M${f1(x)} ${f1(y + 10)}v-6a4 4 0 0 1 4 -4h12a4 4 0 0 1 4 4v6z" fill="${colour[0]}"/><path d="M${f1(x)} ${f1(y + 10)}v6a4 4 0 0 0 4 4h12a4 4 0 0 0 4 -4v-6z" fill="${colour[1]}"/>` : Array.isArray(colour) ? swatch(colour[0], x, y, dash) : dash ? [...(edge(colour) ? [[edge(colour), 7]] : []), [colour, 4]].map(([c, wide]) => `<path d="M${f1(x)} ${f1(y + 10)}h24" fill="none" stroke="${c}" stroke-width="${wide}" stroke-linecap="round"${DASH[dash]}/>`).join("")
  : `<rect x="${f1(x)}" y="${f1(y)}" width="20" height="20" rx="4" fill="${colour}"${edge(colour) ? ` stroke="${edge(colour)}" stroke-width="2"` : ""}/>`);
const DASH = ["", ' stroke-dasharray="11 10"', ' stroke-dasharray="0.1 9"'], edge = (colour) => (colour[0] === "#" ? edgeOf(colour) : null);
// The key, spread over as many lines as it takes: [colour, name, dash] each.
function legend(key, top) {
  const lines = [[]];
  let w = 0;
  for (const [colour, name, dash] of key) {
    const label = fit(inFont(name), 22, right - 80), wide = 28 + widthOf(label, 22) + 32;
    if (w + wide - 32 > right - 40 && lines[lines.length - 1].length) { lines.push([]); w = 0; }
    lines[lines.length - 1].push([colour, label, w, dash]); w += wide;
  }
  return { lines: lines.length, svg: lines.map((l, i) => l.map(([colour, label, x, dash]) => `${swatch(colour, 40 + x, top + i * 30, dash)}${T(40 + x + 28 + (dash ? 6 : 0), top + 17 + i * 30, 22, label)}`).join("")).join("") };
}

export function frame({ title, sub, unit, ys, y, xs, key, marks, dollars, data }) {
  const deep = key.length && xs.some(([, label]) => label.includes("\n")) ? 26 : 0, k = legend(key, H - 90 + deep);   // names on two lines push the key down
  return sheet({ title, sub, data, height: H + deep + 30 * Math.max(0, k.lines - 2), body: `${T(BOX.l - 12, BOX.t - 20, 20, unit, { fill: GREY, anchor: "end" })}${marks.under || ""}${rules(ys, y, dollars)}${marks.over || ""}${along(xs, H - BOX.b + 34)}${k.svg}` });
}

// Two measures with different units, such as price and demand: a chart for each, one above the other, with the same time along
// the bottom. For more lines than one chart with two scales can hold, or when two charts are asked for.
// room(i, all, unit) gives a chart's ticks and heights; panels are { name, unit, colour, ys, y, marks, dollars }.
const PANELS = [[166, 430], [512, 776]], TALL = 900;
export function room(i, lo, hi) {
  const ys = ticks(lo, hi, 4), [top, foot] = PANELS[i];
  return { ys, y: (v) => foot - ((v - ys[0]) / (ys[ys.length - 1] - ys[0])) * (foot - top) };
}
export function pair({ title, sub, xs, panels, key = [], data }) {
  const body = panels.map((p, i) => {
    const [top, foot] = PANELS[i], name = `${p.name}, ${p.unit}`;
    return `${p.colour ? swatch(p.colour, 40, top - 39) : ""}${T(p.colour ? 68 : 40, top - 21, 24, name, { weight: 600 })}`
      + `${xs.map(([x]) => `<line x1="${f1(x)}" x2="${f1(x)}" y1="${top}" y2="${foot}" stroke="#1f2427" stroke-width="1.5"/>`).join("")}${rules(p.ys, p.y, p.dollars)}${p.marks}`;
  }).join("");
  return sheet({ title, sub, data, height: TALL + (key.length ? 20 : -20), body: `${body}${along(xs, PANELS[1][1] + 34)}${key.length ? legend(key, PANELS[1][1] + 56).svg : ""}` });
}

// Two measures with different units on one chart: a scale each, the first's on the left and the second's on the right, sharing the
// same lines across and the same zero, so neither starts part way up. FAR is where the lines across stop, with room for the second's figures.
export const FAR = W - 108;
const NICE = [1, 2, 2.5, 5, 10], stepFor = (v) => { const p = 10 ** Math.floor(Math.log10(v)); return NICE.find((n) => n * p >= v - 1e-9 * p) * p; };
export function twoScales(...of) {
  const deepest = of.some(([lo]) => lo < 0) ? 4 : 0;
  let best = null;
  // How many steps up and down from zero suit both: the pair that leaves the least of the height empty.
  for (let up = 3; up <= 6; up++) for (let down = deepest ? 1 : 0; down <= deepest; down++) {
    if (up + down > 7) continue;
    const steps = of.map(([lo, hi]) => stepFor(Math.max(hi / up, down ? -lo / down : 0) || 1)), full = steps.reduce((s, step, i) => s * ((of[i][1] - Math.min(0, of[i][0])) / ((up + down) * step)), 1);
    if (!best || full > best.full + 1e-9) best = { full, steps, up, down };
  }
  const foot = H - BOX.b, high = H - BOX.t - BOX.b, { up, down } = best;
  return best.steps.map((step) => ({ ys: Array.from({ length: up + down + 1 }, (_, i) => Math.round((i - down) * step * 1e6) / 1e6), y: (v) => foot - ((v / step + down) / (up + down)) * high }));
}
export function twoSided({ title, sub, xs, sides, key, marks, data }) {
  const k = legend(key, H - 90), [l, r] = sides, unit = (s, x, anchor) => T(x, BOX.t - 20, 20, s.unit, { fill: s.colour, anchor }), figures = (s, x, anchor) => s.ys.map((v) => T(x, s.y(v) + 7, 22, money(v, s.dollars), { fill: s.colour, anchor })).join("");
  const lines = l.ys.map((v) => `<line x1="${BOX.l}" x2="${FAR}" y1="${f1(l.y(v))}" y2="${f1(l.y(v))}" stroke="${v === 0 ? "#7d858b" : "#2b3034"}" stroke-width="${v === 0 ? 2 : 1.5}"/>`).join("");
  return sheet({ title, sub, data, height: H + 30 * Math.max(0, k.lines - 2), body: `${unit(l, BOX.l - 12, "end")}${unit(r, FAR + 12, "start")}${lines}${marks}${figures(l, BOX.l - 12, "end")}${figures(r, FAR + 12, "start")}${along(xs, H - BOX.b + 34)}${k.svg}` });
}

const times = (start, end, x) => {
  const hours = (end - start) / 3600e3, step = hours <= 6 ? 1 : hours <= 13 ? 2 : hours <= 26 ? 3 : 6, out = [];
  for (let t = Math.ceil(start / (step * 3600e3)) * step * 3600e3; t <= end; t += step * 3600e3) out.push([x(t), clock(Math.round((t % DAY) / 60e3)), x(t) > W - BOX.r - 30 ? "end" : "middle"]);
  return out;
};

// A stack by fuel: what was generated above the zero line, and below it what batteries and pumps used. list has the bands at each time
// (src/botcolours.js); units are [MW or MWh to divide by, its name], biggest first, with the size each starts at.
const ALL = [...BANDS, ...USED], HIGH = H - BOX.t - BOX.b, SEEN = 1.5, FAINT = 3, EDGED = 5;   // how thick a band is, in the picture's points: enough to see, for the small fuels, and with room for an edge
function stack(list, units) {
  const most = (keys) => Math.max(0, ...list.map((b) => keys.reduce((s, [k]) => s + b[k], 0))), top = Math.max(most(BANDS), 1), low = most(USED), thin = (k, least = SEEN) => (Math.max(...list.map((b) => b[k])) / (top + low)) * HIGH < least;
  // Too little biomass or diesel to see is left in "other", as the tools have it.
  for (const k of ["biomass", "diesel"]) if (thin(k, FAINT)) for (const b of list) { b.other += b[k]; b[k] = 0; }
  const [, scale, unit] = units.find(([from]) => top >= from), up = ticks(0, top / scale), ys = [...up.slice(1).map((v) => -v).filter((v) => v >= -low / scale).reverse(), ...up], foot = Math.min(ys[0], (-1.04 * low) / scale), y = (v) => H - BOX.b - ((v / scale - foot) / (up[up.length - 1] - foot)) * HIGH;
  const from = list.map((b) => { let up = 0, down = 0; return [...BANDS.map(([k]) => [up, (up += b[k])]), ...USED.map(([k]) => [down, (down -= b[k])])]; });
  return { ys, y, shown: (v) => y(v * scale), unit, from, bands: ALL.map(([k, name, colour], i) => ({ i, name, fill: fillOf(k), edge: k === "biomass" ? null : edgeOf(colour), k })).filter(({ k }) => list.some((b) => b[k] > 0)), key: (names = {}) => ALL.filter(([k]) => !thin(k, k === "other" ? FAINT : SEEN)).map(([k, name]) => [fillOf(k), names[k] || name]) };
}

function areas(points, start, end, info, names) {
  const x = (t) => BOX.l + ((t - start) / (end - start)) * (W - BOX.l - BOX.r), { ys, y, shown, unit, from, bands, key } = stack(points.map((p) => p.bands), [[20000, 1000, "GW"], [0, 1, "MW"]]), step = 5 * 60e3;
  // Broken where an interval is missing: a gap is never drawn over.
  const runs = [];
  points.forEach((p, j) => { if (!j || p.t - points[j - 1].t > step) runs.push([]); runs[runs.length - 1].push(j); });
  const line = (run, i, side) => [`${f1(x(points[run[0]].t - step))} ${f1(y(from[run[0]][i][side]))}`, ...run.map((j) => `${f1(x(points[j].t))} ${f1(y(from[j][i][side]))}`)];
  let marks = "", edges = "";
  for (const { i, fill, edge: light } of bands) for (const run of runs) {
    marks += `<path fill="${fill}" d="M${line(run, i, 1).join("L")}L${line(run, i, 0).reverse().join("L")}Z"/>`;
    // The light edge of a dark band, only where the band is thick enough to be seen.
    if (light) { let on = []; for (const j of [...run, -1]) { if (j >= 0 && Math.abs(y(from[j][i][1]) - y(from[j][i][0])) >= EDGED) on.push(j); else if (on.length) { edges += [0, 1].map((side) => `M${line(on, i, side).join("L")}`).join(""); on = []; } } }
  }
  if (edges) marks += `<path d="${edges}" fill="none" stroke="${EDGE}" stroke-width="1.5" stroke-linejoin="round"/>`;
  return frame({ ...info, unit, ys, y: shown, xs: times(start, end, x), key: key(names), marks: { under: marks } });
}

function bars(rows, info, names, units = [[2e6, 1e6, "TWh"], [0, 1e3, "GWh"]]) {
  const n = rows.length, wide = (W - BOX.l - BOX.r) / n, at = (i) => BOX.l + (i + 0.5) * wide, { ys, y, shown, unit, from, bands, key } = stack(rows.map((r) => r.bands), units);
  let marks = "", edges = "";
  rows.forEach((r, j) => { for (const { i, fill, edge: light } of bands) {
    const [a, b] = from[j][i].map(y), high = Math.abs(a - b), left = BOX.l + j * wide + wide * 0.08;
    if (high < 0.05) continue;
    marks += `<rect x="${f1(left)}" y="${f1(Math.min(a, b))}" width="${f1(wide * 0.84)}" height="${f1(high)}" fill="${fill}"/>`;
    if (light && high >= EDGED) edges += wide >= 24 ? `M${f1(left)} ${f1(a)}H${f1(left + wide * 0.84)}V${f1(b)}H${f1(left)}Z` : `M${f1(left)} ${f1(a)}h${f1(wide * 0.84)}M${f1(left)} ${f1(b)}h${f1(wide * 0.84)}`;
  } });
  if (edges) marks += `<path d="${edges}" fill="none" stroke="${EDGE}" stroke-width="1.5"/>`;
  return frame({ ...info, unit, ys, y: shown, xs: rows[0].name ? rows.map((r, i) => [at(i), r.name]) : labels(rows, at), key: key(names), marks: { under: marks } });
}
// Days as 5 Dec, months as Dec 2025 (or years, when there are many), never more than fit.
function labels(rows, x) {
  const months = rows[0].key.length === 7, many = months && rows.length > 30, every = Math.ceil(rows.length / (months ? 9 : 10)), out = [];
  rows.forEach((r, i) => { const [yr, m, d] = r.key.split("-"), name = MONTHS[m - 1].slice(0, 3);
    if (many ? m === "01" && (rows.length <= 150 || yr % 2 === 0) : i % every === 0) out.push([x(i), many ? yr : months ? `${name} ${yr}` : `${Number(d)} ${name}`]); });
  return out;
}

// A line, broken where a figure is missing. A dark colour is drawn over a wider light line, so it shows. dash: 1 for dashes, 2 for dots.
// colour can be two, [above zero, below it].
export const lineOf = (points, x, y, colour, dash = 0) => {
  let d = "", on = false;
  for (const p of points) { if (typeof p.v !== "number") { on = false; continue; } d += `${on ? "L" : "M"}${f1(x(p.at))} ${f1(y(p.v))}${on ? "" : "h0.1"}`; on = true; }
  const draw = (c, wide) => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${wide}" stroke-linejoin="round" stroke-linecap="round"${DASH[dash]}/>`;
  const two = Array.isArray(colour), light = two ? edge(colour[0]) || edge(colour[1]) : edge(colour), stroke = two ? twoTone(...colour, y(0)) : colour;
  return !d ? "" : light ? draw(light, 8) + draw(stroke, 5) : draw(stroke, 3.5);
};
const values = (series) => series.flatMap((s) => s.points.map((p) => p.v)).filter((v) => typeof v === "number");
// Price over demand, for the same places and times.
export const BLUE = "#7fa6e3";
function priceOverDemand(sets, info, xs, x) {
  const one = sets[0].length === 1, panels = sets.map((series, i) => {
    const all = values(series), big = i === 1 && Math.max(...all) >= 20000, k = big ? 1000 : 1, r = room(i, Math.min(0, ...all) / k, Math.max(1, ...all) / k), colour = one ? [BLUE, LOAD][i] : null;
    return { ...r, name: ["Price", "Demand"][i], unit: i ? (big ? "GW" : "MW") : "$/MWh", dollars: !i, colour, marks: series.map((s) => lineOf(s.points, x, (v) => r.y(v / k), colour || s.colour)).join("") };
  });
  return pair({ ...info, xs, panels, key: one ? [] : sets[0].map((s) => [s.colour, s.name]) });
}

function lines(series, info, xs, x, dollars) {
  const all = values(series), hi = Math.max(...all, 1), lo = Math.min(...all, 0), big = !dollars && hi >= 20000, k = big ? 1000 : 1;
  const ys = ticks(lo / k, hi / k), y = (v) => H - BOX.b - ((v - ys[0]) / (ys[ys.length - 1] - ys[0])) * (H - BOX.t - BOX.b);
  const marks = series.map((s) => lineOf(s.points, x, (v) => y(v / k), s.colour)).join("");
  return frame({ ...info, unit: dollars ? "$/MWh" : big ? "GW" : "MW", ys, y, xs, key: series.map((s) => [s.colour, s.name]), marks: { over: marks }, dollars });
}

// What's told of the bands that the tools' own names don't cover, in MWh: coal and hydro each have two in them. Where the units' readings tell
// them apart (whole), so do the picture and the totals: batteries charging and pumped hydro pumping are each by themselves in both.
function inParts(list, per, whole, states) {
  const e = Object.fromEntries(["black_coal", "brown_coal", "pumped_hydro", "battery_charging", "pumping"].map((k) => [k, Math.round(list.reduce((s, b) => s + b[k], 0) / per)])), pumps = states.some(hasPumps);
  return { of_which_mwh: { black_coal: e.black_coal, brown_coal: e.brown_coal, ...(whole && pumps ? { pumped_hydro_generating: e.pumped_hydro } : {}) }, used: whole ? { batteries_charging: e.battery_charging, ...(pumps ? { pumped_hydro_pumping: e.pumping } : {}) } : null,
    about: whole ? `Below zero the picture shows batteries charging${pumps ? " and pumped hydro pumping, each by itself in its own colour" : ""}. In the totals coal is black and brown together${pumps ? " and hydro has pumped hydro's output in it; the picture has them apart. Pumped hydro is Shoalhaven, Wivenhoe and Kidston; Tumut 3 can pump too, but its output is counted with other hydro" : ""}.`
      : "Coal is black and brown coal together; hydro has pumped hydro's output in it; charging, below zero, is batteries charging and pumped hydro pumping together, in the picture too." };
}
// What a state bought from the others less what it sent them, over the whole picture.
const netOf = (list, per) => ({ net_imports_mwh: Math.round(list.reduce((s, b) => s + b.imports - b.exports, 0) / per), about_imports: "Imports less exports over the interconnectors, each one of the picture's times by itself. Which fuels made the power that came in isn't known: a reply doesn't say." });
// The totals by fuel: what batteries and pumps used apart where the picture has them so, else together as charging.
const CALLED = { solar: "solar farms", rooftop: "rooftop solar", battery: "batteries" };
const order = (mwh) => ({ biggest_first: FUELS.filter((k) => mwh[k] > 0).sort((a, b) => mwh[b] - mwh[a]).map((k) => CALLED[k] || k).join(", ") });
const totals = (mwh, used) => { if (!used) return mwh; const { charging, ...made } = mwh; return { ...made, ...used }; };

// ---- What was on offer at a time: the MW available in each step of price, by fuel, and below zero the bids to buy power ----
const STEPS = [[-Infinity, "Below $0"], [0, "$0 to\n$50"], [50, "$50 to\n$100"], [100, "$100 to\n$300"], [300, "$300 to\n$1,000"], [1000, "$1,000 to\n$5,000"], [5000, "$5,000\nand over"]];   // as the bid_stack tool's
async function bidStack(args, call, region) {
  const m = /^([01]?\d|2[0-4]):([0-5]\d)$/.exec(args.at || "18:00"), min = m && Math.max(5, Math.floor((m[1] * 60 + Number(m[2])) / 5) * 5), hm = (t) => `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`;
  if (!m || min > 1440) return { error: "at is a time of day, HH:MM, such as 18:00." };
  const b = body(await call("bid_stack", { region, ...(args.from ? { date: args.from } : {}), start: hm(min - 5), end: hm(min) })), a = b.answer, x = a && a.intervals && a.intervals[0];
  if (!x) return { error: b.error || "No bids on hand for that time." };
  const rows = STEPS.map(([, name]) => ({ name, bands: sumBands([]) }));
  for (const [list, takes] of [[x.offers, false], [x.bids_to_consume, true]]) for (const [price, , mw, , unit] of list) { const k = bandOfUnit(region, unit, a.units[unit] || {}, takes), at = STEPS.findLastIndex(([from]) => price >= from); if (rows[at].bands[k] !== undefined) rows[at].bands[k] += mw; }
  const when = `${clock(min % 1440).replace("12 am", "midnight")}, ${words(a.date)}`, title = `${REGIONS[region]}: what was on offer, by price`, cost = typeof x.price === "number" ? `. The price was ${money(Math.round(x.price), true)}/MWh` : "", said = (b) => Object.fromEntries(Object.entries(b).filter(([, v]) => v >= 0.5).map(([k, v]) => [k, Math.round(v)]));
  return { chart: { svg: bars(rows, { title, sub: `${when}, NEM time. MW available at each price in $/MWh${rows.some((r) => USED.some(([k]) => r.bands[k] > 0)) ? "; under the line, bids to buy power" : ""}${cost}` }, {}, [[20000, 1000, "GW"], [0, 1, "MW"]]), alt: `${title}. ${when}.` },
    answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${when}`, date: a.date, interval_ending: x.interval_ending, price: x.price, mw_available_by_price: rows.map((r) => ({ price_step: r.name.replace("\n", " "), total_mw: Math.round(BANDS.reduce((s, [k]) => s + r.bands[k], 0)), ...said(r.bands) })), about: "MW available in each price step, for the 5 minutes that ended then; battery_charging, pumping and loads are bids to buy power." } };
}
const tumut = (states, used) => (states.includes("nsw") && used && used.pumped_hydro_pumping ? ". Hydro includes Tumut 3, which also pumps" : "");
const REGION_SAID = { ...REGIONS, nem: "the NEM" };

// ---- The tool ----
export async function drawChart(args, call, now) {
  const nem = now + 10 * 3600e3, today = ms(iso(nem)), what = args.what, two = what === "price_and_demand", period = args.period || (args.from ? "dates" : "today");
  const regions = [...new Set((Array.isArray(args.regions) ? args.regions : [args.regions]).map((r) => String(r || "").toLowerCase()))].filter((r) => REGIONS[r]);
  if (!["generation", "price", "demand", "price_and_demand", "bid_stack"].includes(what) || !regions.length) return { error: "what is generation, price, demand, price_and_demand or bid_stack; regions are nsw, qld, sa, tas, vic or nem." };
  if (what === "bid_stack") return regions.length === 1 && regions[0] !== "nem" ? bidStack(args, call, regions[0]).catch((e) => ({ error: `The chart couldn't be drawn: ${String((e && e.message) || e).slice(0, 200)}` })) : { error: "A bid stack is one state's: name it." };
  if (what === "generation" && regions.length > 1) return { error: "Generation is drawn for one region at a time, or nem for all five added up." };
  if ((what === "price" || two) && regions.includes("nem")) return { error: "There's no one price for the NEM: name the regions." };
  let start, end, trading = false;
  if (period === "dates") {
    if (![args.from, args.to || args.from].every((d) => /^\d{4}-\d{2}-\d{2}$/.test(d || ""))) return { error: "from and to are dates, YYYY-MM-DD." };
    start = ms(args.from); end = Math.min(ms(args.to || args.from) + DAY, today + DAY);
    if (!(end > start) || start < ms("2009-07-01")) return { error: "The dates run from 1 July 2009 (generation and demand by day from November 2010) to today, first to last." };
  } else if (period === "last_24_hours") { end = Math.floor(nem / 3e5) * 3e5; start = end - DAY; }
  else if (period === "trading_day") {   // the one so far, or an earlier one by its date
    const old = /^\d{4}-\d{2}-\d{2}$/.test(args.from || "") && ms(args.from) >= ms("2009-07-01") && ms(args.from) + 4 * 3600e3 < nem ? ms(args.from) : null;
    trading = true; start = (old ?? today) + 4 * 3600e3; if (old === null && nem < start + 6 * 60e3) start -= DAY; end = start + DAY;
  }
  else { start = today; end = today + DAY; }
  const place = regions.length === 1 ? REGIONS[regions[0]].replace("the NEM", "The NEM") : regions.length === 5 && !regions.includes("nem") ? "All five regions" : regions.map((r) => r.toUpperCase().replace("TAS", "Tas").replace("VIC", "Vic").replace("QLD", "Qld")).join(", ");
  const net = what === "generation" && args.imports === true && regions[0] !== "nem";
  const name = { generation: net ? "generation by fuel, and imports" : "generation by fuel", price: "wholesale price", demand: "demand", price_and_demand: "price and demand" }[what], title = `${place}: ${name}`;
  try {
    if (end - start <= 2 * DAY) {
      const stop = Math.min(end, nem), got = {};
      for (const r of regions) {
        if (r !== "nem") { got[r] = await fine(call, r, start, stop); continue; }
        const five = []; for (const k of FIVE) five.push(await fine(call, k, start, stop));
        const at = five.map((l) => new Map(l.map((p) => [p.t, p])));
        got.nem = five[0].map((p) => at.map((m) => m.get(p.t))).filter((l) => l.every(Boolean)).map((l) => ({ t: l[0].t, each: l, demand: sumOf(l, "demand") }));
      }
      if (regions.some((r) => !got[r].length)) return { error: "Nothing on hand for that time." };
      const last = Math.min(...regions.map((r) => got[r][got[r].length - 1].t)), cut = last < end;
      if (cut && end > nem && period !== "last_24_hours") end = Math.min(end, Math.max(start + 6 * 3600e3, Math.ceil(last / 3600e3) * 3600e3));   // a day so far ends at the next hour, not in a blank
      const when = (t) => clock(Math.round(((t % DAY) + DAY) % DAY / 60e3)), one = iso(start) === iso(last - 1), both = `${when(start)}${one ? "" : `, ${words(iso(start))},`} to ${when(last)}`;
      const said = trading ? `Market day of ${words(iso(start))}, ${when(start)} to ${when(last)}${cut ? " so far" : ""}` : one ? `${words(iso(start))}, ${last - start >= DAY ? "midnight to midnight" : both.replace("12 am", "midnight")}${cut && period !== "last_24_hours" ? " so far" : ""}` : (last - start) % DAY === 0 && start % DAY === 0 ? `${words(iso(start))} to ${words(iso(last - 1))}` : `${both}, ${words(iso(last - 1))}`;
      const stamp = (t) => new Date(t).toISOString().slice(0, 16).replace("T", " "), ran5 = { from: stamp(start), to: stamp(last) };
      if (what === "generation") {
        // Each state's figures at each time, then all of them together: a time without every state's output is left out.
        const states = regions[0] === "nem" ? FIVE : regions, parts = await partsOf(call, states, iso(start), dayOf(stop), "5min");
        const pts = got[regions[0]].map((p) => ({ t: p.t, each: p.each || [p] })).filter((p) => p.each.every(ran)).map(({ t, each }) => {
          const at = Math.round((t - ms(dayOf(t))) / 3e5) - 1, q = states.map((r) => { const x = parts.get(`${REGION_SAID[r]}|${dayOf(t)}`); return x ? Object.fromEntries(Object.entries(x).filter(([, v]) => Array.isArray(v)).map(([k, v]) => [k, v[at]])) : null; });
          return { t, ...Object.fromEntries(FUELS.map((k) => [k, k === "rooftop" ? sumOf(each, k) : each.reduce((s, x) => s + (x[k] || 0), 0)])), charging: each.reduce((s, x) => s + (x.charging || 0), 0), forecast: sumOf(each.map((x, i) => ({ mw: x.rooftop ?? (q[i] || {}).rooftop_forecast })), "mw"), split: states.every((r, i) => !hasPumps(r) || q[i]), bands: sumBands(each.map((x, i) => bandsOf(states[i], net ? { ...x, net: x.net_imports } : x, q[i]))) };
        });
        if (!pts.length) return { error: "No output by fuel on hand for that time." };
        // AEMO's estimate of rooftop solar is half an hour or more behind the rest. From its end, today's picture has AEMO's forecast of it where
        // every state has one, and the key says from when; so have its totals, and what goes with them says so.
        const lastRoof = [...pts].reverse().find((p) => typeof p.rooftop === "number"), ahead = pts.filter((p) => (!lastRoof || p.t > lastRoof.t) && p.forecast !== null);
        for (const p of pts) p.roof = p.rooftop;
        for (const p of ahead) p.bands.rooftop = p.roof = p.forecast;
        const guessed = ahead.some((p) => p.forecast > 0);
        // Today's newest prices can be ahead of its output: as the tools do, the time since the last reading counts as that reading.
        const newest = pts[pts.length - 1], counted = cut ? [...pts, ...got[regions[0]].filter((p) => p.t > newest.t).map((p) => ({ ...newest, roof: sumOf(p.each || [p], "rooftop") ?? (guessed ? newest.roof : null) }))] : pts, made = (p, k) => (k === "rooftop" ? p.roof : p[k]) || 0;
        const mwh = Object.fromEntries([...FUELS, "charging"].map((k) => [k, Math.round(counted.reduce((s, p) => s + made(p, k), 0) / 12)])), whole = pts.every((p) => p.split), { used, ...of } = inParts(counted.map((p) => p.bands), 12, whole, states);
        const roof = guessed ? "" : !lastRoof ? `no rooftop solar estimate${cut ? " yet" : ""}` : lastRoof.t < last ? `rooftop solar to ${when(lastRoof.t)}` : "", from = lastRoof ? ` from ${when(lastRoof.t)}` : "";
        const peak = pts.reduce((m, p) => { const v = FUELS.reduce((s, k) => s + made(p, k), 0); return v > m.v ? { v, t: p.t } : m; }, { v: 0 });
        const svg = areas(pts, start, end, { title, sub: `${said}. NEM time, every 5 minutes${roof ? `; ${roof}` : ""}${tumut(states, used)}` }, { ...(whole ? {} : TOGETHER), ...(guessed ? { rooftop: `Rooftop solar (${lastRoof ? "includes " : ""}AEMO's forecast${from})` } : {}) });
        return { chart: { svg, alt: `${title}. ${said}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${said}`, ...ran5, energy_mwh: totals(mwh, used), ...order(mwh), ...of, ...(net ? netOf(counted.map((p) => p.bands), 12) : {}), most_generation: { mw: Math.round(peak.v), at: new Date(peak.t).toISOString().slice(0, 16) }, ...(roof ? { rooftop_solar: roof } : {}), ...(guessed ? { rooftop_solar: `${lastRoof ? `AEMO's estimate to ${when(lastRoof.t)}; the picture goes on with` : "no estimate yet; the picture has"} AEMO's forecast, as its key says. The figures here have it too: a reply that gives rooftop solar's says "including AEMO's forecast${from}", never "for the rest of the day": it only fills in what has already happened` } : {}) } };
      }
      const x = (t) => BOX.l + ((t - start) / (end - start)) * (W - BOX.l - BOX.r), k = what;
      const setOf = (f) => regions.map((r) => ({ name: REGIONS[r].replace("the NEM", "The NEM"), colour: LINES[r], points: got[r].flatMap((p, i) => [...(i && p.t - got[r][i - 1].t > 3e5 ? [{ at: p.t - 3e5, v: null }] : []), { at: p.t, v: p[f] }]) }));
      const info = { title, sub: `${said}. NEM time, every 5 minutes` }, svg = two ? priceOverDemand([setOf("price"), setOf("demand")], info, times(start, end, x), x) : lines(setOf(k), info, times(start, end, x), x, k === "price");
      const of = (two ? ["price", "demand"] : [k]).flatMap((f) => regions.map((r) => { const l = got[r].filter((p) => typeof p[f] === "number"), hi = l.reduce((m, p) => (p[f] > m[f] ? p : m)), lo = l.reduce((m, p) => (p[f] < m[f] ? p : m)), at = (p) => new Date(p.t).toISOString().slice(0, 16); return { region: REGIONS[r], ...(two ? { measure: f } : {}), average: round(l.reduce((s, p) => s + p[f], 0) / l.length), highest: hi[f], highest_at: at(hi), lowest: lo[f], lowest_at: at(lo), latest: l[l.length - 1][f] }; }));
      return { chart: { svg, alt: `${title}. ${said}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${said}`, ...ran5, regions: of } };
    }
    const monthly = end - start > 62 * DAY, detail = monthly ? "monthly" : "daily", from = iso(start), to = iso(Math.min(end - DAY, today - DAY));
    const get = async (tool) => (await coarse(call, tool, { from, to, detail, region: regions.includes("nem") ? "all" : regions.join(",") })).rows;
    const rows = await get(what === "price" || two ? "prices" : "fuel_mix"), more = two ? await get("fuel_mix") : [];
    const wanted = regions.map((r) => REGIONS[r]), of = (r) => rows.filter((x) => x.region === r), keys = [...new Set(rows.filter((x) => wanted.includes(x.region)).map((x) => x.period))].sort();
    if (!keys.length) return { error: "Nothing on hand for those dates." };
    const said = `${monthly ? `${MONTHS[Number(keys[0].slice(5, 7)) - 1]} ${keys[0].slice(0, 4)} to ${MONTHS[Number(keys[keys.length - 1].slice(5, 7)) - 1]} ${keys[keys.length - 1].slice(0, 4)}${keys[keys.length - 1] === iso(nem).slice(0, 7) ? " so far" : ""}, by month` : `${words(keys[0])} to ${words(keys[keys.length - 1])}, by day`}`;
    if (what === "generation") {
      const states = regions[0] === "nem" ? FIVE : regions, at = new Map(rows.map((x) => [`${x.region}|${x.period}`, x])), parts = await partsOf(call, states, from, to, detail);
      const list = keys.map((key) => {
        const each = states.map((r) => { const x = at.get(`${REGION_SAID[r]}|${key}`); return { ...((x && x.energy_mwh) || {}), charging: x && x.charging_mwh, ...(net ? { net: x && x.net_imports_mwh } : {}) }; }), q = states.map((r) => parts.get(`${REGION_SAID[r]}|${key}`) || null), x = at.get(`${wanted[0]}|${key}`);
        return { key, v: { ...x.energy_mwh, charging: x.charging_mwh }, split: states.every((r, i) => !hasPumps(r) || q[i]), bands: sumBands(each.map((e, i) => bandsOf(states[i], e, q[i]))) };
      });
      const noRoof = list.filter((r) => r.v.rooftop == null).length, note = noRoof === list.length ? ". No rooftop solar estimate for these dates" : noRoof ? ". Rooftop solar only where AEMO has an estimate" : "", whole = list.every((r) => r.split), { used, ...of } = inParts(list.map((r) => r.bands), 1, whole, states);
      const inAll = Object.fromEntries([...FUELS, "charging"].map((k) => [k, Math.round(list.reduce((s, r) => s + (r.v[k] || 0), 0))]));
      const one = (r) => { const x = inParts([r.bands], 1, whole, states); return { period: r.key, energy_mwh: totals(r.v, x.used), of_which_mwh: x.of_which_mwh, ...(net ? { net_imports_mwh: Math.round(r.bands.imports - r.bands.exports) } : {}) }; };
      return { chart: { svg: bars(list, { title, sub: `${said}${note}${tumut(states, used)}` }, whole ? {} : TOGETHER), alt: `${title}. ${said}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${said}${note}`, from, to, first: one(list[0]), last: one(list[list.length - 1]), energy_mwh_in_all: totals(inAll, used), ...order(inAll), ...of, ...(net ? netOf(list.map((r) => r.bands), 1) : {}) } };
    }
    const x = (i) => BOX.l + (keys.length === 1 ? 0.5 : i / (keys.length - 1)) * (W - BOX.l - BOX.r - 24) + 12, under = labels(keys.map((key) => ({ key })), x);
    const seriesOf = (list, k) => regions.map((r) => { const at = new Map(list.filter((q) => q.region === REGIONS[r]).map((q) => [q.period, q[k] ?? (k !== "average" && q.demand_mwh ? round(q.demand_mwh / ((q.days || 1) * 24), 1) : undefined)])); return { r, name: REGIONS[r].replace("the NEM", "The NEM"), colour: LINES[r], points: keys.map((key, i) => ({ at: i, key, v: at.get(key) })) }; });
    const price = what === "price" || two, series = seriesOf(rows, price ? "average" : "demand_average_mw"), second = two ? seriesOf(more, "demand_average_mw") : [];
    const svg = two ? priceOverDemand([series, second], { title: `${place}: average price and demand`, sub: said }, under, x) : lines(series, { title: price ? `${place}: average wholesale price` : `${place}: average demand`, sub: said }, under, x, price);
    const sum = (s, measure) => { const l = s.points.filter((p) => typeof p.v === "number"), hi = l.reduce((m, p) => (p.v > m.v ? p : m)), lo = l.reduce((m, p) => (p.v < m.v ? p : m)); return { region: REGIONS[s.r], ...(measure ? { measure } : {}), first: l[0].v, last: l[l.length - 1].v, highest: hi.v, highest_period: hi.key, lowest: lo.v, lowest_period: lo.key }; };
    return { chart: { svg, alt: `${title}. ${said}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}, the average for each ${monthly ? "month" : "day"}. ${said}`, from, to, regions: [...series.map((s) => sum(s, two ? "price" : null)), ...second.map((s) => sum(s, "demand"))] } };
  } catch (e) { return { error: `The chart couldn't be drawn: ${String((e && e.message) || e).slice(0, 200)}` }; }
}
