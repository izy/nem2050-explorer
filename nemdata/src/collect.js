// The new collectors, running hidden beside the live panel's (src/live.js), which this never touches: more of what AEMO
// publishes every 5 minutes, kept as it is read so it can be compared with AEMO's final figures before anything uses it.
//
//   _collect/dispatch/<day>/<slot>.json  from the dispatch file: prices, demand, net imports, each interconnector's flow and
//                                        limits, and also the ten frequency-service prices and every binding or violated
//                                        constraint with its marginal value
//   _collect/scada/<day>/<slot>.json     every unit's output, read at the start of the interval (the panel keeps output by fuel,
//                                        every 10 minutes)
//   _collect/rooftop/<day>.json          AEMO's two rooftop solar estimates for each half hour, each region (src/today.js)
//   _collect/notices/<day>.json          AEMO's market notices, as issued, by the day they were created
//   _collect/forecast/                   AEMO's price forecast, each half hour's run, and its newest rooftop solar forecast (src/forecast.js)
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
//   1. the dispatch file the panel has just read: the panel's own copy (src/live.js HANDOVER), so no request; else by the name
//      the panel recorded (no listing needed);
//   2. the newest unit output file: by the names in the panel's listing of a minute ago (NAMES), else from a listing of its own;
//   3. with a request to spare, a missing interval from the last 24 hours (its name from a listing first), one passed over because
//      AEMO listed it late among them;
//   4. rooftop solar: from two minutes after each half hour, one listing of the folder, then the measurement-based estimate for
//      each half hour not held yet (it is for the half hour before), and the satellite one only where the first has a blank;
//   5. AEMO's price forecast: once a half hour, from four minutes into it, a listing of the folder, then the new run's file;
//   6. market notices: a listing every NOTICES_EVERY minutes, then each new notice, oldest first;
//   7. with one still to spare, once a day from 5:12 am NEM time, one listing of each morning file's folder (MORNING): AEMO's
//      listing gives the time each file landed, so nothing is watched; of those files only the day's rebids are fetched, once,
//      and kept as they came for a build to read (_collect/rebids/);
//   8. then rooftop solar for earlier days (ROOF_DAYS_FROM): AEMO's weekly bundles, then half-hour files still in its folder;
//   9. last of all, with a request nothing above wanted, AEMO's rooftop solar forecast: once a half hour, a listing, then the file. Once
//      the one held is more than ROOF_FORECAST_OLD minutes old, it goes before rooftop solar for that run.
// Any refusal (401, 403 or 429), its own or the panel's, ends the run and holds it off: for FIRST_WAIT minutes, then twice that. The
// REFUSALS_A_DAY-th in 24 hours stops it for good: every later run does nothing until a release raises RESUME_AFTER past it. A file
// refused twice is left out, so one bad file can't stop the rest. A timeout or server error ends that run only. It also does nothing
// while _collect/off.json is there, or while the panel is off or paused, or the daily job has recorded a refusal.

import { FORECAST_DIR, FORECAST_FILES, LATEST, ROOF_FORECAST_DIR, ROOF_LATEST, newestRoof, readForecast, readRoofForecast, runKey, unzipUpTo } from "./forecast.js";
import { DISPATCH_DIR, HANDOVER, NAMES, REGIONS, SCADA_DIR, linkKey, listingEnd, namesIn, newest, slotOf, tables, unzipFirst } from "./live.js";
import { blankRoof, dayKey, fcasKey, gather, noticesKey, putRoof, roofKey } from "./today.js";

export const COLLECT_CRON = "3-59/5 * * * *";  // wrangler.jsonc "triggers"
export const PREFIX = "_collect/";
export const UA = "nem2050-explorer/collector (+https://nemdata.gencost2050.au)";
export const PER_RUN = 3, TOTAL_PER_RUN = 6, KEEP_DAYS = 31, FILL_WITHIN = 24 * 60, FILL_AFTER = 15, FRESH = 45;  // minutes
export const RESUME_AFTER = "2026-12-23T06:00:00Z";  // a refusal recorded before this no longer counts
export const FIRST_WAIT = 30, REFUSALS_A_DAY = 3;  // minutes after a day's first refusal; the refusals in 24 hours that stop it for good
export const LATE = 50, ROOF_LATE = 360, FORECAST_LATE = 180;  // minutes: readings older than this, or rooftop solar, or the forecasts, set off an alert (collectAlerts)
export const FORECAST_FROM = 4, FORECAST_LOOKS = 4;   // minutes into a half hour before its forecast is looked for; listings a half hour while it isn't out
export const ROOF_FORECAST_LOOKS = 2, ROOF_FORECAST_OLD = 90, ROOF_FORECAST_TRIES = 4;   // listings a half hour while it isn't out; minutes; requests that brought nothing, after which it stays last
export const ROOF_FORECAST_BACK = 12;   // hours: the most before now that it is kept from
export const CATCH_UP = 24;  // intervals held but not yet in their day file that one run puts in
const REFUSED = new Set([401, 403, 429]), TIMEOUT_MS = 15000, SLOTS = 288;
export const SERVICES = ["RAISE1SEC", "RAISE6SEC", "RAISE60SEC", "RAISE5MIN", "RAISEREG", "LOWER1SEC", "LOWER6SEC", "LOWER60SEC", "LOWER5MIN", "LOWERREG"];
const FILES = { dispatch: [DISPATCH_DIR, "PUBLIC_DISPATCHIS"], scada: [SCADA_DIR, "PUBLIC_DISPATCHSCADA"] };

