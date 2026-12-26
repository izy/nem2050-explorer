// The data site's Worker, at nemdata.gencost2050.au. The pages are the static files in public/.
// This code answers four kinds of address itself:
//   /health      a small "ok" answer for checks (/health/collect: how the collectors' last run went, no figures);
//   /data/...    the ready-made data files, read from the public bucket once it is bound as SITE;
//   /mcp         the MCP server for AI tools (src/mcp.js), answering from the same files;
//   /log/chart   Make a chart's record of a question (src/log.js);
//   /admin/...   the private pages, usage (src/admin.js) and the X account's replies (src/xbot.js), behind Cloudflare Access and
//                their own token check.
// Every other address goes to the static files (env.ASSETS). wrangler.jsonc runs this code first for every
// request, so each one is counted and logged (below).
// No static file can stand in for any of these. Every
// other address goes to the static files and their 404 page.
//
// The data route serves a file only if its name matches KEY: lower-case letters, digits and hyphens,
// at most six folders deep, ending in .json, .csv or .png. Each kind goes out with a fixed content
// type, "nosniff" and a content-security header that lets nothing run, so a stray HTML or SVG file in
// the bucket can never be served as a page. Odd spellings of a path (capitals, double slashes, dots,
// encoded characters) fail the match and never reach the bucket. Without the bucket bound (tests),
// every data address answers 404.
//
// Caching. Each file carries R2's ETag; a request whose If-None-Match names it gets 304 with no body.
// Files are kept at Cloudflare's edge with the Cache API, keyed by the path alone (a query string can't
// make a fresh copy), so repeat requests skip the bucket. How long a copy may be kept (cachePolicy): a
// finished day or month (one that ended over 35 days ago, after AEMO's monthly archive has replaced
// the daily files and the bid build has moved on) for a week in browsers and a day at the edge;
// anything else, such as yesterday's early figures, the month in progress and the indexes, for 5
// minutes, so the morning's rebuild shows within minutes. The live panel's files (live/) are never kept.
//
// Records: each request adds one data point to Cloudflare's Analytics Engine (binding USAGE, for counts): the
// route, the path, answered or refused (or not found), the MCP tool asked for, the visitor's IP address,
// country and network, and the status. Requests for pages, /data/ files, /mcp and Make a chart's question
// records also get a full row in the private D1 log (binding LOG; src/log.js), deleted after 12 months. Both
// are private: the ops repo's morning watchdog puts counts only in STATUS. No cookies.
//
// Two protections for the data route: each visitor's address may make at most RATE_LIMIT requests a
// minute (Cloudflare's rate-limit binding, SCRAPE; approximate, counted per Cloudflare location), so a
// scrape is slowed while a person reading the pages never notices; and the cross-site header goes only to
// our two sites.

import { isDev, devRobots, markDev, devBucket } from "./dev.js";
import { BOT_TRY_PATH, serveBotTry } from "./bot.js";
import { TRY_PATH, serveTryPage } from "./trypage.js";
import { ANSWER_PATH, serveAnswer } from "./answer.js";
import { EXTRA } from "./botextra.js";
import { serveX, X_CRON, X_PATH, xbot } from "./xbot.js";
import { CREDIT, SOURCE_NOTE, tick, serveNow } from "./live.js";
import { COLLECT_CRON, collect, collectAlerts, collectHealth } from "./collect.js";
import { kindOf, newest } from "./newest.js";
import { FORECAST_FILE, forecastDoc } from "./forecast.js";
import { RECENT_FILE, recentDoc } from "./recent.js";
import { LIVE_FILE, liveDoc, newestMix } from "./today.js";
import { cachePolicy, edgeKey, generation } from "./cache.js";
import { MCP_PATH, serveMcp } from "./mcp.js";
import { CHART_LOG, chartRecord, prune, requestParts, writeRow } from "./log.js";
import { ADMIN_PREFIX, serveAdmin } from "./admin.js";
import { READ_MODEL, READ_PATH, serveRead } from "./chartread.js";
import { budget } from "./budget.js";
import { alerts, summary } from "./sources.js";
import { ALERT_EMAIL_PATH, outsideCheck, serveAlertEmail } from "./alertmail.js";
import { USAGE_CRON, dailyUsage } from "./usagemail.js";
import { cutOffs } from "./cutoff.js";

export const TYPES = {
  json: "application/json; charset=utf-8",
  csv: "text/csv; charset=utf-8",
  png: "image/png",
};

