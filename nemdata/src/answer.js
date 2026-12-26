// One question in, one checked answer out: /v1/answer, a private address for our own programs, each with a key of its own; and answer(),
// which the X account's bot calls inside the Worker. Development site only for now.
//
//   POST /v1/answer   Authorization: Bearer <key>
//     { question, said_before (oldest first), theirs, unseen, channel, longest, chart, stream }
//     gives { id, status, text, figures [{ shown, value, field, tool, args, data_version, credit }], chart { png, alt }, writer, reader, fallback, seconds, usd }
//     status: answered, not_in_data, declined (not one for the data: an opinion, a danger), unsure (nothing passed the checks) or failed.
//     stream: true gives a line of JSON for each step (NDJSON), the last with type "end" and the answer.
//   GET /v1/answer/<id>             the saved answer, or 202 while it's being worked out.
//   GET /v1/answer/writers          who answers now, and how the draft service is.
//   GET /v1/answer/<id>/chart.png   its picture. An id can't be guessed, so this one needs no key.
//
// settings (the private database): answer_writers, a list tried in order, the first that works ("draft" is the draft service, botdraft.js; the
// rest are models in bot.js); draft_service; answer_keys, { SHA-256 of the key: { name, a_day } }. A key itself is never stored.
import { BOT_MODEL, BOT_MODELS, READER_MODEL, UNSURE, UNSURE_HELD, X_LIMIT, answerQuestion, billed, gather, modelInput, readUsage, usd } from "./bot.js";
import { DRAFT, EFFORTS, draftAnswer, health, ready } from "./botdraft.js";
import { budget } from "./budget.js";
import { runTool } from "./mcp.js";

export const ANSWER_PATH = "/v1/answer";
export const ANSWER = { a_day: 300, body: 16384, question: 1000, said: 10, line: 400, shortest: 120, longest: 2000, keep: 30 * 864e5, beat: 15e3, late: 6 * 60e3 };
export const DRAFTER = "draft", READERS = [READER_MODEL, BOT_MODEL];
// "draft" as the service has it, or with its effort named: draft:medium.
export const isDraft = (w) => w === DRAFTER || (typeof w === "string" && w.startsWith(`${DRAFTER}:`) && Object.hasOwn(EFFORTS, w.slice(DRAFTER.length + 1)));
const maker = (m) => (isDraft(m) ? "xai" : m.split("/")[0]);
export const readerFor = (writer) => READERS.find((r) => maker(r) !== maker(writer));

let made = false;
export function resetForTests() { made = false; }
async function table(db) {
  if (made) return;
  await db.prepare("CREATE TABLE IF NOT EXISTS answers (id TEXT PRIMARY KEY, who TEXT NOT NULL, at INTEGER NOT NULL, channel TEXT, question TEXT NOT NULL, status TEXT NOT NULL, body TEXT, svg TEXT, writer TEXT, fallback TEXT, usd REAL NOT NULL DEFAULT 0, ms INTEGER, trace TEXT)").run();
  await db.prepare("CREATE INDEX IF NOT EXISTS answers_who_at ON answers (who, at)").run();
  await db.prepare("CREATE TABLE IF NOT EXISTS draft_use (day TEXT PRIMARY KEY, n INTEGER NOT NULL DEFAULT 0)").run();
  made = true;
}
const setting = async (db, key) => { try { return JSON.parse((await db.prepare("SELECT value FROM settings WHERE key = ?1").bind(key).first("value")) || "null"); } catch { return null; } };
export async function writersFor(db) {
  const list = db ? await setting(db, "answer_writers") : null, known = (Array.isArray(list) ? list : []).filter((w) => isDraft(w) || BOT_MODELS[w]);
  return known.length ? known : [BOT_MODEL];
}
const dayOf = (now) => new Date(now + 10 * 3600e3).toISOString().slice(0, 10);

