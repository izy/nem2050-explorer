// Charts for replies on X (src/bot.js): the model says what to draw and for when, and this gets the figures from the
// server's own tools and draws them, so no number on a chart ever comes from the model. Colours and stacking order are
// the site's (public/assets/daychart.js, prices.js). SVG here; src/botpng.js makes the picture.
import { MONTHS, clock, fit, inFont, widthOf, wrap } from "./botlabels.js";

export const REGIONS = { nsw: "New South Wales", qld: "Queensland", sa: "South Australia", tas: "Tasmania", vic: "Victoria", nem: "the NEM" };
export const FUELS = [["coal", "Coal", "#a6561c"], ["gas", "Gas", "#6dd3bd"], ["hydro", "Hydro", "#178a4c"], ["other", "Other", "#8a8f93"], ["battery", "Batteries", "#5a64c8"],
  ["wind", "Wind", "#7fa6e3"], ["solar", "Solar farms", "#eea23a"], ["rooftop", "Rooftop solar", "#fff59e"]];
export const LINES = { nsw: "#7fa6e3", qld: "#e05c8a", sa: "#eea23a", tas: "#6dd3bd", vic: "#b79cf2", nem: "#f4f5f6" };
export const DAY = 864e5, W = 1200, H = 675, BOX = { l: 104, r: 36, t: 136, b: 142 };

const ms = (date) => Date.parse(`${date}T00:00:00Z`);
const iso = (t) => new Date(t).toISOString().slice(0, 10);
const words = (date) => { const [y, m, d] = date.split("-").map(Number); return `${d} ${MONTHS[m - 1]} ${y}`; };
const esc = (s) => inFont(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
export const f1 = (v) => (Math.round(v * 10) / 10).toString();
export const round = (v, n = 2) => Math.round(v * 10 ** n) / 10 ** n;

export const CHART_TOOL = { type: "function", function: { name: "draw_chart",
  description: "Draw a chart, which is attached to your reply as a picture. Use it when the post asks for a chart, graph or plot, or to be shown something over time. It draws generation (stacked by fuel, with rooftop solar, for one region or the NEM), price or demand (a line for each region), or price_and_demand, one above the other. "
    + "Up to two days is drawn every 5 minutes; up to two months, by day; longer, by month. Its answer gives the main figures on it. Then call send_reply with one short sentence to go with the picture: don't list what it shows. For anything else (shares, one fuel, a power station, hours below zero, an average day, only some hours) use chart_stats.",
  parameters: { type: "object", required: ["what", "regions"], properties: {
    what: { type: "string", enum: ["generation", "price", "demand", "price_and_demand"] },
    regions: { type: "array", items: { type: "string", enum: Object.keys(REGIONS) }, description: "One for generation; one to five for the others. nem is all five added up (not for price)." },
    period: { type: "string", enum: ["trading_day", "today", "last_24_hours", "dates"], description: "trading_day: the market day so far, from 4 am. today: from midnight. dates: use from and to." },
    from: { type: "string", description: "First day, YYYY-MM-DD, when period is dates." },
    to: { type: "string", description: "Last day, YYYY-MM-DD, when period is dates." } } } } };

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
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${tall}" width="${W}" height="${tall}"><rect width="${W}" height="${tall}" fill="#0f1113"/>${T(40, 54, size, fit(inFont(title), size, right - 40, true), { weight: 600, fill: "#ffffff" })}${lines.map((l, i) => T(40, 89 + i * 28, 22, l, { fill: GREY })).join("")}`
    + `${T(right, tall - 18, 20, site, { fill: "#f5b841", anchor: "end", weight: 600 })}${T(right - widthOf(site, 20, true) - 14, tall - 18, 20, `Data: ${data}`, { fill: GREY, anchor: "end" })}${extra ? `<g transform="translate(0 ${extra})">${body}</g>` : body}</svg>`;
}
const money = (v, dollars) => (dollars ? `${v < 0 ? "\u2212" : ""}$${shown(Math.abs(v))}` : shown(v).replace("-", "\u2212"));
export const rules = (ys, y, dollars) => ys.map((v) => `<line x1="${BOX.l}" x2="${right}" y1="${f1(y(v))}" y2="${f1(y(v))}" stroke="${v === 0 ? "#7d858b" : "#2b3034"}" stroke-width="${v === 0 ? 2 : 1.5}"/>${T(BOX.l - 12, y(v) + 7, 22, money(v, dollars), { fill: GREY, anchor: "end" })}`).join("");
export const along = (xs, y) => xs.map(([x, label, anchor]) => { const over = anchor !== "end" && x + widthOf(label, 22) / 2 > W - 8; return T(over ? W - 8 : x, y, 22, label, { fill: GREY, anchor: over ? "end" : anchor || "middle" }); }).join("");
// The key, spread over one line, or two if it's long.
function legend(key, top) {
  const lines = [[]];
  let w = 0;
  for (const [colour, name] of key) {
    const label = fit(inFont(name), 22, right - 80), wide = 28 + widthOf(label, 22) + 32;
    if (w + wide - 32 > right - 40 && lines[lines.length - 1].length) { lines.push([]); w = 0; }
    lines[lines.length - 1].push([colour, label, w]); w += wide;
  }
  return lines.map((l, i) => l.map(([colour, label, x]) => `<rect x="${f1(40 + x)}" y="${top + i * 30}" width="20" height="20" rx="4" fill="${colour}"/>${T(40 + x + 28, top + 17 + i * 30, 22, label)}`).join("")).join("");
}

