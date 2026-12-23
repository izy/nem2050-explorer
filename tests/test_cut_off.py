"""Runs of the data site's Worker that Cloudflare cuts off for too much processing or memory: the watch (nemdata/src/cutoff.js)
logs each one and notes when it last heard from the live site's timers, and /health/alerts (nemdata/src/sources.js) turns them into
an alert. All over the real log table in Node's own SQLite."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HARNESS = r"""
const { DatabaseSync } = await import("node:sqlite");
const { readFileSync } = await import("node:fs");
const tail = await import(process.argv[1]), src = await import(process.argv[2]);
const now = Date.parse("2026-12-23T02:00:00Z"), at = (min) => now - min * 60e3;
function log() {
  const db = new DatabaseSync(":memory:");
  db.exec(readFileSync(process.argv[3], "utf8"));
  db.exec("CREATE TABLE ai_spend (month TEXT PRIMARY KEY, usd REAL NOT NULL DEFAULT 0, calls INTEGER NOT NULL DEFAULT 0)");
  const LOG = { prepare(sql) { let vals = []; const st = { bind(...v) { vals = v; return st; }, async all() { return { results: db.prepare(sql).all(...vals) }; }, async run() { return db.prepare(sql).run(...vals); } }; return st; },
    batches: 0, async batch(list) { this.batches += 1; for (const s of list) await s.run(); } };
  return { db, LOG };
}
const ask = (script, outcome, extra = {}) => ({ scriptName: script, outcome, eventTimestamp: at(5), cpuTime: 605.4, wallTime: 2100.2, logs: [{ level: "log", message: ["tool rebids"] }],
  event: { request: { url: "https://nemdata.gencost2050.au/mcp?x=1", method: "POST", headers: { "cf-connecting-ip": "203.0.113.9", "user-agent": "Claude-User", ...(extra.headers || {}) }, cf: { country: "AU", asn: 1221, asOrganization: "Telstra", city: "Brisbane" } } }, ...extra.item });
