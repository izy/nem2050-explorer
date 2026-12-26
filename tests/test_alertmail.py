"""Alert emails (nemdata/src/alertmail.js): only the monitor workflow's own signed GitHub token can send one, from
alerts@gencost2050.au to the address in the private settings table, with the subject saying what's wrong; the
development site sends test emails only; at most 30 an hour; each send recorded."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HARNESS = r"""
const { DatabaseSync } = await import("node:sqlite");
const mail = await import(process.argv[1]);
const db = new DatabaseSync(":memory:");
db.exec((await import("node:fs")).readFileSync(process.argv[2], "utf8"));
db.prepare("INSERT INTO settings (key, value, added) VALUES ('alert_email_to', 'owner@example.com', 'x')").run();
const LOG = { prepare(sql) { let vals = []; const st = { bind(...v) { vals = v; return st; },
  async all() { return { results: db.prepare(sql).all(...vals) }; }, async run() { db.prepare(sql).run(...vals); return {}; },
  async first(col) { const r = db.prepare(sql).get(...vals) || null; return col ? (r ? r[col] : null) : r; } }; return st; } };
const sent = [];
let failSend = false;
const ALERT_EMAIL = { async send(m) { if (failSend) { const e = new Error("recipient not verified"); e.code = "E_RECIPIENT_PLAN_RESTRICTED"; throw e; } sent.push(m); return { messageId: "m" + sent.length }; } };

