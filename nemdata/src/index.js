// The data site's Worker, at nemdata.gencost2050.au. The pages are the static files in public/.
// This code answers two kinds of address, and nothing else:
//   /health    a small "ok" answer for checks;
//   /data/...  the ready-made data files, read from the public bucket once it is bound as SITE.
// wrangler.jsonc runs this code first for both, so no static file can stand in for either. Every
// other address goes to the static files and their 404 page.
//
// The data route serves a file only if its name matches KEY: lower-case letters, digits and hyphens,
// at most six folders deep, ending in .json, .csv or .png. Each kind goes out with a fixed content
// type, "nosniff" and a content-security header that lets nothing run, so a stray HTML or SVG file in
// the bucket can never be served as a page. Odd spellings of a path (capitals, double slashes, dots,
// encoded characters) fail the match and never reach the bucket. Without the bucket bound (tests),
// every data address answers 404.
//
// Two protections for the data route: each visitor's address may make at most RATE_LIMIT requests a
// minute (Cloudflare's rate-limit binding, SCRAPE; approximate, counted per Cloudflare location; the
// address is used only as the counter's key and never kept), so a scrape is slowed while a person
// reading the pages never notices; and the cross-site header goes only to our two sites.

import { tick, serveNow } from "./live.js";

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

export async function serveData(request, env, pathname) {
  if (!readOnly(request)) return plain(405, "Method not allowed\n", { Allow: "GET, HEAD" });
  if (env.SCRAPE) {
    const { success } = await env.SCRAPE.limit({ key: request.headers.get("CF-Connecting-IP") || "unknown" });
    if (!success) return plain(429, "Too many requests: please slow down. The pages need only a few files each.\n", { "Retry-After": "60" });
  }
  const key = dataKey(pathname);
  if (!key || !env.SITE) return plain(404, "Not found\n", crossSite(request));
  const head = request.method === "HEAD";
  if (key === "live/now.json") return serveLive(request, env, head);
  const object = head ? await env.SITE.head(key) : await env.SITE.get(key);
  if (!object) return plain(404, "Not found\n", crossSite(request));
  const headers = {
    ...COMMON,
    ...crossSite(request),
    "Content-Type": TYPES[key.slice(key.lastIndexOf(".") + 1)],
    "Content-Security-Policy": "default-src 'none'; sandbox",
    // Day, interconnector and price files change rarely (when AEMO's monthly archive replaces the
    // daily files); status and index files change with every build.
    "Cache-Control": /^(day|link|price)\//.test(key) ? "public, max-age=3600" : key.startsWith("live/") ? "no-store" : "public, max-age=300",
  };
  if (object.httpEtag) headers.ETag = object.httpEtag;
  return new Response(head ? null : object.body, { status: 200, headers });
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

export default {
  // The live panel's timer (wrangler.jsonc "triggers"), two minutes after each 5-minute mark.
  async scheduled(event, env, ctx) {
    ctx.waitUntil(tick(env, event.scheduledTime));
  },
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    if (pathname === "/health") return health(request);
    if (pathname === "/data" || pathname.startsWith("/data/")) return serveData(request, env, pathname);
    return env.ASSETS.fetch(request);
  },
};
