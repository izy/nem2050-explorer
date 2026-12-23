"""The data site's private usage page (nemdata/src/admin.js), run in Node: the Worker's own check of Cloudflare
Access's token (a real RS256 signature from a made-up team key; wrong audience, issuer, email, expiry, key or
signature refused; refused too when the Worker secrets aren't set), and the page and its CSV downloads over a
request log held in Node's own SQLite with the real table. Questions typed by visitors are shown escaped and
can't become spreadsheet formulas. /admin is neither counted nor logged."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HARNESS = r"""
const { DatabaseSync } = await import("node:sqlite");
const worker = (await import(process.argv[1])).default;
const schema = (await import("node:fs")).readFileSync(process.argv[2], "utf8");
const db = new DatabaseSync(":memory:");
db.exec(schema);
// D1's API over SQLite.
const LOG = { prepare(sql) { let vals = []; const st = { bind(...v) { vals = v; return st; },
  async all() { return { results: db.prepare(sql).all(...vals) }; }, async run() { const r = db.prepare(sql).run(...vals); return { meta: { changes: r.changes } }; },
  async first() { return db.prepare(sql).get(...vals) || null; } }; return st; } };
const ins = db.prepare("INSERT INTO requests (ts, ip, country, region, city, asn, network, user_agent, route, path, tool, status, outcome, question, reading, changed, ai) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)");
const now = Date.parse("2026-12-19T10:00:00Z");  // 8 pm NEM time
const at = (h) => new Date(now - h * 3600e3).toISOString();
ins.run(at(1), "203.0.113.1", "AU", "Queensland", "Brisbane", 1221, "Telstra", "Mozilla", "page", "/prices", null, 200, "answered", null, null, null, null);
ins.run(at(2), "203.0.113.1", "AU", "Queensland", "Brisbane", 1221, "Telstra", "Mozilla", "data", "/data/price/sa/2026-11.json", null, 200, "answered", null, null, null, null);
ins.run(at(3), "198.51.100.9", "US", "Virginia", "Ashburn", 16509, "Amazon", "Claude-User", "mcp", "/mcp", "prices", 200, "answered", null, null, null, null);
ins.run(at(3), "198.51.100.9", "US", "Virginia", "Ashburn", 16509, "Amazon", "Claude-User", "mcp", "/mcp", "ping", 429, "refused", null, null, null, null);
ins.run(at(4), "203.0.113.1", "AU", "Queensland", "Brisbane", 1221, "Telstra", "Mozilla", "chart", "/log/chart", null, 204, "answered",
  "=HYPERLINK(\"x\") <script>alert(1)</script> prices in sa", JSON.stringify({ choices: { measure: "price", regions: ["sa"] }, refused: null }), 0, 0);
ins.run(at(4), "203.0.113.1", "AU", "Queensland", "Brisbane", 1221, "Telstra", "Mozilla", "chart", "/log/chart", null, 204, "answered",
  "wind curtailed", JSON.stringify({ choices: {}, refused: "curtailment" }), 0, 0);
