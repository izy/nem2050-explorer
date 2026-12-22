"""run_sem.py builds the case in a process that ends before the solve, so its memory is free while the solver runs: what
the solve needs comes back at once, what the report needs once the solver has ended, and a failed build stops the run."""
import importlib.util
import json
import os
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
spec = importlib.util.spec_from_file_location("run_sem", ROOT / "models" / "pyomo" / "run_sem.py")
run_sem = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_sem)


class Apart(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.was = run_sem._read_inputs, run_sem._build_linopy
        self.args = types.SimpleNamespace(scenario="Ren70", case_def=None, keep_solution=True)
        self.record = {"stages": {}, "versions": {"pyomo": "x"}, "_t0": time.time()}

    def tearDown(self):
        run_sem._read_inputs, run_sem._build_linopy = self.was

    def read(self, args, record):
        args.case_def = {"label": "a case", "log": []}
        record["test"] = args.case_def
        record["stages"]["read_inputs"] = {"seconds": 1.0, "pid": os.getpid()}
        return {"DiscountRate": 0.07}, {("a", 1): 2.5}

    def build(self, args, record, tmp, sv, param_data):
        args.case_def["log"].append("set while the data were built")
        args._gams_names = {"cols": {"x1": "ElecConvCap(WindOn,NQ)"}, "rows": {}}
        path = tmp / "Ren70.mps"
        path.write_text("model")
        return path, {"pd": 3}, {"x1": "ElecConvCap(WindOn,NQ)"}, {"rows": [1, 2]}

    def test_the_build_runs_apart_and_everything_comes_back(self):
        run_sem._read_inputs, run_sem._build_linopy = self.read, self.build
        t0 = self.record["_t0"]
        path = run_sem._build_apart(self.args, self.record, self.tmp)
        self.assertEqual(path.read_text(), "model")
        self.assertNotEqual(self.record["stages"]["read_inputs"]["pid"], os.getpid())  # another process did the work
        self.assertEqual(self.record["_t0"], t0)
        self.assertIsNone(self.args.case_def)  # nothing heavy here while the solver runs
        b = run_sem._load_build(self.args, self.record, self.tmp)
        self.assertEqual((b["sv"], b["param_data"], b["pd_"], b["rename"], b["balance_rows"]),
                         ({"DiscountRate": 0.07}, {("a", 1): 2.5}, {"pd": 3}, {"x1": "ElecConvCap(WindOn,NQ)"}, {"rows": [1, 2]}))
        self.assertEqual(self.args._gams_names["cols"], {"x1": "ElecConvCap(WindOn,NQ)"})
        self.assertEqual(self.record["test"]["log"], ["set while the data were built"])
        self.assertEqual(self.args.case_def, self.record["test"])
        json.dumps(self.record)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["Ren70.mps"])  # the hand-over files are gone

    def test_a_failed_build_stops_the_run(self):
        def broken(*_):
            raise SystemExit("no such case")
        run_sem._read_inputs = broken
        with self.assertRaises(SystemExit):
            run_sem._build_apart(self.args, self.record, self.tmp)


if __name__ == "__main__":
    unittest.main()
