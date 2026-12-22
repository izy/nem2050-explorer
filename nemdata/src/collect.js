// The new collectors, running hidden beside the live panel's (src/live.js), which this never touches: more of what AEMO
// publishes every 5 minutes, kept as it is read so it can be compared with AEMO's final figures before anything uses it.
//
//   _collect/dispatch/<day>/<slot>.json  from the dispatch file: prices, demand, net imports, each interconnector's flow and
//                                        limits, and also the ten frequency-service prices and every binding or violated
//                                        constraint with its marginal value
//   _collect/scada/<day>/<slot>.json     every unit's output, read at the start of the interval (the panel keeps output by fuel,
//                                        every 10 minutes)
//   _collect/status.json                 what the last run did, how much each day holds, and the stop below
//   _collect/compare.json                each day against AEMO's final figures, by the morning's audit (scripts/display/collected.py)
//
//   _collect/day/, fcas/, units/, limits/  the same readings gathered into day and hour files (src/today.js)
//
// One small file per interval (slot 000 is the 5 minutes ending 00:05 NEM time) is the record; the day files are made from it. No
// page, download or tool reads them, and the data route refuses the names (they start with an underscore, src/index.js KEY).
//
// It runs on its own timer, a minute after the panel's, as its own Worker run (about 10 ms of processing, 30 on a first run,
// of the 50 allowed): an error or a time limit here can't reach the panel's. It starts only once the panel's run for these 5 minutes is over, so AEMO gets one request at a time, and
// it makes at most PER_RUN requests, and no more than TOTAL_PER_RUN with the panel's, never retried within the run:
//   1. the dispatch file the panel has just read, by the name the panel recorded (no listing needed);
//   2. the newest unit output file: by the name in the panel's last listing when that is new, else from a listing of its own;
//   3. with a request to spare, a missing interval from the last 24 hours (its name from a listing first);
//   4. with one still to spare, once a day from 5:30 am NEM time, one listing of each morning file's folder (MORNING): AEMO's
//      listing gives the time each file landed, so nothing is watched and the file itself isn't fetched.
// Any refusal (401, 403 or 429), its own or the panel's, stops it for good: every later run does nothing until a release
// raises RESUME_AFTER past the refusal. A timeout or server error ends that run only. It also does nothing while _collect/off.json is there, or
// while the panel is off or paused, or the daily job has recorded a refusal.

import { DISPATCH_DIR, REGIONS, SCADA_DIR, fileFor, linkKey, newest, slotOf, tables, unzipFirst } from "./live.js";
import { dayKey, fcasKey, gather } from "./today.js";

export const COLLECT_CRON = "3-59/5 * * * *";  // wrangler.jsonc "triggers"
export const PREFIX = "_collect/";
export const UA = "nem2050-explorer/collector (+https://nemdata.gencost2050.au)";
export const PER_RUN = 3, TOTAL_PER_RUN = 6, KEEP_DAYS = 31, FILL_WITHIN = 24 * 60, FILL_AFTER = 15;  // minutes
export const RESUME_AFTER = "2026-12-22T00:00:00Z";  // a refusal recorded before this no longer stops it
export const CATCH_UP = 24;  // intervals held but not yet in their day file that one run puts in
const REFUSED = new Set([401, 403, 429]), TIMEOUT_MS = 15000, SLOTS = 288;
export const SERVICES = ["RAISE1SEC", "RAISE6SEC", "RAISE60SEC", "RAISE5MIN", "RAISEREG", "LOWER1SEC", "LOWER6SEC", "LOWER60SEC", "LOWER5MIN", "LOWERREG"];
const FILES = { dispatch: [DISPATCH_DIR, "PUBLIC_DISPATCHIS"], scada: [SCADA_DIR, "PUBLIC_DISPATCHSCADA"] };

// The files the morning's update waits for, by the folder each lands in.
export const MORNING = { daily_report: "Daily_Reports", unit_targets: "Next_Day_Dispatch", final_bids: "Bidmove_Complete", energy_rebids: "Next_Day_Offer_Energy_SPARSE" };
const CURRENT = "https://nemweb.com.au/Reports/Current/", MORNING_FROM = 5 * 60 + 30, MORNING_TO = 12 * 60;  // minutes into the day, NEM time