// The files the morning's update waits for, by the folder each lands in.
// The day's rebids first, since that file is fetched: AEMO's lands about 5:10 am.
export const MORNING = { energy_rebids: "Next_Day_Offer_Energy_SPARSE", daily_report: "Daily_Reports", unit_targets: "Next_Day_Dispatch", final_bids: "Bidmove_Complete" };
export const ROOFTOP_DIR = "https://nemweb.com.au/Reports/Current/ROOFTOP_PV/ACTUAL/", NOTICES_DIR = "https://nemweb.com.au/Reports/Current/Market_Notice/";
export const NOTICES_EVERY = 10, NOTICES_LATEST = 15, NOTICES_FIRST = 12, ROOF_BACK = 24, ROOF_LOOKS = 3;   // minutes; half hours (twelve hours) looked back for a missed estimate
export const ROOF_FROM = "2026-12-23T00:30";   // the first half hour of the first whole day kept
// Before that, back to the first day AEMO's monthly archive doesn't have: from AEMO's weekly bundles, and until a week's is out,
// from the half-hour files still in its folder.
export const BIG = 200e3;   // bytes of listings read in a run after which the extra steps start no more of them
export const ROOF_DAYS_FROM = "2026-12-01", ROOF_WEEKS_DIR = "https://nemweb.com.au/Reports/Archive/ROOFTOP_PV/ACTUAL/", WEEKS_EVERY = 12, EARLIER_AT_ONCE = 14, WEEK_PART = 12, TRIES = 3;   // hours; half hours queued from a listing; files of a bundle read in one run; tries at a file or a part of a bundle
// The day's rebids: the largest file taken, in bytes, and the longest it may take, in milliseconds.
export const REBIDS_MOST = 45e6, REBIDS_MS = 90e3;
export const rebidsKey = (d) => `_collect/rebids/${d}.zip`;   // by the morning it came out
const CURRENT = "https://nemweb.com.au/Reports/Current/", MORNING_FROM = 5 * 60 + 12, MORNING_TO = 12 * 60;  // minutes into the day, NEM time

const iso = (ms) => new Date(ms).toISOString().replace(/\.\d{3}Z$/, "Z");
const nemTime = (s) => String(s || "").replace(/^(\d{4})\/(\d{2})\/(\d{2}) (\d{2}):(\d{2}).*$/, "$1-$2-$3T$4:$5");
const num = (s) => (s === "" || s == null || Number.isNaN(Number(s)) ? null : Number(s));
const minutesOf = (iv) => Date.parse(`${iv}:00Z`) / 60000, intervalOf = (m) => new Date(m * 60000).toISOString().slice(0, 16);
const intervalIn = (name) => { const m = /_(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})_/.exec(name || ""); return m ? `${m[1]}-${m[2]}-${m[3]}T${m[4]}:${m[5]}` : null; };
export const keyFor = (kind, interval) => { const [day, i] = slotOf(interval); return `${PREFIX}${kind}/${day}/${String(i).padStart(3, "0")}.json`; };

// Everything kept from a dispatch file, as AEMO gives it (not rounded). Prices and constraints from AEMO's pricing run
// (INTERVENTION 0); net imports and flows from the physical run (1 during an intervention, else 0).
export function readAll(text) {
  const t = tables(text, ["DISPATCH,PRICE", "DISPATCH,REGIONSUM", "DISPATCH,INTERCONNECTORRES", "DISPATCH,CONSTRAINT"],
    { "DISPATCH,CONSTRAINT": (f, at) => num(f[at.MARGINALVALUE]) || num(f[at.VIOLATIONDEGREE]) });   // about 900 a file, 15 of them binding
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

// A rooftop solar file: { interval: the half hour's end, type: "measurement" | "satellite", regions: {nsw: MW, ...} }.
export function readRoof(text) {
  const out = { interval: null, type: null, regions: {} };
  for (const r of tables(text, ["ROOFTOP,ACTUAL"])["ROOFTOP,ACTUAL"]) {
    const k = REGIONS[r.REGIONID];
    if (!k) continue;
    out.interval = nemTime(r.INTERVAL_DATETIME); out.type = String(r.TYPE || "").toLowerCase(); out.regions[k] = num(r.POWER);
  }
  return out;
}
// The rooftop files a listing names, by type and the half hour each is for: a file's name carries the half hour it came out at,
// 30 minutes after the end of the one inside.
export function roofNames(listing) {
  const out = { measurement: {}, satellite: {} };
  for (const m of String(listing).matchAll(/PUBLIC_ROOFTOP_PV_ACTUAL_(MEASUREMENT|SATELLITE)_(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})\d{2}_\d+\.zip/gi)) {
    const iv = intervalOf(minutesOf(`${m[2]}-${m[3]}-${m[4]}T${m[5]}:${m[6]}`) - 30), t = out[m[1].toLowerCase()];
    if (!t[iv] || m[0] > t[iv]) t[iv] = m[0];
  }
  return out;
}
const WEEK_FILE = "_collect/rooftop-week.zip";
// The weekly bundles a listing names, oldest first: [the first day in the name, file name]. One holds the half-hour files whose names
// fall in its seven days, so the half hours ending from 30 minutes before the first day begins.
export function roofWeeks(listing) {
  const seen = new Map();
  for (const m of String(listing).matchAll(/PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_(\d{4})(\d{2})(\d{2})(?:_\d+)?\.zip/gi)) seen.set(`${m[1]}-${m[2]}-${m[3]}`, m[0]);
  return [...seen].sort();
}
// `count` files of a zip from the `from`th, as bytes: { files, more }, more being whether there are others after them.
export async function unzipSome(buffer, from, count) {
  const b = new Uint8Array(buffer), dv = new DataView(b.buffer, b.byteOffset, b.byteLength), out = [];
  let end = b.length - 22;
  while (end >= 0 && dv.getUint32(end, true) !== 0x06054b50) end -= 1;
  if (end < 0) throw new Error("not a zip file");
  const all = dv.getUint16(end + 10, true);
  for (let n = 0, at = dv.getUint32(end + 16, true); n < Math.min(all, from + count); n += 1, at += 46 + dv.getUint16(at + 28, true) + dv.getUint16(at + 30, true) + dv.getUint16(at + 32, true)) {
    if (dv.getUint32(at, true) !== 0x02014b50) throw new Error("zip: no central directory");
    if (n < from) continue;
    const method = dv.getUint16(at + 10, true), size = dv.getUint32(at + 20, true), local = dv.getUint32(at + 42, true);
    const start = local + 30 + dv.getUint16(local + 26, true) + dv.getUint16(local + 28, true), data = b.slice(start, start + size);
    if (method !== 0 && method !== 8) throw new Error(`zip: compression method ${method}`);
    out.push(method === 0 ? data : new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer()));
  }
  return { files: out, more: from + count < all };
}
// A market notice, as AEMO writes it: its number, when it was made (NEM time), its type, its reference line and its words.
export function readNotice(text) {
  const t = String(text).replace(/\r/g, ""), f = (n) => { const m = new RegExp(`^${n}\\s*:[ \\t]*(.*)$`, "m").exec(t); return m ? m[1].trim() : null; };
  const c = /^(\d{2})\/(\d{2})\/(\d{4})\s+(\d{2}):(\d{2}):(\d{2})/.exec(f("Creation Date") || "");
  const words = /\nReason :\n([\s\S]*?)\n-{20,}\nEND OF REPORT/.exec(t);
  return { id: num(f("Notice ID")), created: c ? `${c[3]}-${c[2]}-${c[1]}T${c[4]}:${c[5]}:${c[6]}` : null, type: f("Notice Type ID"), type_words: f("Notice Type Description"),
    reference: f("External Reference"), text: words ? words[1].trim() : null };
}
// The notices a listing names, newest last: [number, file name].
export function noticeNames(listing, last = 0) {
  const all = String(listing), read = (t) => { const seen = new Map(); for (const m of t.matchAll(/NEMITWEB1_MKTNOTICE_\d{8}\.R(\d+)/g)) seen.set(Number(m[1]), m[0]); return seen; };
  let seen = read(listingEnd(all, "NEMITWEB1_MKTNOTICE_\\d{8}\\.R\\d+", 20000));   // about the last 100
  if (all.length > 20000 && !(Math.min(...seen.keys()) <= last)) seen = read(all);
  return [...seen].sort((a, b) => a[0] - b[0]);
}