const timer = (outcome, min = 5, script = "nemdata") => ({ scriptName: script, outcome, eventTimestamp: at(min), cpuTime: 40, wallTime: 900, logs: [], event: { cron: "2-59/5 * * * *", scheduledTime: at(min) } });
const out = {};
{  // Ordinary runs leave nothing, however many.
  const { db, LOG } = log();
  await tail.cutOffs([ask("nemdata", "ok"), ask("nemdata", "exception"), ask("nemdata", "canceled")], { LOG });
  out.ordinary = [db.prepare("SELECT count(*) AS n FROM requests").get().n, LOG.batches];
}
{
  const { db, LOG } = log();
  await tail.cutOffs([ask("nemdata", "ok"), ask("nemdata", "exceededCpu")], { LOG });
  await tail.cutOffs([ask("nemdata", "exceededMemory", { headers: { "X-Nemdata-Test": "data-site-chat" }, item: { logs: [{ message: ["something else"] }] } }), timer("exceededCpu")], { LOG });
  await tail.cutOffs([ask("nemdata-dev", "exceededCpu")], { LOG });
  out.rows = db.prepare("SELECT ts, ip, country, asn, network, city, user_agent, method, route, path, query, tool, status, outcome, ms, env, test, error FROM requests ORDER BY id").all();
  out.seen = db.prepare("SELECT value FROM settings WHERE key = 'tail_seen'").get().value;
  out.live = (await src.alerts({ LOG }, now)).filter((a) => a.kind === "cut_off");
  out.dev = (await src.alerts({ LOG, SITE_ENV: "dev" }, now)).filter((a) => a.kind === "cut_off");
  out.later = (await src.alerts({ LOG }, now + 20 * 60e3)).filter((a) => a.kind === "cut_off").length;
  // The development site's timers don't exist, so only the live site's are listened for.
  await tail.cutOffs([timer("ok", 1, "nemdata-dev")], { LOG });
  out.seenStill = db.prepare("SELECT value FROM settings WHERE key = 'tail_seen'").get().value;
}
{  // The watch itself: before it has ever been heard from, nothing; then an alert once 30 minutes pass without a word.
  const { LOG } = log(), kinds = async (env, t) => (await src.alerts(env, t)).map((a) => [a.kind, a.text]);
  out.never = await kinds({ LOG }, now);
  await tail.cutOffs([timer("ok", 0)], { LOG });
  out.fresh = await kinds({ LOG }, now + 29 * 60e3);
  out.silent = await kinds({ LOG }, now + 41 * 60e3);
  out.silentDev = await kinds({ LOG, SITE_ENV: "dev" }, now + 41 * 60e3);
}
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class CutOff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata/src/cutoff.js").as_uri(), (ROOT / "nemdata/src/sources.js").as_uri(),
                              str(ROOT / "nemdata/log/schema.sql")], capture_output=True, text=True, timeout=60)
        if out.returncode:
            raise AssertionError(out.stderr[-3000:])
        cls.r = json.loads(out.stdout)

    def test_ordinary_runs_leave_nothing(self):
        self.assertEqual(self.r["ordinary"], [0, 0], "no row, and the database isn't touched")

    def test_a_row_for_each_run_cut_off(self):
        a, b, c, d = self.r["rows"]
        self.assertEqual(a, {"ts": "2026-12-23T01:55:00.000Z", "ip": "203.0.113.9", "country": "AU", "asn": 1221, "network": "Telstra", "city": "Brisbane", "user_agent": "Claude-User", "method": "POST", "route": "mcp",
                             "path": "/mcp", "query": "x=1", "tool": "rebids", "status": 503, "outcome": "cut_off", "ms": 2100, "env": None, "test": None, "error": "exceededCpu after 605 ms of processing"})
        self.assertEqual((b["tool"], b["test"], b["error"]), (None, 1, "exceededMemory after 605 ms of processing"))
        self.assertEqual((c["route"], c["path"], c["method"], c["ip"], c["env"]), ("cron", "cron:2-59/5 * * * *", "CRON", None, None))
        self.assertEqual((d["env"], d["tool"]), ("dev", "rebids"))

    def test_each_site_alerts_for_its_own(self):
        (a,), (b,) = self.r["live"], self.r["dev"]
        self.assertIn("cut off 2 answers (AI connection: rebids) and 1 timer run on the data site in the last hour, for using too much processing or memory.", a["text"])
        self.assertIn("cut off 1 answer (AI connection: rebids) on the data site in the last hour, for using too much processing.", b["text"])
        self.assertNotRegex(a["text"], r"\d+\.\d+\.\d+\.\d+", "never an address")
        self.assertEqual(self.r["later"], 1, "it stays while any is within the hour")

    def test_an_alert_if_the_watch_goes_quiet(self):
        self.assertEqual((self.r["seen"], self.r["seenStill"]), ("2026-12-23T01:55:00.000Z",) * 2)
        self.assertEqual((self.r["never"], self.r["fresh"], self.r["silentDev"]), ([], [], []))
        ((kind, text),) = self.r["silent"]
        self.assertEqual(kind, "cut_off")
        self.assertIn("Nothing has been heard for 41 minutes", text)

    def test_the_worker_hands_them_over(self):
        text = (ROOT / "nemdata/src/index.js").read_text(encoding="utf-8")
        self.assertIn("async tail(events, env) { await cutOffs(events, env); }", text)

    def test_who_watches_whom(self):
        cfg = json.loads(re.sub(r"^\s*//.*$", "", (ROOT / "nemdata/wrangler.jsonc").read_text(encoding="utf-8"), flags=re.M))
        self.assertEqual(cfg["tail_consumers"], [{"service": "nemdata-dev"}], "another Worker watches the live site's")
        self.assertEqual(cfg["env"]["dev"]["tail_consumers"], [{"service": "nemdata-dev"}])


if __name__ == "__main__":
    unittest.main()
