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

import { capUsd } from "./budget.js";
import { TAGGED, TAGGED_SLIM, summary } from "./sources.js";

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

// The sections: each a query over the range (src/sources.js TAGGED: every row with who it came from) and the columns it
// shows. Real visitors and AI services first; our own traffic (tests, checks, our addresses) in its own sections.
const T = `(${TAGGED}) t`;
const NOT_OURS = "who <> 'ours'";
const SOURCE = "CASE who WHEN 'ai' THEN via WHEN 'search' THEN 'search engine' WHEN 'scanner' THEN 'scanner' WHEN 'program' THEN 'program (cloud or hosting)' ELSE 'visitor' END";
const SECTIONS = [
  ["sources", "Who it came from (not ours)", `SELECT ${SOURCE} AS source, COUNT(*) AS calls, SUM(route = 'page') AS pages, SUM(route = 'data') AS data_files, SUM(route = 'mcp') AS mcp, COUNT(DISTINCT ip) AS addresses, coalesce(SUM(bytes), 0) AS bytes, max(network) AS a_network, max(user_agent) AS a_user_agent FROM ${T} WHERE ${NOT_OURS} GROUP BY source ORDER BY calls DESC`],
  ["days", "Calls by day (not ours)", `SELECT date(ts, '+10 hours') AS day, SUM(route = 'page') AS pages, SUM(route = 'data') AS data_files, SUM(route = 'mcp') AS mcp, SUM(route = 'chart') AS chart_records, COUNT(DISTINCT ip) AS addresses, SUM(status = 429) AS refused, SUM(status >= 500) AS errors, coalesce(SUM(bytes), 0) AS bytes FROM ${T} WHERE ${NOT_OURS} GROUP BY day ORDER BY day`],
  ["hours", "Calls by hour of day, NEM time (not ours)", `SELECT CAST(strftime('%H', ts, '+10 hours') AS INTEGER) AS hour, COUNT(*) AS calls, SUM(route = 'page') AS pages, SUM(route = 'data') AS data_files, SUM(route = 'mcp') AS mcp FROM ${T} WHERE ${NOT_OURS} GROUP BY hour ORDER BY hour`],
  ["pages", "Pages (not ours)", `SELECT path, COUNT(*) AS views, COUNT(DISTINCT ip) AS addresses, SUM(who = 'visitor') AS by_visitors FROM ${T} WHERE ${NOT_OURS} AND route = 'page' GROUP BY path ORDER BY views DESC LIMIT 50`],
  ["data", "Data files (not ours)", `SELECT path, COUNT(*) AS requests, COUNT(DISTINCT ip) AS addresses, SUM(status = 404) AS not_found, coalesce(SUM(bytes), 0) AS bytes FROM ${T} WHERE ${NOT_OURS} AND route = 'data' GROUP BY path ORDER BY requests DESC LIMIT 50`],
  ["tools", "AI connection tools (not ours)", `SELECT coalesce(via, 'not named') AS via, coalesce(tool, '(none)') AS tool, COUNT(*) AS calls, COUNT(DISTINCT ip) AS addresses, SUM(outcome = 'refused') AS refused, SUM(outcome = 'tool_error') AS tool_errors, SUM(outcome = 'error') AS errors FROM ${T} WHERE ${NOT_OURS} AND route = 'mcp' GROUP BY via, tool ORDER BY calls DESC`],
  // Every question, ours included and marked: what people ask shows how to improve the page.
  ["questions", "Make a chart questions (everyone; ours marked)", `SELECT ts, question, reading, changed, ai, coalesce(via, '') AS via, country, city, CASE WHEN who = 'ours' THEN coalesce(ours_label, 'ours') ELSE '' END AS ours FROM ${T} WHERE route = 'chart' ORDER BY ts DESC LIMIT 500`],
  ["addresses", "Busiest addresses (not ours)", `SELECT ${SOURCE} AS source, ip AS address, max(network) AS network, max(country) AS country, max(city) AS city, COUNT(*) AS calls, SUM(route = 'mcp') AS mcp, SUM(status = 429) AS refused, min(ts) AS first, max(ts) AS last FROM ${T} WHERE ${NOT_OURS} GROUP BY ip ORDER BY calls DESC LIMIT 40`],
  ["errors", "Errors and refusals (not ours)", `SELECT status, outcome, route, path, ${SOURCE} AS source, COUNT(*) AS calls, max(ts) AS last FROM ${T} WHERE ${NOT_OURS} AND (status >= 400 OR outcome = 'tool_error') GROUP BY status, outcome, route, path, source ORDER BY calls DESC LIMIT 60`],
  ["networks", "Networks (not ours)", `SELECT coalesce(network, '?') AS network, asn, ${SOURCE} AS source, COUNT(*) AS calls, COUNT(DISTINCT ip) AS addresses FROM ${T} WHERE ${NOT_OURS} GROUP BY network, asn, source ORDER BY calls DESC LIMIT 40`],
  ["clients", "AI connection clients by user agent (not ours)", `SELECT coalesce(via, 'not named') AS via, coalesce(user_agent, '(none)') AS user_agent, COUNT(*) AS calls, COUNT(DISTINCT ip) AS addresses FROM ${T} WHERE ${NOT_OURS} AND route = 'mcp' GROUP BY via, user_agent ORDER BY calls DESC LIMIT 40`],
  ["countries", "Countries (not ours)", `SELECT coalesce(country, '?') AS country, COUNT(*) AS calls, COUNT(DISTINCT ip) AS addresses FROM ${T} WHERE ${NOT_OURS} GROUP BY country ORDER BY calls DESC LIMIT 40`],
  // Every uncaught error, ours included (src/index.js failed and cronFailed): what threw, where and when.
  ["exceptions", "Uncaught errors, and runs Cloudflare cut off (everyone; requests and timer jobs)", `SELECT ts AS last, route, method, path, coalesce(env, '') AS env, coalesce(tool || ': ', '') || coalesce(error, '') AS error FROM requests WHERE ts >= ?1 AND ts < ?2 AND outcome IN ('exception', 'cut_off') ORDER BY ts DESC LIMIT 100`],
  ["ours", "Our own traffic: tests, checks and our addresses", `SELECT coalesce(ours_label, '?') AS which, coalesce(via, '') AS via, COUNT(*) AS calls, SUM(route = 'page') AS pages, SUM(route = 'data') AS data_files, SUM(route = 'mcp') AS mcp, COUNT(DISTINCT ip) AS addresses, coalesce(SUM(bytes), 0) AS bytes, min(ts) AS first, max(ts) AS last FROM ${T} WHERE who = 'ours' GROUP BY which, via ORDER BY calls DESC`],
];

