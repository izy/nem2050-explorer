// The data service's X account, @NEMdata: answers posts that tag it, from this server's own tools (src/bot.js).
//
// Every two minutes it asks X for new posts that mention the account, writes a reply to each and keeps it as a draft on
// the private page /admin/x, where a person sends, changes or skips it; or, once switched to automatic there, sends it.
// It only ever answers people who wrote to it, once for each post, and never anyone who has asked it to stop. It keeps the
// question, the username and the reply, and nothing else about the person; the post they were answering, and what kind of
// post theirs was, are kept only until the draft is dealt with. Once X says a post is gone, its words go from here too.
//
// In a conversation the AI is given what was said before: the bot's own replies there, the asker's own questions that it
// answered, and the post being answered. Someone else who joins in gets only the bot's replies.
//
// The account is connected once, from that page, with X's own sign-in (OAuth 2.0 with PKCE). The app's ID and secret are
// Worker secrets (X_CLIENT_ID, X_CLIENT_SECRET), and the tokens X gives are kept encrypted with them in the private
// database. Without all of that nothing here runs.

import { verifyAccess } from "./admin.js";
import { deliver } from "./alertmail.js";
import { answerQuestion, billed, BOT_MODEL, BOT_MODELS, cutMiddle, LINES, LONGEST_QUESTION, modelInput, READER_MODEL, readUsage, tidy, usd, X_LIMIT } from "./bot.js";
import { budget } from "./budget.js";
import { runTool } from "./mcp.js";

export const X_PATH = "/admin/x";
export const X_CRON = "1-59/2 * * * *";
export const ACCOUNT = "NEMdata";
export const SCOPES = "tweet.read tweet.write users.read media.write offline.access";
export const A_DAY_EACH = 20;    // answers to one person in 24 hours, so one can't use up the credit
export const A_TALK_EACH = 6;    // and in one conversation, so it can't go round and round with another bot
export const A_TALK = 20;        // answers to everyone in one conversation
const A_RUN = 3;                 // questions answered in one run
const SETTLE = 60e3;             // how old a post is before it's answered, in case the rest of the question is in a second one
const GOOD_FOR = 2 * 3600e3;     // how long a reply X put off is still worth sending by itself
const CUT_OFF = 600e3;           // a run can't still be at it after this long
// How long X, one go of the AI and a whole answer may take, and when a run starts no more of them (it's cut off at 15 minutes).
export const WAIT = { x: 20e3, ai: 90e3, answer: 300e3, run: 480e3 };
const API = "https://api.x.com/2";
const SITE = "https://nemdata.gencost2050.au";
export const CALLBACK = `${SITE}${X_PATH}/callback`;

// ---- What it keeps ----
const FORGET = "context = NULL, about = NULL, chart = NULL";   // once a post is dealt with
let made = false;
export function resetForTests() { made = false; }
async function tables(db) {
  if (made) return;
  await db.prepare("CREATE TABLE IF NOT EXISTS xbot_state (key TEXT PRIMARY KEY, value TEXT, at INTEGER NOT NULL)").run();
  await db.prepare("CREATE TABLE IF NOT EXISTS xbot_posts (id TEXT PRIMARY KEY, username TEXT NOT NULL, question TEXT NOT NULL, context TEXT, conversation TEXT, posted TEXT, status TEXT NOT NULL, reply TEXT, why TEXT, reply_id TEXT, usd REAL NOT NULL DEFAULT 0, tries INTEGER NOT NULL DEFAULT 0, at INTEGER NOT NULL)").run();
  await db.prepare("CREATE TABLE IF NOT EXISTS xbot_stopped (username TEXT PRIMARY KEY, at INTEGER NOT NULL)").run();
  // Added after the first tables were made. about: what kind of post it was, in words of the list at kindOfPost.
  await db.prepare("ALTER TABLE xbot_posts ADD COLUMN chart TEXT").run().catch(() => {});
  await db.prepare("ALTER TABLE xbot_posts ADD COLUMN about TEXT").run().catch(() => {});
  // The reply already on X that a new one is to take the place of, as { id, text }: it's deleted once the new one has gone.
  await db.prepare("ALTER TABLE xbot_posts ADD COLUMN replaces TEXT").run().catch(() => {});
  // Posts dealt with before this was done for every kind.
  await db.prepare(`UPDATE xbot_posts SET ${FORGET} WHERE context IS NOT NULL AND status IN ('nothing', 'limit', 'aside', 'stopped', 'skipped', 'sent')`).run();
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

// One call to X: its answer and what it says. No answer in time, or one that can't be read, is status 0: what was asked for may or may not have been done.
async function call(what, url, init) {
  let r, text;
  try { r = await fetch(url, { ...init, signal: AbortSignal.timeout(WAIT.x) }); text = await r.text(); } catch (e) { throw new XError(what, 0, /timeout|abort/i.test(String(e && e.name)) ? "it took too long" : "the connection was lost"); }
  let j = null;
  try { j = JSON.parse(text); } catch { /* an error page */ }
  if (r.ok && !j) throw new XError(what, 0, "its answer couldn't be read");
  return [r, j];
}

async function tokenRequest(env, fields) {
  const id = env.X_CLIENT_ID.trim(), secret = env.X_CLIENT_SECRET.trim();
  const [r, j] = await call("X's sign-in", `${API}/oauth2/token`, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded", Authorization: `Basic ${btoa(`${encodeURIComponent(id)}:${encodeURIComponent(secret)}`)}` },
    body: new URLSearchParams(fields).toString() });
  if (!r.ok || !j || !j.access_token) throw new XError("X's sign-in", r.status, detailOf(j));
  return j;
}
const kept = (j, old, now) => ({ access: j.access_token, refresh: j.refresh_token || (old && old.refresh) || null, until: now + ((j.expires_in || 7200) * 1000) });

