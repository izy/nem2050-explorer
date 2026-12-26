// A private page for trying the X account's bot without posting anything: /try/<code>, on the development site only. The
// same bot answers (src/bot.js), with its pictures, and can be asked a follow-up; each answer can be marked good or wrong, with
// a comment. Questions, answers and marks are kept in the private database (nemdata-log, bound as LOG), table bot_page.
// A link's code is never stored: settings has its SHA-256 (key try_links), whose link it is, and whether it shows everyone's.
import { BOT_MODEL, BOT_MODELS, READER_MODEL, answerQuestion, billed, modelInput, readUsage, usd } from "./bot.js";
import { budget } from "./budget.js";
import { runTool } from "./mcp.js";
import { inQuotes } from "./xbot.js";

export const TRY_PATH = "/try/";
export const TRY = { day: 150, longest: 1000, comment: 1000, answer: 150e3 };   // questions a day for a link, characters, and ms
const HEADERS = { "Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow", "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff" };
const json = (status, body) => new Response(JSON.stringify(body), { status, headers: { ...HEADERS, "Content-Type": "application/json; charset=utf-8" } });
const none = () => new Response("Not found\n", { status: 404, headers: { ...HEADERS, "Content-Type": "text/plain; charset=utf-8" } });
const rows = async (q) => ((await q.all()) || {}).results || [];

let made = false;
export function resetForTests() { made = false; }
async function table(db) {
  if (made) return;
  await db.prepare("CREATE TABLE IF NOT EXISTS bot_page (id INTEGER PRIMARY KEY AUTOINCREMENT, who TEXT NOT NULL, thread INTEGER, at INTEGER NOT NULL, question TEXT NOT NULL, status TEXT NOT NULL, reply TEXT, why TEXT, chart TEXT, trace TEXT, usd REAL NOT NULL DEFAULT 0, ms INTEGER, mark TEXT, comment TEXT)").run();
  made = true;
}
const hex = async (text) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)))].map((b) => b.toString(16).padStart(2, "0")).join("");
// Whose link it is, or null.
async function linkOf(db, code) {
  if (!/^[a-z0-9]{24,64}$/.test(code)) return null;
  const kept = await db.prepare("SELECT value FROM settings WHERE key = 'try_links'").first("value").catch(() => null);
  try { return JSON.parse(kept || "{}")[await hex(code)] || null; } catch { return null; }
}

// What the page shows of a question: never the cost or how it was worked out.
const shown = (r, link, now) => ({ id: r.id, thread: r.thread, at: r.at, who: link.all ? r.who : undefined, question: r.question, status: r.status === "working" && now - r.at > TRY.answer + 30e3 ? "failed" : r.status, reply: r.reply, picture: !!r.has_chart, mark: r.mark, comment: r.comment });
const COLUMNS = "id, who, thread, at, question, status, reply, chart IS NOT NULL AS has_chart, mark, comment";

// What was said before in the same conversation, as the bot is given it on X.
async function before(db, thread, link) {
  if (!thread) return { said: [], theirs: "" };
  const past = (await rows(db.prepare("SELECT question, reply FROM bot_page WHERE thread = ?1 AND who = ?2 AND reply IS NOT NULL ORDER BY id DESC LIMIT 3").bind(thread, link.name))).reverse(), said = [], theirs = [];
  past.forEach((p, i) => { said.push(`They asked: ${inQuotes(p.question, 200)}`, `You answered${i === past.length - 1 ? " (the post they're replying to)" : ""}: ${inQuotes(p.reply, 280)}`); theirs.push(...(p.question.match(/\d[\d,.]*\d|\d/g) || [])); });
  return { said, theirs: theirs.join("\n") };
}