// The columns a section's query gives, from its SELECT list (each "expr AS name", or a bare column).
export function columns(sql) {
  const body = sql.replace(/^\s*SELECT\s+/i, "");
  let depth = 0, quoted = false, start = 0, end = body.length;
  const parts = [];
  for (let i = 0; i < body.length; i += 1) {
    const c = body[i];
    if (c === "'") quoted = !quoted;
    if (quoted) continue;
    if (c === "(") depth += 1;
    else if (c === ")") depth -= 1;
    else if (depth === 0 && c === ",") { parts.push(body.slice(start, i)); start = i + 1; }
    else if (depth === 0 && /^\sFROM\s/i.test(body.slice(i, i + 6))) { end = i; break; }
  }
  parts.push(body.slice(start, end));
  return parts.map((x) => { const m = x.trim().match(/(?:\bAS\s+)?([A-Za-z_][A-Za-z0-9_]*)$/i); return m[1]; });
}

// The whole page's sections in one statement: each row of the range tagged once (a materialized CTE), then each
// section worked out from that, as a JSON array per section. Separate queries tagged every row once per section,
// about 14 million rows read per page load, which could overload the database ("too many resources consumed").
// One row, a column per section (not a UNION, which D1 limits to a few terms).
export const PAGE_SQL = `WITH t AS MATERIALIZED (${TAGGED_SLIM}) SELECT ` + SECTIONS.map(([k, , sql]) =>
  `(SELECT json_group_array(json_object(${columns(sql).map((c) => `'${c}', ${c}`).join(", ")})) FROM (${sql.replace(T, "t")})) AS ${k}`).join(", ");

// Once more after a short wait if the database says it's busy or overloaded (D1's advice for those errors).
export async function retried(job, wait = 750) {
  try { return await job(); } catch (e) {
    if (!/overloaded|busy|reset|network connection lost|transient/i.test(String((e && e.message) || e))) throw e;
    await new Promise((ok) => setTimeout(ok, wait));
    return job();
  }
}

async function pageRows(env, from, to) {
  const r = await retried(() => env.LOG.prepare(PAGE_SQL).bind(from, to).all());
  const row = ((r && r.results) || [])[0] || {};
  return Object.fromEntries(SECTIONS.map(([k]) => [k, JSON.parse(row[k] || "[]")]));
}