// The newest zip in a NEMWEB folder listing: when it landed ("YYYY-MM-DDTHH:MM", NEM time), its name and its size.
export function newestLanded(listing) {
  let best = null;
  for (const m of listingEnd(listing, '[^"/]+\\.zip', 12000).matchAll(/(\w+) (\d{1,2}), (\d{4})\s+(\d{1,2}):(\d{2}) ([AP])M\s+(\d+)\s+<A HREF="[^"]*\/([^"/]+\.zip)"/gi)) {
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

// The refusals of the last 24 hours, oldest first; when it may ask again (30 minutes after the first, 60 after the second); and the one
// that stops it for good.
export function heldOff(refusals, now) {
  const recent = refusals.filter((r) => Date.parse(r.at) >= Date.parse(RESUME_AFTER) && now - Date.parse(r.at) < 864e5).sort((a, b) => Date.parse(a.at) - Date.parse(b.at));
  const last = recent[recent.length - 1], stop = recent.length >= REFUSALS_A_DAY;
  return { recent, stopped: stop ? last : null, until: last && !stop ? iso(Date.parse(last.at) + FIRST_WAIT * 2 ** (recent.length - 1) * 60e3) : null };
}

const fresh = () => ({ started_at: null, checked_at: null, note: null, stopped: null, refusals: [], wait_until: null, last: {}, held: {}, gaps: { dispatch: [], scada: [] }, names: { dispatch: {}, scada: {} }, requests: [], morning: {} });

// One run. env.SITE is the public bucket; fetcher and pause are the tests' own.
export async function collect(env, now = Date.now(), fetcher = fetch, pause = (ms) => new Promise((r) => setTimeout(r, ms))) {
  const S = env.SITE;
  const read = async (k) => { const o = await S.get(k); return o ? JSON.parse(await o.text()) : null; };
  const write = (k, v) => S.put(k, JSON.stringify(v) + "\n", { httpMetadata: { contentType: "application/json; charset=utf-8" } });
  const whole = async (k) => { try { return await read(k); } catch { return null; } };   // a damaged day file counts as none, and is made again
  const st = Object.assign(fresh(), (await read(`${PREFIX}status.json`)) || {});
  st.checked_at = iso(now); st.started_at = st.started_at || iso(now); st.requests = []; st.note = null;
  // What a run read goes into the day files, with some of any backlog, and its status is saved: once the 5-minute readings are in,
  // before anything else is tried, and again at the end. A fault in the day files is noted and the readings stay in their own files,
  // to be put in by a later run.
  const got = [];
  let running = false, gathered = false;
  const save = async () => {
    if (running && !gathered) {
      gathered = true;
      try { await gatherUp(S, st, got, whole, write, iso(now)); st.gather_error = null; }
      catch (e) { st.gather_error = String((e && e.message) || e); }
    }
    await write(`${PREFIX}status.json`, st);
  };
  const done = async (note = null) => { st.note = note; await save(); return st; };
  // The rest (rooftop solar, notices, the morning's files, earlier days) can fail without losing the run: what went wrong is noted.
  const extra = async (step, run) => {
    try { return await run(); } catch (e) { st.extra_error = { step, error: String((e && e.message) || e).slice(0, 200), at: iso(now) }; return true; }
  };
  // What a file holds, or null if it can't be read (damaged, or not what its name says).
  const readable = async (read_) => { try { return await read_(); } catch (e) { st.unreadable = { error: String((e && e.message) || e).slice(0, 200), at: iso(now) }; return null; } };

  if (await S.head(`${PREFIX}off.json`)) return done("switched off");
  if (st.stopped && Date.parse(st.stopped.at) >= Date.parse(RESUME_AFTER)) return done("stopped after a refusal from AEMO");
  st.stopped = null;
  const build = await read("status.json");
  if (build && build.aemo_refusal) return done("waiting: the daily update recorded a refusal from AEMO");
  let live = await read("live/status.json");
  for (let i = 0; i < 3 && !panelDone(live, now); i += 1) { await pause(8000); live = await read("live/status.json"); }
  if (!panelDone(live, now)) return done("skipped: the live panel's run hadn't finished");
  const theirs = live.last_refusal;
  if (theirs && !st.refusals.some((r) => r.at === theirs.at)) st.refusals.push({ at: theirs.at, what: `the live panel's ${theirs.what}`, status: theirs.status });
  const hold = () => { const h = heldOff(st.refusals, now); st.refusals = h.recent; st.stopped = h.stopped; st.wait_until = h.until && now < Date.parse(h.until) ? h.until : null; };
  hold();
  if (st.stopped) return done("stopped after a refusal from AEMO");
  if (st.wait_until) return done("waiting after a refusal from AEMO");
  if (live.off || live.paused) return done("waiting: the live panel is off or paused");
  running = true;

  let left = Math.min(PER_RUN, TOTAL_PER_RUN - (live.requests || []).length);
  // Reading a long listing (AEMO's run to 340 KB) or a part of a weekly bundle is most of a run's processing time, which the Worker
  // limits: once a run has read BIG bytes of them, the extra steps leave theirs for the next run.
  let listings = 0;
  const room = () => listings < BIG;
  const spoilt = (name, n) => { st.bad = Object.fromEntries([...Object.entries(st.bad || {}), [name, ((st.bad || {})[name] || 0) + n]].slice(-20)); };
  const ask = async (url, what, within = TIMEOUT_MS) => {
    left -= 1;
    const t0 = Date.now();
    let res;
    try { res = await fetcher(url, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(within) }); }
    catch (e) { st.requests.push({ what, ok: false, error: String((e && e.name) || e), ms: Date.now() - t0 }); return null; }
    const body = res.ok ? await res.arrayBuffer() : null;
    st.requests.push({ what, status: res.status, ms: Date.now() - t0, bytes: body ? body.byteLength : 0 });
    if (body && url.endsWith("/")) listings += body.byteLength;
    if (REFUSED.has(res.status)) {
      st.refusals.push({ at: iso(now), what, status: res.status }); hold();
      if (!url.endsWith("/")) spoilt(url.split("/").pop(), TRIES - 1);   // one more try for that file, then it is left out
    }
    return body;
  };
  const givenUp = (name) => (st.bad || {})[name] >= TRIES;   // a file that couldn't be read, TRIES times
  // The panel's own copy of a file, if that is the file wanted.
  const handed = async (kind, name) => {
    for (const k of [kind, "fill"]) {
      try { const o = await S.get(HANDOVER[k]); if (o && o.customMetadata && o.customMetadata.name === name) return await o.arrayBuffer(); } catch { /* asked for instead */ }
    }
    return null;
  };
  // AEMO sometimes lists a file late: the run after finds a newer one, and the one between would be passed over. Every interval
  // between the last held and a newer one goes into the gaps there and then, newest first, to be filled with the next request to spare.
  const passed = (kind, iv) => {
    if (!iv || !st.last[kind]) return;
    const from = Math.max(minutesOf(st.last[kind].interval), minutesOf(iv) - FILL_WITHIN);
    for (let m = from + 5; m < minutesOf(iv); m += 5) if (!st.gaps[kind].includes(intervalOf(m))) st.gaps[kind].unshift(intervalOf(m));
  };
  // A file, kept under its interval. False ends the run.
  const take = async (kind, name) => {
    const body = (await handed(kind, name)) || (left > 0 ? await ask(FILES[kind][0] + name, `${kind} file`) : null);
    if (!body) return false;
    const d = (await readable(async () => { const text = await unzipFirst(body); return kind === "dispatch" ? readAll(text) : readUnits(text); })) || { interval: null };
    if (!d.interval) spoilt(name, 1);   // tried TRIES times in all
    if (d.interval) {
      const key = keyFor(kind, d.interval), day = key.split("/")[2];
      await write(key, { ...d, file: name, read_at: iso(now) });
      got.push({ kind, d });
      passed(kind, d.interval);
      if (!st.last[kind] || d.interval > st.last[kind].interval) st.last[kind] = { file: name, interval: d.interval, at: iso(now) };  // a filled gap is never the newest
      const h = (st.held[day] = st.held[day] || { dispatch: 0, scada: 0 });
      h[kind] += 1;
    }
    const iv = intervalIn(name);
    if (d.interval || givenUp(name)) st.gaps[kind] = st.gaps[kind].filter((x) => x !== iv && x !== d.interval);
    delete st.names[kind][iv];
    return true;
  };
  // What a folder holds, by interval: from the panel's listing of a minute ago, or one of this run's own. Every interval passed over
  // is noted before the gaps' names are read. The newest file's name comes back.
  const listedNow = new Set();
  const noted = (kind, names) => {
    const top = Object.keys(names).sort().pop();
    listedNow.add(kind);
    passed(kind, top);
    st.names[kind] = Object.fromEntries(st.gaps[kind].map((iv) => [iv, names[iv]]).filter(([, n]) => n));
    return top ? { name: names[top] } : null;
  };
  const told = async (kind) => { const o = await whole(NAMES[kind]); return o && o.at === live.checked_at && o.names ? noted(kind, o.names) : null; };
  const list = async (kind) => {
    const body = await ask(FILES[kind][0], `${kind} listing`);
    if (!body) return null;
    return noted(kind, namesIn(new TextDecoder().decode(body), FILES[kind][1], now)) || {};
  };
  const isNew = (kind, name) => !!name && !givenUp(name) && (!st.last[kind] || (st.last[kind].file !== name && intervalIn(name) > st.last[kind].interval));

  // Rooftop solar: the last ROOF_BACK half hours not held yet, newest first. Each comes out just after the half hour that follows
  // it, so it is looked for from two minutes after that. One listing names the files (up to ROOF_LOOKS a half hour, while the
  // newest isn't out); then the measurement-based estimate, and the satellite one where that has a blank.
  async function rooftop() {
    if (left <= 0) return true;
    const r = (st.roof = { newest: null, mark: null, looks: 0, files: { measurement: {}, satellite: {} }, half: [], skip: [], ...(st.roof || {}) });
    const mark = Math.floor((now / 60000 + 600 - 2) / 30) * 30, due = Array.from({ length: ROOF_BACK }, (_, k) => intervalOf(mark - 30 * (k + 1)));
    if (r.mark !== intervalOf(mark)) { r.mark = intervalOf(mark); r.looks = 0; }
    const docs = {}, regions = Object.values(REGIONS);
    const docOf = async (iv) => { const d = slotOf(iv)[0]; return (docs[d] = docs[d] || (await whole(roofKey(d))) || blankRoof(d)); };
    const missing = [];
    for (const iv of due) {
      if (iv < (r.since || ROOF_FROM) || r.skip.includes(iv)) continue;
      const doc = await docOf(iv), i = Math.floor(slotOf(iv)[1] / 6);
      if (regions.some((x) => doc.measurement[x][i] == null && doc.satellite[x][i] == null)) missing.push(iv);
    }
    if (!missing.length) return true;
    if (room() && missing.some((iv) => !r.files.measurement[iv]) && r.looks < ROOF_LOOKS) {
      const body = await ask(ROOFTOP_DIR, "rooftop listing");
      if (!body) return false;
      const n = roofNames(new TextDecoder().decode(body)), keep = (o) => Object.fromEntries(due.filter((x) => o[x]).map((x) => [x, o[x]]));
      r.files = { measurement: keep(n.measurement), satellite: keep(n.satellite) }; r.looks += 1;
      await queueEarlier(n);
    }
    for (const iv of missing) {
      for (const type of r.half.includes(iv) ? ["satellite"] : ["measurement", "satellite"]) {
        const name = r.files[type][iv];
        if (!name || givenUp(name)) break;
        if (left <= 0) return true;
        const body = await ask(ROOFTOP_DIR + name, `rooftop ${type}`);
        if (!body) return false;
        const d = (await readable(async () => readRoof(await unzipFirst(body)))) || { regions: {} }, right = d.interval === iv && d.type === type;
        if (right) {
          const doc = await docOf(iv);
          putRoof(doc, Math.floor(slotOf(iv)[1] / 6), d); doc.updated_at = iso(now);
          await write(roofKey(doc.date), doc);
          if (!r.newest || iv > r.newest) r.newest = iv;
        }
        if (type === "measurement" && !(right && regions.every((x) => d.regions[x] != null))) { r.half = [...r.half, iv].slice(-ROOF_BACK); continue; }
        if (type === "satellite" && !(right && regions.every((x) => d.regions[x] != null))) r.skip = [...r.skip, iv].slice(-ROOF_BACK);   // neither has it all
        break;
      }
    }
    return true;
  }
  // AEMO's price forecast: run every half hour, out two to six minutes after it, and named for the first half hour it covers.
  async function forecast() {
    if (left <= 0 || !room()) return true;
    const f = (st.forecast = { made_at: null, first: null, file: null, due: null, looks: 0, next: null, ...(st.forecast || {}) });
    const due = intervalOf(Math.floor((now / 60000 + 600 - FORECAST_FROM) / 30) * 30 + 30);
    if (f.due !== due) { f.due = due; f.looks = 0; }
    if (f.first && f.first >= due) return true;
    if (!f.next || givenUp(f.next)) {
      if (f.looks >= FORECAST_LOOKS) return true;
      const body = await ask(FORECAST_DIR, "forecast listing");
      if (!body) return false;
      f.looks += 1;
      const n = newest(new TextDecoder().decode(body), FORECAST_FILES);
      f.next = n && !givenUp(n.name) && (!f.first || intervalIn(n.name) > f.first) ? n.name : null;
    }
    if (!f.next || left <= 0) return true;
    const name = f.next, body = await ask(FORECAST_DIR + name, "forecast");
    if (!body) return false;
    listings += BIG;   // the largest file read here: nothing else long in this run
    const d = await readable(async () => readForecast(await unzipUpTo(body)));
    if (!d || !d.made_at || !d.ends.length) { spoilt(name, 1); if (givenUp(name)) f.next = null; return true; }
    const doc = { ...d, file: name, updated_at: iso(now) };
    await write(runKey(d.made_at), doc);
    await write(LATEST, doc);
    Object.assign(f, { made_at: d.made_at, first: intervalIn(name), file: name, next: null });
    return true;
  }
  // Rooftop solar for the days before ROOF_FROM. What a half-hour listing (asked for anyway) still names is queued, newest first; the
  // weekly bundles are looked for every WEEKS_EVERY hours while a half hour is missing. All with requests nothing else wants.
  async function queueEarlier(names) {
    const e = (st.earlier = { waiting: null, queue: [], weeks: [], bundles: [], looked: null, skip: [], ...(st.earlier || {}) });
    if (e.waiting === 0) return;
    const last = minutesOf(e.until || ROOF_FROM) - 30, missing = [], docs = {};
    for (let m = last; m >= minutesOf(`${e.from || ROOF_DAYS_FROM}T00:30`); m -= 30) {
      const iv = intervalOf(m), [d, i] = slotOf(iv);
      if (!(d in docs)) docs[d] = (await whole(roofKey(d))) || blankRoof(d);
      if (!e.skip.includes(iv) && Object.values(REGIONS).some((x) => docs[d].measurement[x][Math.floor(i / 6)] == null && docs[d].satellite[x][Math.floor(i / 6)] == null)) missing.push(iv);
    }
    e.waiting = missing.length; e.first = missing[missing.length - 1] || null;
    e.queue = missing.filter((iv) => names.measurement[iv]).slice(0, EARLIER_AT_ONCE).map((iv) => [iv, names.measurement[iv], names.satellite[iv] || null]);
  }
  async function earlier() {
    const e = st.earlier;
    if (!e || !e.waiting) return true;
    const keep = async (list) => {   // estimates into their day files, each read and written once
      const docs = {};
      for (const d of list) { const [day, i] = slotOf(d.interval); docs[day] = docs[day] || (await whole(roofKey(day))) || blankRoof(day); putRoof(docs[day], Math.floor(i / 6), d); docs[day].updated_at = iso(now); }
      for (const x of Object.values(docs)) await write(roofKey(x.date), x);
    };
    if (left > 0 && room() && !e.bundles.length && (!e.looked || now - Date.parse(e.looked) >= WEEKS_EVERY * 3600e3)) {
      const body = await ask(ROOF_WEEKS_DIR, "rooftop weeks listing");
      if (!body) return false;
      e.looked = iso(now);
      const from = Date.parse(`${e.first.slice(0, 10)}T00:00:00Z`) - 7 * 864e5;
      e.bundles = roofWeeks(new TextDecoder().decode(body)).filter(([d]) => !e.weeks.includes(d) && Date.parse(`${d}T00:00:00Z`) >= from);
    }
    // A bundle is kept as it came and read a part at a time, WEEK_PART files a run, to stay well inside a run's processing time. The
    // place is noted before a part is read, so a run cut off there is counted, and after TRIES the bundle is left out.
    if (left > 0 && e.bundles.length && !e.open) {
      const [d, name] = e.bundles[0], body = await ask(ROOF_WEEKS_DIR + name, "rooftop week");
      if (!body) return false;
      await S.put(WEEK_FILE, body); e.open = [d, 0, 0];
    } else if (e.open && room()) {
      listings += BIG;
      const [d, at, tries] = e.open, got = [];
      if (tries >= TRIES) {
        e.open = null; e.bundles.shift(); e.weeks = [...e.weeks, d]; e.left_out = [...(e.left_out || []), d];
        await S.delete([WEEK_FILE]);
        return true;
      }
      e.open = [d, at, tries + 1];
      await save();
      const o = await S.get(WEEK_FILE);
      if (!o) { e.open = null; return true; }
      const part = await unzipSome(await o.arrayBuffer(), at, WEEK_PART);
      for (const f of part.files) { const x = readRoof(f[0] === 0x50 && f[1] === 0x4b ? await unzipFirst(f) : new TextDecoder().decode(f)); if (x.interval && x.type === "measurement" && x.interval >= `${e.from || ROOF_DAYS_FROM}T00:30`) got.push(x); }
      await keep(got);
      if (part.more) e.open = [d, at + WEEK_PART, 0];
      else { e.open = null; e.bundles.shift(); e.weeks = [...e.weeks, d]; await S.delete([WEEK_FILE]); }
      e.queue = e.queue.filter(([iv]) => !got.some((x) => x.interval === iv));
      e.waiting = Math.max(1, e.waiting - got.length);   // counted again at the next listing
    }
    while (left > 0 && e.queue.length) {
      const [iv, name, second] = e.queue[0], body = await ask(ROOFTOP_DIR + name, "rooftop, an earlier day");
      if (!body) return false;
      e.queue.shift();
      const d = (await readable(async () => readRoof(await unzipFirst(body)))) || { regions: {} }, whole_ = d.interval === iv && Object.values(REGIONS).every((x) => d.regions[x] != null);
      if (d.interval === iv) { await keep([d]); e.waiting = Math.max(1, e.waiting - 1); }
      if (whole_) continue;
      if (second && name !== second) e.queue.unshift([iv, second, second]); else e.skip = [...e.skip, iv];   // neither has it all
    }
    return true;
  }
  // Market notices: which are out, then each new one, oldest first, over as many runs as it takes. The first look starts from
  // the newest NOTICES_FIRST, not the 60 days AEMO's folder holds.
  async function notices() {
    const n = (st.notices = { last: 0, looked: null, queue: [], ...(st.notices || {}) });
    if (left > 0 && room() && !n.queue.length && (!n.looked || now - Date.parse(n.looked) >= NOTICES_EVERY * 60e3 - 30e3)) {
      const body = await ask(NOTICES_DIR, "notices listing");
      if (!body) return false;
      n.looked = iso(now);
      const names = noticeNames(new TextDecoder().decode(body), n.last);
      n.queue = names.filter(([id]) => id > n.last).slice(n.last ? 0 : -NOTICES_FIRST);
    }
    while (left > 0 && n.queue.length) {
      const [id, name] = n.queue[0];
      if (givenUp(name)) { n.queue.shift(); n.last = Math.max(n.last, id); n.unread = [...(n.unread || []), name].slice(-20); continue; }
      const body = await ask(NOTICES_DIR + name, "notice");
      if (!body) return false;
      n.queue.shift(); n.last = Math.max(n.last, id);
      const d = readNotice(new TextDecoder().decode(body));
      if (d.id !== id || !d.created) { n.unread = [...(n.unread || []), name].slice(-20); continue; }
      const key = noticesKey(d.created.slice(0, 10)), doc = (await whole(key)) || { date: d.created.slice(0, 10), notices: [] };
      doc.notices = [...doc.notices.filter((x) => x.id !== id), { ...d, file: name }].sort((a, b) => a.id - b.id); doc.updated_at = iso(now);
      await write(key, doc);
      n.newest = { id, created: d.created };
    }
    return true;
  }

  // Once an hour: what each day really holds, the last 24 hours' gaps, and the day KEEP_DAYS back removed.
  if (new Date(now).getUTCMinutes() < 5 || !st.counted_at || !st.backlog) await count(S, st, now, whole);

  await told("dispatch");
  const units = await told("scada");
  if (isNew("dispatch", live.dispatch && live.dispatch.file) && !(await take("dispatch", live.dispatch.file)) && left > 0) return done("ended early: a request failed");
  const next = units ? units.name : live.scada && live.scada.next;
  if (left > 0 && isNew("scada", next)) {
    if (!(await take("scada", next))) return done("ended early: a request failed");
  } else if (left > 1 && !units) {
    const n = await list("scada");
    if (!n) return done("ended early: a request failed");
    if (isNew("scada", n.name) && !(await take("scada", n.name))) return done("ended early: a request failed");
  }
  // A request to spare goes to the gaps first: one whose file is known, else the listing that names it. A gap less than FRESH minutes
  // old is most likely a file AEMO lists late, so its folder may be listed every run; for the rest, one listing an hour.
  const fill = async () => {   // every gap whose file is known, newest first
    for (const kind of ["dispatch", "scada"]) for (let iv; left > 0 && (iv = st.gaps[kind].find((x) => st.names[kind][x] && !givenUp(st.names[kind][x])));) if (!(await take(kind, st.names[kind][iv]))) return false;
    return true;
  };
  if (!(await fill())) return done("ended early: a request failed");
  for (const kind of ["dispatch", "scada"]) {
    if (left <= 0 || !st.gaps[kind].length || listedNow.has(kind)) continue;   // this run's listing doesn't have it
    const fresh = st.gaps[kind].some((x) => now / 60000 + 600 - minutesOf(x) < FRESH);
    if (!fresh && st.listed && st.listed[kind] === iso(now).slice(0, 13)) continue;   // one listing an hour for gaps AEMO's folder lacks
    st.listed = { ...(st.listed || {}), [kind]: iso(now).slice(0, 13) };
    if (!(await list(kind)) || !(await fill())) return done("ended early: a request failed");
  }
  await save();
  const looked = st.notices && st.notices.looked, first = [["rooftop solar", rooftop], ["the forecast", forecast], ["notices", notices]];
  if (looked && now - Date.parse(looked) >= NOTICES_LATEST * 60e3 - 30e3) first.unshift(first.pop());   // rooftop solar can be looked for three runs in a row
  const soon = roofForecastOld();
  if (soon) first.unshift(["the rooftop solar forecast", roofForecast]);
  for (const [step, run] of first) if (!(await extra(step, run))) return done("ended early: a request failed");
  // When the morning's files landed: one listing a run, each folder once it shows a file from today, tried again an hour later if not.
  async function morning() {
    const nem = new Date(now + 10 * 3600e3), today = nem.toISOString().slice(0, 10), minute = nem.getUTCHours() * 60 + nem.getUTCMinutes();
    if (left <= 0 || !room() || minute < MORNING_FROM || minute >= MORNING_TO) return true;
    const seen = (st.morning[today] = st.morning[today] || {});
    const key = Object.keys(MORNING).find((k) => !seen[k] || (!seen[k].at && now - Date.parse(seen[k].looked) >= (k === "energy_rebids" ? 600e3 : 3600e3) - 30e3));   // the one that is fetched, every ten minutes
    if (key) {
      seen[key] = { at: null, looked: iso(now) };   // before asking, so a folder that fails also waits an hour
      const body = await ask(`${CURRENT}${MORNING[key]}/`, `${key.replace("_", " ")} listing`);
      if (!body) return false;
      const n = newestLanded(new TextDecoder().decode(body));
      if (n && n.at.slice(0, 10) === today) seen[key] = { ...n, looked: iso(now) };
    }
    for (const d of Object.keys(st.morning).sort().slice(0, -KEEP_DAYS)) delete st.morning[d];
    return true;
  }
  // Every rebid of the trading day just ended, in one file each morning: kept as it came. Up to TRIES times, each noted before it is
  // tried. A file larger than REBIDS_MOST is left, and noted.
  async function rebids() {
    const today = new Date(now + 10 * 3600e3).toISOString().slice(0, 10), n = (st.morning[today] || {}).energy_rebids;
    const r = (st.rebids = st.rebids || {}), mine = r[today];
    if (left <= 0 || !n || !n.at || (mine && (mine.kept || mine.left_out || mine.tries >= TRIES))) return true;
    if (n.bytes > REBIDS_MOST) { r[today] = { left_out: true, bytes: n.bytes }; return true; }
    r[today] = { tries: ((mine || {}).tries || 0) + 1 };
    await save();
    const body = await ask(`${CURRENT}${MORNING.energy_rebids}/${n.file}`, "energy rebids", REBIDS_MS);
    if (!body) return false;
    await S.put(rebidsKey(today), body, { customMetadata: { name: n.file } });
    r[today] = { kept: true, bytes: body.byteLength, file: n.file };
    for (const d of Object.keys(r).sort().slice(0, -KEEP_DAYS)) delete r[d];
    return true;
  }
  // Whether the rooftop solar forecast has waited long enough to go first (none held yet counts), unless asking has brought nothing lately.
  function roofForecastOld() {
    const f = st.roof_forecast || {};
    return (!f.made_at || now / 60000 + 600 - minutesOf(f.made_at) > ROOF_FORECAST_OLD) && !((f.since || 0) >= ROOF_FORECAST_TRIES);
  }
  // AEMO's rooftop solar forecast: eight days of half hours, run every half hour. Only what comes after the newest estimate is kept, to
  // 4 am the day after tomorrow, the furthest the price forecast goes. Each look and each try at a file is noted before it is made. A file
  // that comes but can't be read is noted (st.unreadable) and left out, and the last good one stays. After a refusal the whole step is left
  // alone for a day, so it can never bring the REFUSALS_A_DAY that stop the rest.
  async function roofForecast() {
    if (left <= 0 || !room() || st.refusals.some((r) => r.what.startsWith("rooftop forecast"))) return true;
    const f = (st.roof_forecast = { made_at: null, file: null, found: null, mark: null, looks: 0, next: null, tries: 0, left_out: null, since: 0, ...(st.roof_forecast || {}) });
    const mark = intervalOf(Math.floor((now / 60000 + 600 - FORECAST_FROM) / 30) * 30);
    if (f.mark !== mark) { f.mark = mark; f.looks = 0; }
    if (f.next && f.tries >= TRIES) { f.left_out = f.next; f.next = null; }
    if (!f.next) {
      if (f.found >= mark || f.looks >= ROOF_FORECAST_LOOKS) return true;
      f.looks += 1; f.since += 1;
      await save();
      const body = await ask(ROOF_FORECAST_DIR, "rooftop forecast listing");
      if (!body) return false;
      const name = newestRoof(new TextDecoder().decode(body));
      if (!name || name === f.left_out || (f.file && name <= f.file)) return true;
      f.next = name; f.tries = 0; f.found = mark;
    }
    if (left <= 0) return true;
    f.tries += 1; f.since += 1;
    await save();
    const name = f.next, body = await ask(ROOF_FORECAST_DIR + name, "rooftop forecast");
    if (!body) return false;
    const nem = now + 10 * 3600e3, back = intervalOf(Math.floor((nem / 60000 - ROOF_FORECAST_BACK * 60) / 30) * 30), newest = (st.roof && st.roof.newest) || back;
    const to = `${new Date(nem + 2 * 864e5).toISOString().slice(0, 10)}T04:00`, held = await whole(ROOF_LATEST);
    const d = await readable(async () => readRoofForecast(await unzipFirst(body), newest > back ? newest : back, to, held));
    if (!d) { Object.assign(f, { left_out: name, next: null }); return true; }
    await write(ROOF_LATEST, { ...d, file: name, updated_at: iso(now) });
    Object.assign(f, { made_at: d.made_at, file: name, next: null, since: 0 });
    return true;
  }
  if (!(await extra("the morning's files", morning)) || !(await extra("the day's rebids", rebids)) || !(await extra("rooftop solar, earlier days", earlier))
    || !(soon || (await extra("the rooftop solar forecast", roofForecast)))) return done("ended early: a request failed");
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
    // A file passed over in the last few minutes stays: it is not old enough to be found here.
    st.gaps[kind] = st.gaps[kind].filter((x) => minutesOf(x) > nowM - FILL_AFTER && !have[kind].has(keyFor(kind, x)));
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
  await S.delete([dayKey(day(KEEP_DAYS + 1)), fcasKey(day(KEEP_DAYS + 1))]);   // rooftop solar and notices are small, and stay
  st.counted_at = iso(now);
}

// What the outside check and the review need to see, without the figures (GET /health/collect).
export async function collectHealth(env) {
  const o = await env.SITE.get(`${PREFIX}status.json`);
  if (!o) return { running: false };
  const s = JSON.parse(await o.text()), c = await env.SITE.get(`${PREFIX}compare.json`);
  // The days compared with AEMO's final figures (scripts/display/collected.py): counts and gaps only.
  const compared = c ? JSON.parse(await c.text()).days : {};
  return { running: true, compared, started_at: s.started_at, checked_at: s.checked_at, note: s.note, stopped: s.stopped, refusals: s.refusals || [], wait_until: s.wait_until || null, newest: Object.fromEntries(Object.entries(s.last || {}).map(([k, v]) => [k, v.interval])),
    // Each day's morning files: when each landed, NEM time.
    morning: Object.fromEntries(Object.entries(s.morning || {}).map(([d, v]) => [d, Object.fromEntries(Object.entries(v).map(([k, x]) => [k, x.at ? x.at.slice(11) : null]))])),
    // Each morning's rebids: the file's size once kept, or how many times it has been tried.
    rebids: Object.fromEntries(Object.entries(s.rebids || {}).map(([d, x]) => [d, { kept: !!x.kept, bytes: x.bytes || null, tries: x.tries || null }])),
    // Intervals in each day's gathered file, how many wait to go in, and any fault doing it.
    rooftop: s.roof ? { newest: s.roof.newest, looks: s.roof.looks, left_out: s.roof.skip, earlier: s.earlier ? { waiting: s.earlier.waiting, first: s.earlier.first || null, weeks: s.earlier.weeks, left_out: s.earlier.left_out || [] } : null } : null,
    extra_error: s.extra_error || null, unreadable: s.unreadable || null,
    // The price forecast, and the rooftop solar forecast: when AEMO made the newest held, the listings read this half hour, and the
    // requests made for the next one since.
    forecast: s.forecast ? { made_at: s.forecast.made_at, looks: s.forecast.looks, rooftop: s.roof_forecast ? { made_at: s.roof_forecast.made_at, looks: s.roof_forecast.looks, since: s.roof_forecast.since } : null } : null,
    notices: s.notices ? { newest: s.notices.newest || null, looked: s.notices.looked, waiting: s.notices.queue.length, unread: (s.notices.unread || []).length } : null,
    gathered: s.gathered || {}, backlog: Object.fromEntries(Object.entries(s.backlog || {}).map(([k, v]) => [k, v.length])), gather_error: s.gather_error || null,
    held: s.held, gaps: Object.fromEntries(Object.entries(s.gaps || {}).map(([k, v]) => [k, v.length])), requests: (s.requests || []).map((r) => ({ what: r.what, status: r.status, error: r.error, ms: r.ms, bytes: r.bytes })) };
}

// The alert for the outside check (GET /health/alerts, with those of src/sources.js): the collectors have stopped for good, or the
// newest reading held, theirs or the panel's, is more than LATE minutes old (one refusal's wait and a run or two), or rooftop solar's
// more than ROOF_LATE, or either forecast more than FORECAST_LATE. None while either is switched off by hand.
export async function collectAlerts(env, now = Date.now()) {
  if (!env.SITE) return [];
  const read = async (k) => { const o = await env.SITE.get(k); return o ? JSON.parse(await o.text()) : null; };
  const st = await read(`${PREFIX}status.json`), live = await read("live/status.json");
  if (!st || st.note === "switched off" || (live && live.off)) return [];
  const clock = (iv) => { const [h, m] = iv.slice(11, 16).split(":").map(Number); return `${h % 12 || 12}:${String(m).padStart(2, "0")} ${h < 12 ? "am" : "pm"}`; };
  const at = (iv) => `${clock(iv)}${iv.slice(0, 10) === intervalOf(now / 60000 + 600).slice(0, 10) ? "" : ` on ${iv.slice(0, 10)}`}`;
  const held = [["the front page's prices", live && live.dispatch && live.dispatch.interval, LATE], ["prices and network limits", st.last.dispatch && st.last.dispatch.interval, LATE],
    ["each unit's output", st.last.scada && st.last.scada.interval, LATE], ["rooftop solar", st.roof && st.roof.newest, ROOF_LATE],
    ["the price forecast", st.forecast && st.forecast.made_at, FORECAST_LATE], ["the rooftop solar forecast", st.roof_forecast && st.roof_forecast.made_at, FORECAST_LATE]];
  const late = held.filter(([, iv, most]) => iv && now / 60000 + 600 - minutesOf(iv) > most).map(([what, iv]) => `${what} (newest ${at(iv)})`);
  if (!st.stopped && !late.length) return [];
  const text = [];
  if (st.stopped) text.push(`The collectors stopped after AEMO refused a request (${st.stopped.what}, ${st.stopped.status}) at ${at(intervalOf(Date.parse(st.stopped.at) / 60000 + 600))}, and won't ask again until a release restarts them.`);
  else if (st.wait_until) text.push(`The collectors are waiting after a refusal from AEMO, until ${at(intervalOf(Date.parse(st.wait_until) / 60000 + 600))}.`);
  if (late.length) text.push(`Out of date: ${late.join(", ")}. Times are NEM time.`);
  return [{ kind: "live_data", text: text.join(" "), page: "https://nemdata.gencost2050.au/health/collect" }];
}