async function answer(env, ctx, row, link, now) {
  const db = env.LOG, began = Date.now();
  let cost = 0, r;
  const ai = async (messages, tools, model) => {
    if (Date.now() - began > TRY.answer) throw new Error("it took too long");
    const purse = budget("bot-page", { perAddress: Infinity, overall: Infinity, prices: BOT_MODELS, model }), ok = await purse.allow(env, now);
    if (!ok.ok) throw new Error(ok.why.split(":")[0]);
    const out = await env.AI.run(model, ...modelInput(model, messages, tools));
    cost += usd({ model, ...readUsage(out) });
    await purse.spend(env, now, billed(model, out));
    return out;
  };
  try { r = await answerQuestion(row.question, { ai, now, model: BOT_MODEL, reader: READER_MODEL, before: await before(db, row.thread, link), call: (name, args) => runTool(env, name, args, now, ctx) }); }
  catch (e) { r = { why: `The AI failed: ${String((e && e.message) || e).slice(0, 200)}`, trace: [] }; }
  const quiet = !r.text && ["nothing", "no question", "stop"].includes(r.why);
  await db.prepare("UPDATE bot_page SET status = ?2, reply = ?3, why = ?4, chart = ?5, trace = ?6, usd = ?7, ms = ?8 WHERE id = ?1")
    .bind(row.id, r.text ? "answered" : quiet ? "quiet" : "failed", r.text || null, r.why || null, r.chart ? r.chart.svg : null, JSON.stringify(r.trace || []).slice(0, 60000), cost, Date.now() - began).run();
  return db.prepare(`SELECT ${COLUMNS} FROM bot_page WHERE id = ?1`).bind(row.id).first();
}

export async function serveTryPage(request, env, ctx, now = Date.now()) {
  const url = new URL(request.url), [code, what, ...more] = url.pathname.slice(TRY_PATH.length).split("/"), db = env.LOG;
  if (!db || more.length) return none();
  const link = await linkOf(db, code);
  if (!link) return none();
  await table(db);
  const mine = link.all ? "" : "AND who = ?2", bound = (q, id) => (link.all ? q.bind(id) : q.bind(id, link.name));
  if (request.method === "GET" || request.method === "HEAD") {
    if (!what) return page(link);
    if (what === "list") return json(200, (await rows((link.all ? db.prepare(`SELECT ${COLUMNS} FROM bot_page ORDER BY id DESC LIMIT 200`) : db.prepare(`SELECT ${COLUMNS} FROM bot_page WHERE who = ?1 ORDER BY id DESC LIMIT 200`).bind(link.name)))).map((r) => shown(r, link, now)));
    if (what === "picture") {
      const svg = await bound(db.prepare(`SELECT chart FROM bot_page WHERE id = ?1 ${mine}`), Number(url.searchParams.get("id")) || 0).first("chart");
      return svg ? new Response(await (env.toPng || (await import("./botpng.js")).toPng)(svg), { headers: { ...HEADERS, "Cache-Control": "private, max-age=86400", "Content-Type": "image/png" } }) : none();
    }
    return none();
  }
  if (request.method !== "POST" || request.headers.get("Origin") !== url.origin) return none();
  const body = await request.json().catch(() => null);
  if (!body || typeof body !== "object") return json(400, { error: "Not JSON" });
  if (what === "ask") {
    const question = String(body.question || "").trim();
    if (!question || question.length > TRY.longest) return json(400, { error: question ? `That's over ${TRY.longest.toLocaleString("en-AU")} characters.` : "Type a question first." });
    if (!env.AI) return json(503, { error: "The bot isn't available right now." });
    const today = await db.prepare("SELECT COUNT(*) AS n FROM bot_page WHERE who = ?1 AND at > ?2").bind(link.name, now - 864e5).first("n");
    if (today >= TRY.day) return json(429, { error: `That's ${TRY.day} questions in a day, the most for one link. It opens again tomorrow.` });
    const after = Number(body.after) || 0, thread = after ? await db.prepare("SELECT COALESCE(thread, id) AS t FROM bot_page WHERE id = ?1 AND who = ?2").bind(after, link.name).first("t") : null;
    const id = await db.prepare("INSERT INTO bot_page (who, thread, at, question, status) VALUES (?1, ?2, ?3, ?4, 'working') RETURNING id").bind(link.name, thread, now, question).first("id");
    if (!thread) await db.prepare("UPDATE bot_page SET thread = id WHERE id = ?1").bind(id).run();
    // It's finished, and kept, even if the page is closed meanwhile.
    const work = answer(env, ctx, { id, question, thread }, link, now);
    if (ctx && ctx.waitUntil) ctx.waitUntil(work.catch(() => {}));
    return json(200, shown(await work, link, now));
  }
  if (what === "mark") {
    const mark = ["good", "wrong"].includes(body.mark) ? body.mark : null, comment = String(body.comment || "").trim().slice(0, TRY.comment) || null;
    const r = await (link.all ? db.prepare(`UPDATE bot_page SET mark = ?2, comment = ?3 WHERE id = ?1 RETURNING ${COLUMNS}`).bind(Number(body.id) || 0, mark, comment) : db.prepare(`UPDATE bot_page SET mark = ?2, comment = ?3 WHERE id = ?1 AND who = ?4 RETURNING ${COLUMNS}`).bind(Number(body.id) || 0, mark, comment, link.name)).first();
    return r ? json(200, shown(r, link, now)) : none();
  }
  return none();
}