// The access token, renewed when it has under ten minutes left (they last two hours). Only one run renews at a time,
// since X may cancel the old renewal token when it gives a new one.
async function accessToken(env, now, refused = null) {
  const db = env.LOG;
  for (let go = 0; go < 4; go++) {
    const t = await unseal(env, await get(db, "tokens"));
    if (!t) return null;
    if (t.access !== refused && t.until - now > 600e3) return t.access;
    if (!t.refresh) return t.until > now && t.access !== refused ? t.access : null;
    await db.prepare("INSERT OR IGNORE INTO xbot_state (key, value, at) VALUES ('renewing', '', 0)").run();
    if (changed(await db.prepare("UPDATE xbot_state SET at = ?1 WHERE key = 'renewing' AND at < ?2").bind(now, now - 30e3).run())) {
      const free = () => db.prepare("UPDATE xbot_state SET at = 0 WHERE key = 'renewing'").run();
      // Another run may have renewed it between the reading and the lock.
      const t2 = await unseal(env, await get(db, "tokens"));
      if (!t2 || t2.refresh !== t.refresh) { await free(); continue; }
      try {
        const next = kept(await tokenRequest(env, { grant_type: "refresh_token", refresh_token: t.refresh }), t, now);
        await put(db, "tokens", await seal(env, next), now);
        return next.access;
      } catch (e) {   // X is having trouble, and the old one still works
        if ((!e.status || e.status >= 500 || e.status === 429) && t.access !== refused && t.until > now) return t.access;
        throw e;
      } finally { await free(); }
    }
    await new Promise((ok) => setTimeout(ok, 1500));
  }
  throw new XError("X's sign-in", 0, "another run is renewing it");
}

// An error's "unsent" says X can't have acted on the call; "until" is when it will take more.
async function x(env, now, path, init = {}, refused = null) {
  let token;
  const what = init.what || (init.method === "POST" ? "Sending the reply" : "Reading X");
  try { token = await accessToken(env, now, refused); if (!token) throw new XError("Not connected to X", 401, ""); } catch (e) { throw Object.assign(e, { unsent: true, signIn: true }); }
  const [r, j] = await call(what, `${API}${path}`, { ...init, headers: { Authorization: `Bearer ${token}`, ...(typeof init.body === "string" ? { "Content-Type": "application/json" } : {}) } });
  if (r.status === 401 && !refused) return x(env, now, path, init, token);
  if (!r.ok) throw Object.assign(new XError(what, r.status, detailOf(j)), { unsent: r.status < 500, until: Number(r.headers.get("x-rate-limit-reset") || 0) * 1000 });
  return j;
}

