// The collectors' readings (src/collect.js) gathered into day files as they arrive, so a page, a download or an AI answer
// can read a day in one go:
//
//   _collect/day/<day>.json            each region's price, demand, net imports, output by fuel and charging, and each
//                                      interconnector's flow and limits, every 5 minutes: rounded and grouped as in the live
//                                      panel's files and the daily build's
//   _collect/fcas/<day>.json           each region's ten frequency-service prices
//   _collect/rooftop/<day>.json        AEMO's half-hourly estimates of rooftop solar; _collect/notices/<day>.json its market notices
//   _collect/units/<day>/<hour>.json   every unit's output, an hour a file (12 intervals)
//   _collect/limits/<day>/<hour>.json  the binding or violated constraints of each interval, an hour a file
//
// The small file kept for each interval stays the record: these are worked out from it, a slot at a time, and any interval a
// run missed is put in later from its own file. Slot 0 is the 5 minutes ending 00:05 NEM time. A slot with no reading is
// null, never zero.

import { remembered } from "./cache.js";
import { GROUPS, REGIONS, SLOTS, slotOf } from "./live.js";

export const FOLDER = "_collect/";
const two = (n) => String(n).padStart(2, "0");
export const dayKey = (d) => `${FOLDER}day/${d}.json`, fcasKey = (d) => `${FOLDER}fcas/${d}.json`;
export const unitsKey = (d, h) => `${FOLDER}units/${d}/${two(h)}.json`, limitsKey = (d, h) => `${FOLDER}limits/${d}/${two(h)}.json`;
export const roofKey = (d) => `${FOLDER}rooftop/${d}.json`, noticesKey = (d) => `${FOLDER}notices/${d}.json`;
const REGION_KEYS = Object.values(REGIONS);
const r1 = (v) => (v == null ? null : Math.round(v * 10) / 10), r2 = (v) => (v == null ? null : Math.round(v * 100) / 100);
const empty = (n = SLOTS) => new Array(n).fill(null);
const none = "0".repeat(SLOTS);
const mark = (s, i) => `${s.slice(0, i)}1${s.slice(i + 1)}`;

export const blankDay = (d) => ({ date: d, held: { dispatch: none, scada: none },
  regions: Object.fromEntries(REGION_KEYS.map((k) => [k, { price: empty(), demand: empty(), net_imports: empty(), output: Object.fromEntries(GROUPS.map((g) => [g, empty()])), charging: empty() }])), links: {} });

// AEMO's two half-hourly estimates of rooftop solar for a day, each region: slot 0 is the half hour ending 00:30 NEM time.
export const HALVES = 48;
export const blankRoof = (d) => ({ date: d, measurement: Object.fromEntries(REGION_KEYS.map((k) => [k, empty(HALVES)])), satellite: Object.fromEntries(REGION_KEYS.map((k) => [k, empty(HALVES)])) });
export function putRoof(doc, i, d) { for (const k of REGION_KEYS) if (d.regions[k] != null) doc[d.type][k][i] = d.regions[k]; }
// A region's estimate as a day file gives it: the measurement-based figure, else the satellite one (as the daily build has it).
// `to` is the end of the newest half hour out so far. A half hour with none is not out yet, or was missed: null, never zero.
export function roofOf(doc, region) {
  const a = doc && doc.measurement && doc.measurement[region], b = doc && doc.satellite && doc.satellite[region];
  if (!a && !b) return null;
  const mw = empty(HALVES).map((_, i) => r1((a && a[i]) ?? (b && b[i]) ?? null)), last = mw.reduce((x, v, i) => (v != null ? i : x), -1);
  if (last < 0) return null;
  return { interval_minutes: 30, first_interval_end: `${doc.date}T00:30`, mw, to: new Date(Date.parse(`${doc.date}T00:00:00Z`) + (last + 1) * 18e5).toISOString().slice(0, 16) };
}

// Output by fuel for each region from every unit's output, by the live panel's own rules (src/live.js readScada): a load's
// use, and a two-way unit's output below zero, count as charging. map: {DUID: [region, fuel group, G|L|B]}.
export function mixOf(units, map) {
  const out = Object.fromEntries(REGION_KEYS.map((k) => [k, { ...Object.fromEntries(GROUPS.map((g) => [g, 0])), charging: 0 }]));
  for (const [duid, v] of Object.entries(units)) {
    const u = map[duid], mw = v || 0, o = u && out[u[0]];
    if (!o) continue;
    if (u[2] === "L") o.charging -= Math.max(mw, 0);
    else {
      o[u[1] in o ? u[1] : "other"] += Math.max(mw, 0);
      if (u[2] === "B") o.charging += Math.min(mw, 0);
    }
  }
  for (const o of Object.values(out)) for (const k in o) o[k] = r1(o[k]);
  return out;
}

