// The one rule for the newest figures held for a day, used by the data route (so every page, chart and download) and by
// the MCP server (so every AI connection tool): AEMO's final figures; else the first ones, from its next-morning report;
// else the first ones the live collector kept during the day (src/live.js). A figure on hand is never left out or said
// to be missing, and what is first and not yet final is marked.
//
// The builds write final and next-morning figures under the same names (day/, link/, price/, summary/), and the live
// collector its own (live/day/, live/link/; src/today.js puts the collectors' readings and the panel's together). Between midnight and the morning build, and for a day a build didn't bring
// in, the first three don't have the day but the live files do. newest() puts the day into a file as it is read:
//   day/<region>/<day>.json, link/<link>/<day>.json      the live file, in the final file's shape
//   price/<region>/<month>.json                          the day's plain average, highest, lowest and counts below $0
//   summary/<region>/<year>.json, summary/link/<link>/<year>.json, summary/spikes/<region>/<year>.json   the day's row
//   index.json                                           the days and months on hand reach the newest one held
//   status.json                                          newest_day where it is later, beside latest_day (the newest day a build brought in,
//                                                        which the watch on the daily update relies on)
// Nothing is written back: the stored files stay as the builds wrote them. Today isn't put in any of them (it is still
// going): pages and tools ask for it as "so far" from the live files. Only the last LIVE_DAYS days can change this way, so
// a request for anything older costs nothing more.

import { nemDate, remembered } from "./cache.js";
import { liveDoc } from "./today.js";

export const LIVE_DAYS = 31;  // the live files are kept this long
const REG = "nsw|qld|sa|tas|vic", REGIONS = REG.split("|"), PER_DAY = 288;
const FUELS = ["coal", "gas", "hydro", "wind", "solar", "battery", "other"];
const KINDS = [
  ["day", new RegExp(`^day/(${REG})/(\\d{4}-\\d{2}-\\d{2})\\.json$`)],
  ["link", /^link\/([a-z0-9][a-z0-9-]{0,40})\/(\d{4}-\d{2}-\d{2})\.json$/],
  ["price", new RegExp(`^price/(${REG})/(\\d{4}-\\d{2})\\.json$`)],
  ["year", new RegExp(`^summary/(${REG})/(\\d{4})\\.json$`)],
  ["linkyear", /^summary\/link\/([a-z0-9][a-z0-9-]{0,40})\/(\d{4})\.json$/],
  ["spikes", new RegExp(`^summary/spikes/(${REG})/(\\d{4})\\.json$`)],
  ["index", /^index\.json$/], ["status", /^status\.json$/],
];
export const FIRST_NOTE = "AEMO's first figures, collected during the day. AEMO's next-morning report replaces them.";
export const TEN_NOTE = "AEMO's first figures, collected during the day, with output by fuel about every 10 minutes. AEMO's next-morning report replaces them.";

const addDays = (d, n) => new Date(Date.parse(`${d}T00:00:00Z`) + n * 864e5).toISOString().slice(0, 10);
const sum = (a) => a.reduce((x, v) => x + v, 0);
const held = (a) => (a || []).filter((v) => v != null);
const r = (v, k) => (v == null ? null : Math.round(v * k) / k);
const lastOf = (m) => new Date(Date.UTC(+m.slice(0, 4), +m.slice(5, 7), 0)).getUTCDate();

// Which kind of file a key is, if it could hold a day of the last LIVE_DAYS before today: [kind, name, period], or null.
export function kindOf(key, now) {
  for (const [kind, re] of KINDS) {
    const m = re.exec(key);
    if (!m) continue;
    const today = nemDate(now), a = addDays(today, -LIVE_DAYS), b = addDays(today, -1), p = m[2] || "";
    if (kind === "day" || kind === "link") return p >= a && p <= b ? [kind, m[1], p] : null;
    if (p && !(p >= a.slice(0, p.length) && p <= b.slice(0, p.length))) return null;
    return [kind, m[1] || "", p];
  }
  return null;
}

