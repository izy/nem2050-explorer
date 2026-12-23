// Runs of the data site's Worker that Cloudflare cut off, for too much processing (exceededCpu) or memory (exceededMemory). A run
// cut off can't write its own row in the log, so without this nothing on the site would know.
//
// Cloudflare tells one Worker how every run of another ended (tail_consumers in wrangler.jsonc), answers and timer runs alike. The
// development site's Worker, which has no timers and little to do, is told about the live site's, so the watch doesn't depend on the
// Worker it watches. For a run cut off it writes a row in the private log (outcome "cut_off"), which the outside check turns into an
// alert email within 15 minutes (sources.js alerts, scripts/monitor.py) and the usage page lists. Everything else is dropped.
//
// After each of the live site's timer runs it also notes the time (settings, tail_seen), so if the watch itself stops, for any
// reason, that is an alert too.

import { requestParts } from "./log.js";
import { routeOf } from "./index.js";

export const CUT_OFF = ["exceededCpu", "exceededMemory"];
const LIVE = "nemdata", DEV = "nemdata-dev";
const COLUMNS = ["ts", "ip", "country", "region", "city", "asn", "network", "user_agent", "referrer", "method", "route", "path", "query", "tool", "status", "outcome", "ms", "env", "test", "error"];

// The log row for one run that was cut off.
export function rowFor(t) {
  const e = t.event || {}, r = e.request;
  const row = { ts: new Date(t.eventTimestamp || Date.now()).toISOString(), status: 503, outcome: "cut_off", env: t.scriptName === DEV ? "dev" : null, ms: Number.isFinite(t.wallTime) ? Math.round(t.wallTime) : null,
    error: `${t.outcome}${Number.isFinite(t.cpuTime) ? ` after ${Math.round(t.cpuTime)} ms of processing` : ""}` };
  if (!r) return { ...row, route: "cron", method: "CRON", path: `cron:${e.cron || "?"}` };
  let url;
  try { url = new URL(r.url); } catch { url = new URL("https://nemdata.gencost2050.au/"); }
  const headers = new Headers();
  for (const [k, v] of Object.entries(r.headers || {})) { try { headers.set(k, v); } catch { /* one that can't be read */ } }
  // The tool asked for: the Worker says its name as it starts one (mcp.js), and nothing else about the question.
  const said = (t.logs || []).map((l) => [].concat(l.message)[0]).find((m) => typeof m === "string" && /^tool [a-z_]{1,40}$/.test(m));
  return { ...row, ...requestParts({ headers, cf: r.cf, method: r.method }, url), route: routeOf(url.pathname), tool: said ? said.slice(5) : null };
}

export async function cutOffs(events, env) {
  if (!env.LOG) return;
  const jobs = events.filter((t) => CUT_OFF.includes(t.outcome)).map(rowFor)
    .map((row) => env.LOG.prepare(`INSERT INTO requests (${COLUMNS.join(", ")}) VALUES (${COLUMNS.map(() => "?").join(", ")})`).bind(...COLUMNS.map((c) => row[c] ?? null)));
  const timer = events.find((t) => t.scriptName === LIVE && t.event && t.event.cron);
  if (timer) jobs.push(env.LOG.prepare("INSERT OR REPLACE INTO settings (key, value, added) VALUES ('tail_seen', ?1, ?1)").bind(new Date(timer.eventTimestamp || Date.now()).toISOString()));
  if (jobs.length) await env.LOG.batch(jobs);
}
