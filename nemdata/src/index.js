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

export const TYPES = {
  json: "application/json; charset=utf-8",
  csv: "text/csv; charset=utf-8",
  png: "image/png",
};

export const KEY = /^(?:[a-z0-9][a-z0-9-]{0,63}\/){0,6}[a-z0-9][a-z0-9-]{0,63}\.(json|csv|png)$/;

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

export async function serveData(request, env, pathname) {
  if (!readOnly(request)) return plain(405, "Method not allowed\n", { Allow: "GET, HEAD" });
  const key = dataKey(pathname);
  if (!key || !env.SITE) return plain(404, "Not found\n");
  const head = request.method === "HEAD";
  const object = head ? await env.SITE.head(key) : await env.SITE.get(key);
  if (!object) return plain(404, "Not found\n");
  const headers = {
    ...COMMON,
    "Content-Type": TYPES[key.slice(key.lastIndexOf(".") + 1)],
    "Content-Security-Policy": "default-src 'none'; sandbox",
    // Day files change rarely (when AEMO's monthly archive replaces the daily files); status and
    // index files change with every build.
    "Cache-Control": key.startsWith("day/") ? "public, max-age=3600" : "public, max-age=300",
  };
  if (object.httpEtag) headers.ETag = object.httpEtag;
  return new Response(head ? null : object.body, { status: 200, headers });
}

function health(request) {
  if (!readOnly(request)) return plain(405, "Method not allowed\n", { Allow: "GET, HEAD" });
  const body = JSON.stringify({ ok: true, site: "nemdata" }) + "\n";
  return new Response(request.method === "HEAD" ? null : body, {
    headers: { ...COMMON, "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
  });
}

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    if (pathname === "/health") return health(request);
    if (pathname === "/data" || pathname.startsWith("/data/")) return serveData(request, env, pathname);
    return env.ASSETS.fetch(request);
  },
};
