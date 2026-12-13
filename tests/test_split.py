"""The split formulation (models/linopy/speed_variants.py) and its check (scripts/check_split.py) on a
small made-up LP: undoing the split gives the LP back entry for entry, the optimum is the same, and
the check notices a changed entry. Skipped while speed_variants.py or highspy is missing.

Run with: python3 -m unittest discover -s tests
"""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "models" / "pyomo"), str(ROOT / "models" / "linopy"), str(ROOT / "scripts")]

try:
    import highspy
    import speed_variants
    import check_split
except ImportError as e:  # pragma: no cover
    highspy = None
    WHY = str(e)


def small_lp(periods=12):
    """min sum_h p_h + 10*cap  s.t.  p_h <= cap (per period), sum_h p_h >= demand, p_h >= d_h.
    cap is a dense column (in every period row); the annual row is dense; c<label> and x<label> names."""
    nh = periods
    d = 1.0 + np.arange(nh) % 5
    cols = nh + 1  # x0..x{nh-1} = p_h, x{nh} = cap
    rows = []  # (lower, upper, {col: val})
    for h in range(nh):
        rows.append((-highspy.kHighsInf, 0.0, {h: 1.0, nh: -1.0}))
    rows.append((d.sum() + 3, highspy.kHighsInf, {h: 1.0 for h in range(nh)}))
    lp = highspy.HighsLp()
    lp.num_col_, lp.num_row_ = cols, len(rows)
    lp.col_cost_ = np.r_[np.ones(nh), 10.0]
    lp.col_lower_ = np.r_[d, 0.0]
    lp.col_upper_ = np.full(cols, highspy.kHighsInf)
    lp.row_lower_ = np.array([r[0] for r in rows])
    lp.row_upper_ = np.array([r[1] for r in rows])
    ent = sorted((c, i, v) for i, r in enumerate(rows) for c, v in r[2].items())
    C = np.array([e[0] for e in ent])
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp.a_matrix_.start_ = np.searchsorted(C, np.arange(cols + 1))
    lp.a_matrix_.index_ = np.array([e[1] for e in ent])
    lp.a_matrix_.value_ = np.array([e[2] for e in ent])
    lp.col_names_ = [f"x{i}" for i in range(cols)]
    lp.row_names_ = [f"c{i}" for i in range(len(rows))]
    vh = np.r_[np.arange(1, nh + 1), -1]  # p_h in period h; cap has none
    ch = np.r_[np.arange(1, nh + 1), -1]  # period rows; the annual row has none
    return lp, vh, ch


def solve(lp):
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.passModel(lp)
    h.run()
    return h.getInfo().objective_function_value, np.array(h.getSolution().col_value)


@unittest.skipIf(highspy is None, "speed_variants.py or highspy missing")
class Split(unittest.TestCase):
    def setUp(self):
        self.lp, self.vh, self.ch = small_lp()
        self.lp2, self.stats = speed_variants.split_dense(self.lp, self.vh, self.ch, block=4, threshold=5)

    def test_something_was_split(self):
        self.assertEqual(self.stats["dense_columns"], 1)
        self.assertEqual(self.stats["dense_rows"], 1)
        self.assertGreater(self.lp2.num_col_, self.lp.num_col_)

    def test_undo_gives_the_lp_back(self):
        got, bad = check_split.undo(self.lp2, self.lp.num_row_, self.lp.num_col_, self.ch)
        self.assertEqual(bad, [])
        r, c, v = check_split.coo(self.lp)
        o = np.lexsort((r, c))
        for k, ref in (("row", r[o]), ("col", c[o]), ("val", v[o])):
            np.testing.assert_array_equal(got[k], ref)

    def test_same_optimum(self):
        o1, x1 = solve(self.lp)
        o2, x2 = solve(self.lp2)
        self.assertAlmostEqual(o1, o2, places=7)
        np.testing.assert_allclose(x1, x2[: self.lp.num_col_], atol=1e-7)

    def test_check_notices_a_changed_entry(self):
        val = np.array(self.lp2.a_matrix_.value_)
        n = self.lp.num_row_
        idx = np.asarray(self.lp2.a_matrix_.index_)
        val[np.nonzero(idx < n)[0][0]] *= 1.5
        self.lp2.a_matrix_.value_ = val
        got, bad = check_split.undo(self.lp2, self.lp.num_row_, self.lp.num_col_, self.ch)
        r, c, v = check_split.coo(self.lp)
        o = np.lexsort((r, c))
        self.assertTrue(bad or not np.array_equal(got["val"], v[o]))


if __name__ == "__main__":
    unittest.main()
