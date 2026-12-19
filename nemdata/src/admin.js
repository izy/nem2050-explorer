// The data site's private usage page, /admin/usage, from the request log (src/log.js). Cloudflare Access
// guards /admin and everything under it; this code also checks Access's signed token itself on every
// request (signature from the Access team's certificates, the application's audience tag, the issuer, the
// expiry and the one allowed email address) and refuses without it, so the page stays closed even if Access
// is ever misconfigured. The team domain, audience tag and email are Worker secrets (ACCESS_TEAM_DOMAIN,
// ACCESS_AUD, ADMIN_EMAIL), not in this repository; without all three every /admin request is refused.
//
// Server-side HTML with no scripts, noindex and no-store; tables scroll sideways on a phone. Each table has a
// CSV download of the rows it shows (cells that a spreadsheet would read as a formula are prefixed with ').
// Requests to /admin are neither counted nor logged.

export const ADMIN_PREFIX = "/admin";
const DAY = 864e5;
let certs = { team: null, at: 0, keys: [] };

const dec = (s) => { const b = s.replace(/-/g, "+").replace(/_/g, "/"); return atob(b + "=".repeat((4 - (b.length % 4)) % 4)); };
const bytes = (s) => Uint8Array.from(dec(s), (c) => c.charCodeAt(0));

async function teamKeys(team, now, refresh = false) {
  if (!refresh && certs.team === team && now - certs.at < 3600e3 && certs.keys.length) return certs.keys;
  const r = await fetch(`https://${team}/cdn-cgi/access/certs`);
  if (!r.ok) throw new Error(`certificates: HTTP ${r.status}`);
  const j = await r.json();
  certs = { team, at: now, keys: j.keys || [] };
  return certs.keys;
}

// Whether the request carries a valid Access token for the allowed email. { ok, why }.
export async function verifyAccess(request, env, now = Date.now()) {
  const team = (env.ACCESS_TEAM_DOMAIN || "").trim(), aud = (env.ACCESS_AUD || "").trim(), email = (env.ADMIN_EMAIL || "").trim().toLowerCase();
  if (!team || !aud || !email) return { ok: false, why: "not set up" };
  const token = request.headers.get("Cf-Access-Jwt-Assertion");
  if (!token) return { ok: false, why: "no token" };
  const parts = token.split(".");
  if (parts.length !== 3) return { ok: false, why: "malformed" };
  let header, payload;
  try { header = JSON.parse(dec(parts[0])); payload = JSON.parse(dec(parts[1])); } catch { return { ok: false, why: "malformed" }; }
  if (header.alg !== "RS256") return { ok: false, why: "algorithm" };
  let keys;
  try { keys = await teamKeys(team, now); } catch { return { ok: false, why: "certificates" }; }
  let jwk = keys.find((k) => k.kid === header.kid);
  if (!jwk) { try { keys = await teamKeys(team, now, true); } catch { return { ok: false, why: "certificates" }; } jwk = keys.find((k) => k.kid === header.kid); }
  if (!jwk) return { ok: false, why: "unknown key" };
  let valid = false;
  try {
    const key = await crypto.subtle.importKey("jwk", { kty: jwk.kty, n: jwk.n, e: jwk.e, alg: "RS256", ext: true }, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    valid = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, bytes(parts[2]), new TextEncoder().encode(`${parts[0]}.${parts[1]}`));
  } catch { valid = false; }
  if (!valid) return { ok: false, why: "signature" };
  const auds = Array.isArray(payload.aud) ? payload.aud : [payload.aud];
  if (!auds.includes(aud)) return { ok: false, why: "audience" };
  if (payload.iss !== `https://${team}`) return { ok: false, why: "issuer" };
  const t = now / 1000;
  if (typeof payload.exp !== "number" || payload.exp < t) return { ok: false, why: "expired" };
  if (typeof payload.nbf === "number" && payload.nbf > t + 60) return { ok: false, why: "not yet valid" };
  if (String(payload.email || "").toLowerCase() !== email) return { ok: false, why: "email" };
  return { ok: true };
}

const HEADERS = { "X-Robots-Tag": "noindex, nofollow", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff",
  "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'" };

