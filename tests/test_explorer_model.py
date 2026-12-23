"""The 2050 model module for other tools (site/assets/explorer-model.js): it gives exactly what the sliders page
gives. About 30 settings go through the module and through the real sliders page (headless Chrome on a local copy
of the site), and the cost must match to the cent, with the same words, the same basis (a full run or an
estimate) and the same refusals for settings the page doesn't offer yet.

Run with: python3 -m unittest discover -s tests
"""
import functools
import http.server
import json
import re
import shutil
import subprocess
import threading
import unittest
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CHROME = next((c for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser") if shutil.which(c)), None)

# Settings in the page address's names and units. Some sit between a slider's steps on purpose.
CASES = [
    {},
    {"gas": 15, "rate": 5},
    {"rate": 5.3},
    {"rate": 3},
    {"rate": 10},
    {"gas": 9.34},
    {"gas": 17.45},
    {"gas": 12.345},
    {"life": "cap25"},
    {"life": "plus10"},
    {"life": "by_record"},
    {"carbon": 38},
    {"carbon": 139},
    {"carbon": 50},
    {"carbon": 0},
    {"carbon": 517},
    {"carbon": 37},
    {"nuclear": "low"},
    {"nuclear": "csiro"},
    {"nuclear": "high", "nuclear_cost": 25000},
    {"nuclear": "csiro", "carbon": 100},
    {"tx": 2},
    {"tx": 0.75, "rate": 6},
    {"renewables": -1},
    {"renewables": 0.5, "gas": 11},
    {"wind": "1.3"},
    {"wind": "1.5", "carbon": 50},
    {"wind": "1.3", "nuclear": "csiro", "carbon": 50},
    {"weather": "2019"},
    {"weather": "2012", "carbon": 50},
    {"weather": "2019", "nuclear": "csiro"},
    {"wind": "1.3", "weather": "2019", "carbon": 50},
    {"wind": "1.3", "weather": "2019", "nuclear": "csiro"},
    {"wind": "1.3", "weather": "2019", "nuclear": "csiro", "carbon": 50},
    {"rate": 5, "gas": 15, "life": "plus5", "carbon": 100, "nuclear": "csiro", "nuclear_cost": 9100, "tx": 1.5, "renewables": -0.5},
]


def node(script: str):
    out = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, timeout=120)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


def module_answers(cases):
    return node(f"""
const M = require("./site/assets/explorer-model.js"), D = require("./site/data/sliders.json");
const m = M.create(D);
console.log(JSON.stringify({{ describe: m.describe(), answers: {json.dumps(cases)}.map((c) => m.answer(c)) }}));
""")


def live_cases(describe):
    """Only the settings the page offers: a setting it doesn't show is ignored by the page but refused by the module."""
    names = {d["name"]: d for d in describe["settings"]}
    keep = []
    for c in CASES:
        if all(k in names for k in c) and ("life" not in c or c["life"] in names["life"]["choices"]):
            keep.append(c)
    return keep


def address(case):
    return urllib.parse.urlencode({k: v for k, v in case.items() if v is not None})


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@unittest.skipUnless(shutil.which("node"), "needs node")
class Module(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = module_answers(CASES)
        cls.D = json.loads((SITE / "data" / "sliders.json").read_text())

    def test_csiros_answer_is_the_sites(self):
        site = json.loads((SITE / "data" / "site.json").read_text())
        self.assertEqual(self.D["base_average_cost"], site["base"]["average_cost"])
        self.assertEqual(self.out["describe"]["csiro"]["cost"], round(site["base"]["average_cost"], 2))
        self.assertEqual(self.out["answers"][0]["basis"], "full model run")
        self.assertEqual(self.out["answers"][0]["cost"], round(site["base"]["average_cost"], 2))

    def test_only_live_settings_are_offered(self):
        names = [d["name"] for d in self.out["describe"]["settings"]]
        ready = self.D.get("ready", {})
        for key, lever in (("tx", "tx"), ("renewables", "renewables"), ("wind", "wind_cap"), ("weather", "weather")):
            self.assertEqual(key in names, bool(ready.get(lever)), key)
        life = next(d for d in self.out["describe"]["settings"] if d["name"] == "life")
        self.assertEqual(life["choices"], self.D["life_steps"])

    def test_refusals_and_moves(self):
        out = node("""
const M = require("./site/assets/explorer-model.js"), D = require("./site/data/sliders.json");
const m = M.create(D);
console.log(JSON.stringify([m.answer({ rate: 12 }), m.answer({ colour: "red" }), m.answer({ nuclear: "maybe" }), m.answer({ rate: 5.3 }), m.answer({ carbon: 37 })]));
""")
        for a in out[:3]:
            self.assertFalse(a["ok"])
            self.assertTrue(a["why"])
        self.assertEqual(out[3]["moved"], [{"name": "rate", "asked": 5.3, "used": 5.5}])
        self.assertEqual(out[4]["moved"][0]["used"], 35 if 38 not in [m.get("carbon") for m in self.D["real_world"]] else 38)

    def test_every_mark_opens_its_source(self):
        for d in self.out["describe"]["settings"]:
            for m in d["marks"]:
                self.assertTrue(m["link"].startswith("https://"), m)
                self.assertTrue(m["label"] and m["about"] and m["source"], m)

    def test_public_words(self):
        text = json.dumps(self.out)
        for word in ("held_back", "held-back", "pilot", "batch", "NUC", "HiGHS", "linopy", "Claude", "S0", "S1", "S2", "S3"):
            self.assertNotIn(word, text, word)


@unittest.skipUnless(shutil.which("node") and CHROME, "needs node and Chrome")
class SameAsThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        first = module_answers(CASES)
        cls.cases = live_cases(first["describe"])
        cls.answers = module_answers(cls.cases)["answers"]
        handler = functools.partial(QuietHandler, directory=str(SITE))
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        port = cls.server.server_address[1]

        def page(case):
            url = f"http://127.0.0.1:{port}/sliders.html" + (f"?{address(case)}" if case else "")
            dom = subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-proxy-server",
                                  "--virtual-time-budget=15000", "--dump-dom", url], capture_output=True, text=True, timeout=90).stdout
            get = lambda pat: (re.search(pat, dom) or [None, None])[1]
            return {"answer": get(r'id="sl-answer"[^>]*>([^<]*)<'), "cost": get(r'id="sl-answer"[^>]*data-cost="([^"]+)"'),
                    "diff": get(r'id="sl-diff"[^>]*>([^<]*)<'), "exact_hidden": bool(re.search(r'id="sl-exact"[^>]*hidden', dom)),
                    "how_hidden": bool(re.search(r'id="sl-how"[^>]*hidden', dom)), "how": get(r'id="sl-how"[^>]*>([^<]*)<')}
        with ThreadPoolExecutor(4) as pool:
            cls.pages = list(pool.map(page, cls.cases))

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_the_page_states_the_same_closeness_as_the_module(self):
        """One figure for each combination of settings, never one for all: the module's, on the page's own line."""
        seen = set()
        for case, a, pg in zip(self.cases, self.answers, self.pages):
            if a["ok"] and a["basis"] == "estimate":
                m = re.search(r"it (?:was within|could be out by about) ([0-9.]+)%", pg["how"])
                self.assertIsNotNone(m, (case, pg["how"]))
                self.assertEqual(float(m[1]), a["within_pct"], (case, pg["how"]))
                seen.add(a["within_pct"])
        self.assertGreater(len(seen), 2, seen)

    def test_enough_settings(self):
        self.assertGreaterEqual(len(self.cases), 28)

    def test_each_setting_matches_the_page_to_the_cent(self):
        import html
        for case, a, p in zip(self.cases, self.answers, self.pages):
            with self.subTest(case=case):
                self.assertIsNotNone(p["answer"], "the page didn't answer")
                if a["ok"]:
                    self.assertEqual(f'{a["cost"]:.2f}', p["cost"])
                    self.assertEqual(a["shown"], html.unescape(p["answer"]))
                    self.assertEqual(a["difference"], html.unescape(p["diff"]))
                    self.assertEqual(a["basis"] == "full model run", not p["exact_hidden"])
                    self.assertEqual(p["how_hidden"], a["basis"] == "full model run")  # the estimate line shows with an estimate
                else:
                    self.assertEqual(html.unescape(p["answer"]), "—")
                    self.assertTrue(p["how_hidden"] and p["exact_hidden"], "no answer, so no line on how it was got")
                    self.assertIsNone(p["cost"])
                    self.assertEqual(a["why"], html.unescape(p["diff"]))


if __name__ == "__main__":
    unittest.main()
