// Fills gaps in the live panel's "today so far" files: fetches AEMO's current 5-minute dispatch and unit
// output files for the intervals that have no reading (each region's, or every interconnector's), and reads
// them with the live panel's own code
// (nemdata/src/live.js), so the figures match the panel's exactly. Started by live-backfill.yml between
// two Python steps (scripts/live_backfill.py prepare, then merge); it never writes to the bucket itself.
//
//   node scripts/live_backfill.mjs WORK_DIR [PACE_SECONDS]
//
// WORK_DIR holds need.json (the date and the slots to fill, from prepare) and units.json (the panel's
// unit list); it gets readings.json. Only nemweb.com.au is asked, one file at a time with a pause between
// requests and the panel's own user-agent. Any refusal (401, 403 or 429) stops it at once, with nothing
// retried (exit 3). The log gives counts and times only, never AEMO's figures.
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { UA, DISPATCH_DIR, SCADA_DIR, unzipFirst, readDispatch, readScada, linkFigures } from "../nemdata/src/live.js";

const REFUSED = new Set([401, 403, 429]);
const MAX_ERRORS_IN_A_ROW = 5;

// The end of slot i (0 to 287) of a NEM day, as AEMO names it in its files: YYYYMMDDHHMM.
export function stampOf(date, slot) {
  const end = new Date(Date.parse(date + "T00:00:00Z") + (slot + 1) * 300000).toISOString();
  return end.slice(0, 4) + end.slice(5, 7) + end.slice(8, 10) + end.slice(11, 13) + end.slice(14, 16);
}

// Every file in a NEMWEB folder listing, by the 12-digit time in its name (the newest copy where two share
// a time).
export function filesByStamp(listing, prefix) {
  const out = new Map();
  for (const m of String(listing).matchAll(new RegExp(`${prefix}_(\\d{12})_\\d+\\.zip`, "gi"))) {
    const name = m[0].toUpperCase().replace(/\.ZIP$/, ".zip");
    if (!out.has(m[1]) || name > out.get(m[1])) out.set(m[1], name);
  }
  return out;
}

export async function fillReadings(need, units, fetcher, { pace = 2000, sleep = (ms) => new Promise((ok) => setTimeout(ok, ms)), log = () => {} } = {}) {
  const rec = { requests: 0, refused: null, errors: [], missing: [], readings: [], checks: [] };
  let inARow = 0, first = true;
  const ask = async (url) => {
    if (!first) await sleep(pace);
    first = false;
    rec.requests += 1;
    let res;
    try {
      res = await fetcher(url, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(15000) });
    } catch (e) {
      rec.errors.push({ url, error: String((e && e.name) || e) });
      inARow += 1;
      return null;
    }
    if (REFUSED.has(res.status)) {
      rec.refused = { url, status: res.status, at: new Date().toISOString() };
      return "refused";
    }
    if (!res.ok) {
      rec.errors.push({ url, status: res.status });
      inARow += 1;
      return null;
    }
    inARow = 0;
    return res.arrayBuffer();
  };
  const listings = {};
  for (const [dir, prefix] of [[DISPATCH_DIR, "PUBLIC_DISPATCHIS"], [SCADA_DIR, "PUBLIC_DISPATCHSCADA"]]) {
    const body = await ask(dir);
    if (body === "refused") return rec;
    if (!body) { rec.errors.push({ url: dir, error: "no listing" }); return rec; }
    listings[prefix] = filesByStamp(new TextDecoder().decode(body), prefix);
  }
  // One dispatch file gives an interval's prices and every interconnector, so each such slot is fetched once.
  const dispatchSlots = [...new Set([...need.price, ...(need.link || [])])].sort((a, b) => a - b);
  const jobs = [
    ...dispatchSlots.map((s) => ["price_demand", s, false]), ...need.mix.map((s) => ["mix", s, false]),
    ...(need.check_price || []).map((s) => ["price_demand", s, true]), ...(need.check_mix || []).map((s) => ["mix", s, true]),
  ];
  for (const [kind, slot, check] of jobs) {
    if (inARow >= MAX_ERRORS_IN_A_ROW) { rec.errors.push({ error: `stopped after ${MAX_ERRORS_IN_A_ROW} failures in a row` }); break; }
    const [dir, prefix] = kind === "price_demand" ? [DISPATCH_DIR, "PUBLIC_DISPATCHIS"] : [SCADA_DIR, "PUBLIC_DISPATCHSCADA"];
    const name = listings[prefix].get(stampOf(need.date, slot));
    if (!name) { rec.missing.push({ kind, slot }); continue; }
    const body = await ask(dir + name);
    if (body === "refused") break;
    if (!body) continue;
    const text = await unzipFirst(body);
    const r = kind === "price_demand" ? readDispatch(text) : readScada(text, units);
    if (!r.interval) { rec.errors.push({ url: dir + name, error: "no interval in the file" }); continue; }
    const links = kind === "price_demand" && need.ends ? { links: linkFigures(r, need.ends) } : {};
    (check ? rec.checks : rec.readings).push({ kind, slot, interval: r.interval, regions: r.regions, ...links });
    if (rec.requests % 25 === 0) log(`${rec.requests} requests, ${rec.readings.length} readings`);
  }
  return rec;
}

async function main() {
  const [work, paceArg] = process.argv.slice(2);
  if (!work) throw new Error("usage: node scripts/live_backfill.mjs WORK_DIR [PACE_SECONDS]");
  const need = JSON.parse(readFileSync(join(work, "need.json"), "utf8"));
  const units = (JSON.parse(readFileSync(join(work, "units.json"), "utf8")) || {}).units || {};
  const pace = Math.max(1000, 1000 * Number(paceArg || 2));
  console.log(`asking AEMO for ${new Set([...need.price, ...(need.link || [])]).size} dispatch and ${need.mix.length} unit output files for ${need.date}, `
    + `plus ${(need.check_price || []).length + (need.check_mix || []).length} to check against the panel's own readings, one every ${pace / 1000} s`);
  const rec = await fillReadings(need, units, fetch, { pace, log: (s) => console.log(s) });
  writeFileSync(join(work, "readings.json"), JSON.stringify(rec));
  console.log(`done: ${rec.requests} requests, ${rec.readings.length} readings, ${rec.checks.length} checks, `
    + `${rec.missing.length} not in AEMO's listing, ${rec.errors.length} errors${rec.refused ? `; REFUSED (${rec.refused.status}): stopped` : ""}`);
  if (rec.refused) process.exit(3);
}

if (import.meta.url === pathToFileURL(process.argv[1] || "").href) {
  main().catch((e) => { console.error(String((e && e.stack) || e)); process.exit(1); });
}
