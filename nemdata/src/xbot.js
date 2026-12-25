// The data service's X account, @NEMdata: answers posts that tag it, from this server's own tools (src/bot.js).
//
// Every two minutes it asks X for new posts that mention the account, writes a reply to each and keeps it as a draft on
// the private page /admin/x, where a person sends, changes or skips it; or, once switched to automatic there, sends it.
// It only ever answers people who wrote to it, once each, and never anyone who has asked it to stop. It keeps the
// question, the username and the reply, and nothing else about the person; the post they were answering is kept only
// until the draft is dealt with.
//
// The account is connected once, from that page, with X's own sign-in (OAuth 2.0 with PKCE). The app's ID and secret are
// Worker secrets (X_CLIENT_ID, X_CLIENT_SECRET), and the tokens X gives are kept encrypted with them in the private
// database. Without all of that nothing here runs.

import { verifyAccess } from "./admin.js";
import { deliver } from "./alertmail.js";
import { answerQuestion, BOT_MODEL, modelInput, READER_MODEL, tidy, usd, X_LIMIT } from "./bot.js";
import { runTool } from "./mcp.js";

export const X_PATH = "/admin/x";
export const X_CRON = "1-59/2 * * * *";
export const ACCOUNT = "NEMdata";
export const SCOPES = "tweet.read tweet.write users.read media.write offline.access";
export const A_DAY_EACH = 20;    // answers to one person in 24 hours, so one can't use up the credit
const A_RUN = 3;                 // questions answered in one run
const API = "https://api.x.com/2";
const SITE = "https://nemdata.gencost2050.au";
export const CALLBACK = `${SITE}${X_PATH}/callback`;

// ---- What it keeps ----
let made = false;
export function resetForTests() { made = false; }
async function tables(db) {
  if (made) return;
  await db.prepare("CREATE TABLE IF NOT EXISTS xbot_state (key TEXT PRIMARY KEY, value TEXT, at INTEGER NOT NULL)").run();
  await db.prepare("CREATE TABLE IF NOT EXISTS xbot_posts (id TEXT PRIMARY KEY, username TEXT NOT NULL, question TEXT NOT NULL, context TEXT, conversation TEXT, posted TEXT, status TEXT NOT NULL, reply TEXT, why TEXT, reply_id TEXT, usd REAL NOT NULL DEFAULT 0, tries INTEGER NOT NULL DEFAULT 0, at INTEGER NOT NULL)").run();
  await db.prepare("CREATE TABLE IF NOT EXISTS xbot_stopped (username TEXT PRIMARY KEY, at INTEGER NOT NULL)").run();
  // Added after the first tables were made.
  await db.prepare("ALTER TABLE xbot_posts ADD COLUMN chart TEXT").run().catch(() => {});
  made = true;
}
const get = (db, key) => db.prepare("SELECT value FROM xbot_state WHERE key = ?1").bind(key).first("value");
const put = (db, key, value, now) => db.prepare("INSERT INTO xbot_state (key, value, at) VALUES (?1, ?2, ?3) ON CONFLICT (key) DO UPDATE SET value = excluded.value, at = excluded.at").bind(key, value, now).run();
const drop = (db, key) => db.prepare("DELETE FROM xbot_state WHERE key = ?1").bind(key).run();
const changed = (r) => ((r && r.meta && r.meta.changes) || 0) > 0;

const b64 = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes)));
const b64url = (bytes) => b64(bytes).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const sha = (text) => crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
const sealKey = async (env) => crypto.subtle.importKey("raw", await sha(`nemdata xbot ${env.X_CLIENT_SECRET.trim()}`), "AES-GCM", false, ["encrypt", "decrypt"]);
async function seal(env, value) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  return `${b64(iv)}.${b64(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, await sealKey(env), new TextEncoder().encode(JSON.stringify(value))))}`;
}
async function unseal(env, text) {
  if (!text) return null;
  try { const [iv, body] = text.split("."); return JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64(iv) }, await sealKey(env), unb64(body)))); } catch { return null; }
}
export const hasKeys = (env) => !!((env.X_CLIENT_ID || "").trim() && (env.X_CLIENT_SECRET || "").trim());