// A key pair standing in for GitHub's, and a second one that isn't GitHub's.
const gen = () => crypto.subtle.generateKey({ name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"]);
const github = await gen(), other = await gen();
const jwk = { ...(await crypto.subtle.exportKey("jwk", github.publicKey)), kid: "k1" };
const b64 = (x) => Buffer.from(typeof x === "string" ? x : new Uint8Array(x)).toString("base64url");
const now = Date.parse("2026-12-20T09:00:00Z");
const good = { iss: "https://token.actions.githubusercontent.com", aud: "https://nemdata.gencost2050.au/health/alert-email", repository: "izy/nem2050-explorer",
  ref: "refs/heads/main", workflow_ref: "izy/nem2050-explorer/.github/workflows/monitor.yml@refs/heads/main", exp: now / 1000 + 300, nbf: now / 1000 - 10 };
async function token(claims, key = github.privateKey, kid = "k1") {
  const head = b64(JSON.stringify({ alg: "RS256", kid })), body = b64(JSON.stringify(claims));
  const sig = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", key, new TextEncoder().encode(`${head}.${body}`));
  return `${head}.${body}.${b64(sig)}`;
}
const alert = { state: "alert", kind: "mcp", title: "The AI connection (/mcp) isn't answering", text: "It gave HTTP 500, twice, 20 seconds apart.",
  page: "https://nemdata.gencost2050.au/developers", issue: 480, issue_url: "https://github.com/izy/nem2050-explorer/issues/480" };
async function post(claims, body = alert, { host = "nemdata.gencost2050.au", dev = false, method = "POST", key, kid, env = { LOG, ALERT_EMAIL }, fetcher } = {}) {
  const t = claims ? await token(claims, key, kid) : "";
  const req = new Request(`https://${host}/health/alert-email`, { method, headers: { Authorization: `Bearer ${t}`, "Content-Type": "application/json" }, body: method === "POST" ? JSON.stringify(body) : undefined });
  const r = await mail.serveAlertEmail(req, env, { dev, now, keys: fetcher ? null : [jwk], fetcher });
  return { status: r.status, body: await r.json() };
}
const out = {};
out.alert = await post(good);
out.cleared = await post(good, { ...alert, state: "cleared", text: "The check passed at 7:10 pm." });
out.test = await post(good, { ...alert, state: "test" });
out.refused = {
  audience: await post({ ...good, aud: "https://elsewhere.example/health/alert-email" }),
  repository: await post({ ...good, repository: "someone/else" }),
  workflow: await post({ ...good, workflow_ref: "izy/nem2050-explorer/.github/workflows/tests.yml@refs/heads/main" }),
  branch: await post({ ...good, ref: "refs/heads/feature", workflow_ref: "izy/nem2050-explorer/.github/workflows/monitor.yml@refs/heads/feature" }),
  expired: await post({ ...good, exp: now / 1000 - 1 }),
  issuer: await post({ ...good, iss: "https://example.com" }),
  signature: await post(good, alert, { key: other.privateKey }),
  unknownKey: await post(good, alert, { kid: "k9" }),
  none: await post(null),
  get: await post(good, alert, { method: "GET" }),
  state: await post(good, { ...alert, state: "maybe" }),
};
// The development site: a dev-branch run, test emails only.
const devClaims = { ...good, aud: "https://nemdata-dev.gencost2050.au/health/alert-email", ref: "refs/heads/dev", workflow_ref: "izy/nem2050-explorer/.github/workflows/monitor.yml@refs/heads/dev" };
out.devTest = await post(devClaims, { ...alert, state: "test" }, { host: "nemdata-dev.gencost2050.au", dev: true });
out.devAlert = await post(devClaims, alert, { host: "nemdata-dev.gencost2050.au", dev: true });
out.mainOnDev = await post({ ...good, aud: "https://nemdata-dev.gencost2050.au/health/alert-email" }, { ...alert, state: "test" }, { host: "nemdata-dev.gencost2050.au", dev: true });
// GitHub's keys fetched (and kept) when not given.
mail.forgetKeys();
let fetched = 0;
out.fetchedKeys = await post(good, { ...alert, state: "test" }, { fetcher: async () => { fetched += 1; return new Response(JSON.stringify({ keys: [jwk] })); } });
await post(good, { ...alert, state: "test" }, { fetcher: async () => { fetched += 1; return new Response(JSON.stringify({ keys: [jwk] })); } });
out.fetched = fetched;
// A send that fails is reported and recorded; no address set; the hourly cap.
failSend = true; out.failed = await post(good); failSend = false;
out.noBinding = await post(good, alert, { env: { LOG } });
db.prepare("UPDATE settings SET key = 'gone'").run(); out.noAddress = await post(good); db.prepare("UPDATE settings SET key = 'alert_email_to'").run();
const sentBefore = sent.length;
for (let i = 0; i < 40; i += 1) await post(good, { ...alert, state: "test" });
out.capped = sent.length - sentBefore;
out.cappedReply = await post(good);
out.sent = sent.slice(0, 4);
out.records = db.prepare("SELECT env, state, kind, issue, subject, ok, error FROM alert_emails ORDER BY id LIMIT 8").all();
// The outside check's own alert: each finished check is noted, and the timer emails once when they stop and once when they come back.
db.prepare("DELETE FROM alert_emails").run();  // a fresh hour
const M = 60e3, env = { LOG, ALERT_EMAIL }, T = now + 6 * 3600e3, quietSent = sent.length;
const at = async (t, opts) => { const r = await mail.outsideCheck(env, t, opts); return r && [r.state, r.status, r.subject]; };
const setting = (k) => (db.prepare("SELECT value FROM settings WHERE key = ?").get(k) || {}).value || null;
out.beforeAny = await at(T);
out.ranRefused = (await post({ ...good, repository: "someone/else" }, { state: "ran" })).status;
out.ran = await post(good, { state: "ran" });
out.noted = setting("outside_check_ran");
out.quiet = { soon: await at(now + 44 * M) };
failSend = true; out.quiet.cantSend = await at(now + 46 * M); failSend = false;
out.quiet.first = await at(now + 61 * M + 5e3); out.quiet.next = await at(now + 66 * M);
db.prepare("UPDATE settings SET value = ? WHERE key = 'outside_check_ran'").run(new Date(now + 90 * M).toISOString());
out.quiet.back = await at(now + 92 * M); out.quiet.after = await at(now + 97 * M);
out.quietTexts = sent.slice(quietSent).map((m) => [m.subject, m.text]);
// Its test email, on either site, changes nothing; the development site notes its own runs apart.
out.quietTest = await post(good, { state: "test", kind: "outside_check", title: "x" });
out.devRan = await post(devClaims, { state: "ran" }, { host: "nemdata-dev.gencost2050.au", dev: true });
out.devNoted = setting("outside_check_ran_dev");
out.keys = db.prepare("SELECT key FROM settings ORDER BY key").all().map((r) => r.key);
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class AlertEmail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata/src/alertmail.js").as_uri(), str(ROOT / "nemdata/log/schema.sql")],
                             capture_output=True, text=True, timeout=120)
        if run.returncode:
            raise AssertionError(run.stderr[-3000:])
        cls.r = json.loads(run.stdout)

    def test_an_alert_email(self):
        self.assertEqual(self.r["alert"]["status"], 200)
        m = self.r["sent"][0]
        self.assertEqual(m["from"], {"email": "alerts@gencost2050.au", "name": "gencost2050.au alerts"})
        self.assertEqual(m["to"], "owner@example.com", "the address from the private settings table")
        self.assertEqual(m["subject"], "ALERT: gencost2050.au: The AI connection (/mcp) isn't answering")
        for words in ("What's wrong: The AI connection (/mcp) isn't answering.", "It gave HTTP 500", "When: 7:00 pm, 20 Dec 2026 Brisbane time.",
                      "Look: https://nemdata.gencost2050.au/developers", "GitHub issue #480: https://github.com/izy/nem2050-explorer/issues/480"):
            self.assertIn(words, m["text"])

    def test_cleared_and_test_emails(self):
        self.assertEqual(self.r["sent"][1]["subject"], "Fixed: gencost2050.au: \"The AI connection (/mcp) isn't answering\" is over")
        self.assertTrue(self.r["sent"][1]["text"].startswith("It's fixed, and there's nothing to do. This was the fault: The AI connection (/mcp) isn't answering."))
        self.assertIn("Fixed at: 7:00 pm", self.r["sent"][1]["text"])
        self.assertEqual(self.r["sent"][2]["subject"], "TEST ALERT: gencost2050.au: The AI connection (/mcp) isn't answering")
        self.assertTrue(self.r["sent"][2]["text"].startswith("This is a test of the alert email. Nothing is wrong."))

    def test_only_the_monitor_workflow_can_send(self):
        want = {"audience": 403, "repository": 403, "workflow": 403, "branch": 403, "expired": 403, "issuer": 403, "signature": 403,
                "unknownKey": 403, "none": 403, "get": 405, "state": 400}
        self.assertEqual({k: v["status"] for k, v in self.r["refused"].items()}, want)
        self.assertEqual(self.r["refused"]["signature"]["body"]["error"], "not allowed: signature")

    def test_the_development_site_sends_tests_only(self):
        self.assertEqual(self.r["devTest"]["status"], 200)
        self.assertEqual(self.r["devTest"]["body"]["subject"], "TEST ALERT (development site): gencost2050.au: The AI connection (/mcp) isn't answering")
        self.assertEqual(self.r["devAlert"]["status"], 403)
        self.assertEqual(self.r["mainOnDev"]["status"], 403, "a main-branch token isn't taken by the development site")

    def test_githubs_keys_are_fetched_and_kept(self):
        self.assertEqual((self.r["fetchedKeys"]["status"], self.r["fetched"]), (200, 1))

    def test_failures_are_reported_and_recorded(self):
        self.assertEqual(self.r["failed"]["status"], 502)
        self.assertIn("E_RECIPIENT_PLAN_RESTRICTED", self.r["failed"]["body"]["error"])
        self.assertEqual((self.r["noBinding"]["status"], self.r["noAddress"]["status"]), (503, 503))
        recs = self.r["records"]
        self.assertEqual((recs[0]["state"], recs[0]["kind"], recs[0]["issue"], recs[0]["ok"]), ("alert", "mcp", 480, 1))
        self.assertEqual(recs[3]["env"], "dev")

    def test_at_most_30_an_hour(self):
        self.assertLess(self.r["capped"], 30)
        self.assertEqual(self.r["cappedReply"]["status"], 429)

    def test_the_outside_check_going_quiet_is_emailed_once_and_cleared_once(self):
        r, q = self.r, self.r["quiet"]
        self.assertIsNone(r["beforeAny"], "nothing until a check has reported")
        self.assertEqual(r["ranRefused"], 403)
        self.assertEqual((r["ran"]["status"], r["ran"]["body"], r["noted"]), (200, {"noted": True}, "2026-12-20T09:00:00.000Z"))
        self.assertIsNone(q["soon"])
        self.assertEqual(q["cantSend"][:2], ["alert", 502])
        self.assertEqual(q["first"], ["alert", 200, "ALERT: gencost2050.au: The outside check has stopped"], "tried again until it is sent")
        self.assertIsNone(q["next"], "once only")
        self.assertEqual(q["back"], ["cleared", 200, "Fixed: gencost2050.au: \"The outside check has stopped\" is over"])
        self.assertIsNone(q["after"])
        (_, alert), (_, back) = r["quietTexts"]
        self.assertIn("The last one finished at 7:00 pm, 20 Dec 2026 Brisbane time.", alert)
        self.assertIn("Sent by nemdata.gencost2050.au itself, not the outside check.", alert)
        self.assertIn("actions/workflows/monitor.yml", alert)
        self.assertNotIn("no other alert can be sent", back)
        self.assertEqual((r["quietTest"]["status"], r["quietTest"]["body"]["subject"]), (200, "TEST ALERT: gencost2050.au: The outside check has stopped"))
        self.assertEqual((r["devRan"]["status"], r["devNoted"]), (200, "2026-12-20T09:00:00.000Z"))
        self.assertEqual(r["keys"], ["alert_email_to", "outside_check_ran", "outside_check_ran_dev"])


if __name__ == "__main__":
    unittest.main()
