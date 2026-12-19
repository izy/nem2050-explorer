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
