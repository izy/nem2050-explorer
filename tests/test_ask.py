"""The ask box on the sliders page (site/assets/ask.js).

A visitor's words are read, in their own browser, as slider settings; the reading is shown back before any
answer; the answer is the sliders' own estimate. These tests run ask.js in Node over a fixed set of requests
(ordinary, awkward, out of range and off topic), check its answers against the sliders' estimator, check its
wording for words that take a side, and check that nothing in it can send or keep what a visitor types.
"""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASK = ROOT / "site" / "assets" / "ask.js"
SLIDERS = ROOT / "site" / "assets" / "sliders.js"
PAGE = ROOT / "site" / "data" / "sliders.json"
SITE = ROOT / "site" / "data" / "site.json"
ACCURACY = ROOT / "data" / "sliders" / "accuracy-1.json"

GAS_LOW = 9.3386865119637
GAS_HIGH = 17.44741429983381  # GenCost's high 2050 gas price, $ a GJ (ask.js GAS_HIGH)

# (words, expected): a dict of changed settings, or ("reply", key), or ("outside", [keys]).
CASES = [
    ("a 5% discount rate", {"rate": 5}),
    ("What if borrowing cost 5% and transmission lines cost twice as much?", {"rate": 5, "tx": 2}),
    ("interest rates of 8%", {"rate": 8}),
    ("interest rates 2 points higher", {"rate": 9}),
    ("cost of capital halved", {"rate": 3.5}),
    ("a 5.3% discount rate", {"rate": 5.5}),
    ("discount rate 12%", ("outside", ["rate"])),
    ("a discount rate of 7%", {}),
    ("gas at $15 a gigajoule", {"gas": 15}),
    ("gas 20% dearer", {"gas": 16.07}),
    ("gas price $11", {"gas": 11}),
    ("GenCost's low gas price", {"gas": GAS_LOW}),
    ("gas at $25", ("outside", ["gas"])),
    ("gas twice as expensive", ("outside", ["gas"])),
    ("a carbon price of $100 a tonne", {"carbon": 100}),
    ("carbon tax of $35", {"carbon": 35}),
    ("carbon price $105 a tonne", {"carbon": 100}),
    ("carbon price $600", ("outside", ["carbon"])),
    ("no 30% rule", {"carbon": 0}),
    ("drop the target and add a carbon price of $200", {"carbon": 200}),
    ("nuclear plants at $12,000 a kilowatt", {"nuclear": "low", "nuclear_cost": 12000}),
    ("What if nuclear cost $15,000 a kilowatt and gas was $14?", {"gas": 14, "nuclear": "low", "nuclear_cost": 15000}),
    ("nuclear at 12k per kW", {"nuclear": "low", "nuclear_cost": 12000}),
    ("nuclear at $12 million per MW", {"nuclear": "low", "nuclear_cost": 12000}),
    ("nuclear costs double", {"nuclear": "csiro", "nuclear_cost": 19212}),
    ("nuclear at $4,000 per kW", ("outside", ["nuclear_cost"])),
    ("what if nuclear cost what the UAE paid", {"nuclear": "low", "nuclear_cost": 9100}),
    ("nuclear at Hinkley's cost", {"nuclear": "low", "nuclear_cost": 31000}),
    ("build nuclear", {"nuclear": "csiro"}),
    ("what if the first nuclear plants cost more", {"nuclear": "high"}),
    ("nuclear with no extra cost for being first", {"nuclear": "low"}),
    ("no nuclear", ("reply", "nonuclear")),
    ("transmission lines costing twice as much", {"tx": 2}),
    ("transmission 50% dearer", {"tx": 1.5}),
    ("transmission costs 25% lower", {"tx": 0.75}),
    ("transmission three times the cost", ("outside", ["tx"])),
    ("solar and wind at GenCost's lowest costs", {"renewables": -1}),
    ("renewables at GenCost's highest", {"renewables": 1}),
    ("solar 10% cheaper", {"renewables": -0.65}),
    ("batteries half the price", ("outside", ["renewables"])),
    ("plants last 10 years longer", {"life": "plus10"}),
    ("every plant life 5 years longer", {"life": "plus5"}),
    ("real-world lives", {"life": "by_record"}),
    ("plants paid off over 25 years", {"life": "cap25"}),
    ("plants paid off over 50 years", ("outside", ["life"])),
    ("a 5% discount rate, gas at $15 and a carbon price of $100", {"rate": 5, "gas": 15, "carbon": 100}),
    ("nuclear at $10,000 a kilowatt with a 4% discount rate", {"rate": 4, "nuclear": "low", "nuclear_cost": 10000}),
    ("CSIRO's settings", {}),
    ("what about small modular reactors?", ("reply", "smr")),
    ("how much will my power bill be?", ("reply", "bills")),
    ("what is the grid doing right now?", ("reply", "now")),
    ("what about the grid in 2030", ("reply", "years")),
    ("what if Eraring stays open?", ("reply", "untested")),
    ("what about nuclear waste costs?", ("reply", "untested")),
    ("no nuclear before 2040", ("reply", "untested")),
    ("a cap on building wind farms", {}),
    ("what about Germany?", ("reply", "places")),
    ("90% renewables", ("reply", "target")),
    ("is nuclear better than renewables?", ("reply", "view")),
    ("hello there", ("reply", "unread")),
    ("", ("reply", "empty")),
    ("cheaper renewables", {"renewables": -1}),
    # Read wrongly before (20 Dec 2026): a vague cost said back, not chosen quietly; the plant lives reply for coal;
    # the weather year and wind build pace sliders; plain numbers after a slider's name.
    ("cheap nuclear", {"nuclear": "low", "nuclear_cost": 6700}),
    ("what if nuclear was expensive", {"nuclear": "high", "nuclear_cost": 31000}),
    ("keep coal open longer", ("reply", "coal")),
    ("what if coal plants stay open 10 years longer", ("reply", "coal")),
    ("use the 2019 weather", {"weather": "2019"}),
    ("what about 2015's weather and a carbon price of 50", {"weather": "2015", "carbon": 50}),
    ("weather year 2030", ("outside", ["weather"])),
    ("the 2011 weather", {}),
    ("carbon price 100 and nuclear at 9000", {"carbon": 100, "nuclear": "low", "nuclear_cost": 9000}),
    ("wind farms built at 1.3 GW a year", {"wind_cap": 31200}),
    ("1.5 GW of wind a year and a $400 carbon price", {"wind_cap": 36000, "carbon": 400}),
    ("only 1.3 gigawatts of new onshore wind farms built each year", {"wind_cap": 31200}),
    ("wind built at the recent pace", {"wind_cap": 31200}),
    ("wind at 2 GW a year", ("outside", ["wind_cap"])),
    ("discount rate 5", {"rate": 5}),
    ("gas price 11", {"gas": 11}),
    # Read wrongly in the 48-question check on the development site (20 Dec 2026, 1:30 pm).
    ("cheap solar", {"renewables": -1}),
    ("solar and wind get cheaper", {"renewables": -1}),
    ("batteries cheaper", {"renewables": -1}),
    ("5% rate with cheap solar", {"rate": 5, "renewables": -1}),
    ("renewables cost more than expected", {"renewables": 1}),
    ("no new transmission", ("reply", "untested")),
    ("no carbon price", ("reply", "nocarbon")),
    # A carbon price of zero, said any way, reads as no carbon price (21 Dec 2026, 6:45 pm check).
    ("carbon price of zero", ("reply", "nocarbon")),
    ("$0 carbon price", ("reply", "nocarbon")),
    ("zero carbon price", ("reply", "nocarbon")),
    ("a carbon price of $0", ("reply", "nocarbon")),
    ("carbon price 0", ("reply", "nocarbon")),
    ("carbon price at $0 a tonne", ("reply", "nocarbon")),
    ("$100 carbon price", {"carbon": 100}),
    ("carbon price of $10", {"carbon": 10}),
    ("carbon price of zero and gas at $15", {"gas": 15}),
    ("no carbon price and a 5% discount rate", {"rate": 5}),
    ("stricter emissions limit", ("reply", "target")),
    ("a looser emissions cap", ("reply", "target")),
    ("a bad wind year", ("reply", "weather")),
    # The third 48-question check (21 Dec 2026, 12:50 pm).
    ("slow wind rollout", {"wind_cap": 31200}),
    ("what if wind farms are built more slowly", {"wind_cap": 31200}),
    ("a wind drought", ("reply", "weather")),
    ("snowy 2.0 delayed", ("reply", "untested")),
    ("the first nuclear plants cost more", {"nuclear": "high"}),
    # A vague cost word for any slider: its cheapest or dearest end, said back.
    ("what if borrowing is cheap", {"rate": 3}),
    ("cheap gas", {"gas": GAS_LOW}),
    ("cheaper transmission", {"tx": 0.75}),
    ("nuclear priced like a bargain with a carbon price of 100", {"carbon": 100, "nuclear": "low", "nuclear_cost": 6700}),
    ("what if nuclear plants took 20 years to build", ("reply", "untested")),
    # Read wrongly in the second 48-question check (20 Dec 2026, 7:35 pm).
    ("build wind faster", ("reply", "windfaster")),
    ("plants retire early", ("reply", "retire")),
    ("coal plants close early", ("reply", "retire")),
    ("more hydrogen", ("reply", "untested")),
    ("lots of electric cars", ("reply", "untested")),
    ("what if demand doubles", ("reply", "untested")),
    ("high interest rates", {"rate": 10}),
    ("low interest rates", {"rate": 3}),
    ("high gas prices", {"gas": GAS_HIGH}),
    ("net zero by 2050", ("reply", "target")),
] + [
    # A negative is read before what it's about (23 Dec 2026): these switched nuclear on, or took the figure ruled out.
    ("What if we don't build nuclear", ("reply", "nonuclear")),
    ("what if nuclear isn't built", ("reply", "nonuclear")),
    ("we rule out nuclear", ("reply", "nonuclear")),
    ("no need for nuclear", ("reply", "nonuclear")),
    ("never build nuclear", ("reply", "nonuclear")),
    ("nuclear ban", ("reply", "nonuclear")),
    ("what if the ban is lifted", ("reply", "allowed")),
    ("Gas is not $20 but $12", {"gas": 12}),
    ("Keep the old coal plants open ten years longer", ("reply", "coal")),
    ("keep existing coal stations open 10 years longer", ("reply", "coal")),
    ("What if solar and wind don't get cheaper", {"renewables": 1}),
    # and more of the same kind, for every slider that has one
    ("we go without nuclear and gas is $15", {"gas": 15}),
    ("a carbon price of $100 but no nuclear", {"carbon": 100}),
    ("what if nuclear never goes ahead", ("reply", "nonuclear")),
    ("what if we don't ban nuclear", ("reply", "allowed")),
    ("nuclear not at $9,000 but $15,000", {"nuclear": "low", "nuclear_cost": 15000}),
    ("gas at $12, not $20", {"gas": 12}),
    ("a 5% discount rate instead of 7%", {"rate": 5}),
    ("what if gas isn't cheap", {"gas": GAS_HIGH}),
    ("what if renewables aren't expensive", {"renewables": -1}),
    ("what if batteries never get cheaper", {"renewables": 1}),
    ("what if nuclear isn't cheap", {"nuclear": "high", "nuclear_cost": 31000}),
    ("what if nuclear isn't expensive", {"nuclear": "low", "nuclear_cost": 6700}),
    ("what if we don't have a carbon price", ("reply", "nocarbon")),
    ("what if transmission doesn't double", ("reply", "unread")),
    ("what if plants don't last 10 years longer", ("reply", "unread")),
    ("what if weather isn't 2011's but 2019's", {"weather": "2019"}),
    ("run our coal plants for 10 more years", ("reply", "coal")),
    ("nuclear at $12,000 without the extra cost for being first", {"nuclear": "low", "nuclear_cost": 12000}),
    # A typed price is every large plant's, the first ones included; the extra cost goes on only when it's asked for.
    ("build nuclear at $25,000", {"nuclear": "low", "nuclear_cost": 25000}),
    ("nuclear at $25,000 with CSIRO's extra cost for being first", {"nuclear": "csiro", "nuclear_cost": 25000}),
    ("nuclear at $12,000 plus the first-of-a-kind premium", {"nuclear": "csiro", "nuclear_cost": 12000}),
    ("nuclear at $12,000, the first plants costing more", {"nuclear": "high", "nuclear_cost": 12000}),
    # "Dearer" is read as "cheaper" is, the other way; which of two is cheaper or dearer is a view, not a setting.
    ("solar and wind get dearer", {"renewables": 1}),
    ("gas gets dearer", {"gas": GAS_HIGH}),
    ("dearer transmission", {"tx": 2}),
    ("what if the first nuclear plants are dearer", {"nuclear": "high"}),
    ("is nuclear cheaper than wind?", ("reply", "view")),
    ("is nuclear dearer than wind?", ("reply", "view")),
    # Solar, wind and batteries share a slider: one asked for apart from the others is said, with the nearest reading.
    ("what if only batteries get cheaper and solar and wind stay the same", {"renewables": -1}),
    ("solar gets cheaper but wind doesn't", {"renewables": -1}),
    ("wind gets dearer but not solar", {"renewables": 1}),
    ("solar 10% cheaper while batteries stay the same", {"renewables": -0.65}),
    ("solar gets cheaper and wind gets dearer", {"renewables": -1}),
    # Nuclear allowed isn't nuclear built: the model, left to choose, builds none. Built only when the question says so.
    ("What if the ban on nuclear power is lifted?", ("reply", "allowed")),
    ("allow nuclear", ("reply", "allowed")),
    ("what if nuclear was legal?", ("reply", "allowed")),
    ("let the model choose nuclear", ("reply", "allowed")),
    ("let the model choose nuclear if it's cheapest", ("reply", "allowed")),
    ("allow nuclear but don't force anyone to build it", ("reply", "allowed")),
    ("lift the ban but don't build any", ("reply", "allowed")),
    ("nuclear as an option", ("reply", "allowed")),
    ("would the model build nuclear if it was allowed?", ("reply", "allowed")),
    ("allow nuclear and gas at $15", {"gas": 15}),
    ("lift the ban and build nuclear at $25,000", {"nuclear": "low", "nuclear_cost": 25000}),
    ("lift the ban and build it", {"nuclear": "csiro"}),
    ("allow nuclear at $12,000 a kilowatt", {"nuclear": "low", "nuclear_cost": 12000}),
    ("nuclear isn't allowed", ("reply", "nonuclear")),
    ("don't allow nuclear", ("reply", "nonuclear")),
    ("what if nuclear is illegal", ("reply", "nonuclear")),
    ("keep the nuclear ban", ("reply", "nonuclear")),
    # "No premium" is no extra cost for being first; "a premium" is CSIRO's.
    ("Build nuclear, but not at a premium", {"nuclear": "low"}),
    ("build nuclear with no premium", {"nuclear": "low"}),
    ("build nuclear and don't add a premium", {"nuclear": "low"}),
    ("build nuclear without the premium", {"nuclear": "low"}),
    ("nuclear at $12,000 with no premium", {"nuclear": "low", "nuclear_cost": 12000}),
    ("build nuclear at a premium", {"nuclear": "csiro"}),
    ("build nuclear with CSIRO's premium", {"nuclear": "csiro"}),
    ("nuclear at $12,000 plus the premium", {"nuclear": "csiro", "nuclear_cost": 12000}),
    ("don't build nuclear at a premium", ("reply", "nonuclear")),
    # The first plants are three, built together: any other number is read as those, and said.
    ("What if we only build one large nuclear power station?", {"nuclear": "csiro"}),
    ("Build one nuclear plant", {"nuclear": "csiro"}),
    ("just one nuclear reactor", {"nuclear": "csiro"}),
    ("build 5 nuclear reactors", {"nuclear": "csiro"}),
    ("one nuclear plant at $15,000 a kilowatt", {"nuclear": "low", "nuclear_cost": 15000}),
    ("build three nuclear plants", {"nuclear": "csiro"}),
    ("build nuclear power stations", {"nuclear": "csiro"}),
    ("don't build a single nuclear plant", ("reply", "nonuclear")),
    # "Power station" alone isn't the grid today; a named one, or a count of today's, is.
    ("what does a power station cost", ("reply", "unread")),
    ("Eraring power station", ("reply", "now")),
    ("how many power stations are there", ("reply", "now")),
]

