"""Checks on the site Worker's daily timers (worker/index.js): each cron asks GitHub to start its
workflow (aemo-daily, aemo-watchdog) on main with the token, logs GitHub's answer, does nothing without
a token or for an unknown cron, every cron in wrangler.jsonc has a workflow, and other requests go to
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
import worker, { startWorkflow, WORKFLOWS } from "%s";
const calls = [];
const fakeFetch = async (url, init) => { calls.push({ url, init }); return new Response(null, { status: 204 }); };
const logs = [];
console.log = (s) => logs.push(s); console.error = () => {};
const withToken = await startWorkflow({ GH_AEMO_DISPATCH_TOKEN: "tok" }, { cron: "41 20 * * *", scheduledTime: 0 }, fakeFetch);
const store = await startWorkflow({ GH_AEMO_DISPATCH_TOKEN: { get: async () => "tok2" } }, { cron: "17 23 * * *" }, fakeFetch);
const live = await startWorkflow({ GH_AEMO_DISPATCH_TOKEN: "tok" }, { cron: "47 */2 * * *" }, fakeFetch);
const unknown = await startWorkflow({ GH_AEMO_DISPATCH_TOKEN: "tok" }, { cron: "x" }, fakeFetch);
const early = await startWorkflow({ GH_AEMO_DISPATCH_TOKEN: "tok" }, { cron: "31 18 * * *" }, fakeFetch);
const whole = await startWorkflow({ GH_AEMO_DISPATCH_TOKEN: "tok" }, { cron: "8 19 * * *" }, fakeFetch);
const none = await startWorkflow({}, { cron: "41 20 * * *" }, fakeFetch);
const down = await startWorkflow({ GH_AEMO_DISPATCH_TOKEN: "tok" }, { cron: "41 20 * * *" }, async () => { throw new TypeError("fetch failed"); });
const passed = [];
const res = await worker.fetch(new Request("https://x/missing.json"), { ASSETS: { fetch: async (r) => { passed.push(r.url); return new Response("404 page", { status: 404 }); } } });
process.stdout.write(JSON.stringify({ calls: calls.map((c) => ({ url: c.url, method: c.init.method, auth: c.init.headers.Authorization, body: c.init.body })), withToken, store, unknown, none, down, logs, passed, status: res.status, workflows: WORKFLOWS }));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class TimerTests(unittest.TestCase):
    def test_timer(self):
        out = subprocess.run(["node", "--input-type=module", "-e", HARNESS % (ROOT / "worker" / "index.js").as_uri()],
                             capture_output=True, text=True, timeout=60, check=True)
        r = json.loads(out.stdout)
        self.assertEqual(len(r["calls"]), 5, "no call without a token")
        self.assertEqual([json.loads(r["calls"][i]["body"]) for i in (3, 4)],
                         [{"ref": "main", "inputs": {"early": "true", "force": "true"}}, {"ref": "main", "inputs": {"force": "true"}}],
                         "4:31 am without the bids, 5:08 am the whole update")
        self.assertEqual(r["calls"][2]["url"], "https://api.github.com/repos/izy/nem2050-explorer/actions/workflows/aemo-watchdog.yml/dispatches")
        self.assertEqual(json.loads(r["calls"][2]["body"]), {"ref": "main", "inputs": {"live_only": "true"}}, "every 2 hours: the live panel alone")
        c = r["calls"][0]
        self.assertEqual(c["url"], "https://api.github.com/repos/izy/nem2050-explorer/actions/workflows/aemo-daily.yml/dispatches")
        self.assertEqual((c["method"], c["auth"], json.loads(c["body"])), ("POST", "Bearer tok", {"ref": "main", "inputs": {"force": "true"}}))
        self.assertEqual(r["calls"][1]["url"], "https://api.github.com/repos/izy/nem2050-explorer/actions/workflows/aemo-watchdog.yml/dispatches")
        self.assertEqual(r["calls"][1]["auth"], "Bearer tok2")
        self.assertEqual(r["unknown"]["answer"], "no workflow for this timer")
        self.assertEqual((r["withToken"]["status"], r["withToken"]["answer"]), (204, "started"))
        self.assertEqual(r["none"]["answer"], "GH_AEMO_DISPATCH_TOKEN is not set")
        self.assertEqual((r["down"]["status"], r["down"]["answer"]), (None, "GitHub couldn't be reached: fetch failed"))
        self.assertEqual(len(r["logs"]), 7)
        crons = json.loads("\n".join(l for l in (ROOT / "wrangler.jsonc").read_text().splitlines()
                                      if not l.lstrip().startswith("//")))["triggers"]["crons"]
        self.assertEqual(sorted(r["workflows"]), sorted(crons), "every timer in wrangler.jsonc has a workflow")
        config = "\n".join(l for l in (ROOT / "wrangler.jsonc").read_text().splitlines() if not l.lstrip().startswith("//"))
        self.assertIs(json.loads(config)["workers_dev"], False, "the site answers at its own address only")
        for wf in r["workflows"].values():
            wf = wf[0] if isinstance(wf, list) else wf
            self.assertTrue((ROOT / ".github" / "workflows" / wf).exists(), wf)
        self.assertEqual((r["passed"], r["status"]), (["https://x/missing.json"], 404))


if __name__ == "__main__":
    unittest.main()
