// The grid right now: the data site's live panel (docs: the display plan's phase 5).
//
// A Cloudflare timer runs tick() two minutes after each 5-minute mark. Each run makes at most three
// small requests to AEMO's NEMWEB, strictly one after another and never retried within the run:
//   1. the dispatch folder's listing, to find the newest 5-minute dispatch file;
//   2. that file, if it's new: each region's price and demand, and every interconnector's flow;
//   3. taking turns: the unit output (SCADA) folder's listing, then, next run, the newest unit output
//      file that listing named: the mix by fuel, every 10 minutes.
// A missed run (during a deploy, say) leaves an empty slot in the day's figures. A later run fills it: its
// third request fetches that interval's file, named in a listing it already has, in place of the unit
// output step, which waits one run. So a fill adds no request; it may only happen while the mix is on
// time, which keeps the mix's readings at most 15 minutes apart. Price and demand gaps go first, newest
// first, once 10 minutes old; mix gaps (no reading within 5 minutes) once 15 minutes old; both from the
// last 24 hours. A long outage's gaps are for the live-backfill job.
// It shares with the collectors (src/collect.js), so AEMO is asked for a thing once, not twice. It leaves them the file it has just
// read, as it came (HANDOVER), and the last day's file names from each listing (NAMES). And it takes from them what they already hold:
// the unit output file its last listing named, in which case its third request is the listing again, and the files for its gaps. A
// fault in any of that changes nothing here: it asks AEMO as it would without them.
// It sends its own user-agent. Any refusal (401, 403 or 429) stops it for at least 30 minutes; after
// the first it carries on with the dispatch file alone, and each further refusal doubles the wait, up to
// 12 hours. A timeout or a server error skips that 5 minutes only. It does nothing at all while the
// switch-off file live/off.json is in the public bucket, or while the daily job has recorded a refusal
// (status.json's aemo_refusal, copied there by the daily build). Every answer from AEMO is recorded in
// live/status.json; the figures go to live/now.json, which the data route serves with "AEMO data
// delayed" in place of any part that has grown too old.

export const UA = "nem2050-explorer/live-panel (+https://nemdata.gencost2050.au)";
export const DISPATCH_DIR = "https://nemweb.com.au/Reports/Current/DispatchIS_Reports/";
export const SCADA_DIR = "https://nemweb.com.au/Reports/Current/Dispatch_SCADA/";
export const REGIONS = { NSW1: "nsw", QLD1: "qld", SA1: "sa", TAS1: "tas", VIC1: "vic" };
export const GROUPS = ["coal", "gas", "hydro", "wind", "solar", "battery", "other"];
export const HANDOVER = { dispatch: "_collect/latest-dispatch.zip", scada: "_collect/latest-scada.zip", fill: "_collect/latest-fill.zip" };
export const NAMES = { dispatch: "_collect/names-dispatch.json", scada: "_collect/names-scada.json" };
export const LIMITS = { price_demand: 20, mix: 25 };  // minutes behind (from the start of the 5 minutes) before "AEMO data
// delayed". A new price file is a few minutes late 10 to 20 times a day, and the last figures stand till then, with their time. The mix is read every 10 minutes from a file chosen at the run before, so it is normally up to about 23 minutes behind
const REFUSED = new Set([401, 403, 429]);
const FIRST_PAUSE = 30, LONGEST_PAUSE = 12 * 60;  // minutes
const TIMEOUT_MS = 15000;
const TIME_NOTE = "NEM time (AEST, no daylight saving)";
const LABEL = "AEMO's dispatch figures, without rooftop solar";

// ------------------------------------------------------------------ reading AEMO's files

// The end of a listing, from about `size` characters back: NEMWEB lists a folder in the order of its names, so its newest files come
// last, and reading all of it takes most of a run's processing time. The whole listing if it is short, or if its first name (by
// the pattern given) doesn't come before its last.
export function listingEnd(listing, pattern, size) {
  const t = String(listing);
  if (t.length <= size) return t;
  const re = new RegExp(pattern, "i"), a = re.exec(t.slice(0, 4000)), b = re.exec(t.slice(-4000));
  return a && b && a[0].toUpperCase() < b[0].toUpperCase() ? t.slice(-size) : t;
}
const A_DAY = 90000;   // characters: a day of 5-minute files is about 60,000

