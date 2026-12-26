"""Monitoring: who each logged request came from (nemdata/src/sources.js: ours, AI services by name, search engines,
scanners, real visitors), the daily summary, the alerts the data site gives the outside check, response sizes and the
test header in the log, all over the real log table in Node's own SQLite; and the outside check itself
(scripts/monitor.py): one issue per alert, kept open while it lasts and closed when it clears, test issues opened and
closed, and a failed run when a check can't be made."""
import importlib.util
import json
import shutil
import subprocess
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HARNESS = r"""
const { DatabaseSync } = await import("node:sqlite");
const src = await import(process.argv[1]);
const worker = (await import(process.argv[3])).default;
const schema = (await import("node:fs")).readFileSync(process.argv[2], "utf8");
const db = new DatabaseSync(":memory:");
db.exec(schema);
db.exec("CREATE TABLE ai_spend (month TEXT PRIMARY KEY, usd REAL NOT NULL DEFAULT 0, calls INTEGER NOT NULL DEFAULT 0)");
const LOG = { prepare(sql) { let vals = []; const st = { bind(...v) { vals = v; return st; },
  async all() { return { results: db.prepare(sql).all(...vals) }; }, async run() { const r = db.prepare(sql).run(...vals); return { meta: { changes: r.changes } }; },
  async first() { return db.prepare(sql).get(...vals) || null; } }; return st; } };
const ins = db.prepare("INSERT INTO requests (ts, ip, network, asn, user_agent, route, path, tool, status, outcome, bytes, test, reading, changed) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)");
const now = Date.parse("2026-12-20T02:00:00Z");
const at = (min) => new Date(now - min * 60e3).toISOString();
const row = (min, ip, network, asn, ua, route, path, extra = {}) => ins.run(at(min), ip, network, asn, ua, route, path, extra.tool ?? null, extra.status ?? 200,
  extra.outcome ?? "answered", extra.bytes ?? 1000, extra.test ?? null, extra.reading ?? null, extra.changed ?? null);
// A real visitor, our checks three ways, the private list, AI services, a search engine and a scanner.
row(30, "203.0.113.1", "Telstra", 1221, "Mozilla/5.0 (iPhone)", "page", "/prices");
row(29, "203.0.113.1", "Telstra", 1221, "Mozilla/5.0 (iPhone)", "data", "/data/price/sa/2026-11.json", { bytes: 50000 });
row(28, "203.0.113.1", "Telstra", 1221, "Mozilla/5.0 (iPhone)", "chart", "/log/chart", { reading: JSON.stringify({ refused: "no measure" }) });
row(27, "203.0.113.1", "Telstra", 1221, "Mozilla/5.0 (iPhone)", "chart", "/log/chart", { reading: JSON.stringify({ choices: { measure: "price" } }) });
row(26, "203.0.113.1", "Telstra", 1221, "Mozilla/5.0 (iPhone)", "chart", "/log/chart", { changed: 1 });
row(25, "34.1.1.1", "Anthropic, PBC", 396982, "python-requests/2.34", "page", "/", { test: 1 });
row(25, "52.1.1.1", "Microsoft", 8075, "nemdata-audit", "mcp", "/mcp", { tool: "prices" });
row(25, "192.0.2.50", "Home ISP", 38195, "Mozilla/5.0 (Windows)", "page", "/chart");
row(24, "44.1.1.1", "Amazon", 14618, "Cursor/1.0.0", "mcp", "/mcp", { tool: "prices" });
row(24, "44.1.1.1", "Amazon", 14618, "Cursor/1.0.0", "mcp", "/mcp", { tool: "bad_args", outcome: "tool_error" });
row(23, "151.101.1.1", "Fastly, Inc.", 394192, "curl/8.14.1", "data", "/data/bids/x.json");
row(23, "151.101.1.2", "Fastly, Inc.", 394192, "curl/8.14.1", "data", "/data/bids/y.json");
row(22, "34.2.2.2", "Anthropic, PBC", 396982, "Claude-User", "mcp", "/mcp", { tool: "initialize" });
row(21, "66.249.1.1", "Google LLC", 15169, "Mozilla/5.0 (compatible; Googlebot/2.1)", "page", "/");
row(20, "89.1.1.1", "Orange Moldova", 25454, "Mozilla/5.0", "page", "/.env", { status: 404, outcome: "not_found" });
row(20, "89.1.1.1", "Orange Moldova", 25454, "Mozilla/5.0", "page", "/", {});
db.prepare("INSERT INTO known_sources (label, ip, added) VALUES ('home address', '192.0.2.50', 'x')").run();
const range = [new Date(now - 86400e3).toISOString(), new Date(now).toISOString()];
const who = db.prepare(`SELECT user_agent, ip, who, via, ours_label FROM (${src.TAGGED}) t ORDER BY ts`).all(...range);
const env = { LOG };
const summary = await src.summary(env, ...range);

// Alerts: none on a quiet log; then a burst of errors, tool errors, one hot source and spend past half the month's cap.
const quiet = await src.alerts(env, now);
for (let i = 0; i < 30; i += 1) row(10, "198.51.100." + i, "Somewhere", 1, "Mozilla/5.0", "data", "/data/x.json", { status: 500, outcome: "error" });
for (let i = 0; i < 12; i += 1) row(9, "44.1.1.1", "Amazon", 14618, "Cursor/1.0.0", "mcp", "/mcp", { tool: "prices", outcome: "tool_error" });
for (let i = 0; i < 700; i += 1) row(5, "151.101.2." + (i % 250), "Fastly, Inc.", 394192, "curl/8.14.1", "data", "/data/bids/z" + i + ".json");
const ordinary = (await src.alerts(env, now)).map((a) => a.kind);
const more = (n) => db.prepare("INSERT INTO requests (ts, ip, network, asn, user_agent, route, path, status, outcome) WITH RECURSIVE k(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM k WHERE i < ?) "
  + "SELECT ?, '151.101.2.9', 'Fastly, Inc.', 394192, 'curl/8.14.1', 'data', '/data/bids/y.json', 200, 'answered' FROM k").run(n, at(5));
more(49999 - 702);  // 702 so far: the burst above and its two requests in the quiet log
const under = (await src.alerts(env, now)).map((a) => a.kind);
more(1);
// Our own burst never alerts.
for (let i = 0; i < 900; i += 1) row(5, "34.1.1.1", "Anthropic, PBC", 396982, "HeadlessChrome", "page", "/", { test: 1, status: 500, outcome: "error" });
db.prepare("INSERT INTO ai_spend (month, usd, calls) VALUES ('2026-12', 25.2, 999)").run();
// Any uncaught error alerts, ours included; the development site's are left out.
row(3, "192.0.2.50", "Home ISP", 38195, "Mozilla/5.0 (Windows)", "page", "/prices", { status: 500, outcome: "exception" });
db.prepare("INSERT INTO requests (ts, route, path, status, outcome, env) VALUES (?, 'page', '/', 500, 'exception', 'dev')").run(at(2));
const loud = await src.alerts(env, now);
// The X bot: its AI credit running low, and its timer stopped; nothing while it's paused or was never connected.
const only = async (at = now, e = env) => (await src.alerts(e, at)).filter((a) => /^(ai_credit|x_bot)$/.test(a.kind)).map((a) => `${a.kind}: ${a.text}`);
const bot = { never: await only() };
db.exec("CREATE TABLE xbot_state (key TEXT PRIMARY KEY, value TEXT, at INTEGER NOT NULL)");
const state = (key, ms) => db.prepare("INSERT OR REPLACE INTO xbot_state (key, value, at) VALUES (?, '1', ?)").run(key, ms);
state("tokens", now - 5e6); state("read", now - 2 * 60e3); state("misses", now - 2 * 60e3);
db.prepare("INSERT INTO settings (key, value, added) VALUES ('ai_credit', '2.4', 'x')").run();
bot.fine = await only();
bot.stopped = await only(now + 45 * 60e3);
const { budget } = await import(process.argv[1].replace("sources.js", "budget.js"));
LOG.batch = async (list) => { for (const s of list) await s.run(); };
await budget("x", { prices: { "maker/a": { in: 1, out: 1 }, "@cf/b": { in: 1, out: 1 } }, model: "maker/a" }).spend(env, now, { prompt_tokens: 5e5, completion_tokens: 1e5 });
await budget("x", { prices: { "maker/a": { in: 1, out: 1 }, "@cf/b": { in: 1, out: 1 } }, model: "@cf/b" }).spend(env, now, { prompt_tokens: 5e5, completion_tokens: 1e5 });
bot.low = await only();
bot.dev = await only(now, { LOG, SITE_ENV: "dev" });
// Most of its newest questions with no reply it trusts. Posts that needed none don't count, nor ones over two days old; a good run of answers clears it.
const { UNSURE, UNSURE_HELD } = await import(process.argv[1].replace("sources.js", "bot.js"));
db.prepare("UPDATE settings SET value = '5' WHERE key = 'ai_credit'").run();
db.exec("CREATE TABLE xbot_posts (id TEXT PRIMARY KEY, username TEXT NOT NULL, question TEXT NOT NULL, posted TEXT, status TEXT NOT NULL, reply TEXT, at INTEGER NOT NULL)");
let nth = 995; const tag = (status, reply = null, hours = 1) => db.prepare("INSERT INTO xbot_posts VALUES (?, 'someone', '?', ?, ?, ?, ?)").run(String(++nth), new Date(now - hours * 3600e3).toISOString(), status, reply, now);
for (let i = 0; i < 6; i += 1) tag("failed", null, 49);
for (const s of ["sent", "sent", "sent", "sent"]) tag(s, "A figure.");
for (const s of ["failed", "skipped"]) tag(s);
tag("sent", UNSURE);
for (const s of ["nothing", "aside", "quiet", "limit", "stopped", "joined", "new", "working"]) tag(s);
tag("sent", UNSURE_HELD); bot.four = await only();
tag("failed"); bot.five = await only(); bot.fiveStopped = await only(now + 45 * 60e3);
tag("skipped", "A figure."); tag("draft", "A figure."); bot.still = (await only()).length; tag("queued", "A figure."); tag("unsure", "A figure."); bot.better = await only();
for (let i = 0; i < 5; i += 1) tag("failed"); bot.again = (await only()).length; state("read", now + 48 * 3600e3); bot.old = await only(now + 48 * 3600e3); state("read", now - 2 * 60e3);
db.prepare("UPDATE settings SET value = '1.8' WHERE key = 'ai_credit'").run();
state("paused", now); bot.paused = await only(now + 45 * 60e3);
// Programs apart from people: worked out on a range of its own (an hour from ten days on).
const later = Date.parse(at(0)) + 10 * 864e5, L = (ip, network, asn, ua) => db.prepare("INSERT INTO requests (ts, ip, network, asn, user_agent, route, path, status, outcome) VALUES (?, ?, ?, ?, ?, 'page', '/', 200, 'answered')")
  .run(new Date(later + 60e3).toISOString(), ip, network, asn, ua);
const CH = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36", SF = "Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Mobile/15E148 Safari/604.1";
for (const x of [["198.51.100.1", "Telstra Limited", 1221, CH], ["198.51.100.2", "Starlink", 14593, SF], ["198.51.100.3", "Cloudflare, Inc.", 13335, SF], ["198.51.100.4", "Cloudflare, Inc.", 13335, CH], ["198.51.100.5", "Google LLC", 396982, CH],
  ["198.51.100.6", "SpaceX Services, Inc.", 13335, "curl/8.14.1"], ["198.51.100.7", "Optus", 7474, "Go-http-client/1.1"], ["198.51.100.8", "Internet Vikings Hosting in Germany", 1, CH], ["198.51.100.9", "Optus", 7474, null],
  ["198.51.100.10", "Optus", 7474, "Mozilla/5.0 (compatible; ExaUser/1.0; +https://exauser.example)"]]) L(...x);
const apart = db.prepare(src.TAGGED.replace(/\?1/g, `'${new Date(later).toISOString()}'`).replace(/\?2/g, `'${new Date(later + 3600e3).toISOString()}'`)).all().map((x) => [x.ip.split(".")[3], x.who, x.via]);
const apartSummary = await src.summary(env, new Date(later).toISOString(), new Date(later + 3600e3).toISOString());

// The Worker: the test header and response sizes reach the log; /health/alerts answers with kinds and sentences only.
const logged = [];
const LOGW = { prepare(sql) { if (sql.startsWith("INSERT INTO requests")) { let v = []; const st = { bind(...x) { v = x; return st; }, async run() { logged.push({ sql, v }); } }; return st; } return LOG.prepare(sql); } };
const limit = { limit: async () => ({ success: true }) };
const base = { LOG: LOGW, SCRAPE: limit, MCP_ADDRESS: limit, MCP_SESSION: limit, USAGE: { writeDataPoint() {} },
  ASSETS: { fetch: async () => new Response(new ReadableStream({ start(c) { c.enqueue(new TextEncoder().encode("x".repeat(1234))); c.close(); } }), { headers: { "Content-Type": "text/html" } }) } };
const waits = [];
const ctx = { waitUntil: (p) => { waits.push(p); } };
const r1 = await worker.fetch(new Request("https://nemdata.gencost2050.au/prices", { headers: { "X-Nemdata-Test": "check" } }), base, ctx);
const text = await r1.text();
await Promise.all(waits);
const col = (entry, name) => { const cols = entry.sql.match(/\(([^)]*)\)/)[1].split(", "); return entry.v[cols.indexOf(name)]; };
const r2 = await worker.fetch(new Request("https://nemdata.gencost2050.au/health/alerts"), base, ctx);
const alertsBody = await r2.json();
const summaryWritten = await (await import(process.argv[3])).writeSummary({ LOG, USAGE: { writeDataPoint(p) { summaryPoint.push(p); } } }, now + 5 * 3600e3);
var summaryPoint = summaryPoint || [];
// A request that throws: a plain 500 (JSON-RPC for /mcp), and a row with outcome "exception" and the error.
const firstLogged = logged.splice(0); waits.length = 0;
const boom = (what) => { throw new TypeError(`boom in ${what}`); };
const broken = { ...base, ASSETS: { fetch: async () => boom("assets") }, MCP_ADDRESS: { limit: async () => boom("mcp") }, SCRAPE: { limit: async () => boom("data") } };
const crashed = {};
for (const path of ["/prices", "/mcp", "/data/price/sa/2026-11.json"]) {
  const r = await worker.fetch(new Request("https://nemdata.gencost2050.au" + path, { method: path === "/mcp" ? "POST" : "GET", body: path === "/mcp" ? JSON.stringify({ jsonrpc: "2.0", id: 1, method: "ping" }) : undefined }), broken, ctx);
  crashed[path] = { status: r.status, type: r.headers.get("content-type"), body: await r.text() };
}
await Promise.all(waits);
const crashRows = logged.map((e) => ({ route: col(e, "route"), path: col(e, "path"), status: col(e, "status"), outcome: col(e, "outcome"), error: col(e, "error") }));
// A timer job that throws is recorded too (route cron).
logged.length = 0; waits.length = 0;
await worker.scheduled({ scheduledTime: now + 7 * 60e3 }, { LOG: LOGW, SITE: { get: async () => boom("tick"), head: async () => boom("tick") } }, ctx);
await Promise.all(waits);
const cronRows = logged.map((e) => ({ route: col(e, "route"), path: col(e, "path"), status: col(e, "status"), outcome: col(e, "outcome"), error: col(e, "error") }));
process.stdout.write(JSON.stringify({ apart, apartSummary, who, summary, quiet, ordinary, under, loud, bot, pageLength: text.length, loggedTest: col(firstLogged[0], "test"), loggedBytes: col(firstLogged[0], "bytes"),
  alertsStatus: r2.status, alertsBody, summaryDay: summaryWritten.day, crashed, crashRows, cronRows, stored: db.prepare("SELECT day FROM daily_summary").all().map((x) => x.day) }));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Sources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata/src/sources.js").as_uri(),
                              str(ROOT / "nemdata/log/schema.sql"), (ROOT / "nemdata/src/index.js").as_uri()],
                             capture_output=True, text=True, timeout=60)
        if out.returncode:
            raise AssertionError(out.stderr[-3000:])
        cls.r = json.loads(out.stdout)

    def test_who_each_request_came_from(self):
        got = [(w["user_agent"], w["who"], w["via"], w["ours_label"]) for w in self.r["who"]]
        self.assertIn(("python-requests/2.34", "ours", "via Claude", "checks (test header)"), got, "the test header wins over the network")
        self.assertIn(("nemdata-audit", "ours", None, "test tools and workflows"), got)
        self.assertIn(("Mozilla/5.0 (Windows)", "ours", None, "home address"), got, "the private list")
        self.assertIn(("Cursor/1.0.0", "ai", "via Grok Bot", None), got)
        self.assertIn(("curl/8.14.1", "ai", "via Grok's sandbox", None), got)
        self.assertIn(("Claude-User", "ai", "via Claude", None), got)
        self.assertIn(("Mozilla/5.0 (compatible; Googlebot/2.1)", "search", None, None), got)
        self.assertEqual({w["who"] for w in self.r["who"] if w["ip"] == "89.1.1.1"}, {"scanner"}, "every request from an address that probed")
        self.assertEqual({w["who"] for w in self.r["who"] if w["ip"] == "203.0.113.1"}, {"visitor"})

    def test_programs_apart_from_people(self):
        got = {int(n): (who, via) for n, who, via in self.r["apart"]}
        self.assertEqual({n for n, (who, _) in got.items() if who == "visitor"}, {1, 2, 3}, "browsers on home and phone networks, and Safari through Apple's Private Relay")
        self.assertEqual({n for n, (who, _) in got.items() if who == "program"}, {4, 5, 7, 8, 9, 10})
        self.assertEqual(got[6], ("ai", "via Grok's sandbox"), "its curl on SpaceX's network")
        s = self.r["apartSummary"]
        self.assertEqual((s["visitors"], s["programs"], s["program_pages"]), (3, 6, 6))

    def test_the_daily_summary(self):
        s = self.r["summary"]
        self.assertEqual((s["visitors"], s["visitor_pages"], s["visitor_files"]), (1, 1, 1))
        self.assertEqual(s["chart"], {"asked": 2, "misread": 2, "changed_afterwards": 1, "refused": 1, "no_measure": 1})
        services = {a["via"]: a for a in s["ai_services"]}
        self.assertEqual(set(services), {"via Grok Bot", "via Grok's sandbox", "via Claude"})
        self.assertEqual((services["via Grok's sandbox"]["addresses"], services["via Grok's sandbox"]["files"]), (2, 2))
        self.assertEqual(services["via Grok Bot"]["tool_calls"], 2)
        self.assertEqual(services["via Claude"]["tool_calls"], 0, "initialize isn't a tool call")
        self.assertEqual((s["tool_errors"], s["scanners"], s["search_calls"]), (1, 1, 1))
        self.assertEqual(s["our_calls"], 3)
        self.assertEqual(s["bytes_sent"], 13 * 1000 - 1000 + 50000, "every row but ours")
        self.assertEqual((self.r["summaryDay"], self.r["stored"]), ("2026-12-19", ["2026-12-19"]))

    def test_the_x_bots_alerts(self):
        b = self.r["bot"]
        self.assertEqual((b["never"], b["fine"], b["dev"]), ([], [], []))
        self.assertEqual(len(b["stopped"]), 1)
        self.assertIn("x_bot: The X bot hasn't looked for questions for 47 minutes", b["stopped"][0])
        self.assertEqual(len(b["low"]), 1)
        self.assertIn("about US$1.80", b["low"][0], "60 cents of another maker's model comes off it; Workers AI's own doesn't")
        self.assertEqual([x.split(":")[0] for x in b["paused"]], ["ai_credit"])

    def test_the_x_bot_with_no_reply_it_trusts(self):
        b = self.r["bot"]
        self.assertEqual(b["four"], [], "four of the last eight, and older ones")
        self.assertEqual(b["five"], ["x_bot: The X bot couldn't write a reply it trusts to 5 of the last 8 questions. Its page has the ones waiting."])
        self.assertIn("hasn't looked for questions", b["fiveStopped"][0])
        self.assertEqual((len(b["fiveStopped"]), b["still"], b["better"], b["again"]), (1, 1, [], 1), "one alert at a time, and it clears by itself")
        self.assertEqual(b["old"], [], "and after two days without any")

    def test_alerts(self):
        self.assertEqual(self.r["quiet"], [])
        self.assertEqual((self.r["ordinary"], self.r["under"]), (["errors", "tool_errors"], ["errors", "tool_errors"]), "700 or 49,999 requests in an hour from one source is ordinary downloading")
        kinds = [a["kind"] for a in self.r["loud"]]
        self.assertEqual(kinds, ["errors", "tool_errors", "hot_source", "exceptions", "ai_spend"])
        for a in self.r["loud"]:
            self.assertEqual(a["page"], "https://nemdata.gencost2050.au/admin/usage")
            self.assertNotRegex(a["text"], r"\d+\.\d+\.\d+\.\d+", "never an address")
        self.assertIn("30 in the last hour", self.r["loud"][0]["text"], "our own 900 errors left out")
        self.assertIn("50,000 requests in the last hour", self.r["loud"][2]["text"])
        self.assertIn("US$25.20 of US$50", self.r["loud"][4]["text"])
        self.assertIn("failed 1 time in the last hour", self.r["loud"][3]["text"], "ours counted, the development site's left out")

    def test_the_worker_logs_the_test_header_and_sizes(self):
        self.assertEqual((self.r["loggedTest"], self.r["loggedBytes"], self.r["pageLength"]), (1, 1234, 1234))
        self.assertEqual(self.r["alertsStatus"], 200)
        self.assertEqual(set(self.r["alertsBody"]), {"checked", "alerts"})


class Exceptions(Sources):
    """A request or timer job that throws is answered, logged and counted (src/index.js failed and cronFailed)."""

    def test_who_each_request_came_from(self): pass
    def test_the_daily_summary(self): pass
    def test_alerts(self): pass
    def test_the_worker_logs_the_test_header_and_sizes(self): pass

    def test_a_request_that_throws_gets_a_plain_500_and_a_log_row(self):
        c = self.r["crashed"]
        self.assertEqual((c["/prices"]["status"], c["/prices"]["type"]), (500, "text/html; charset=utf-8"))
        self.assertIn("Something went wrong on our side", c["/prices"]["body"])
        self.assertNotIn("boom", c["/prices"]["body"], "the error stays private")
        self.assertEqual(c["/mcp"]["status"], 500)
        self.assertEqual(json.loads(c["/mcp"]["body"])["error"]["code"], -32603)
        self.assertEqual((c["/data/price/sa/2026-11.json"]["status"], c["/data/price/sa/2026-11.json"]["type"]), (500, "text/plain; charset=utf-8"))
        rows = {r["path"]: r for r in self.r["crashRows"]}
        self.assertEqual(set(rows), {"/prices", "/mcp", "/data/price/sa/2026-11.json"})
        for path, r in rows.items():
            self.assertEqual((r["status"], r["outcome"]), (500, "exception"))
        self.assertTrue(rows["/prices"]["error"].startswith("TypeError: boom in assets"))
        self.assertIn("boom in mcp", rows["/mcp"]["error"])
        self.assertEqual(rows["/mcp"]["route"], "mcp")

    def test_a_timer_job_that_throws_is_logged(self):
        self.assertEqual(len(self.r["cronRows"]), 1)
        r = self.r["cronRows"][0]
        self.assertEqual((r["route"], r["path"], r["status"], r["outcome"]), ("cron", "cron:tick", 500, "exception"))
        self.assertIn("boom in tick", r["error"])


def load_monitor():
    spec = importlib.util.spec_from_file_location("monitor", ROOT / "scripts" / "monitor.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Monitor(unittest.TestCase):
    """The outside check, with the sites and GitHub faked."""

    def setUp(self):
        self.m = load_monitor()
        self.m.time.sleep = lambda s: None
        self.issues, self.calls = {}, []
        self.down, self.alerts, self.daily = set(), [], "success"
        self.check = {"built_at": datetime.now(timezone.utc).isoformat(), "pass": True, "checks": {"coverage": {"pass": True}, "monthly": {"pass": True}}}

        def fetch(url, data=None, headers=None, timeout=20):
            self.calls.append((url, (headers or {}).get("X-Nemdata-Test") or self.m.HEADERS.get("X-Nemdata-Test")))
            if "monitor-test" in url or any(d in url for d in self.down):
                return 503, "down", {}
            if url.endswith("/health/alerts"):
                return (200, json.dumps({"alerts": self.alerts}), {}) if self.alerts is not None else (500, "x", {})
            if url.endswith("/mcp"):
                return 200, json.dumps({"result": {"serverInfo": {"name": "nemdata"}}}), {}
            if url.endswith("/api/ask"):
                return 400, json.dumps({"error": "No question", "ai": False}), {}
            if url.endswith("/data/audit/latest.json"):
                return 200, json.dumps(self.check), {}
            if url.endswith(".json"):
                return 200, "{}", {}
            return 200, "<title>NEM 2050 explorer</title>", {}
        self.m.fetch = fetch

        def gh(method, path, token, body=None):
            if "/actions/workflows/aemo-daily.yml/runs" in path:
                return {"workflow_runs": [{"conclusion": self.daily, "updated_at": "2026-12-19T21:00:00Z", "html_url": "https://github.com/x/actions/runs/1"}]}
            if "/actions/workflows/display-more.yml/runs" in path:
                return {"workflow_runs": self.more}
            if method == "GET" and "/issues?" in path:
                return [i for i in self.issues.values() if i["state"] == "open"]
            if method == "POST" and path.endswith("/issues"):
                n = len(self.issues) + 1
                self.issues[n] = {"number": n, "state": "open", "title": body["title"], "body": body["body"], "comments": [], "assignees": body.get("assignees")}
                return self.issues[n]
            if method == "POST" and path.endswith("/comments"):
                self.issues[int(path.split("/")[-2])]["comments"].append(body["body"])
                return {}
            if method == "PATCH":
                self.issues[int(path.split("/")[-1])]["state"] = body["state"]
                return {}
            raise AssertionError(path)
        self.m.gh = gh
        self.more = []
        self.emails, self.email_ok = [], True

        def email(state, alert, issue, post=None):
            self.emails.append((state, alert["kind"], issue["number"] if issue else None))
            return (True, "email sent") if self.email_ok else (False, "email not sent: HTTP 502")
        self.m.email = email
        self.told = []
        self.m.identity_token = lambda audience: "id"
        self.m.tell = lambda endpoint, body, token: self.told.append((endpoint, body)) or {"noted": True}
        self.env = {"GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": "izy/nem2050-explorer", "GITHUB_REF": "refs/heads/main"}

    def run_once(self, *args):
        import os
        old = dict(os.environ)
        os.environ.update(self.env)
        try:
            return self.m.main(list(args))
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_all_clear(self):
        self.assertEqual(self.run_once(), 0)
        self.assertEqual(self.issues, {})
        self.assertTrue(all(h for _, h in self.calls), "every request carries the test header")

    def test_the_mornings_second_update(self):
        run = lambda title, end, at: {"display_title": title, "conclusion": end, "updated_at": at, "html_url": f"https://github.com/x/actions/runs/{at[8:10]}"}  # noqa: E731
        now = datetime(2026, 12, 28, 0, tzinfo=timezone.utc)
        ask = lambda runs: setattr(self, "more", runs) or self.m.daily_update("r", "t", now)  # noqa: E731
        good, other = run("display-more daily live", "success", "2026-12-27T21:30:00Z"), run("display-more stops dev", "failure", "2026-12-27T23:00:00Z")
        self.assertIsNone(ask([other, good]), "a build on development, or one by hand, isn't the morning's")
        bad = ask([run("display-more daily live", "failure", "2026-12-27T21:30:00Z"), good])
        self.assertIn("second data update (display-more) failed at 7:30 am, 28 Dec", bad["text"])
        old = ask([run("display-more daily live", "success", "2026-12-26T17:00:00Z")])
        self.assertIn("hasn't run since 3:00 am, 27 Dec", old["text"])

    def test_one_issue_per_alert_kept_open_then_closed(self):
        self.down = {"nemdata.gencost2050.au/data/status.json"}
        self.alerts = [{"kind": "hot_source", "text": "One source ...", "page": "https://nemdata.gencost2050.au/admin/usage"}]
        self.daily = "failure"
        self.assertEqual(self.run_once(), 0)
        titles = sorted(i["title"] for i in self.issues.values())
        self.assertEqual(titles, ["Alert: One source far above its normal use", "Alert: The daily data update failed", "Alert: nemdata.gencost2050.au isn't answering"])
        data = next(i for i in self.issues.values() if "nemdata.gencost2050.au isn't" in i["title"])
        self.assertIn("twice, 20 seconds apart", data["body"])
        self.assertIn("Look: https://nemdata.gencost2050.au/", data["body"])
        self.assertTrue(all(i["assignees"] == ["izy"] for i in self.issues.values()), "assigned to the repository's owner, so GitHub emails them")
        self.assertEqual(self.run_once(), 0)
        self.assertEqual(len(self.issues), 3, "no second issue (or email) while it lasts")
        self.down, self.alerts, self.daily = set(), [], "success"
        self.assertEqual(self.run_once(), 0)
        self.assertTrue(all(i["state"] == "closed" and i["comments"][0].startswith("Cleared:") for i in self.issues.values()))
        self.assertEqual(sorted(e[0] for e in self.emails), ["alert"] * 3 + ["cleared"] * 3, "an email when each opens and each clears, none while it lasts")

    def test_the_data_sites_own_check(self):
        self.check["checks"]["monthly"]["pass"] = self.check["pass"] = False
        self.assertEqual(self.run_once(), 0)
        (issue,) = self.issues.values()
        self.assertEqual(issue["title"], "Alert: The automatic check of the data site's files found something")
        self.assertIn("failed on: monthly.", issue["body"])
        self.assertNotIn("coverage", issue["body"])
        self.check["checks"]["monthly"]["pass"] = self.check["pass"] = True
        self.assertEqual(self.run_once(), 0)
        self.assertEqual((issue["state"], self.emails), ("closed", [("alert", "data_check", 1), ("cleared", "data_check", 1)]))
        self.check["built_at"] = (datetime.now(timezone.utc) - timedelta(hours=30)).isoformat()
        self.assertIsNone(self.m.data_check()[0], "yesterday morning's is still in time")
        self.check["built_at"] = (datetime.now(timezone.utc) - timedelta(hours=40)).isoformat()
        self.assertIn("40 hours ago", self.m.data_check()[0]["text"], "a morning with no check")
        self.down = {"/data/audit/latest.json"}
        self.assertEqual(self.m.data_check()[0], None)
        self.assertNotEqual(self.run_once(), 0, "a result that can't be read fails the run, which emails too")

    def test_every_kind_tested_once(self):
        self.assertEqual(self.run_once("--test", "all"), 0)
        self.assertEqual(len(self.issues), len(self.m.KINDS))
        for i in self.issues.values():
            self.assertTrue(i["title"].startswith("Test: "))
            self.assertEqual((i["state"], i["comments"]), ("closed", ["Test over: closed."]))
            self.assertIn("This is a test", i["body"])
            self.assertNotIn("<!-- alert:", i["body"], "a test issue is never taken for a real one")
        self.assertEqual(sorted(k for st, k, _ in self.emails if st == "test"), sorted(self.m.KINDS), "a TEST ALERT email for each kind")

    def test_a_test_from_dev_shows_the_development_sites_own_alert(self):
        self.alerts = [{"kind": "cut_off", "text": "Cloudflare cut off 66 answers ...", "page": "https://nemdata.gencost2050.au/admin/usage"}]
        for ref, site in (("refs/heads/dev", "nemdata-dev"), ("refs/heads/main", "nemdata")):
            self.issues.clear(), self.calls.clear()
            self.env["GITHUB_REF"] = ref
            self.assertEqual(self.run_once("--test", "cut_off"), 0)
            self.assertIn(f"https://{site}.gencost2050.au/health/alerts", [u for u, _ in self.calls])
            (issue,) = self.issues.values()
            self.assertEqual(issue["title"], "Test: Cloudflare cut off answers or timer runs on the data site")
            self.assertIn("cut off 66 answers", issue["body"])

    def test_an_email_that_cant_be_sent_is_noted_on_the_issue(self):
        self.email_ok = False
        self.alerts = [{"kind": "exceptions", "text": "The data site's code failed 1 time ...", "page": "https://nemdata.gencost2050.au/admin/usage"}]
        self.assertEqual(self.run_once(), 0)
        (issue,) = self.issues.values()
        self.assertEqual(issue["title"], "Alert: The data site's code failed (an uncaught error)")
        self.assertIn("The alert email couldn't be sent", issue["comments"][0])

    def test_where_the_email_goes(self):
        import os
        m = load_monitor()
        posted = []
        post = lambda url, body: (posted.append((url, body)) or (True, "email sent"))
        alert = {"kind": "mcp", "text": "It gave HTTP 500.", "page": "https://nemdata.gencost2050.au/developers"}
        issue = {"number": 9, "html_url": "https://github.com/izy/nem2050-explorer/issues/9"}
        old = os.environ.get("GITHUB_REF")
        try:
            for ref, want in (("refs/heads/main", "https://nemdata.gencost2050.au/health/alert-email"), ("refs/heads/dev", "https://nemdata-dev.gencost2050.au/health/alert-email")):
                os.environ["GITHUB_REF"] = ref
                self.assertEqual(m.email("alert", alert, issue, post), (True, "email sent"))
                self.assertEqual(posted[-1][0], want)
            self.assertEqual(posted[-1][1], {"state": "alert", "kind": "mcp", "title": "The AI connection (/mcp) isn't answering", "text": "It gave HTTP 500.",
                                             "page": "https://nemdata.gencost2050.au/developers", "issue": 9, "issue_url": "https://github.com/izy/nem2050-explorer/issues/9"})
            os.environ["GITHUB_REF"] = "refs/heads/other"
            self.assertFalse(m.email("alert", alert, issue, post)[0])
            os.environ["GITHUB_REF"] = "refs/heads/main"
            os.environ.pop("ACTIONS_ID_TOKEN_REQUEST_URL", None)
            self.assertEqual(m.email("alert", alert, issue), (False, "no email: no identity token for this run"))
        finally:
            if old is None:
                os.environ.pop("GITHUB_REF", None)
            else:
                os.environ["GITHUB_REF"] = old

    def test_a_check_that_cant_be_made_fails_the_run(self):
        self.alerts = None
        self.assertEqual(self.run_once(), 1)

    def test_each_finished_check_tells_the_data_site(self):
        want = [("https://nemdata.gencost2050.au/health/alert-email", {"state": "ran"})]
        self.assertEqual((self.run_once(), self.told), (0, want))
        self.told.clear()
        self.alerts = None
        self.assertEqual((self.run_once(), self.told), (1, want), "even with a check it couldn't make")
        self.told.clear()
        self.run_once("--test", "mcp")
        self.assertEqual(self.told, [], "a test isn't a check")

        def fails(*a):
            raise OSError("no answer")
        self.m.tell, self.alerts = fails, []
        self.assertEqual(self.run_once(), 0, "not being able to say so never fails the run")
        self.env["GITHUB_REF"] = "refs/heads/other"
        self.assertEqual(self.run_once(), 0)


if __name__ == "__main__":
    unittest.main()