export function frame({ title, sub, unit, ys, y, xs, key, marks, dollars, data }) {
  return sheet({ title, sub, data, body: `${T(BOX.l - 12, BOX.t - 20, 20, unit, { fill: GREY, anchor: "end" })}${marks.under || ""}${rules(ys, y, dollars)}${marks.over || ""}${along(xs, H - BOX.b + 34)}${legend(key, H - 90)}` });
}

// Two measures with different units, such as price and demand: a chart for each, one above the other, with the same time along
// the bottom. Never two scales on one chart: where the lines would cross there is only down to how the scales were chosen.
// room(i, all, unit) gives a chart's ticks and heights; panels are { name, unit, colour, ys, y, marks, dollars }.
const PANELS = [[166, 430], [512, 776]], TALL = 900;
export function room(i, lo, hi) {
  const ys = ticks(lo, hi, 4), [top, foot] = PANELS[i];
  return { ys, y: (v) => foot - ((v - ys[0]) / (ys[ys.length - 1] - ys[0])) * (foot - top) };
}
export function pair({ title, sub, xs, panels, key = [], data }) {
  const body = panels.map((p, i) => {
    const [top, foot] = PANELS[i], name = `${p.name}, ${p.unit}`;
    return `${p.colour ? `<rect x="40" y="${top - 39}" width="20" height="20" rx="4" fill="${p.colour}"/>` : ""}${T(p.colour ? 68 : 40, top - 21, 24, name, { weight: 600 })}`
      + `${xs.map(([x]) => `<line x1="${f1(x)}" x2="${f1(x)}" y1="${top}" y2="${foot}" stroke="#1f2427" stroke-width="1.5"/>`).join("")}${rules(p.ys, p.y, p.dollars)}${p.marks}`;
  }).join("");
  return sheet({ title, sub, data, height: TALL + (key.length ? 20 : -20), body: `${body}${along(xs, PANELS[1][1] + 34)}${key.length ? legend(key, PANELS[1][1] + 56) : ""}` });
}