async function rows(env, sql, from, to) {
  const r = await env.LOG.prepare(sql).bind(from, to).all();
  return (r && r.results) || [];
}

function range(url, now) {
  const today = nemDay(now);
  let to = url.searchParams.get("to"), from = url.searchParams.get("from");
  if (!isDay(to)) to = today;
  if (!isDay(from)) from = to;   // opened with no dates: today alone, NEM time
  if (from > to) [from, to] = [to, from];
  // NEM days as UTC instants: a NEM day starts at 14:00 UTC the day before.
  const start = new Date(Date.parse(`${from}T00:00:00Z`) - 10 * 3600e3).toISOString();
  const end = new Date(Date.parse(`${to}T00:00:00Z`) + DAY - 10 * 3600e3).toISOString();
  return { from, to, start, end };
}

function shape(key, list) {
  if (key === "questions") return list.map((r) => ({ time: nemTime(r.ts), question: r.question, read_as: readAs(r.reading), changed: r.changed ? "yes" : "", ai: r.ai ? "yes" : "", ours: r.ours ? `yes (${r.ours})` : "", place: r.via || [r.city, r.country].filter(Boolean).join(", ") }));
  if (key === "addresses" || key === "ours") return list.map((r) => ({ ...r, first: nemTime(r.first), last: nemTime(r.last) }));
  if (key === "errors" || key === "exceptions") return list.map((r) => ({ ...r, last: nemTime(r.last) }));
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

const mb = (b) => `${(Number(b || 0) / 1e6).toLocaleString("en-AU", { maximumFractionDigits: 1 })} MB`;
// The last 24 hours at a glance (src/sources.js summary): real visitors first, then AI services, then ours.
function summaryBlock(d, spend, now) {
  const ai = d.ai_services || [];
  const tile = (n, words, flag) => `<div class="tile${flag ? " flag" : ""}"><b>${n}</b>${esc(words)}</div>`;
  const aiRows = ai.length ? ai.map((a) => `<tr><td>${esc(a.via)}</td><td>${num(a.addresses)}</td><td>${num(a.tool_calls)}</td><td>${num(a.files)}</td><td>${num(a.calls)}</td><td>${mb(a.bytes)}</td></tr>`).join("")
    : '<tr><td colspan="6" class="muted">None in the last 24 hours.</td></tr>';
  return `<h2>Last 24 hours</h2>
<div class="tiles">${tile(num(d.visitors), "real visitors (addresses)")}${tile(num(d.visitor_pages), "pages they opened")}${tile(num(d.programs), "programs, on cloud and hosting networks (addresses)")}${tile(num(ai.reduce((n, a) => n + a.addresses, 0)), "AI service addresses")}
${tile(num(d.chart.asked), "Make a chart questions")}${tile(num(d.chart.misread), "misread (changed after, or no measure)", d.chart.misread)}${tile(num(d.chart.refused), "refused")}
${tile(num(d.errors_5xx), "server errors (5xx)", d.errors_5xx)}${tile(num(d.tool_errors), "AI tool errors", d.tool_errors)}${tile(num(d.refused), "refused (429)")}${tile(num(d.not_found), "not found (404)")}
${tile(mb(d.bytes_sent), "sent, not counting ours")}${tile(`US$${Number(spend.usd || 0).toFixed(2)}`, `AI spend this month, of the US$${capUsd(now)} cap (${num(spend.calls)} calls)`, Number(spend.usd || 0) >= capUsd(now) / 2)}</div>
<p class="muted">Real visitors are browsers on home, work and phone networks. Programs opened ${num(d.program_pages)} pages in ${num(d.program_calls)} requests; a person using a VPN can be counted there. Also: ${num(d.scanners)} scanner addresses (${num(d.scanner_calls)} requests), ${num(d.search_calls)} search engine requests; ours: ${num(d.our_calls)} requests from ${num(d.our_addresses)} addresses (tests, checks and our addresses, in their own section at the end).</p>
<h2>AI services, last 24 hours</h2><div class="wrap"><table><thead><tr><th scope="col">service</th><th scope="col">addresses</th><th scope="col">tool calls</th><th scope="col">data files</th><th scope="col">all requests</th><th scope="col">sent</th></tr></thead><tbody>${aiRows}</tbody></table></div>`;
}
function dailyTable(list) {
  if (!list.length) return '<h2>Daily summaries</h2><p class="muted">The first is written at about 6:50 am NEM time.</p>';
  const rowsHtml = list.map((x) => { let d = {}; try { d = JSON.parse(x.json); } catch { d = {}; } const c = d.chart || {};
    const ai = (d.ai_services || []).map((a) => `${a.via.replace(/^via /, "")} ${num(a.addresses)}`).join(", ") || "none";
    return `<tr><td>${esc(x.day)}</td><td>${num(d.visitors)}</td><td>${d.programs == null ? "–" : num(d.programs)}</td><td>${esc(ai)}</td><td>${num(c.asked)} / ${num(c.misread)} / ${num(c.refused)}</td><td>${num(d.errors_5xx)} / ${num(d.tool_errors)} / ${num(d.refused)}</td><td>${mb(d.bytes_sent)}</td></tr>`; }).join("");
  return `<h2>Daily summaries (NEM days)</h2><div class="wrap"><table><thead><tr><th scope="col">day</th><th scope="col">real visitors</th><th scope="col">programs</th><th scope="col">AI services (addresses)</th><th scope="col">chart questions / misread / refused</th><th scope="col">5xx / tool errors / 429</th><th scope="col">sent</th></tr></thead><tbody>${rowsHtml}</tbody></table></div>`;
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

  // Each part on its own: a query that fails shows as such, and the rest of the page still comes.
  const got = {}, broke = {};
  try {
    const all = await pageRows(env, r.start, r.end);
    for (const [k] of SECTIONS) got[k] = shape(k, all[k] || []);
  } catch (e) {
    for (const [k] of SECTIONS) { got[k] = []; broke[k] = String((e && e.message) || e).slice(0, 200); }
  }
  let day = null, daily = [];
  try { day = await retried(() => summary(env, new Date(now - DAY).toISOString(), new Date(now).toISOString())); } catch (e) { broke.summary = String((e && e.message) || e).slice(0, 200); }
  try { daily = ((await env.LOG.prepare("SELECT day, json FROM daily_summary ORDER BY day DESC LIMIT 14").all()) || {}).results || []; } catch (e) { broke.daily = String((e && e.message) || e).slice(0, 200); }
  const month = nemDay(now).slice(0, 7);
  let spend = { usd: 0, calls: 0 };
  try { spend = (await env.LOG.prepare("SELECT usd, calls FROM ai_spend WHERE month = ?1").bind(month).first()) || spend; } catch { /* no table yet */ }
  const qs = got.questions || [];
  const theirs = qs.filter((x) => !x.ours);
  const asked = theirs.filter((x) => !x.changed).length, changed = theirs.filter((x) => x.changed).length;
  const refusedQ = theirs.filter((x) => x.read_as.startsWith("refused")).length;
  const misses = theirs.filter((x) => x.changed || x.read_as === "refused: no measure");
  const failedNote = (k, title) => `<section><h2>${esc(title)}</h2><p class="flag">Couldn't load this part: ${esc(broke[k])}</p></section>`;
  const sections = SECTIONS.map(([k, title]) => {
    if (broke[k]) return failedNote(k, title);
    if (k !== "questions") return table(k, title, got[k], q);
    const lead = `<p>Not ours: ${num(asked)} questions read; ${num(changed)} changed by the visitor afterwards; ${num(refusedQ)} refused (outside the NEM, something the page can't chart, or no measure). `
      + `The rules' misses (changed afterwards, or no measure found): ${num(misses.length)}. Ours, also listed below: ${num(qs.length - theirs.length)}.</p>`;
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
<h1>Usage, nemdata</h1><p class="muted">Private. From the request log. Real visitors and AI services first; our own tests, checks and addresses are kept apart. Static files aren't in the log.</p>
${day ? summaryBlock(day, spend, now) : failedNote("summary", "Last 24 hours")}
${broke.daily ? failedNote("daily", "Daily summaries") : dailyTable(daily)}
<h2>By range: ${esc(r.from)} to ${esc(r.to)} (NEM time)</h2>
<form method="get" action="/admin/usage"><label>From<input type="date" name="from" value="${esc(r.from)}"></label><label>To<input type="date" name="to" value="${esc(r.to)}"></label><button type="submit">Show</button></form>
${sections.join("\n")}
</body></html>`;
  return new Response(request.method === "HEAD" ? null : html, { headers: { ...HEADERS, "Content-Type": "text/html; charset=utf-8" } });
}
