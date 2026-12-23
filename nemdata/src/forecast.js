// AEMO's price forecast (its pre-dispatch run): each region's price, demand, net imports, wind and solar farm output for every half
// hour to 4 am at the end of the last trading day it has offers for (16 to 40 hours ahead), run again every half hour on the offers lodged by then. The collectors
// (src/collect.js) fetch each run once; it is kept twice:
//
//   _collect/forecast/latest.json              the newest run
//   _collect/forecast/<day>/<HHMM>.json        every run, by when AEMO made it (NEM time), so forecasts can be set beside what happened
//
// and read as live/forecast/<region>.json, a region's newest forecast, put together as it is asked for.
//
// Beside it, AEMO's forecast of rooftop solar, also run again every half hour: the newest only, _collect/forecast/rooftop.json, each
// region's average (mean) forecast from the half hour after the newest estimate on. It is given as rooftop_solar, a field of its own:
// AEMO's estimates of what rooftop solar made are another file (src/today.js), and the two are never joined.

import { remembered } from "./cache.js";
import { REGIONS, fields, linkKey, listingEnd, tables } from "./live.js";

export const FORECAST_DIR = "https://nemweb.com.au/Reports/Current/PredispatchIS_Reports/", FORECAST_FILES = "PUBLIC_PREDISPATCHIS";
export const LATEST = "_collect/forecast/latest.json", runKey = (at) => `_collect/forecast/${at.slice(0, 10)}/${at.slice(11, 13)}${at.slice(14, 16)}.json`;
export const ROOF_FORECAST_DIR = "https://nemweb.com.au/Reports/Current/ROOFTOP_PV/FORECAST/", ROOF_LATEST = "_collect/forecast/rooftop.json";
export const FORECAST_FILE = /^live\/forecast\/(nsw|qld|sa|tas|vic)\.json$/;
// The file is 10 MB opened, nine tenths of it the limits on the network, which come last: it is read up to there.
const REST = "\nI,PREDISPATCH,CONSTRAINT_SOLUTION";
const TIME = "NEM time (AEST, no daylight saving)";
const CREDIT = "Source data: Australian Energy Market Operator (AEMO), NEMWEB. © AEMO, used under AEMO's copyright permission. Calculations: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by AEMO.";
export const FORECAST_LABEL = "AEMO's forecast, run again every half hour on the offers companies have lodged by then. Prices can turn out far from it.";
export const ROOF_LABEL = "AEMO's forecast of rooftop solar, not its estimate of what the panels made. Half hours already begun keep the last forecast made for them.";
const nemTime = (s) => String(s || "").replace(/^(\d{4})\/(\d{2})\/(\d{2}) (\d{2}):(\d{2}).*$/, "$1-$2-$3T$4:$5");
const num = (s) => (s === "" || s == null || Number.isNaN(Number(s)) ? null : Number(s));
const r1 = (v) => (v == null ? null : Math.round(v * 10) / 10), r2 = (v) => (v == null ? null : Math.round(v * 100) / 100);

// The start of the first file in a zip, up to `mark` (all of it if the mark isn't there).
export async function unzipUpTo(buffer, mark = REST) {
  const b = new Uint8Array(buffer), dv = new DataView(b.buffer, b.byteOffset, b.byteLength);
  if (b.length < 30 || dv.getUint32(0, true) !== 0x04034b50) throw new Error("not a zip file");
  const method = dv.getUint16(8, true), start = 30 + dv.getUint16(26, true) + dv.getUint16(28, true);
  let end = b.length;   // to the central directory, which follows the file's data
  for (let i = b.length - 22; i >= Math.max(0, b.length - 65557); i -= 1) if (dv.getUint32(i, true) === 0x06054b50) { end = dv.getUint32(i + 16, true); break; }
  let size = dv.getUint32(18, true);
  if (!size) size = end - start;   // a file whose size is given after it
  if (method !== 8) throw new Error(`zip: compression method ${method}`);
  const reader = new Blob([b.subarray(start, start + size)]).stream().pipeThrough(new DecompressionStream("deflate-raw")).getReader();
  const words = new TextDecoder();
  const pieces = [];
  let tail = "", length = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return pieces.join("");
    const piece = words.decode(value, { stream: true }), look = tail + piece, at = look.indexOf(mark);
    pieces.push(piece);
    if (at >= 0) { await reader.cancel().catch(() => {}); return pieces.join("").slice(0, length - tail.length + at + 1); }
    length += piece.length; tail = look.slice(-mark.length);
  }
}