// A live file (null if there is none, or it holds no reading), kept in memory a minute. A finished day's never changes
// again except by a filled gap.
export async function liveFile(env, key) {
  return remembered(`newest:${key}`, 60e3, async () => {
    const d = await liveDoc(env, key);
    return d && held(d.price || d.flow).length ? d : null;
  });
}
const liveDay = (env, region, d) => liveFile(env, `live/day/${region}/${d}.json`);
const liveLink = (env, link, d) => liveFile(env, `live/link/${link}/${d}.json`);

// ---- a live day in the shape of the final files ----
// output_step says output by fuel was read about every second interval for some of the day.
export function asDay(d) {
  const n = held(d.price).length, ten = FUELS.map((f) => held((d.output || {})[f]).length).reduce((a, b) => Math.max(a, b), 0) < 0.9 * n;
  const note = ten ? TEN_NOTE : FIRST_NOTE, roof = d.rooftop_solar && held(d.rooftop_solar.mw).length ? d.rooftop_solar : null, lack = roof ? 48 - held(roof.mw).length : 48;
  return { ...d, rooftop_solar: roof, notes: [note, ...(!roof ? ["AEMO's rooftop solar estimate for this day isn't included yet."]
    : lack ? [`AEMO's rooftop solar estimate isn't out yet, or wasn't collected, for ${lack} of the day's 48 half hours; the shares are of the rest of the day.`] : [])], provisional: true,
    first_figures: true, provisional_note: note, ...(ten ? { output_step: 2 } : {}) };
}
// Which reading of output by fuel stands for each interval up to `upTo`: its own, else the one just before or after (output was
// read about every 10 minutes for some days, and a file can be missed). [[interval, the reading's], ...]; none within two: left out.
export function readings(output, upTo) {
  const has = (i) => i >= 0 && i < PER_DAY && FUELS.some((f) => output[f] && output[f][i] != null), out = [];
  for (let i = 0; i < upTo; i += 1) { const at = [i, i - 1, i + 1, i - 2, i + 2].find(has); if (at !== undefined) out.push([i, at]); }
  return out;
}
export function asLink(d) { return { ...d, provisional: true, first_figures: true }; }

// Its figures for a month's price file. The price weighted by demand needs AEMO's native demand, which comes later.
export function priceFigures(d) {
  const p = held(d.price);
  return { avg5: r(sum(p) / p.length, 100), max5: Math.max(...p), min5: Math.min(...p), weighted: null, energy: null,
    below_0: p.filter((v) => v < 0).length, at_or_below_0: p.filter((v) => v <= 0).length };
}
// Its row in a yearly summary (scripts/display/summary.py day_figures). Each fuel's energy is the average of its readings (one
// for each interval, as readings() gives them) over the time the prices cover.
export function dayFigures(d, caps = []) {
  const p = held(d.price), dem = held(d.demand), net = held(d.net_imports), hours = p.length / 12;
  const cap = caps.filter(([from]) => from <= d.date).map(([, v]) => v).pop();
  const out = d.output || {}, read = readings(out, (d.price || []).reduce((a, v, i) => (v != null ? i + 1 : a), 0)).map(([, at]) => at);
  const energy = (a) => (read.length ? Math.round((sum(read.map((i) => a[i] || 0)) / read.length) * hours) : null);
  const mwh = Object.fromEntries(FUELS.map((f) => [f, energy(out[f] || [])]));
  mwh.charging = d.charging && read.length ? Math.round(-(sum(read.map((i) => d.charging[i] || 0)) / read.length) * hours) : null;
  mwh.net_imports = net.length ? Math.round(sum(net) / 12) : null;
  const roof = held((d.rooftop_solar || {}).mw || []);
  mwh.rooftop = roof.length === 48 ? Math.round(sum(roof) / 2) : null;   // only once every half hour's estimate is out
  const f = priceFigures(d);
  return { price_avg: f.avg5, price_weighted: null, price_high: f.max5, price_low: f.min5, price_energy: null, below_0: f.below_0, at_or_below_0: f.at_or_below_0,
    demand_avg: dem.length ? r(sum(dem) / dem.length, 10) : null, demand_max: dem.length ? Math.max(...dem) : null, demand_mwh: dem.length ? Math.round(sum(dem) / 12) : null,
    intervals: p.length, above_300: p.filter((v) => v > 300).length, at_cap: cap == null ? 0 : p.filter((v) => v >= cap - 0.005).length,
    output_intervals: read.length ? p.length : 0, mwh };
}
// An interconnector's day as the yearly file counts it (scripts/display/summary.py link_day).
export function linkFigures(d) {
  const f = held(d.flow), lim = { at_limit_to: 0, at_limit_from: 0, held_to: 0, held_from: 0 };
  (d.flow || []).forEach((v, i) => {
    if (v == null || v === 0) return;
    const e = (d.export_limit || [])[i], m = (d.import_limit || [])[i];
    if (e != null && v >= e - 1) lim[e >= 0 ? "at_limit_to" : "held_from"] += 1;
    else if (m != null && v <= m + 1) lim[m <= 0 ? "at_limit_from" : "held_to"] += 1;
  });
  const to = f.filter((v) => v > 0), from = f.filter((v) => v < 0);
  return { intervals: f.length, to_intervals: to.length, from_intervals: from.length, still_intervals: f.length - to.length - from.length,
    mwh_to: r(sum(to) / 12, 10), mwh_from: r(-sum(from) / 12, 10), max_to: to.length ? Math.max(...to) : 0, max_from: from.length ? -Math.min(...from) : 0, ...lim };
}