db.prepare("INSERT INTO requests (ts, ip, country, city, user_agent, route, path, status, outcome, question, reading, changed, ai, test) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
  .run(at(5), "203.0.113.7", "AU", "Brisbane", "Mozilla", "chart", "/log/chart", 204, "answered", "our own question about wind", JSON.stringify({ choices: { measure: "fuel", regions: ["qld"] }, refused: null }), 0, 0, 1);
ins.run(at(24 * 30), "192.0.2.5", "NZ", "", "Auckland", 9500, "Old", "Mozilla", "page", "/old", null, 200, "answered", null, null, null, null);

// A made-up Access team key, and tokens signed with it.
const kp = await crypto.subtle.generateKey({ name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"]);
const pub = await crypto.subtle.exportKey("jwk", kp.publicKey);
const other = await crypto.subtle.generateKey({ name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"]);
let certFetches = 0;
globalThis.fetch = async (u) => { certFetches += 1; if (String(u) !== "https://team.example.cloudflareaccess.com/cdn-cgi/access/certs") throw new Error("unexpected " + u);
  return new Response(JSON.stringify({ keys: [{ ...pub, kid: "k1", alg: "RS256", use: "sig" }] }), { status: 200 }); };
const b64 = (x) => Buffer.from(typeof x === "string" ? x : JSON.stringify(x)).toString("base64url");
async function token(claims = {}, { key = kp.privateKey, kid = "k1", alg = "RS256" } = {}) {
  const h = b64({ alg, kid, typ: "JWT" }), p = b64({ aud: ["aud-tag"], iss: "https://team.example.cloudflareaccess.com", email: "owner@example.com",
    exp: Math.floor(Date.now() / 1000) + 600, iat: Math.floor(Date.now() / 1000), ...claims });
  const sig = Buffer.from(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", key, new TextEncoder().encode(`${h}.${p}`))).toString("base64url");
  return `${h}.${p}.${sig}`;
}
const secrets = { ACCESS_TEAM_DOMAIN: "team.example.cloudflareaccess.com", ACCESS_AUD: "aud-tag", ADMIN_EMAIL: "Owner@Example.com" };
const points = [], logged = [];
const USAGE = { writeDataPoint(p) { points.push(p); } };
const ASSETS = { fetch: async () => new Response("static", { status: 200 }) };
const LOGW = { prepare(sql) { return sql.startsWith("INSERT") ? { bind() { return { async run() { logged.push(sql); } }; } } : LOG.prepare(sql); } };
async function get(path, tok, env = { ...secrets, LOG: LOGW, USAGE, ASSETS }) {
  const res = await worker.fetch(new Request("https://nemdata.test" + path, { headers: tok ? { "Cf-Access-Jwt-Assertion": tok } : {} }), env, { waitUntil() {} });
  return { status: res.status, body: await res.text(), type: res.headers.get("content-type"), robots: res.headers.get("x-robots-tag"),
           cache: res.headers.get("cache-control"), csp: res.headers.get("content-security-policy"), location: res.headers.get("location"),
           disposition: res.headers.get("content-disposition") };
}
const good = await token();
const out = {
  none: await get("/admin/usage"),
  noSecrets: await get("/admin/usage", good, { LOG: LOGW, USAGE, ASSETS }),
  wrongAud: await get("/admin/usage", await token({ aud: ["other"] })),
  wrongIss: await get("/admin/usage", await token({ iss: "https://evil.cloudflareaccess.com" })),
  wrongEmail: await get("/admin/usage", await token({ email: "someone@example.com" })),
  expired: await get("/admin/usage", await token({ exp: Math.floor(Date.now() / 1000) - 10 })),
  otherKey: await get("/admin/usage", await token({}, { key: other.privateKey })),
  unknownKid: await get("/admin/usage", await token({}, { kid: "k9" })),
  noneAlg: await get("/admin/usage", (await token()).split(".").map((x, i) => (i === 0 ? b64({ alg: "none", kid: "k1" }) : x)).join(".")),
  tampered: await get("/admin/usage", (() => { const [h, p, s] = good.split("."); return [h, b64({ ...JSON.parse(Buffer.from(p, "base64url")), email: "owner@example.com", aud: ["aud-tag"], extra: 1 }), s].join("."); })()),
  root: await get("/admin", good),
  page: await get("/admin/usage?from=2026-12-13&to=2026-12-19", good),
  opened: await get("/admin/usage", good), nemToday: new Date(Date.now() + 10 * 3600e3).toISOString().slice(0, 10),
  csv: await get("/admin/usage.csv?section=questions&from=2026-12-13&to=2026-12-19", good),
  csvAddresses: await get("/admin/usage.csv?section=addresses&from=2026-12-13&to=2026-12-19", good),
  badSection: await get("/admin/usage.csv?section=everything", good),
};
// How many times a page load tags the log's rows (the costly part): once for the sections, once for the 24-hour summary.
let tagging = 0, statements = 0;
const counting = { prepare(sql) { statements += 1; if (sql.includes("known_sources")) tagging += 1; return LOGW.prepare(sql); } };
out.counted = await get("/admin/usage?from=2026-12-13&to=2026-12-19", good, { ...secrets, LOG: counting, USAGE, ASSETS });
out.tagging = tagging; out.statements = statements;
// The database overloaded once: tried again after a short wait, and the page comes whole.
let fails = 1;
const once = { prepare(sql) { if (sql.includes("known_sources") && fails > 0) { fails -= 1; const st = { bind() { return st; }, async all() { throw new Error("D1_ERROR: D1 DB is overloaded. Too many resources consumed within a 10 second window"); } }; return st; } return LOGW.prepare(sql); } };
out.overloadedOnce = await get("/admin/usage?from=2026-12-13&to=2026-12-19", good, { ...secrets, LOG: once, USAGE, ASSETS });
// Overloaded each time: the page still comes, saying which parts couldn't load, instead of failing.
const always = { prepare(sql) { if (sql.includes("known_sources")) { const st = { bind() { return st; }, async all() { throw new Error("D1_ERROR: D1 DB is overloaded. Too many requests queued."); } }; return st; } return LOGW.prepare(sql); } };
out.flaky = await get("/admin/usage?from=2026-12-13&to=2026-12-19", good, { ...secrets, LOG: always, USAGE, ASSETS });
out.certFetches = certFetches;
out.points = points.length; out.logged = logged.length;
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Admin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--no-warnings", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata" / "src" / "index.js").as_uri(),
                              str(ROOT / "nemdata" / "log" / "schema.sql")], capture_output=True, text=True, timeout=120)
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.r = json.loads(run.stdout)

    def test_the_page_tags_the_log_once_not_once_per_section(self):
        self.assertEqual(self.r["counted"]["status"], 200)
        self.assertEqual(self.r["tagging"], 2, "one statement for all the sections, one for the 24-hour summary")
        self.assertLessEqual(self.r["statements"], 4)
        self.assertEqual(self.r["counted"]["body"], self.r["page"]["body"], "the same page as before")

    def test_an_overloaded_database_is_tried_again(self):
        self.assertEqual(self.r["overloadedOnce"]["status"], 200)
        self.assertNotIn("Couldn't load", self.r["overloadedOnce"]["body"])
        self.assertEqual(self.r["overloadedOnce"]["body"], self.r["page"]["body"])

    def test_an_overloaded_database_doesnt_take_the_page_down(self):
        f = self.r["flaky"]
        self.assertEqual(f["status"], 200)
        self.assertIn("Couldn't load this part: D1_ERROR: D1 DB is overloaded. Too many requests queued.", f["body"])
        self.assertIn("<h1>Usage, nemdata</h1>", f["body"])

    def test_refused_without_a_valid_token_for_the_one_email(self):
        for k in ("none", "noSecrets", "wrongAud", "wrongIss", "wrongEmail", "expired", "otherKey", "unknownKid", "noneAlg", "tampered", "badSection"):
            want = 404 if k == "badSection" else 403
            self.assertEqual(self.r[k]["status"], want, k)
            if want == 403:
                self.assertNotIn("Busiest", self.r[k]["body"], k)

    def test_opens_on_today(self):
        day = self.r["nemToday"]
        self.assertEqual(self.r["opened"]["status"], 200)
        self.assertIn(f"By range: {day} to {day} (NEM time)", self.r["opened"]["body"])

    def test_the_page(self):
        p = self.r["page"]
        self.assertEqual(p["status"], 200)
        self.assertEqual((p["robots"], p["cache"]), ("noindex, nofollow", "no-store"))
        self.assertIn("default-src 'none'", p["csp"])
        self.assertNotIn("<script>", p["body"], "visitors' words are escaped, and the page has no scripts")
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", p["body"])
        for title in ("Last 24 hours", "real visitors", "AI services, last 24 hours", "Daily summaries", "Who it came from", "Calls by day", "Calls by hour of day",
                      "Pages", "Data files", "AI connection tools", "Make a chart questions", "Countries", "Networks", "Busiest addresses",
                      "Errors and refusals", "AI connection clients by user agent", "Our own traffic", "US$10 cap"):
            self.assertIn(title, p["body"], title)
        # AI services are named instead of a city; real visitors keep their place.
        self.assertIn("<td>via Claude</td>", p["body"])
        self.assertIn("203.0.113.1", p["body"])
        self.assertIn("Claude-User", p["body"])
        self.assertIn("refused: curtailment", p["body"])
        self.assertIn("our own question about wind", p["body"], "our questions are listed, marked as ours")
        self.assertIn("Not ours: 2 questions read", p["body"])
        self.assertIn("price · sa", p["body"])
        self.assertNotIn("/old", p["body"], "outside the range")
        self.assertIn('name="viewport"', p["body"])
        self.assertEqual(self.r["root"]["status"], 302)
        self.assertEqual(self.r["root"]["location"], "/admin/usage")

    def test_csv_of_the_rows_shown(self):
        c = self.r["csv"]
        self.assertEqual(c["status"], 200)
        self.assertTrue(c["type"].startswith("text/csv"))
        self.assertIn("attachment", c["disposition"])
        lines = c["body"].strip().split("\r\n")
        self.assertEqual(lines[0], "time,question,read_as,changed,ai,ours,place")
        self.assertEqual(len(lines), 4, "ours are listed too, marked")
        self.assertTrue(any("our own question about wind" in l and "yes (checks (test header))" in l for l in lines))
        self.assertTrue(any(l.startswith('2026-12-19 16:00,"\'=HYPERLINK') for l in lines), "a formula can't run in a spreadsheet")
        self.assertIn("203.0.113.1", self.r["csvAddresses"]["body"])

    def test_admin_is_neither_counted_nor_logged(self):
        self.assertEqual((self.r["points"], self.r["logged"]), (0, 0))

    def test_certificates_kept_between_requests(self):
        self.assertLessEqual(self.r["certFetches"], 3, "fetched once, and again only for an unknown key")


class NotPublic(unittest.TestCase):
    def test_no_admin_email_team_or_audience_in_the_repository(self):
        text = (ROOT / "nemdata" / "src" / "admin.js").read_text() + (ROOT / "nemdata" / "wrangler.jsonc").read_text()
        self.assertNotIn("cloudflareaccess.com\"", text.replace("${team}", ""))
        # The one address allowed is the site's own sender for alert emails (src/alertmail.js); where they go is kept out.
        self.assertNotRegex(text.replace("alerts@gencost2050.au", ""), r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}", "no email address")
        self.assertNotRegex(text, r"\b[0-9a-f]{64}\b", "no audience tag")


if __name__ == "__main__":
    unittest.main()