// A run: { made_at, ends: [the end of each half hour], regions: { nsw: { price, demand, net_imports, wind, solar } }, links: { id: [flow, export limit, import limit] } },
// each a list with a value for every half hour, null where AEMO gives none.
export function readForecast(text) {
  const t = tables(text, ["PREDISPATCH,REGION_PRICES", "PREDISPATCH,REGION_SOLUTION", "PREDISPATCH,INTERCONNECTOR_SOLN"]);
  const rows = (n) => t[`PREDISPATCH,${n}`].filter((r) => String(r.INTERVENTION) === "0");
  const made = /^C,[^,]*,PREDISPATCHIS,[^,]*,[^,]*,(\d{4}\/\d{2}\/\d{2}),(\d{2}:\d{2})/.exec(text);
  const prices = rows("REGION_PRICES").filter((r) => REGIONS[r.REGIONID]), ends = [...new Set(prices.map((r) => nemTime(r.DATETIME)))].sort();
  const out = { made_at: made ? nemTime(`${made[1]} ${made[2]}`) : null, ends, regions: {}, links: {} };
  const at = new Map(ends.map((e, i) => [e, i])), empty = () => new Array(ends.length).fill(null);
  for (const r of prices) (out.regions[REGIONS[r.REGIONID]] ||= { price: empty(), demand: empty(), net_imports: empty(), wind: empty(), solar: empty() }).price[at.get(nemTime(r.DATETIME))] = r2(num(r.RRP));
  for (const r of rows("REGION_SOLUTION")) {
    const o = out.regions[REGIONS[r.REGIONID]], i = at.get(nemTime(r.DATETIME));
    if (!o || i == null) continue;
    const net = num(r.NETINTERCHANGE);
    o.demand[i] = r1(num(r.TOTALDEMAND)); o.net_imports[i] = net == null ? null : r1(-net) || 0;
    o.wind[i] = r1(num(r.SS_WIND_CLEAREDMW)); o.solar[i] = r1(num(r.SS_SOLAR_CLEAREDMW));
  }
  for (const r of rows("INTERCONNECTOR_SOLN")) {
    const i = at.get(nemTime(r.DATETIME)), o = (out.links[linkKey(r.INTERCONNECTORID)] ||= [empty(), empty(), empty()]);
    if (i != null) [r.MWFLOW, r.EXPORTLIMIT, r.IMPORTLIMIT].forEach((v, k) => { o[k][i] = r1(num(v)); });
  }
  return out;
}

