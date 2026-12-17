"""Checks on run_sem.py's judgement of an LP-file answer: the hourly balance check (1 MW) from a
linopy model's rows, and HiPO's last gap for a time-limited answer."""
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


# The end of a real HiGHS log (C05 r5_gas_high, 17 Dec 2026): HiPO stopped with every check passed
# (98.9 against the allowance of 100), and HiGHS's final check after postsolve found 100.3.
FINAL_CHECK_LOG = """  192   2.81064162e+07   2.81057563e+07   2.24e-12   6.88e-08  2.35e-05  1205.3   0.06   0.19   0.01   0.25     1     5     F  1.0e-12  1.0e-10  1.7e-09  2.1e+14  2.4e-02  1.6e+04    0   27   9.2e-04
  193   2.81063728e+07   2.81057644e+07   2.04e-12   6.53e-08  2.16e-05  1211.0   0.09   0.05   0.01   0.50     1     8     F  1.0e-12  1.0e-10  1.6e-09  2.3e+14  2.5e-02  1.6e+04    0   27   6.0e-04
  194   2.81063539e+07   2.81057861e+07   1.96e-12   5.77e-08  2.02e-05  1216.0   0.04   0.13   0.01   0.50     1     6     F  1.0e-12  1.0e-10  1.5e-09  2.3e+14  2.5e-02  1.5e+04    0   27   2.9e-03
getKktFailures: objective gap        9.89e-06
WARNING: Solution optimality conditions: Before postsolve
Using active cost norm =      489; active bound norm = 1.18e+04
num/max    125 /  3.7e-05 (relative      0 / 3.14e-09) primal infeasibilities     (tolerance = 1e-07)
num/max     94 / 0.000126 (relative      6 / 2.58e-07)   dual infeasibilities     (tolerance = 1e-07)
num/max 2177011 /  0.00951 (relative     62 / 8.07e-07) primal residual errors     (tolerance = 1e-07)
num/max    230 / 0.000219 (relative      8 / 4.48e-07)   dual residual errors     (tolerance = 1e-07)
                                         1 / 9.89e-06  P-D objective error        (tolerance = 1e-07)
WARNING: LP solver claims optimality, but with
WARNING:    num/max      6 / 2.58e-07 relative   dual infeasibilities (tolerance = 1e-07)
WARNING:    num/max     62 / 8.07e-07 relative primal residual errors (tolerance = 1e-07)
WARNING:    num/max      8 / 4.48e-07 relative   dual residual errors (tolerance = 1e-07)
WARNING:                     9.89e-06 relative P-D objective error    (tolerance = 1e-07)
Model status is "Optimal" since relative violation of tolerances is no more than     98.9
Performed postsolve
getKktFailures:: cost norm =      489; bound norm = 1.18e+04
getKktFailures:                      LP  (abs / rel)         Col (abs / rel)         Row (abs / rel)
getKktFailures: primal infeasibility  0.00797 / 6.77e-07      3.7e-05 / 3.14e-09      0.00797 / 6.77e-07
getKktFailures:   dual infeasibility    1e-07 / 2.04e-10        1e-07 / 2.04e-10            0 /        0
getKktFailures: primal residual             0 /        0
getKktFailures:   dual residual      0.000219 / 4.48e-07
getKktFailures: objective gap           1e-05
WARNING: Solution optimality conditions
Using active cost norm =      489; active bound norm = 1.18e+04
num/max   5724 /  0.00797 (relative      2 / 6.77e-07) primal infeasibilities     (tolerance = 1e-07)
num/max      0 /    1e-07 (relative      0 / 2.04e-10)   dual infeasibilities     (tolerance = 1e-07)
num/max      0 /        0 (relative      0 /        0) primal residual errors     (tolerance = 1e-07)
num/max    230 / 0.000219 (relative      8 / 4.48e-07)   dual residual errors     (tolerance = 1e-07)
                                         1 /    1e-05  P-D objective error        (tolerance = 1e-07)
WARNING: LP solver claims optimality, but with
WARNING:    num/max      2 / 6.77e-07 relative primal infeasibilities (tolerance = 1e-07)
WARNING:    num/max      8 / 4.48e-07 relative   dual residual errors (tolerance = 1e-07)
WARNING:                        1e-05 relative P-D objective error    (tolerance = 1e-07)
WARNING: Model status changed from "Optimal" to "Unknown" since relative violation of tolerances is      100
         Using active cost norm =      489; active bound norm = 1.18e+04
Postsolve  : 
Time           :  1217.22
Time Pre       :     5.46
Time PreLP     :  1211.13
For LP            Ren70    : Presolve     5.46 (  0%)    : Solve presolved LP  1211.13 ( 99%)    : Postsolve     0.17 (  0%)
Model name          : Ren70
Model status        : Unknown
IPM       iterations: 194
Objective value     :  2.8106353861e+07
P-D objective error :  1.0029523085e-05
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

    def _final(self, log, values=None, gap_option=1e-4):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            Path(d, "highs.log").write_text(log)
            rec = {"result": {}}
            ok = rs._judge_lp_answer(SimpleNamespace(accept_time_limit_gap=gap_option), rec, Path(d), "Unknown", self.names,
                                     values or [5, 6, 7, 1, 2, 3] + [0] * 6, self.rows)
            return ok, rec["result"]

    def test_final_check_just_over_is_accepted_with_both_numbers(self):
        ok, res = self._final(FINAL_CHECK_LOG)
        self.assertTrue(ok)
        self.assertTrue(res["final_check_accepted"])
        fc = res["final_check"]
        self.assertAlmostEqual(fc["violation"], 100.295, places=2)
        self.assertEqual(fc["allowance"], 100.0)
        self.assertAlmostEqual(fc["before_postsolve"], 98.9)
        self.assertAlmostEqual(fc["pd_objective_error"], 1.0029523085e-05)
        self.assertAlmostEqual(fc["pd_limit"], 1e-05)
        self.assertLess(fc["hipo_gap"], 1e-4)
        self.assertTrue(res["accepted_as"].startswith("accepted: final check just over"))
        self.assertIn("100.3", res["accepted_as"]) ; self.assertIn("allowance of 100", res["accepted_as"])

    def test_other_unknowns_stay_out(self):
        # over twice the allowance
        far = FINAL_CHECK_LOG.replace("1.0029523085e-05", "2.5e-05").replace("tolerances is      100", "tolerances is      250")
        ok, res = self._final(far)
        self.assertFalse(ok)
        self.assertFalse(res["final_check_accepted"])
        # HiPO's last gap over the 1e-4 standard
        wide = FINAL_CHECK_LOG.replace("2.81063539e+07   2.81057861e+07", "2.81063539e+07   2.80963539e+07")
        self.assertFalse(self._final(wide)[0])
        # a check before postsolve that had failed too
        before = FINAL_CHECK_LOG.replace("no more than     98.9", "no more than    140.0")
        self.assertFalse(self._final(before)[0])
        # Unknown for any other reason: no downgrade line
        plain = FINAL_CHECK_LOG.replace('WARNING: Model status changed from "Optimal" to "Unknown"', "WARNING: something else")
        ok, res = self._final(plain)
        self.assertFalse(ok)
        self.assertIsNone(res["final_check"])
        # an hourly balance off by more than 1 MW
        self.assertFalse(self._final(FINAL_CHECK_LOG, values=[5, 6, 7, 1, 2, 5] + [0] * 6)[0])
        # without the acceptance standard, never
        self.assertFalse(self._final(FINAL_CHECK_LOG, gap_option=None)[0])


if __name__ == "__main__":
    unittest.main()