// The newest file in a NEMWEB folder listing, by the 12-digit time in its name.
export function newest(listing, prefix) {
  const re = new RegExp(`${prefix}_(\\d{12})_\\d+\\.zip`, "gi");
  let best = null;
  for (const m of listingEnd(listing, `${prefix}_\\d{12}_`, 8000).matchAll(re)) {
    const name = m[0].toUpperCase().replace(/\.ZIP$/, ".zip");
    if (!best || m[1] > best.stamp || (m[1] === best.stamp && name > best.name)) best = { name, stamp: m[1] };
  }
  return best;
}

// The first file in a zip (AEMO's current reports hold one CSV each).
export async function unzipFirst(buffer) {
  const b = new Uint8Array(buffer), dv = new DataView(b.buffer, b.byteOffset, b.byteLength);
  let end = -1;
  for (let i = b.length - 22; i >= Math.max(0, b.length - 65557); i -= 1) {
    if (dv.getUint32(i, true) === 0x06054b50) { end = i; break; }
  }
  if (end < 0) throw new Error("not a zip file");
  const cd = dv.getUint32(end + 16, true);
  if (dv.getUint32(cd, true) !== 0x02014b50) throw new Error("zip: no central directory");
  const method = dv.getUint16(cd + 10, true), size = dv.getUint32(cd + 20, true), local = dv.getUint32(cd + 42, true);
  if (dv.getUint32(local, true) !== 0x04034b50) throw new Error("zip: no local header");
  const start = local + 30 + dv.getUint16(local + 26, true) + dv.getUint16(local + 28, true);
  const data = b.subarray(start, start + size);
  if (method === 0) return new TextDecoder().decode(data);
  if (method !== 8) throw new Error(`zip: compression method ${method}`);
  const out = await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer();
  return new TextDecoder().decode(out);
}

export function fields(line) {
  if (!line.includes('""')) {   // nearly every line: quotes, if any, round a whole field with no comma inside
    const parts = line.split(",");
    let plain = true;
    for (let k = 0; k < parts.length; k += 1) {
      const s = parts[k];
      if (!s.includes('"')) continue;
      if (s.length > 1 && s[0] === '"' && s.indexOf('"', 1) === s.length - 1) parts[k] = s.slice(1, -1); else { plain = false; break; }
    }
    if (plain) return parts;
  }
  const out = [];
  let cur = "", quoted = false;
  for (let i = 0; i < line.length; i += 1) {
    const c = line[i];
    if (quoted) {
      if (c === '"') { if (line[i + 1] === '"') { cur += '"'; i += 1; } else quoted = false; } else cur += c;
    } else if (c === '"') quoted = true;
    else if (c === ",") { out.push(cur); cur = ""; } else cur += c;
  }
  out.push(cur);
  return out;
}

// The rows of the named tables in an AEMO CSV file ("I" rows name the columns, "D" rows carry data). wanted: for a table, a test of
// a row's fields and where each column is, so that rows nobody reads aren't built.
export function tables(text, names, wanted = {}) {
  const cols = {}, rows = Object.fromEntries(names.map((n) => [n, []])), at = {};
  for (const l of String(text).split("\n")) {
    if ((l[0] !== "I" && l[0] !== "D") || l[1] !== ",") continue;
    const n = l.slice(2, l.indexOf(",", l.indexOf(",", 2) + 1));   // report and table, "DISPATCH,PRICE"
    if (!Object.hasOwn(rows, n)) continue;
    const f = fields(l.endsWith("\r") ? l.slice(0, -1) : l);
    if (l[0] === "I") { cols[n] = f.slice(4); at[n] = Object.fromEntries(cols[n].map((c, k) => [c, 4 + k])); continue; }
    if (!cols[n] || (wanted[n] && !wanted[n](f, at[n]))) continue;
    const o = {};
    cols[n].forEach((c, k) => { o[c] = f[4 + k]; });
    rows[n].push(o);
  }
  return rows;
}

const nemTime = (s) => String(s || "").replace(/^(\d{4})\/(\d{2})\/(\d{2}) (\d{2}):(\d{2}).*$/, "$1-$2-$3T$4:$5");
const num = (s) => (s === "" || s == null ? null : Number(s));
const r1 = (v) => (v == null ? null : Math.round(v * 10) / 10);
const r2 = (v) => (v == null ? null : Math.round(v * 100) / 100);

