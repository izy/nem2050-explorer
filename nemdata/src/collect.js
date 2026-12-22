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
// One small file per interval (slot 000 is the 5 minutes ending 00:05 NEM time), so no run rewrites a day's figures. No
// page, download or tool reads them, and the data route refuses the names (they start with an underscore, src/index.js KEY).
//
// It runs on its own timer, a minute after the panel's, as its own Worker run (about 10 ms of processing, 30 on a first run,
// of the 50 allowed): an error or a time limit here can't reach the panel's. It starts only once the panel's run for these 5 minutes is over, so AEMO gets one request at a time, and
// it makes at most PER_RUN requests, and no more than TOTAL_PER_RUN with the panel's, never retried within the run:
//   1. the dispatch file the panel has just read, by the name the panel recorded (no listing needed);
//   2. the newest unit output file: by the name in the panel's last listing when that is new, else from a listing of its own;
//   3. with a request to spare, a missing interval from the last 24 hours (its name from a listing first).
// Any refusal (401, 403 or 429), its own or the panel's, stops it for good: every later run does nothing until a release
// raises RESUME_AFTER past the refusal. A timeout or server error ends that run only. It also does nothing while _collect/off.json is there, or
// while the panel is off or paused, or the daily job has recorded a refusal.

import { DISPATCH_DIR, REGIONS, SCADA_DIR, fileFor, linkKey, newest, slotOf, tables, unzipFirst } from "./live.js";

export const COLLECT_CRON = "3-59/5 * * * *";  // wrangler.jsonc "triggers"
export const PREFIX = "_collect/";
export const UA = "nem2050-explorer/collector (+https://nemdata.gencost2050.au)";
export const PER_RUN = 3, TOTAL_PER_RUN = 6, KEEP_DAYS = 31, FILL_WITHIN = 24 * 60, FILL_AFTER = 15;  // minutes
export const RESUME_AFTER = "2026-12-22T00:00:00Z";  // a refusal recorded before this no longer stops it
const REFUSED = new Set([401, 403, 429]), TIMEOUT_MS = 15000, SLOTS = 288;
export const SERVICES = ["RAISE1SEC", "RAISE6SEC", "RAISE60SEC", "RAISE5MIN", "RAISEREG", "LOWER1SEC", "LOWER6SEC", "LOWER60SEC", "LOWER5MIN", "LOWERREG"];
const FILES = { dispatch: [DISPATCH_DIR, "PUBLIC_DISPATCHIS"], scada: [SCADA_DIR, "PUBLIC_DISPATCHSCADA"] };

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

// Whether the panel's run for these 5 minutes (two minutes after each 5-minute mark) has finished: it saves its status last.
export function panelDone(live, now) {
  const due = Math.floor((now - 120e3) / 300e3) * 300e3 + 120e3;
  return !!(live && live.checked_at && Date.parse(live.checked_at) >= due);
}

const fresh = () => ({ started_at: null, checked_at: null, note: null, stopped: null, last: {}, held: {}, gaps: { dispatch: [], scada: [] }, names: { dispatch: {}, scada: {} }, requests: [] });

// One run. env.SITE is the public bucket; fetcher and pause are the tests' own.
export async function collect(env, now = Date.now(), fetcher = fetch, pause = (ms) => new Promise((r) => setTimeout(r, ms))) {
  const S = env.SITE;
  const read = async (k) => { const o = await S.get(k); return o ? JSON.parse(await o.text()) : null; };
  const write = (k, v) => S.put(k, JSON.stringify(v) + "\n", { httpMetadata: { contentType: "application/json; charset=utf-8" } });
  const st = Object.assign(fresh(), (await read(`${PREFIX}status.json`)) || {});
  st.checked_at = iso(now); st.started_at = st.started_at || iso(now); st.requests = []; st.note = null;
  const done = async (note = null) => { st.note = note; await write(`${PREFIX}status.json`, st); return st; };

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
  if (new Date(now).getUTCMinutes() < 5 || !st.counted_at) await count(S, st, now);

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
  return done();
}

async function count(S, st, now) {
  const day = (n) => new Date(now + 10 * 3600e3 - n * 864e5).toISOString().slice(0, 10);
  const nowM = Math.floor((now / 60000 + 600) / 5) * 5, startM = Math.ceil((Date.parse(st.started_at) / 60000 + 600) / 5) * 5;
  const have = { dispatch: new Set(), scada: new Set() };
  const held = {};
  for (const d of [day(1), day(0)]) {
    held[d] = {};
    for (const kind of ["dispatch", "scada"]) {
      const l = await S.list({ prefix: `${PREFIX}${kind}/${d}/`, limit: 1000 });
      l.objects.forEach((o) => have[kind].add(o.key));
      held[d][kind] = l.objects.length;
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
    held: s.held, gaps: Object.fromEntries(Object.entries(s.gaps || {}).map(([k, v]) => [k, v.length])), requests: (s.requests || []).map((r) => ({ what: r.what, status: r.status, error: r.error, ms: r.ms, bytes: r.bytes })) };
}
