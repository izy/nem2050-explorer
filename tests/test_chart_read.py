"""Make a chart's fixed wording rules (nemdata/public/assets/chart-read.js): the 50 test questions in
tests/chart_questions.json, read in Node. Step 1 is done when at least 80% are read right by the rules alone."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = """
const R = require(process.argv[1]);
const q = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));
const out = q.questions.map(([text, want]) => {
  const r = R.read(text, q.today), got = r.choices, wrong = [];
  if (want.refuse) return [text, (r.outside || r.cant || !got.measure) ? [] : [`drew ${got.measure} instead of refusing`]];
  if (r.outside || r.cant) return [text, ['refused']];
  for (const [k, v] of Object.entries(want)) {
    const g = k === 'period' ? (got.period ? [got.period.from, got.period.to] : null) : got[k];
    const norm = (x) => JSON.stringify(Array.isArray(x) ? [...x].sort() : x);
    if (norm(g) !== norm(v)) wrong.push(`${k}: got ${JSON.stringify(g)}, want ${JSON.stringify(v)}`);
  }
  return [text, wrong];
});
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "needs Node")
class ChartRead(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "-e", HARNESS, str(ROOT / "nemdata/public/assets/chart-read.js"), str(ROOT / "tests/chart_questions.json")],
                             capture_output=True, text=True, check=True)
        cls.results = json.loads(run.stdout)

    def test_fifty_questions(self):
        self.assertEqual(len(self.results), 50)

    def test_at_least_80_percent_read_right_by_the_rules(self):
        wrong = [(q, w) for q, w in self.results if w]
        right = len(self.results) - len(wrong)
        self.assertGreaterEqual(right / len(self.results), 0.8, "\n".join(f"{q}: {'; '.join(w)}" for q, w in wrong))

    def test_unseen_questions_kept_apart_all_read_right_or_refused(self):
        run = subprocess.run(["node", "-e", HARNESS, str(ROOT / "nemdata/public/assets/chart-read.js"), str(ROOT / "tests/chart_questions_unseen.json")],
                             capture_output=True, text=True, check=True)
        wrong = [(q, w) for q, w in json.loads(run.stdout) if w]
        self.assertEqual(wrong, [])

    def test_one_big_spike_is_the_highest_price(self):
        """One spike asked for by its size draws the highest 5-minute price, as "highest price ever in SA" does; spikes in general
        still draw how often prices passed $300."""
        highest = ["biggest price spike ever", "highest price ever in SA", "what was the biggest spike in the price", "worst price spike in Queensland",
                   "largest ever price spike", "record price spike in victoria last year", "highest spike in NSW", "tallest price spike", "how high did prices spike in 2022"]
        often = ["price spikes in SA", "how often did prices spike in SA in 2024", "which month had the most price spikes", "worst year for price spikes",
                 "largest number of price spikes", "record number of price spikes in SA"]
        run = subprocess.run(["node", "-e", "const R=require(process.argv[1]);console.log(JSON.stringify(JSON.parse(process.argv[2]).map((q)=>R.read(q,'2026-12-22').choices.measure)))",
                              str(ROOT / "nemdata/public/assets/chart-read.js"), json.dumps(highest + often)], capture_output=True, text=True, check=True)
        got = dict(zip(highest + often, json.loads(run.stdout)))
        self.assertEqual(got, {**{q: "price_high" for q in highest}, **{q: "high_share" for q in often}})

    def test_unused_words_are_listed(self):
        run = subprocess.run(["node", "-e", "const R=require(process.argv[1]);console.log(JSON.stringify(R.read('wind in south australia for my cats','2026-12-19').unused))",
                              str(ROOT / "nemdata/public/assets/chart-read.js")], capture_output=True, text=True, check=True)
        self.assertIn("cats", json.loads(run.stdout))

    def test_conditions_are_said_to_be_left_out(self):
        run = subprocess.run(["node", "-e", "const R=require(process.argv[1]);console.log(JSON.stringify(R.read('prices when the wind was low','2026-12-19').missed))",
                              str(ROOT / "nemdata/public/assets/chart-read.js")], capture_output=True, text=True, check=True)
        self.assertTrue(json.loads(run.stdout))


if __name__ == "__main__":
    unittest.main()