// Each region's price, demand and net imports, and each interconnector's flow and its export and import
// limits, from a dispatch file.
export function readDispatch(text) {
  const t = tables(text, ["DISPATCH,PRICE", "DISPATCH,REGIONSUM", "DISPATCH,INTERCONNECTORRES"]);
  const out = { interval: null, regions: {}, links: {}, limits: {} };
  for (const r of t["DISPATCH,PRICE"]) {
    const k = REGIONS[r.REGIONID];
    if (!k || String(r.INTERVENTION) !== "0") continue;
    out.interval = nemTime(r.SETTLEMENTDATE);
    (out.regions[k] = out.regions[k] || {}).price = r2(num(r.RRP));
  }
  // Prices from AEMO's pricing run (INTERVENTION 0); net imports and flows from the physical run, which is
  // INTERVENTION 1 during an intervention and 0 otherwise (AEMO's MMS data model), so 1 rows are read last.
  const physical = (rows) => rows.filter((r) => ["0", "1"].includes(String(r.INTERVENTION))).sort((a, b) => Number(a.INTERVENTION) - Number(b.INTERVENTION));
  for (const r of physical(t["DISPATCH,REGIONSUM"])) {
    const k = REGIONS[r.REGIONID];
    if (!k) continue;
    const o = (out.regions[k] = out.regions[k] || {});
    o.demand = r1(num(r.TOTALDEMAND));
    o.net_imports = r1(-num(r.NETINTERCHANGE));
  }
  for (const r of physical(t["DISPATCH,INTERCONNECTORRES"])) {
    const k = linkKey(r.INTERCONNECTORID);
    out.links[k] = r1(num(r.MWFLOW));
    out.limits[k] = [r1(num(r.EXPORTLIMIT)), r1(num(r.IMPORTLIMIT))];
  }
  return out;
}

// An interconnector's key, as the daily build names its files ("N-Q-MNSP1" is "n-q-mnsp1").
export const linkKey = (id) => String(id).toLowerCase().replace(/[^a-z0-9-]/g, "-");

// Each interconnector's figures for one interval, as the daily link files hold them: the flow, the export
// and import limits, and the price at each end. ends: {key: {id, from, to}} from the build's index.json.
export function linkFigures(d, ends) {
  const out = {};
  for (const [k, e] of Object.entries(ends || {})) {
    if (!(k in d.links)) continue;
    const [xl, il] = (d.limits || {})[k] || [null, null];
    const price = (region) => (((d.regions || {})[REGIONS[region]] || {}).price ?? null);
    out[k] = { flow: d.links[k], export_limit: xl, import_limit: il, price_from: price(e.from), price_to: price(e.to) };
  }
  return out;
}

// Output by fuel for each region from a unit output file, with the unit list from the daily build
// ({DUID: [region, fuel group, G|L|B]}): the same rules as the day files. Units not on the list can't
// be placed in a region, so they're left out and named.
export function readScada(text, units) {
  const rows = tables(text, ["DISPATCH,UNIT_SCADA"])["DISPATCH,UNIT_SCADA"];
  return mixOfUnits(rows.length ? nemTime(rows[rows.length - 1].SETTLEMENTDATE) : null, rows.map((r) => [r.DUID, num(r.SCADAVALUE)]), units);
}
function mixOfUnits(interval, rows, units) {
  const out = { interval, regions: {}, left_out: [] };
  for (const k of Object.values(REGIONS)) {
    out.regions[k] = {};
    for (const g of GROUPS) out.regions[k][g] = 0;
    out.regions[k].charging = 0;
  }
  for (const [duid, v] of rows) {
    const u = units[duid], mw = v || 0;
    if (!u) { out.left_out.push(duid); continue; }
    const [region, group, type] = u, o = out.regions[region];
    if (!o) continue;
    if (type === "L") o.charging -= Math.max(mw, 0);
    else {
      o[group in o ? group : "other"] += Math.max(mw, 0);
      if (type === "B") o.charging += Math.min(mw, 0);
    }
  }
  for (const o of Object.values(out.regions)) for (const k in o) o[k] = r1(o[k]);
  out.left_out.sort();
  return out;
}

// ------------------------------------------------------------------ the timer's run

const isoNow = (ms) => new Date(ms).toISOString().replace(/\.\d{3}Z$/, "Z");