export function putDispatch(doc, i, d) {
  for (const k of REGION_KEYS) {
    const r = d.regions[k], o = doc.regions[k];
    if (!r) continue;
    o.price[i] = r2(r.price); o.demand[i] = r1(r.demand); o.net_imports[i] = r1(r.net_imports);
  }
  for (const [k, [flow, xl, il]] of Object.entries(d.links)) {
    const o = (doc.links[k] = doc.links[k] || { flow: empty(), export_limit: empty(), import_limit: empty() });
    o.flow[i] = r1(flow); o.export_limit[i] = r1(xl); o.import_limit[i] = r1(il);
  }
  doc.held.dispatch = mark(doc.held.dispatch, i);
}
export function putScada(doc, i, mix) {
  for (const k of REGION_KEYS) {
    for (const g of GROUPS) doc.regions[k].output[g][i] = mix[k][g];
    doc.regions[k].charging[i] = mix[k].charging;
  }
  doc.held.scada = mark(doc.held.scada, i);
}

// Puts readings into their day files. items: [{ kind: "dispatch" | "scada", d: the interval's file }]. read and write take a
// key and JSON; map() gives the unit list, services the names of the frequency-service prices, in the files' order.
export async function gather({ read, write, map, services, stamp }, items) {
  const docs = new Map();
  const doc = async (key, blank) => { if (!docs.has(key)) docs.set(key, (await read(key)) || blank()); return docs.get(key); };
  const units = items.some((x) => x.kind === "scada") ? await map() : null;
  for (const { kind, d } of items) {
    if (!d || !d.interval) continue;
    const [day, i] = slotOf(d.interval), h = Math.floor(i / 12);
    if (!(i >= 0 && i < SLOTS)) continue;
    const whole = await doc(dayKey(day), () => blankDay(day));
    if (kind === "dispatch") {
      if (!d.regions || !d.links) continue;
      putDispatch(whole, i, d);
      const f = await doc(fcasKey(day), () => ({ date: day, services, regions: Object.fromEntries(REGION_KEYS.map((k) => [k, services.map(() => empty())])) }));
      for (const k of REGION_KEYS) if (d.regions[k]) (d.regions[k].services || []).forEach((v, n) => { f.regions[k][n][i] = v; });
      (await doc(limitsKey(day, h), () => ({ date: day, hour: h, slots: {} }))).slots[i] = d.constraints || [];
    } else {
      if (!d.units) continue;
      putScada(whole, i, mixOf(d.units, units));
      const u = await doc(unitsKey(day, h), () => ({ date: day, hour: h, units: {} }));
      for (const [duid, mw] of Object.entries(d.units)) (u.units[duid] = u.units[duid] || empty(12))[i % 12] = mw;
    }
  }
  for (const [key, v] of docs) { v.updated_at = stamp; await write(key, v); }
  return Object.fromEntries([...docs].filter(([k]) => k.startsWith(`${FOLDER}day/`)).map(([, v]) => [v.date, heldCounts(v)]));
}
const ones = (s) => s.split("1").length - 1;
export const heldCounts = (doc) => ({ dispatch: ones(doc.held.dispatch), scada: ones(doc.held.scada) });

// ------------------------------------------------------------------ today's figures, as everything reads them
// live/day/<region>/<day>.json and live/link/<link>/<day>.json are what the pages, the downloads and the AI connection ask for.
// Each interval is the collectors' reading, and the live panel's (src/live.js, which writes the stored files of those names)
// where they have none. While PRESENT is in the bucket, everything is the panel's alone, as before (scripts/live_switch.py).

export const PRESENT = `${FOLDER}present.json`;
export const LIVE_FILE = /^live\/(day|link)\/([a-z0-9][a-z0-9-]{0,40})\/(\d{4}-\d{2}-\d{2})\.json$/;
const TIME = "NEM time (AEST, no daylight saving)";
const CREDIT = "Source data: Australian Energy Market Operator (AEMO), NEMWEB. © AEMO, used under AEMO's copyright permission. Calculations: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by AEMO.";
const REGION_ID = Object.fromEntries(Object.entries(REGIONS).map(([id, k]) => [k, id]));
const over = (a, b) => (b ? a.map((v, i) => v ?? b[i] ?? null) : a);   // a's figures, b's where a has none
const lastOf = (a) => { for (let i = a.length - 1; i >= 0; i -= 1) if (a[i] != null) return i; return -1; };