// ---- X ----
class XError extends Error { constructor(what, status, detail) { super(`${what}: ${status ? `HTTP ${status}` : "no answer"}${detail ? `, ${detail}` : ""}`); this.status = status; } }
const detailOf = (j) => String((j && (j.detail || j.error_description || j.title || j.error || (j.errors && j.errors[0] && (j.errors[0].message || j.errors[0].detail)))) || "").slice(0, 200);

async function tokenRequest(env, fields) {
  const id = env.X_CLIENT_ID.trim(), secret = env.X_CLIENT_SECRET.trim();
  const r = await fetch(`${API}/oauth2/token`, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded", Authorization: `Basic ${btoa(`${encodeURIComponent(id)}:${encodeURIComponent(secret)}`)}` },
    body: new URLSearchParams(fields).toString() });
  const j = await r.json().catch(() => null);
  if (!r.ok || !j || !j.access_token) throw new XError("X's sign-in", r.status, detailOf(j));
  return j;
}
const kept = (j, old, now) => ({ access: j.access_token, refresh: j.refresh_token || (old && old.refresh) || null, until: now + ((j.expires_in || 7200) * 1000) });

// The access token, renewed when it has under ten minutes left (they last two hours). Only one run renews at a time,
// since X may cancel the old renewal token when it gives a new one.
async function accessToken(env, now, force = false) {
  const db = env.LOG;
  for (let go = 0; go < 4; go++) {
    const t = await unseal(env, await get(db, "tokens"));
    if (!t) return null;
    if (!(force && go === 0) && t.until - now > 600e3) return t.access;
    if (!t.refresh) return t.until > now ? t.access : null;
    await db.prepare("INSERT OR IGNORE INTO xbot_state (key, value, at) VALUES ('renewing', '', 0)").run();
    if (changed(await db.prepare("UPDATE xbot_state SET at = ?1 WHERE key = 'renewing' AND at < ?2").bind(now, now - 30e3).run())) {
      const next = kept(await tokenRequest(env, { grant_type: "refresh_token", refresh_token: t.refresh }), t, now);
      await put(db, "tokens", await seal(env, next), now);
      await db.prepare("UPDATE xbot_state SET at = 0 WHERE key = 'renewing'").run();
      return next.access;
    }
    await new Promise((ok) => setTimeout(ok, 1500));
  }
  throw new XError("X's sign-in", 0, "another run is renewing it");
}

async function x(env, now, path, init = {}, retried = false) {
  const token = await accessToken(env, now, retried);
  if (!token) throw new XError("Not connected to X", 401, "");
  const r = await fetch(`${API}${path}`, { ...init, headers: { Authorization: `Bearer ${token}`, ...(typeof init.body === "string" ? { "Content-Type": "application/json" } : {}) } });
  if (r.status === 401 && !retried) return x(env, now, path, init, true);
  const j = await r.json().catch(() => null);
  if (!r.ok) throw new XError(init.what || (init.method === "POST" ? "Sending the reply" : "Reading X"), r.status, detailOf(j));
  return j;
}