AI_HARNESS = """
const R = require(process.argv[1]);
const fs = require('fs');
const rec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')).replies;
const norm = (x) => JSON.stringify(Array.isArray(x) ? [...x].sort() : x);
const sets = {};
for (const f of process.argv.slice(3)) {
  const q = JSON.parse(fs.readFileSync(f, 'utf8'));
  let right = 0, asked = 0, missing = [];
  for (const [text, want] of q.questions) {
    const r = R.read(text, q.today);
    let c = r.choices;
    if (R.needsAI(r, text)) {
      asked++;
      if (!(text in rec)) { missing.push(text); continue; }
      c = R.combine(r.choices, rec[text], text);
    }
    const refused = !!(r.outside || r.cant) || !c.measure;
    let ok;
    if (want.refuse) ok = refused;
    else ok = !refused && Object.entries(want).every(([k, v]) => norm(k === 'period' ? (c.period ? [c.period.from, c.period.to] : null) : c[k]) === norm(v));
    if (ok) right++;
  }
  sets[f.split('/').pop()] = { right, of: q.questions.length, asked, missing };
}
const t = (text) => R.read(text, '2026-12-19');
const out = { sets,
  needs: Object.fromEntries(['how many cats live in sydney', 'what happened on 13 Feb 2017 in NSW', 'price in sa last week',
    'wind in Tasmania', 'how much juice did the windmills squeeze out in SA last spring', 'electricity in perth last year']
    .map((q) => [q, R.needsAI(t(q), q)])),
  combine: {
    standsForDates: R.combine({ measure: 'price', regions: ['sa'], period: { from: '2025-01-01', to: '2025-01-31' } },
      { measure: 'price', regions: ['vic'], period: { from: '2024-01-01', to: '2024-12-31' }, time: 'evening', group: 'month', type: 'bars' }, 'price in sa jan 2025'),
    fills: R.combine({ regions: ['qld'] }, { measure: 'demand_max', fuels: ['coal'] }, 'peak in qld'),
    narrower: R.combine({ measure: 'price', regions: ['sa'] }, { measure: 'price_high' }, 'the highest price in sa'),
    notNarrower: R.combine({ measure: 'price', regions: ['qld'] }, { measure: 'price_high' }, 'why were prices so high in qld'),
    notOnTheList: R.combine({ measure: 'price' }, { measure: 'demand_max' }, 'peak price'),
  } };
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "needs Node")
class ChartReadWithTheAI(unittest.TestCase):
    """Step 2: when the page asks the AI, and how it combines the AI's reading with the rules', replayed on the live
    AI's recorded readings (tests/chart_ai_replies.json) for the three question sets."""

    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "-e", AI_HARNESS, str(ROOT / "nemdata/public/assets/chart-read.js"), str(ROOT / "tests/chart_ai_replies.json"),
                              *(str(ROOT / "tests" / f) for f in ("chart_questions.json", "chart_questions_unseen.json", "chart_questions_hard.json"))],
                             capture_output=True, text=True, check=True)
        cls.r = json.loads(run.stdout)

    def test_the_question_sets_with_the_recorded_readings(self):
        sets = self.r["sets"]
        for name, s in sets.items():
            self.assertEqual(s["missing"], [], f"{name}: a question the page would send has no recorded reading; rerun the trial")
        self.assertEqual((sets["chart_questions.json"]["right"], sets["chart_questions.json"]["of"]), (50, 50))
        self.assertEqual((sets["chart_questions_unseen.json"]["right"], sets["chart_questions_unseen.json"]["of"]), (30, 30))
        self.assertGreaterEqual(sets["chart_questions_hard.json"]["right"], 23, "the hard set: 3 of 30 by the rules alone")

    def test_when_the_ai_is_asked(self):
        self.assertEqual(self.r["needs"], {
            "how many cats live in sydney": False, "what happened on 13 Feb 2017 in NSW": False, "price in sa last week": False,
            "wind in Tasmania": False, "how much juice did the windmills squeeze out in SA last spring": True, "electricity in perth last year": False})

    def test_the_rules_reading_stands_and_the_ai_only_fills_or_narrows(self):
        c = self.r["combine"]
        self.assertEqual(c["standsForDates"], {"measure": "price", "regions": ["sa"], "period": {"from": "2025-01-01", "to": "2025-01-31"}},
                         "dates and places the rules read stand; time, grouping and chart type never come from the AI")
        self.assertEqual(c["fills"], {"regions": ["qld"], "measure": "demand_max", "fuels": ["coal"]})
        self.assertEqual(c["narrower"]["measure"], "price_high")
        self.assertEqual(c["notNarrower"]["measure"], "price", "the question's own words must point to the narrower measure")
        self.assertEqual(c["notOnTheList"]["measure"], "price")