// ------------------------------------------------------------------ today so far
// Each reading the panel takes is also kept, in one small file per region and day, NEM time
// (live/day/<region>/<YYYY-MM-DD>.json): price, demand and net imports every 5 minutes, output by fuel
// and charging every 10. A slot with no reading stays null, a gap and never zero. These are the figures
// now.json already gets, so keeping them asks AEMO for nothing more. A region's file from KEEP_DAYS
// before is removed when its new day starts. Each interconnector's day is kept the same way, from the same
// dispatch file (live/link/<link>/<YYYY-MM-DD>.json): the flow, both limits and the price at each end,
// in the daily link files' own shape, for the power flows page's days the daily files haven't reached.
export const SLOTS = 288, KEEP_DAYS = 31;
export const FILL_AFTER = { price: 10, mix: 15 }, FILL_WITHIN = 24 * 60;  // minutes since a slot's interval ended
const REGION_ID = Object.fromEntries(Object.entries(REGIONS).map(([id, k]) => [k, id]));
export const SOURCE_NOTE = "AEMO NEMWEB current reports: DispatchIS (prices, demand), Dispatch SCADA (unit output)";
const LINK_SOURCE = "AEMO NEMWEB current reports: DispatchIS (interconnector flows and limits, prices)";
const LINK_LABEL = "AEMO's 5-minute dispatch figures as first published, replaced by AEMO's final figures once the daily update brings the day in";
const LINK_NOTE = "Flow is AEMO's dispatch target for the interval: positive from the first region to the second. The export limit caps flow towards the second region and the import limit (below zero) caps flow back. Prices are each region's 5-minute price.";
export const CREDIT = "Source data: Australian Energy Market Operator (AEMO), NEMWEB. © AEMO, used under AEMO's copyright permission. Calculations: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by AEMO.";

// The day (NEM time) and the slot (0 to 287) of a 5-minute interval, given by its end, "YYYY-MM-DDTHH:MM".
// The interval ending at midnight is the previous day's last.
export function slotOf(interval) {
  const end = Date.parse(interval + ":00Z");
  const day = new Date(end - 5 * 60000).toISOString().slice(0, 10);
  return [day, Math.round((end - Date.parse(day + "T00:00:00Z")) / 300000) - 1];
}

function blankDay(region, day) {
  const empty = () => new Array(SLOTS).fill(null);
  return { region: REGION_ID[region], date: day, time: TIME_NOTE, interval_minutes: 5, first_interval_end: `${day}T00:05`,
    price: empty(), demand: empty(), net_imports: empty(), output: Object.fromEntries(GROUPS.map((g) => [g, empty()])),
    charging: empty(), label: LABEL, units: "MW, except price in $/MWh" };
}

function blankLink(k, e, day) {
  const empty = () => new Array(SLOTS).fill(null);
  return { link: e.id || k.toUpperCase(), from: e.from || null, to: e.to || null, date: day, time: TIME_NOTE, interval_minutes: 5,
    first_interval_end: `${day}T00:05`, flow: empty(), export_limit: empty(), import_limit: empty(), price_from: empty(), price_to: empty(),
    notes: [LINK_NOTE], label: LINK_LABEL, live: true, units: "MW, except prices in $/MWh" };
}

