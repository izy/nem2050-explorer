"""Checks that a run reported the way SEModel2050GenCost.gms reports one scenario
converts to results that match CSIRO's published Fossil 97% row, and that the
coal price reporting difference is what separates the two views.

Run with: python3 -m unittest discover -s tests
"""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = "Fossil97"
# Published Fossil 97% values (data/targets/gencost-2026-27-draft-slcoe.csv).
ANNUAL = {"VRECapitalCost": 150, "BLFossilCapitalCost": 19466, "StorageCost": 388, "OandMCost": 3786,
          "IBRCost": 4, "ConnectCost": 494, "FuelCost": 13486, "REZTranCost": 14, "OtherTranCost": 178}
AVERAGE = {"VRECapitalCost": 0.6, "BLFossilCapitalCost": 77.2, "StorageCost": 1.5, "OandMCost": 15,
           "ConnectCost": 2, "FuelCost": 53.5, "OtherTranCost": 0.7}
COAL_GWH, GAS_GWH, WIND_GWH, TOTAL_GWH = 162882, 81511, 3083, 265122
DEFAULT_COAL, EFF = 3.68667, 0.4212
DELTA = COAL_GWH * 1e3 * (4.4 - DEFAULT_COAL) / EFF * 3.6  # $ more fuel cost as solved
DEMAND = 37966e6 / 150.5


def write(folder: Path, name: str, header: list, rows: list) -> None:
    with open(folder / f"{name}.csv", "w", newline="") as f:
        w = csv.writer(f, quoting=csv.QUOTE_NONNUMERIC)
        w.writerow(header)
        w.writerows(rows)


def fixture(folder: Path) -> None:
    tg = TOTAL_GWH * 1e3
    write(folder, "ObjStack", ["S", "*", "Val"],
          [[S, k, v * 1e6 + (DELTA if k == "FuelCost" else 0)] for k, v in ANNUAL.items()])
    write(folder, "CostStack", ["S", "*", "Val"],
          [[S, k, v + (DELTA / DEMAND if k == "FuelCost" else 0)] for k, v in AVERAGE.items()])
    write(folder, "AverageCost", ["S", "Val"], [[S, 150.5 + DELTA / DEMAND]])
    write(folder, "TotalGeneration", ["S", "Val"], [[S, tg]])
    write(folder, "GenMix", ["S", "GenTech", "Val"],
          [[S, "USCBlack", COAL_GWH * 1e3 / tg], [S, "CCGTgas", GAS_GWH * 1e3 / tg], [S, "WindOn", WIND_GWH * 1e3 / tg]])
    write(folder, "RElecConvCapAll", ["S", "GenTech", "Region", "Val"],
          [[S, "USCBlack", "NQ", 20000], [S, "USCBlack", "SQ", 9050], [S, "CCGTgas", "NQ", 19800], [S, "WindOn", "NQ", 680]])
    write(folder, "RElecStoCapAll", ["S", "ElecStoTech", "Region", "Val"],
          [[S, "BattStor02", "NQ", 17100], [S, "HydPump10", "NQ", 8000], [S, "HydPump48", "NQ", 81680],
           [S, "HydPump159", "NQ", 350000]])
    write(folder, "GHGEmissions", ["S", "Val"], [[S, 162.9e6]])
    write(folder, "HydroCap", ["Region", "Val"], [["NQ", 3000], ["TAS", 2385.12]])
    write(folder, "FuelPrice", ["FuelGenTech", "Val"], [["USCBlack", DEFAULT_COAL], ["CCGTgas", 13.39305]])
    write(folder, "FuelEfficiency", ["FuelGenTech", "Val"], [["USCBlack", EFF], ["CCGTgas", 0.509]])
    (folder / "GJperMWh.csv").write_text('"Val"\n3.6\n')


class MatchingTest(unittest.TestCase):
    def run_script(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-I", *args], cwd=ROOT, capture_output=True, text=True)

    def test_fossil97_matches_in_csiro_view_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            fixture(t)
            r = self.run_script("scripts/sem_results.py", str(t), str(t / "results.csv"))
            self.assertEqual(r.returncode, 0, r.stderr)
            for view, expect_pass in (("csiro_reporting", True), ("solved", False)):
                r = self.run_script("scripts/compare_results.py", "--results", str(t / "results.csv"),
                                    "--view", view, "--out", str(t / f"{view}.csv"),
                                    "--summary", str(t / f"{view}.md"), "--strict")
                self.assertEqual(r.returncode == 0, expect_pass, r.stdout + r.stderr)
            with open(t / "solved.csv", newline="") as f:
                total = next(row for row in csv.DictReader(f)
                             if row["table"] == "average_cost" and row["item"] == "Total")
            self.assertAlmostEqual(float(total["result"]), 154.44, places=1)

    def test_tolerances_file_is_valid(self):
        tol = json.loads((ROOT / "config" / "match-tolerances.json").read_text())
        self.assertTrue((ROOT / tol["targets"]).exists())
        for rule in tol["rules"]:
            self.assertTrue({"table", "item", "gate"} <= rule.keys())


if __name__ == "__main__":
    unittest.main()


class ExtraCostItem(unittest.TestCase):
    """C19's 2050 step adds CarriedCost to the report's stacks: sem_results.py keeps it as its own
    line and counts it in the total."""

    def test_carried_cost_kept_and_totalled(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            fixture(t)
            with open(t / "ObjStack.csv", "a", newline="") as f:
                csv.writer(f, quoting=csv.QUOTE_NONNUMERIC).writerow([S, "CarriedCost", 1000e6])
            with open(t / "CostStack.csv", "a", newline="") as f:
                csv.writer(f, quoting=csv.QUOTE_NONNUMERIC).writerow([S, "CarriedCost", 1000e6 / DEMAND])
            avg = 150.5 + DELTA / DEMAND + 1000e6 / DEMAND
            (t / "AverageCost.csv").write_text(f'"S","Val"\n"{S}",{avg}\n')
            r = subprocess.run([sys.executable, "-I", "scripts/sem_results.py", str(t), str(t / "results.csv")],
                               cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            rows = list(csv.DictReader(open(t / "results.csv", newline="")))
            solved = {(x["table"], x["item"]): float(x["value"]) for x in rows if x["view"] in ("solved", "both")}
            self.assertAlmostEqual(solved[("annual_cost", "CarriedCost")], 1000.0, places=3)
            parts = sum(v for (tb, it), v in solved.items() if tb == "annual_cost" and it != "Total")
            self.assertAlmostEqual(solved[("annual_cost", "Total")], parts, places=3)