const esc = (v) => String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const nemDay = (ms) => new Date(ms + 10 * 3600e3).toISOString().slice(0, 10);
const isDay = (s) => /^\d{4}-\d{2}-\d{2}$/.test(s || "") && !Number.isNaN(Date.parse(`${s}T00:00:00Z`));
const nemTime = (ts) => { const d = new Date(Date.parse(ts) + 10 * 3600e3).toISOString(); return `${d.slice(0, 10)} ${d.slice(11, 16)}`; };
const num = (v) => Number(v || 0).toLocaleString("en-AU");

// Reading as a few words, from the page's record of it.
function readAs(json) {
  let r;
  try { r = JSON.parse(json || "null"); } catch { return ""; }
  if (!r) return "";
  if (r.refused) return `refused: ${r.refused}`;
  const c = r.choices || {};
  const p = c.period ? `${c.period.from} to ${c.period.to}` : "";
  return [c.measure, (c.fuels || []).join("+"), (c.regions || []).join(","), p, c.time, c.group].filter(Boolean).join(" · ");
}

// The sections: each a query over the range and the columns it shows.
const SECTIONS = [
  ["days", "Calls by day", "SELECT date(ts, '+10 hours') AS day, SUM(route = 'page') AS pages, SUM(route = 'data') AS data_files, SUM(route = 'mcp') AS mcp, SUM(route = 'chart') AS chart_records, COUNT(DISTINCT ip) AS addresses, SUM(status = 429) AS refused FROM requests WHERE ts >= ? AND ts < ? GROUP BY day ORDER BY day"],
  ["hours", "Calls by hour of day (NEM time)", "SELECT CAST(strftime('%H', ts, '+10 hours') AS INTEGER) AS hour, COUNT(*) AS calls, SUM(route = 'page') AS pages, SUM(route = 'data') AS data_files, SUM(route = 'mcp') AS mcp FROM requests WHERE ts >= ? AND ts < ? GROUP BY hour ORDER BY hour"],
  ["pages", "Pages", "SELECT path, COUNT(*) AS views, COUNT(DISTINCT ip) AS addresses FROM requests WHERE ts >= ? AND ts < ? AND route = 'page' GROUP BY path ORDER BY views DESC LIMIT 50"],
  ["data", "Data files", "SELECT path, COUNT(*) AS requests, COUNT(DISTINCT ip) AS addresses, SUM(status = 404) AS not_found FROM requests WHERE ts >= ? AND ts < ? AND route = 'data' GROUP BY path ORDER BY requests DESC LIMIT 50"],
  ["tools", "MCP tools", "SELECT coalesce(tool, '(none)') AS tool, COUNT(*) AS calls, COUNT(DISTINCT ip) AS addresses, SUM(outcome = 'refused') AS refused, SUM(outcome = 'error') AS errors FROM requests WHERE ts >= ? AND ts < ? AND route = 'mcp' GROUP BY tool ORDER BY calls DESC"],
  ["questions", "Make a chart questions", "SELECT ts, question, reading, changed, ai, country, city FROM requests WHERE ts >= ? AND ts < ? AND route = 'chart' ORDER BY ts DESC LIMIT 300"],
  ["countries", "Countries", "SELECT coalesce(country, '?') AS country, COUNT(*) AS calls, COUNT(DISTINCT ip) AS addresses FROM requests WHERE ts >= ? AND ts < ? GROUP BY country ORDER BY calls DESC LIMIT 40"],
  ["cities", "Cities", "SELECT coalesce(city, '?') AS city, coalesce(region, '') AS region, coalesce(country, '') AS country, COUNT(*) AS calls, COUNT(DISTINCT ip) AS addresses FROM requests WHERE ts >= ? AND ts < ? GROUP BY city, region, country ORDER BY calls DESC LIMIT 40"],
  ["networks", "Networks", "SELECT coalesce(network, '?') AS network, asn, COUNT(*) AS calls, COUNT(DISTINCT ip) AS addresses FROM requests WHERE ts >= ? AND ts < ? GROUP BY network, asn ORDER BY calls DESC LIMIT 40"],
  ["addresses", "Busiest addresses", "SELECT ip AS address, max(country) AS country, max(city) AS city, max(network) AS network, COUNT(*) AS calls, SUM(route = 'mcp') AS mcp, SUM(status = 429) AS refused, min(ts) AS first, max(ts) AS last FROM requests WHERE ts >= ? AND ts < ? GROUP BY ip ORDER BY calls DESC LIMIT 40"],
  ["refused", "Refused requests (429)", "SELECT route, path, ip AS address, max(network) AS network, COUNT(*) AS refused, max(ts) AS last FROM requests WHERE ts >= ? AND ts < ? AND status = 429 GROUP BY route, path, ip ORDER BY refused DESC LIMIT 100"],
  ["clients", "MCP clients by user agent", "SELECT coalesce(user_agent, '(none)') AS user_agent, COUNT(*) AS calls, COUNT(DISTINCT ip) AS addresses FROM requests WHERE ts >= ? AND ts < ? AND route = 'mcp' GROUP BY user_agent ORDER BY calls DESC LIMIT 40"],
];

