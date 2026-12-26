"""One question in, one checked answer out (nemdata/src/answer.js), and the draft service it can ask (botdraft.js): a draft's tool calls
are run again here and it has to pass the same checks; whatever goes wrong there, the next writer answers; the address needs a key; and the
bot's own tools are on the development site's MCP server only."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HARNESS = r"""
const { DatabaseSync } = await import("node:sqlite"), { createHash, createHmac } = await import("node:crypto");
const at = process.argv[1], A = await import(at + "answer.js"), D = await import(at + "botdraft.js"), B = await import(at + "bot.js"), M = await import(at + "mcp.js"), { EXTRA } = await import(at + "botextra.js");
const db = new DatabaseSync(":memory:"), hash = (s) => createHash("sha256").update(s).digest("hex"), KEY = "k".repeat(40), OTHER = "o".repeat(40), HMAC = "ab".repeat(32);
db.exec("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT, added TEXT)");
const set = (k, v) => db.prepare("INSERT INTO settings VALUES (?, ?, 'x') ON CONFLICT (key) DO UPDATE SET value = excluded.value").run(k, JSON.stringify(v));
set("answer_keys", { [hash(KEY)]: { name: "pilot" }, [hash(OTHER)]: { name: "other", a_day: 1 } });
const st = (sql) => { let vals = []; const s = { sql, bind(...v) { vals = v; return s; }, async all() { return { results: db.prepare(sql).all(...vals) }; }, async run() { db.prepare(sql).run(...vals); return {}; }, async first(col) { const r = db.prepare(sql).get(...vals); return r === undefined ? null : col ? r[col] ?? null : r; } }; return s; };
const LOG = { prepare: st, batch: async (l) => { for (const s of l) await s.run(); } };
const say = (name, args) => ({ choices: [{ message: { content: "", tool_calls: [{ id: "c1", type: "function", function: { name, arguments: JSON.stringify(args) } }] } }], usage: { prompt_tokens: 1000, completion_tokens: 50 } });
const asked = [];   // which model, each time
// The second reader is happy; the model here looks the price up, then replies.
let round = 0;
const ai = async (model) => { asked.push(model); if (/luna/.test(model)) return say("verdict", { answers: "yes", correct: true }); return round++ % 2 ? say("send_reply", { kind: "answer", text: "Queensland's average price on 25 December 2026 was $33.49/MWh.", figures: [{ shown: "$33.49/MWh", value: 33.49, field: "average_price" }] }) : say("prices", { region: "qld", from: "2026-12-25" }); };
const env = { LOG, SITE_ENV: "dev", SITE: { get: async () => null, head: async () => null }, toPng: async (svg) => new TextEncoder().encode("PNG" + svg.length), AI: { run: ai }, DRAFTS_CLIENT_ID: "id", DRAFTS_CLIENT_SECRET: "secret", DRAFTS_HMAC_SECRET: HMAC };
const now = Date.parse("2026-12-26T03:00:00Z"), body = (price) => ({ tool: "prices", answer: { region: "Queensland", from: "2026-12-25", to: "2026-12-25", average_price: price }, data_version: { version: "1.23.0", generation: "9" }, data_files_version: "1.23.0", credit: "AEMO" });
const call = async (n) => (n === "prices" ? { content: [], structuredContent: body(33.49) } : { structuredContent: { error: "none" } });
const text = (o) => ({ content: [{ type: "text", text: JSON.stringify(o) }] });
const good = (more = {}) => ({ type: "end", ok: true, kind: "answer", text: "Queensland's average price on 25 December 2026 was $33.49/MWh.", figures: [{ shown: "$33.49/MWh", value: 33.49, field: "average_price" }], tool_calls: [{ name: "prices", args: { region: "qld", from: "2026-12-25" }, result: text(body(33.49)), ok: true }], seconds: 18, grok_cost_usd: 0.02, ...more });
// A stand-in for the service: a script of what it sends for each request; it keeps what it was sent, and whether it was hung up on.
const sent = [];
const service = (...scripts) => async (url, init) => {
  if (url.endsWith("/health")) return Response.json({ ok: true, max_jobs: 3 });
  const script = scripts[Math.min(sent.filter((x) => x.of === scripts).length, scripts.length - 1)], mine = { of: scripts, url, headers: init.headers, body: JSON.parse(init.body), signed: createHmac("sha256", HMAC).update(init.headers["X-Timestamp"] + init.body).digest("hex") === init.headers["X-Signature"], left: false };
  sent.push(mine);
  init.signal.addEventListener("abort", () => { mine.left = true; });
  if (typeof script === "number") return new Response("no", { status: script });
  const enc = new TextEncoder();
  return new Response(new ReadableStream({ async start(c) {
    init.signal.addEventListener("abort", () => { try { c.error(new Error("aborted")); } catch {} });
    for (const line of script) { if (typeof line === "number") { await new Promise((r) => setTimeout(r, line)); continue; } try { c.enqueue(enc.encode(typeof line === "string" ? line : JSON.stringify(line) + "\n")); } catch { return; } }
    try { c.close(); } catch {}
  } }));
};
const out = {}, Q = { question: "What was Queensland's average price on 25 December 2026?" };
const run = async (fetcher, { q = Q, writers = ["draft", "anthropic/claude-haiku-5.5"], cfg = {}, ...more } = {}) => { set("answer_writers", writers); set("draft_service", { url: "https://drafts.example", secrets: "DRAFTS", ...cfg }); round = 0; asked.length = 0; const lines = []; const r = await A.answer(env, { said: [], theirs: "", ...q }, { now, call, fetcher, progress: (l) => lines.push(l.type + (l.why ? `: ${l.why}` : "")), ...more }); delete r.trace; return { ...r, lines, models: [...asked] }; };
await A.serveAnswer(new Request("https://dev.example/v1/answer/x"), env, null, now);   // makes the tables
out.good = await run(service([{ type: "queued", position: 0, median_seconds: 18 }, " ", { type: "started" }, { type: "tool", name: "prices" }, " ", good()]));
out.request = (({ url, headers, body: b, signed }) => ({ url, signed, id: headers["CF-Access-Client-Id"], keys: Object.keys(b).sort(), question: b.question, now: b.now, mcp: b.mcp_url, prompt: b.prompt }))(sent[0]);
out.differ = (await run(service([good({ tool_calls: [{ name: "prices", args: { region: "qld" }, result: text(body(40)), ok: true }] })]))).drafts;
// A figure that isn't in the data: put right once, or not.
const wrong = good({ text: "Queensland's average price on 25 December 2026 was $99.10/MWh.", figures: [{ shown: "$99.10/MWh", value: 99.1, field: "average_price" }] });
out.fixed = await run(service([wrong], [good()])); out.fixAsked = sent.at(-1).body; out.fixUrl = sent.at(-1).url;
out.twice = await run(service([wrong], [wrong]));
for (const code of ["busy", "limit", "paused", "timeout", "mcp", "grok"]) (out.codes = out.codes || {})[code] = (({ text: t, writer, fallback }) => ({ t: !!t, writer, fallback }))(await run(service([{ type: "end", ok: false, error: { code, message: "x" } }])));
out.refused = (await run(service(403))).fallback; out.cut = (await run(service([{ type: "started" }]))).fallback; out.down = (await run(async () => { throw new Error("no route"); })).fallback;
// Ten to end first at 30 seconds each, three together, is over the wait: it hangs up at once. So does a wait that runs out.
out.five = (await run(service([{ type: "queued", position: 8, median_seconds: 30 }, { type: "started" }, good()]))).writer;
out.queue = (await run(service([{ type: "queued", position: 10, median_seconds: 30 }, 5000, good()]))).fallback; out.queueLeft = sent.at(-1).left;
out.short = (await run(service([{ type: "queued", position: 2, median_seconds: 30 }, { type: "started" }, good()]))).writer;
out.slow = (await run(service([{ type: "started" }, 3000, good()]), { cfg: { wait: 0.2 } })).fallback; out.slowLeft = sent.at(-1).left;
const gone = new AbortController(); setTimeout(() => gone.abort(), 60); out.left = await run(service([{ type: "started" }, 3000, good()]), { signal: gone.signal }); out.leftThere = sent.at(-1).left;
// An effort named: sent with the draft, not with its fix, and given its own time.
out.effort = await run(service([{ ...wrong, effort: "high", reasoning_tokens: 900 }], [{ ...good(), effort: "high", reasoning_tokens: 300 }]), { writers: ["draft:high", "anthropic/claude-haiku-5.5"], cfg: { wait: 0.05 } }); const longer = await run(service([good()]), { writers: ["draft:xhigh@600"] }); out.longer = [longer.writer, sent.at(-1).body.effort, sent.at(-1).body.job_seconds];
out.effortSent = sent.slice(-3, -1).map((s) => [s.body.effort ?? null, s.body.job_seconds ?? null, s.url.endsWith("/fix")]); out.effortBad = (await run(service([good()]), { writers: ["draft:most", "draft:high@900", "draft"] })).writer;
// The day's allowance, and no service at all.
db.prepare("DELETE FROM draft_use").run(); const calls = sent.length; out.allowed = [(await run(service([good()]), { cfg: { a_day: 1 } })).writer, (await run(service([good()]), { cfg: { a_day: 1 } })).fallback]; out.allowedSent = sent.length - calls;
out.unset = (await run(service([good()]), { cfg: { url: "" } })).fallback; out.alone = await run(null, { writers: [] });
env.AI.run = async () => { throw new Error("no credit"); }; out.nobody = await run(service([{ type: "end", ok: false, error: { code: "busy" } }])); env.AI.run = ai;
out.opinion = await run(service([good({ kind: "opinion", text: "", figures: [] })]));
out.readers = [A.readerFor("draft"), A.readerFor("anthropic/claude-haiku-5.5"), A.readerFor("openai/gpt-6-luna")];
out.same = [D.sameAnswer(body(1), text(body(1))), D.sameAnswer(body(1), JSON.stringify(body(2))), D.sameAnswer({ structuredContent: body(1) }, { output: [{ text: JSON.stringify(body(1)) }] }), D.sameAnswer(body(1), "a picture"), D.sameAnswer({ error: "a" }, text({ error: "b" }))];
// Two at once: each has its own draft, tool results, fix and saved answer, whichever ends first.
const pair = { a: ["qld", 33.49, "Queensland"], b: ["vic", 71.2, "Victoria"] }, heard = [], both = {};
const say2 = (k, price) => ({ type: "end", ok: true, kind: "answer", text: `${pair[k][2]}'s average price on 25 December 2026 was $${price}/MWh.`, figures: [{ shown: `$${price}/MWh`, value: price, field: "average_price" }], tool_calls: [{ name: "prices", args: { region: pair[k][0], from: "2026-12-25" }, result: text({ ...body(pair[k][1]), answer: { ...body(pair[k][1]).answer, region: pair[k][2] } }), ok: true }], seconds: 10 });
const twin = async (url, init) => {
  const b = JSON.parse(init.body), fix = url.endsWith("/fix"), k = fix ? Object.keys(both).find((x) => url.includes(both[x])) : /Victoria/.test(b.question) ? "b" : "a";
  if (!fix) both[k] = b.id;
  heard.push([k, fix ? "fix" : "draft", url.replace("https://drafts.example", "").replace(b.id || "-", "ID"), init.headers["X-Signature"].slice(0, 8), fix ? JSON.stringify(b.problems) : ""]);
  // a: slow, and wrong at first, with b's figure; b: right away.
  const wait = k === "a" ? 120 : 15, end = k === "a" && !fix ? say2("a", 71.2) : say2(k, pair[k][1]), enc = new TextEncoder();
  return new Response(new ReadableStream({ async start(c) { for (const l of [{ type: "queued", position: 0, median_seconds: 20 }, { type: "started" }]) c.enqueue(enc.encode(JSON.stringify(l) + "\n")); await new Promise((r) => setTimeout(r, wait)); c.enqueue(enc.encode(JSON.stringify(end) + "\n")); c.close(); } }));
};
set("answer_writers", ["draft", "anthropic/claude-haiku-5.5"]); set("draft_service", { url: "https://drafts.example", secrets: "DRAFTS", a_day: 999 });
const each = async (n, a) => { await new Promise((r) => setTimeout(r, 5 + Math.random() * 20)); const k = Object.keys(pair).find((x) => pair[x][0] === a.region), b = body(pair[k][1]); return { content: [], structuredContent: { ...b, answer: { ...b.answer, region: pair[k][2] } } }; };
const ends = [], ask2 = async (k) => { const r = await A.serveAnswer(new Request("https://dev.example/v1/answer", { method: "POST", headers: { Authorization: `Bearer ${KEY}` }, body: JSON.stringify({ question: `What was ${pair[k][2]}'s average price on 25 December 2026?`, stream: k === "a" }) }), env, null, now, { call: each, fetcher: twin }); const t = (await r.text()).trim().split("\n").pop(); ends.push(k); return JSON.parse(t); };
const [ra, rb] = await Promise.all([ask2("a"), ask2("b")]);
const kept = (id) => { const r = db.prepare("SELECT body, trace FROM answers WHERE id = ?").get(id); return { text: JSON.parse(r.body).text, tools: JSON.parse(r.trace).trace[0].steps.filter((s) => s.tool).map((s) => s.args.region) }; };
out.two = { ends, heard, a: ra, b: rb, ids: both, kept: { a: kept(ra.id), b: kept(rb.id) } };
// The address.
set("answer_writers", ["anthropic/claude-haiku-5.5"]);
const go = async (path, { method = "GET", key = KEY, body: b, when = now } = {}) => { const r = await A.serveAnswer(new Request("https://dev.example/v1/answer" + path, { method, headers: { ...(key ? { Authorization: `Bearer ${key}` } : {}) }, ...(b !== undefined ? { body: typeof b === "string" ? b : JSON.stringify(b) } : {}) }), env, null, when, { call, fetcher: async (u, i) => (u.endsWith("/health") && i.headers["CF-Access-Client-Id"] === "id" ? Response.json({ ok: true, job: null }) : new Response("", { status: 403 })) }); const t = await r.text(); let j = null; try { j = JSON.parse(t); } catch {} return { status: r.status, type: r.headers.get("content-type"), robots: r.headers.get("x-robots-tag"), j, t }; };
round = 0; out.post = await go("", { method: "POST", body: Q }); const id = out.post.j.id;
out.saved = (await go("/" + id)).j; out.others = (await go("/" + id, { key: OTHER })).status;
db.prepare("UPDATE answers SET svg = '<svg/>' WHERE id = ?").run(id); out.png = await go(`/${id}/chart.png`, { key: null }); out.noPng = (await go(`/${"0".repeat(32)}/chart.png`)).status;
out.keys = [(await go("", { method: "POST", key: null, body: Q })).status, (await go("", { method: "POST", key: "z".repeat(40), body: Q })).status, (await go("", { method: "PUT", body: Q })).status];
out.bad = await Promise.all(["not json", {}, { question: "x".repeat(1001) }, { question: "x", longest: 5000 }, { question: "x", said_before: "hi" }, { question: "x", stream: "yes" }].map(async (b) => { const r = await go("", { method: "POST", body: b }); return [r.status, r.j.error]; }));
round = 0; out.first = (await go("", { method: "POST", key: OTHER, body: Q })).status; out.second = (await go("", { method: "POST", key: OTHER, body: Q })).status; round = 0; out.nextDay = (await go("", { method: "POST", key: OTHER, body: Q, when: now + 864e5 + 1 })).status;
round = 0; out.stream = (await go("", { method: "POST", body: { ...Q, stream: true } })); out.stream.lines = out.stream.t.trim().split("\n").map((l) => JSON.parse(l));
db.prepare("INSERT INTO answers (id, who, at, question, status) VALUES (?, 'pilot', ?, 'q', 'working')").run("1".repeat(32), now); out.working = [(await go("/" + "1".repeat(32))).status, (await go("/" + "1".repeat(32), { when: now + 7 * 60e3 })).j.status];
set("draft_service", { url: "https://drafts.example", secrets: "DRAFTS", a_day: 9 }); out.writers = [(await go("/writers")).j, (await go("/writers", { key: null })).status];
out.kept = db.prepare("SELECT status, writer, usd, length(trace) AS t FROM answers WHERE id = ?").get(id);
// One writer on its own, with its workings.
const trial = async (writer) => { round = 0; const r = await B.serveBotTry(new Request("https://dev.example/api/bot-try", { method: "POST", headers: { "X-Nemdata-Test": "1" }, body: JSON.stringify({ ...Q, writer }) }), env, null, now); return [r.status, await r.json()]; };
out.trial = [await trial("anthropic/claude-haiku-5.5"), await trial("nobody"), await trial("draft")];
// The bot's tools, beside the server's.
const rpc = async (method, params, extra) => { const r = await M.serveMcp(new Request("https://dev.example/mcp", { method: "POST", body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) }), env, now, {}, null, extra); return (await r.json()); };
const names = async (extra) => (await rpc("tools/list", {}, extra)).result.tools.map((t) => t.name); const plain = await names(null), more = await names(EXTRA); out.tools = { same: plain.every((n, i) => more[i] === n), added: more.slice(plain.length).sort() };
out.sum = await rpc("tools/call", { name: "calculate", arguments: { what: "both", sum: "total", numbers: [1.5, 2] } }, EXTRA); out.badSum = (await rpc("tools/call", { name: "calculate", arguments: { what: "x", sum: "quotient", numbers: [1] } }, EXTRA)).result.isError;
out.fact = await rpc("tools/call", { name: "about_the_market", arguments: { topics: "nem" } }, EXTRA); out.noFact = await rpc("tools/call", { name: "about_the_market", arguments: { topics: "nem" } }, null);
out.sourced = A.sourced([{ shown: "$33.49/MWh", value: 33.49, field: "average_price" }, { shown: "7", value: 7, field: "x" }], [{ result: { answer: { average_price: 33.49 } }, tool: "prices", args: { a: 1 }, data_version: "1.2", credit: "AEMO" }]);
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't installed")
class Answer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata/src").as_uri() + "/"], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.out = json.loads(r.stdout)

    def test_a_draft_that_passes(self):
        r = self.out["good"]
        self.assertEqual((r["status"], r["writer"], r["reader"], r["fallback"]), ("answered", "draft", "openai/gpt-6-luna", []))
        self.assertEqual(r["models"], ["openai/gpt-6-luna"], "only the second reading is paid for here")
        self.assertEqual(r["lines"], ["writer", "queued", "started", "tool", "checking"])
        self.assertEqual(r["figures"], [{"shown": "$33.49/MWh", "value": 33.49, "field": "average_price", "tool": "prices", "args": {"region": "qld", "from": "2026-12-25"}, "data_version": "1.23.0", "credit": "AEMO"}])
        self.assertEqual((r["drafts"]["calls"], r["drafts"]["differ"], r["drafts"]["unsure"], r["drafts"]["service_seconds"]), (1, 0, 0, 18))

    def test_what_the_service_is_sent(self):
        r = self.out["request"]
        self.assertEqual((r["url"], r["signed"], r["id"], r["mcp"]), ("https://drafts.example/draft", True, "id", "https://nemdata-dev.gencost2050.au/mcp"))
        self.assertEqual(r["keys"], ["id", "mcp_url", "now", "prompt", "question", "said_before"])
        self.assertIn("It is now 13:00 on Saturday 2026-12-26, NEM time", r["now"])
        for words in ("kind is one of: answer, report, not_in_data", "figures has every figure in the text", "National Electricity Market"):
            self.assertIn(words, r["prompt"])
        for words in ("send_reply", "open_tools"):
            self.assertNotIn(words, r["prompt"])

    def test_calls_run_again_that_differ_are_counted(self):
        self.assertEqual((self.out["differ"]["differ"], self.out["differ"]["differed"][0]["tool"]), (1, "prices"))
        self.assertEqual(self.out["same"], [True, False, True, None, True])

    def test_a_wrong_figure_is_put_right_once(self):
        r = self.out["fixed"]
        self.assertEqual((r["status"], r["writer"], r["drafts"]["drafts"]), ("answered", "draft", 2))
        self.assertTrue(self.out["fixUrl"].endswith("/fix"))
        self.assertIn("99.1", json.dumps(self.out["fixAsked"]["problems"]))
        self.assertIn("finish with the JSON block again", self.out["fixAsked"]["next"])
        r = self.out["twice"]
        self.assertEqual((r["status"], r["writer"], r["fallback"]), ("answered", "anthropic/claude-haiku-5.5", [{"writer": "draft", "why": "failed the check"}]))

    def test_whatever_goes_wrong_the_next_writer_answers(self):
        for code, r in self.out["codes"].items():
            self.assertEqual(r, {"t": True, "writer": "anthropic/claude-haiku-5.5", "fallback": [{"writer": "draft", "why": code}]})
        self.assertEqual([self.out[k][0]["why"] for k in ("refused", "cut", "down", "unset")], ["http 403", "cut off", "unreachable", "not set up"])
        self.assertEqual((self.out["alone"]["writer"], self.out["alone"]["fallback"]), ("anthropic/claude-haiku-5.5", []), "with no list, the model as before")
        r = self.out["nobody"]
        self.assertEqual((r["status"], r["text"], len(r["fallback"])), ("failed", None, 2))

    def test_it_hangs_up_rather_than_wait_too_long(self):
        self.assertEqual((self.out["queue"][0]["why"], self.out["queueLeft"]), ("queue", True))
        self.assertEqual((self.out["short"], self.out["five"]), ("draft", "draft"), "a short queue is waited for")
        self.assertEqual((self.out["slow"][0]["why"], self.out["slowLeft"]), ("slow", True))
        self.assertEqual((self.out["left"]["status"], self.out["leftThere"], self.out["left"]["models"]), ("failed", True, []), "nobody is there to answer")

    def test_two_at_once_stay_apart(self):
        t = self.out["two"]
        self.assertEqual(t["ends"], ["b", "a"], "the later one can end first")
        self.assertEqual((t["a"]["id"], t["b"]["id"]), (t["ids"]["a"], t["ids"]["b"]), "each answer comes with the id its draft was asked under")
        self.assertNotEqual(t["a"]["id"], t["b"]["id"])
        self.assertEqual((t["a"]["text"], t["b"]["text"]), ("Queensland's average price on 25 December 2026 was $33.49/MWh.", "Victoria's average price on 25 December 2026 was $71.2/MWh."))
        self.assertEqual([(x["figures"][0]["value"], x["figures"][0]["args"]["region"], x["writer"]) for x in (t["a"], t["b"])], [(33.49, "qld", "draft"), (71.2, "vic", "draft")])
        self.assertEqual([(k, what) for k, what, *_ in t["heard"] if what == "fix"], [("a", "fix")], "only the wrong one is sent back, under its own id")
        self.assertIn("71.2", next(x[4] for x in t["heard"] if x[1] == "fix"), "the other one's figure isn't in its data")
        self.assertEqual(len({x[3] for x in t["heard"]}), 3, "each request has a signature of its own")
        self.assertEqual(t["kept"], {"a": {"text": t["a"]["text"], "tools": ["qld"]}, "b": {"text": t["b"]["text"], "tools": ["vic"]}})

    def test_an_effort_by_name(self):
        r = self.out["effort"]
        self.assertEqual((r["status"], r["writer"], r["reader"], r["drafts"]["effort"], r["drafts"]["reasoning_tokens"]), ("answered", "draft:high", "openai/gpt-6-luna", "high", 1200))
        self.assertEqual(self.out["effortSent"], [["high", 300, False], [None, None, True]], "the fix keeps its draft's")
        self.assertEqual(self.out["longer"], ["draft:xhigh@600", "xhigh", 600])
        self.assertEqual(self.out["effortBad"], "draft", "one that doesn't exist is passed over")
        self.assertNotIn("effort", self.out["request"]["keys"], "left out, the service's own")

    def test_the_days_allowance(self):
        first, second = self.out["allowed"]
        self.assertEqual((first, second[0]["why"], self.out["allowedSent"]), ("draft", "the day's allowance is used", 1))

    def test_what_isnt_for_the_data(self):
        self.assertEqual((self.out["opinion"]["status"], self.out["opinion"]["writer"]), ("declined", "draft"))
        self.assertEqual(self.out["readers"], ["openai/gpt-6-luna", "openai/gpt-6-luna", "anthropic/claude-haiku-5.5"], "never its own maker's")

    def test_the_address(self):
        r = self.out["post"]
        self.assertEqual((r["status"], r["robots"]), (200, "noindex, nofollow"))
        self.assertEqual(set(r["j"]), {"id", "status", "text", "figures", "chart", "writer", "reader", "fallback", "seconds", "usd"})
        self.assertEqual((self.out["saved"], self.out["others"]), (r["j"], 404))
        self.assertEqual((self.out["png"]["status"], self.out["png"]["type"], self.out["noPng"]), (200, "image/png", 404))
        self.assertEqual(self.out["keys"], [401, 401, 405])
        self.assertEqual([x[0] for x in self.out["bad"]], [400] * 6)
        self.assertEqual((self.out["first"], self.out["second"], self.out["nextDay"]), (200, 429, 200))
        self.assertEqual(self.out["working"], [202, "failed"])
        self.assertEqual((self.out["kept"]["status"], self.out["kept"]["writer"]), ("answered", "anthropic/claude-haiku-5.5"))
        self.assertGreater(self.out["kept"]["usd"], 0)
        got, no_key = self.out["writers"]
        self.assertEqual((got["writers"], got["draft"]["set_up"], got["draft"]["a_day"], got["draft"]["service"], no_key), (["anthropic/claude-haiku-5.5"], True, 9, {"ok": True, "job": None}, 401))

    def test_one_writer_on_its_own(self):
        (status, haiku), (bad, _), (_, draft) = self.out["trial"]
        self.assertEqual((status, haiku["writer"], bad), (200, "anthropic/claude-haiku-5.5", 400))
        self.assertTrue(haiku["steps"] and isinstance(haiku["results"], list) and haiku["trace"])
        self.assertEqual((draft["status"], draft["fallback"][0]["writer"]), ("failed", "draft"), "nobody else answers for it")

    def test_step_by_step(self):
        lines = self.out["stream"]["lines"]
        self.assertEqual((self.out["stream"]["type"], [x["type"] for x in lines]), ("application/x-ndjson; charset=utf-8", ["started", "writer", "end"]))
        self.assertEqual((lines[-1]["status"], lines[-1]["id"]), ("answered", lines[0]["id"]))

    def test_the_bots_tools_are_extra(self):
        self.assertTrue(self.out["tools"]["same"], "the server's own come first, unchanged")
        self.assertEqual(self.out["tools"]["added"], ["about_the_market", "calculate", "chart_stats", "draw_chart", "draw_table", "fleet_capacity_factor", "right_now", "trading_day_prices"])
        self.assertEqual((json.loads(self.out["sum"]["result"]["content"][0]["text"])["calculated"]["result"], self.out["badSum"]), (3.5, True))
        self.assertIn("National Electricity Market", self.out["fact"]["result"]["content"][0]["text"])
        self.assertIn("Unknown tool", self.out["noFact"]["error"]["message"], "not on production")

    def test_where_a_figure_came_from(self):
        first, second = self.out["sourced"]
        self.assertEqual((first["tool"], first["data_version"], first["credit"], second["tool"]), ("prices", "1.2", "AEMO", None))


if __name__ == "__main__":
    unittest.main()
