"""Checks on run_sem.py's judgement of an LP-file answer: the hourly balance check (1 MW) from a
linopy model's rows, and HiPO's last gap for a time-limited answer (Isaac, 14 December 2026)."""
import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
spec = importlib.util.spec_from_file_location("run_sem", ROOT / "models" / "pyomo" / "run_sem.py")
rs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rs)

LOG = """ iter       primal obj         dual obj       pinf       dinf       gap    time
  597   3.06696902e+07   3.06696878e+07   5.32e-16   8.92e-07  7.86e-08  3016.3   0.00
  598   3.06696902e+07   3.06696878e+07   4.86e-16   8.92e-07  7.85e-08  3021.0   0.00
"""


class Judge(unittest.TestCase):
    def setUp(self):
        try:
            import linopy
            import pandas as pd
        except ImportError:
            self.skipTest("linopy not installed")
        m = linopy.Model()
        r = pd.Index(["A", "B"], name="Region")
        h = pd.Index([1, 2, 3], name="h")
        x = m.add_variables(lower=0, coords=[r, h], name="gen")
        y = m.add_variables(lower=0, coords=[r, h], name="imp")
        m.add_constraints(x + y == pd.DataFrame([[5, 6, 7], [1, 2, 3]], index=r, columns=h),
                          name="ConElecDemandSupplyBalance")
        self.rows = rs._balance_rows(m)
        self.names = [f"x{i}" for i in range(12)]

    def test_balance_check_finds_the_worst_row(self):
        vals = [5, 4.5, 7, 1, 2, 3] + [0] * 6
        res = rs._balance_check(self.rows, self.names, vals)
        self.assertAlmostEqual(res["worst_mw"], 1.5)
        self.assertEqual(res["at"], "ConElecDemandSupplyBalance(A,2)")
        self.assertFalse(res["within_1mw"])

    def test_replaced_balance_rows_are_checked(self):
        """unserved_energy and copperplate_within_states rename the balance rows; the check finds them."""
        import linopy
        import pandas as pd
        for name in ("ConElecDemandSupplyBalanceUSE", "ConElecDemandSupplyBalanceState"):
            m = linopy.Model()
            r = pd.Index(["A", "B"], name="Region")
            h = pd.Index([1, 2, 3], name="h")
            x = m.add_variables(lower=0, coords=[r, h], name="gen")
            u = m.add_variables(lower=0, coords=[r, h], name="use")
            m.add_constraints(-x - u <= -pd.DataFrame([[5, 6, 7], [1, 2, 3]], index=r, columns=h), name=name)
            rows = rs._balance_rows(m)
            self.assertIsNotNone(rows, name)
            res = rs._balance_check(rows, self.names, [5, 6, 4, 1, 2, 3] + [0, 0, 1, 0, 0, 0])
            self.assertAlmostEqual(res["worst_mw"], 2.0)  # (A,3): 4 + 1 supplied against 7
            self.assertEqual(res["at"], f"{name}(A,3)")

    def test_time_limited_answer_accepted(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            Path(d, "highs.log").write_text(LOG)
            args = SimpleNamespace(accept_time_limit_gap=1e-4)
            rec = {"result": {}}
            ok = rs._judge_lp_answer(args, rec, Path(d), "Time limit reached", self.names,
                                     [5, 6, 7, 1, 2, 3.5] + [0] * 6, self.rows)
            self.assertTrue(ok)
            self.assertTrue(rec["result"]["time_limited_accepted"])
            self.assertLess(rec["result"]["gap_at_time_limit"], 1e-6)
            # Off by more than 1 MW: refused even with a small gap.
            rec = {"result": {}}
            self.assertFalse(rs._judge_lp_answer(args, rec, Path(d), "Time limit reached", self.names,
                                                 [5, 6, 7, 1, 2, 5] + [0] * 6, self.rows))
            # Without the option a time-limited answer never counts.
            self.assertFalse(rs._judge_lp_answer(SimpleNamespace(accept_time_limit_gap=None), {"result": {}},
                                                 Path(d), "Time limit reached", self.names, [5, 6, 7, 1, 2, 3] + [0] * 6, self.rows))


if __name__ == "__main__":
    unittest.main()
