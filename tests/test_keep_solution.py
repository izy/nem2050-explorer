"""run_sem.py --keep-solution, for the GAMS check (gams-loadpoint): the solution file under GAMS's
names, and a case's inputs as GAMS reads them."""
import gzip
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
spec = importlib.util.spec_from_file_location("run_sem", ROOT / "models" / "pyomo" / "run_sem.py")
rs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rs)

RAW = ROOT / "tests" / "fixtures" / "tiny-highs-raw.sol"  # written by highspy's writeSolution(path, 0)


class KeepSolution(unittest.TestCase):
    def test_columns_and_balance_rows_take_gams_names(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d, "solution-gams.sol.gz")
            n = rs.write_gams_solution(RAW, out, {"x0": "ElecConvCap(USCBlack,NQ)"}, {"c0": "ConElecDemandSupplyBalance(NQ,1)"})
            text = gzip.open(out, "rt").read()
        self.assertEqual((n["columns"], n["columns_renamed"], n["rows"], n["rows_renamed"]), (2, 1, 1, 1))
        primal, dual, basis = text.split("# Dual solution values")[0], text.split("# Dual solution values")[1].split("# Basis")[0], text.split("# Basis")[1]
        self.assertIn("ElecConvCap(USCBlack,NQ) 3\n", primal)
        self.assertIn("x1 0\n", primal)  # a column with no mapping keeps its LP name
        self.assertIn("ConElecDemandSupplyBalance(NQ,1) 3\n", primal)
        self.assertIn("ElecConvCap(USCBlack,NQ) 0\n", dual)
        self.assertIn("ConElecDemandSupplyBalance(NQ,1) 1\n", dual)  # the row dual GAMS's reporting reads
        self.assertIn("x0 1\n", basis)  # the basis section is copied as it is
        self.assertTrue(text.startswith("Model status\nOptimal\n"))
        self.assertIn("Objective 3\n", text)

    def test_case_inputs_as_gams_reads_them(self):
        pd_ = {"FuelPrice": {"CCGT": 17.4, "OCGT": 17.4, "USCBlack": 4.4},
               "ElecConvCapCostConversion": {"CCGT": 0.081, "WindOn": 0.074},
               "ElecStoCapCostConversion": {"BattStor02": 0.11},
               "RegGenCostFactor": {("NQ", "WindOn"): 1.1, ("SQ", "WindOn"): 1.0}}
        sv = {"DiscountRate": 0.05, "TxCapCostConversion": 0.061}
        case = {"label": "5% and dear gas", "changes": [
            {"param": "FuelPrice", "index": {"keys": ["CCGT", "OCGT"]}, "value": 17.4},
            {"scalar": "DiscountRate", "value": 0.05}]}
        out = rs.case_inputs_for_gams(case, pd_, sv)
        self.assertEqual(out["unsupported"], [])
        self.assertEqual(out["params"]["FuelPrice"], {'["CCGT"]': 17.4, '["OCGT"]': 17.4})  # only the keys changed
        self.assertEqual(set(out["params"]["ElecConvCapCostConversion"]), {'["CCGT"]', '["WindOn"]'})  # all, re-worked
        self.assertEqual(out["scalars"], {"DiscountRate": 0.05, "TxCapCostConversion": 0.061})
        # without a discount rate, life or build-time change the annuity factors are left to GAMS's data
        out2 = rs.case_inputs_for_gams({"changes": [{"param": "RegGenCostFactor", "index": {"first": "NQ"}, "scale": 1.1}]}, pd_, sv)
        self.assertEqual(out2["params"], {"RegGenCostFactor": {'["NQ", "WindOn"]': 1.1}})
        self.assertEqual(out2["scalars"], {})
        # what the GAMS check can't apply is named
        out3 = rs.case_inputs_for_gams({"changes": [], "model": {"carbon_price": 100.0}, "weather_year": "2015"}, pd_, sv)
        self.assertEqual(out3["unsupported"], ["model", "weather_year"])


if __name__ == "__main__":
    unittest.main()
