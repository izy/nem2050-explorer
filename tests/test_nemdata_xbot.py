"""The X account's replies (nemdata/src/xbot.js), with a real SQLite database and stand-ins for X and the AI: it answers
only people who wrote to it, once each, never someone who asked it to stop, and nothing goes out without a person unless
it's switched to automatic."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HARNESS = r"""
import { DatabaseSync } from "node:sqlite";
const x = await import(process.argv[1]);
const out = {};
const SITE = "https://nemdata.gencost2050.au", NOW = Date.parse("2026-12-26T00:00:00Z"), MIN = 60e3;

// D1 on SQLite.
function d1() {
  const db = new DatabaseSync(":memory:");
  const wrap = (sql, args = []) => ({
    bind: (...a) => wrap(sql, a),
    async run() { const r = db.prepare(sql).run(...args); return { meta: { changes: Number(r.changes) } }; },
    async first(col) { const r = db.prepare(sql).get(...args); return r ? (col ? r[col] : { ...r }) : null; },
    async all() { return { results: db.prepare(sql).all(...args).map((r) => ({ ...r })) }; },
  });
  db.exec("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT, added TEXT); INSERT INTO settings VALUES ('alert_email_to', 'someone@example.com', ''); CREATE TABLE alert_emails (ts TEXT, env TEXT, state TEXT, kind TEXT, issue INTEGER, subject TEXT, ok INTEGER, error TEXT)");
  return { prepare: (sql) => wrap(sql), raw: db };
}

