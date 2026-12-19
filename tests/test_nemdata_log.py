"""The data site's private request log (nemdata/src/log.js and the Worker's fetch in index.js), run in Node with
a made-up D1 database: what each row holds for pages, /data/ files, /mcp and Make a chart's question records;
static files not logged; email addresses and phone numbers removed from questions; rows deleted after 12
months; no cookies."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HARNESS = r"""
const worker = (await import(process.argv[1])).default;
const log = await import(process.argv[2]);
const rows = [], deletes = [];
const LOG = { prepare(sql) { return { bind(...v) { return { async run() {
  if (sql.startsWith("INSERT")) { const cols = sql.slice(sql.indexOf("(") + 1, sql.indexOf(")")).split(", "); rows.push(Object.fromEntries(cols.map((c, i) => [c, v[i]]))); return { meta: { changes: 1 } }; }
  deletes.push({ sql, v }); return { meta: { changes: 3 } }; } }; } }; } };
const SITE = { async get(k) { return k === "status.json" ? { body: "{}", httpEtag: '"e"', text: async () => "{}" } : null; } };
const ASSETS = { fetch: async (r) => new Response(new URL(r.url).pathname.endsWith(".css") ? "css" : "<html>page</html>", { status: 200, headers: { "Content-Length": "17" } }) };
const env = { SITE, ASSETS, LOG };
const waits = [];
const ctx = { waitUntil: (p) => waits.push(p) };
const headers = { "CF-Connecting-IP": "203.0.113.44", "User-Agent": "Test browser 1.0", Referer: "https://example.com/from" };
async function go(path, init = {}) {
  const req = new Request("https://nemdata.test" + path, { headers, ...init });
  Object.defineProperty(req, "cf", { value: { country: "AU", region: "Queensland", city: "Brisbane", asn: 1221, asOrganization: "Example Telecom" } });
  const res = await worker.fetch(req, env, ctx); await Promise.all(waits);
  return { status: res.status, cookie: res.headers.get("set-cookie") };
}
const out = { calls: [] };
out.calls.push(await go("/prices?x=1"));
out.calls.push(await go("/data/status.json"));
out.calls.push(await go("/assets/style.css"));
out.calls.push(await go("/health"));
out.calls.push(await go("/mcp", { method: "POST", headers: { ...headers, "Content-Type": "application/json" },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "prices", arguments: { region: "sa", from: "2026-11" } } }) }));
out.calls.push(await go("/log/chart", { method: "POST", headers: { ...headers, "Content-Type": "application/json" },
  body: JSON.stringify({ question: "prices in sa 2025, call me on 0412 345 678 or +61 7 3123 4567, me@example.com.au, from 2025-01-01", reading: { choices: { measure: "price" } }, changed: true, ai: false }) }));
out.calls.push(await go("/log/chart", { method: "GET" }));
out.rows = rows;
out.pruned = await log.prune(env, Date.parse("2026-12-19T17:02:00Z"));
out.deletes = deletes;
out.scrub = ["coal 2015 2025", "2026-12-17", "call 07 3123 4567", "x@y.co", "between 2015 and 2025", "qld 2024-25"].map(log.scrub);
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class RequestLog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = ROOT / "nemdata" / "src"
        run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (src / "index.js").as_uri(), (src / "log.js").as_uri()],
                             capture_output=True, text=True, timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.r = json.loads(run.stdout)
        cls.by = {}
        for row in cls.r["rows"]:
            cls.by.setdefault(row["route"], []).append(row)

    def test_pages_data_mcp_and_chart_records_are_logged_but_not_static_files_or_health(self):
        self.assertEqual([r["route"] for r in self.r["rows"]], ["page", "data", "mcp", "chart", "chart"])
        self.assertEqual([r["path"] for r in self.r["rows"]][:3], ["/prices", "/data/status.json", "/mcp"])

    def test_what_a_row_holds(self):
        p = self.by["page"][0]
        self.assertEqual({k: p[k] for k in ("ip", "country", "region", "city", "asn", "network", "user_agent", "referrer", "method", "query", "status", "outcome", "bytes")},
                         {"ip": "203.0.113.44", "country": "AU", "region": "Queensland", "city": "Brisbane", "asn": 1221, "network": "Example Telecom",
                          "user_agent": "Test browser 1.0", "referrer": "https://example.com/from", "method": "GET", "query": "x=1", "status": 200,
                          "outcome": "answered", "bytes": 17})
        self.assertRegex(p["ts"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")
        self.assertIsInstance(p["ms"], int)

    def test_mcp_tool_and_arguments(self):
        m = self.by["mcp"][0]
        self.assertEqual((m["tool"], json.loads(m["arguments"])), ("prices", {"region": "sa", "from": "2026-11"}))

    def test_chart_question_scrubbed_with_its_reading(self):
        c = self.by["chart"][0]
        self.assertEqual(c["question"], "prices in sa 2025, call me on [number removed] or [number removed], [email removed], from 2025-01-01")
        self.assertEqual((json.loads(c["reading"]), c["changed"], c["ai"]), ({"choices": {"measure": "price"}}, 1, 0))
        self.assertEqual(self.r["calls"][5]["status"], 204)
        self.assertEqual(self.r["calls"][6]["status"], 405, "the record takes POST only")

    def test_years_and_dates_are_kept(self):
        self.assertEqual(self.r["scrub"], ["coal 2015 2025", "2026-12-17", "call [number removed]", "[email removed]", "between 2015 and 2025", "qld 2024-25"])

    def test_rows_go_after_twelve_months(self):
        self.assertEqual(self.r["pruned"], 3)
        self.assertEqual(self.r["deletes"], [{"sql": "DELETE FROM requests WHERE ts < ?", "v": ["2025-12-19T17:02:00.000Z"]}])

    def test_no_cookies(self):
        self.assertTrue(all(c["cookie"] is None for c in self.r["calls"]))


class Schema(unittest.TestCase):
    def test_the_table_matches_what_the_worker_writes(self):
        sql = (ROOT / "nemdata" / "log" / "schema.sql").read_text()
        js = (ROOT / "nemdata" / "src" / "log.js").read_text()
        cols = js[js.index("const COLUMNS = [") + len("const COLUMNS = ["): js.index("];", js.index("const COLUMNS = ["))]
        for c in [x.strip().strip('"') for x in cols.replace("\n", " ").split(",") if x.strip()]:
            self.assertRegex(sql, rf"\b{c}\b", c)


if __name__ == "__main__":
    unittest.main()