const iso = (ms) => new Date(ms).toISOString().replace(/\.\d{3}Z$/, "Z");
const nemTime = (s) => String(s || "").replace(/^(\d{4})\/(\d{2})\/(\d{2}) (\d{2}):(\d{2}).*$/, "$1-$2-$3T$4:$5");
const num = (s) => (s === "" || s == null || Number.isNaN(Number(s)) ? null : Number(s));
const minutesOf = (iv) => Date.parse(`${iv}:00Z`) / 60000, intervalOf = (m) => new Date(m * 60000).toISOString().slice(0, 16);
const intervalIn = (name) => { const m = /_(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})_/.exec(name || ""); return m ? `${m[1]}-${m[2]}-${m[3]}T${m[4]}:${m[5]}` : null; };
export const keyFor = (kind, interval) => { const [day, i] = slotOf(interval); return `${PREFIX}${kind}/${day}/${String(i).padStart(3, "0")}.json`; };

// Everything kept from a dispatch file, as AEMO gives it (not rounded). Prices and constraints from AEMO's pricing run
// (INTERVENTION 0); net imports and flows from the physical run (1 during an intervention, else 0).
export function readAll(text) {
  const t = tables(text, ["DISPATCH,PRICE", "DISPATCH,REGIONSUM", "DISPATCH,INTERCONNECTORRES", "DISPATCH,CONSTRAINT"]);
  const out = { interval: null, regions: {}, links: {}, constraints: [] };
  const pricing = (rows) => rows.filter((r) => String(r.INTERVENTION) === "0");
  const physical = (rows) => rows.filter((r) => ["0", "1"].includes(String(r.INTERVENTION))).sort((a, b) => Number(a.INTERVENTION) - Number(b.INTERVENTION));
  for (const r of pricing(t["DISPATCH,PRICE"])) {
    const k = REGIONS[r.REGIONID];
    if (!k) continue;
    out.interval = nemTime(r.SETTLEMENTDATE);
    out.regions[k] = { price: num(r.RRP), services: SERVICES.map((s) => num(r[`${s}RRP`])) };
  }
  for (const r of physical(t["DISPATCH,REGIONSUM"])) {
    const o = out.regions[REGIONS[r.REGIONID]];
    if (o) { o.demand = num(r.TOTALDEMAND); o.net_imports = num(r.NETINTERCHANGE) == null ? null : -num(r.NETINTERCHANGE); }
  }
  for (const r of physical(t["DISPATCH,INTERCONNECTORRES"])) out.links[linkKey(r.INTERCONNECTORID)] = [num(r.MWFLOW), num(r.EXPORTLIMIT), num(r.IMPORTLIMIT)];
  for (const r of pricing(t["DISPATCH,CONSTRAINT"])) {
    const mv = num(r.MARGINALVALUE) || 0, vio = num(r.VIOLATIONDEGREE) || 0;
    if (mv || vio) out.constraints.push([r.CONSTRAINTID, mv, num(r.RHS), num(r.LHS), vio]);
  }
  return out;
}
export function readUnits(text) {
  const out = { interval: null, units: {} };
  for (const r of tables(text, ["DISPATCH,UNIT_SCADA"])["DISPATCH,UNIT_SCADA"]) { out.interval = nemTime(r.SETTLEMENTDATE); out.units[r.DUID] = num(r.SCADAVALUE); }
  return out;
}