export const KEY = /^(?:[a-z0-9][a-z0-9-]{0,63}\/){0,6}[a-z0-9][a-z0-9-]{0,63}\.(json|csv|png)$/;

export const ORIGINS = new Set(["https://gencost2050.au", "https://nemdata.gencost2050.au"]);

const COMMON = {
  "X-Content-Type-Options": "nosniff",
  "X-Robots-Tag": "noindex, nofollow",
  "Referrer-Policy": "no-referrer",
};

// The bucket key for a /data/ address, or null if the address isn't one the route serves.
export function dataKey(pathname) {
  if (!pathname.startsWith("/data/")) return null;
  const key = pathname.slice("/data/".length);
  return KEY.test(key) ? key : null;
}

function plain(status, text, extra = {}) {
  return new Response(text, {
    status,
    headers: { ...COMMON, "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store", ...extra },
  });
}

function readOnly(request) {
  return request.method === "GET" || request.method === "HEAD";
}

// The cross-site header: any site may read the files (open since launch, 20 Dec 2026).
function crossSite() {
  return { "Access-Control-Allow-Origin": "*" };
}

export { cachePolicy, fileMonth, EDGE_VERSION } from "./cache.js";

// Whether an If-None-Match header names this ETag (weak or strong, or "*").
export function etagMatches(header, etag) {
  if (!header || !etag) return false;
  const bare = (t) => t.trim().replace(/^W\//, "");
  return header.split(",").some((t) => t.trim() === "*" || bare(t) === bare(etag));
}

// On an edge copy only, never sent: the stored file's size, for the log.
const FILE_BYTES = "X-File-Bytes";

export async function serveData(request, env, pathname, ctx = null, now = Date.now(), note = {}) {
  if (!readOnly(request)) return plain(405, "Method not allowed\n", { Allow: "GET, HEAD" });
  if (env.SCRAPE) {
    const { success } = await env.SCRAPE.limit({ key: request.headers.get("CF-Connecting-IP") || "unknown" });
    if (!success) return plain(429, "Too many requests from this address: please wait a minute (Retry-After) and try again. Programs: fewer, larger reads go further; the fair-use note is at https://nemdata.gencost2050.au/developers\n", { "Retry-After": "60" });
  }
  const key = dataKey(pathname);
  if (!key || !env.SITE) return plain(404, "Not found\n", crossSite(request));
  const head = request.method === "HEAD";
  if (key === "live/now.json") return serveLive(request, env, head, now);
  const policy = cachePolicy(key, now);
  const fixed = {
    ...COMMON,
    "Content-Type": TYPES[key.slice(key.lastIndexOf(".") + 1)],
    "Content-Security-Policy": "default-src 'none'; sandbox",
  };
  if (LIVE_FILE.test(key) || RECENT_FILE.test(key) || FORECAST_FILE.test(key)) {  // today's figures, the last month's as they were first read, and AEMO's forecast (src/today.js, src/recent.js, src/forecast.js): never kept
    const doc = await (LIVE_FILE.test(key) ? liveDoc : FORECAST_FILE.test(key) ? forecastDoc : recentDoc)(env, key);
    if (!doc) return plain(404, "Not found\n", crossSite(request));
    return new Response(head ? null : JSON.stringify(doc) + "\n", { status: 200, headers: { ...fixed, ...crossSite(request), "Cache-Control": "no-store" } });
  }
  if (!policy) {  // the rest of live/: straight from the bucket, never kept
    const object = head ? await env.SITE.head(key) : await env.SITE.get(key);
    if (!object) return plain(404, "Not found\n", crossSite(request));
    const headers = { ...fixed, ...crossSite(request), "Cache-Control": "no-store" };
    if (object.httpEtag) headers.ETag = object.httpEtag;
    note.bytes = object.size;
    return new Response(head ? null : object.body, { status: 200, headers });
  }
  // The edge copy, keyed by the path alone (and the copies' generation); else the bucket, kept at the
  // edge for next time.
  const edge = typeof caches !== "undefined" ? caches.default : null;
  const cacheKey = new Request(edgeKey(new URL(request.url).origin, key, await generation(env, now)), { method: "GET" });
  let found = edge ? await edge.match(cacheKey) : null;
  if (!found) {
    const object = await env.SITE.get(key);
    if (object) {
      const copied = { ...fixed, "Cache-Control": policy.edge };
      if (object.httpEtag) copied.ETag = object.httpEtag;
      if (object.size) copied[FILE_BYTES] = String(object.size);
      found = new Response(object.body, { status: 200, headers: copied });
    }
    if (edge && found) {
      const copy = found.clone();
      const put = edge.put(cacheKey, copy);
      if (ctx && ctx.waitUntil) ctx.waitUntil(put); else await put;
    }
  }
  return await newestAnswer(request, env, key, found, now, fixed) || kept(request, found, fixed, policy, note);
}

// A file that lacks a day the live collector holds (between midnight and the morning build, mostly), with that day put in
// (src/newest.js): never kept at the edge, and a minute in browsers. Null where the stored file stands as it is.
async function newestAnswer(request, env, key, found, now, fixed) {
  if (!kindOf(key, now)) return null;
  const json = async (o) => (o ? JSON.parse(await o.text()) : null);
  let v = null;
  try { v = await newest(env, key, found ? await found.clone().json() : null, { now, index: async () => json(await env.SITE.get("index.json")) }); }
  catch (e) { console.error(JSON.stringify({ newest: String((e && e.message) || e), key })); }   // the stored file still goes out
  if (!v) return null;
  const text = JSON.stringify(v.doc) + "\n";
  let h = 2166136261;
  for (let i = 0; i < text.length; i += 1) h = Math.imul(h ^ text.charCodeAt(i), 16777619);
  const etag = `W/"newest-${text.length}-${(h >>> 0).toString(36)}"`;
  const headers = { ...fixed, ...crossSite(request), "Cache-Control": "public, max-age=60", ETag: etag };
  if (etagMatches(request.headers.get("If-None-Match"), etag)) {
    return new Response(null, { status: 304, headers: { ...crossSite(request), "Cache-Control": headers["Cache-Control"], ETag: etag, ...COMMON } });
  }
  return new Response(request.method === "HEAD" ? null : text, { status: 200, headers });
}

function kept(request, found, fixed, policy, note = {}) {
  if (!found) return plain(404, "Not found\n", crossSite(request));
  const head = request.method === "HEAD", etag = found.headers.get("ETag");
  const headers = { ...fixed, ...crossSite(request), "Cache-Control": policy.browser };
  if (etag) headers.ETag = etag;
  if (etagMatches(request.headers.get("If-None-Match"), etag)) {
    return new Response(null, { status: 304, headers: { ...crossSite(request), "Cache-Control": policy.browser, ETag: etag, ...COMMON } });
  }
  note.bytes = Number(found.headers.get(FILE_BYTES)) || undefined;
  return new Response(head ? null : found.body, { status: 200, headers });
}

// The live panel's figures: never cached, and any part that has grown too old served as "AEMO data
// delayed" with no numbers (live.js serveNow).
async function serveLive(request, env, head, now = Date.now()) {
  const [n, s] = await Promise.all([env.SITE.get("live/now.json"), env.SITE.get("live/status.json")]);
  if (!n) return plain(404, "Not found\n", crossSite(request));
  // A file that can't be read shows as delayed, never as an error.
  const read = (t, name) => { try { return JSON.parse(t); } catch (e) { console.error(JSON.stringify({ unreadable: name, error: String((e && e.message) || e) })); return null; } };
  const file = read(await n.text(), "live/now.json") || { source: SOURCE_NOTE, credit: CREDIT };
  try { file.mix = await newestMix(env, now, file.mix); } catch (e) { console.error(JSON.stringify({ mix: String((e && e.message) || e) })); }   // the panel's stands
  const body = JSON.stringify(serveNow(file, s ? read(await s.text(), "live/status.json") : null, now)) + "\n";
  return new Response(head ? null : body, {
    status: 200,
    headers: { ...COMMON, ...crossSite(request), "Content-Type": TYPES.json, "Content-Security-Policy": "default-src 'none'; sandbox", "Cache-Control": "no-store" },
  });
}

// The alerts the outside check reads every 10 minutes (scripts/monitor.py, which opens a GitHub issue for each one that
// fires, so the repository owner gets an email): each a kind, a plain sentence and the page to look at, never an address. Worked out from
// the private log at most once a minute in each Worker instance.
export const ALERTS_PATH = "/health/alerts", COLLECT_HEALTH = "/health/collect";
let alertMemo = null;
async function serveAlerts(request, env, now = Date.now()) {
  if (!readOnly(request)) return plain(405, "Method not allowed\n", { Allow: "GET, HEAD" });
  if (env.SCRAPE) {
    const { success } = await env.SCRAPE.limit({ key: request.headers.get("CF-Connecting-IP") || "unknown" });
    if (!success) return plain(429, "Too many requests: please wait a minute.\n", { "Retry-After": "60" });
  }
  if (!env.LOG) return plain(503, "The request log isn't bound.\n");
  if (!alertMemo || now - alertMemo.at > 60e3) {
    try { alertMemo = { at: now, body: { checked: new Date(now).toISOString(), alerts: [...(await alerts(env, now)), ...(await collectAlerts(env, now))] } }; }
    catch (e) { return plain(500, "The alerts couldn't be worked out.\n"); }
  }
  return new Response(request.method === "HEAD" ? null : JSON.stringify(alertMemo.body) + "\n", {
    headers: { ...COMMON, "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } });
}

// The day's summary (src/sources.js), written at about 6:50 am NEM time for the NEM day before: to the log database for
// the usage page, and as one data point to the usage counts, where the ops repo's morning watchdog reads it for STATUS
// with the token it already uses for those counts. Counts only, never an address.
export async function writeSummary(env, now) {
  if (!env.LOG) return null;
  const nemToday = new Date(now + 10 * 3600e3).toISOString().slice(0, 10);
  const day = new Date(Date.parse(`${nemToday}T00:00:00Z`) - 86400e3).toISOString().slice(0, 10);
  const start = new Date(Date.parse(`${day}T00:00:00Z`) - 10 * 3600e3).toISOString();
  const end = new Date(Date.parse(`${day}T00:00:00Z`) + 14 * 3600e3).toISOString();
  const s = { day, ...(await summary(env, start, end)) };
  const json = JSON.stringify(s);
  await env.LOG.prepare("INSERT OR REPLACE INTO daily_summary (day, json, made) VALUES (?1, ?2, ?3)").bind(day, json, new Date(now).toISOString()).run();
  if (env.USAGE) { try { env.USAGE.writeDataPoint({ indexes: ["summary"], blobs: ["summary", day, json.slice(0, 5000)], doubles: [0] }); } catch { /* counting never stops the timer */ } }
  return s;
}

// A response's size for the log: known (a stored file's own size), or its Content-Length, or else counted as it streams (a
// copy of the body, read in the background), so the bytes column holds what each answer sent.
function sized(res, known) {
  const cl = known || Number(res.headers.get("Content-Length"));
  if (cl || !res.body) return { res, size: Promise.resolve(cl || 0) };
  const [a, b] = res.body.tee();
  const size = (async () => {
    let n = 0;
    const reader = b.getReader();
    for (;;) { const { done, value } = await reader.read(); if (done) break; n += value.byteLength; }
    return n;
  })().catch(() => null);
  return { res: new Response(a, { status: res.status, statusText: res.statusText, headers: res.headers }), size };
}

async function health(request, env, pathname) {
  if (!readOnly(request)) return plain(405, "Method not allowed\n", { Allow: "GET, HEAD" });
  if (pathname === COLLECT_HEALTH && env.SCRAPE && !(await env.SCRAPE.limit({ key: request.headers.get("CF-Connecting-IP") || "unknown" })).success) {
    return plain(429, "Too many requests: please wait a minute.\n", { "Retry-After": "60" });
  }
  const body = JSON.stringify(pathname === COLLECT_HEALTH && env.SITE ? await collectHealth(env) : { ok: true, site: "nemdata" }) + "\n";
  return new Response(request.method === "HEAD" ? null : body, {
    headers: { ...COMMON, "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
  });
}

// What became of a request, for the usage count.
export function outcome(status) {
  return status === 429 ? "refused" : status < 400 ? "answered" : status === 404 ? "not_found" : "error";
}

export function count(env, route, path, status, what = "", parts = {}) {
  if (!env.USAGE) return;
  try {
    env.USAGE.writeDataPoint({ indexes: [route],
      blobs: [route, path, outcome(status), what, parts.ip || "", parts.country || "", parts.network || "", parts.asn == null ? "" : String(parts.asn)],
      doubles: [status] });
  } catch {
    // Counting must never stop an answer.
  }
}

// Which kind of address a path is, for the records.
export function routeOf(pathname) {
  if (pathname === "/health" || pathname === COLLECT_HEALTH) return "health";
  if (pathname === ALERT_EMAIL_PATH) return "alertmail";
  if (pathname === ALERTS_PATH) return "alerts";
  if (pathname === "/data" || pathname.startsWith("/data/")) return "data";
  if (pathname === MCP_PATH) return "mcp";
  if (pathname === CHART_LOG) return "chart";
  if (pathname === READ_PATH) return "read";
  if (pathname === ADMIN_PREFIX || pathname.startsWith(`${ADMIN_PREFIX}/`)) return "admin";
  if (pathname.startsWith("/assets/") || /\.(?:css|js|png|svg|ico|woff2?|txt|xml|webmanifest)$/.test(pathname)) return "asset";
  return "page";
}

export default {
  // The live panel's timer (wrangler.jsonc "triggers"), two minutes after each 5-minute mark. The run just
  // after 3 am NEM time also deletes log rows older than 12 months.
  async scheduled(event, env, ctx) {
    if (isDev(env)) return;  // the development site never collects data (it has no timers either)
    // The collectors' own timer (src/collect.js): a run apart from the panel's and everything below.
    if (event.cron === COLLECT_CRON) {
      ctx.waitUntil(collect(env, event.scheduledTime).catch((e) => cronFailed(env, "collect", e, event.scheduledTime)));
      return;
    }
    // The daily usage email (src/usagemail.js), at 6 am.
    if (event.cron === USAGE_CRON) {
      ctx.waitUntil(dailyUsage(env, event.scheduledTime).catch((e) => cronFailed(env, "daily_usage", e, event.scheduledTime)));
      return;
    }
    // The X account's replies (src/xbot.js): a run of its own; it does nothing until the account is connected.
    if (event.cron === X_CRON) {
      ctx.waitUntil(xbot(env, ctx).catch((e) => cronFailed(env, "x_bot", e, event.scheduledTime)));
      return;
    }
    const t = new Date(event.scheduledTime + 10 * 3600e3);
    // Every run also emails if the outside check has gone quiet: the alerts' own alert (src/alertmail.js outsideCheck).
    const jobs = [["tick", () => tick(env, event.scheduledTime)], ["outside_check", () => outsideCheck(env, event.scheduledTime)]];
    if (t.getUTCHours() === 3 && t.getUTCMinutes() < 5) jobs.push(["prune", () => prune(env, event.scheduledTime)]);
    if (t.getUTCHours() === 6 && t.getUTCMinutes() >= 50 && t.getUTCMinutes() < 55) jobs.push(["summary", () => writeSummary(env, event.scheduledTime)]);
    // Each job's failure is recorded (cronFailed) instead of ending the run unseen.
    for (const [name, job] of jobs) ctx.waitUntil(Promise.resolve().then(job).catch((e) => cronFailed(env, name, e, event.scheduledTime)));
  },
  // Told by Cloudflare how the runs it watches ended (wrangler.jsonc tail_consumers): the ones cut off are logged (src/cutoff.js).
  async tail(events, env) { await cutOffs(events, env); },
  // Every request goes through handle(); anything it throws is answered with a plain 500 and recorded (failed).
  async fetch(request, env, ctx) {
    const started = Date.now();
    try {
      return await handle(request, env, ctx, started);
    } catch (e) {
      return failed(request, env, ctx, e, started);
    }
  },
};

async function handle(request, env, ctx, started) {
  const url = new URL(request.url);
  const { pathname } = url;
  const route = routeOf(pathname), note = {};
  const dev = isDev(env);
  if (dev) {
    // Development: hidden from crawlers, no private pages, and the bucket read-only (src/dev.js).
    if (pathname === "/robots.txt") return devRobots();
    if (route === "admin") return markDev(new Response("Not found\n", { status: 404, headers: { "Content-Type": "text/plain; charset=utf-8" } }));
    env = { ...env, SITE: devBucket(env.SITE, env.SITE_DEV) };
    if (pathname.startsWith(TRY_PATH)) return markDev(await serveTryPage(request, env, ctx, started));   // a private page to try the bot on: neither counted nor logged
    if (pathname === ANSWER_PATH || pathname.startsWith(`${ANSWER_PATH}/`)) return markDev(await serveAnswer(request, env, ctx, started));   // our own programs' questions, by key
    if (pathname === BOT_TRY_PATH) return markDev(await serveBotTry(request, env, ctx, started));   // a trial; production has no such address
  }
  let res;
  if (route === "health") res = await health(request, env, pathname);
  else if (route === "alerts") res = await serveAlerts(request, env);
  else if (route === "alertmail") res = await serveAlertEmail(request, env, { dev, dailyUsage });
  else if (route === "data") res = await serveData(request, env, pathname, ctx, started, note);
  else if (route === "mcp") res = await serveMcp(request, env, started, note, ctx, dev ? EXTRA : null);
  else if (route === "chart") res = await chartRecord(request, env, note);
  else if (route === "read") res = await serveRead(request, env, started, note,
    { model: READ_MODEL, budgetFor: (model) => budget(request.headers.get("CF-Connecting-IP"), { model }) });
  else if (route === "admin" && (pathname === X_PATH || pathname.startsWith(`${X_PATH}/`))) return serveX(request, env, started);  // the X account's drafts
  else if (route === "admin") return serveAdmin(request, env, started);  // neither counted nor logged
  else res = await env.ASSETS.fetch(request);
  const parts = requestParts(request, url);
  if (route !== "health") count(env, route, pathname.slice(0, 200), res.status, note.what || (route === "mcp" ? request.method : ""), parts);
  if (route !== "asset" && route !== "health") {
    const row = { ts: new Date(started).toISOString(), ...parts, route, tool: note.what || null,
      arguments: note.args === undefined ? null : JSON.stringify(note.args).slice(0, 2000), status: res.status,
      outcome: note.toolError ? "tool_error" : outcome(res.status), ms: Date.now() - started, ...(note.chart || {}), env: dev ? "dev" : null };
    const s = request.method === "HEAD" ? { res, size: Promise.resolve(0) } : sized(res, note.bytes);
    res = s.res;
    const write = s.size.then((bytes) => writeRow(env, { ...row, bytes }));
    if (ctx && ctx.waitUntil) ctx.waitUntil(write); else await write;
  }
  return dev ? markDev(res) : res;
}

// An exception's message and where it was thrown, for the log: the first lines of the stack, or the name and message.
export function errorText(e) {
  const stack = e && e.stack ? String(e.stack).split("\n").slice(0, 4).map((x) => x.trim()).join(" | ") : "";
  return (stack || `${(e && e.name) || "Error"}: ${(e && e.message) || String(e)}`).slice(0, 1000);
}

// A request that threw: a plain 500 for the visitor (JSON-RPC for /mcp), the error in Workers Logs, and a row in the
// private log (status 500, outcome "exception", the message and path), so it counts towards the alerts.
export async function failed(request, env, ctx, e, started = Date.now()) {
  let url;
  try { url = new URL(request.url); } catch { url = new URL("https://nemdata.gencost2050.au/"); }
  const route = routeOf(url.pathname), error = errorText(e);
  console.error(JSON.stringify({ exception: error, route, method: request.method, path: url.pathname.slice(0, 300) }));
  try {
    const parts = requestParts(request, url);
    count(env, route, url.pathname.slice(0, 200), 500, "exception", parts);
    const write = writeRow(env, { ts: new Date(started).toISOString(), ...parts, route, status: 500, outcome: "exception", error,
      ms: Date.now() - started, env: isDev(env) ? "dev" : null });
    if (ctx && ctx.waitUntil) ctx.waitUntil(write); else await write;
  } catch { /* the record never stops the answer */ }
  const headers = { ...COMMON, "Cache-Control": "no-store" };
  if (route === "mcp") {
    return new Response(JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32603, message: "Internal error: please try again in a minute." } }) + "\n",
      { status: 500, headers: { ...headers, "Content-Type": "application/json; charset=utf-8" } });
  }
  if (route === "page") {
    return new Response(`<!doctype html><html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Something went wrong</title></head>
<body style="font:17px/1.5 system-ui,sans-serif;max-width:36em;margin:3em auto;padding:0 1em"><h1 style="font-size:1.4em">Something went wrong on our side</h1>
<p>Please try again in a minute. <a href="/">Back to the front page</a></p></body></html>
`, { status: 500, headers: { ...headers, "Content-Type": "text/html; charset=utf-8" } });
  }
  return plain(500, "Something went wrong on our side. Please try again in a minute.\n");
}

// A timer job that threw (the live panel, the nightly clean-up or the daily summary): in Workers Logs and the private log.
export async function cronFailed(env, job, e, scheduledTime = Date.now()) {
  const error = errorText(e);
  console.error(JSON.stringify({ exception: error, route: "cron", job }));
  await writeRow(env, { ts: new Date(scheduledTime).toISOString(), route: "cron", method: "CRON", path: `cron:${job}`, status: 500, outcome: "exception", error, ms: Date.now() - scheduledTime });
}