const times = (start, end, x) => {
  const hours = (end - start) / 3600e3, step = hours <= 6 ? 1 : hours <= 13 ? 2 : hours <= 26 ? 3 : 6, out = [];
  for (let t = Math.ceil(start / (step * 3600e3)) * step * 3600e3; t <= end; t += step * 3600e3) out.push([x(t), clock(Math.round((t % DAY) / 60e3)), x(t) > W - BOX.r - 30 ? "end" : "middle"]);
  return out;
};

function areas(points, start, end, info) {
  const x = (t) => BOX.l + ((t - start) / (end - start)) * (W - BOX.l - BOX.r), stacks = points.map((p) => { let s = 0; return FUELS.map(([k]) => { const a = s; s += Math.max(0, p[k] || 0); return [a, s]; }); });
  const top = Math.max(...stacks.map((s) => s[s.length - 1][1]), 1), scale = top >= 20000 ? 1000 : 1, ys = ticks(0, top / scale), y = (v) => H - BOX.b - (v / ys[ys.length - 1]) * (H - BOX.t - BOX.b);
  const used = FUELS.map((f, i) => [f, i]).filter(([[k]]) => points.some((p) => p[k] > 0)), step = 5 * 60e3;
  let marks = "";
  for (const [[, , colour], i] of used) {
    // Broken where an interval is missing: a gap is never drawn over.
    let run = [];
    const flush = () => { if (run.length) marks += `<path fill="${colour}" d="M${f1(x(points[run[0]].t - step))} ${f1(y(stacks[run[0]][i][1] / scale))}${run.map((j) => `L${f1(x(points[j].t))} ${f1(y(stacks[j][i][1] / scale))}`).join("")}${[...run].reverse().map((j) => `L${f1(x(points[j].t))} ${f1(y(stacks[j][i][0] / scale))}`).join("")}L${f1(x(points[run[0]].t - step))} ${f1(y(stacks[run[0]][i][0] / scale))}Z"/>`; run = []; };
    points.forEach((p, j) => { if (j && p.t - points[j - 1].t > step) flush(); run.push(j); });
    flush();
  }
  return frame({ ...info, unit: scale === 1000 ? "GW" : "MW", ys, y, xs: times(start, end, x), key: used.map(([[, label, colour]]) => [colour, label]), marks: { under: marks } });
}

function bars(rows, info) {
  const n = rows.length, wide = (W - BOX.l - BOX.r) / n, totals = rows.map((r) => FUELS.reduce((s, [k]) => s + Math.max(0, r.v[k] || 0), 0)), top = Math.max(...totals, 1), scale = top >= 2e6 ? 1e6 : 1e3;
  const ys = ticks(0, top / scale), y = (v) => H - BOX.b - (v / ys[ys.length - 1]) * (H - BOX.t - BOX.b), used = FUELS.filter(([k]) => rows.some((r) => r.v[k] > 0));
  let marks = "";
  rows.forEach((r, i) => { let s = 0; for (const [k, , colour] of FUELS) { const v = Math.max(0, r.v[k] || 0); if (!v) continue; const a = y(s / scale), b = y((s + v) / scale); marks += `<rect x="${f1(BOX.l + i * wide + wide * 0.08)}" y="${f1(b)}" width="${f1(wide * 0.84)}" height="${f1(a - b)}" fill="${colour}"/>`; s += v; } });
  return frame({ ...info, unit: scale === 1e6 ? "TWh" : "GWh", ys, y, xs: labels(rows, (i) => BOX.l + (i + 0.5) * wide), key: used.map(([, label, colour]) => [colour, label]), marks: { under: marks } });
}
// Days as 5 Dec, months as Dec 2025 (or years, when there are many), never more than fit.
function labels(rows, x) {
  const months = rows[0].key.length === 7, many = months && rows.length > 30, every = Math.ceil(rows.length / (months ? 9 : 10)), out = [];
  rows.forEach((r, i) => { const [yr, m, d] = r.key.split("-"), name = MONTHS[m - 1].slice(0, 3);
    if (many ? m === "01" && (rows.length <= 150 || yr % 2 === 0) : i % every === 0) out.push([x(i), many ? yr : months ? `${name} ${yr}` : `${Number(d)} ${name}`]); });
  return out;
}