// readings: [{ kind: "price_demand" or "mix", interval, regions, links }], as this run read them; links
// (price and demand readings only) from linkFigures.
export async function keepReadings(S, readings, now) {
  const files = new Map(), fresh = new Set();
  for (const { kind, interval, regions, links } of readings) {
    const [day, i] = slotOf(interval);
    if (!(i >= 0 && i < SLOTS)) continue;
    for (const [k, v] of Object.entries((kind === "price_demand" && links) || {})) {
      const key = `live/link/${k}/${day}.json`;
      if (!files.has(key)) {
        const o = await S.get(key);
        if (!o) fresh.add(key);
        files.set(key, o ? JSON.parse(await o.text()) : blankLink(k, v.ends || {}, day));
      }
      const f = files.get(key);
      for (const c of ["flow", "export_limit", "import_limit", "price_from", "price_to"]) f[c][i] = v[c] ?? null;
    }
    for (const region of Object.values(REGIONS)) {
      const r = regions[region];
      if (!r) continue;
      const key = `live/day/${region}/${day}.json`;
      if (!files.has(key)) {
        const o = await S.get(key);
        if (!o) fresh.add(key);
        files.set(key, o ? JSON.parse(await o.text()) : blankDay(region, day));
      }
      const f = files.get(key);
      if (kind === "price_demand") {
        f.price[i] = r.price ?? null; f.demand[i] = r.demand ?? null; f.net_imports[i] = r.net_imports ?? null;
      } else {
        for (const g of GROUPS) f.output[g][i] = r[g] ?? null;
        f.charging[i] = r.charging ?? null;
      }
    }
  }
  for (const [key, f] of files) {
    f.updated_at = isoNow(now); f.source = key.startsWith("live/link/") ? LINK_SOURCE : SOURCE_NOTE; f.credit = CREDIT;
    await S.put(key, JSON.stringify(f) + "\n", { httpMetadata: { contentType: "application/json; charset=utf-8" } });
    if (fresh.has(key)) {
      const old = new Date(Date.parse(f.date + "T00:00:00Z") - KEEP_DAYS * 864e5).toISOString().slice(0, 10);
      await S.delete(`${key.split("/").slice(0, 3).join("/")}/${old}.json`);
    }
  }
  return files.size;
}

// Intervals ("YYYY-MM-DDTHH:MM", NEM time, by their end) as minutes, and back.
const minutesOf = (iv) => Date.parse(iv + ":00Z") / 60000;
const intervalOf = (m) => new Date(m * 60000).toISOString().slice(0, 16);
// The interval whose end the 12-digit time in a NEMWEB file's name gives.
const nameInterval = (name) => { const m = /_(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})_/.exec(name || ""); return m ? `${m[1]}-${m[2]}-${m[3]}T${m[4]}:${m[5]}` : null; };
// The file in a listing for the interval ending at `interval`, or null.
export function fileFor(listing, prefix, interval) {
  const m = String(listing).match(new RegExp(`${prefix}_${interval.replace(/[-T:]/g, "")}_\\d+\\.zip`, "i"));
  return m ? m[0].toUpperCase().replace(/\.ZIP$/, ".zip") : null;
}

// The last day's files in a listing, by the interval each is for.
export function namesIn(listing, prefix, now) {
  const from = intervalOf(now / 60000 + 600 - FILL_WITHIN), out = {};
  for (const m of listingEnd(listing, `${prefix}_\\d{12}_`, A_DAY).matchAll(new RegExp(`${prefix}_\\d{12}_\\d+\\.zip`, "gi"))) {
    const name = m[0].toUpperCase().replace(/\.ZIP$/, ".zip"), iv = nameInterval(name);
    if (iv >= from && (!out[iv] || name > out[iv])) out[iv] = name;
  }
  return out;
}

// Empty slots from the last FILL_WITHIN minutes, newest first, by New South Wales' files (every reading
// covers every region): price and demand with no reading, FILL_AFTER.price minutes after the interval
// ended, and the mix with no reading in the slot or the one either side, FILL_AFTER.mix minutes after.
// A day with no file yet is skipped.
export async function emptySlots(S, now) {
  const files = new Map(), out = { price: [], mix: [] };
  const nowM = Math.floor((now / 60000 + 600) / 5) * 5;  // NEM time, to the 5 minutes
  for (const day of new Set([nowM - FILL_WITHIN - 5, nowM - 5, nowM + 5].map((m) => slotOf(intervalOf(m))[0]))) {
    const o = await S.get(`live/day/nsw/${day}.json`);
    files.set(day, o ? JSON.parse(await o.text()) : null);
  }
  const at = (m) => { const [day, i] = slotOf(intervalOf(m)); return [files.get(day) || null, i]; };
  const hasMix = (m) => {
    const [f, i] = at(m);
    return !!f && (GROUPS.some((g) => ((f.output || {})[g] || [])[i] != null) || (f.charging || [])[i] != null);
  };
  for (let m = nowM - FILL_AFTER.price; m > nowM - FILL_WITHIN; m -= 5) {
    const [f, i] = at(m);
    if (!f) continue;
    if (f.price[i] == null || f.demand[i] == null) out.price.push(intervalOf(m));
    if (m <= nowM - FILL_AFTER.mix && !hasMix(m) && !hasMix(m - 5) && !hasMix(m + 5)) out.mix.push(intervalOf(m));
  }
  return out;
}

