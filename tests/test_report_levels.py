"""The levels the cost report reads: every variable whose value it prices must be kept, or the
report's total falls short of the solve's own objective (C07's bought inertia did, to 19 Dec)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
sys.path.insert(0, str(ROOT / "models" / "linopy"))


class Levels(unittest.TestCase):
    def test_bought_inertia_is_read(self):
        import run_sem
        self.assertIn("InertiaBuyCost", run_sem.WANTED_FAMILIES)
        lv = run_sem._levels(["InertiaBuyCost(NSW)", "InertiaBought(NSW)", "ElecConvCap(WindOn,NQ)"], [5.0, 1.0, 2.0])
        self.assertEqual(lv, {"InertiaBuyCost(NSW)": 5.0, "ElecConvCap(WindOn,NQ)": 2.0})

    def test_report_adds_it_to_remediation(self):
        import report
        x = report.collect({"InertiaBuyCost(NSW)": 5.0, "InertiaBuyCost(VIC)": 2.5})
        self.assertEqual(sum(x.get("InertiaBuyCost", {}).values()), 7.5)

    def test_linopy_names_follow(self):
        import linopy
        import numpy as np
        import xarray as xr
        import sem_linopy
        import run_sem
        import pandas as pd
        m = linopy.Model()
        r5 = pd.Index(["NSW", "VIC"], name="Region5")
        m.add_variables(lower=0, coords=[r5], name="InertiaBuyCost")
        m.add_variables(lower=0, coords=[r5], name="InertiaBought")
        got = dict(sem_linopy.label_names(m, "var", run_sem.WANTED_FAMILIES))
        self.assertEqual(sorted(got.values()), ["InertiaBuyCost(NSW)", "InertiaBuyCost(VIC)"])


if __name__ == "__main__":
    unittest.main()
