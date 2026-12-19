// The data site's Worker, at nemdata.gencost2050.au. The pages are the static files in public/.
// This code answers four kinds of address itself:
//   /health      a small "ok" answer for checks;
//   /data/...    the ready-made data files, read from the public bucket once it is bound as SITE;
//   /mcp         the MCP server for AI tools (src/mcp.js), answering from the same files;
//   /log/chart   Make a chart's record of a question (src/log.js);
//   /admin/...   the private usage page (src/admin.js), behind Cloudflare Access and its own token check.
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

import { tick, serveNow } from "./live.js";
import { MCP_PATH, serveMcp } from "./mcp.js";
import { CHART_LOG, chartRecord, prune, requestParts, writeRow } from "./log.js";
import { ADMIN_PREFIX, serveAdmin } from "./admin.js";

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

// The cross-site header, for our own two sites only.
function crossSite(request) {
  const origin = request.headers.get("Origin");
  return origin && ORIGINS.has(origin) ? { "Access-Control-Allow-Origin": origin, Vary: "Origin" } : { Vary: "Origin" };
}

// Today's date in NEM time (AEST, no daylight saving), as YYYY-MM-DD.
const nemDate = (now) => new Date(now + 10 * 3600e3).toISOString().slice(0, 10);

// The month a file's name dates it to (YYYY-MM), or null for files that aren't dated.
export function fileMonth(key) {
  const m = /(?:^|\/)(\d{4}-\d{2})(?:-\d{2})?\.(?:json|csv)$/.exec(key);
  return m ? m[1] : null;
}

// Cache-Control for browsers and for the edge copy. A dated file is finished once its month ended more
// than 35 days ago; until then it can still be rebuilt (early figures, the monthly archive, the bid
// build's last two months). A finished file stays at the edge for an hour only, so a build that rewrites
// history (a method change) shows within the hour; browsers keep it a week.
export function cachePolicy(key, now = Date.now()) {
  if (key.startsWith("live/")) return null;
  const month = fileMonth(key);
  if (month) {
    const end = new Date(`${month}-01T00:00:00Z`);
    end.setUTCMonth(end.getUTCMonth() + 1);
    const finished = Date.parse(`${nemDate(now)}T00:00:00Z`) - end.getTime() > 35 * 864e5;
    if (finished) return { browser: "public, max-age=604800", edge: "public, max-age=3600" };
  }
  return { browser: "public, max-age=300", edge: "public, max-age=300" };
}

// The edge copies' generation: raising it drops every edge copy at once (they are never looked up again),
// for when a build has rewritten finished files; Cloudflare's own purge needs a key this Worker doesn't hold.
export const EDGE_VERSION = 2;