// Where each figure came from: the newest answer that has it under the field named, else the newest that has it at all.
export function sourced(figures, sources) {
  const held = [...(sources || [])].reverse().map((s) => ({ s, numbers: gather([s.result]).numbers }));
  return (Array.isArray(figures) ? figures : []).map(({ shown, value, field }) => {
    const words = String(field || "").toLowerCase().split(/[^a-z0-9_]+/).filter(Boolean), is = (x) => Math.abs(Math.abs(x.value) - Math.abs(Number(value))) <= Math.max(1e-9, Math.abs(Number(value)) * 5e-4);
    const from = (held.find((h) => h.numbers.some((x) => is(x) && x.path.some((k) => words.includes(k)))) || held.find((h) => h.numbers.some(is)) || {}).s;
    return { shown, value, field, ...(from ? { tool: from.tool, args: from.args, data_version: from.data_version || null, credit: from.credit || null } : { tool: null }) };
  });
}

const statusOf = (r) => (r.why === "not_in_data" && r.text !== UNSURE_HELD ? "not_in_data" : r.ok ? "answered" : /^(?:failed|ran out|not_in_data)/.test(r.why || "") ? "unsure" : "declined");

// The answer to a question, from the first writer that gives one (writers: those to try, for a trial; else the setting's). progress(line) hears of each step; signal: the caller has gone.
export async function answer(env, q, { now = Date.now(), ctx = null, progress = () => {}, signal = null, id = newId(), call = (n, a) => runTool(env, n, a, now, ctx), fetcher, writers = null } = {}) {
  const db = env.LOG, began = Date.now(), fallback = [], trace = [];
  let cost = 0, last = null, drafts = null;
  const ai = async (messages, tools, model) => {
    const purse = budget("answer", { perAddress: Infinity, overall: Infinity, prices: BOT_MODELS, model }), ok = await purse.allow(env, now);
    if (!ok.ok) throw new Error(ok.why.split(":")[0]);
    const out = await env.AI.run(model, ...modelInput(model, messages, tools));
    cost += usd({ model, ...readUsage(out) });
    await purse.spend(env, now, billed(model, out));
    return out;
  };
  const before = { said: q.said || [], theirs: q.theirs || "", unseen: q.unseen === true, ...(q.asked ? { asked: q.asked } : {}) }, longest = q.longest || X_LIMIT, picture = q.chart !== false;
  const out = (writer, r) => ({ id, status: statusOf(r), text: r.text || (statusOf(r) === "unsure" ? UNSURE : null), figures: r.ok ? sourced(r.figures, r.sources) : [], svg: r.chart ? r.chart.svg : null, alt: r.chart ? r.chart.alt : null, why: r.why, writer, reader: readerFor(writer), fallback, seconds: Math.round((Date.now() - began) / 100) / 10, usd: cost, trace: r.trace, results: r.results, drafts });
  for (const writer of writers || (await writersFor(db))) {
    progress({ type: "writer", writer });
    if (isDraft(writer)) {
      const cfg = await setting(db, "draft_service"), day = dayOf(now), most = (cfg && cfg.a_day) ?? DRAFT.a_day;
      const skip = (why) => { fallback.push({ writer, why }); progress({ type: "fallback", writer, why }); };
      if (!ready(env, cfg)) { skip("not set up"); continue; }
      const n = await db.prepare("INSERT INTO draft_use (day, n) VALUES (?1, 1) ON CONFLICT (day) DO UPDATE SET n = n + 1 RETURNING n").bind(day).first("n");
      if (n > most) { skip("the day's allowance is used"); continue; }
      const d = await draftAnswer(q.question, { env, cfg, effort: writer.split(":")[1] || null, id, ai, call, now, reader: readerFor(writer), before, longest, picture, progress, signal, ...(fetcher ? { fetcher } : {}) }).catch((e) => ({ fallback: "a fault", message: String((e && e.message) || e).slice(0, 200), r: { trace: [] }, log: null }));
      drafts = d.log; trace.push({ writer, ...(d.fallback ? { fallback: d.fallback, message: d.message } : {}), steps: d.r.trace });
      if (d.fallback) { skip(d.fallback); if (d.fallback === "left") return { ...out(writer, d.r), status: "failed", trace }; continue; }
      return { ...out(writer, d.r), trace };
    }
    try {
      last = await answerQuestion(q.question, { ai, call, now, model: writer, reader: readerFor(writer), before, longest, picture });
      trace.push({ writer, steps: last.trace });
      return { ...out(writer, last), trace };
    } catch (e) {
      const why = `it failed: ${String((e && e.message) || e).slice(0, 160)}`;
      fallback.push({ writer, why }); trace.push({ writer, fallback: why }); progress({ type: "fallback", writer, why: "it failed" });
    }
  }
  return { id, status: "failed", text: null, figures: [], svg: null, alt: null, why: "no writer answered", writer: null, reader: null, fallback, seconds: Math.round((Date.now() - began) / 100) / 10, usd: cost, trace, drafts };
}