// ---- Reading a post ----
const bare = (text) => String(text || "").replace(/https?:\/\/\S+/g, " ").replace(/(^|\s)@\w{1,15}/g, " ").replace(/\s+/g, " ").trim();
// X writes these three as they are in a web page.
const words = (t) => ((t.note_tweet && t.note_tweet.text) || t.text || "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
const TAG = new RegExp(`@${ACCOUNT}\\b`, "gi");
const tagsIt = (text) => String(text).search(TAG) >= 0;
// Whether the writer typed the tag, where X would have put it at the front anyway: it's there twice, or further in.
const typedTag = (text) => { const front = (/^(?:\s*@\w{1,15})+/.exec(text) || [""])[0]; return (front.match(TAG) || []).length > 1 || tagsIt(text.slice(front.length)); };
const newer = (a, b) => !b || a.length > b.length || (a.length === b.length && a > b);

// Asking it to stop. What these miss, the AI is asked to notice too (the kind "stop").
const LEAD = "(?:(?:please|pls|ok|okay|hey|oi|no|just|now|bot|thanks|i said|(?:can|could|will|would) you|you can|i want you to)[\\s,.!]+)*";
const ME = "(?:me|us|my (?:post|tweet|repl|thread|mention|message|comment|account|feed|timeline|notification)\\w*)";
const STOPS = [
  new RegExp(`^\\W*${LEAD}(?:stop|unsubscribe|opt(?: me)? ?out|go away|get lost|shut up|(?:leave|let) (?:me|us) (?:alone|be))(?:[\\s,.!?]+(?:it|this|that|now|please|pls|bot|already|thanks|thank you))*\\W*$`, "i"),
  new RegExp(`^\\W*${LEAD}(?:stop|quit|don'?t|do not|never|no more) (?:repl|respon|messag|tag|contact|spam)(?!\\w*ed\\b)\\w*\\b(?! (?:with|using)\\b)[^?]*$`, "i"),
  // Not someone saying what it does or did: "you never reply to me", "why did you stop replying to me?".
  new RegExp(`(?<!\\b(?:did|do|does) (?:you|u|it|they|he|she) )\\b(?:stop|quit) (?:repl|respon|messag|tag|contact|spam|mention|bother|writ)\\w* (?:to |at )?${ME}\\b`, "i"),
  new RegExp(`(?:^|[^\\w\\s'] *|\\b(?:please|pls|and|so|just|bot) )(?:don'?t|do not|never) (?:ever )?(?:reply|respond|message|tag|contact|spam|mention|bother|write) (?:to |at )?${ME}\\b`, "i"),
  /\b(?:stop|quit) (?:post|talk)ing (?:to|at|on|under) (?:me|us|my)\b|\bleave (?:me|us) alone\b|\bopt (?:me|us) out\b/i,
];
export const asksToStop = (text) => { const t = bare(text).replace(/[\u2018\u2019]/g, "'"); return STOPS.some((re) => re.test(t)); };

// Small talk asks nothing: thanks, praise, agreement, with nothing else but these little words around it.
const KIND = new Set(`thanks thank thankyou thx ty tysm ta cheers good great nice neat cool wow lol lmao haha hah ha hehe ok okay k yes yep yeah yup no nope nah noted
  appreciated appreciate awesome amazing brilliant excellent perfect lovely love legend interesting fascinating impressive helpful useful handy wonderful fantastic ripper
  beauty beaut sweet agreed exactly indeed welcome goodnight bye`.split(/\s+/));
const LITTLE = new Set("you u very much so a lot heaps for the that this these it its thats and all mate bot job work one well done info information data answer reply stuff got same too oh ah hmm mm i im my to of on".split(" "));
export const asksNothing = (text) => { const w = bare(text).toLowerCase().replace(/['\u2019]/g, "").match(/[\p{L}\p{N}]+/gu) || []; return !/\?/.test(bare(text)) && w.some((x) => KIND.has(x)) && w.every((x) => KIND.has(x) || LITTLE.has(x)); };
const wordless = (text) => !/[\p{L}\p{N}]/u.test(bare(text));
const onlyTagged = (text) => /^[\s?!.]*$/.test(bare(text));   // not even an emoji

// What the post is about, for the AI: the words of the post it answers or quotes, and what kind it is, as a list of
//   bot, own, other  whose the words are: the account's, the asker's own, someone else's    quote  it's quoted, not answered
//   gone  the post it answers can't be had    picture, theirpicture  there's one with the post, or with the one it answers
async function kindOfPost(db, t, me, others) {
  const about = [], picture = (p) => !!(p && p.attachments && (p.attachments.media_keys || []).length), refs = t.referenced_tweets || [];
  const read = async (type) => {
    const ref = refs.find((r) => r.type === type), p = ref && others.get(ref.id);
    if (!ref) return null;
    const mine = await db.prepare("SELECT reply FROM xbot_posts WHERE reply_id = ?1 AND status = 'sent'").bind(ref.id).first("reply");
    return { type, gone: !p && !mine, whose: mine || (p && p.author_id === me) ? "bot" : p && p.author_id === t.author_id ? "own" : "other", text: mine || (p ? bare(words(p)) : ""), picture: !mine && picture(p) };
  };
  const answered = await read("replied_to"), quoted = await read("quoted");
  // Both: what they chose to attach is what they ask about, unless it can't be had. The bot's own replies come from the conversation anyway.
  const post = quoted && !quoted.gone ? quoted : answered || quoted;
  if (picture(t)) about.push("picture");
  if (post) about.push(...(post.gone ? ["gone"] : [post.whose]), ...(post.type === "quoted" ? ["quote"] : []), ...(post.picture ? ["theirpicture"] : []));
  let context = post && post.text ? cutMiddle(post.text, 400) : null;
  if (post === quoted && quoted && answered && answered.whose === "other" && answered.text) context = `${cutMiddle(answered.text, 200)} [with this quoted:] ${cutMiddle(quoted.text, 200)}`;
  return { context, about: about.join(" ") || null };
}

// ---- New posts ----
async function stopFor(db, username, now) {   // from then on, and for anything of theirs not answered yet
  await db.prepare("INSERT OR IGNORE INTO xbot_stopped (username, at) VALUES (?1, ?2)").bind(username.toLowerCase(), now).run();
  await db.prepare(`UPDATE xbot_posts SET status = 'stopped', reply = NULL, ${FORGET} WHERE lower(username) = ?1 AND status IN ('new', 'working', 'draft', 'failed', 'queued')`).bind(username.toLowerCase()).run();
}

async function collect(env, now) {
  const db = env.LOG, me = await get(db, "me"), since = await get(db, "since");
  const stopped = new Set((((await db.prepare("SELECT username FROM xbot_stopped").all()) || {}).results || []).map((r) => r.username));
  let next = null, newest = null;
  for (let page = 0; page < 8; page++) {   // 800 posts is as far back as X goes
    const q = new URLSearchParams({ max_results: "100", expansions: "author_id,referenced_tweets.id", "user.fields": "username",
      "tweet.fields": "attachments,author_id,conversation_id,created_at,in_reply_to_user_id,note_tweet,referenced_tweets",
      ...(since ? { since_id: since } : { start_time: await get(db, "connected") }), ...(next ? { pagination_token: next } : {}) });
    const j = await x(env, now, `/users/${me}/mentions?${q}`);
    const names = new Map((((j || {}).includes || {}).users || []).map((u) => [u.id, u.username]));
    const others = new Map((((j || {}).includes || {}).tweets || []).map((t) => [t.id, t]));
    for (const p of others.values()) {   // a reply of its own that nobody was sure had gone, seen in someone's answer to it
      const to = p.author_id === me && (p.referenced_tweets || []).find((r) => r.type === "replied_to");
      if (!to) continue;
      const was = await db.prepare("SELECT replaces FROM xbot_posts WHERE id = ?1 AND status = 'unsure'").bind(to.id).first("replaces");
      if (was && replacing({ replaces: was }).id === p.id) continue;   // the one it was to take the place of
      if (changed(await db.prepare(`UPDATE xbot_posts SET status = 'sent', reply_id = ?2, why = NULL, replaces = NULL, ${FORGET} WHERE id = ?1 AND status = 'unsure'`).bind(to.id, p.id).run()) && was) {
        const old = await deleteOld(env, was, now);
        if (old.left) await fault(env, "sending", "an old reply is still there", old.left, now);
      }
    }
    const posts = (j && j.data) || [], ids = `,${posts.map((t) => t.id).join(",")},`;
    const held = new Set((((await db.prepare("SELECT id FROM xbot_posts WHERE instr(?1, ',' || id || ',') > 0").bind(ids).all()) || {}).results || []).map((r) => r.id));
    for (const t of posts) {
      const username = names.get(t.author_id), text = words(t), conversation = t.conversation_id || t.id;
      if (t.author_id === me || (username || "").toLowerCase() === ACCOUNT.toLowerCase() || (t.referenced_tweets || []).some((r) => r.type === "retweeted")) continue;
      if (held.has(t.id)) continue;
      const add = (status, why, { context = null, about = null } = {}) => db.prepare("INSERT OR IGNORE INTO xbot_posts (id, username, question, context, about, conversation, posted, status, why, at) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10)")
        .bind(t.id, username || "unknown", cutMiddle(text, LONGEST_QUESTION), context, about, conversation, t.created_at || null, status, why, now).run();
      if (!username) { await add("quiet", "X didn't say who wrote it"); continue; }
      if (asksToStop(text)) { await stopFor(db, username, now); stopped.add(username.toLowerCase()); await add("stopped", "asked it to stop"); continue; }
      if (stopped.has(username.toLowerCase())) { await add("stopped", null); continue; }
      // An edited post has a new number. The old wording is dropped if it hasn't been answered; if it has, that was its one reply.
      let answered = false;
      for (const old of (t.edit_history_tweet_ids || []).filter((i) => i !== t.id)) {
        await db.prepare(`UPDATE xbot_posts SET status = 'edited', reply = NULL, ${FORGET} WHERE id = ?1 AND status IN ('new', 'working', 'draft', 'failed', 'queued')`).bind(old).run();
        if (await db.prepare("SELECT 1 AS n FROM xbot_posts WHERE id = ?1 AND status IN ('sending', 'sent', 'unsure', 'joined')").bind(old).first("n")) answered = true;
      }
      if (answered) { await add("edited", "answered before it was changed"); continue; }
      // X puts the tags of the post being answered at the front of everyone's replies to it. So a reply to someone else, where that post has the account's
      // tag already (or can't be had, in a conversation it's in), isn't for it unless the tag was typed again.
      const to = (t.referenced_tweets || []).find((r) => r.type === "replied_to"), parent = to && others.get(to.id);
      const known = !parent && await db.prepare("SELECT 1 AS n FROM xbot_posts WHERE conversation = ?1 AND status = 'sent'").bind(conversation).first("n");
      const elsewhere = t.in_reply_to_user_id && t.in_reply_to_user_id !== me && t.in_reply_to_user_id !== t.author_id;
      if (elsewhere && (parent ? tagsIt(words(parent)) : known) && !typedTag(text)) await add("aside", null);
      else await add("new", null, await kindOfPost(db, t, me, others));
    }
    if (!newest && j && j.meta && j.meta.newest_id) newest = j.meta.newest_id;
    next = j && j.meta && j.meta.next_token;
    if (!next) break;
  }
  if (newest && newer(newest, await get(db, "since"))) await put(db, "since", newest, now);
  if (next) await fault(env, "many", "more posts than it can read", "Over 800 posts have tagged it since it last looked. The oldest of them weren't read.", now);
}

// ---- What was said before ----
export const inQuotes = (text, most) => `"${cutMiddle(bare(text), most).replace(/["\u201c\u201d]/g, "'")}"`;
async function before(db, row) {
  const about = new Set((row.about || "").split(" ")), said = [], theirs = [];
  const past = (((await db.prepare("SELECT username, question, reply FROM xbot_posts WHERE conversation = ?1 AND status = 'sent' AND id <> ?2 ORDER BY at DESC, id DESC LIMIT 3").bind(row.conversation, row.id).all()) || {}).results || []).reverse();
  let marked = false;
  for (const p of past) {
    const own = p.username === row.username, this1 = about.has("bot") ? p.reply === row.context : own && about.has("own") && cutMiddle(bare(p.question), 400) === row.context;
    if (own) { said.push(`They asked: ${inQuotes(p.question, 200)}`); theirs.push(...(bare(p.question).match(/\d[\d,.]*\d|\d/g) || [])); }
    said.push(`${own ? "You answered" : "You answered someone else"}${this1 && about.has("bot") ? " (the post they're replying to)" : ""}: ${inQuotes(p.reply, 280)}`);
    marked = marked || this1;
  }
  const what = about.has("quote") ? "quoting" : "replying to";
  if (row.context && !marked && !(onlyTagged(row.question) && about.has("own"))) {
    said.push(`${about.has("bot") ? `Your own post, which they're ${what}` : about.has("own") ? "Their own post, which this one adds to" : `Someone else's post, which they're ${what}`}: ${inQuotes(row.context, 430)}`);
    if (!about.has("bot")) theirs.unshift(row.context);
  }
  if (about.has("gone")) said.push(`They're ${what} a post you can't see: it's deleted or private.`);
  if (about.has("picture")) said.push("There's a picture with the question, which you can't see.");
  if (about.has("theirpicture")) said.push(`There's a picture with the post they're ${what}, which you can't see.`);
  return { said, theirs: theirs.join("\n"), unseen: ["gone", "picture", "theirpicture"].some((k) => about.has(k)), asked: Date.parse(row.posted || "") || null };
}

// ---- Replies ----
const within = (p, ms, why) => { let t; return Promise.race([p, new Promise((_, no) => { t = setTimeout(() => no(new Error(why)), ms); })]).finally(() => clearTimeout(t)); };

// The reply to a post, with what the AI cost: also when it failed half way.
async function answer(env, row, ctx, now) {
  const began = Date.now(), said = await before(env.LOG, row), about = (row.about || "").split(" ");
  let cost = 0, post = row.question;
  // Tagged with no words of their own: it's the other post they ask about.
  if (onlyTagged(post)) post = about.includes("own") ? row.context : "Is that post right, going by the figures? If it says nothing the tools can check, the kind is nothing.";
  const ai = async (messages, tools, model) => {
    if (Date.now() - began > WAIT.answer) throw new Error("it took too long");
    // Every call counts towards the month's cap, shared with Make a chart; the website's daily limits aren't for this.
    const purse = budget("x-bot", { perAddress: Infinity, overall: Infinity, prices: BOT_MODELS, model }), ok = await purse.allow({ LOG: env.LOG }, now);
    if (!ok.ok) throw Object.assign(new Error(ok.why.split(":")[0]), { broke: /budget is used/.test(ok.why) });
    const [input, options] = modelInput(model, messages, tools);
    // One that comes after it's been given up on still costs money, so it's counted too.
    const asked = env.AI.run(model, input, options).then(async (out) => { cost += usd({ model, ...readUsage(out) }); await purse.spend(env, now, billed(model, out)); return out; });
    return within(asked, WAIT.ai, "it took too long to answer");
  };
  try { return { ...(await answerQuestion(post, { ai, now, model: BOT_MODEL, reader: READER_MODEL, before: said, call: (name, args) => runTool(env, name, args, now, ctx) })), cost }; }
  catch (e) { throw Object.assign(e instanceof Error ? e : new Error(String(e)), { cost }); }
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

// Whether a reply to this post would also reach someone who asked it to stop: X sends it to everyone the post tags.
async function reachesStopped(db, question) {
  for (const n of new Set((String(question).match(/@\w{1,15}/g) || []).map((s) => s.slice(1).toLowerCase()))) if (await db.prepare("SELECT 1 AS n FROM xbot_stopped WHERE username = ?1").bind(n).first("n")) return true;
  return false;
}

// Takes down the reply a new one has replaced. If X doesn't, the old one is named, to be deleted by hand.
const replacing = (row) => { try { return JSON.parse(row.replaces || "null"); } catch { return null; } };
async function deleteOld(env, replaces, now) {
  const old = replacing({ replaces });
  if (!old) return {};
  try { const j = await x(env, now, `/tweets/${old.id}`, { method: "DELETE", what: "Deleting the old reply" }); if (!j || !j.data || j.data.deleted !== true) throw new Error("X didn't say it was deleted"); return { replaced: true }; }
  catch (e) { return e && e.status === 404 ? { replaced: true } : { left: `The old reply is still there (${String((e && e.message) || e).slice(0, 160)}). Delete it on X: https://x.com/${ACCOUNT}/status/${old.id}` }; }
}

// Sends one reply. The row is claimed first, so it can't go twice; if X's answer never came, it's left for a person.
// Where X certainly didn't take it but may later (its limit, no credit, no sign-in), a reply going by itself is put back to
// try again, and "later" says so.
export async function send(env, id, text, now, byItself = false) {
  const db = env.LOG, reply = tidy(text), MAYBE = "It may have gone: look on X before sending it again.";
  if (!reply || [...reply].length > X_LIMIT) return { ok: false, why: `It has ${[...reply].length} characters: X allows 1 to ${X_LIMIT}.` };
  if (/https?:\/\/|www\.|\b[\w-]+\.(com|au|org|net)\b/i.test(reply)) return { ok: false, why: "It has a link in it. X charges 20 cents for those: say \"link in bio\" instead." };
  const row = await db.prepare("SELECT question, chart, at, replaces FROM xbot_posts WHERE id = ?1").bind(id).first();
  if (row && await reachesStopped(db, row.question)) return { ok: false, why: "It would also reach someone who asked it to stop." };
  if (!row || !changed(await db.prepare("UPDATE xbot_posts SET status = 'sending', reply = ?2, at = ?3 WHERE id = ?1 AND status IN ('draft', 'failed', 'queued') AND lower(username) NOT IN (SELECT username FROM xbot_stopped)").bind(id, reply, now).run())) return { ok: false, taken: true, why: "It's already been dealt with." };
  const set = (status, why, at = now) => db.prepare("UPDATE xbot_posts SET status = ?2, why = ?3, at = ?4 WHERE id = ?1 AND status = 'sending'").bind(id, status, why, at).run();
  const refused = async (e, why) => {   // X certainly has nothing
    const later = byItself && (e.signIn || !e.status || e.status >= 500 || [401, 402, 429].includes(e.status));
    await set(later ? "queued" : "draft", why, later ? row.at : now);
    return { ok: false, why, later, status: e.status, until: e.until };
  };
  let media = null;
  if (row.chart) {
    try { media = await picture(env, row.chart, now); } catch (e) {   // nothing has gone yet
      return refused(e instanceof XError ? e : { status: 400 }, `HTTP: ${String(e.message || e).slice(0, 200)}${e.status === 403 || e.status === 401 ? ". Press Connect again so X lets it add pictures" : ""}`);
    }
  }
  try {
    const j = await x(env, now, "/tweets", { method: "POST", body: JSON.stringify({ text: reply, reply: { in_reply_to_tweet_id: id }, ...(media ? { media: { media_ids: [media] } } : {}) }) });
    if (!j || !j.data || !j.data.id) throw new XError("Sending the reply", 0, "X gave it no number");
    await db.prepare(`UPDATE xbot_posts SET status = 'sent', reply_id = ?2, why = NULL, replaces = NULL, ${FORGET}, at = ?3 WHERE id = ?1`).bind(id, j.data.id, now).run();
    return { ok: true, ...(await deleteOld(env, row.replaces, now)) };
  } catch (e) {
    const why = String(e.message).slice(0, 300);
    if (!(e instanceof XError && e.unsent)) { await set("unsure", `${why}. ${MAYBE}`); return { ok: false, why: `${why}. ${MAYBE}`, unsure: true }; }
    if ([403, 404].includes(e.status) && /deleted|not visible|not exist|not found|could not find/i.test(e.message)) {   // so X's rules say its words go from here as well
      await db.prepare(`UPDATE xbot_posts SET status = 'gone', question = '', reply = NULL, why = ?2, ${FORGET}, at = ?3 WHERE id = ?1`).bind(id, why, now).run();
      return { ok: false, why: "The post is gone from X.", gone: true };
    }
    return refused(e, why);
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

// Replies nobody has been emailed about yet, by their posts' numbers. A fault with one goes there too if its own email was held back.
async function owe(db, ids, now) { if (ids.length) await put(db, "owed", [...new Set([...((await get(db, "owed")) || "").split(",").filter(Boolean), ...ids])].join(","), now); }
async function faultWith(env, ids, kind, title, text, now) { if (!(await fault(env, kind, title, text, now))) await owe(env.LOG, ids, now); }
async function mailOwed(env, now) {
  const db = env.LOG, ids = await get(db, "owed");
  if (!ids) return;
  const rows = ((await db.prepare("SELECT * FROM xbot_posts WHERE status IN ('draft', 'failed', 'unsure') AND instr(',' || ?1 || ',', ',' || id || ',') > 0 ORDER BY id").bind(ids).all()) || {}).results || [];
  const waiting = rows.map((r) => `@${r.username}: ${bare(r.question)}\n${r.reply ? `${r.status === "unsure" ? "It may have gone, look on X" : "Draft"}: ${r.reply}${r.chart ? " (with a picture)" : ""}` : "No reply it trusts: you can write one."}`);
  if (!waiting.length || await mail(env, "drafts", 600e3, `@${ACCOUNT}: ${waiting.length === 1 ? "a reply is" : `${waiting.length} replies are`} waiting for you`, waiting.join("\n\n"), now)) await put(db, "owed", "", now);
}

// The people it answers by itself while everyone else's replies wait.
const names = async (db) => ((await get(db, "auto_for")) || "").split(",").filter(Boolean);
const goesByItself = async (db, username) => (await get(db, "mode")) === "auto" || (await names(db)).includes(username.toLowerCase());

// Sends a reply that goes by itself, unless X has said to hold off. False when there's no use trying another now.
async function sendQueued(env, row, now) {
  const db = env.LOG;
  if ((await get(db, "paused")) || Number((await get(db, "hold")) || 0) > now) return false;
  if (!(await goesByItself(db, row.username))) { await db.prepare("UPDATE xbot_posts SET status = 'draft' WHERE id = ?1 AND status = 'queued'").bind(row.id).run(); await owe(db, [row.id], now); return true; }
  if (now - row.at > GOOD_FOR) {   // its figures are old by now
    const why = `${row.why || "HTTP: it couldn't be sent"}. It's waited over two hours, so it's left for you.`;
    if (changed(await db.prepare("UPDATE xbot_posts SET status = 'draft', why = ?2 WHERE id = ?1 AND status = 'queued'").bind(row.id, why).run())) await owe(db, [row.id], now);
    return true;
  }
  if (await reachesStopped(db, row.question)) { await db.prepare(`UPDATE xbot_posts SET status = 'quiet', reply = NULL, why = 'it would also reach someone who asked it to stop', ${FORGET} WHERE id = ?1 AND status = 'queued'`).bind(row.id).run(); return true; }
  const s = await send(env, row.id, row.reply, now, true);
  if (s.later) {
    const wait = Math.min(Math.max((s.until || now + (s.status === 429 ? 15 : 6) * 60e3) - now, 60e3), GOOD_FOR);
    await put(db, "hold", String(now + wait), now);
  }
  if (s.later && s.status !== 429) await fault(env, "sending", "a reply didn't go", `${s.why}. It will be tried again by itself.`, now);
  else if (!s.ok && !s.later && !s.gone && !s.taken) await faultWith(env, [row.id], "sending", "a reply didn't go", s.why, now);
  return !s.later;
}

// The rest of a question, posted by the same person in the same conversation within a minute: the two are answered as one, under the second.
async function joinNext(db, row) {
  const next = await db.prepare("SELECT * FROM xbot_posts WHERE conversation = ?1 AND username = ?2 AND status = 'new' AND id <> ?3 AND strftime('%s', posted) - strftime('%s', ?4) BETWEEN 0 AND 60 ORDER BY posted, id LIMIT 1").bind(row.conversation, row.username, row.id, row.posted).first();
  if (!next || !newer(next.id, row.id)) return false;
  const kinds = (r) => (r.about || "").split(" ").filter(Boolean), first = row.context || kinds(row).includes("gone") || kinds(next).includes("own"), from = first ? row : next;
  const about = [...new Set([...kinds(from), ...[...kinds(row), ...kinds(next)].filter((k) => k === "picture")])].join(" ") || null;
  const question = next.question.startsWith(row.question) ? next.question : cutMiddle(`${row.question} ${next.question.replace(TAG, "").trim()}`, LONGEST_QUESTION);
  if (!changed(await db.prepare("UPDATE xbot_posts SET question = ?2, context = ?3, about = ?4 WHERE id = ?1 AND status = 'new'").bind(next.id, question, from.context, about).run())) return false;
  await db.prepare(`UPDATE xbot_posts SET status = 'joined', ${FORGET} WHERE id = ?1 AND status = 'new'`).bind(row.id).run();
  return true;
}

export async function xbot(env, ctx, now = Date.now()) {
  if (!hasKeys(env) || !env.LOG) return "off";
  const db = env.LOG, began = Date.now(), at = () => now + Date.now() - began;   // a run can take minutes
  await tables(db);
  const paused = async () => !!(await get(db, "paused"));
  if (!(await get(db, "tokens")) || (await paused())) return "off";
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
  // Ones a run was cut off in the middle of: written again, but never sent again, since that may have worked.
  const list = async (sql, ...args) => ((await db.prepare(sql).bind(...args).all()) || {}).results || [];
  for (const row of await list("SELECT id, status, tries FROM xbot_posts WHERE status IN ('working', 'sending') AND at < ?1", now - CUT_OFF)) {
    const [status, why] = row.status === "sending" ? ["unsure", "The run was cut off as it was being sent. It may have gone: look on X before sending it again."] : [row.tries < 3 ? "new" : "failed", "the run was cut off"];
    if (!changed(await db.prepare("UPDATE xbot_posts SET status = ?2, why = ?3 WHERE id = ?1 AND status = ?4 AND at < ?5").bind(row.id, status, why, row.status, now - CUT_OFF).run())) continue;
    if (status === "unsure") await faultWith(env, [row.id], "sending", "a reply may not have gone", why, now);
    else if (status === "failed") await owe(db, [row.id], now);
  }
  // Replies X put off, first.
  for (const row of await list("SELECT * FROM xbot_posts WHERE status = 'queued' ORDER BY id LIMIT ?1", 10)) if (!(await sendQueued(env, row, at()))) break;

  let asked = 0;
  for (const { id } of await list("SELECT id FROM xbot_posts WHERE status = 'new' AND COALESCE(CAST(strftime('%s', posted) AS INTEGER), 0) <= ?1 ORDER BY id LIMIT 30", (now - SETTLE) / 1000)) {
    if (asked >= A_RUN || Date.now() - began > WAIT.run || (await paused())) break;
    const found = await db.prepare("SELECT * FROM xbot_posts WHERE id = ?1 AND status = 'new'").bind(id).first();
    if (!found || (await joinNext(db, found))) continue;
    if (!changed(await db.prepare("UPDATE xbot_posts SET status = 'working', tries = tries + 1, at = ?2 WHERE id = ?1 AND status = 'new'").bind(id, at()).run())) continue;
    const row = await db.prepare("SELECT * FROM xbot_posts WHERE id = ?1").bind(id).first(), about = (row.about || "").split(" ");
    // Only this run's own go at it counts: if another has taken it since, or it's been stopped or changed, this one's reply is dropped.
    const set = async (status, reply, why, cost = 0, chart = null) => {
      if (cost) await db.prepare("UPDATE xbot_posts SET usd = usd + ?2 WHERE id = ?1").bind(id, cost).run();
      const done = !["new", "draft", "failed", "queued"].includes(status);
      return changed(await db.prepare(`UPDATE xbot_posts SET status = ?2, reply = ?3, why = ?4, at = ?5, chart = ?6${done ? ", context = NULL, about = NULL" : ""} WHERE id = ?1 AND status = 'working' AND tries = ?7`).bind(id, status, reply, why, at(), chart, row.tries).run());
    };
    // When it says nothing.
    if (await reachesStopped(db, row.question)) { await set("quiet", null, "it would also reach someone who asked it to stop"); continue; }
    const again = !!row.replaces;   // a person asked for a new reply in place of one it sent
    const talk = await db.prepare("SELECT COUNT(*) AS n, COALESCE(SUM(username = ?2), 0) AS theirs FROM xbot_posts WHERE conversation = ?1 AND id <> ?3 AND status IN ('draft', 'failed', 'queued', 'sending', 'sent', 'unsure')").bind(row.conversation, row.username, id).first();
    // A bare tag asks about the post it's under. If there's nothing there it can read, it says so, but never to a picture sent as an answer to its own.
    const bareTag = onlyTagged(row.question) && !about.includes("bot"), cantSee = bareTag && !row.context && ["picture", "theirpicture", "gone"].some((k) => about.includes(k));
    if (wordless(row.question) ? !(bareTag && (row.context || (cantSee && !talk.theirs))) : asksNothing(row.question)) { await set("nothing", null, "it asks nothing"); continue; }
    if (!again && (talk.theirs >= A_TALK_EACH || talk.n >= A_TALK)) { await set("quiet", null, `${talk.theirs >= A_TALK_EACH ? `${A_TALK_EACH} replies to them` : `${A_TALK} replies`} in that conversation`); continue; }
    // Those the AI read and found nothing to answer in count too: they cost the same, and hold up everyone else's.
    const today = await db.prepare("SELECT COUNT(*) AS n FROM xbot_posts WHERE username = ?1 AND at > ?2 AND id <> ?3 AND (usd > 0 OR status IN ('draft', 'failed', 'queued', 'sending', 'sent', 'unsure'))").bind(row.username, now - 864e5, id).first("n");
    if (!again && today >= A_DAY_EACH) { await set("limit", null, `over ${A_DAY_EACH} in a day`); continue; }

    let r;
    if (cantSee) r = { text: LINES.unclear, why: "unclear", cost: 0 };
    else {
      asked++;
      try { r = await answer(env, row, ctx, at()); } catch (e) {
        const why = String((e && e.message) || e).slice(0, 300), last = row.tries >= 3;
        if (e.broke) {   // it waits, with everyone after it, and this wasn't a try. One email each time it comes to this.
          if (await set("new", null, why, e.cost)) await db.prepare("UPDATE xbot_posts SET tries = tries - 1 WHERE id = ?1 AND status = 'new'").bind(id).run();
          await mail(env, "budget", Infinity, "ALERT: the X bot: it has stopped answering", `${why}, so questions wait. They're answered by themselves once there's budget again: a new month, or a higher cap.`, at());
          break;
        }
        if (await set(last ? "failed" : "new", null, `The AI failed: ${why}`, e.cost) && last) await faultWith(env, [id], "ai", "the AI isn't answering", `Three tries at a question failed: ${why}. If it says credit or billing, top up in Cloudflare, AI Gateway, Credits.`, at());
        continue;
      }
      await drop(db, "mail:budget");
    }
    if (r.why === "stop") { await set("stopped", null, "asked it to stop", r.cost); await stopFor(db, row.username, at()); continue; }
    // The lines that turn a post away are said once to a person in a conversation, and there's none for small talk after an answer.
    const said = r.text && ["outside", "opinion", "unclear", "chat"].includes(r.why) && await db.prepare("SELECT 1 AS n FROM xbot_posts WHERE conversation = ?1 AND username = ?2 AND id <> ?3 AND reply = ?4").bind(row.conversation, row.username, id, tidy(r.text)).first("n");
    if (r.why === "nothing" || r.why === "no question" || said || (r.why === "chat" && talk.theirs)) { await set("nothing", null, said ? "it has said that to them already" : r.why, r.cost); continue; }
    const byItself = r.text && !again && (await goesByItself(db, row.username));
    const mine = await set(byItself ? "queued" : r.text ? "draft" : "failed", r.text ? tidy(r.text) : null, byItself ? null : r.why, r.cost, r.chart ? r.chart.svg : null);
    if (!mine) continue;
    if (byItself) await sendQueued(env, { ...row, reply: r.text, why: null, at: at() }, at());
    else if ((await get(db, "mode")) !== "auto") await owe(db, [id], at());
  }
  await mailOwed(env, at());
  return "ran";
}

// ---- The private page ----
const HEADERS = { "X-Robots-Tag": "noindex, nofollow", "Cache-Control": "no-store", "Referrer-Policy": "same-origin", "X-Content-Type-Options": "nosniff",
  "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'" };
const esc = (v) => String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const plain = (status, text) => new Response(`${text}\n`, { status, headers: { ...HEADERS, "Content-Type": "text/plain; charset=utf-8" } });
const back = (said) => new Response(null, { status: 303, headers: { ...HEADERS, Location: `${X_PATH}${said ? `?said=${encodeURIComponent(said)}` : ""}` } });
const ago = (at, now) => { const m = Math.max(0, Math.round((now - at) / 60e3)); return m < 60 ? `${m} min ago` : m < 2880 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} days ago`; };
const SAID = { sent: "sent", skipped: "skipped", nothing: "no reply needed", aside: "not written to the bot", stopped: "asked it to stop", limit: "over the daily limit", unsure: "not sure it went", failed: "no reply it trusts", working: "being written", new: "waiting to be read", sending: "being sent",
  queued: "waiting for X to take it", joined: "answered with their next post", edited: "changed by its author", quiet: "kept quiet", gone: "their post is gone" };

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
${replacing(r) ? `<p class="context">In place of the reply on X now, which is deleted when you press Send (it can't be brought back): ${esc(replacing(r).text)}</p>` : ""}${r.chart ? `<img src="${X_PATH}/chart?id=${esc(r.id)}" alt="The picture that goes with it">` : ""}<div class="row">${r.status === "unsure" ? "" : form("send", replacing(r) ? "Send, and delete the old one" : "Send", { id: r.id, inner: `<textarea name="text" rows="5" maxlength="400" aria-label="Reply">${esc(r.reply || "")}</textarea>` })}${form("skip", r.status === "unsure" ? "Done" : replacing(r) ? "Keep the old one" : "Skip", { id: r.id, cls: "quiet" })}</div></section>`).join("");
  const some = await names(db);
  const people = mode === "auto" || !connected ? "" : `<h2>Answered by itself</h2>${some.length ? `<div class="row">${some.map((n) => form("ask", `@${esc(n)} ✕`, { cls: "quiet", inner: `<input type="hidden" name="who" value="${esc(n)}">` })).join("")}</div>` : '<p class="muted">Nobody: every reply waits for you.</p>'}
<div class="row">${form("always", "Add", { inner: '<input name="who" placeholder="@someone" autocapitalize="none" autocorrect="off" aria-label="X username" required> ' })}</div>`;
  const list = past.map((r) => `<li>${link(r)} · ${SAID[r.status] || esc(r.status)} · ${ago(r.at, now)}<br><span class="muted">${esc(bare(r.question).slice(0, 200))}</span>${r.status === "sent" ? `<br>${esc(r.reply)}${r.reply_id ? ` <a href="https://x.com/i/status/${esc(r.reply_id)}" rel="noreferrer">See it</a>${connected ? form("again", "Answer again", { id: r.id, cls: "quiet small" }) : ""}` : ""}` : ""}</li>`).join("");
  return new Response(`<!doctype html><html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex, nofollow"><title>@${ACCOUNT} replies (private)</title>
<style>*{box-sizing:border-box}body{font:16px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0 auto;max-width:640px;padding:16px;background:#0f1113;color:#e8eaed}
h1{font-size:20px;margin:0 0 8px}h2{font-size:17px;margin:28px 0 8px}a{color:#f2b544}p{margin:6px 0}.muted,.who,.context{color:#9aa0a6;font-size:14px}.q{font-size:17px}.bad{color:#ff8a80}.said{background:#1f3b2c;border-radius:8px;padding:10px}
section{background:#1a1c1f;border-radius:10px;padding:12px;margin:12px 0}.row{display:flex;flex-wrap:wrap;gap:8px;align-items:end;margin-top:8px}.row form:has(textarea){flex:1 1 100%}
textarea{display:block;width:100%;font:inherit;padding:10px;border-radius:8px;border:1px solid #3c4043;background:#0f1113;color:#e8eaed;margin-bottom:8px}
input:not([type=hidden]){font:inherit;min-height:44px;padding:8px 10px;border-radius:8px;border:1px solid #3c4043;background:#0f1113;color:#e8eaed}
button,.button{display:inline-block;font:inherit;font-weight:600;min-height:44px;padding:10px 18px;border-radius:8px;border:0;background:#f2b544;color:#111;text-decoration:none;cursor:pointer}.quiet{background:#2a2d31;color:#e8eaed}.small{font-weight:500;font-size:15px;margin-top:8px}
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
    if (what === "send") { const s = await send(env, id, f.get("text"), now); return back(s.ok ? s.left ? `Sent. ${s.left}` : s.replaced ? "Sent, and the old reply is deleted." : "Sent." : s.unsure ? `Not sure it went. ${s.why}` : `Not sent. ${s.why}`); }
    // A new reply in place of one that has gone: written now, for a person to send. Left alone, the old one stays as it is.
    if (what === "again") {
      const r = await db.prepare("SELECT reply, reply_id FROM xbot_posts WHERE id = ?1 AND status = 'sent' AND reply_id IS NOT NULL").bind(id).first();
      if (!r || !changed(await db.prepare("UPDATE xbot_posts SET status = 'new', replaces = ?2, reply = NULL, reply_id = NULL, why = NULL, tries = 0, at = ?3 WHERE id = ?1 AND status = 'sent'").bind(id, JSON.stringify({ id: r.reply_id, text: r.reply }), now).run())) return back("That one can't be answered again.");
      return back("A new reply is being written. It's here in two or three minutes, for you to check and send.");
    }
    if (what === "skip") {
      const old = replacing((await db.prepare("SELECT replaces FROM xbot_posts WHERE id = ?1").bind(id).first()) || {});
      if (old && (await db.prepare("SELECT status FROM xbot_posts WHERE id = ?1").bind(id).first("status")) === "unsure") {
        await db.prepare(`UPDATE xbot_posts SET status = 'sent', why = NULL, replaces = NULL, ${FORGET}, at = ?2 WHERE id = ?1 AND status = 'unsure'`).bind(id, now).run();
        return back(`Done. If both replies are on X, delete the old one there: https://x.com/${ACCOUNT}/status/${old.id}`);
      }
      if (old && changed(await db.prepare(`UPDATE xbot_posts SET status = 'sent', reply = ?2, reply_id = ?3, why = NULL, replaces = NULL, ${FORGET}, at = ?4 WHERE id = ?1 AND status IN ('draft', 'failed')`).bind(id, old.text, old.id, now).run())) return back("Kept the reply that's on X.");
      await db.prepare(`UPDATE xbot_posts SET status = 'skipped', ${FORGET}, at = ?2 WHERE id = ?1 AND status IN ('draft', 'failed', 'unsure')`).bind(id, now).run(); return back("Skipped."); }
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
      const [r, j] = await call("Asking X whose account it is", `${API}/users/me`, { headers: { Authorization: `Bearer ${t.access}` } });
      if (!r.ok || !j || !j.data) throw new XError("Asking X whose account it is", r.status, detailOf(j));
      if (j.data.username.toLowerCase() !== ACCOUNT.toLowerCase()) return back(`That was @${j.data.username}, not @${ACCOUNT}. Switch accounts on X, then press Connect again. Nothing was kept.`);
      await put(db, "me", j.data.id, now);
      if (!(await get(db, "connected"))) await put(db, "connected", new Date(now).toISOString().replace(/\.\d+Z$/, "Z"), now);
      await put(db, "misses", "0", now);
      await drop(db, "hold");
      await put(db, "tokens", await seal(env, t), now);
      return back(`Connected as @${j.data.username}. It looks for new tags every two minutes.`);
    } catch (e) { return back(`Not connected. ${String((e && e.message) || e).slice(0, 200)}`); }
  }
  return plain(404, "Not found.");
}
