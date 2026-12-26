"""The daily usage email (nemdata/src/usagemail.js): at 6 am NEM time, with yesterday's visitors, AI tool calls, chart questions, X
replies, problems and cost beside the day before's; no addresses; ours left out."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HARNESS = r"""
const { DatabaseSync } = await import("node:sqlite");
const m = await import(process.argv[1]);
const db = new DatabaseSync(":memory:");
db.exec((await import("node:fs")).readFileSync(process.argv[2], "utf8"));
db.exec("CREATE TABLE IF NOT EXISTS ai_spend (month TEXT PRIMARY KEY, usd REAL, calls INTEGER)");
db.prepare("INSERT INTO settings (key, value, added) VALUES ('alert_email_to', 'owner@example.com', 'x')").run();
db.prepare("INSERT INTO ai_spend VALUES ('2026-12', 0.084, 800)").run();
const LOG = { prepare(sql) { let vals = []; const fix = (s) => s.replace(/\?(\d+)/g, (_, k) => `$p${k}`);
  const run = (f) => { const st = db.prepare(/\?\d/.test(sql) ? fix(sql) : sql); return /\?\d/.test(sql) ? st[f](Object.fromEntries(vals.map((v, i) => [`$p${i + 1}`, v]).filter(([k]) => fix(sql).includes(k)))) : st[f](...vals); };
  const st = { bind(...v) { vals = v; return st; }, async all() { return { results: run("all") }; }, async run() { run("run"); return {}; },
    async first(col) { const r = run("get") || null; return col ? (r ? r[col] : null) : r; } }; return st; } };
const sent = [], ALERT_EMAIL = { async send(x) { sent.push(x); return { messageId: "m" }; } }, env = { LOG, ALERT_EMAIL };
const CH = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36";
const add = (ts, o) => { const r = { ts, ip: "198.51.100.7", network: "Telstra Limited", asn: 1221, user_agent: CH, route: "page", path: "/connect", method: "GET", status: 200, outcome: "answered", ...o };
  db.prepare(`INSERT INTO requests (${Object.keys(r).join(", ")}) VALUES (${Object.keys(r).map(() => "?").join(", ")})`).run(...Object.values(r)); };
const T = Date.parse("2026-12-24T05:00:00Z"), at = (min) => new Date(T - min * 60e3).toISOString();   // 3 pm NEM time
add(at(20), { referrer: "https://t.co/abc" }); add(at(19), { path: "/prices" }); add(at(18), { ip: "198.51.100.8", referrer: "https://x.com/" }); add(at(17), { ip: "198.51.100.9", referrer: "https://t.co/xyz" });
add(at(26 * 60), { ip: "198.51.100.10" });                                              // the day before
const grok = { ip: "34.1.2.3", network: "Google LLC", asn: 396982, user_agent: "grok-connectors-manager/0.1.0", route: "mcp", path: "/mcp", method: "POST" };
add(at(10), { ...grok, tool: "initialize" }); add(at(9), { ...grok, tool: "prices" }); add(at(9), { ...grok, tool: "prices" }); add(at(8), { ...grok, tool: "fuel_mix", outcome: "tool_error" });
add(at(27 * 60), { ...grok, tool: "prices" }); add(at(-10 * 60), { ip: "198.51.100.11" });   // and the morning after
add(at(7), { route: "chart", path: "/log/chart", question: "coal output\nin NSW", reading: "{}", changed: 0 });
add(at(6), { test: 1, path: "/ours" }); add(at(6), { test: 1, status: 500 });           // ours: left out
add(at(5), { path: "/data/x.json", route: "data", status: 429, outcome: "refused" });
const out = {};
const six = Date.parse("2026-12-24T20:00:00Z");   // 6 am on Friday 25 December, NEM time
out.first = await m.dailyUsage(env, six + 9e3);
db.exec("CREATE TABLE xbot_posts (id TEXT, status TEXT, at INTEGER)");
const post = db.prepare("INSERT INTO xbot_posts VALUES (?, ?, ?)");
post.run("1", "sent", T); post.run("2", "sent", T); post.run("3", "draft", T); post.run("4", "nothing", T); post.run("5", "draft", T - 3 * 864e5);
db.prepare("INSERT INTO settings (key, value, added) VALUES ('ai_credit', '3.8042', 'x')").run();
out.second = await m.dailyUsage(env, six);
out.test = await m.dailyUsage(env, T, { dev: true, test: true });
out.sent = sent; out.records = db.prepare("SELECT env, state, kind, ok FROM alert_emails ORDER BY id").all(); out.cron = m.USAGE_CRON;
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class UsageMail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata/src/usagemail.js").as_uri(), str(ROOT / "nemdata/log/schema.sql")],
                             capture_output=True, text=True, timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr[-3000:])
        cls.r = json.loads(run.stdout)

    def test_yesterday_beside_the_day_before(self):
        self.assertEqual(self.r["first"]["status"], 200)
        mail = self.r["sent"][0]
        self.assertEqual(mail["subject"], "Usage, Thu 24 Dec: 3 visitors, 3 AI tool calls, 1 problem")
        self.assertEqual(mail["text"].split("\n\n"), [
            "Thu 24 Dec, midnight to midnight. The day before is in brackets.",
            "PEOPLE\n3 visitors, 4 pages (1 and 1)\nCame from: X 3\nPages: /connect 3, /prices 1",
            "AI AGENTS (MCP SERVER)\n3 tool calls (1)\nFrom: Grok 3\nTools: prices 2, fuel_mix 1\nCouldn't answer: 1 (fuel_mix 1). The agent was told why, and usually asks again.",
            "MAKE A CHART\n1 question typed (0)\n- coal output in NSW",
            "PROBLEMS\n0 server errors, 1 turned away for too many requests\n/data/x.json (429) 1",
            "COST\nAI for charts and the X bot this month: US$0.08 of US$50",
            "Everything: https://nemdata.gencost2050.au/admin/usage\n"])
        self.assertNotRegex(json.dumps([m["text"] for m in self.r["sent"]]), r"\d+\.\d+\.\d+\.\d+", "never an address")

    def test_the_x_account_and_the_credit(self):
        blocks = self.r["sent"][1]["text"].split("\n\n")
        self.assertIn("X BOT\n3 questions, 2 answered; 2 waiting for you now", blocks)
        self.assertIn("COST\nAI for charts and the X bot this month: US$0.08 of US$50\nPrepaid AI credit left: about US$3.80", blocks)

    def test_when(self):
        self.assertEqual(self.r["cron"], "0 20 * * *", "6 am NEM time")
        config = "\n".join(re.sub(r"\s//.*", "", line) for line in (ROOT / "nemdata/wrangler.jsonc").read_text(encoding="utf-8").splitlines())
        self.assertIn(self.r["cron"], config)

    def test_a_test_email_and_the_record(self):
        self.assertTrue(self.r["sent"][2]["subject"].startswith("TEST: Usage, Wed 23 Dec"))
        self.assertEqual([(x["env"], x["state"], x["kind"], x["ok"]) for x in self.r["records"]],
                         [(None, "sent", "daily_usage", 1)] * 2 + [("dev", "test", "daily_usage", 1)])


if __name__ == "__main__":
    unittest.main()