// ---- The address ----
const HEADERS = { "Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow", "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff" };
const json = (status, body, extra = {}) => new Response(JSON.stringify(body), { status, headers: { ...HEADERS, "Content-Type": "application/json; charset=utf-8", ...extra } });
const none = () => json(404, { error: "Not found" });
const newId = () => [...crypto.getRandomValues(new Uint8Array(16))].map((b) => b.toString(16).padStart(2, "0")).join("");
async function keyOf(request, db) {
  const m = /^Bearer ([A-Za-z0-9_-]{24,100})$/.exec(request.headers.get("Authorization") || "");
  if (!m) return null;
  const h = [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(m[1])))].map((b) => b.toString(16).padStart(2, "0")).join("");
  return ((await setting(db, "answer_keys")) || {})[h] || null;
}
// What a caller sees: never the workings.
const shown = (r, origin) => ({ id: r.id, status: r.status, text: r.text, figures: r.figures, chart: r.svg ? { png: `${origin}${ANSWER_PATH}/${r.id}/chart.png`, alt: r.alt } : null, writer: r.writer, reader: r.reader, fallback: r.fallback, seconds: r.seconds, usd: r.usd });

export function asked(b) {
  if (!b || typeof b !== "object" || Array.isArray(b)) return { error: "Send a JSON object" };
  const text = (v, most) => typeof v === "string" && v.length <= most;
  if (!text(b.question, ANSWER.question) || !b.question.trim()) return { error: `question is text, up to ${ANSWER.question} characters` };
  if (b.said_before != null && (!Array.isArray(b.said_before) || b.said_before.length > ANSWER.said || !b.said_before.every((x) => text(x, ANSWER.line)))) return { error: `said_before is a list of up to ${ANSWER.said} lines, oldest first, each up to ${ANSWER.line} characters` };
  if (b.theirs != null && !text(b.theirs, 2000)) return { error: "theirs is text, up to 2000 characters" };
  if (b.channel != null && !text(b.channel, 40)) return { error: "channel is a short name" };
  if (b.longest != null && !(Number.isInteger(b.longest) && b.longest >= ANSWER.shortest && b.longest <= ANSWER.longest)) return { error: `longest is ${ANSWER.shortest} to ${ANSWER.longest} characters` };
  for (const k of ["unseen", "chart", "stream"]) if (b[k] != null && typeof b[k] !== "boolean") return { error: `${k} is true or false` };
  return { question: b.question.trim(), said: b.said_before || [], theirs: b.theirs || "", unseen: b.unseen === true, channel: b.channel || "api", longest: b.longest || X_LIMIT, chart: b.chart !== false, stream: b.stream === true };
}

