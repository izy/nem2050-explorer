"""How the data site answers for its files (nemdata/src/index.js): the log's size for a stored file is the file's own, with the
file read once, and a live file that can't be read shows as delayed instead of failing."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HARNESS = r"""
console.error = () => {};
const { default: worker } = await import(process.argv[1]);
const { tick } = await import(process.argv[2]);
const edge = new Map(), url = (k) => (typeof k === "string" ? k : k.url);
globalThis.caches = { default: { async match(k) { const r = edge.get(url(k)); return r ? r.clone() : undefined; }, async put(k, r) { edge.set(url(k), r.clone()); } } };
const rows = [];
const LOG = { prepare(sql) { let v = []; const st = { bind(...x) { v = x; return st; }, async first() { return null; }, async all() { return { results: [] }; },
  async run() { if (sql.startsWith("INSERT INTO requests")) { const cols = sql.match(/\(([^)]*)\)/)[1].split(", "); rows.push(Object.fromEntries(cols.map((c, i) => [c, v[i]]))); } return {}; } }; return st; } };
const text = JSON.stringify({ days: "é".repeat(5000) }), size = new TextEncoder().encode(text).length;
const f = { "price/sa/2012-11.json": text, "live/units.json": text, "live/now.json": "{\"price_demand\": {\"inter", "live/status.json": "{" };
let tees = 0;
const tee = ReadableStream.prototype.tee;
ReadableStream.prototype.tee = function (...a) { tees += 1; return tee.apply(this, a); };
const SITE = { async get(k) { return k in f ? { size: new TextEncoder().encode(f[k]).length, httpEtag: '"e"', text: async () => f[k], body: new Response(f[k]).body } : null; },
  async head(k) { return k in f ? { httpEtag: '"e"' } : null; }, async put(k, v) { f[k] = v; }, async delete() {}, async list() { return { objects: [] }; } };
const out = { size, seen: [] };
async function call(path, init = {}) {
  const waits = [];
  const r = await worker.fetch(new Request("https://nemdata.gencost2050.au" + path, init), { SITE, LOG, ASSETS: { fetch: async () => new Response("x") } }, { waitUntil: (p) => waits.push(p) });
  const before = tees, body = await r.text();
  await Promise.all(waits);
  out.seen.push({ path, status: r.status, length: new TextEncoder().encode(body).length, bytes: rows[rows.length - 1].bytes, headers: [...r.headers.keys()].filter((h) => h.includes("bytes")) });
  return body;
}
await call("/data/price/sa/2012-11.json");      // from the bucket
tees = 0;
await call("/data/live/units.json");            // never kept
out.uncachedTees = tees;
await call("/data/price/sa/2012-11.json");      // from the edge
await call("/data/price/sa/2012-11.json", { method: "HEAD" });
await call("/data/price/sa/2012-11.json", { headers: { "If-None-Match": '"e"' } });
out.now = JSON.parse(await call("/data/live/now.json"));
// The timer writes a damaged panel file afresh.
f["live/status.json"] = "{}";
await tick({ SITE }, Date.parse("2026-12-24T00:02:00Z"), async () => new Response("", { status: 500 }));
out.after = JSON.parse(f["live/now.json"]);
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class FileAnswers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata/src/index.js").as_uri(), (ROOT / "nemdata/src/live.js").as_uri()],
                             capture_output=True, text=True, timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr[-3000:])
        cls.r = json.loads(run.stdout)

    def test_the_log_has_each_files_size_without_reading_it_twice(self):
        bucket, uncached, kept, head, same, _ = self.r["seen"]
        for x in (bucket, uncached, kept):
            self.assertEqual((x["status"], x["length"], x["bytes"]), (200, self.r["size"], self.r["size"]), x["path"])
        self.assertEqual((head["status"], head["bytes"], same["status"], same["bytes"]), (200, 0, 304, 0))
        self.assertEqual(self.r["uncachedTees"], 0)
        self.assertTrue(all(x["headers"] == [] for x in self.r["seen"]), "the edge copy's own note of its size is never sent")

    def test_a_live_file_that_cant_be_read_shows_as_delayed(self):
        self.assertEqual(self.r["seen"][-1]["status"], 200)
        now = self.r["now"]
        self.assertEqual((now["price_demand"], now["mix"]), ({"delayed": True, "last_good": None}, {"delayed": True, "last_good": None}))
        self.assertIn("AEMO", now["credit"])
        self.assertIn("AEMO", self.r["after"]["credit"], "and the timer writes it afresh")


if __name__ == "__main__":
    unittest.main()
