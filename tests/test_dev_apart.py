"""The development site and the dev branch's code stay apart from the live site: each keeps its own MCP answers at the edge,
and display-more runs dev's code on the live files only for a folder the live site doesn't have (scripts/display_guard.py)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import display_guard  # noqa: E402

HARNESS = r"""
const { default: worker } = await import(process.argv[1]);
const edge = new Map(), url = (k) => (typeof k === "string" ? k : k.url);
globalThis.caches = { default: { async match(k) { const r = edge.get(url(k)); return r ? r.clone() : undefined; }, async put(k, r) { edge.set(url(k), r.clone()); } } };
const files = (price) => ({ "generation.json": { generation: "g1" }, "index.json": { days: ["2026-11-30"] },
  "monthly/sa.json": { months: [{ month: "2026-11", days: 30, price }] } });
const bucket = (price) => { const f = files(price); return { async get(k) { return k in f ? { size: 9, text: async () => JSON.stringify(f[k]) } : null; }, async head(k) { return k in f ? {} : null; }, async list() { return { objects: [] }; } }; };
const ASSETS = { fetch: async () => new Response("static") };
async function ask(host, env) {
  const r = await worker.fetch(new Request(`https://${host}/mcp`, { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "whats_available", arguments: {} } }) }), { ASSETS, ...env }, { waitUntil() {} });
  return { status: r.status, timing: r.headers.get("server-timing") || "" };
}
// The same question on the development site, which has nothing of its own in its bucket, and then on the live one.
const dev = await ask("nemdata-dev.gencost2050.au", { SITE_ENV: "dev", SITE: bucket(1), SITE_DEV: { async get() { return null; }, async head() { return null; } } });
const live = await ask("nemdata.gencost2050.au", { SITE: bucket(2) });
const again = await ask("nemdata.gencost2050.au", { SITE: bucket(2) });
process.stdout.write(JSON.stringify({ dev, live, again, kept: [...edge.keys()].filter((k) => k.includes("/mcp-answers/")).map((k) => new URL(k).host) }));
"""


class Apart(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_the_live_site_never_serves_an_answer_kept_by_the_development_site(self):
        run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata/src/index.js").as_uri()], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr[-2000:])
        r = json.loads(run.stdout)
        self.assertEqual((r["dev"]["status"], r["live"]["status"]), (200, 200))
        self.assertIn('desc="miss"', r["live"]["timing"], "the first live question is worked out afresh")
        self.assertIn('desc="hit"', r["again"]["timing"])
        self.assertEqual(r["kept"], ["nemdata-dev.gencost2050.au", "nemdata.gencost2050.au"])

    def test_dev_code_may_write_only_a_new_folder_of_the_live_files(self):
        def why(name, source, knows=("neverused", "neverused2")):
            with tempfile.TemporaryDirectory() as t:
                # main as it is, with folders its daily build has been told about ahead of their tool
                live = Path(t) / "main"
                for d in ("scripts/display", "nemdata/src"):
                    shutil.copytree(ROOT / d, live / d, ignore=shutil.ignore_patterns("__pycache__"))
                b = live / "scripts/display/build.py"
                b.write_text(b.read_text(encoding="utf-8").replace('r"^(?:generation', 'r"^(?:' + "".join(f"|{k}/x" for k in knows) + "|generation", 1), encoding="utf-8")
                p = Path(t) / "scripts/display/more"
                p.mkdir(parents=True)
                (p / f"{name}.py").write_text(source, encoding="utf-8")
                return display_guard.refusal(name, Path(t), live)
        self.assertIsNone(why("brand_new", 'PREFIX = ("neverused/", "neverused2/")\n'))
        self.assertIn("daily build would stop at neverused/", why("brand_new", 'PREFIX = ("neverused/",)\n', knows=()))
        self.assertIn("already has a folder ask/", why("brand_new", 'PREFIX = ("ask/",)\n'), "unlisted, but read by the live tools")
        self.assertIn("already has a folder price/", why("brand_new", 'PREFIX = ("price/",)\n'))
        self.assertIn("already has a folder summary/", why("brand_new", 'PREFIX = ("neverused/", "summary/brandnew/")\n'))
        self.assertIn("is on main", why("weather", 'PREFIX = ("neverused/",)\n'))
        self.assertIn("PREFIX", why("brand_new", 'X = "neverused/"\nPREFIX = (X,)\n'))
        self.assertIn("isn't a folder", why("brand_new", 'PREFIX = ("",)\n'))
        self.assertIn("one named module", why("daily", 'PREFIX = ("neverused/",)\n'))
        self.assertIn("no module", display_guard.refusal("brand_new", ROOT / "docs"))

    def test_every_folder_the_live_builds_write_is_known(self):
        for p in sorted((ROOT / "scripts/display/more").glob("*.py")):
            for folder in display_guard.prefixes(p.read_text(encoding="utf-8")):
                known = (ROOT / "scripts/display/build.py").read_text(encoding="utf-8")
                self.assertIn(folder.split("/")[0] + "/", known, p.name)

    def test_the_workflow_asks_first(self):
        y = (ROOT / ".github/workflows/display-more.yml").read_text(encoding="utf-8")
        plan, build = y.split("\n  build:\n")
        self.assertIn('python3 -I scripts/display_guard.py "$MODULE" dev-code', plan)
        self.assertIn("needs: plan", build)


if __name__ == "__main__":
    unittest.main()
