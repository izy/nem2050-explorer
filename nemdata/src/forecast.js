// AEMO's price forecast (its pre-dispatch run): each region's price, demand, net imports, wind and solar farm output for every half
// hour to 4 am at the end of the last trading day it has offers for (16 to 40 hours ahead), run again every half hour on the offers lodged by then. The collectors
// (src/collect.js) fetch each run once; it is kept twice:
//
//   _collect/forecast/latest.json              the newest run
//   _collect/forecast/<day>/<HHMM>.json        every run, by when AEMO made it (NEM time), so forecasts can be set beside what happened
//
// and read as live/forecast/<region>.json, a region's newest forecast, put together as it is asked for.

import { remembered } from "./cache.js";
import { REGIONS, linkKey, tables } from "./live.js";

export const FORECAST_DIR = "https://nemweb.com.au/Reports/Current/PredispatchIS_Reports/", FORECAST_FILES = "PUBLIC_PREDISPATCHIS";
export const LATEST = "_collect/forecast/latest.json", runKey = (at) => `_collect/forecast/${at.slice(0, 10)}/${at.slice(11, 13)}${at.slice(14, 16)}.json`;
export const FORECAST_FILE = /^live\/forecast\/(nsw|qld|sa|tas|vic)\.json$/;
// The file is 10 MB opened, nine tenths of it the limits on the network, which come last: it is read up to there.
const REST = "\nI,PREDISPATCH,CONSTRAINT_SOLUTION";
const TIME = "NEM time (AEST, no daylight saving)";
const CREDIT = "Source data: Australian Energy Market Operator (AEMO), NEMWEB. © AEMO, used under AEMO's copyright permission. Calculations: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by AEMO.";
export const FORECAST_LABEL = "AEMO's forecast, run again every half hour on the offers companies have lodged by then. Prices can turn out far from it.";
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

export async function forecastDoc(env, key) {
  const m = FORECAST_FILE.exec(key);
  if (!m) return null;
  const f = await remembered("forecast:latest", 20e3, async () => { const o = await env.SITE.get(LATEST); if (!o) return null; try { return JSON.parse(await o.text()); } catch { return null; } });
  const r = f && f.regions && f.regions[m[1]];
  if (!r) return null;
  return { region: Object.keys(REGIONS).find((k) => REGIONS[k] === m[1]), time: TIME, label: FORECAST_LABEL, made_at: f.made_at, interval_minutes: 30, first_interval_end: f.ends[0], last_interval_end: f.ends[f.ends.length - 1],
    interval_ends: f.ends, price: r.price, demand: r.demand, net_imports: r.net_imports, wind: r.wind, solar: r.solar,
    units: "MW, averaged over the half hour, except price in $/MWh; net imports above zero, power coming in; wind and solar are farms, not rooftop panels",
    updated_at: f.updated_at, source: "AEMO NEMWEB current reports: PredispatchIS (regional prices and solution)", credit: CREDIT };
}
