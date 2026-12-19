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