// The days before today, from the one after `last`, that `get` has a live file for: [[day, file], ...].
async function daysAfter(last, now, get, within = "") {
  const today = nemDate(now), out = [];
  let d = addDays(today, -LIVE_DAYS);
  if (last && last >= d) d = addDays(last, 1);
  for (; d < today; d = addDays(d, 1)) {
    if (within && !d.startsWith(within)) continue;
    const f = await get(d);
    if (f) out.push([d, f]);
  }
  return out;
}
const ROOF_FIRST = "rooftop_first_published";   // a yearly file's days whose rooftop solar is AEMO's estimate as first published
const withRow = (doc, day, row, skip = []) => {   // a yearly file's columns with one more day, in date order
  const at = doc.dates.findIndex((x) => x > day), i = at < 0 ? doc.dates.length : at;
  const put = (a, v) => [...a.slice(0, i), v ?? null, ...a.slice(i)];
  const out = { ...doc, dates: put(doc.dates, day) };
  for (const [k, v] of Object.entries(doc)) if (Array.isArray(v) && k !== "dates" && !skip.includes(k)) out[k] = put(v, row[k]);
  if (doc.mwh) out.mwh = Object.fromEntries(Object.entries(doc.mwh).map(([k, v]) => [k, put(v, (row.mwh || {})[k])]));
  return out;
};