FRESH_HARNESS = """
const R = require(process.argv[1]);
const out = {};
for (const [q, today] of JSON.parse(process.argv[2])) {
  const r = R.read(q, today);
  out[q + ' @' + today] = { choices: r.choices, unused: r.unused, near: r.near, times: r.times, ai: R.needsAI(r, q) };
}
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "needs Node")
class ChartReadFreshCheck(unittest.TestCase):
    """The questions an independent fresh check found read wrongly: times of day compared, "this week", records,
    a price threshold the page doesn't have, and when something started."""

    QUESTIONS = [
        ("morning vs evening prices in nsw last month", "2026-12-20"),
        ("electricity prices this week", "2026-12-20"), ("prices so far this week in sa", "2026-12-20"),
        ("electricity prices this week", "2026-12-21"),
        ("electricity prices today", "2026-12-20"), ("electricity prices yesterday", "2026-12-20"),
        ("demand record in queensland", "2026-12-20"), ("record demand in sa", "2026-12-20"),
        ("highest ever price in vic", "2026-12-20"), ("record low prices in sa", "2026-12-20"),
        ("price spikes above $1000", "2026-12-20"), ("prices over $5,000 in sa in 2025", "2026-12-20"),
        ("prices above $300 in sa", "2026-12-20"),
        ("when did batteries start", "2026-12-20"),
        ("average price in Queensland financial year 2023-24", "2026-12-20"),
    ]

    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "-e", FRESH_HARNESS, str(ROOT / "nemdata/public/assets/chart-read.js"), json.dumps(cls.QUESTIONS)],
                             capture_output=True, text=True, check=True)
        cls.r = json.loads(run.stdout)

    def get(self, q, today="2026-12-20"):
        return self.r[f"{q} @{today}"]

    def test_times_of_day_compared_are_both_drawn(self):
        g = self.get("morning vs evening prices in nsw last month")
        self.assertEqual(g["times"], ["morning", "evening"])
        self.assertNotIn("time", g["choices"], "neither time alone")
        self.assertEqual(g["choices"]["group"], "hour")
        self.assertEqual(g["choices"]["period"], {"from": "2026-11-01", "to": "2026-11-30"})

    def test_this_week_today_and_yesterday(self):
        self.assertEqual(self.get("electricity prices this week")["choices"]["period"], {"from": "2026-12-14", "to": "2026-12-19"},
                         "from Monday to yesterday, as this month runs to yesterday")
        self.assertEqual(self.get("prices so far this week in sa")["choices"]["period"], {"from": "2026-12-14", "to": "2026-12-19"})
        self.assertEqual(self.get("electricity prices this week", "2026-12-21")["choices"]["period"], {"from": "2026-12-21", "to": "2026-12-21"},
                         "on a Monday, this week is today")
        self.assertEqual(self.get("electricity prices today")["choices"]["period"], {"from": "2026-12-20", "to": "2026-12-20"})
        self.assertEqual(self.get("electricity prices yesterday")["choices"]["period"], {"from": "2026-12-19", "to": "2026-12-19"})
        for q in ("electricity prices this week", "prices so far this week in sa"):
            self.assertEqual((self.get(q)["unused"], self.get(q)["ai"]), ([], False), q)

    def test_a_record_means_the_whole_history(self):
        whole = {"from": "2009-07-01", "to": "2026-12-19"}
        for q, measure in (("demand record in queensland", "demand_max"), ("record demand in sa", "demand_max"),
                           ("highest ever price in vic", "price_high"), ("record low prices in sa", "price_low")):
            g = self.get(q)
            self.assertEqual((g["choices"]["measure"], g["choices"]["period"], g["unused"]), (measure, whole, []), q)

    def test_a_threshold_the_page_doesnt_have(self):
        g = self.get("price spikes above $1000")
        self.assertEqual((g["choices"]["measure"], g["near"], g["unused"], g["ai"]), ("high_share", {"asked": "above $1,000", "shown": "above $300"}, [], False))
        self.assertEqual(self.get("prices over $5,000 in sa in 2025")["near"], {"asked": "above $5,000", "shown": "above $300"})
        self.assertIsNone(self.get("prices above $300 in sa")["near"])

    def test_when_something_started(self):
        g = self.get("when did batteries start")
        self.assertEqual((g["choices"]["fuels"], g["choices"]["period"]["from"], g["unused"]), (["battery"], "2009-07-01", []))

    def test_overlapping_period_words_arent_left_over(self):
        self.assertEqual(self.get("average price in Queensland financial year 2023-24")["unused"], [])
