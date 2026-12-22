// The last month's figures as AEMO first published them, minutes after each interval, from what the collectors keep
// (src/collect.js, src/today.js), as files anyone can ask for:
//
//   live/units/<region>/<day>.json       every unit's output, each 5 minutes
//   live/frequency/<region>/<day>.json   the prices of the ten frequency services, each 5 minutes
//   live/limits/<day>.json               the network and system limits binding in each 5 minutes, as constraints/<day>.json has them
//   live/notices/<day>.json              AEMO's market notices made that day, in its own words (kept for good, not 31 days)
//
// Each is put together as it is asked for; nothing is written. They start on 22 December 2026 at 2:05 pm (the 5 minutes to then) and
// go back 31 days. Slot 0 is the 5 minutes ending 00:05 NEM time. A slot with no reading is null, never zero.

import { remembered } from "./cache.js";
import { REGIONS, SLOTS } from "./live.js";
import { fcasKey, limitsKey, noticesKey, unitsKey } from "./today.js";

export const RECENT_FROM = "2026-12-22", RECENT_DAYS = 31;
export const RECENT_FILE = /^live\/(?:(units|frequency)\/(nsw|qld|sa|tas|vic)|(notices|limits))\/(\d{4}-\d{2}-\d{2})\.json$/;
const TIME = "NEM time (AEST, no daylight saving)";
const CREDIT = "Source data: Australian Energy Market Operator (AEMO), NEMWEB. © AEMO, used under AEMO's copyright permission. Calculations: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by AEMO.";
const REGION_ID = Object.fromEntries(Object.entries(REGIONS).map(([id, k]) => [k, id]));
// The ten services, in the collectors' order (src/collect.js SERVICES).
export const SERVICE_KEYS = ["raise_1_second", "raise_6_second", "raise_60_second", "raise_5_minute", "raise_regulation", "lower_1_second", "lower_6_second", "lower_60_second", "lower_5_minute", "lower_regulation"];
export const FIRST_FIGURES = "AEMO's figures as first published. Any it revises later aren't changed here.";

const parsed = async (env, key) => { const o = await env.SITE.get(key); if (!o) return null; try { return JSON.parse(await o.text()); } catch { return null; } };
const head = (region, day) => ({ region: REGION_ID[region], date: day, time: TIME, interval_minutes: 5, first_interval_end: `${day}T00:05`, label: FIRST_FIGURES });

// A day's 24 files of units (an hour each), kept a minute.
const hours = (env, day) => remembered(`units:${day}`, 60e3, () => Promise.all(Array.from({ length: 24 }, (_, h) => parsed(env, unitsKey(day, h)))));

export async function unitsDoc(env, region, day) {
  const [files, list] = await Promise.all([hours(env, day), remembered("units:list", 300e3, () => parsed(env, "live/units.json"))]);
  if (!files.some(Boolean)) return null;
  const map = (list && list.units) || {}, units = {}, kinds = {};
  let updated = null;
  files.forEach((f, h) => {
    if (!f) return;
    if (!updated || f.updated_at > updated) updated = f.updated_at;
    for (const [duid, mw] of Object.entries(f.units)) {
      if (!map[duid] || map[duid][0] !== region) continue;
      const a = (units[duid] = units[duid] || new Array(SLOTS).fill(null));
      mw.forEach((v, i) => { a[h * 12 + i] = v == null ? null : Math.round(v * 100) / 100; });
      kinds[duid] = { fuel: map[duid][1], kind: { G: "generator", L: "load", B: "bidirectional" }[map[duid][2]] || null };
    }
  });
  return { ...head(region, day), about: kinds, units, units_are: "MW: each unit's output as AEMO read it at the start of the 5 minutes; below zero, a battery charging; a load's figure is what it used",
    updated_at: updated, source: "AEMO NEMWEB current reports: Dispatch SCADA (unit output)", credit: CREDIT };
}
export async function frequencyDoc(env, region, day) {
  const f = await remembered(`fcas:${day}`, 30e3, () => parsed(env, fcasKey(day)));
  if (!f || !f.regions || !f.regions[region]) return null;
  return { ...head(region, day), prices: Object.fromEntries(SERVICE_KEYS.map((k, n) => [k, f.regions[region][n]])), units_are: "$/MW for an hour of the service, each 5 minutes",
    updated_at: f.updated_at, source: "AEMO NEMWEB current reports: DispatchIS (regional prices of the frequency services)", credit: CREDIT };
}

export async function noticesDoc(env, day) {
  const f = await remembered(`notices:${day}`, 30e3, () => parsed(env, noticesKey(day)));
  if (!f || !Array.isArray(f.notices)) return null;
  return { date: day, time: TIME, notices: f.notices.map((x) => ({ id: x.id, created: x.created, type: x.type, type_words: x.type_words, reference: x.reference, text: x.text })),
    label: "AEMO's market notices, in its own words, as it issued them", updated_at: f.updated_at, source: "AEMO NEMWEB current reports: Market_Notice", credit: CREDIT };
}

// The binding or violated constraints of each interval, the largest marginal value first, with AEMO's own words for each where the
// daily build has them (scripts/display/constraints.py); a constraint new since then has none yet.
export async function limitsDoc(env, day) {
  const [files, w] = await Promise.all([remembered(`limits:${day}`, 60e3, () => Promise.all(Array.from({ length: 24 }, (_, h) => parsed(env, limitsKey(day, h))))),
    remembered("constraints:words", 600e3, () => parsed(env, "constraints/words.json"))]);
  if (!files.some(Boolean)) return null;
  const words = (w && w.constraints) || {}, index = new Map(), constraints = [], intervals = Array.from({ length: SLOTS }, () => null), r2 = (v) => (v == null ? null : Math.round(v * 100) / 100);
  let updated = null;
  for (const f of files) {
    if (!f) continue;
    if (!updated || f.updated_at > updated) updated = f.updated_at;
    for (const [i, rows] of Object.entries(f.slots)) intervals[i] = [...rows].sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]) || (a[0] < b[0] ? -1 : 1)).map(([id, mv, rhs, lhs, vio]) => {
      if (!index.has(id)) { index.set(id, constraints.length); constraints.push([id, ...(words[id] || [null, null, null])]); }
      return [index.get(id), r2(mv), r2(rhs), r2(lhs), r2(vio) || 0];
    });
  }
  return { date: day, time: TIME, interval_minutes: 5, first_interval_end: `${day}T00:05`, label: FIRST_FIGURES, constraints, intervals,
    units_are: "marginal values in $/MWh (one in the millions is the penalty AEMO's dispatch puts on breaking a limit, not a price anyone pays); limits, dispatched and violated in the constraint's units, usually MW", updated_at: updated,
    source: "AEMO NEMWEB current reports: DispatchIS (constraint solution); GENCONDATA (descriptions)", credit: CREDIT };
}

// The file a name stands for, or null if there is nothing for it.
export async function recentDoc(env, key) {
  const m = RECENT_FILE.exec(key);
  if (!m) return null;
  if (m[3] === "limits") return limitsDoc(env, m[4]);
  return m[3] ? noticesDoc(env, m[4]) : m[1] === "units" ? unitsDoc(env, m[2], m[4]) : frequencyDoc(env, m[2], m[4]);
}