// The file as it should be read: { doc, first: the days put in from first figures } where the newest figures change it,
// or null where the stored file stands as it is (or there is nothing at all). `doc` is the stored file, parsed, or null.
// index(): the stored index.json, for the spike files, which list only the days that had one.
export async function newest(env, key, doc, { now = Date.now(), index = async () => null } = {}) {
  const k = kindOf(key, now);
  if (!k || !env.SITE) return null;
  const [kind, name, period] = k;
  if (kind === "day" || kind === "link") {
    if (doc) return null;
    const f = kind === "day" ? await liveDay(env, name, period) : await liveLink(env, name, period);
    return f ? { doc: kind === "day" ? asDay(f) : asLink(f), first: [period] } : null;
  }
  if (kind === "price") {
    const base = doc || { region: `${name.toUpperCase()}1`, month: period, first_day: `${period}-01`, days: lastOf(period) };
    const cols = ["avg5", "max5", "min5", "weighted", "energy", "below_0", "at_or_below_0"];
    const out = { ...base }, first = [];
    for (const c of cols) out[c] = base[c] ? [...base[c]] : new Array(base.days).fill(null);
    const had = (d) => out.avg5[+d.slice(8) - 1] != null;
    for (const [d, f] of await daysAfter(null, now, async (x) => (x.startsWith(period) && !had(x) ? liveDay(env, name, x) : null), period)) {
      const v = priceFigures(f);
      for (const c of cols) out[c][+d.slice(8) - 1] = v[c];
      first.push(d);
    }
    return first.length ? { doc: { ...out, first_figures: first }, first } : null;
  }
  if (kind === "year" || kind === "linkyear") {
    if (!doc || !doc.dates) return null;   // a year's first days before its first build: the day files have them
    const have = new Set(doc.dates.slice(-LIVE_DAYS - 5)), get = kind === "year" ? liveDay : liveLink;
    let out = doc;
    const first = [];
    for (const [d, f] of await daysAfter(null, now, async (x) => (have.has(x) ? null : get(env, name, x)), period)) {
      const row = kind === "year" ? dayFigures(f, doc.caps) : linkFigures(f);
      out = withRow(out, d, row, ["caps", ROOF_FIRST]);
      if (out[ROOF_FIRST] && row.mwh.rooftop != null) out[ROOF_FIRST] = [...out[ROOF_FIRST], d].sort();
      first.push(d);
    }
    return first.length ? { doc: { ...out, first_figures: first }, first } : null;
  }
  if (kind === "spikes") {
    const ix = await index();
    const last = ix && ix.regions && ix.regions[name] && ix.regions[name].last;
    if (!doc || !doc.dates || !last) return null;
    let out = doc;
    const first = [];
    for (const [d, f] of await daysAfter(last, now, (x) => liveDay(env, name, x), period)) {
      first.push(d);
      const above = (f.price || []).map((v, i) => [i, v]).filter(([, v]) => v != null && v > (doc.level || 300));
      if (above.length) out = withRow(out, d, { highest: Math.max(...held(f.price)), intervals: above });
    }
    return first.length ? { doc: { ...out, first_figures: first }, first } : null;
  }
  if (!doc) return null;
  if (kind === "status") {
    const more = doc.latest_day ? await daysAfter(doc.latest_day, now, (d) => liveDay(env, "nsw", d)) : [];
    return more.length ? { doc: { ...doc, newest_day: more[more.length - 1][0] }, first: more.map(([d]) => d) } : null;
  }
  // index.json: each region's and interconnector's days, and each region's price months.
  const out = { ...doc, regions: { ...doc.regions }, prices: { ...doc.prices }, links: { ...doc.links } }, first = new Set(), days = {};
  const reach = (s, more) => {
    const got = more.map(([d]) => d), missing = [...(s.missing || [])];
    for (let d = addDays(s.last, 1); d < got[got.length - 1]; d = addDays(d, 1)) if (!got.includes(d)) missing.push(d);
    return { ...s, last: got[got.length - 1], missing };
  };
  await Promise.all([
    ...REGIONS.filter((x) => doc.regions && doc.regions[x] && doc.regions[x].last).map(async (x) => {
      const more = await daysAfter(doc.regions[x].last, now, (d) => liveDay(env, x, d));
      if (!more.length) return;
      more.forEach(([d]) => first.add(d));
      days[x] = more.map(([d]) => d);
      out.regions[x] = reach(doc.regions[x], more);
      const m = out.regions[x].last.slice(0, 7), p = (doc.prices || {})[x];
      if (p && p.last && m > p.last) out.prices[x] = { ...p, last: m };
    }),
    ...Object.keys(doc.links || {}).filter((x) => doc.links[x].last).map(async (x) => {
      const more = await daysAfter(doc.links[x].last, now, (d) => liveLink(env, x, d));
      if (!more.length) return;
      more.forEach(([d]) => first.add(d));
      days[x] = more.map(([d]) => d);
      out.links[x] = reach(doc.links[x], more);
    })]);
  return first.size ? { doc: { ...out, first_figures: days }, first: [...first].sort() } : null;
}