export async function serveAnswer(request, env, ctx, now = Date.now(), options = {}) {
  const url = new URL(request.url), db = env.LOG, rest = url.pathname.slice(ANSWER_PATH.length).split("/").filter(Boolean);
  if (!db || rest.length > 2) return none();
  await table(db);
  if (rest.length === 2) {
    if (request.method !== "GET" || rest[1] !== "chart.png" || !/^[0-9a-f]{32}$/.test(rest[0])) return none();
    const svg = await db.prepare("SELECT svg FROM answers WHERE id = ?1").bind(rest[0]).first("svg");
    return svg ? new Response(await (env.toPng || (await import("./botpng.js")).toPng)(svg), { headers: { ...HEADERS, "Cache-Control": "private, max-age=86400", "Content-Type": "image/png" } }) : none();
  }
  const key = await keyOf(request, db);
  if (!key) return json(401, { error: "A key is needed" }, { "WWW-Authenticate": "Bearer" });
  if (rest.length === 1) {
    if (request.method !== "GET") return json(405, { error: "GET only" }, { Allow: "GET" });
    if (rest[0] === "writers") {
      const cfg = await setting(db, "draft_service"), set = ready(env, cfg), n = await db.prepare("SELECT n FROM draft_use WHERE day = ?1").bind(dayOf(now)).first("n");
      return json(200, { writers: await writersFor(db), draft: { set_up: set, asked_today: n || 0, a_day: (cfg && cfg.a_day) ?? DRAFT.a_day, ...(set ? { service: await health(env, cfg, options.fetcher) } : {}) } });
    }
    const r = /^[0-9a-f]{32}$/.test(rest[0]) ? await db.prepare("SELECT status, body, at FROM answers WHERE id = ?1 AND who = ?2").bind(rest[0], key.name).first() : null;
    if (!r) return none();
    return r.status !== "working" ? json(200, JSON.parse(r.body)) : now - r.at > ANSWER.late ? json(200, { id: rest[0], status: "failed" }) : json(202, { id: rest[0], status: "working" });
  }
  if (request.method !== "POST") return json(405, { error: "POST only" }, { Allow: "POST" });
  const body = await request.text();
  if (body.length > ANSWER.body) return json(413, { error: "Too large" });
  let q;
  try { q = asked(JSON.parse(body)); } catch { q = { error: "Not JSON" }; }
  if (q.error) return json(400, { error: q.error });
  const most = key.a_day ?? ANSWER.a_day, today = await db.prepare("SELECT COUNT(*) AS n FROM answers WHERE who = ?1 AND at > ?2").bind(key.name, now - 864e5).first("n");
  if (today >= most) return json(429, { error: `That's ${most} questions in a day, the most for this key` }, { "Retry-After": "3600" });
  const id = newId();
  await db.prepare("DELETE FROM answers WHERE at < ?1").bind(now - ANSWER.keep).run();
  await db.prepare("INSERT INTO answers (id, who, at, channel, question, status) VALUES (?1, ?2, ?3, ?4, ?5, 'working')").bind(id, key.name, now, q.channel, q.question).run();
  const work = async (progress, signal) => {
    const r = await answer(env, q, { now, ctx, id, progress, signal, ...options }), given = shown(r, url.origin);
    await db.prepare("UPDATE answers SET status = ?2, body = ?3, svg = ?4, writer = ?5, fallback = ?6, usd = ?7, ms = ?8, trace = ?9 WHERE id = ?1").bind(id, r.status, JSON.stringify(given), r.svg, r.writer, r.fallback.length ? JSON.stringify(r.fallback) : null, r.usd, Math.round(r.seconds * 1000), JSON.stringify({ why: r.why, drafts: r.drafts, trace: r.trace }).slice(0, 200000)).run();
    return given;
  };
  const gone = new AbortController();
  if (request.signal) request.signal.addEventListener("abort", () => gone.abort(), { once: true });
  if (!q.stream) {
    const done = work(() => {}, gone.signal);
    if (ctx && ctx.waitUntil) ctx.waitUntil(done.catch(() => {}));
    return json(200, await done);
  }
  const { readable, writable } = new TransformStream(), w = writable.getWriter(), enc = new TextEncoder();
  const put = (text) => w.write(enc.encode(text)).catch(() => gone.abort()), beat = setInterval(() => put(" "), ANSWER.beat);
  put(`${JSON.stringify({ type: "started", id })}\n`);
  const done = work((l) => put(`${JSON.stringify(l)}\n`), gone.signal).then((r) => put(`${JSON.stringify({ type: "end", ...r })}\n`), () => put(`${JSON.stringify({ type: "end", id, status: "failed" })}\n`)).finally(() => { clearInterval(beat); return w.close().catch(() => {}); });
  if (ctx && ctx.waitUntil) ctx.waitUntil(done);
  return new Response(readable, { headers: { ...HEADERS, "Content-Type": "application/x-ndjson; charset=utf-8" } });
}