// Whether this run's third request may fill a gap without the mix's readings growing more than 15 minutes
// apart. A fill puts the unit output step off by one run: on a listing turn the next reading comes 5
// minutes later than it would; on a file turn the reading after next does. E is the newest interval due by
// now, L the last mix reading, N the unit output file the last listing named. On a file turn with
// nothing to fetch, the request is spare.
export function mayFill(st, now) {
  const E = Math.floor((now / 60000 + 600 - 1) / 5) * 5, L = st.scada.interval && minutesOf(st.scada.interval);
  if (st.mode !== "full" || !L) return { ok: false };
  if (st.turn % 2 === 0) return { ok: E - L <= 10 };
  if (!st.scada.next) return { ok: true, spare: true };
  const N = minutesOf(nameInterval(st.scada.next));
  return { ok: N - L <= 15 && E - N <= 5 };
}

export function freshStatus() {
  return { checked_at: null, off: false, paused: null, mode: "full", turn: 0, pause_until: null, refusals: 0,
    last_refusal: null, dispatch: { file: null, interval: null, at: null }, scada: { next: null, file: null, interval: null, at: null },
    left_out: [], requests: [] };
}

// One run. env.SITE is the public bucket; fetcher is fetch (tests pass their own).
export async function tick(env, now = Date.now(), fetcher = fetch) {
  const S = env.SITE;
  const read = async (k) => { const o = await S.get(k); return o ? JSON.parse(await o.text()) : null; };
  const st = Object.assign(freshStatus(), (await read("live/status.json")) || {});
  let nowFile = null;
  try { nowFile = await read("live/now.json"); } catch (e) { console.error(JSON.stringify({ unreadable: "live/now.json", error: String((e && e.message) || e) })); }   // written afresh below
  nowFile = nowFile || { time: TIME_NOTE, label: LABEL };
  st.checked_at = isoNow(now);
  st.requests = [];
  const readings = [];
  const save = async () => {
    if (readings.length) {
      try { st.kept = await keepReadings(S, readings, now); st.keep_error = null; }
      catch (e) { st.keep_error = String((e && e.message) || e); }
    }
    nowFile.time = TIME_NOTE; nowFile.label = LABEL;
    nowFile.source = "AEMO NEMWEB current reports: DispatchIS (prices, demand, interconnectors), Dispatch SCADA (unit output)";
    nowFile.credit = "Source data: Australian Energy Market Operator (AEMO), NEMWEB. © AEMO, used under AEMO's copyright permission. Calculations: NEM 2050 explorer, CC BY 4.0. Not reviewed or endorsed by AEMO.";
    await S.put("live/now.json", JSON.stringify(nowFile) + "\n", { httpMetadata: { contentType: "application/json; charset=utf-8" } });
    await S.put("live/status.json", JSON.stringify(st) + "\n", { httpMetadata: { contentType: "application/json; charset=utf-8" } });
    return st;
  };

  if (await S.head("live/off.json")) { st.off = true; return save(); }
  st.off = false;
  const build = await read("status.json");
  if (build && build.aemo_refusal) { st.paused = "the daily update recorded a refusal from AEMO"; return save(); }
  st.paused = null;
  if (st.pause_until && now < Date.parse(st.pause_until)) { st.paused = "waiting after a refusal from AEMO"; return save(); }

  // One request, recorded; a refusal or failure ends this run.
  const ask = async (url, what) => {
    const t0 = Date.now();
    let res;
    try {
      res = await fetcher(url, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(TIMEOUT_MS) });
    } catch (e) {
      st.requests.push({ what, ok: false, error: String(e && e.name || e), ms: Date.now() - t0 });
      return { stop: true };
    }
    const body = res.ok ? await res.arrayBuffer() : null;
    st.requests.push({ what, status: res.status, ms: Date.now() - t0, bytes: body ? body.byteLength : 0 });
    if (REFUSED.has(res.status)) {
      st.refusals += 1;
      st.last_refusal = { at: isoNow(now), what, status: res.status };
      const wait = st.refusals === 1 ? FIRST_PAUSE : Math.min(LONGEST_PAUSE, FIRST_PAUSE * 2 ** (st.refusals - 1));
      st.pause_until = isoNow(now + wait * 60000);
      st.paused = "waiting after a refusal from AEMO";
      st.mode = "dispatch only";
      return { stop: true };
    }
    if (!res.ok) return { stop: true };
    return { body };
  };

  // For the collectors, and from them. Nothing here can stop the run.
  const leave = async (key, body, o) => { try { await S.put(key, body, o); } catch { /* they then ask AEMO themselves */ } };
  const names = (kind, listing) => leave(NAMES[kind], JSON.stringify({ at: st.checked_at, names: namesIn(listing, kind === "dispatch" ? "PUBLIC_DISPATCHIS" : "PUBLIC_DISPATCHSCADA", now) }));
  const theirs = async (kind, interval, name = null) => {
    try {
      const [day, i] = slotOf(interval), d = await read(`_collect/${kind}/${day}/${String(i).padStart(3, "0")}.json`);
      return d && d.interval === interval && (!name || d.file === name) ? d : null;
    } catch { return null; }
  };
  const list = await ask(DISPATCH_DIR, "dispatch listing");
  if (list.stop) return save();
  const dlist = new TextDecoder().decode(list.body);
  await names("dispatch", dlist);
  const latest = newest(dlist, "PUBLIC_DISPATCHIS");
  // Each interconnector's ends, from the daily build's index, for the price at each end.
  const ends = {};
  for (const [k, v] of Object.entries(((await read("index.json")) || {}).links || {})) ends[k] = { id: v.id, from: v.from, to: v.to };
  const linksOf = (d) => Object.fromEntries(Object.entries(linkFigures(d, ends)).map(([k, v]) => [k, { ...v, ends: ends[k] }]));
  if (latest && latest.name !== st.dispatch.file) {
    const f = await ask(DISPATCH_DIR + latest.name, "dispatch file");
    if (f.stop) return save();
    const d = readDispatch(await unzipFirst(f.body));
    await leave(HANDOVER.dispatch, f.body, { customMetadata: { name: latest.name } });
    if (d.interval) {
      nowFile.price_demand = { interval: d.interval, fetched_at: isoNow(now), regions: d.regions, links: d.links };
      readings.push({ kind: "price_demand", interval: d.interval, regions: d.regions, links: linksOf(d) });
      st.dispatch = { file: latest.name, interval: d.interval, at: isoNow(now) };
    }
  }
  // A missed run's empty slot, if the mix is on time: price and demand first (the file is in the listing
  // just read), else the mix (in the last unit output listing). The unit output step then waits a run.
  // An interval whose file turned out not to hold it is left alone (for the live-backfill job).
  const skip = new Set(st.unfillable || []);
  const found = st.mode === "full" ? await emptySlots(S, now) : { price: [], mix: [] };
  const gaps = { price: found.price.filter((iv) => !skip.has("p" + iv)), mix: found.mix.filter((iv) => !skip.has("m" + iv)) };
  // Those the collectors hold, a few a run.
  const unitList = async () => ((await read("live/units.json")) || {}).units || {};
  const mixOf = async (d) => mixOfUnits(d.interval, Object.entries(d.units || {}), await unitList());
  for (const iv of gaps.price.slice(0, 4)) {
    const d = await theirs("dispatch", iv);
    if (!d || !d.regions || !d.links) continue;
    const seen = { regions: Object.fromEntries(Object.entries(d.regions).map(([k, r]) => [k, { price: r2(r.price), demand: r1(r.demand), net_imports: r1(r.net_imports) }])),
      links: Object.fromEntries(Object.entries(d.links).map(([k, v]) => [k, r1(v[0])])), limits: Object.fromEntries(Object.entries(d.links).map(([k, v]) => [k, [r1(v[1]), r1(v[2])]])) };
    readings.push({ kind: "price_demand", interval: iv, regions: seen.regions, links: linksOf(seen) });
    gaps.price = gaps.price.filter((x) => x !== iv);
  }
  for (const iv of gaps.mix.slice(0, 4)) {
    const d = await theirs("scada", iv);
    if (!d) continue;
    readings.push({ kind: "mix", interval: iv, regions: (await mixOf(d)).regions });
    gaps.mix = gaps.mix.filter((x) => x !== iv);
  }
  st.empty = { price: gaps.price.length, mix: gaps.mix.length };
  st.filled = null;
  const wanted = new Set(gaps.mix);
  st.scada.fill = (st.scada.fill || []).filter((x) => wanted.has(x.interval));
  const may = mayFill(st, now);
  let filled = false;
  const price = may.ok && gaps.price.map((iv) => [iv, fileFor(dlist, "PUBLIC_DISPATCHIS", iv)]).find(([, n]) => n);
  if (price) {
    const f = await ask(DISPATCH_DIR + price[1], "dispatch file, to fill a gap");
    if (f.stop) return save();
    await leave(HANDOVER.fill, f.body, { customMetadata: { name: price[1] } });
    const d = readDispatch(await unzipFirst(f.body));
    if (d.interval === price[0]) readings.push({ kind: "price_demand", interval: d.interval, regions: d.regions, links: linksOf(d) });
    st.filled = { kind: "price_demand", interval: price[0], ok: d.interval === price[0] };
    if (!st.filled.ok) st.unfillable = [...skip, "p" + price[0]].slice(-20);
    filled = true;
  } else if (may.ok && st.scada.fill.length) {
    const { interval, name } = st.scada.fill.shift();
    const f = await ask(SCADA_DIR + name, "unit output file, to fill a gap");
    if (f.stop) return save();
    await leave(HANDOVER.fill, f.body, { customMetadata: { name } });
    const m = readScada(await unzipFirst(f.body), await unitList());
    if (m.interval === interval) readings.push({ kind: "mix", interval: m.interval, regions: m.regions });
    st.filled = { kind: "mix", interval, ok: m.interval === interval };
    if (!st.filled.ok) st.unfillable = [...skip, "m" + interval].slice(-20);
    filled = true;
  }
  if (filled && may.spare) st.turn += 1;
  if (st.mode === "full" && !filled) {
    const newMix = (m) => {
      nowFile.mix = { interval: m.interval, fetched_at: isoNow(now), regions: m.regions, units_left_out: m.left_out.length };
      readings.push({ kind: "mix", interval: m.interval, regions: m.regions });
      st.scada = { ...st.scada, next: null, file: st.scada.next, interval: m.interval, at: isoNow(now) };
      st.left_out = m.left_out.slice(0, 50);
    };
    const held = st.scada.next ? await theirs("scada", nameInterval(st.scada.next), st.scada.next) : null;
    if (held) newMix(await mixOf(held));
    if (held || st.turn % 2 === 0) {
      const l = await ask(SCADA_DIR, "unit output listing");
      if (l.stop) return save();
      const slist = new TextDecoder().decode(l.body);
      await names("scada", slist);
      const n = newest(slist, "PUBLIC_DISPATCHSCADA");
      st.scada.next = n && n.name !== st.scada.file ? n.name : null;
      // The mix's empty slots, newest first, with their files, to fill on later runs; checked again each
      // run, since one reading covers the slot either side too.
      st.scada.fill = gaps.mix.map((iv) => ({ interval: iv, name: fileFor(slist, "PUBLIC_DISPATCHSCADA", iv) })).filter((x) => x.name).slice(0, 6);
    } else if (st.scada.next) {
      const f = await ask(SCADA_DIR + st.scada.next, "unit output file");
      if (f.stop) return save();
      const m = readScada(await unzipFirst(f.body), await unitList());
      await leave(HANDOVER.scada, f.body, { customMetadata: { name: st.scada.next } });
      if (m.interval) newMix(m);
    }
    st.turn += 1;
  }
  return save();
}

// ------------------------------------------------------------------ serving the figures

// now.json as visitors get it: any part older than its limit, or everything after a refusal, switch-off
// or pause, becomes "AEMO data delayed" with the time of the last good figures, and no numbers.
export function serveNow(nowFile, status, now = Date.now()) {
  const out = { time: nowFile.time || TIME_NOTE, label: nowFile.label || LABEL, source: nowFile.source, credit: nowFile.credit };
  const held = status && (status.off || status.paused);
  for (const part of ["price_demand", "mix"]) {
    const p = nowFile[part];
    if (!p || !p.interval) { out[part] = { delayed: true, last_good: null }; continue; }
    const behind = (now - (Date.parse(p.interval + ":00+10:00") - 5 * 60000)) / 60000;
    out[part] = held || behind > LIMITS[part] ? { delayed: true, last_good: p.interval } : p;
  }
  if (nowFile.mix && nowFile.mix.units_left_out != null && !out.mix.delayed) out.mix.units_left_out = nowFile.mix.units_left_out;
  return out;
}
