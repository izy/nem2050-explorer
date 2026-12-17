"""Checks on the site Worker's daily timer (worker/index.js): it asks GitHub to start aemo-daily on
main with the token, logs GitHub's answer, does nothing without a token, and hands other requests to
the static files. Runs the module with Node and a fake fetch; skipped where Node isn't installed.

Run with: python3 -m unittest discover -s tests
"""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HARNESS = r"""
import worker, { startAemoDaily } from "%s";
const calls = [];
const fakeFetch = async (url, init) => { calls.push({ url, init }); return new Response(null, { status: 204 }); };
const logs = [];
console.log = (s) => logs.push(s);
const withToken = await startAemoDaily({ GH_AEMO_DISPATCH_TOKEN: "tok" }, { cron: "41 20 * * *", scheduledTime: 0 }, fakeFetch);
const store = await startAemoDaily({ GH_AEMO_DISPATCH_TOKEN: { get: async () => "tok2" } }, { cron: "x" }, fakeFetch);
const none = await startAemoDaily({}, { cron: "41 20 * * *" }, fakeFetch);
const passed = [];
const res = await worker.fetch(new Request("https://x/missing.json"), { ASSETS: { fetch: async (r) => { passed.push(r.url); return new Response("404 page", { status: 404 }); } } });
process.stdout.write(JSON.stringify({ calls: calls.map((c) => ({ url: c.url, method: c.init.method, auth: c.init.headers.Authorization, body: c.init.body })), withToken, store, none, logs, passed, status: res.status }));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class TimerTests(unittest.TestCase):
    def test_timer(self):
        out = subprocess.run(["node", "--input-type=module", "-e", HARNESS % (ROOT / "worker" / "index.js").as_uri()],
                             capture_output=True, text=True, timeout=60, check=True)
        r = json.loads(out.stdout)
        self.assertEqual(len(r["calls"]), 2, "no call without a token")
        c = r["calls"][0]
        self.assertEqual(c["url"], "https://api.github.com/repos/izy/nem2050-explorer/actions/workflows/aemo-daily.yml/dispatches")
        self.assertEqual((c["method"], c["auth"], json.loads(c["body"])), ("POST", "Bearer tok", {"ref": "main"}))
        self.assertEqual(r["calls"][1]["auth"], "Bearer tok2")
        self.assertEqual((r["withToken"]["status"], r["withToken"]["answer"]), (204, "started"))
        self.assertEqual(r["none"]["answer"], "GH_AEMO_DISPATCH_TOKEN is not set")
        self.assertEqual(len(r["logs"]), 3)
        self.assertEqual((r["passed"], r["status"]), (["https://x/missing.json"], 404))


if __name__ == "__main__":
    unittest.main()
