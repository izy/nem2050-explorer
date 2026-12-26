// A reply drafted by a service of our own: it has another maker's model look the figures up through this site's MCP server and write
// the reply, and sends back the draft with every tool call it made. Nothing in it is taken on trust: each call is run again here, and the
// draft has to pass the same checks and second reading as a reply written here (workOn in bot.js), against this server's own answers.
//
// settings, key draft_service: { url, wait (seconds), a_day (questions), mcp, secrets }. secrets is what the names of its three secrets on the
// Worker begin with: ..._CLIENT_ID and ..._CLIENT_SECRET (a Cloudflare Access service token) and ..._HMAC_SECRET (each request is signed with it).
import { OWN_TOOLS, READER_DATA, botTools, draftPrompt, workOn } from "./bot.js";

// How hard its model thinks, and how long it may take over it, seconds: low unless a writer's name says otherwise (draft:high, or
// draft:high@600 for longer).
export const EFFORTS = { low: 110, medium: 300, high: 300, xhigh: 300 };
const NAMED = /^draft:([a-z]+)(?:@(\d{2,3}))?$/;
export function effortOf(writer) {
  const m = NAMED.exec(writer || "");
  return m && Object.hasOwn(EFFORTS, m[1]) && (!m[2] || (m[2] >= 30 && m[2] <= 600)) ? { effort: m[1], seconds: Number(m[2]) || EFFORTS[m[1]] } : null;
}
export const DRAFT = { wait: 120, a_day: 100, more: 1.5, mcp: "https://nemdata-dev.gencost2050.au/mcp" };   // more: how far past the wait the fix may take the two together
const enc = new TextEncoder(), hex = (b) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");
export async function signed(secret, stamp, body) {
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return hex(await crypto.subtle.sign("HMAC", key, enc.encode(`${stamp}${body}`)));
}
const keysOf = (env, cfg) => ({ id: env[`${cfg.secrets}_CLIENT_ID`], secret: env[`${cfg.secrets}_CLIENT_SECRET`], hmac: env[`${cfg.secrets}_HMAC_SECRET`] });
export const ready = (env, cfg) => !!(cfg && cfg.url && cfg.secrets && Object.values(keysOf(env, cfg)).every(Boolean));

// The lines of an NDJSON answer as they come. Spaces between them only keep the connection open.
async function* linesOf(body) {
  const reader = body.getReader(), dec = new TextDecoder();
  let kept = "";
  for (;;) {
    const { value, done } = await reader.read();
    kept += done ? dec.decode() : dec.decode(value, { stream: true });
    const parts = kept.split("\n");
    kept = done ? "" : parts.pop();
    for (const p of parts) if (p.trim()) yield JSON.parse(p);
    if (done) return;
  }
}

// Sends one request and follows it to its end line: { ok: true, ... } or { ok: false, error: { code, message } }. The connection is closed,
// which cancels the job there, when the time is up, when the place in the queue would take it past that, or when the caller gives up.
export async function follow(env, cfg, path, payload, { seconds, onLine = () => {}, signal = null, fetcher = fetch, now = () => Date.now() }) {
  const body = JSON.stringify(payload), stamp = String(Math.floor(now() / 1000)), stop = new AbortController(), keys = keysOf(env, cfg);
  let why = null, together = null;
  const quit = (code, message) => { if (!why) { why = { ok: false, error: { code, message } }; stop.abort(); } return why; };
  const timer = setTimeout(() => quit("slow", `No draft in ${Math.round(seconds)} seconds`), seconds * 1000), left = () => quit("left", "The caller went away");
  if (signal) { if (signal.aborted) left(); else signal.addEventListener("abort", left, { once: true }); }
  try {
    const res = await fetcher(`${cfg.url}${path}`, { method: "POST", signal: stop.signal, redirect: "manual", body, headers: { "Content-Type": "application/json", "CF-Access-Client-Id": keys.id, "CF-Access-Client-Secret": keys.secret, "X-Timestamp": stamp, "X-Signature": await signed(keys.hmac, stamp, body) } });
    if (!res.ok || !res.body) return why || { ok: false, error: { code: `http ${res.status}`, message: (await res.text().catch(() => "")).slice(0, 200) } };
    for await (const line of linesOf(res.body)) {
      if (line.type === "end") return line;
      onLine(line);
      // position: how many have to end before this one starts; the service says how many it works on together.
      const median = line.type === "queued" && line.position > 0 ? line.median_seconds || 0 : 0;
      if (median && together === null) together = Number((await health(env, cfg, fetcher)).max_jobs) || 1;
      if (median && (line.position / together + 1) * median > seconds) return quit("queue", `${line.position} to end first, about ${Math.round(median)} seconds each`);
    }
    return why || { ok: false, error: { code: "cut off", message: "The answer stopped before its end" } };
  } catch (e) {
    return why || { ok: false, error: { code: "unreachable", message: String((e && e.message) || e).slice(0, 200) } };
  } finally { clearTimeout(timer); if (signal) signal.removeEventListener("abort", left); }
}

// How the service is: what it's doing and what its last job came to.
export async function health(env, cfg, fetcher = fetch) {
  const keys = keysOf(env, cfg);
  try {
    const res = await fetcher(`${cfg.url}/health`, { redirect: "manual", signal: AbortSignal.timeout(10e3), headers: { "CF-Access-Client-Id": keys.id, "CF-Access-Client-Secret": keys.secret } });
    return res.ok ? await res.json() : { ok: false, error: `http ${res.status}` };
  } catch (e) { return { ok: false, error: String((e && e.message) || e).slice(0, 200) }; }
}

