"""A shared sliders link previews its own answer: worker/index.js's settingsPreview rewrites the page's
link-preview tags with the sliders' estimate (sliders.js) in the ask box's words (ask.js), and leaves any
other request, or a link with no change, exactly as the static files give it."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = r'''
import { readFile } from "node:fs/promises";
const root = process.argv[1];
const worker = (await import(new URL("worker/index.js", "file://" + root + "/").href)).default;
const types = { html: "text/html; charset=utf-8", json: "application/json" };
const env = { ASSETS: { fetch: async (r) => {
  const u = new URL(r.url ?? r); let p = u.pathname; if (p === "/sliders") p = "/sliders.html";
  try { const b = await readFile(root + "/site" + p); return new Response(b, { status: 200, headers: { "content-type": types[p.split(".").pop()] || "text/plain" } }); }
  catch { return new Response("404", { status: 404 }); } } } };
const out = {};
for (const q of ["?tx=2.00&renewables=-1.00", "", "?rate=7.0", "?carbon=150&rate=5.0"]) {
  const r = await worker.fetch(new Request("https://gencost2050.au/sliders" + q), env);
  const t = await r.text();
  const g = (re) => (t.match(re) || [])[1];
  out[q] = { status: r.status, title: g(/property="og:title" content="([^"]*)"/), desc: g(/property="og:description" content="([^"]*)"/),
             search: g(/name="description" content="([^"]*)"/), url: g(/property="og:url" content="([^"]*)"/) };
}
console.log(JSON.stringify(out));
'''


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class SettingsLinkPreview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run(["node", "--input-type=module", "-e", HARNESS, str(ROOT)], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr
        cls.out = json.loads(r.stdout)

    def test_a_settings_link_gives_its_answer(self):
        o = self.out["?tx=2.00&renewables=-1.00"]
        self.assertEqual(o["status"], 200)
        self.assertEqual(o["title"], "$130.3 per MWh with these settings · NEM 2050 explorer")
        self.assertIn("Cost of new transmission lines: 2.00 times CSIRO&#x27;s" if "&#x27;" in o["desc"] else "Cost of new transmission lines: 2.00 times CSIRO's", o["desc"])
        self.assertIn("+2.2%", o["desc"])
        self.assertEqual(o["desc"], o["search"])
        self.assertEqual(o["url"], "https://gencost2050.au/sliders?tx=2.00&amp;renewables=-1.00")

    def test_no_change_leaves_the_page_as_it_is(self):
        page = (ROOT / "site" / "sliders.html").read_text()
        for q in ("", "?rate=7.0"):
            self.assertEqual(self.out[q]["title"], "Try your own settings · NEM 2050 explorer", q)
            self.assertIn(self.out[q]["desc"], page, q)

    def test_the_worker_sees_the_sliders_page_first(self):
        text = (ROOT / "wrangler.jsonc").read_text()
        self.assertIn('"run_worker_first": ["/sliders", "/sliders.html", "/api/*"]', text)  # and the ask box's reader


if __name__ == "__main__":
    unittest.main()