RUN = r"""
const A = require(process.argv[1]), SE = require(process.argv[2]);
const D = require(process.argv[3]), site = require(process.argv[4]);
const job = JSON.parse(require("fs").readFileSync(0, "utf8"));
if (job.accuracy) { D.accuracy_sets = job.accuracy.sets; D.accuracy_levers = job.accuracy.levers; }
const C = A.context(D, site);
const out = {};
out.cases = job.cases.map((q) => {
  const r = A.read(q, C);
  const res = { kind: r.kind, reply: r.reply, changed: r.changed, outside: r.outside.map((o) => o.key), notes: r.notes,
    settings: Object.fromEntries(r.changed.map((k) => [k, r.settings[k]])) };
  if (r.kind === "reading" && !r.outside.length) {
    const q2 = A.toQuery(r.settings, C);
    res.query = q2;
    res.back = A.changedKeys(A.fromQuery("?" + q2, C), C);
    const a = A.answer(SE, C, r.settings);
    const e = A.estSetting(r.settings, C);
    const est = SE.estimateReported(D, e);
    res.answer = a; res.direct = est.reported / D.base_reported;
    res.sure = A.howSure(SE, C, r.settings);
    res.ways = A.bothWays(SE, C, r.settings).map((w) => ({ key: w.key, value: w.value, other: w.other.map((o) => ({ value: o.value, end: !!o.end })) }));
  }
  return res;
});
const T = A.TEXT, words = [];
const walk = (o) => { for (const k in o) { const v = o[k]; if (typeof v === "string") words.push(v);
  else if (typeof v === "function") words.push(v("1", "2", "3", "4")); else if (v && typeof v === "object") walk(v); } };
walk(T);
out.words = words.concat(A.EXAMPLES);
console.log(JSON.stringify(out));
"""


