"""Checks on the sweep files (data/sweeps/*.json, scripts/sweep.py): each lists every run-ready
both-ways test case exactly once, and nothing else.

Run with: python3 -m unittest discover -s tests
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "models" / "pyomo"), str(ROOT / "scripts")]
import overrides as ov  # noqa: E402
import sweep  # noqa: E402

SWEEPS = sorted((ROOT / "data" / "sweeps").glob("sweep-*.json"))


def run_ready_cases() -> set:
    tests = ov.load()
    out = set()
    for tid, t in tests["tests"].items():
        for name, case in t["cases"].items():
            if ov.run_ready(case):
                out.add(f"{tid} {name}")
    return out


class SweepFiles(unittest.TestCase):
    def test_there_is_a_sweep(self):
        self.assertTrue(SWEEPS)

    def test_every_run_ready_case_once(self):
        ready = run_ready_cases()
        for path in SWEEPS:
            sw = sweep.load(path)
            listed = [e for b in sw["batches"] for e in b["cases"] if e != "base"]
            self.assertEqual(len(listed), len(set(listed)), f"{path.name}: a case is listed twice")
            self.assertEqual(set(listed), ready, f"{path.name}: missing {sorted(ready - set(listed))}, "
                                                 f"not run-ready or unknown {sorted(set(listed) - ready)}")

    def test_base_first(self):
        for path in SWEEPS:
            self.assertEqual(sweep.load(path)["batches"][0]["cases"][0], "base")

    def test_gpu_checks_are_sweep_cases(self):
        for path in SWEEPS:
            sw = sweep.load(path)
            listed = {e for b in sw["batches"] for e in b["cases"]}
            for e in sw.get("gpu_checks", {}).get("cases", []):
                self.assertIn(e, listed)

    def test_report_only_not_listed(self):
        tests = ov.load()
        for path in SWEEPS:
            listed = {e for b in sweep.load(path)["batches"] for e in b["cases"]}
            for tid, t in tests["tests"].items():
                for name, case in t["cases"].items():
                    if case.get("report_only"):
                        self.assertNotIn(f"{tid} {name}", listed)

    def test_held_batches_left_out_by_default(self):
        sw = sweep.load(SWEEPS[0])
        held = {e for b in sw["batches"] if b.get("hold") for e in b["cases"]}
        listed = {(f"{t} {c}" if c else t) for t, c in sweep.entries(sw)}
        self.assertFalse(held & listed)
        everything = {(f"{t} {c}" if c else t) for t, c in sweep.entries(sw, include_held=True)}
        self.assertTrue(held <= everything)

    def test_csv(self):
        out = subprocess.run([sys.executable, str(ROOT / "scripts" / "sweep.py"), str(SWEEPS[0]), "--batch", "A",
                              "--format", "csv"], capture_output=True, text=True, check=True).stdout.strip()
        self.assertTrue(out.startswith("base,"))
        self.assertNotIn(" ", out)


if __name__ == "__main__":
    unittest.main()


class BatchNames(unittest.TestCase):
    def test_names_are_unique(self):
        names = [b["name"] for b in json.loads((ROOT / "data" / "sweeps" / "sweep-1.json").read_text())["batches"]]
        self.assertEqual(sorted({n for n in names if names.count(n) > 1}), [], "the batch workflow runs the first batch of a name")
