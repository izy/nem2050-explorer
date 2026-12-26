// Alert emails. The outside check (scripts/monitor.py, the monitor workflow) opens a GitHub issue for each alert
// and then posts the alert here; this sends it as its own email from alerts@gencost2050.au through Cloudflare's
// email binding (ALERT_EMAIL, wrangler.jsonc) to the address in the private log database's settings table
// (alert_email_to), which must be a verified destination of the gencost2050.au Email Routing setup. The address
// is never in this repository. The GitHub issue stays the record; the email is how it's noticed.
//
// Only the monitor workflow can send: each post carries GitHub's own signed identity token for the run (OIDC, no
// stored secret), checked here: GitHub's signature, this address as the audience, the repository, the monitor
// workflow, the branch (main for the live site; dev for the development site, which sends test emails only) and
// the expiry. At most MAX_PER_HOUR emails an hour, so a fault can't flood the inbox. Each send is recorded in the
// log database's alert_emails table.
//
// The outside check itself can stop: the timer in the explorer's Worker that starts it, that timer's GitHub token and
// GitHub's own runners are shared with the morning data update and the daily watchdog, so all of them would stop together
// and none could say so. Each finished check therefore posts state "ran" here, and this Worker's own timer (outsideCheck,
// every 5 minutes) sends one email if none has come for QUIET_MINUTES, and another once they come again.

export const ALERT_EMAIL_PATH = "/health/alert-email";
export const FROM = "alerts@gencost2050.au";
export const MAX_PER_HOUR = 30;
export const QUIET_MINUTES = 45;  // checks are 10 minutes apart; the longest gap in 500 of them was 20 minutes
const RAN = "outside_check_ran", QUIET = "outside_check_quiet";  // settings keys, with _dev after them on the development site
const ISSUER = "https://token.actions.githubusercontent.com";
const REPO = "izy/nem2050-explorer";
const WORKFLOW = `${REPO}/.github/workflows/monitor.yml@`;
const STATES = ["alert", "cleared", "test"];

let jwks = { at: 0, keys: [] };
const dec = (s) => { const b = s.replace(/-/g, "+").replace(/_/g, "/"); return atob(b + "=".repeat((4 - (b.length % 4)) % 4)); };
const bytes = (s) => Uint8Array.from(dec(s), (c) => c.charCodeAt(0));

async function githubKeys(now, refresh, fetcher) {
  if (!refresh && now - jwks.at < 3600e3 && jwks.keys.length) return jwks.keys;
  const r = await fetcher(`${ISSUER}/.well-known/jwks`);
  if (!r.ok) throw new Error(`GitHub's keys: HTTP ${r.status}`);
  jwks = { at: now, keys: (await r.json()).keys || [] };
  return jwks.keys;
}
export function forgetKeys() { jwks = { at: 0, keys: [] }; }

// Whether the token is GitHub's, for this address, from the monitor workflow on the allowed branch. { ok, why, ref }.
export async function verifyRun(token, { audience, refs, now = Date.now(), fetcher = fetch, keys = null }) {
  const parts = String(token || "").split(".");
  if (parts.length !== 3) return { ok: false, why: "no token" };
  let header, p;
  try { header = JSON.parse(dec(parts[0])); p = JSON.parse(dec(parts[1])); } catch { return { ok: false, why: "malformed" }; }
  if (header.alg !== "RS256") return { ok: false, why: "algorithm" };
  let list;
  try { list = keys || (await githubKeys(now, false, fetcher)); } catch { return { ok: false, why: "keys" }; }
  let jwk = list.find((k) => k.kid === header.kid);
  if (!jwk && !keys) { try { list = await githubKeys(now, true, fetcher); } catch { return { ok: false, why: "keys" }; } jwk = list.find((k) => k.kid === header.kid); }
  if (!jwk) return { ok: false, why: "unknown key" };
  let valid = false;
  try {
    const key = await crypto.subtle.importKey("jwk", { kty: jwk.kty, n: jwk.n, e: jwk.e, alg: "RS256", ext: true }, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    valid = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, bytes(parts[2]), new TextEncoder().encode(`${parts[0]}.${parts[1]}`));
  } catch { valid = false; }
  if (!valid) return { ok: false, why: "signature" };
  if (p.iss !== ISSUER) return { ok: false, why: "issuer" };
  if (!(Array.isArray(p.aud) ? p.aud : [p.aud]).includes(audience)) return { ok: false, why: "audience" };
  const t = now / 1000;
  if (typeof p.exp !== "number" || p.exp < t) return { ok: false, why: "expired" };
  if (typeof p.nbf === "number" && p.nbf > t + 60) return { ok: false, why: "not yet valid" };
  if (p.repository !== REPO) return { ok: false, why: "repository" };
  if (!refs.includes(p.ref) || p.workflow_ref !== `${WORKFLOW}${p.ref}`) return { ok: false, why: "workflow" };
  return { ok: true, ref: p.ref };
}

