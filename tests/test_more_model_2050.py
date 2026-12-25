"""The 2050 model as a tool of the MCP server (nemdata/src/more/model_2050.js): the Try it page's own answer, from the page's own code
and data. tests/test_explorer_model.py holds that code to the page itself in a browser; this holds the tool to that code."""
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_FILES = ("site/assets/explorer-model.js", "site/assets/sliders.js", "site/data/sliders.json")

# The tool's settings, and the same in the page address's names.
CASES = [
    ({}, {}),
    ({"borrowing_rate": 8, "transmission_cost": 2}, {"rate": 8, "tx": 2}),
    ({"borrowing_rate": 3}, {"rate": 3}),
    ({"borrowing_rate": 10}, {"rate": 10}),
    ({"borrowing_rate": 5.3}, {"rate": 5.3}),
    ({"borrowing_rate": 7.1}, {"rate": 7.1}),
    ({"gas_price": 9.34}, {"gas": 9.34}),
    ({"gas_price": 17.45}, {"gas": 17.45}),
    ({"plant_life": "at_most_25_years"}, {"life": "cap25"}),
    ({"plant_life": "real_world"}, {"life": "by_record"}),
    ({"plant_life": "plus_5_years"}, {"life": "plus5"}),
    ({"plant_life": "plus_10_years"}, {"life": "plus10"}),
    ({"carbon_price": 0}, {"carbon": 0}),
    ({"carbon_price": 37}, {"carbon": 37}),
    ({"carbon_price": 517}, {"carbon": 517}),
    ({"nuclear": "built_no_extra_first_cost", "nuclear_cost": 31000}, {"nuclear": "low", "nuclear_cost": 31000}),
    ({"nuclear": "built_csiro_first_cost"}, {"nuclear": "csiro"}),
    ({"nuclear": "built_higher_first_cost", "nuclear_cost": 6700}, {"nuclear": "high", "nuclear_cost": 6700}),
    ({"nuclear_cost": 20000}, {"nuclear_cost": 20000}),
    ({"transmission_cost": 0.75}, {"tx": 0.75}),
    ({"renewables_cost": -1}, {"renewables": -1}),
    ({"renewables_cost": 1, "gas_price": 15}, {"renewables": 1, "gas": 15}),
    ({"wind_pace": 1.3}, {"wind": "1.3"}),
    ({"wind_pace": 1.5, "weather_year": 2019}, {"wind": "1.5", "weather": "2019"}),
    ({"weather_year": 2025}, {"weather": "2025"}),
    ({"borrowing_rate": 5, "gas_price": 15, "plant_life": "plus_5_years", "carbon_price": 100, "nuclear": "built_csiro_first_cost", "nuclear_cost": 9100, "transmission_cost": 1.5, "renewables_cost": -0.5},
     {"rate": 5, "gas": 15, "life": "plus5", "carbon": 100, "nuclear": "csiro", "nuclear_cost": 9100, "tx": 1.5, "renewables": -0.5}),
]
# Settings the page doesn't allow, and what the refusal must name.
REFUSED = [({"borrowing_rate": 2.9}, "3 to 10"), ({"borrowing_rate": 10.5}, "3 to 10"), ({"borrowing_rate": "8"}, "must be a number"), ({"gas_price": 30}, "9.34 to 17.45"),
           ({"carbon_price": -5}, "0 to 517"), ({"carbon_price": 600}, "0 to 517"), ({"nuclear": "yes"}, "not_built"), ({"nuclear_cost": 100}, "6700 to 31000"), ({"transmission_cost": 3}, "0.75 to 2"),
           ({"renewables_cost": 2}, "-1 to 1"), ({"wind_pace": 2}, "1.5, 1.3"), ({"weather_year": 2010}, "2011 to 2025"), ({"plant_life": "long"}, "at_most_25_years"), ({"coal_price": 5}, "Unknown argument"),
           ({"carbon_price": 300, "weather_year": 2014, "wind_pace": 1.5, "nuclear": "built_csiro_first_cost"}, "hasn't been run"), ({"carbon_price": 300, "weather_year": 2014, "borrowing_rate": 10}, "aren't close enough to full runs")]