async function rows(env, sql, from, to) {
  const r = await env.LOG.prepare(sql).bind(from, to).all();
  return (r && r.results) || [];
}

function range(url, now) {
  const today = nemDay(now);
  let to = url.searchParams.get("to"), from = url.searchParams.get("from");
  if (!isDay(to)) to = today;
  if (!isDay(from)) from = new Date(Date.parse(`${to}T00:00:00Z`) - 6 * DAY).toISOString().slice(0, 10);
  if (from > to) [from, to] = [to, from];
  // NEM days as UTC instants: a NEM day starts at 14:00 UTC the day before.
  const start = new Date(Date.parse(`${from}T00:00:00Z`) - 10 * 3600e3).toISOString();
  const end = new Date(Date.parse(`${to}T00:00:00Z`) + DAY - 10 * 3600e3).toISOString();
  return { from, to, start, end };
}

function shape(key, list) {
  if (key === "questions") return list.map((r) => ({ time: nemTime(r.ts), question: r.question, read_as: readAs(r.reading), changed: r.changed ? "yes" : "", ai: r.ai ? "yes" : "", place: [r.city, r.country].filter(Boolean).join(", ") }));
  if (key === "addresses") return list.map((r) => ({ ...r, first: nemTime(r.first), last: nemTime(r.last) }));
  if (key === "refused") return list.map((r) => ({ ...r, last: nemTime(r.last) }));
  return list;
}

const csvCell = (v) => { let s = String(v == null ? "" : v); if (/^[=+\-@\t\r]/.test(s)) s = `'${s}`; return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };

function table(key, title, list, q) {
  if (!list.length) return `<section><h2>${esc(title)}</h2><p class="muted">None in this range.</p></section>`;
  const cols = Object.keys(list[0]);
  const head = cols.map((c) => `<th scope="col">${esc(c.replace(/_/g, " "))}</th>`).join("");
  const body = list.map((r) => `<tr>${cols.map((c) => `<td>${typeof r[c] === "number" ? num(r[c]) : esc(r[c])}</td>`).join("")}</tr>`).join("");
  return `<section><h2>${esc(title)}</h2><p class="muted"><a href="/admin/usage.csv?section=${key}&amp;${q}">CSV of these ${num(list.length)} rows</a></p>`
    + `<div class="wrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div></section>`;
}

