// The data site's private request log. For each request to a page, a /data/ file, /mcp or Make a chart's
// question record, one row in the D1 database nemdata-log (bound as LOG; table in nemdata/log/schema.sql):
// the time, the visitor's IP address, Cloudflare's country, region, city and network (ASN), the user agent
// and referrer, the path and query, for /mcp the tool and its arguments, the status, the response size and
// the time taken; for Make a chart also the question (email addresses and phone numbers removed first), how
// it was read, whether the visitor changed it and whether the AI was used. Static files (/assets/...) are
// counted in Analytics Engine only. The rows are private: never in a public file, the repositories or the
// status page, and deleted after 12 months by the Worker's timer (prune). No cookies are set or read.

export const KEEP_DAYS = 365;
export const CHART_LOG = "/log/chart";

const EMAIL = /[A-Z0-9._%+-]+@[A-Z0-9-]+(?:\.[A-Z0-9-]+)*\.[A-Z]{2,}/gi;
// A run of digits with spaces, dots, dashes, brackets or a leading +: a phone number if it holds 8 digits or
// more and isn't a date (2026-12-17) or a pair of years (2015 2025).
const DIGITS = /\+?\(?\d[\d\s().-]{6,}\d\)?/g;

export function scrub(text) {
  return String(text || "").replace(EMAIL, "[email removed]").replace(DIGITS, (m) => {
    const digits = m.replace(/\D/g, "");
    if (digits.length < 8) return m;
    if (/^\s*\d{4}-\d{2}-\d{2}\s*$/.test(m) || /^\s*(19|20)\d{2}(\s+(19|20)\d{2})+\s*$/.test(m)) return m;
    return "[number removed]";
  });
}

const cut = (v, n) => (v == null ? null : String(v).slice(0, n));

// The parts of a request every row holds.
export function requestParts(request, url) {
  const cf = request.cf || {};
  return {
    ip: cut(request.headers.get("CF-Connecting-IP"), 64),
    country: cut(cf.country, 8), region: cut(cf.region, 80), city: cut(cf.city, 80),
    asn: Number.isInteger(cf.asn) ? cf.asn : null, network: cut(cf.asOrganization, 120),
    user_agent: cut(request.headers.get("User-Agent"), 400), referrer: cut(request.headers.get("Referer"), 400),
    // Our own checks send X-Nemdata-Test (every chat's scripts and every workflow), so they're kept apart from visitors.
    test: request.headers.has("X-Nemdata-Test") ? 1 : null,
    method: cut(request.method, 10), path: cut(url.pathname, 300), query: cut(url.search.replace(/^\?/, ""), 500) || null,
  };
}

const COLUMNS = ["ts", "ip", "country", "region", "city", "asn", "network", "user_agent", "referrer", "method", "route", "path", "query",
  "tool", "arguments", "status", "outcome", "bytes", "ms", "question", "reading", "changed", "ai", "env", "test", "error"];
const INSERT = `INSERT INTO requests (${COLUMNS.join(", ")}) VALUES (${COLUMNS.map(() => "?").join(", ")})`;

export async function writeRow(env, row) {
  if (!env.LOG) return;
  try {
    await env.LOG.prepare(INSERT).bind(...COLUMNS.map((c) => (row[c] === undefined ? null : row[c]))).run();
  } catch {
    // The log must never stop an answer.
  }
}

// Make a chart's question record: POST /log/chart with { question, reading, changed, ai }, sent by the page
// with navigator.sendBeacon. Answers 204; the question is scrubbed here as well as on the page.
export async function chartRecord(request, env, note) {
  if (request.method !== "POST") return new Response("POST only\n", { status: 405, headers: { Allow: "POST", "Cache-Control": "no-store" } });
  if (env.SCRAPE) {
    const { success } = await env.SCRAPE.limit({ key: request.headers.get("CF-Connecting-IP") || "unknown" });
    if (!success) return new Response("Too many requests\n", { status: 429, headers: { "Retry-After": "60", "Cache-Control": "no-store" } });
  }
  const text = await request.text();
  if (text.length > 8192) return new Response("Too large\n", { status: 413, headers: { "Cache-Control": "no-store" } });
  let body;
  try { body = JSON.parse(text); } catch { return new Response("Not JSON\n", { status: 400, headers: { "Cache-Control": "no-store" } }); }
  if (!body || typeof body !== "object" || typeof body.question !== "string") return new Response("No question\n", { status: 400, headers: { "Cache-Control": "no-store" } });
  note.chart = {
    question: scrub(body.question).slice(0, 500),
    reading: body.reading == null ? null : JSON.stringify(body.reading).slice(0, 2000),
    changed: body.changed ? 1 : 0, ai: body.ai ? 1 : 0,
  };
  return new Response(null, { status: 204, headers: { "Cache-Control": "no-store" } });
}

// Rows older than KEEP_DAYS go, once a day (the timer's first run after 3 am NEM time).
export async function prune(env, now) {
  if (!env.LOG) return 0;
  const cutoff = new Date(now - KEEP_DAYS * 864e5).toISOString();
  const r = await env.LOG.prepare("DELETE FROM requests WHERE ts < ?").bind(cutoff).run();
  return (r && r.meta && r.meta.changes) || 0;
}