// Cloudflare Access: a real signed token.
const pair = await crypto.subtle.generateKey({ name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"]);
const jwk = { ...(await crypto.subtle.exportKey("jwk", pair.publicKey)), kid: "k" };
const enc = (o) => Buffer.from(typeof o === "string" ? o : JSON.stringify(o)).toString("base64url");
const head = `${enc({ alg: "RS256", kid: "k" })}.${enc({ aud: "aud", iss: "https://team.test", exp: NOW / 1000 + 9e6, email: "me@example.com" })}`;
const pass = `${head}.${Buffer.from(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", pair.privateKey, new TextEncoder().encode(head))).toString("base64url")}`;

// X, and what it was asked.
let X;
const fresh = () => { X = { asked: [], sent: [], mentions: [], who: "NEMdata", tokenN: 0, refuse: null, sendStatus: 201 }; };
globalThis.fetch = async (url, init = {}) => {
  url = String(url); X.asked.push([init.method || "GET", url]);
  const ok = (o, status = 200) => new Response(JSON.stringify(o), { status });
  if (url.includes("/cdn-cgi/access/certs")) return ok({ keys: [jwk] });
  if (url.endsWith("/oauth2/token")) { X.token = [init.headers.Authorization, Object.fromEntries(new URLSearchParams(init.body))]; if (X.refuse) return ok({ error: "invalid_request", error_description: "Value passed for the token was invalid." }, 400); X.tokenN++; return ok({ access_token: `access${X.tokenN}`, refresh_token: `refresh${X.tokenN}`, expires_in: 7200 }); }
  if (url.endsWith("/users/me")) return ok({ data: { id: "1", username: X.who } });
  if (url.includes("/users/1/mentions")) { X.bearer = init.headers.Authorization; if (X.down) return ok({ title: "Service Unavailable" }, 503); return ok(X.mentions.shift() || { meta: { result_count: 0 } }); }
  if (url.endsWith("/media/upload")) { X.media = [init.body.get("media_category"), init.body.get("media").type, init.headers["Content-Type"] || null]; return X.noPictures ? ok({ detail: "Missing scope" }, 403) : ok({ data: { id: "777" } }); }
  if (url.endsWith("/tweets")) { X.sent.push(JSON.parse(init.body)); if (X.sendStatus === "lost") throw new Error("socket closed"); return X.sendStatus === 201 ? ok({ data: { id: `9${X.sent.length}` } }, 201) : ok({ detail: "Not allowed" }, X.sendStatus); }
  throw new Error(`unexpected ${url}`);
};
const post = (id, author, text, extra = {}) => ({ id, author_id: author, text, conversation_id: extra.conversation_id || id, created_at: "2026-12-26T00:00:00Z", ...extra });
const users = [{ id: "1", username: "NEMdata" }, { id: "2", username: "alice" }, { id: "3", username: "bob" }, { id: "4", username: "carol" }];
const mentions = (data, tweets = []) => ({ data, includes: { users, tweets }, meta: { newest_id: data[0].id, result_count: data.length } });

// The AI: always this reply, which needs no data (a fixed line), or one it can't stand behind.
const say = (name, args) => ({ content: [{ type: "tool_use", id: "t", name, input: args }], usage: { input_tokens: 1000, output_tokens: 10 } });
const world = () => { x.resetForTests(); fresh(); const mails = [], posts = [];
  const env = { X_CLIENT_ID: "client", X_CLIENT_SECRET: "secret", LOG: d1(), ACCESS_TEAM_DOMAIN: "team.test", ACCESS_AUD: "aud", ADMIN_EMAIL: "me@example.com",
    ALERT_EMAIL: { async send(m) { mails.push(m); return { messageId: "m" }; } }, AI: { async run(model, input) { posts.push(JSON.stringify(input.messages)); if (env.aiDown) throw new Error("no credit"); return say("send_reply", { kind: env.kind || "outside", text: "", figures: [] }); } } };
  return { env, mails, posts }; };
const go = (env, path, { method = "GET", body, headers = {}, now = NOW, token = pass } = {}) => x.serveX(new Request(`${SITE}${path}`, { method, headers: { ...(token ? { "Cf-Access-Jwt-Assertion": token } : {}), ...(body ? { "Content-Type": "application/x-www-form-urlencoded", Origin: SITE } : {}), ...headers }, body: body ? new URLSearchParams(body).toString() : undefined }), env, now);
const press = async (env, body, now = NOW) => decodeURIComponent((await go(env, "/admin/x/do", { method: "POST", body, now })).headers.get("location"));
const connect = async (env, now = NOW) => { const r = await go(env, "/admin/x/connect", { now }); const u = new URL(r.headers.get("location")); const c = await go(env, `/admin/x/callback?state=${u.searchParams.get("state")}&code=abc`, { now }); return { u, said: decodeURIComponent(c.headers.get("location")) }; };
const rows = (env) => Object.fromEntries(env.LOG.raw.prepare("SELECT * FROM xbot_posts").all().map((r) => [r.id, { ...r }]));

{ // Off without keys, or before it's connected; shut without Access, and to another site's form.
  const { env } = world();
  out.noKeys = await x.xbot({ LOG: env.LOG }, null, NOW);
  out.notConnected = await x.xbot(env, null, NOW);
  out.askedBefore = X.asked.length;
  out.noToken = (await go(env, "/admin/x", { token: null })).status;
  out.otherSite = (await go(env, "/admin/x/do", { method: "POST", body: { do: "auto" }, headers: { Origin: "https://evil.example" } })).status;
  out.keysPage = (await (await go({ ...env, X_CLIENT_ID: "" }, "/admin/x")).text()).includes("X_CLIENT_ID");
}
{ // Connecting: PKCE, the right account only, tokens kept encrypted.
  const { env } = world(); X.who = "someone_else";
  out.wrongAccount = (await connect(env)).said;
  out.wrongKept = env.LOG.raw.prepare("SELECT COUNT(*) AS n FROM xbot_state WHERE key = 'tokens'").get().n;
  X.who = "NEMdata";
  const c = await connect(env);
  out.connected = c.said; out.authorize = Object.fromEntries(c.u.searchParams); out.tokenAsked = X.token;
  out.stored = env.LOG.raw.prepare("SELECT value FROM xbot_state WHERE key = 'tokens'").get().value;
  out.badState = decodeURIComponent((await go(env, "/admin/x/callback?state=nope&code=abc")).headers.get("location"));
}
{ // A round of tags: one question, one with the post it answers, a retweet, its own post, a stop.
  const { env, mails, posts } = world(); await connect(env);
  X.mentions = [mentions([post("15", "3", "@NEMdata stop"), post("14", "1", "@NEMdata me"), post("13", "2", "RT @NEMdata", { referenced_tweets: [{ type: "retweeted", id: "5" }] }),
    post("12", "4", "@alice @NEMdata is this right?", { referenced_tweets: [{ type: "replied_to", id: "8" }], in_reply_to_user_id: "2" }), post("11", "2", "@NEMdata price in Perth? https://t.co/a")],
    [post("8", "2", "Wind made 80% of our power")])];
  await x.xbot(env, null, NOW + MIN);
  out.first = X.asked.find((a) => a[1].includes("/mentions"))[1];
  const r = rows(env);
  out.round = Object.fromEntries(Object.entries(r).map(([k, v]) => [k, v.status]));
  out.sentBeforeApproval = X.sent.length; out.contextSeen = posts.some((p) => p.includes("Wind made 80%"));
  out.mail = mails.map((m) => [m.subject, m.text]);
  out.page = await (await go(env, "/admin/x", { now: NOW + 2 * MIN })).text();
  // Sending: once only, changed by the person, and the context forgotten.
  out.sent1 = await press(env, { do: "send", id: "11", text: "Not in the NEM, sorry." });
  out.sent2 = await press(env, { do: "send", id: "11", text: "Again" });
  out.sends = X.sent; out.link = await press(env, { do: "send", id: "12", text: "See https://a.com" }); out.long = await press(env, { do: "send", id: "12", text: "y".repeat(281) });
  X.sendStatus = 403; out.refused = [await press(env, { do: "send", id: "12", text: "Hi" }), rows(env)["12"].status];
  X.sendStatus = "lost"; out.lost = [await press(env, { do: "send", id: "12", text: "Hi" }), rows(env)["12"].status];
  X.sendStatus = 201; out.afterLost = await press(env, { do: "send", id: "12", text: "Hi" });
  await press(env, { do: "skip", id: "12" }); out.forgotten = [rows(env)["11"].context, rows(env)["12"].context, rows(env)["12"].status];
  // Next round: only newer posts; people talking to each other under its reply aren't for it; bob asked it to stop.
  X.mentions = [mentions([post("24", "2", "@NEMdata please stop replying to me"), post("23", "3", "@NEMdata prices?"), post("22", "2", "@bob @NEMdata agreed", { conversation_id: "11", in_reply_to_user_id: "3" }), post("21", "2", "@NEMdata and Darwin?", { conversation_id: "11", in_reply_to_user_id: "1" })])];
  await x.xbot(env, null, NOW + 3 * MIN);
  out.since = X.asked.filter((a) => a[1].includes("/mentions")).at(-1)[1].includes("since_id=15");
  out.round2 = Object.fromEntries(Object.entries(rows(env)).filter(([k]) => k > "20").map(([k, v]) => [k, v.status]));
  X.mentions = [mentions([post("26", "4", "@NEMdata and Darwin?", { conversation_id: "11", in_reply_to_user_id: "1" }), post("25", "4", "@bob @NEMdata agreed", { conversation_id: "11", in_reply_to_user_id: "3" })])]; await x.xbot(env, null, NOW + 4 * MIN);
  out.aside = [rows(env)["25"].status, rows(env)["26"].status];
  X.mentions = [mentions([post("27", "4", "@NEMdata and by quarter?", { conversation_id: "11", in_reply_to_user_id: "4" })])]; await x.xbot(env, null, NOW + 4.5 * MIN); out.ownThread = rows(env)["27"].status;
  // The same posts again change nothing.
  X.mentions = [mentions([post("26", "4", "@NEMdata and Darwin?")])]; const before = JSON.stringify(rows(env)); await x.xbot(env, null, NOW + 5 * MIN); out.noRepeat = JSON.stringify(rows(env)) === before;
}
{ // Automatic, paused, nothing to say, renewal, and faults.
  const { env, mails } = world(); await connect(env);
  await press(env, { do: "auto" }); X.mentions = [mentions([post("31", "2", "@NEMdata Perth?")])]; await x.xbot(env, null, NOW + MIN);
  out.auto = [X.sent.length, rows(env)["31"].status, X.sent[0].reply.in_reply_to_tweet_id];
  env.kind = "nothing"; X.mentions = [mentions([post("32", "2", "@NEMdata buy crypto")])]; await x.xbot(env, null, NOW + 3 * MIN); out.nothing = [X.sent.length, rows(env)["32"].status];
  await press(env, { do: "pause" }); const n = X.asked.length; out.paused = [await x.xbot(env, null, NOW + 5 * MIN), X.asked.length === n]; await press(env, { do: "resume" });
  await x.xbot(env, null, NOW + 115 * MIN); out.renewed = [X.token[1], X.bearer];
  X.down = true; for (const m of [117, 119, 121, 123]) await x.xbot(env, null, NOW + m * MIN); out.faults = mails.map((m) => m.subject);
  X.down = false; env.kind = "outside"; env.aiDown = true; X.mentions = [mentions([post("33", "2", "@NEMdata Perth?")])]; for (const m of [125, 127, 129, 131]) await x.xbot(env, null, NOW + m * MIN);
  out.aiDown = [rows(env)["33"].status, rows(env)["33"].tries, mails.map((m) => m.subject).at(-1)];
}
{ const { env, mails } = world(); await connect(env); X.refuse = true; for (const m of [115, 117, 119]) await x.xbot(env, null, NOW + m * MIN); out.reconnect = mails.map((m) => m.subject); }
{ // Some people are answered by itself, the rest wait.
  const { env, mails } = world(); await connect(env); out.added = await press(env, { do: "always", who: "@Alice" }); out.badName = await press(env, { do: "always", who: "no such person!" });
  X.mentions = [mentions([post("52", "4", "@NEMdata Perth?"), post("51", "2", "@NEMdata Perth?")])]; await x.xbot(env, null, NOW + MIN);
  out.some = [rows(env)["51"].status, rows(env)["52"].status, X.sent.length, mails.length, mails[0].text.includes("@carol"), mails[0].text.includes("@alice")];
  out.somePage = (await (await go(env, "/admin/x")).text()).includes("@alice ✕");
  await press(env, { do: "ask", who: "alice" }); X.mentions = [mentions([post("53", "2", "@NEMdata Perth?")])]; await x.xbot(env, null, NOW + 3 * MIN); out.noLonger = rows(env)["53"].status;
}
{ // A drafted chart: shown on the page, sent as a picture, and held back if X won't take it.
  const { env } = world(); env.toPng = async (svg) => new TextEncoder().encode(`png of ${svg}`); await connect(env); X.mentions = [mentions([post("61", "4", "@NEMdata chart?")])]; await x.xbot(env, null, NOW + MIN);
  env.LOG.raw.prepare("UPDATE xbot_posts SET chart = '<svg>c</svg>' WHERE id = '61'").run();
  out.chartPage = (await (await go(env, "/admin/x")).text()).includes('src="/admin/x/chart?id=61"'); const pic = await go(env, "/admin/x/chart?id=61"); out.chartShown = [await pic.text(), pic.headers.get("content-type")]; out.chartShut = (await go(env, "/admin/x/chart?id=61", { token: null })).status;
  X.noPictures = true; out.noPictures = [await press(env, { do: "send", id: "61", text: "Here it is." }), X.sent.length, rows(env)["61"].status]; X.noPictures = false;
  await press(env, { do: "send", id: "61", text: "Here it is." }); out.withPicture = [X.sent[0], X.media, rows(env)["61"].chart];
}
{ // One person can't use it all up.
  const { env } = world(); await connect(env); const many = Array.from({ length: 24 }, (_, i) => post(String(140 - i), "2", `@NEMdata Perth ${i}?`)); X.mentions = [mentions(many)];
  for (let i = 0; i < 9; i++) await x.xbot(env, null, NOW + i * MIN); const c = {}; for (const r of Object.values(rows(env))) c[r.status] = (c[r.status] || 0) + 1; out.limit = c;
}
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't here")
class XBot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--no-warnings", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata" / "src" / "xbot.js").as_uri()],
                             capture_output=True, text=True, timeout=120)
        if "node:sqlite" in run.stderr and run.returncode:
            raise unittest.SkipTest("this node has no SQLite")
        assert run.returncode == 0, run.stderr[-3000:]
        cls.out = json.loads(run.stdout.strip().splitlines()[-1])

    def test_nothing_runs_until_its_connected_and_the_page_is_shut(self):
        o = self.out
        self.assertEqual([o["noKeys"], o["notConnected"], o["askedBefore"]], ["off", "off", 0])
        self.assertEqual([o["noToken"], o["otherSite"]], [403, 403])
        self.assertTrue(o["keysPage"])

    def test_connecting(self):
        o = self.out
        self.assertIn("not @NEMdata", o["wrongAccount"])
        self.assertEqual(o["wrongKept"], 0, "another account's sign-in is never kept")
        self.assertIn("Connected as @NEMdata", o["connected"])
        self.assertEqual(o["authorize"]["redirect_uri"], "https://nemdata.gencost2050.au/admin/x/callback")
        self.assertEqual(o["authorize"]["scope"], "tweet.read tweet.write users.read media.write offline.access")
        self.assertEqual(o["authorize"]["code_challenge_method"], "S256")
        self.assertTrue(o["tokenAsked"][0].startswith("Basic "))
        self.assertEqual(o["tokenAsked"][1]["grant_type"], "authorization_code")
        self.assertIn("code_verifier", o["tokenAsked"][1])
        self.assertNotIn("access", o["stored"], "kept encrypted")
        self.assertIn("Press Connect again", o["badState"])

    def test_who_gets_a_reply(self):
        o = self.out
        self.assertIn("start_time=2026-12-26T00%3A00%3A00Z", o["first"], "nothing from before it was connected")
        self.assertEqual(o["round"], {"11": "draft", "12": "draft", "15": "stopped"}, "not its own post, nor a repost")
        self.assertTrue(o["contextSeen"])
        self.assertTrue(o["since"])
        self.assertEqual(o["round2"], {"21": "stopped", "22": "stopped", "23": "stopped", "24": "stopped"}, "stopping covers what they asked before it too")
        self.assertEqual(o["ownThread"], "draft", "adding to their own post in the thread is asking")
        self.assertEqual(o["aside"], ["aside", "draft"], "people talking to each other under its reply, and one of them to it")
        self.assertTrue(o["noRepeat"])
        self.assertEqual(o["limit"], {"draft": 20, "limit": 4})

    def test_a_person_sends_each_one_and_only_once(self):
        o = self.out
        self.assertEqual(o["sentBeforeApproval"], 0)
        self.assertEqual(len(o["mail"]), 1)
        self.assertIn("2 replies are waiting", o["mail"][0][0])
        self.assertIn("/admin/x", o["mail"][0][1])
        self.assertIn("Waiting for you: 2", o["page"])
        self.assertNotIn("<script", o["page"])
        self.assertIn("Sent.", o["sent1"])
        self.assertIn("already been dealt with", o["sent2"])
        self.assertEqual(o["sends"][0], {"text": "Not in the NEM, sorry.", "reply": {"in_reply_to_tweet_id": "11"}})
        self.assertIn("link", o["link"])
        self.assertIn("281 characters", o["long"])
        self.assertEqual(o["refused"][1], "draft", "X said no: it can be tried again")
        self.assertEqual(o["lost"][1], "unsure", "no answer: it may have gone")
        self.assertIn("already been dealt with", o["afterLost"])
        self.assertEqual(o["forgotten"], [None, None, "skipped"])

    def test_automatic_pause_and_renewal(self):
        o = self.out
        self.assertEqual(o["auto"], [1, "sent", "31"])
        self.assertEqual(o["nothing"], [1, "nothing"])
        self.assertEqual(o["paused"], ["off", True])
        self.assertEqual(o["renewed"][0], {"grant_type": "refresh_token", "refresh_token": "refresh1"})
        self.assertEqual(o["renewed"][1], "Bearer access2")

    def test_a_chart_goes_as_a_picture(self):
        o = self.out
        self.assertTrue(o["chartPage"])
        self.assertEqual(o["chartShown"], ["<svg>c</svg>", "image/svg+xml; charset=utf-8"])
        self.assertEqual(o["chartShut"], 403)
        self.assertIn("Press Connect again", o["noPictures"][0])
        self.assertEqual(o["noPictures"][1:], [0, "draft"], "nothing goes without its chart")
        self.assertEqual(o["withPicture"], [{"text": "Here it is.", "reply": {"in_reply_to_tweet_id": "61"}, "media": {"media_ids": ["777"]}}, ["tweet_image", "image/png", None], None])

    def test_some_people_are_answered_by_itself(self):
        o = self.out
        self.assertIn("@alice now go by themselves", o["added"])
        self.assertIn("isn't an X username", o["badName"])
        self.assertEqual(o["some"], ["sent", "draft", 1, 1, True, False], "and no email about them")
        self.assertTrue(o["somePage"])
        self.assertEqual(o["noLonger"], "draft")

    def test_faults_are_emailed_once(self):
        o = self.out
        self.assertEqual(o["faults"], ["ALERT: the X bot: it can't read X"])
        self.assertEqual(o["aiDown"], ["failed", 3, "ALERT: the X bot: the AI isn't answering"])
        self.assertEqual(o["reconnect"], ["ALERT: the X bot: it has to be connected again"])


if __name__ == "__main__":
    unittest.main()