JS = r"""
import { createRequire } from "node:module";
import { serveMcp, toolList } from "@/mcp.js";
import { RANGE, PACES, CSIRO, MODEL_FILES } from "@/more/model_2050.js";
const req = createRequire("ROOT/"), D = req("./site/data/sliders.json"), M = req("./site/assets/explorer-model.js").create(D);
const { cases, refused } = JSON.parse(process.argv[2]), reads = [];
const env = { SITE: { async get(k) { reads.push(k); return null; }, async head() { return null; } } };
const call = async (args) => (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "model_2050", arguments: args } }) }), env, Date.now())).json()).result.structuredContent;
const errors = async (args) => JSON.parse((await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "model_2050", arguments: args } }) }), env, Date.now())).json()).result.content[0].text).error;
const out = { describe: M.describe(), RANGE, PACES, CSIRO, MODEL_FILES, tool: toolList().find((t) => t.name === "model_2050"), cases: [], refused: [] };
for (const [a, page] of cases) out.cases.push([await call(a), M.answer(page)]);
for (const a of refused) out.refused.push(await errors(a));
out.nulls = await call({ borrowing_rate: null, nuclear: null }); out.reads = [...new Set(reads)];
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Model2050(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/").replace("ROOT", str(ROOT)))
            r = subprocess.run(["node", str(f), json.dumps({"cases": CASES, "refused": [a for a, _ in REFUSED]})], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def test_every_answer_is_the_pages(self):
        for (args, _), (got, page) in zip(CASES, self.r["cases"]):
            with self.subTest(args=args):
                a = got["answer"]
                self.assertEqual(f"${a['average_cost']:.1f}", page["shown"])
                self.assertEqual(a["in_words"], page["difference"])
                self.assertEqual(a["basis"], page["basis"])
                self.assertEqual(a["could_be_out_by_pct"], page["within_pct"])
                self.assertEqual(a["mix_pct"], {k.lower(): v for k, v in page["mix_pct"].items()})
                self.assertEqual((a["link"], got["page"]), (page["link"], page["link"]))
                m = re.match(r"\$([\d.]+) (more|less) .*\((.)([\d.]+)%\)$", page["difference"])
                want = (float(m[1]) * (1 if m[2] == "more" else -1), float(m[4]) * (1 if m[3] == "+" else -1)) if m else (0, 0)
                self.assertEqual((a["difference"], a["difference_pct"]), want)
                self.assertEqual({s["setting"] for s in a["settings"] if s["changed"]}, {k for k in args if k != "nuclear_cost" or "nuclear" in args} if args != {"borrowing_rate": 7.1} else set())

    def test_the_settings_are_listed_beside_csiros(self):
        s = {x["setting"]: x for x in self.r["cases"][1][0]["answer"]["settings"]}
        self.assertEqual(len(s), 10)
        self.assertEqual((s["borrowing_rate"]["used"], s["borrowing_rate"]["csiro"], s["transmission_cost"]["used"], s["transmission_cost"]["csiro"]), (8, 7, 2, 1))
        self.assertEqual((s["gas_price"]["used"], s["gas_price"]["changed"]), (13.39, False))
        moved = self.r["cases"][4][0]["answer"]
        self.assertEqual(next(x["used"] for x in moved["settings"] if x["setting"] == "borrowing_rate"), 5.5)
        self.assertIn("5.3 became 5.5", moved["notes"][0])
        alone = next(g for (a, _), (g, _) in zip(CASES, self.r["cases"]) if a == {"nuclear_cost": 20000})["answer"]
        self.assertIn("only counts when the first nuclear plants are built", alone["notes"][0])

    def test_what_the_page_doesnt_allow_is_refused(self):
        for (args, words), said in zip(REFUSED, self.r["refused"]):
            self.assertIn(words, said, args)

    def test_no_arguments_gives_csiros_case_and_every_setting(self):
        got = self.r["cases"][0][0]
        self.assertEqual(self.r["nulls"]["answer"], got["answer"])
        self.assertEqual((got["answer"]["average_cost"], got["answer"]["difference"]), (127.4, 0))
        offer = got["answer"]["settings_on_offer"]
        self.assertEqual([o["setting"] for o in offer], [s["setting"] for s in got["answer"]["settings"]])
        self.assertTrue(all(m["label"] and m["about"] and m["source"] and m["link"].startswith("https://") for o in offer for m in o["real_world"]))
        self.assertEqual(sum(len(o["real_world"]) for o in offer), sum(len(d["marks"]) for d in self.r["describe"]["settings"]))
        self.assertLess(len(json.dumps(got)), 60000)
        self.assertNotIn("settings_on_offer", self.r["cases"][1][0]["answer"])
        self.assertLessEqual(set(self.r["reads"]), {"generation.json", "version.json"})   # nothing from the bucket but the data's version

    def test_ranges_choices_and_csiros_settings_are_the_pages(self):
        d = {s["name"]: s for s in self.r["describe"]["settings"]}
        r, c = self.r["RANGE"], self.r["CSIRO"]
        for name, page in (("borrowing_rate", "rate"), ("gas_price", "gas"), ("nuclear_cost", "nuclear_cost"), ("transmission_cost", "tx"), ("renewables_cost", "renewables")):
            self.assertEqual(r[name], [d[page]["min"], d[page]["max"]], name)
            self.assertAlmostEqual(c[name], round(d[page]["csiro"], 2), 6, name)
        prices = [v for v in d["carbon"]["choices"] if v is not None]
        self.assertEqual(r["carbon_price"], [prices[0], prices[-1]])
        self.assertEqual(r["weather_year"], [int(d["weather"]["choices"][0]), int(d["weather"]["choices"][-1])])
        self.assertEqual((str(c["weather_year"]), d["life"]["csiro"], d["nuclear"]["csiro"], d["carbon"]["csiro"], d["wind"]["csiro"]), (d["weather"]["csiro"], "csiro", "none", None, None))
        self.assertEqual([str(p) for p in self.r["PACES"]], [v for v in d["wind"]["choices"] if v])
        offer = {o["setting"]: o for o in self.r["cases"][0][0]["answer"]["settings_on_offer"]}
        self.assertEqual(sorted(offer["plant_life"]["choices"].values()), sorted(d["life"]["words"].values()))
        self.assertEqual(sorted(offer["nuclear"]["choices"].values()), sorted(d["nuclear"]["words"].values()))
        props = self.r["tool"]["inputSchema"]["properties"]
        self.assertEqual({k: [props[k]["minimum"], props[k]["maximum"]] for k in r}, r)

    def test_the_note_says_what_it_is(self):
        note = self.r["cases"][1][0]["note"]
        for words in ("not a forecast", "an independent replication", "not peer-reviewed", "lowest cost the model finds"):
            self.assertIn(words, note)
        text = re.sub(r"https://[^\"]*", "", json.dumps([self.r["tool"], [g for g, _ in self.r["cases"]]]))   # the page's own short words stay in its links
        for word in ("C04", "cap25", "by_record", "S0", "held back", "undefined", "NaN", "\\u2014"):
            self.assertFalse(word in text, word)

    def test_the_mark_follows_the_models_files(self):
        """The data site goes online only when nemdata/ changes, so a change to the model's files must change this mark too."""
        h = hashlib.sha256(b"".join((ROOT / f).read_bytes() for f in MODEL_FILES)).hexdigest()[:12]
        self.assertEqual(self.r["MODEL_FILES"], h, f'the 2050 model\'s files changed: set MODEL_FILES in nemdata/src/more/model_2050.js to "{h}"')


if __name__ == "__main__":
    unittest.main()