// The newest rooftop solar forecast a listing names, or null.
export function newestRoof(listing) {
  const names = listingEnd(listing, "PUBLIC_ROOFTOP_PV_FORECAST_\\d{12}", 8000).match(/PUBLIC_ROOFTOP_PV_FORECAST_\d{12,14}_\d+\.zip/gi) || [];
  return names.map((n) => n.toUpperCase().replace(/\.ZIP$/, ".zip")).sort().pop() || null;
}
const HALF = 30, minutesOf = (iv) => Date.parse(`${iv}:00Z`) / 60000, intervalOf = (m) => new Date(m * 60000).toISOString().slice(0, 16);
// A rooftop solar forecast, by the columns its own header line names: { made_at, ends: [the end of each half hour], regions: { nsw: [MW], ... } },
// null where AEMO gives none. Kept: the half hours after `from`, to `to`. Those before the file's first come from `held`, the forecast
// kept before it, which was the last to cover them. Anything unexpected is an error that says what was found, so the one held stays.
export function readRoofForecast(text, from, to, held = null) {
  const wrong = (what) => new Error(`rooftop solar forecast: ${what}`), NEED = ["REGIONID", "INTERVAL_DATETIME", "POWERMEAN"];
  const head = /^I,ROOFTOP,FORECAST,[^\r\n]*/m.exec(text);
  if (!head) throw wrong(`no ROOFTOP,FORECAST table, only ${[...String(text).matchAll(/^I,([^,\r\n]*,[^,\r\n]*)/gm)].map((m) => m[1]).join("; ").slice(0, 100) || "none"}`);
  const columns = fields(head[0]).slice(4), lacks = NEED.filter((c) => !columns.includes(c));
  if (lacks.length) throw wrong(`no ${lacks.join(" or ")} in ${columns.join(",")}`);
  const made = /^C,[^,]*,[^,]*,[^,]*,[^,]*,(\d{4}\/\d{2}\/\d{2}),(\d{2}:\d{2})/.exec(text);
  if (!made) throw wrong("no time in its first line");
  const mw = Object.fromEntries(Object.values(REGIONS).map((k) => [k, new Map()]));
  let first = null, last = null;
  for (const r of tables(text, ["ROOFTOP,FORECAST"], { "ROOFTOP,FORECAST": (f, at) => REGIONS[f[at.REGIONID]] })["ROOFTOP,FORECAST"]) {
    const at = nemTime(r.INTERVAL_DATETIME), v = num(r.POWERMEAN), m = mw[REGIONS[r.REGIONID]];
    if (!/^\d{4}-\d{2}-\d{2}T\d{2}:[03]0$/.test(at)) throw wrong(`a time that isn't a half hour's end: ${at.slice(0, 30)}`);
    if (m.has(at)) throw wrong(`two figures for ${r.REGIONID} at ${at}`);
    m.set(at, r1(v));
    if (v == null) continue;
    if (!first || at < first) first = at;
    if (at <= to && (!last || at > last)) last = at;
  }
  if (!last || last <= from) throw wrong(`no figures between ${from} and ${to}`);
  const before = (k, at) => (at < first ? held?.regions?.[k]?.[(held.ends || []).indexOf(at)] ?? null : null);
  const ends = [];
  for (let m = minutesOf(from) + HALF; m <= minutesOf(last); m += HALF) ends.push(intervalOf(m));
  while (Object.keys(mw).every((k) => (mw[k].get(ends[0]) ?? before(k, ends[0])) == null)) ends.shift();
  return { made_at: nemTime(`${made[1]} ${made[2]}`), ends, regions: Object.fromEntries(Object.keys(mw).map((k) => [k, ends.map((e) => mw[k].get(e) ?? before(k, e))])) };
}

// A region's rooftop solar forecast, to the end of the price forecast's last half hour: null where there is none on hand.
function roofFor(f, region, to) {
  const n = f && f.regions && f.regions[region] ? f.ends.filter((e) => e <= to).length : 0;
  return n ? { made_at: f.made_at, interval_minutes: HALF, first_interval_end: f.ends[0], mw: f.regions[region].slice(0, n), label: ROOF_LABEL } : null;
}

const kept = (env, name, key) => remembered(`forecast:${name}`, 20e3, async () => { const o = await env.SITE.get(key); if (!o) return null; try { return JSON.parse(await o.text()); } catch { return null; } });
export async function forecastDoc(env, key) {
  const m = FORECAST_FILE.exec(key);
  if (!m) return null;
  const [f, roof] = await Promise.all([kept(env, "latest", LATEST), kept(env, "rooftop", ROOF_LATEST).catch(() => null)]);   // a fault reading rooftop solar's leaves only that out
  const r = f && f.regions && f.regions[m[1]];
  if (!r) return null;
  const rooftop = roofFor(roof, m[1], f.ends[f.ends.length - 1]);
  return { region: Object.keys(REGIONS).find((k) => REGIONS[k] === m[1]), time: TIME, label: FORECAST_LABEL, made_at: f.made_at, interval_minutes: 30, first_interval_end: f.ends[0], last_interval_end: f.ends[f.ends.length - 1],
    interval_ends: f.ends, price: r.price, demand: r.demand, net_imports: r.net_imports, wind: r.wind, solar: r.solar,
    rooftop_solar: rooftop,
    units: "MW, averaged over the half hour, except price in $/MWh; net imports above zero, power coming in; wind and solar are farms, not rooftop panels, which are in rooftop_solar",
    updated_at: f.updated_at, source: "AEMO NEMWEB current reports: PredispatchIS (regional prices and solution)" + (rooftop ? ", ROOFTOP_PV FORECAST (rooftop solar)" : ""), credit: CREDIT };
}