// How far apart the readings of output by fuel are: 5 minutes once the last two hours have one for (nearly) every interval, else 10.
export function outputMinutes(output, upTo) {
  const g = output.gas || Object.values(output)[0] || [], from = Math.max(0, upTo - 23);
  let n = 0;
  for (let i = from; i <= upTo; i += 1) if (g[i] != null) n += 1;
  return upTo >= from && n >= 0.75 * (upTo - from + 1) ? 5 : 10;
}
export function joinDay(panel, doc, region, roof = null) {
  const o = doc && doc.regions && doc.regions[region];
  if (!o) return panel;
  const p = panel || {}, output = Object.fromEntries(GROUPS.map((g) => [g, over(o.output[g], (p.output || {})[g])]));
  const price = over(o.price, p.price);
  return { region: REGION_ID[region], date: doc.date, time: TIME, interval_minutes: 5, first_interval_end: `${doc.date}T00:05`, ...p,
    price, demand: over(o.demand, p.demand), net_imports: over(o.net_imports, p.net_imports), output, charging: over(o.charging, p.charging),
    output_minutes: outputMinutes(output, Math.max(0, lastOf(price))), rooftop_solar: roof,
    label: roof ? "AEMO's dispatch figures, and its half-hourly estimate of rooftop solar" : "AEMO's dispatch figures, without rooftop solar", units: "MW, except price in $/MWh",
    source: `AEMO NEMWEB current reports: DispatchIS (prices, demand), Dispatch SCADA (unit output)${roof ? ", ROOFTOP_PV ACTUAL (rooftop solar)" : ""}`, credit: CREDIT, updated_at: [p.updated_at, doc.updated_at].filter(Boolean).sort().pop() };
}
// ends: { id, from, to }, from the build's index.json, needed only where the panel hasn't started the day's file.
export function joinLink(panel, doc, link, ends) {
  const o = doc && doc.links && doc.links[link];
  if (!o || !(panel || ends)) return panel;
  const p = panel || { link: ends.id, from: ends.from, to: ends.to }, price = (id) => ((doc.regions[REGIONS[id]] || {}).price || empty());
  return { date: doc.date, time: TIME, interval_minutes: 5, first_interval_end: `${doc.date}T00:05`, ...p,
    flow: over(o.flow, p.flow), export_limit: over(o.export_limit, p.export_limit), import_limit: over(o.import_limit, p.import_limit),
    price_from: over(price(p.from), p.price_from), price_to: over(price(p.to), p.price_to),
    notes: p.notes || ["Flow is AEMO's dispatch target for the interval: positive from the first region to the second. The export limit caps flow towards the second region and the import limit (below zero) caps flow back. Prices are each region's 5-minute price."],
    label: p.label || "AEMO's 5-minute dispatch figures as first published, replaced by AEMO's final figures once the daily update brings the day in", live: true, units: "MW, except prices in $/MWh",
    source: "AEMO NEMWEB current reports: DispatchIS (interconnector flows and limits, prices)", credit: CREDIT, updated_at: [p.updated_at, doc.updated_at].filter(Boolean).sort().pop() };
}

const parsed = async (env, key) => { const o = await env.SITE.get(key); if (!o) return null; try { return JSON.parse(await o.text()); } catch { return null; } };
// Whether today is on the panel's figures alone (looked at every 20 seconds), and a day's gathered file (kept 15 seconds).
export const presentOnly = (env) => remembered("today:present", 20e3, async () => !!(await env.SITE.head(PRESENT)));
export const gathered = (env, day) => remembered(`today:${day}`, 15e3, () => parsed(env, dayKey(day)));
// The day's rooftop solar (kept a minute); a fault reading it leaves only rooftop solar out.
const gatheredRoof = (env, day) => remembered(`roof:${day}`, 60e3, () => parsed(env, roofKey(day))).catch(() => null);
// The collectors' day, or null while the switch is off, there is none, or anything goes wrong reading it: the panel's then stand.
async function collectors(env, day) {
  try { return (await presentOnly(env)) ? null : await gathered(env, day); }
  catch (e) { console.error(JSON.stringify({ today: String((e && e.message) || e), day })); return null; }
}

// The file a live/day or live/link name stands for, or null if there is nothing for it.
export async function liveDoc(env, key) {
  const m = LIVE_FILE.exec(key);
  if (!m) return null;
  const [, kind, name, day] = m;
  const [panel, doc] = await Promise.all([parsed(env, key), collectors(env, day)]);
  if (!doc) return panel;
  try {
    if (kind === "day") return joinDay(panel, doc, name, roofOf(await gatheredRoof(env, day), name));
    const ends = panel ? null : (((await parsed(env, "index.json")) || {}).links || {})[name];
    return joinLink(panel, doc, name, ends);
  } catch (e) { console.error(JSON.stringify({ today: String((e && e.message) || e), key })); return panel; }
}

// live/now.json's mix of fuels: the collectors' newest reading where it is newer than the panel's.
export async function newestMix(env, now, mix) {
  const nem = new Date(now + 10 * 3600e3);
  for (const back of [0, 1]) {
    const day = new Date(nem.getTime() - back * 864e5).toISOString().slice(0, 10), doc = await collectors(env, day);
    const i = doc ? doc.held.scada.lastIndexOf("1") : -1;
    if (i < 0) continue;
    const interval = new Date(Date.parse(`${day}T00:00:00Z`) + (i + 1) * 3e5).toISOString().slice(0, 16);
    if (mix && mix.interval && mix.interval >= interval) return mix;
    return { interval, fetched_at: doc.updated_at, regions: Object.fromEntries(REGION_KEYS.map((k) => [k, { ...Object.fromEntries(GROUPS.map((g) => [g, doc.regions[k].output[g][i]])), charging: doc.regions[k].charging[i] }])),
      ...(mix && mix.units_left_out != null ? { units_left_out: mix.units_left_out } : {}) };
  }
  return mix;
}
