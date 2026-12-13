import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import surrogate_loo as s  # noqa: E402


class FitPredict(unittest.TestCase):
    def test_methods_recover_a_line(self):
        x = np.array([3, 5, 10, 20, 50, 97], float)
        y = 2 * x + 7
        for m in s.METHODS:
            for xq in (1.0, 30.0, 99.0):
                self.assertAlmostEqual(s.fit_predict(m, x, y, xq), 2 * xq + 7, places=6, msg=m)


class LeaveOneOut(unittest.TestCase):
    def test_every_scenario_left_out_once(self):
        data = s.load(s.TARGETS)
        rows, per = s.loo(data, methods=("pchip",))
        tot = [r for r in rows if (r["table"], r["item"]) == ("annual_cost", "Total")]
        self.assertEqual(sorted(r["scenario"] for r in tot), sorted(s.SHARE))
        self.assertEqual({r["scenario"] for r in tot if r["end"]}, {"Fossil97", "Ren97"})
        self.assertLess(per, 0.01)

    def test_saved_summary_is_current(self):
        rec = s.main(["--targets", str(s.TARGETS)])
        import json
        saved = json.loads((ROOT / "data/surrogate/loo-1.json").read_text())
        self.assertEqual(saved["summary"], json.loads(json.dumps(rec["summary"])))


if __name__ == "__main__":
    unittest.main()