// The newest zip in a NEMWEB folder listing: when it landed ("YYYY-MM-DDTHH:MM", NEM time), its name and its size.
export function newestLanded(listing) {
  let best = null;
  for (const m of String(listing).matchAll(/(\w+) (\d{1,2}), (\d{4})\s+(\d{1,2}):(\d{2}) ([AP])M\s+(\d+)\s+<A HREF="[^"]*\/([^"/]+\.zip)"/gi)) {
    const month = "JanFebMarAprMayJunJulAugSepOctNovDec".indexOf(m[1].slice(0, 3)) / 3 + 1;
    if (month < 1 || month % 1) continue;
    const two = (n) => String(n).padStart(2, "0"), hour = (Number(m[4]) % 12) + (m[6].toUpperCase() === "P" ? 12 : 0);
    const at = `${m[3]}-${two(month)}-${two(m[2])}T${two(hour)}:${m[5]}`;
    if (!best || at > best.at || (at === best.at && m[8] > best.file)) best = { at, file: m[8], bytes: Number(m[7]) };
  }
  return best;
}

// Whether the panel's run for these 5 minutes (two minutes after each 5-minute mark) has finished: it saves its status last.
export function panelDone(live, now) {
  const due = Math.floor((now - 120e3) / 300e3) * 300e3 + 120e3;
  return !!(live && live.checked_at && Date.parse(live.checked_at) >= due);
}

const fresh = () => ({ started_at: null, checked_at: null, note: null, stopped: null, last: {}, held: {}, gaps: { dispatch: [], scada: [] }, names: { dispatch: {}, scada: {} }, requests: [], morning: {} });

// One run. env.SITE is the public bucket; fetcher and pause are the tests' own.
export async function collect(env, now = Date.now(), fetcher = fetch, pause = (ms) => new Promise((r) => setTimeout(r, ms))) {
  const S = env.SITE;
  const read = async (k) => { const o = await S.get(k); return o ? JSON.parse(await o.text()) : null; };
  const write = (k, v) => S.put(k, JSON.stringify(v) + "\n", { httpMetadata: { contentType: "application/json; charset=utf-8" } });
  const whole = async (k) => { try { return await read(k); } catch { return null; } };   // a damaged day file counts as none, and is made again
  const st = Object.assign(fresh(), (await read(`${PREFIX}status.json`)) || {});
  st.checked_at = iso(now); st.started_at = st.started_at || iso(now); st.requests = []; st.note = null;
  // Every run ends here: what it read goes into the day files, with some of any backlog, and then its status is saved. A fault
  // in the day files is noted and the readings stay in their own files, to be put in by a later run.
  const got = [];
  let running = false;
  const done = async (note = null) => {
    st.note = note;
    if (running) {
      try { await gatherUp(S, st, got, whole, write, iso(now)); st.gather_error = null; }
      catch (e) { st.gather_error = String((e && e.message) || e); }
    }
    await write(`${PREFIX}status.json`, st);
    return st;
  };

  if (await S.head(`${PREFIX}off.json`)) return done("switched off");
  if (st.stopped && Date.parse(st.stopped.at) >= Date.parse(RESUME_AFTER)) return done("stopped after a refusal from AEMO");
  st.stopped = null;
  const build = await read("status.json");
  if (build && build.aemo_refusal) return done("waiting: the daily update recorded a refusal from AEMO");
  let live = await read("live/status.json");
  for (let i = 0; i < 3 && !panelDone(live, now); i += 1) { await pause(8000); live = await read("live/status.json"); }
  if (!panelDone(live, now)) return done("skipped: the live panel's run hadn't finished");
  if (live.last_refusal && Date.parse(live.last_refusal.at) >= Date.parse(RESUME_AFTER)) {
    st.stopped = { at: live.last_refusal.at, what: `the live panel's ${live.last_refusal.what}`, status: live.last_refusal.status };
    return done("stopped after a refusal from AEMO");
  }
  if (live.off || live.paused) return done("waiting: the live panel is off or paused");
  running = true;

  let left = Math.min(PER_RUN, TOTAL_PER_RUN - (live.requests || []).length);
  const ask = async (url, what) => {
    left -= 1;
    const t0 = Date.now();
    let res;
    try { res = await fetcher(url, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(TIMEOUT_MS) }); }
    catch (e) { st.requests.push({ what, ok: false, error: String((e && e.name) || e), ms: Date.now() - t0 }); return null; }
    const body = res.ok ? await res.arrayBuffer() : null;
    st.requests.push({ what, status: res.status, ms: Date.now() - t0, bytes: body ? body.byteLength : 0 });
    if (REFUSED.has(res.status)) st.stopped = { at: iso(now), what, status: res.status };
    return body;
  };
  // A file, kept under its interval. False ends the run.
  const take = async (kind, name) => {
    const body = await ask(FILES[kind][0] + name, `${kind} file`);
    if (!body) return false;
    const text = await unzipFirst(body), d = kind === "dispatch" ? readAll(text) : readUnits(text);
    if (d.interval) {
      const key = keyFor(kind, d.interval), day = key.split("/")[2];
      await write(key, { ...d, file: name, read_at: iso(now) });
      got.push({ kind, d });
      if (!st.last[kind] || d.interval > st.last[kind].interval) st.last[kind] = { file: name, interval: d.interval, at: iso(now) };  // a filled gap is never the newest
      const h = (st.held[day] = st.held[day] || { dispatch: 0, scada: 0 });
      h[kind] += 1;
    }
    const iv = intervalIn(name);
    st.gaps[kind] = st.gaps[kind].filter((x) => x !== iv && x !== d.interval);
    delete st.names[kind][iv];
    return true;
  };
  const list = async (kind) => {
    const body = await ask(FILES[kind][0], `${kind} listing`);
    if (!body) return null;
    const text = new TextDecoder().decode(body);
    st.names[kind] = Object.fromEntries(st.gaps[kind].map((iv) => [iv, fileFor(text, FILES[kind][1], iv)]).filter(([, n]) => n));
    return newest(text, FILES[kind][1]);
  };
  const isNew = (kind, name) => !!name && (!st.last[kind] || (st.last[kind].file !== name && intervalIn(name) > st.last[kind].interval));

  // Once an hour: what each day really holds, the last 24 hours' gaps, and the day KEEP_DAYS back removed.
  if (new Date(now).getUTCMinutes() < 5 || !st.counted_at || !st.backlog) await count(S, st, now, whole);

  if (left > 0 && isNew("dispatch", live.dispatch && live.dispatch.file) && !(await take("dispatch", live.dispatch.file))) return done("ended early: a request failed");
  if (left > 0 && isNew("scada", live.scada && live.scada.next)) {
    if (!(await take("scada", live.scada.next))) return done("ended early: a request failed");
  } else if (left > 1) {
    const n = await list("scada");
    if (!n) return done("ended early: a request failed");
    if (isNew("scada", n.name) && !(await take("scada", n.name))) return done("ended early: a request failed");
  }
  // A request to spare: a gap whose file is known, else the listing that names it (its file on a later run).
  for (const kind of ["dispatch", "scada"]) {
    while (left > 0 && st.gaps[kind].length) {
      const iv = st.gaps[kind].find((x) => st.names[kind][x]);
      if (iv) { if (!(await take(kind, st.names[kind][iv]))) return done("ended early: a request failed"); continue; }
      if (st.listed && st.listed[kind] === iso(now).slice(0, 13)) break;   // one listing an hour for gaps AEMO's folder lacks
      st.listed = { ...(st.listed || {}), [kind]: iso(now).slice(0, 13) };
      if (!(await list(kind))) return done("ended early: a request failed");
    }
  }
  // When the morning's files landed: one listing a run, each folder once it shows a file from today, tried again an hour later if not.
  const nem = new Date(now + 10 * 3600e3), today = nem.toISOString().slice(0, 10), minute = nem.getUTCHours() * 60 + nem.getUTCMinutes();
  if (left > 0 && minute >= MORNING_FROM && minute < MORNING_TO) {
    const seen = (st.morning[today] = st.morning[today] || {});
    const key = Object.keys(MORNING).find((k) => !seen[k] || (!seen[k].at && now - Date.parse(seen[k].looked) >= 3600e3));
    if (key) {
      seen[key] = { at: null, looked: iso(now) };   // before asking, so a folder that fails also waits an hour
      const body = await ask(`${CURRENT}${MORNING[key]}/`, `${key.replace("_", " ")} listing`);
      if (!body) return done("ended early: a request failed");
      const n = newestLanded(new TextDecoder().decode(body));
      if (n && n.at.slice(0, 10) === today) seen[key] = { ...n, looked: iso(now) };
    }
    for (const d of Object.keys(st.morning).sort().slice(0, -KEEP_DAYS)) delete st.morning[d];
  }
  return done();
}