export async function serveAdmin(request, env, now = Date.now()) {
  const url = new URL(request.url);
  const check = await verifyAccess(request, env, now);
  if (!check.ok) return new Response("Not allowed.\n", { status: 403, headers: { ...HEADERS, "Content-Type": "text/plain; charset=utf-8" } });
  if (request.method !== "GET" && request.method !== "HEAD") return new Response("GET only\n", { status: 405, headers: { ...HEADERS, Allow: "GET, HEAD" } });
  if (url.pathname === ADMIN_PREFIX || url.pathname === `${ADMIN_PREFIX}/`) return new Response(null, { status: 302, headers: { ...HEADERS, Location: "/admin/usage" } });
  if (!env.LOG) return new Response("The request log isn't bound.\n", { status: 503, headers: { ...HEADERS, "Content-Type": "text/plain; charset=utf-8" } });
  const r = range(url, now);
  const q = `from=${r.from}&amp;to=${r.to}`;
  if (url.pathname === `${ADMIN_PREFIX}/usage.csv`) {
    const sec = SECTIONS.find(([k]) => k === url.searchParams.get("section"));
    if (!sec) return new Response("Unknown section\n", { status: 404, headers: { ...HEADERS, "Content-Type": "text/plain; charset=utf-8" } });
    const list = shape(sec[0], await rows(env, sec[2], r.start, r.end));
    const cols = list.length ? Object.keys(list[0]) : [];
    const text = [cols.join(","), ...list.map((x) => cols.map((c) => csvCell(x[c])).join(","))].join("\r\n") + "\r\n";
    return new Response(text, { headers: { ...HEADERS, "Content-Type": "text/csv; charset=utf-8", "Content-Disposition": `attachment; filename="nemdata-${sec[0]}-${r.from}-to-${r.to}.csv"` } });
  }
  if (url.pathname !== `${ADMIN_PREFIX}/usage`) return new Response("Not found\n", { status: 404, headers: { ...HEADERS, "Content-Type": "text/plain; charset=utf-8" } });

  const got = {};
  await Promise.all(SECTIONS.map(async ([k, , sql]) => { got[k] = shape(k, await rows(env, sql, r.start, r.end)); }));
  const totals = (await rows(env, "SELECT COUNT(*) AS calls, COUNT(DISTINCT ip) AS addresses, SUM(status = 429) AS refused, SUM(route = 'mcp' AND status = 429) AS mcp_refused, SUM(ai = 1) AS ai_calls FROM requests WHERE ts >= ? AND ts < ?", r.start, r.end))[0] || {};
  const qs = got.questions || [];
  const asked = qs.filter((x) => !x.changed).length, changed = qs.filter((x) => x.changed).length;
  const refusedQ = qs.filter((x) => x.read_as.startsWith("refused")).length;
  const misses = qs.filter((x) => x.changed || x.read_as === "refused: no measure");
  const sections = SECTIONS.map(([k, title]) => {
    if (k !== "questions") return table(k, title, got[k], q);
    const lead = `<p>${num(asked)} questions read; ${num(changed)} changed by the visitor afterwards; ${num(refusedQ)} refused (outside the NEM, something the page can't chart, or no measure). `
      + `The rules' misses (changed afterwards, or no measure found): ${num(misses.length)}.</p>`;
    return table(k, title, qs, q).replace("</h2>", `</h2>${lead}`);
  });
  const html = `<!doctype html><html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>Usage · nemdata (private)</title>
<style>
body{font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;padding:16px;background:#0f1113;color:#e8eaed}
h1{font-size:20px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 6px}a{color:#f2b544}.muted{color:#9aa0a6;margin:2px 0 8px}
form{display:flex;flex-wrap:wrap;gap:8px;align-items:end;margin:12px 0}label{display:flex;flex-direction:column;font-size:13px;color:#9aa0a6}
input,button{font:inherit;min-height:44px;padding:6px 10px;border-radius:6px;border:1px solid #3c4043;background:#1a1c1f;color:#e8eaed}
button{background:#f2b544;color:#111;border:0;font-weight:600}.wrap{overflow-x:auto;-webkit-overflow-scrolling:touch}
table{border-collapse:collapse;min-width:100%;font-size:14px}th,td{padding:6px 8px;border-bottom:1px solid #2a2d31;text-align:left;vertical-align:top;white-space:nowrap}
td:nth-child(2){white-space:normal;min-width:12em}th{color:#9aa0a6;font-weight:500}.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px;margin:12px 0}
.tile{background:#1a1c1f;border-radius:8px;padding:10px}.tile b{display:block;font-size:20px}.flag{color:#ff8a80}
</style></head><body>
<h1>Usage, nemdata</h1><p class="muted">Private. From the request log, ${esc(r.from)} to ${esc(r.to)} (NEM time). Static files aren't in the log.</p>
<form method="get" action="/admin/usage"><label>From<input type="date" name="from" value="${esc(r.from)}"></label><label>To<input type="date" name="to" value="${esc(r.to)}"></label><button type="submit">Show</button></form>
<div class="tiles"><div class="tile"><b>${num(totals.calls)}</b>calls</div><div class="tile"><b>${num(totals.addresses)}</b>different addresses</div>
<div class="tile"><b>${num(totals.refused)}</b>refused (429)</div><div class="tile${totals.mcp_refused ? " flag" : ""}"><b>${num(totals.mcp_refused)}</b>MCP refused</div>
<div class="tile"><b>${num(totals.ai_calls)}</b>AI calls · US$0.00 of the US$10 cap</div></div>
<p class="muted">AI: Make a chart's AI isn't switched on yet, so there are no AI calls or spend to show.</p>
${sections.join("\n")}
</body></html>`;
  return new Response(request.method === "HEAD" ? null : html, { headers: { ...HEADERS, "Content-Type": "text/html; charset=utf-8" } });
}
