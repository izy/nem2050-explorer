// The collectors' readings (src/collect.js) gathered into day files as they arrive, so a page, a download or an AI answer
// can read a day in one go:
//
//   _collect/day/<day>.json            each region's price, demand, net imports, output by fuel and charging, and each
//                                      interconnector's flow and limits, every 5 minutes: rounded and grouped as in the live
//                                      panel's files and the daily build's
//   _collect/fcas/<day>.json           each region's ten frequency-service prices
//   _collect/units/<day>/<hour>.json   every unit's output, an hour a file (12 intervals)
//   _collect/limits/<day>/<hour>.json  the binding or violated constraints of each interval, an hour a file
//
// The small file kept for each interval stays the record: these are worked out from it, a slot at a time, and any interval a
// run missed is put in later from its own file. Slot 0 is the 5 minutes ending 00:05 NEM time. A slot with no reading is
// null, never zero.

import { GROUPS, REGIONS, SLOTS, slotOf } from "./live.js";

export const FOLDER = "_collect/";
const two = (n) => String(n).padStart(2, "0");
export const dayKey = (d) => `${FOLDER}day/${d}.json`, fcasKey = (d) => `${FOLDER}fcas/${d}.json`;
export const unitsKey = (d, h) => `${FOLDER}units/${d}/${two(h)}.json`, limitsKey = (d, h) => `${FOLDER}limits/${d}/${two(h)}.json`;
const REGION_KEYS = Object.values(REGIONS);
const r1 = (v) => (v == null ? null : Math.round(v * 10) / 10), r2 = (v) => (v == null ? null : Math.round(v * 100) / 100);
const empty = (n = SLOTS) => new Array(n).fill(null);
const none = "0".repeat(SLOTS);
const mark = (s, i) => `${s.slice(0, i)}1${s.slice(i + 1)}`;

export const blankDay = (d) => ({ date: d, held: { dispatch: none, scada: none },
  regions: Object.fromEntries(REGION_KEYS.map((k) => [k, { price: empty(), demand: empty(), net_imports: empty(), output: Object.fromEntries(GROUPS.map((g) => [g, empty()])), charging: empty() }])), links: {} });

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