// This run's readings, and up to CATCH_UP intervals held but not yet in their day file, into the day files (src/today.js).
async function gatherUp(S, st, got, read, write, stamp) {
  const items = [...got], late = [];
  for (const kind of ["dispatch", "scada"]) {
    const line = (st.backlog || {})[kind] || [], take = line.slice(0, CATCH_UP / 2);
    late.push(...(await Promise.all(take.map(async (iv) => ({ kind, d: await read(keyFor(kind, iv)) })))).filter((x) => x.d));
    if (st.backlog) st.backlog[kind] = line.slice(take.length);
  }
  items.push(...late);
  if (!items.length) return;
  const map = async () => ((await read("live/units.json")) || {}).units || {};
  st.gathered = { ...(st.gathered || {}), ...(await gather({ read, write, map, services: SERVICES, stamp }, items)) };
  for (const d of Object.keys(st.gathered).sort().slice(0, -KEEP_DAYS)) delete st.gathered[d];
}

async function count(S, st, now, read) {
  const day = (n) => new Date(now + 10 * 3600e3 - n * 864e5).toISOString().slice(0, 10);
  const nowM = Math.floor((now / 60000 + 600) / 5) * 5, startM = Math.ceil((Date.parse(st.started_at) / 60000 + 600) / 5) * 5;
  const have = { dispatch: new Set(), scada: new Set() };
  const held = {};
  st.backlog = { dispatch: [], scada: [] };
  for (const d of [day(1), day(0)]) {
    held[d] = {};
    for (const kind of ["dispatch", "scada"]) {
      const l = await S.list({ prefix: `${PREFIX}${kind}/${d}/`, limit: 1000 });
      l.objects.forEach((o) => have[kind].add(o.key));
      held[d][kind] = l.objects.length;
    }
    // Held, but not in the day's file yet.
    const doc = await read(dayKey(d));
    for (const kind of ["dispatch", "scada"]) {
      for (let i = 0; i < SLOTS; i += 1) {
        const iv = intervalOf(Date.parse(`${d}T00:05:00Z`) / 60000 + i * 5);
        if (have[kind].has(keyFor(kind, iv)) && !(doc && doc.held[kind][i] === "1")) st.backlog[kind].push(iv);
      }
    }
  }
  st.held = { ...st.held, ...held };
  for (const d of Object.keys(st.held).sort().slice(0, -KEEP_DAYS)) delete st.held[d];
  for (const kind of ["dispatch", "scada"]) {
    st.gaps[kind] = [];
    for (let m = nowM - FILL_AFTER; m > nowM - FILL_WITHIN && m >= startM; m -= 5) if (!have[kind].has(keyFor(kind, intervalOf(m)))) st.gaps[kind].push(intervalOf(m));
  }
  for (const kind of ["dispatch", "scada"]) {
    const old = await S.list({ prefix: `${PREFIX}${kind}/${day(KEEP_DAYS + 1)}/`, limit: SLOTS });
    if (old.objects.length) await S.delete(old.objects.map((o) => o.key));
  }
  for (const kind of ["units", "limits"]) {
    const old = await S.list({ prefix: `${PREFIX}${kind}/${day(KEEP_DAYS + 1)}/`, limit: 24 });
    if (old.objects.length) await S.delete(old.objects.map((o) => o.key));
  }
  await S.delete([dayKey(day(KEEP_DAYS + 1)), fcasKey(day(KEEP_DAYS + 1))]);
  st.counted_at = iso(now);
}