const nemWords = (ms) => {
  const d = new Date(ms + 10 * 3600e3);
  const h = d.getUTCHours(), m = String(d.getUTCMinutes()).padStart(2, "0");
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  return `${h % 12 || 12}:${m} ${h < 12 ? "am" : "pm"}, ${d.getUTCDate()} ${months[d.getUTCMonth()]} ${d.getUTCFullYear()} Brisbane time`;
};
const line = (v, n) => String(v == null ? "" : v).replace(/[\r\n]+/g, " ").trim().slice(0, n);

// The email for an alert: { subject, text }. dev marks the development site's test.
export function message(a, { dev = false, now = Date.now() } = {}) {
  const title = line(a.title, 150), issue = Number.isInteger(a.issue) ? a.issue : null;
  const subject = a.state === "cleared" ? `Fixed: gencost2050.au: "${title}" is over`
    : a.state === "test" ? `TEST ALERT${dev ? " (development site)" : ""}: gencost2050.au: ${title}`
    : `ALERT: gencost2050.au: ${title}`;
  const when = nemWords(now);
  const blocks = [
    [a.state === "test" ? "This is a test of the alert email. Nothing is wrong." : ""],
    [a.state === "cleared" ? `It's fixed, and there's nothing to do. This was the fault: ${title}.` : `What's wrong: ${title}.`, line(a.text, 1000)],
    [`${a.state === "cleared" ? "Fixed at" : "When"}: ${when}.`, a.page ? `Look: ${line(a.page, 300)}` : "",
      issue ? `GitHub issue #${issue}: ${line(a.issue_url, 300) || `https://github.com/${REPO}/issues/${issue}`}` : ""],
    [a.own ? "Sent by nemdata.gencost2050.au itself, not the outside check." : "Sent by the outside check (the monitor workflow) through nemdata.gencost2050.au."],
  ];
  const text = blocks.map((b) => b.filter(Boolean).join("\n")).filter(Boolean).join("\n\n") + "\n";
  return { subject, text };
}

const json = (status, body) => new Response(JSON.stringify(body) + "\n", { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow" } });

// Sends one alert's email, or one already written (a.mail), and records it: [status, what happened].
export async function deliver(env, a, { dev, now }) {
  if (!env.ALERT_EMAIL || !env.LOG) return [503, { error: "email not set up" }];
  const to = await env.LOG.prepare("SELECT value FROM settings WHERE key = 'alert_email_to'").first("value");
  if (!to) return [503, { error: "no address to send to" }];
  const hour = new Date(now - 3600e3).toISOString();
  const sent = await env.LOG.prepare("SELECT COUNT(*) AS n FROM alert_emails WHERE ts >= ?1 AND ok = 1").bind(hour).first("n");
  if (sent >= MAX_PER_HOUR) return [429, { error: `already ${sent} alert emails in the last hour` }];
  const m = a.mail || message(a, { dev, now });
  let ok = 1, error = null, id = null;
  try {
    const r = await env.ALERT_EMAIL.send({ from: { email: FROM, name: "gencost2050.au alerts" }, to, subject: m.subject, text: m.text });
    id = (r && r.messageId) || null;
  } catch (e) { ok = 0; error = line(`${(e && e.code) || ""} ${(e && e.message) || e}`, 300); }
  try {
    await env.LOG.prepare("INSERT INTO alert_emails (ts, env, state, kind, issue, subject, ok, error) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8)")
      .bind(new Date(now).toISOString(), dev ? "dev" : null, a.state, line(a.kind, 40) || null, Number.isInteger(a.issue) ? a.issue : null, m.subject, ok, error).run();
  } catch { /* the record never stops the email */ }
  return ok ? [200, { sent: true, subject: m.subject, id }] : [502, { sent: false, error }];
}

const setting = (env, key) => env.LOG.prepare("SELECT value FROM settings WHERE key = ?1").bind(key).first("value");
const keep = (env, key, value, now) => env.LOG.prepare("INSERT INTO settings (key, value, added) VALUES (?1, ?2, ?3) ON CONFLICT (key) DO UPDATE SET value = excluded.value, added = excluded.added")
  .bind(key, value, new Date(now).toISOString()).run();

// Whether the outside check still runs, from this Worker's own timer: one email when none has finished for QUIET_MINUTES,
// one when they start again. A failed send is tried again at the next run. test sends the email as a test, whenever the
// last check was, and changes nothing. Returns what it sent, or null.
export async function outsideCheck(env, now = Date.now(), { dev = false, test = false } = {}) {
  if (!env.LOG) return null;
  const tag = dev ? "_dev" : "", ran = await setting(env, RAN + tag), quiet = await setting(env, QUIET + tag);
  if (!ran && !test) return null;  // none has ever reported
  const late = !ran || now - Date.parse(ran) > QUIET_MINUTES * 60e3;
  if (!test && late === Boolean(quiet)) return null;
  const last = ran ? `The last one finished at ${nemWords(Date.parse(ran))}.` : "None has reported yet.";
  const a = { state: test ? "test" : late ? "alert" : "cleared", kind: "outside_check", title: "The outside check has stopped", own: true,
    text: test || late ? `It should run every 10 minutes. ${last} Until it runs again, no other alert can be sent. The same timer starts the morning data update, so that may have stopped too. `
      + "Look first at GitHub's own status, then at the explorer Worker's timers and its GitHub token (GH_AEMO_DISPATCH_TOKEN)." : last,
    page: `https://github.com/${REPO}/actions/workflows/monitor.yml` };
  const [status, body] = await deliver(env, a, { dev, now });
  if (status === 200 && !test) {
    if (late) await keep(env, QUIET + tag, new Date(now).toISOString(), now);
    else await env.LOG.prepare("DELETE FROM settings WHERE key = ?1").bind(QUIET + tag).run();
  }
  return { state: a.state, status, ...body };
}

// POST /health/alert-email from the monitor workflow: { state: alert|cleared|test, kind, title, text, page, issue, issue_url },
// or { state: ran } once a check has finished.
export async function serveAlertEmail(request, env, { dev = false, now = Date.now(), fetcher = fetch, keys = null, dailyUsage = null } = {}) {
  if (request.method !== "POST") return json(405, { error: "POST only" });
  const url = new URL(request.url);
  const token = (request.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
  const v = await verifyRun(token, { audience: `${url.origin}${ALERT_EMAIL_PATH}`, refs: dev ? ["refs/heads/dev"] : ["refs/heads/main"], now, fetcher, keys });
  if (!v.ok) return json(403, { error: `not allowed: ${v.why}` });
  const text = await request.text();
  if (text.length > 8192) return json(413, { error: "too large" });
  let a;
  try { a = JSON.parse(text); } catch { return json(400, { error: "not JSON" }); }
  if (a && a.state === "ran") {
    if (!env.LOG) return json(503, { error: "nowhere to note it" });
    await keep(env, dev ? `${RAN}_dev` : RAN, new Date(now).toISOString(), now);
    return json(200, { noted: true });
  }
  if (!a || !STATES.includes(a.state) || !a.title) return json(400, { error: "needs state (alert, cleared or test) and title, or state ran" });
  if (dev && a.state !== "test") return json(403, { error: "the development site sends test emails only" });
  if (a.state === "test" && a.kind === "outside_check") {
    const r = await outsideCheck(env, now, { dev, test: true });
    return r ? json(r.status, r) : json(503, { error: "email not set up" });
  }
  if (a.state === "test" && a.kind === "daily_usage" && dailyUsage) {
    const r = await dailyUsage(env, now, { dev, test: true });
    return r ? json(r.status, r) : json(503, { error: "email not set up" });
  }
  return json(...await deliver(env, a, { dev, now }));
}