// A line, broken where a figure is missing.
export const lineOf = (points, x, y, colour) => { let d = "", on = false; for (const p of points) { if (typeof p.v !== "number") { on = false; continue; } d += `${on ? "L" : "M"}${f1(x(p.at))} ${f1(y(p.v))}${on ? "" : "h0.1"}`; on = true; } return d ? `<path d="${d}" fill="none" stroke="${colour}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>` : ""; };
const values = (series) => series.flatMap((s) => s.points.map((p) => p.v)).filter((v) => typeof v === "number");
// Price over demand, for the same places and times.
export const BLUE = "#7fa6e3";
const AMBER = "#eea23a";
function priceOverDemand(sets, info, xs, x) {
  const one = sets[0].length === 1, panels = sets.map((series, i) => {
    const all = values(series), big = i === 1 && Math.max(...all) >= 20000, k = big ? 1000 : 1, r = room(i, Math.min(0, ...all) / k, Math.max(1, ...all) / k), colour = one ? [BLUE, AMBER][i] : null;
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

// ---- The tool ----
export async function drawChart(args, call, now) {
  const nem = now + 10 * 3600e3, today = ms(iso(nem)), what = args.what, two = what === "price_and_demand", period = args.period || (args.from ? "dates" : "today");
  const regions = [...new Set((Array.isArray(args.regions) ? args.regions : [args.regions]).map((r) => String(r || "").toLowerCase()))].filter((r) => REGIONS[r]);
  if (!["generation", "price", "demand", "price_and_demand"].includes(what) || !regions.length) return { error: "what is generation, price, demand or price_and_demand; regions are nsw, qld, sa, tas, vic or nem." };
  if (what === "generation" && regions.length > 1) return { error: "Generation is drawn for one region at a time, or nem for all five added up." };
  if ((what === "price" || two) && regions.includes("nem")) return { error: "There's no one price for the NEM: name the regions." };
  let start, end, trading = false;
  if (period === "dates") {
    if (![args.from, args.to || args.from].every((d) => /^\d{4}-\d{2}-\d{2}$/.test(d || ""))) return { error: "from and to are dates, YYYY-MM-DD." };
    start = ms(args.from); end = Math.min(ms(args.to || args.from) + DAY, today + DAY);
    if (!(end > start) || start < ms("2009-07-01")) return { error: "The dates run from 1 July 2009 (generation and demand by day from November 2010) to today, first to last." };
  } else if (period === "last_24_hours") { end = Math.floor(nem / 3e5) * 3e5; start = end - DAY; }
  else if (period === "trading_day") { trading = true; start = today + 4 * 3600e3; if (nem < start + 6 * 60e3) start -= DAY; end = start + DAY; }
  else { start = today; end = today + DAY; }
  const place = regions.length === 1 ? REGIONS[regions[0]].replace("the NEM", "The NEM") : regions.length === 5 && !regions.includes("nem") ? "All five regions" : regions.map((r) => r.toUpperCase().replace("TAS", "Tas").replace("VIC", "Vic").replace("QLD", "Qld")).join(", ");
  const name = { generation: "generation by fuel", price: "wholesale price", demand: "demand", price_and_demand: "price and demand" }[what], title = `${place}: ${name}`;
  try {
    if (end - start <= 2 * DAY) {
      const stop = Math.min(end, nem), got = {};
      for (const r of regions) {
        if (r !== "nem") { got[r] = await fine(call, r, start, stop); continue; }
        const five = []; for (const k of ["nsw", "qld", "sa", "tas", "vic"]) five.push(await fine(call, k, start, stop));
        const at = five.map((l) => new Map(l.map((p) => [p.t, p])));
        got.nem = five[0].map((p) => at.map((m) => m.get(p.t))).filter((l) => l.every(Boolean)).map((l) => ({ t: l[0].t, demand: sumOf(l, "demand"), ...Object.fromEntries(FUELS.map(([k]) => [k, sumOf(l, k)])) }));
      }
      if (regions.some((r) => !got[r].length)) return { error: "Nothing on hand for that time." };
      const last = Math.min(...regions.map((r) => got[r][got[r].length - 1].t)), cut = last < end;
      const when = (t) => clock(Math.round(((t % DAY) + DAY) % DAY / 60e3)), one = iso(start) === iso(last - 1), both = `${when(start)}${one ? "" : `, ${words(iso(start))},`} to ${when(last)}`;
      const said = trading ? `Market day of ${words(iso(start))}, ${when(start)} to ${when(last)}${cut ? " so far" : ""}` : one ? `${words(iso(start))}, ${last - start >= DAY ? "midnight to midnight" : both.replace("12 am", "midnight")}${cut && period !== "last_24_hours" ? " so far" : ""}` : `${both}, ${words(iso(last - 1))}`;
      if (what === "generation") {
        const pts = got[regions[0]], mwh = Object.fromEntries(FUELS.map(([k]) => [k, Math.round(pts.reduce((s, p) => s + (p[k] || 0), 0) / 12)])), lastRoof = [...pts].reverse().find((p) => typeof p.rooftop === "number");
        const roof = !lastRoof ? "no rooftop solar estimate yet" : lastRoof.t < last ? `rooftop solar to ${when(lastRoof.t)}` : "";
        const peak = pts.reduce((m, p) => { const v = FUELS.reduce((s, [k]) => s + (p[k] || 0), 0); return v > m.v ? { v, t: p.t } : m; }, { v: 0 });
        const svg = areas(pts, start, end, { title, sub: `${said}. NEM time, every 5 minutes${roof ? `; ${roof}` : ""}` });
        return { chart: { svg, alt: `${title}. ${said}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${said}`, energy_mwh: mwh, most_generation: { mw: Math.round(peak.v), at: new Date(peak.t).toISOString().slice(0, 16) }, ...(roof ? { rooftop_solar: roof } : {}) } };
      }
      const x = (t) => BOX.l + ((t - start) / (end - start)) * (W - BOX.l - BOX.r), k = what;
      const setOf = (f) => regions.map((r) => ({ name: REGIONS[r].replace("the NEM", "The NEM"), colour: LINES[r], points: got[r].flatMap((p, i) => [...(i && p.t - got[r][i - 1].t > 3e5 ? [{ at: p.t - 3e5, v: null }] : []), { at: p.t, v: p[f] }]) }));
      const info = { title, sub: `${said}. NEM time, every 5 minutes` }, svg = two ? priceOverDemand([setOf("price"), setOf("demand")], info, times(start, end, x), x) : lines(setOf(k), info, times(start, end, x), x, k === "price");
      const of = (two ? ["price", "demand"] : [k]).flatMap((f) => regions.map((r) => { const l = got[r].filter((p) => typeof p[f] === "number"), hi = l.reduce((m, p) => (p[f] > m[f] ? p : m)), lo = l.reduce((m, p) => (p[f] < m[f] ? p : m)), at = (p) => new Date(p.t).toISOString().slice(0, 16); return { region: REGIONS[r], ...(two ? { measure: f } : {}), average: round(l.reduce((s, p) => s + p[f], 0) / l.length), highest: hi[f], highest_at: at(hi), lowest: lo[f], lowest_at: at(lo), latest: l[l.length - 1][f] }; }));
      return { chart: { svg, alt: `${title}. ${said}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${said}`, regions: of } };
    }
    const monthly = end - start > 62 * DAY, detail = monthly ? "monthly" : "daily", from = iso(start), to = iso(Math.min(end - DAY, today - DAY));
    const get = async (tool) => (await coarse(call, tool, { from, to, detail, region: regions.includes("nem") ? "all" : regions.join(",") })).rows;
    const rows = await get(what === "price" || two ? "prices" : "fuel_mix"), more = two ? await get("fuel_mix") : [];
    const wanted = regions.map((r) => REGIONS[r]), of = (r) => rows.filter((x) => x.region === r), keys = [...new Set(rows.filter((x) => wanted.includes(x.region)).map((x) => x.period))].sort();
    if (!keys.length) return { error: "Nothing on hand for those dates." };
    const said = `${monthly ? `${MONTHS[Number(keys[0].slice(5, 7)) - 1]} ${keys[0].slice(0, 4)} to ${MONTHS[Number(keys[keys.length - 1].slice(5, 7)) - 1]} ${keys[keys.length - 1].slice(0, 4)}${keys[keys.length - 1] === iso(nem).slice(0, 7) ? " so far" : ""}, by month` : `${words(keys[0])} to ${words(keys[keys.length - 1])}, by day`}`;
    if (what === "generation") {
      const at = new Map(of(wanted[0]).map((x) => [x.period, x.energy_mwh])), list = keys.map((key) => ({ key, v: at.get(key) || {} }));
      const noRoof = list.filter((r) => r.v.rooftop == null).length, note = noRoof === list.length ? ". No rooftop solar estimate for these dates" : noRoof ? ". Rooftop solar only where AEMO has an estimate" : "";
      return { chart: { svg: bars(list, { title, sub: `${said}${note}` }), alt: `${title}. ${said}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}. ${said}${note}`, first: { period: keys[0], energy_mwh: list[0].v }, last: { period: keys[keys.length - 1], energy_mwh: list[list.length - 1].v }, energy_mwh_in_all: Object.fromEntries(FUELS.map(([k]) => [k, Math.round(list.reduce((s, r) => s + (r.v[k] || 0), 0))])) } };
    }
    const x = (i) => BOX.l + (keys.length === 1 ? 0.5 : i / (keys.length - 1)) * (W - BOX.l - BOX.r - 24) + 12, under = labels(keys.map((key) => ({ key })), x);
    const seriesOf = (list, k) => regions.map((r) => { const at = new Map(list.filter((q) => q.region === REGIONS[r]).map((q) => [q.period, q[k] ?? (k !== "average" && q.demand_mwh ? round(q.demand_mwh / ((q.days || 1) * 24), 1) : undefined)])); return { r, name: REGIONS[r].replace("the NEM", "The NEM"), colour: LINES[r], points: keys.map((key, i) => ({ at: i, key, v: at.get(key) })) }; });
    const price = what === "price" || two, series = seriesOf(rows, price ? "average" : "demand_average_mw"), second = two ? seriesOf(more, "demand_average_mw") : [];
    const svg = two ? priceOverDemand([series, second], { title: `${place}: average price and demand`, sub: said }, under, x) : lines(series, { title: price ? `${place}: average wholesale price` : `${place}: average demand`, sub: said }, under, x, price);
    const sum = (s, measure) => { const l = s.points.filter((p) => typeof p.v === "number"), hi = l.reduce((m, p) => (p.v > m.v ? p : m)), lo = l.reduce((m, p) => (p.v < m.v ? p : m)); return { region: REGIONS[s.r], ...(measure ? { measure } : {}), first: l[0].v, last: l[l.length - 1].v, highest: hi.v, highest_period: hi.key, lowest: lo.v, lowest_period: lo.key }; };
    return { chart: { svg, alt: `${title}. ${said}.` }, answer: { chart: "drawn, and attached to the reply", shows: `${title}, the average for each ${monthly ? "month" : "day"}. ${said}`, regions: [...series.map((s) => sum(s, two ? "price" : null)), ...second.map((s) => sum(s, "demand"))] } };
  } catch (e) { return { error: `The chart couldn't be drawn: ${String((e && e.message) || e).slice(0, 200)}` }; }
}