// ---- New posts ----
const STOP = /^\W*(stop|stop it|unsubscribe|opt ?out|go away|leave me alone|(please )?(stop|don'?t) (reply|replying|messag|tag)\w*.*)\W*$/i;
const bare = (text) => String(text || "").replace(/https?:\/\/\S+/g, " ").replace(/(^|\s)@\w{1,15}/g, " ").replace(/\s+/g, " ").trim();

async function collect(env, now) {
  const db = env.LOG, me = await get(db, "me"), since = await get(db, "since");
  let next = null, newest = null;
  for (let page = 0; page < 5; page++) {
    const q = new URLSearchParams({ max_results: "50", expansions: "author_id,referenced_tweets.id", "user.fields": "username",
      "tweet.fields": "author_id,conversation_id,created_at,in_reply_to_user_id,note_tweet,referenced_tweets",
      ...(since ? { since_id: since } : { start_time: await get(db, "connected") }), ...(next ? { pagination_token: next } : {}) });
    const j = await x(env, now, `/users/${me}/mentions?${q}`);
    const names = new Map((((j || {}).includes || {}).users || []).map((u) => [u.id, u.username]));
    const others = new Map((((j || {}).includes || {}).tweets || []).map((t) => [t.id, t]));
    for (const t of (j && j.data) || []) {
      const username = names.get(t.author_id), text = (t.note_tweet && t.note_tweet.text) || t.text;
      if (t.author_id === me || !username || (t.referenced_tweets || []).some((r) => r.type === "retweeted")) continue;
      const to = (t.referenced_tweets || []).find((r) => r.type === "replied_to" || r.type === "quoted"), parent = to && others.get(to.id);
      // In a thread it's already in, X tags it in everyone's replies to each other: only those written to it, or added to the asker's own post, are for it.
      const known = await db.prepare("SELECT 1 AS n FROM xbot_posts WHERE conversation = ?1 AND status = 'sent'").bind(t.conversation_id).first("n");
      const aside = known && t.in_reply_to_user_id && t.in_reply_to_user_id !== me && t.in_reply_to_user_id !== t.author_id;
      const stop = STOP.test(bare(text));
      if (stop) {   // from then on, and for anything of theirs not answered yet
        await db.prepare("INSERT OR IGNORE INTO xbot_stopped (username, at) VALUES (?1, ?2)").bind(username.toLowerCase(), now).run();
        await db.prepare("UPDATE xbot_posts SET status = 'stopped', context = NULL, reply = NULL WHERE lower(username) = ?1 AND status IN ('new', 'draft', 'failed')").bind(username.toLowerCase()).run();
      }
      const stopped = stop || await db.prepare("SELECT 1 AS n FROM xbot_stopped WHERE username = ?1").bind(username.toLowerCase()).first("n");
      const context = parent && parent.author_id !== me ? bare((parent.note_tweet && parent.note_tweet.text) || parent.text).slice(0, 400) : null;
      await db.prepare("INSERT OR IGNORE INTO xbot_posts (id, username, question, context, conversation, posted, status, why, at) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9)")
        .bind(t.id, username, text.slice(0, 1000), aside || stopped ? null : context, t.conversation_id, t.created_at || null, stopped ? "stopped" : aside ? "aside" : "new", stop ? "asked it to stop" : null, now).run();
    }
    if (!newest && j && j.meta && j.meta.newest_id) newest = j.meta.newest_id;
    next = j && j.meta && j.meta.next_token;
    if (!next) break;
  }
  if (newest) await put(db, "since", newest, now);
}

// ---- Replies ----
async function answer(env, row, ctx, now) {
  const post = row.context ? `${row.question}\n(They're answering this post: "${row.context}")` : row.question;
  const ai = async (messages, tools, model) => { const [input, options] = modelInput(model, messages, tools); return env.AI.run(model, input, options); };
  return answerQuestion(post, { ai, now, model: BOT_MODEL, reader: READER_MODEL, call: (name, args) => runTool(env, name, args, now, ctx) });
}

// A drawn chart as a picture X will take: its id there, good for a day.
async function picture(env, svg, now) {
  const png = await (env.toPng || (await import("./botpng.js")).toPng)(svg), form = new FormData();
  form.append("media", new Blob([png], { type: "image/png" }), "chart.png");
  form.append("media_category", "tweet_image");
  const j = await x(env, now, "/media/upload", { method: "POST", body: form, what: "Adding the chart" });
  if (!j || !j.data || !j.data.id) throw new XError("Adding the chart", 400, "X gave it no number");
  return j.data.id;
}

// Sends one reply. The row is claimed first, so it can't go twice; if X's answer never came, it's left for a person.
export async function send(env, id, text, now) {
  const db = env.LOG, reply = tidy(text);
  if (!reply || [...reply].length > X_LIMIT) return { ok: false, why: `It has ${[...reply].length} characters: X allows 1 to ${X_LIMIT}.` };
  if (/https?:\/\/|www\.|\b[\w-]+\.(com|au|org|net)\b/i.test(reply)) return { ok: false, why: "It has a link in it. X charges 20 cents for those: say \"link in bio\" instead." };
  if (!changed(await db.prepare("UPDATE xbot_posts SET status = 'sending', reply = ?2, at = ?3 WHERE id = ?1 AND status IN ('draft', 'failed')").bind(id, reply, now).run())) return { ok: false, why: "It's already been dealt with." };
  try {
    const svg = await db.prepare("SELECT chart FROM xbot_posts WHERE id = ?1").bind(id).first("chart");
    let media = null;
    if (svg) {
      try { media = await picture(env, svg, now); } catch (e) {   // nothing has gone yet
        const why = `${String(e.message || e).slice(0, 200)}${e.status === 403 || e.status === 401 ? ". Press Connect again so X lets it add pictures" : ""}`;
        await db.prepare("UPDATE xbot_posts SET status = 'draft', why = ?2, at = ?3 WHERE id = ?1").bind(id, `HTTP: ${why}`, now).run();
        return { ok: false, why };
      }
    }
    const j = await x(env, now, "/tweets", { method: "POST", body: JSON.stringify({ text: reply, reply: { in_reply_to_tweet_id: id }, ...(media ? { media: { media_ids: [media] } } : {}) }) });
    await db.prepare("UPDATE xbot_posts SET status = 'sent', reply_id = ?2, why = NULL, context = NULL, chart = NULL, at = ?3 WHERE id = ?1").bind(id, (j && j.data && j.data.id) || null, now).run();
    return { ok: true };
  } catch (e) {
    const sure = e instanceof XError && e.status >= 400 && e.status < 500, why = String(e.message).slice(0, 300);
    await db.prepare("UPDATE xbot_posts SET status = ?2, why = ?3, at = ?4 WHERE id = ?1").bind(id, sure ? "draft" : "unsure", sure ? why : `${why}. It may have gone: look on X before sending it again.`, now).run();
    return { ok: false, why };
  }
}

// An email about a fault, at most one every six hours for each kind; drafts waiting, at most one every ten minutes.
async function mail(env, kind, every, subject, text, now) {
  const last = await env.LOG.prepare("SELECT at FROM xbot_state WHERE key = ?1").bind(`mail:${kind}`).first("at");
  if (last && now - last < every) return false;
  const [status] = await deliver(env, { state: kind === "drafts" ? "x_draft" : "alert", kind: `x_${kind}`, mail: { subject, text: `${text}\n\n${SITE}${X_PATH}\n` } }, { dev: false, now });
  if (status === 200) await put(env.LOG, `mail:${kind}`, "", now);
  return status === 200;
}
const fault = (env, kind, title, text, now) => mail(env, kind, 6 * 3600e3, `ALERT: the X bot: ${title}`, text, now);

// The people it answers by itself while everyone else's replies wait.
const names = async (db) => ((await get(db, "auto_for")) || "").split(",").filter(Boolean);

export async function xbot(env, ctx, now = Date.now()) {
  if (!hasKeys(env) || !env.LOG) return "off";
  const db = env.LOG;
  await tables(db);
  if (!(await get(db, "tokens")) || (await get(db, "paused"))) return "off";
  try {
    await collect(env, now);
    await put(db, "read", "", now);
    await put(db, "misses", "0", now);
  } catch (e) {
    const misses = Number((await get(db, "misses")) || 0) + 1, why = String((e && e.message) || e).slice(0, 300);
    await put(db, "misses", String(misses), now);
    await put(db, "trouble", why, now);
    if (misses >= 3) {
      const [title, text] = e.status === 401 || e.status === 400 ? ["it has to be connected again", `X no longer accepts the bot's sign-in (${why}). Press Connect on the page below.`]
        : e.status === 402 ? ["the X credit has run out", `X says: ${why}. Add credit in X's developer console.`] : ["it can't read X", `The last ${misses} tries failed: ${why}`];
      await fault(env, "reading", title, text, now);
    }
  }
  // Ones a run was cut off in the middle of are tried again.
  await db.prepare("UPDATE xbot_posts SET status = CASE WHEN tries < 3 THEN 'new' ELSE 'failed' END, why = 'the run was cut off' WHERE status = 'working' AND at < ?1").bind(now - 600e3).run();
  const all = (await get(db, "mode")) === "auto", some = await names(db), waiting = [];
  for (const row of ((await db.prepare("SELECT * FROM xbot_posts WHERE status = 'new' ORDER BY id LIMIT ?1").bind(A_RUN).all()) || {}).results || []) {
    if (!changed(await db.prepare("UPDATE xbot_posts SET status = 'working', tries = tries + 1, at = ?2 WHERE id = ?1 AND status = 'new'").bind(row.id, now).run())) continue;
    const today = await db.prepare("SELECT COUNT(*) AS n FROM xbot_posts WHERE username = ?1 AND at > ?2 AND status IN ('draft', 'sent', 'failed')").bind(row.username, now - 864e5).first("n");
    const set = (status, reply, why, cost = 0) => db.prepare("UPDATE xbot_posts SET status = ?2, reply = ?3, why = ?4, usd = usd + ?5, at = ?6 WHERE id = ?1").bind(row.id, status, reply, why, cost, now).run();
    const auto = all || some.includes(row.username.toLowerCase());
    if (today >= A_DAY_EACH) { await set("limit", null, `over ${A_DAY_EACH} in a day`); continue; }
    let r;
    try { r = await answer(env, row, ctx, now); } catch (e) {
      const why = String((e && e.message) || e).slice(0, 300);
      await set(row.tries + 1 < 3 ? "new" : "failed", null, `The AI failed: ${why}`);
      if (row.tries + 1 >= 3) await fault(env, "ai", "the AI isn't answering", `Three tries at a question failed: ${why}. If it says credit or billing, top up in Cloudflare, AI Gateway, Credits.`, now);
      continue;
    }
    const cost = r.usage.reduce((a, u) => a + usd(u), 0);
    const nothing = r.why === "nothing" || r.why === "no question";
    await set(r.text ? "draft" : nothing ? "nothing" : "failed", r.text, r.why, cost);
    if (r.chart) await db.prepare("UPDATE xbot_posts SET chart = ?2 WHERE id = ?1").bind(row.id, r.chart.svg).run();
    if (nothing) continue;
    if (auto && r.text) { const s = await send(env, row.id, r.text, now); if (!s.ok) await fault(env, "sending", "a reply didn't go", s.why, now); }
    else if (!all) waiting.push(`@${row.username}: ${bare(row.question)}\n${r.text ? `Draft: ${r.text}${r.chart ? " (with a picture)" : ""}` : "No reply it trusts: you can write one."}`);
  }
  if (waiting.length) await mail(env, "drafts", 600e3, `@${ACCOUNT}: ${waiting.length === 1 ? "a reply is" : `${waiting.length} replies are`} waiting for you`, waiting.join("\n\n"), now);
  return "ran";
}

// ---- The private page ----
const HEADERS = { "X-Robots-Tag": "noindex, nofollow", "Cache-Control": "no-store", "Referrer-Policy": "same-origin", "X-Content-Type-Options": "nosniff",
  "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'" };
const esc = (v) => String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const plain = (status, text) => new Response(`${text}\n`, { status, headers: { ...HEADERS, "Content-Type": "text/plain; charset=utf-8" } });
const back = (said) => new Response(null, { status: 303, headers: { ...HEADERS, Location: `${X_PATH}${said ? `?said=${encodeURIComponent(said)}` : ""}` } });
const ago = (at, now) => { const m = Math.max(0, Math.round((now - at) / 60e3)); return m < 60 ? `${m} min ago` : m < 2880 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} days ago`; };
const SAID = { sent: "sent", skipped: "skipped", nothing: "no reply needed", aside: "not written to the bot", stopped: "asked it to stop", limit: "over the daily limit", unsure: "not sure it went", failed: "no reply it trusts", working: "being written", new: "waiting to be read", sending: "being sent" };

const form = (action, label, { id = "", cls = "", inner = "" } = {}) => `<form method="post" action="${X_PATH}/do"><input type="hidden" name="do" value="${action}">${id ? `<input type="hidden" name="id" value="${esc(id)}">` : ""}${inner}<button class="${cls}">${label}</button></form>`;

async function page(env, now, said) {
  const db = env.LOG, keys = hasKeys(env), connected = keys && !!(await unseal(env, await get(db, "tokens")));
  const [mode, paused, trouble, misses, read] = [await get(db, "mode"), await get(db, "paused"), await get(db, "trouble"), Number((await get(db, "misses")) || 0),
    await db.prepare("SELECT at FROM xbot_state WHERE key = 'read'").first("at")];
  const drafts = ((await db.prepare("SELECT * FROM xbot_posts WHERE status IN ('draft', 'failed', 'unsure') ORDER BY id DESC LIMIT 50").all()) || {}).results || [];
  const past = ((await db.prepare("SELECT * FROM xbot_posts WHERE status NOT IN ('draft', 'failed', 'unsure') ORDER BY id DESC LIMIT 40").all()) || {}).results || [];
  const month = await db.prepare("SELECT COUNT(*) AS n, COALESCE(SUM(usd), 0) AS usd, SUM(status = 'sent') AS sent FROM xbot_posts WHERE at > ?1").bind(now - 30 * 864e5).first();
  const link = (r) => `<a href="https://x.com/i/status/${esc(r.id)}" rel="noreferrer">@${esc(r.username)}</a>`;
  const status = !keys ? `<p class="bad">The app's keys aren't here yet. In Cloudflare, open Workers &amp; Pages, nemdata, Settings, Variables and Secrets, and add two secrets: <b>X_CLIENT_ID</b> and <b>X_CLIENT_SECRET</b>.</p>`
    : !connected ? `<p>Not connected. Sign in to X as <b>@${ACCOUNT}</b> in this browser first.</p><p><a class="button" href="${X_PATH}/connect">Connect @${ACCOUNT}</a></p>`
    : `<p>${paused ? '<b class="bad">Paused.</b>' : misses ? `<b class="bad">Can't read X:</b> ${esc(trouble)}` : `Connected. Last looked ${read ? ago(read, now) : "not yet"}.`} ${mode === "auto" ? "Replies go <b>by themselves</b>." : "Every reply waits for <b>you</b>."}</p>
<div class="row">${paused ? form("resume", "Start again") : form("pause", "Pause", { cls: "quiet" })}${mode === "auto" ? form("approve", "Wait for me again") : form("auto", "Reply by itself", { cls: "quiet" })}<a class="button quiet" href="${X_PATH}/connect">Connect again</a></div>`;
  const cards = drafts.map((r) => `<section><p class="who">${link(r)} · ${ago(r.at, now)}</p>${r.context ? `<p class="context">Answering: ${esc(r.context)}</p>` : ""}<p class="q">${esc(bare(r.question))}</p>
${r.status === "draft" && r.why && /HTTP|no answer/.test(r.why) ? `<p class="bad">It didn't go: ${esc(r.why)}</p>` : r.status === "unsure" ? `<p class="bad">${esc(r.why)}</p>` : r.status === "failed" ? `<p class="bad">No reply it trusts (${esc(r.why)}). Write one or skip it.</p>` : ""}
${r.chart ? `<img src="${X_PATH}/chart?id=${esc(r.id)}" alt="The picture that goes with it">` : ""}<div class="row">${r.status === "unsure" ? "" : form("send", "Send", { id: r.id, inner: `<textarea name="text" rows="5" maxlength="400" aria-label="Reply">${esc(r.reply || "")}</textarea>` })}${form("skip", r.status === "unsure" ? "Done" : "Skip", { id: r.id, cls: "quiet" })}</div></section>`).join("");
  const some = await names(db);
  const people = mode === "auto" || !connected ? "" : `<h2>Answered by itself</h2>${some.length ? `<div class="row">${some.map((n) => form("ask", `@${esc(n)} ✕`, { cls: "quiet", inner: `<input type="hidden" name="who" value="${esc(n)}">` })).join("")}</div>` : '<p class="muted">Nobody: every reply waits for you.</p>'}
<div class="row">${form("always", "Add", { inner: '<input name="who" placeholder="@someone" autocapitalize="none" autocorrect="off" aria-label="X username" required> ' })}</div>`;
  const list = past.map((r) => `<li>${link(r)} · ${SAID[r.status] || esc(r.status)} · ${ago(r.at, now)}<br><span class="muted">${esc(bare(r.question).slice(0, 200))}</span>${r.status === "sent" ? `<br>${esc(r.reply)}${r.reply_id ? ` <a href="https://x.com/i/status/${esc(r.reply_id)}" rel="noreferrer">See it</a>` : ""}` : ""}</li>`).join("");
  return new Response(`<!doctype html><html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex, nofollow"><title>@${ACCOUNT} replies (private)</title>
<style>*{box-sizing:border-box}body{font:16px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0 auto;max-width:640px;padding:16px;background:#0f1113;color:#e8eaed}
h1{font-size:20px;margin:0 0 8px}h2{font-size:17px;margin:28px 0 8px}a{color:#f2b544}p{margin:6px 0}.muted,.who,.context{color:#9aa0a6;font-size:14px}.q{font-size:17px}.bad{color:#ff8a80}.said{background:#1f3b2c;border-radius:8px;padding:10px}
section{background:#1a1c1f;border-radius:10px;padding:12px;margin:12px 0}.row{display:flex;flex-wrap:wrap;gap:8px;align-items:end;margin-top:8px}.row form:has(textarea){flex:1 1 100%}
textarea{display:block;width:100%;font:inherit;padding:10px;border-radius:8px;border:1px solid #3c4043;background:#0f1113;color:#e8eaed;margin-bottom:8px}
input:not([type=hidden]){font:inherit;min-height:44px;padding:8px 10px;border-radius:8px;border:1px solid #3c4043;background:#0f1113;color:#e8eaed}
button,.button{display:inline-block;font:inherit;font-weight:600;min-height:44px;padding:10px 18px;border-radius:8px;border:0;background:#f2b544;color:#111;text-decoration:none;cursor:pointer}.quiet{background:#2a2d31;color:#e8eaed}
img{display:block;width:100%;height:auto;border-radius:8px;margin:8px 0}ul{list-style:none;padding:0;margin:0}li{padding:10px 0;border-bottom:1px solid #2a2d31;overflow-wrap:anywhere}</style></head><body>
<h1>@${ACCOUNT} replies</h1>${said ? `<p class="said">${esc(said)}</p>` : ""}${status}
<h2>Waiting for you: ${drafts.length}</h2>${cards || '<p class="muted">Nothing.</p>'}
${people}
<h2>Before</h2><p class="muted">Last 30 days: ${month.n} posts, ${month.sent || 0} replies sent, US$${Number(month.usd).toFixed(2)} of AI.</p><ul>${list || '<li class="muted">Nothing yet.</li>'}</ul></body></html>`,
  { headers: { ...HEADERS, "Content-Type": "text/html; charset=utf-8" } });
}

export async function serveX(request, env, now = Date.now()) {
  const check = await verifyAccess(request, env, now);
  if (!check.ok) return plain(403, "Not allowed.");
  if (!env.LOG) return plain(503, "The database isn't bound.");
  const url = new URL(request.url), db = env.LOG;
  await tables(db);
  if (url.pathname === `${X_PATH}/do`) {
    // The page's own forms only: another site can't press these buttons.
    if (request.method !== "POST" || request.headers.get("Origin") !== url.origin) return plain(403, "Not from this page.");
    const f = await request.formData(), what = f.get("do"), id = String(f.get("id") || "");
    if (what === "send") { const s = await send(env, id, f.get("text"), now); return back(s.ok ? "Sent." : `Not sent. ${s.why}`); }
    if (what === "skip") { await db.prepare("UPDATE xbot_posts SET status = 'skipped', context = NULL, chart = NULL, at = ?2 WHERE id = ?1 AND status IN ('draft', 'failed', 'unsure')").bind(id, now).run(); return back("Skipped."); }
    if (what === "always" || what === "ask") {
      const who = String(f.get("who") || "").trim().replace(/^@/, "").toLowerCase();
      if (!/^\w{1,15}$/.test(who)) return back("That isn't an X username.");
      const list = (await names(db)).filter((n) => n !== who);
      await put(db, "auto_for", (what === "always" ? [...list, who] : list).join(","), now);
      return back(what === "always" ? `Replies to @${who} now go by themselves.` : `Replies to @${who} now wait for you.`);
    }
    if (what === "pause") { await put(db, "paused", "1", now); return back("Paused: it won't read or send anything."); }
    if (what === "resume") { await drop(db, "paused"); await put(db, "misses", "0", now); return back("Started again."); }
    if (what === "auto") { await put(db, "mode", "auto", now); return back("New replies now go by themselves. Drafts already here still wait for you."); }
    if (what === "approve") { await put(db, "mode", "approve", now); return back("Every new reply now waits for you."); }
    return plain(400, "Unknown button.");
  }
  if (request.method !== "GET" && request.method !== "HEAD") return plain(405, "GET only.");
  if (url.pathname === X_PATH || url.pathname === `${X_PATH}/`) return page(env, now, url.searchParams.get("said"));
  if (url.pathname === `${X_PATH}/chart`) {
    const svg = await db.prepare("SELECT chart FROM xbot_posts WHERE id = ?1").bind(url.searchParams.get("id") || "").first("chart");
    return svg ? new Response(svg, { headers: { ...HEADERS, "Content-Type": "image/svg+xml; charset=utf-8" } }) : plain(404, "No chart.");
  }
  if (!hasKeys(env)) return back("The app's keys aren't here yet.");
  if (url.pathname === `${X_PATH}/connect`) {
    const state = b64url(crypto.getRandomValues(new Uint8Array(24))), verifier = b64url(crypto.getRandomValues(new Uint8Array(48)));
    await put(db, "asking", await seal(env, { state, verifier, until: now + 600e3 }), now);
    const q = Object.entries({ response_type: "code", client_id: env.X_CLIENT_ID.trim(), redirect_uri: CALLBACK, scope: SCOPES, state, code_challenge: b64url(await sha(verifier)), code_challenge_method: "S256" })
      .map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join("&");
    return new Response(null, { status: 302, headers: { ...HEADERS, Location: `https://x.com/i/oauth2/authorize?${q}` } });
  }
  if (url.pathname === `${X_PATH}/callback`) {
    const asking = await unseal(env, await get(db, "asking"));
    await drop(db, "asking");
    if (url.searchParams.get("error")) return back("X says it wasn't allowed. Nothing changed.");
    if (!asking || asking.until < now || asking.state !== url.searchParams.get("state") || !url.searchParams.get("code")) return back("That took too long, or didn't start here. Press Connect again.");
    try {
      const t = kept(await tokenRequest(env, { grant_type: "authorization_code", code: url.searchParams.get("code"), redirect_uri: CALLBACK, code_verifier: asking.verifier }), null, now);
      const r = await fetch(`${API}/users/me`, { headers: { Authorization: `Bearer ${t.access}` } }), j = await r.json().catch(() => null);
      if (!r.ok || !j || !j.data) throw new XError("Asking X whose account it is", r.status, detailOf(j));
      if (j.data.username.toLowerCase() !== ACCOUNT.toLowerCase()) return back(`That was @${j.data.username}, not @${ACCOUNT}. Switch accounts on X, then press Connect again. Nothing was kept.`);
      await put(db, "me", j.data.id, now);
      if (!(await get(db, "connected"))) await put(db, "connected", new Date(now).toISOString().replace(/\.\d+Z$/, "Z"), now);
      await put(db, "misses", "0", now);
      await put(db, "tokens", await seal(env, t), now);
      return back(`Connected as @${j.data.username}. It looks for new tags every two minutes.`);
    } catch (e) { return back(`Not connected. ${String((e && e.message) || e).slice(0, 200)}`); }
  }
  return plain(404, "Not found.");
}