function page(link) {
  const nonce = [...crypto.getRandomValues(new Uint8Array(16))].map((b) => b.toString(16).padStart(2, "0")).join("");
  return new Response(`<!doctype html><html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex, nofollow"><title>NEM data bot: private test</title>
<style>*{box-sizing:border-box}[hidden]{display:none!important}body{font:16px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0 auto;max-width:720px;padding:16px;background:#0f1113;color:#e8eaed}
h1{font-size:22px;margin:0 0 6px}p{margin:6px 0}.muted{color:#a5abb1;font-size:14px}.devbanner{margin:-16px -16px 16px;padding:6px 16px;background:#2a2d31;color:#a5abb1;font-size:13px;text-align:center}
textarea,input{display:block;width:100%;font:inherit;padding:10px;border-radius:8px;border:1px solid #6b7177;background:#0f1113;color:#e8eaed}textarea{margin:8px 0}
button{font:inherit;font-weight:600;min-height:44px;padding:10px 18px;border-radius:8px;border:0;background:#f2b544;color:#111;cursor:pointer}button:disabled{opacity:.55;cursor:default}
.quiet{background:#2a2d31;color:#e8eaed;font-weight:500}.quiet[aria-pressed=true]{background:#f2b544;color:#111;font-weight:600}
:focus-visible{outline:3px solid #7fa6e3;outline-offset:2px}.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}.row input{flex:1 1 200px;width:auto}
article{background:#1a1c1f;border-radius:10px;padding:14px;margin:14px 0}.q{color:#c4c9ce;overflow-wrap:anywhere;white-space:pre-wrap}.a{font-size:18px;overflow-wrap:anywhere;white-space:pre-wrap}
img{display:block;width:100%;height:auto;border-radius:8px;margin:10px 0}.bad{color:#ff9d8a}.after{background:#22262b;border-radius:8px;padding:8px 12px;display:flex;gap:8px;align-items:center;justify-content:space-between}</style></head><body>
<main><h1>NEM data bot: private test</h1>
<p>Ask about Australia's National Electricity Market. You get what the bot would reply on X, with its chart or table.</p>
<p class="muted">Nothing here is posted. Your questions, marks and comments are kept so the bot can be improved. An answer takes 10 to 40 seconds.</p>
<form id="ask"><p class="after" id="after" hidden><span id="afterq"></span><button type="button" class="quiet" id="fresh">New question</button></p>
<label for="q" class="muted">Your question</label><textarea id="q" rows="3" maxlength="${TRY.longest}" required></textarea>
<div class="row"><button id="go">Ask</button><span id="state" role="status" class="muted"></span></div></form>
<h2 style="font-size:17px;margin:26px 0 0">${link.all ? "Every question so far" : "Your questions so far"}</h2><div id="list"></div></main>
<script nonce="${nonce}">
const at = location.pathname.replace(/\\/$/, ""), $ = (id) => document.getElementById(id), list = $("list"), items = new Map();
let after = 0;
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const post = async (what, body) => { const r = await fetch(at + "/" + what, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.error || "Something went wrong. Try again."); return j; };
const when = (t) => new Date(t).toLocaleString("en-AU", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
function follow(x) { after = x ? x.id : 0; $("after").hidden = !x; if (x) { $("afterq").textContent = "Following up: " + x.question.slice(0, 90) + (x.question.length > 90 ? "\\u2026" : ""); $("q").focus(); } }
function card(x) {
  const kids = [el("p", { className: "muted" }, (x.who ? x.who + ", " : "") + when(x.at) + (x.thread && x.thread !== x.id ? ", a follow-up" : "")), el("p", { className: "q" }, x.question)];
  if (x.status === "working") kids.push(el("p", { className: "muted" }, "Being answered\\u2026"));
  else if (x.status === "quiet") kids.push(el("p", { className: "muted" }, "It wouldn't reply to this on X: it found no question to answer."));
  else if (x.status === "failed") kids.push(el("p", { className: "bad" }, "No answer it trusts, so it wouldn't post one."));
  if (x.reply) kids.push(el("p", { className: "a" }, x.reply));
  if (x.picture) kids.push(el("img", { src: at + "/picture?id=" + x.id, alt: "The picture that goes with the reply", loading: "lazy" }));
  if (x.status !== "working") {
    const note = el("input", { value: x.comment || "", placeholder: "What was wrong, or what you expected", maxLength: ${TRY.comment} }), said = el("span", { className: "muted" }); note.setAttribute("aria-label", "Comment");
    const save = async (mark) => { x = { ...x, mark }; for (const [b, m] of marks) b.setAttribute("aria-pressed", String(mark === m)); try { const y = await post("mark", { id: x.id, mark, comment: note.value }); items.set(y.id, y); said.textContent = "Saved"; } catch (e) { said.textContent = e.message; } };
    const marks = [["Good", "good"], ["Wrong", "wrong"]].map(([name, m]) => { const b = el("button", { type: "button", className: "quiet", onclick: () => save(x.mark === m ? null : m) }, name); b.setAttribute("aria-pressed", String(x.mark === m)); return [b, m]; });
    note.onchange = () => save(x.mark);
    kids.push(el("div", { className: "row" }, ...marks.map(([b]) => b), ...(x.reply && !(x.who && ${link.all ? `x.who !== ${JSON.stringify(link.name)}` : "false"}) ? [el("button", { type: "button", className: "quiet", onclick: () => { follow(x); scrollTo({ top: 0, behavior: "smooth" }); } }, "Ask a follow-up")] : [])), el("div", { className: "row" }, note, said));
  }
  return el("article", {}, ...kids);
}
function draw() { list.replaceChildren(...[...items.values()].sort((a, b) => b.id - a.id).map(card)); if (!items.size) list.append(el("p", { className: "muted" }, "Nothing yet.")); }
const load = async () => { const r = await fetch(at + "/list"); if (r.ok) { items.clear(); for (const x of await r.json()) items.set(x.id, x); draw(); } };
$("fresh").onclick = () => follow(null);
$("q").onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("ask").requestSubmit(); } };
$("ask").onsubmit = async (e) => {
  e.preventDefault(); const question = $("q").value.trim(); if (!question || $("go").disabled) return;
  const began = Date.now(), tick = setInterval(() => { $("state").textContent = "Working it out\\u2026 " + Math.round((Date.now() - began) / 1000) + " s"; }, 1000);
  $("go").disabled = true; $("state").textContent = "Working it out\\u2026";
  try { const x = await post("ask", { question, after }); items.set(x.id, x); draw(); $("q").value = ""; follow(null); $("state").textContent = ""; } catch (err) { $("state").textContent = err.message; load(); }
  clearInterval(tick); $("go").disabled = false;
};
load();
</script></body></html>`, { headers: { ...HEADERS, "Content-Type": "text/html; charset=utf-8", "Content-Security-Policy": `default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-${nonce}'; img-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'` } });
}