def run(cases, accuracy=None):
    job = {"cases": cases, "accuracy": accuracy}
    proc = subprocess.run(["node", "-e", RUN, str(ASK), str(SLIDERS), str(PAGE), str(SITE)],
                          input=json.dumps(job), capture_output=True, text=True, check=True)
    return json.loads(proc.stdout)


@unittest.skipUnless(shutil.which("node"), "needs node")
class Readings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = run([q for q, _ in CASES])

    def test_there_are_at_least_60_requests(self):
        self.assertGreaterEqual(len(CASES), 60)

    def test_each_request_reads_as_expected(self):
        for (q, want), got in zip(CASES, self.out["cases"]):
            with self.subTest(q=q):
                if isinstance(want, tuple) and want[0] == "reply":
                    self.assertEqual(got["kind"], "reply", got)
                    self.assertEqual(got["reply"], want[1])
                elif isinstance(want, tuple) and want[0] == "outside":
                    self.assertEqual(got["kind"], "reading", got)
                    self.assertEqual(sorted(got["outside"]), sorted(want[1]))
                else:
                    self.assertEqual(got["kind"], "reading", got)
                    self.assertEqual(got["outside"], [])
                    self.assertEqual(sorted(got["changed"]), sorted(want), got)
                    for k, v in want.items():
                        if isinstance(v, str):
                            self.assertEqual(got["settings"][k], v)
                        else:
                            self.assertAlmostEqual(got["settings"][k], v, places=2, msg=k)

    def test_a_flipped_word_is_said_back(self):
        # "Isn't cheap" read as dear is never chosen quietly: the whole phrase is quoted.
        got = dict(zip([q for q, _ in CASES], self.out["cases"]))
        for q, said in {"What if solar and wind don't get cheaper": "don't get cheaper", "what if gas isn't cheap": "isn't cheap",
                        "what if nuclear isn't expensive": "isn't expensive"}.items():
            self.assertTrue(any(f"“{said}”" in (n.get("text") or "") for n in got[q]["notes"]), (q, got[q]["notes"]))

    def test_one_of_solar_wind_and_batteries_apart_is_said(self):
        got = dict(zip([q for q, _ in CASES], self.out["cases"]))
        said = lambda q: any("one can't be changed on its own" in (n.get("text") or "") for n in got[q]["notes"])  # noqa: E731
        for q in ("what if only batteries get cheaper and solar and wind stay the same", "solar gets cheaper but wind doesn't",
                  "wind gets dearer but not solar", "solar 10% cheaper while batteries stay the same", "solar gets cheaper and wind gets dearer"):
            self.assertTrue(said(q), (q, got[q]["notes"]))
        for q in ("cheap solar", "solar and wind get cheaper", "What if solar and wind don't get cheaper", "cheaper renewables"):
            self.assertFalse(said(q), (q, got[q]["notes"]))

    def test_a_real_builds_cost_adds_nothing_for_being_first(self):
        got = dict(zip([q for q, _ in CASES], self.out["cases"]))
        for q, why in {"what if nuclear cost what the UAE paid": "four plants, the first ones included", "nuclear at Hinkley's cost": "first builds",
                       "build nuclear at $25,000": "the first ones included"}.items():
            notes = " ".join(n.get("text") or "" for n in got[q]["notes"])
            self.assertIn(why, notes, q)
            self.assertEqual("first builds" in notes, "Hinkley" in q, q)  # the UAE's figure covers four plants, not a first build's

    def test_allowed_and_one_plant_are_said(self):
        got = dict(zip([q for q, _ in CASES], self.out["cases"]))
        said = lambda q, w: any(w in (n.get("text") or "") for n in got[q]["notes"])  # noqa: E731
        for q in ("What if we only build one large nuclear power station?", "Build one nuclear plant", "just one nuclear reactor", "build 5 nuclear reactors"):
            self.assertTrue(said(q, "three built together"), q)
            self.assertTrue(said(q, "one can't be chosen on its own"), q)
        for q in ("build nuclear", "build three nuclear plants", "build nuclear power stations"):
            self.assertFalse(said(q, "built together"), q)
        self.assertTrue(said("allow nuclear and gas at $15", "allowed but not required"))
        self.assertTrue(said("allow nuclear at $12,000 a kilowatt", "Allowing nuclear isn't building it"))
        self.assertFalse(said("lift the ban and build nuclear at $25,000", "isn't building it"))

    def test_the_allowed_reply_matches_the_run(self):
        # "Our model builds none": the run with nuclear allowed and none required built none, at the same cost.
        run = json.loads((ROOT / "data/results/trial-1/results.json").read_text())
        c = [x for a in run["assumptions"] for x in a["cases"] if a["test"] == "C01" and x["case"] == "allowed_no_foak"][0]
        self.assertTrue(c["gpu_checks"]["optimal"])
        self.assertEqual(c["gpu"]["capacity_gw"]["Nuclear"], 0.0)
        self.assertLess(abs(c["change_vs_base"]["average_cost_per_mwh"]), 0.005)
        proc = subprocess.run(["node", "-e", """const A = require(process.argv[1]);
            const C = A.context(require(process.argv[2]), require(process.argv[3]));
            console.log(JSON.stringify([A.TEXT.reply.allowed("$" + C.base.toFixed(1)), C.base]));""", str(ASK), str(PAGE), str(SITE)],
                              capture_output=True, text=True, check=True)
        reply, base = json.loads(proc.stdout)
        self.assertIn(f"stays at ${base:.1f}", reply)
        self.assertIn("Built", reply)

    def test_an_answer_goes_once_any_setting_changes(self):
        # However it changed (a slider, a real-world mark, "Back to CSIRO's settings"), the page's settings are in its
        # address: an answer for other settings is out of date, and one for the same settings isn't.
        proc = subprocess.run(["node", "-e", """const A = require(process.argv[1]);
            const C = A.context(require(process.argv[2]), require(process.argv[3]));
            const s = A.read("What if we don't build nuclear and gas costs $12 a GJ?", C).settings;
            console.log(JSON.stringify(["?gas=12.00", "?gas=12", "?gas=12.00&nuclear=low&nuclear_cost=25000", "", "?gas=12.00&rate=8.0"]
              .map((q) => A.outOfDate(s, q, C))));""", str(ASK), str(PAGE), str(SITE)], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(proc.stdout), [False, False, True, True, True])
        page = SLIDERS.read_text()
        update = page[page.index("    function update() {"):]
        update = update[:update.index("\n    }\n")]
        self.assertLess(update.index("toAddress();"), update.index('document.dispatchEvent(new Event("sl-settings"))'))
        reset = page[page.index("    function reset("):]
        self.assertIn("update();", reset[:reset.index("\n    }\n")])
        marks = page[page.index("function placeMarks("):]
        self.assertIn("const move = (input, value) => { input.value = value; update(); };", marks)   # what every mark's tap calls
        self.assertEqual(marks[:marks.index("\n    }\n")].count("move("), 2)
        self.assertIn('document.addEventListener("sl-settings", () => {', ASK.read_text())

    def test_the_small_reactor_reply_says_what_the_model_builds(self):
        self.assertTrue(any("two large ones and one 600 MW small reactor" in w for w in self.out["words"]))

    def test_the_address_carries_the_reading_and_nothing_else(self):
        # Only the sliders' own keys, each with a number or one of the sliders' fixed choices: no room for words.
        allowed = {"rate", "gas", "life", "carbon", "nuclear", "nuclear_cost", "tx", "renewables", "wind", "weather"}
        choices = {"cap25", "csiro", "by_record", "plus5", "plus10", "low", "high"}
        for (q, _), got in zip(CASES, self.out["cases"]):
            if "query" not in got:
                continue
            with self.subTest(q=q):
                for kv in filter(None, got["query"].split("&")):
                    k, v = kv.split("=")
                    self.assertIn(k, allowed)
                    self.assertTrue(re.fullmatch(r"-?\d+(\.\d+)?", v) or v in choices, kv)
                self.assertEqual(sorted(got["back"]), sorted(got["changed"]), "reading the address back gives the same settings")

    def test_answers_are_the_sliders_own_estimate(self):
        for (q, _), got in zip(CASES, self.out["cases"]):
            if "answer" not in got or not got["answer"]["ready"]:
                continue
            with self.subTest(q=q):
                self.assertAlmostEqual(got["answer"]["pct"], (got["direct"] - 1) * 100, places=9)

    def test_csiro_settings_give_csiro_answer(self):
        got = self.out["cases"][[q for q, _ in CASES].index("CSIRO's settings")]
        # The page calls anything within 5 cents "the same as CSIRO's", as the sliders do.
        self.assertLess(abs(got["answer"]["avg"] - json.loads(SITE.read_text())["base"]["average_cost"]), 0.05)

    def test_both_ways_mirror_or_the_slider_end(self):
        by_q = {q: got for (q, _), got in zip(CASES, self.out["cases"])}
        ways = {w["key"]: w for w in by_q["What if borrowing cost 5% and transmission lines cost twice as much?"]["ways"]}
        self.assertAlmostEqual(ways["rate"]["other"][0]["value"], 9)      # 2 points below CSIRO's 7%, so 2 above
        self.assertFalse(ways["rate"]["other"][0]["end"])
        self.assertAlmostEqual(ways["tx"]["other"][0]["value"], 0.75)     # the mirror, 0, is past the slider's end
        self.assertTrue(ways["tx"]["other"][0]["end"])
        gas = by_q["gas at $15 a gigajoule"]["ways"][0]["other"][0]
        csiro_gas = json.loads(PAGE.read_text())["gen"]["CCGTgas"]["fuel_price"] if "CCGTgas" in json.loads(PAGE.read_text())["gen"] else None
        if csiro_gas:
            self.assertAlmostEqual(gas["value"], round(2 * csiro_gas - 15, 2), places=2)
        nuc = {w["key"]: w for w in by_q["nuclear plants at $12,000 a kilowatt"]["ways"]}["nuclear"]
        self.assertEqual(len(nuc["other"]), 3)  # the mirror cost and the two other first-plant choices
        self.assertEqual([o["value"] for o in by_q["a carbon price of $100 a tonne"]["ways"][0]["other"]], [0])

    def test_how_sure_uses_the_page_figure_until_the_page_has_figures_by_kind(self):
        # Once the page carries figures by kind (accuracy_sets), each answer uses them: its own
        # combination's figure, or "less" sure where a combination or lever has no held-back run.
        by_kind = "accuracy_sets" in json.loads(PAGE.read_text())
        for got in self.out["cases"]:
            if "sure" in got:
                self.assertIn(got["sure"]["kind"], ("full", "kind", "step", "less", "unknown") if by_kind else ("overall", "unknown"))