// What the outside check and the review need to see, without the figures (GET /health/collect).
export async function collectHealth(env) {
  const o = await env.SITE.get(`${PREFIX}status.json`);
  if (!o) return { running: false };
  const s = JSON.parse(await o.text()), c = await env.SITE.get(`${PREFIX}compare.json`);
  // The days compared with AEMO's final figures (scripts/display/collected.py): counts and gaps only.
  const compared = c ? JSON.parse(await c.text()).days : {};
  return { running: true, compared, started_at: s.started_at, checked_at: s.checked_at, note: s.note, stopped: s.stopped, newest: Object.fromEntries(Object.entries(s.last || {}).map(([k, v]) => [k, v.interval])),
    // Each day's morning files: when each landed, NEM time.
    morning: Object.fromEntries(Object.entries(s.morning || {}).map(([d, v]) => [d, Object.fromEntries(Object.entries(v).map(([k, x]) => [k, x.at ? x.at.slice(11) : null]))])),
    // Intervals in each day's gathered file, how many wait to go in, and any fault doing it.
    gathered: s.gathered || {}, backlog: Object.fromEntries(Object.entries(s.backlog || {}).map(([k, v]) => [k, v.length])), gather_error: s.gather_error || null,
    held: s.held, gaps: Object.fromEntries(Object.entries(s.gaps || {}).map(([k, v]) => [k, v.length])), requests: (s.requests || []).map((r) => ({ what: r.what, status: r.status, error: r.error, ms: r.ms, bytes: r.bytes })) };
}