// ---- Whether a call run again here gives what the service was given ----
// The words of a tool's answer, however it's wrapped.
function bodyOf(x) {
  for (let v = x, i = 0; i < 6; i++) {
    if (typeof v === "string") { try { v = JSON.parse(v); } catch { return null; } continue; }
    if (Array.isArray(v)) { const t = v.find((y) => y && typeof y.text === "string"); if (!t) return null; v = t.text; continue; }
    if (!v || typeof v !== "object") return null;
    if (v.answer || v.error || v.calculated) return v;
    v = v.structuredContent || v.content || v.text || v.output || v.result || v.output_for_prompt || Object.values(v).find((y) => typeof y === "string" && /^\s*[{[]/.test(y));
  }
  return null;
}
const canon = (v) => (Array.isArray(v) ? `[${v.map(canon).join(",")}]` : v && typeof v === "object" ? `{${Object.keys(v).sort().map((k) => `${JSON.stringify(k)}:${canon(v[k])}`).join(",")}}` : JSON.stringify(v));
export function sameAnswer(mine, theirs) {
  const a = bodyOf(mine), b = bodyOf(theirs);
  if (!a || !b) return null;   // can't tell
  return a.error || b.error ? !!a.error === !!b.error : canon(a.calculated ? a.calculated.result : a.answer) === canon(b.calculated ? b.calculated.result : b.answer);
}

// Has the service draft a reply. { r } is a finished answer, as answerQuestion() gives it; { fallback } says why there's none.
export async function draftAnswer(post, { env, cfg: given, writer = "draft", id, ai, call, now, reader, before = {}, longest, picture = true, progress = () => {}, signal = null, fetcher }) {
  // An effort asked for by name is given its own time, on top of the wait for a place.
  const cfg = { ...DRAFT, ...given }, { effort = null, seconds: long = 0 } = effortOf(writer) || {}, began = Date.now(), tools = botTools();
  const log = { drafts: 0, calls: 0, differ: 0, unsure: 0, differed: [], service_seconds: 0, plan_usd: 0, ...(effort ? { effort, reasoning_tokens: 0 } : {}) };
  let raw = null;
  // A plain tool's answer before it's cut down for a model, to hold against what the service was given.
  const watched = async (n, a) => { const r = await call(n, a); if (raw && raw.name === n && !raw.got) raw.got = r; return r; };
  const job = workOn(post, { ai, call: watched, now, reader, tools, before, longest, picture, reading: READER_DATA });
  if (!job.words) return { r: job.done({ ok: false, why: "no question", text: null }), log };
  const back = (fallback, message = "") => ({ fallback, message, r: job.done({ ok: false, why: fallback, text: null }), log });
  let ran = 0;
  const redo = async (calls) => {
    for (const c of calls.slice(ran)) {
      if (c.name !== "calculate" && !tools.has(c.name)) continue;
      raw = { name: c.name, got: null };
      const mine = await job.use(c.name, c.args || {}), same = sameAnswer(OWN_TOOLS.has(c.name) || c.name === "calculate" || !raw.got ? mine : raw.got, c.result);
      raw = null; log.calls++;
      if (same === null) log.unsure++; else if (!same) { log.differ++; log.differed.push({ tool: c.name, args: c.args }); }
    }
    ran = calls.length;
  };
  const take = (end) => { log.drafts++; log.service_seconds += Number(end.seconds) || 0; log.plan_usd = Number(end.grok_cost_usd) || log.plan_usd; if (effort) { log.effort = end.effort || effort; log.reasoning_tokens += Number(end.reasoning_tokens) || 0; } };
  const seen = (l) => { if (["queued", "started", "tool"].includes(l.type)) progress(l); };
  let end = await follow(env, cfg, "/draft", { id, question: job.put, said_before: job.earlier, now: job.clock, prompt: draftPrompt(tools, longest), mcp_url: cfg.mcp, ...(effort ? { effort, job_seconds: long } : {}) }, { seconds: cfg.wait + long, onLine: seen, signal, fetcher });
  if (!end.ok) return back(end.error.code, end.error.message);
  for (let go = 0; ; go++) {
    take(end);
    progress({ type: "checking" });
    await redo(Array.isArray(end.tool_calls) ? end.tool_calls : []);
    const r = await job.send({ kind: end.kind, text: end.text, figures: end.figures }, { spare: go === 0, again: "finish with the JSON block again" });
    if (r.end) return r.end.ok || r.end.text || !/^failed/.test(r.end.why) ? { r: r.end, log } : back(r.end.why);
    if (go) return back("failed the check", r.answer.not_sent.join(" | ").slice(0, 400));
    progress({ type: "fixing" });
    const seconds = effort ? cfg.wait + long : cfg.wait * cfg.more - (Date.now() - began) / 1000;
    if (seconds < 10) return back("slow", "No time left to put it right");
    end = await follow(env, cfg, `/draft/${id}/fix`, { problems: r.answer.not_sent, next: r.answer.next }, { seconds, onLine: seen, signal, fetcher });
    if (!end.ok) return back(end.error.code, end.error.message);
  }
}
