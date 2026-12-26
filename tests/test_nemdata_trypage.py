"""The private page for trying the X account's bot (nemdata/src/trypage.js): only a link whose code is known opens it, only on
the development site; each link sees its own questions, and the owner's sees them all; a follow-up carries what was said
before; a question a day over the limit, or from another site, isn't answered; and nothing about cost or workings is shown."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HARNESS = r"""
const { DatabaseSync } = await import("node:sqlite"), { createHash } = await import("node:crypto");
const t = await import(process.argv[1] + "trypage.js"), { drawTable } = await import(process.argv[1] + "bottable.js"), { T } = await import(process.argv[1] + "botchart.js");
const db = new DatabaseSync(":memory:"), hash = (s) => createHash("sha256").update(s).digest("hex"), BEN = "a".repeat(30), OWNER = "b".repeat(30);
db.exec("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT, added TEXT)");
db.prepare("INSERT INTO settings VALUES ('try_links', ?, 'x')").run(JSON.stringify({ [hash(BEN)]: { name: "Ann" }, [hash(OWNER)]: { name: "Owner", all: true } }));
const st = (sql) => { let vals = []; const s = { sql, bind(...v) { vals = v; return s; }, async all() { return { results: db.prepare(sql).all(...vals) }; }, async run() { db.prepare(sql).run(...vals); return {}; }, async first(col) { const r = db.prepare(sql).get(...vals) || null; return col ? (r ? r[col] : null) : r; } }; return s; };
const LOG = { prepare: st, batch: async (l) => { for (const s of l) await s.run(); } }, seen = [];
const say = (name, args) => ({ choices: [{ message: { content: "", tool_calls: [{ id: "c1", type: "function", function: { name, arguments: JSON.stringify(args) } }] } }], usage: { prompt_tokens: 1000, completion_tokens: 50 } });
let next = () => say("send_reply", { kind: "unclear", text: "", figures: [] });
const env = { LOG, SITE: { get: async () => null, head: async () => null }, toPng: async (svg) => new TextEncoder().encode("PNG" + svg.length), AI: { run: async (model, input) => { seen.push(JSON.stringify(input)); return next(); } } };
const now = Date.parse("2026-12-26T03:00:00Z"), waits = [], ctx = { waitUntil: (p) => waits.push(p) };
const go = async (path, body, { origin = "https://dev.example", method = body ? "POST" : "GET", at = now } = {}) => { const r = await t.serveTryPage(new Request("https://dev.example/try/" + path, { method, headers: body ? { Origin: origin, "Content-Type": "application/json" } : {}, body: body ? JSON.stringify(body) : undefined }), env, ctx, at); const text = await r.text(); let j = null; try { j = JSON.parse(text); } catch { j = null; } return { status: r.status, text, j, head: Object.fromEntries(r.headers) }; };
const out = {};
out.page = await go(BEN); out.none = [(await go("c".repeat(30))).status, (await go("")).status, (await go(BEN + "/x")).status, (await go(BEN + "/list/more")).status];
out.first = await go(BEN + "/ask", { question: "What's the price?" });
out.asked = seen.length;
out.second = await go(BEN + "/ask", { question: "and in SA?", after: out.first.j.id });
out.told = seen.at(-1).includes("They asked: \\\"What's the price?\\\"") && seen.at(-1).includes("You answered (the post they're replying to)");
out.owner = await go(OWNER + "/ask", { question: "Mine" });
db.prepare("UPDATE bot_page SET chart = '<svg/>' WHERE id = 1").run();
out.picture = [(await go(BEN + "/picture?id=1")), (await go(BEN + "/picture?id=3")).status];
out.lists = [(await go(BEN + "/list")).j, (await go(OWNER + "/list")).j];
out.mark = (await go(BEN + "/mark", { id: 1, mark: "wrong", comment: " too long " })).j; out.markOthers = (await go(BEN + "/mark", { id: 3, mark: "good" })).status; out.ownerMarks = (await go(OWNER + "/mark", { id: 1, mark: "good", comment: "" })).j;
out.elsewhere = (await go(BEN + "/ask", { question: "x" }, { origin: "https://elsewhere.example" })).status;
out.empty = (await go(BEN + "/ask", { question: "  " })).j; out.long = (await go(BEN + "/ask", { question: "x".repeat(1001) })).status;
next = () => { throw new Error("no credit"); }; out.broke = (await go(BEN + "/ask", { question: "What's the price?" })).j;
const ins = db.prepare("INSERT INTO bot_page (who, at, question, status) VALUES ('Ann', ?, 'q', 'answered')"); for (let i = 0; i < 150; i++) ins.run(now);
out.many = await go(BEN + "/ask", { question: "one more" }); out.tomorrow = (await go(BEN + "/ask", { question: "one more" }, { at: now + 864e5 + 1 })).status;
out.waits = waits.length; out.usd = db.prepare("SELECT usd FROM bot_page WHERE id = 1").get().usd; out.spent = db.prepare("SELECT usd FROM ai_spend").get().usd;
// Cells that are things, and a picture with a piece missing.
const farms = await drawTable({ tool: "fleet_capacity_factor", inputs: {}, columns: ["fleet_capacity_factor_pct", "highest", "lowest"] }, async () => ({ answer: { fuel: "wind", region: "Victoria", from: "2026-01", to: "2026-03", periods: ["2026 Q1", "2026 Q2"].map((period) => ({ period, fleet_capacity_factor_pct: 21.4, highest: { station: "Dundonnell Wind Farm", unit: "DUNDWF1", capacity_factor_pct: 34.7 }, lowest: { station: "Bald Hills", unit: "BALDHWF1", capacity_factor_pct: 1.7 } })) } }));
out.farms = farms.chart ? farms.chart.svg : farms.error; out.pieces = ["[object Object]", "undefined MW", "NaN"].map((x) => { try { T(0, 0, 20, x); return "drawn"; } catch (e) { return e.message; } });
// Rows are named: a battery by its name, not only its state; and a top 3 has three, for a tool that has no limit of its own.
const packs = { from: "2026-11-01", to: "2026-11-30", ranking: ["Alpha", "Bravo", "Charlie", "Delta"].map((battery, i) => ({ rank: i + 1, battery, region: "Queensland", sold_mwh: 900 - i, net_revenue: 5000 - i })) }, asks = [];
const fleet = async (n, a) => { asks.push({ ...a }); return a.limit ? { error: "Unknown argument: limit. batteries takes: unit, station." } : { answer: packs }; };
const words = (r) => (r.chart ? [...r.chart.svg.matchAll(/>([^<>]+)</g)].map((m) => m[1]) : [r.error]);
out.named = words(await drawTable({ tool: "batteries", inputs: { from: "2026-11", limit: 3, sort_by: "sold" }, columns: ["region", "sold_mwh"] }, fleet)); out.three = words(await drawTable({ tool: "batteries", inputs: { from: "2026-11" }, rows: 2 }, fleet)); out.askedLimit = asks.map((a) => a.limit || 0);
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't installed")
class TryPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata/src").as_uri() + "/"], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.out = json.loads(r.stdout)

    def test_only_a_known_link_opens_it(self):
        self.assertEqual(self.out["page"]["status"], 200)
        self.assertEqual(self.out["page"]["head"]["x-robots-tag"], "noindex, nofollow")
        self.assertEqual(self.out["page"]["head"]["cache-control"], "no-store")
        self.assertEqual(self.out["none"], [404, 404, 404, 404])

    def test_a_question_and_a_follow_up(self):
        first, second = self.out["first"]["j"], self.out["second"]["j"]
        self.assertEqual((first["status"], first["thread"], second["thread"]), ("answered", 1, 1))
        self.assertTrue(first["reply"])
        self.assertTrue(self.out["told"], "the bot is told what was said, as it is on X")
        self.assertGreaterEqual(self.out["asked"], 1)
        self.assertEqual(set(first), {"id", "thread", "at", "question", "status", "reply", "picture", "mark", "comment"}, "nothing of the cost or the workings")

    def test_each_link_sees_its_own(self):
        ann, owner = self.out["lists"]
        self.assertEqual(([x["id"] for x in ann], [x["id"] for x in owner]), ([2, 1], [3, 2, 1]))
        self.assertEqual([x["who"] for x in owner], ["Owner", "Ann", "Ann"])
        self.assertEqual((self.out["picture"][0]["status"], self.out["picture"][0]["head"]["content-type"], self.out["picture"][1]), (200, "image/png", 404))

    def test_marks_and_comments(self):
        self.assertEqual((self.out["mark"]["mark"], self.out["mark"]["comment"]), ("wrong", "too long"))
        self.assertEqual(self.out["markOthers"], 404)
        self.assertEqual((self.out["ownerMarks"]["mark"], self.out["ownerMarks"]["comment"]), ("good", None))

    def test_what_it_turns_away(self):
        self.assertEqual((self.out["elsewhere"], self.out["empty"]["error"], self.out["long"]), (404, "Type a question first.", 400))
        self.assertEqual((self.out["many"]["status"], self.out["tomorrow"]), (429, 200))
        self.assertIn("150 questions in a day", self.out["many"]["j"]["error"])
        self.assertEqual((self.out["broke"]["status"], self.out["broke"]["reply"]), ("failed", None))

    def test_it_is_finished_and_counted_if_the_page_is_closed(self):
        self.assertEqual(self.out["waits"], 5)
        self.assertGreater(self.out["usd"], 0)
        self.assertGreater(self.out["spent"], 0, "the money counts under the same monthly cap")

    def test_only_on_the_development_site(self):
        index = (ROOT / "nemdata/src/index.js").read_text()
        dev = index[index.index("  if (dev) {"):index.index("  let res;")]
        self.assertIn("serveTryPage(", dev)
        self.assertEqual(index.count("serveTryPage("), 1)

    def test_a_cell_that_is_a_thing(self):
        self.assertIn(">34.7%, Dundonnell Wind Farm<", self.out["farms"])
        self.assertIn(">1.7%, Bald Hills<", self.out["farms"])
        self.assertEqual(self.out["pieces"], ["part of the picture had no figure"] * 3)

    def test_rows_have_their_names_and_as_many_as_asked(self):
        for name in ("Alpha", "Bravo", "Charlie"):
            self.assertIn(name, self.out["named"])
        self.assertNotIn("Delta", self.out["named"])
        self.assertTrue(any("highest energy sold first" in x for x in self.out["named"]), self.out["named"][:4])
        self.assertIn("Bravo", self.out["three"])
        self.assertNotIn("Charlie", self.out["three"])
        self.assertEqual(self.out["askedLimit"], [3, 0, 0])


if __name__ == "__main__":
    unittest.main()