@unittest.skipUnless(shutil.which("node"), "needs node")
class HowSure(unittest.TestCase):
    def test_figures_by_kind_and_less_sure_where_untested(self):
        acc = json.loads(ACCURACY.read_text())
        sets = {k: {"count": v["count"], "worst": v["worst"]} for k, v in acc["sets"].items()}
        levers = {k: {"count": v["count"], "worst": v["worst"]} for k, v in acc["levers"].items()}
        out = run(["a 5% discount rate", "transmission lines costing 1.8 times as much", "a carbon price of $100 a tonne"],
                  {"sets": sets, "levers": levers})
        rate, tx, carbon = (c["sure"] for c in out["cases"])
        pct = lambda w: max(0.1, -(-w * 1000 // 1) / 10)
        self.assertEqual(rate, {"kind": "full", "z": 0})  # solved in full, so not an estimate
        self.assertAlmostEqual(tx["z"], pct(max(sets["S0"]["worst"], levers["tx"]["worst"])))
        self.assertAlmostEqual(carbon["z"], pct(sets["S1"]["worst"]))
        levers["tx"]["count"] = 0
        out = run(["transmission lines costing 1.8 times as much"], {"sets": sets, "levers": levers})
        self.assertEqual(out["cases"][0]["sure"]["kind"], "less")

    def test_each_change_is_judged_by_its_own_figure(self):
        """A wide figure for the whole combination doesn't turn a clear change on its own into "no clear change"."""
        js = ("const A = require(process.argv[1]), SE = require(process.argv[2]), D = require(process.argv[3]), site = require(process.argv[4]);"
              "const C = A.context(D, site); const s = { ...C.csiro, carbon: 350, nuclear: 'csiro' };"
              "const w = A.bothWays(SE, C, s), nuc = w.find((x) => x.key === 'nuclear');"
              "console.log(JSON.stringify([[nuc.effect].concat(nuc.other.map((o) => o.effect)), w.map((x) => A.effectWords(x.effect)),"
              " A.effectWords({ ready: true, pct: 0.4, z: 0.9 }), A.effectWords({ ready: true, pct: 3, z: 0.9 })]));")
        out = json.loads(subprocess.run(["node", "-e", js, str(ASK), str(SLIDERS), str(PAGE), str(SITE)], capture_output=True, text=True, check=True).stdout)
        for a in out[0]:
            self.assertLess(a["z"], 1.0)  # nuclear alone keeps CSIRO's 30% rule, where the estimate is close
        self.assertFalse(any("no clear" in x for x in out[1]), out[1])
        self.assertEqual(out[2:], ["+0.4% (no clear change)", "+3.0%"])


@unittest.skipUnless(shutil.which("node"), "needs node")
class Wording(unittest.TestCase):
    SIDE = re.compile(r"\b(cheap|cheaper|cheapest|expensive|dear|dearer|realistic|unrealistic|better|best|worse|worst|should|must|"
                      r"obviously|clearly|wrong|proves?|truth|winners?|losers?|favou?rs?)\b", re.I)

    def test_no_words_that_take_a_side(self):
        out = run([])
        for w in out["words"]:
            with self.subTest(w=w):
                self.assertIsNone(self.SIDE.search(w), w)

    def test_plain_words(self):
        text = ASK.read_text()
        for word in ("pyomo", "linopy", "HiGHS", "GAMS", "run_id"):
            self.assertNotIn(word, text)


class Privacy(unittest.TestCase):
    def test_nothing_can_send_or_keep_the_words(self):
        text = ASK.read_text()
        for word in ("XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource", "localStorage", "sessionStorage", "document.cookie",
                     "indexedDB", "navigator.clipboard", "postMessage", "import("):
            self.assertNotIn(word, text, word)
        calls = re.findall(r"fetch\(([^)]*)\)", text)
        # The page's own data files, and the AI reader (worker/askread.js) when the fixed rules can't read the words:
        # a POST of the question alone, to this site, never into the address or kept.
        self.assertEqual(sorted(calls), ['"data/site.json"', '"data/sliders.json"', "AI_PATH, Object.assign(AI_POST(text"])
        # The page waits 8 seconds for the AI at most, then shows the rules' reading and says so.
        self.assertIn("const AI_WAIT_MS = 8000;", text)
        self.assertIn("stop.abort()", text)
        self.assertIn('const AI_PATH = "/api/ask";', text)
        self.assertIn('const AI_POST = (question) => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question }) });', text)

    def test_the_page_loads_the_box_and_the_estimator_is_shared(self):
        html = (ROOT / "site" / "sliders.html").read_text()
        self.assertIn('<script src="assets/ask.js" defer></script>', html)
        self.assertIn('<link rel="stylesheet" href="assets/ask.css">', html)
        self.assertLess(html.index("assets/sliders.js"), html.index("assets/ask.js"))
        self.assertIn("window.SliderEstimate = api", SLIDERS.read_text())


class MatchesTheSliders(unittest.TestCase):
    def test_ranges_and_words_match_the_sliders_page(self):
        html = (ROOT / "site" / "sliders.html").read_text()
        js = ASK.read_text()
        for sid, lo, hi, step in (("sl-rate", "3", "10", "0.5"), ("sl-gas", "9.34", "17.45", "0.01"), ("sl-tx", "0.75", "2", "0.05"),
                                  ("sl-ren", "-1", "1", "0.05")):
            self.assertIn(f'id="{sid}" min="{lo}" max="{hi}" step="{step}"', html, sid)
        self.assertIn("rate: [3, 10, 0.5], gas: [9.34, 17.45, 0.01]", js)
        self.assertIn("tx: [0.75, 2, 0.05], renewables: [-1, 1, 0.05]", js)
        for label in ("Cost of borrowing (discount rate)", "Gas price", "How long power plants are paid off over", "How emissions are limited",
                      "The first nuclear plants", "Nuclear build cost", "Cost of new transmission lines", "Solar, wind and battery build costs"):
            self.assertIn(label, html)
            self.assertIn(f'"{label}"', js)
        for words in ("Built, no extra cost for being first", "Built, at CSIRO's extra cost for being first", "Built, the first costing more"):
            self.assertIn(words, html)
            self.assertIn(words, js)
        sjs = SLIDERS.read_text()
        for words in ("25 years at most", "CSIRO's: 20 to 40 years", "Every life 5 years longer", "Every life 10 years longer"):
            self.assertIn(words, sjs)
            self.assertIn(words, js)


if __name__ == "__main__":
    unittest.main()
