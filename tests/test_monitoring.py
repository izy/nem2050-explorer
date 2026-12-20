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

// Alerts: none on a quiet log; then a burst of errors, tool errors, one hot source and spend past US$5.
const quiet = await src.alerts(env, now);
for (let i = 0; i < 30; i += 1) row(10, "198.51.100." + i, "Somewhere", 1, "Mozilla/5.0", "data", "/data/x.json", { status: 500, outcome: "error" });
for (let i = 0; i < 12; i += 1) row(9, "44.1.1.1", "Amazon", 14618, "Cursor/1.0.0", "mcp", "/mcp", { tool: "prices", outcome: "tool_error" });
for (let i = 0; i < 700; i += 1) row(5, "151.101.2." + (i % 250), "Fastly, Inc.", 394192, "curl/8.14.1", "data", "/data/bids/z" + i + ".json");
// Our own burst never alerts.
for (let i = 0; i < 900; i += 1) row(5, "34.1.1.1", "Anthropic, PBC", 396982, "HeadlessChrome", "page", "/", { test: 1, status: 500, outcome: "error" });
db.prepare("INSERT INTO ai_spend (month, usd, calls) VALUES ('2026-12', 5.2, 999)").run();
const loud = await src.alerts(env, now);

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
process.stdout.write(JSON.stringify({ who, summary, quiet, loud, pageLength: text.length, loggedTest: col(logged[0], "test"), loggedBytes: col(logged[0], "bytes"),
  alertsStatus: r2.status, alertsBody, summaryDay: summaryWritten.day, stored: db.prepare("SELECT day FROM daily_summary").all().map((x) => x.day) }));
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

    def test_alerts(self):
        self.assertEqual(self.r["quiet"], [])
        kinds = [a["kind"] for a in self.r["loud"]]
        self.assertEqual(kinds, ["errors", "tool_errors", "hot_source", "ai_spend"])
        for a in self.r["loud"]:
            self.assertEqual(a["page"], "https://nemdata.gencost2050.au/admin/usage")
            self.assertNotRegex(a["text"], r"\d+\.\d+\.\d+\.\d+", "never an address")
        self.assertIn("30 in the last hour", self.r["loud"][0]["text"], "our own 900 errors left out")
        self.assertIn("US$5.20", self.r["loud"][3]["text"])

    def test_the_worker_logs_the_test_header_and_sizes(self):
        self.assertEqual((self.r["loggedTest"], self.r["loggedBytes"], self.r["pageLength"]), (1, 1234, 1234))
        self.assertEqual(self.r["alertsStatus"], 200)
        self.assertEqual(set(self.r["alertsBody"]), {"checked", "alerts"})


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

        def fetch(url, data=None, headers=None, timeout=20):
            self.calls.append((url, (headers or {}).get("X-Nemdata-Test") or self.m.HEADERS.get("X-Nemdata-Test")))
            if "monitor-test" in url or any(d in url for d in self.down):
                return 503, "down", {}
            if url.endswith("/health/alerts"):
                return (200, json.dumps({"alerts": self.alerts}), {}) if self.alerts is not None else (500, "x", {})
            if url.endswith("/mcp"):
                return 200, json.dumps({"result": {"serverInfo": {"name": "nemdata"}}}), {}
            if url.endswith(".json"):
                return 200, "{}", {}
            return 200, "<title>NEM 2050 explorer</title>", {}
        self.m.fetch = fetch

        def gh(method, path, token, body=None):
            if "/actions/workflows/aemo-daily.yml/runs" in path:
                return {"workflow_runs": [{"conclusion": self.daily, "updated_at": "2026-12-19T21:00:00Z", "html_url": "https://github.com/x/actions/runs/1"}]}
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
        self.env = {"GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": "izy/nem2050-explorer"}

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

    def test_every_kind_tested_once(self):
        self.assertEqual(self.run_once("--test", "all"), 0)
        self.assertEqual(len(self.issues), len(self.m.KINDS))
        for i in self.issues.values():
            self.assertTrue(i["title"].startswith("Test: "))
            self.assertEqual((i["state"], i["comments"]), ("closed", ["Test over: closed."]))
            self.assertIn("This is a test", i["body"])
            self.assertNotIn("<!-- alert:", i["body"], "a test issue is never taken for a real one")

    def test_a_check_that_cant_be_made_fails_the_run(self):
        self.alerts = None
        self.assertEqual(self.run_once(), 1)


if __name__ == "__main__":
    unittest.main()