// Whether an If-None-Match header names this ETag (weak or strong, or "*").
export function etagMatches(header, etag) {
  if (!header || !etag) return false;
  const bare = (t) => t.trim().replace(/^W\//, "");
  return header.split(",").some((t) => t.trim() === "*" || bare(t) === bare(etag));
}

export async function serveData(request, env, pathname, ctx = null, now = Date.now()) {
  if (!readOnly(request)) return plain(405, "Method not allowed\n", { Allow: "GET, HEAD" });
  if (env.SCRAPE) {
    const { success } = await env.SCRAPE.limit({ key: request.headers.get("CF-Connecting-IP") || "unknown" });
    if (!success) return plain(429, "Too many requests: please slow down. The pages need only a few files each.\n", { "Retry-After": "60" });
  }
  const key = dataKey(pathname);
  if (!key || !env.SITE) return plain(404, "Not found\n", crossSite(request));
  const head = request.method === "HEAD";
  if (key === "live/now.json") return serveLive(request, env, head);
  const policy = cachePolicy(key, now);
  const fixed = {
    ...COMMON,
    "Content-Type": TYPES[key.slice(key.lastIndexOf(".") + 1)],
    "Content-Security-Policy": "default-src 'none'; sandbox",
  };
  if (!policy) {  // live/: straight from the bucket, never kept
    const object = head ? await env.SITE.head(key) : await env.SITE.get(key);
    if (!object) return plain(404, "Not found\n", crossSite(request));
    const headers = { ...fixed, ...crossSite(request), "Cache-Control": "no-store" };
    if (object.httpEtag) headers.ETag = object.httpEtag;
    return new Response(head ? null : object.body, { status: 200, headers });
  }
  // The edge copy, keyed by the path alone (and the copies' generation); else the bucket, kept at the
  // edge for next time.
  const edge = typeof caches !== "undefined" ? caches.default : null;
  const cacheKey = new Request(`${new URL(request.url).origin}/data/${key}?edge=${EDGE_VERSION}`, { method: "GET" });
  let found = edge ? await edge.match(cacheKey) : null;
  if (!found) {
    const object = await env.SITE.get(key);
    if (!object) return plain(404, "Not found\n", crossSite(request));
    const kept = { ...fixed, "Cache-Control": policy.edge };
    if (object.httpEtag) kept.ETag = object.httpEtag;
    found = new Response(object.body, { status: 200, headers: kept });
    if (edge) {
      const copy = found.clone();
      const put = edge.put(cacheKey, copy);
      if (ctx && ctx.waitUntil) ctx.waitUntil(put); else await put;
    }
  }
  const etag = found.headers.get("ETag");
  const headers = { ...fixed, ...crossSite(request), "Cache-Control": policy.browser };
  if (etag) headers.ETag = etag;
  if (etagMatches(request.headers.get("If-None-Match"), etag)) {
    return new Response(null, { status: 304, headers: { ...crossSite(request), "Cache-Control": policy.browser, ETag: etag, ...COMMON } });
  }
  return new Response(head ? null : found.body, { status: 200, headers });
}

// The live panel's figures: never cached, and any part that has grown too old served as "AEMO data
// delayed" with no numbers (live.js serveNow).
async function serveLive(request, env, head) {
  const [n, s] = await Promise.all([env.SITE.get("live/now.json"), env.SITE.get("live/status.json")]);
  if (!n) return plain(404, "Not found\n", crossSite(request));
  const body = JSON.stringify(serveNow(JSON.parse(await n.text()), s ? JSON.parse(await s.text()) : null)) + "\n";
  return new Response(head ? null : body, {
    status: 200,
    headers: { ...COMMON, ...crossSite(request), "Content-Type": TYPES.json, "Content-Security-Policy": "default-src 'none'; sandbox", "Cache-Control": "no-store" },
  });
}

function health(request) {
  if (!readOnly(request)) return plain(405, "Method not allowed\n", { Allow: "GET, HEAD" });
  const body = JSON.stringify({ ok: true, site: "nemdata" }) + "\n";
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
  if (pathname === "/health") return "health";
  if (pathname === "/data" || pathname.startsWith("/data/")) return "data";
  if (pathname === MCP_PATH) return "mcp";
  if (pathname === CHART_LOG) return "chart";
  if (pathname === ADMIN_PREFIX || pathname.startsWith(`${ADMIN_PREFIX}/`)) return "admin";
  if (pathname.startsWith("/assets/") || /\.(?:css|js|png|svg|ico|woff2?|txt|xml|webmanifest)$/.test(pathname)) return "asset";
  return "page";
}

export default {
  // The live panel's timer (wrangler.jsonc "triggers"), two minutes after each 5-minute mark. The run just
  // after 3 am NEM time also deletes log rows older than 12 months.
  async scheduled(event, env, ctx) {
    ctx.waitUntil(tick(env, event.scheduledTime));
    const t = new Date(event.scheduledTime + 10 * 3600e3);
    if (t.getUTCHours() === 3 && t.getUTCMinutes() < 5) ctx.waitUntil(prune(env, event.scheduledTime));
  },
  async fetch(request, env, ctx) {
    const started = Date.now();
    const url = new URL(request.url);
    const { pathname } = url;
    const route = routeOf(pathname), note = {};
    let res;
    if (route === "health") res = health(request);
    else if (route === "data") res = await serveData(request, env, pathname, ctx);
    else if (route === "mcp") res = await serveMcp(request, env, started, note, ctx);
    else if (route === "chart") res = await chartRecord(request, env, note);
    else if (route === "admin") return serveAdmin(request, env, started);  // neither counted nor logged
    else res = await env.ASSETS.fetch(request);
    const parts = requestParts(request, url);
    if (route !== "health") count(env, route, pathname.slice(0, 200), res.status, note.what || (route === "mcp" ? request.method : ""), parts);
    if (route !== "asset" && route !== "health") {
      const row = { ts: new Date(started).toISOString(), ...parts, route, tool: note.what || null,
        arguments: note.args === undefined ? null : JSON.stringify(note.args).slice(0, 2000), status: res.status, outcome: outcome(res.status),
        bytes: Number(res.headers.get("Content-Length")) || null, ms: Date.now() - started, ...(note.chart || {}) };
      const write = writeRow(env, row);
      if (ctx && ctx.waitUntil) ctx.waitUntil(write); else await write;
    }
    return res;
  },
};
