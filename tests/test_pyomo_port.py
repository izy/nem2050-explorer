"""Small checks for the Pyomo port's helpers. The full-size check is scripts/compare_lp.py
against the GAMS reference LP (see models/pyomo/README.md).

Run with: python3 -m unittest discover -s tests
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
sys.path.insert(0, str(ROOT / "scripts"))


class Names(unittest.TestCase):
    def test_pyomo_labels_to_gams(self):
        from names import gams_name
        self.assertEqual(gams_name("ElecEnergyProd(USCBlack_NQ_1)"), "ElecEnergyProd(USCBlack,NQ,1)")
        self.assertEqual(gams_name("c_u_ConMaxElecTx(NQ_CQ_7)_"), "ConMaxElecTx(NQ,CQ,7)")
        self.assertEqual(gams_name("c_e_ConMaxPHES159_"), "ConMaxPHES159")
        self.assertEqual(gams_name("c_l_ConMinFossil_"), "ConMinFossil")
        self.assertEqual(gams_name("ConMaxFuelElecProd(USCBlack,NQ,1)"), "ConMaxFuelElecProd(USCBlack,NQ,1)")


class Scenarios(unittest.TestCase):
    def test_scenario_assignment_follows_gams(self):
        import SEModel2050GenCost_pyomo as sem
        regions = sem.Region_list
        pdata = {
            "MaxAvailability": {"USCBlack": 0.9, "CCGTgas": 0.9, "OCGTgas": 0.35},
            "PHESProjCap": {("HydPump10", "NQ"): 2000.0, ("HydPump24", "NQ"): 5.0},
            "ExistingCustBatt": {("BattStor02", "NQ"): 10.0, ("BattStor08", "NQ"): 20.0},
            "Duration_Hrs": {"BattStor02": 2.0, "BattStor04": 4.0, "BattStor08": 8.0},
            "FuelAllowed_int": {("USCBlack", "NQ"): 1, ("NucLarge", "NQ"): 1, ("USCBlackCCS", "NQ"): 1},
            "RenCapMax": {("WindOn", "NQ"): 100.0, ("WindOffFix", "NQ"): 50.0},
            "FOAKProjCap": {("NucLarge", "CNSW"): 1000.0},
            "OperatingReserve": {"NSW": 705.0},
            "FuelPrice": {"USCBlack": 3.68667, "CCGTgas": 13.39},
            "DdProf2050": {("2011", "NQ", "1"): 100.0, ("2012", "NQ", "1"): 999.0},
            "RezProf2050": {("2011", "WindOn", "NQ", "1"): 0.5},
            "PeakDemandW": {("2011", "NQ"): 3000.0},
            "HydroInflow": {("2011", "TAS", "2"): 7.0},
        }
        ren70 = sem.scenario_param_data(pdata, "Ren70")
        ren90 = sem.scenario_param_data(pdata, "Ren90")
        self.assertEqual(ren70["MaxAvailability"]["USCBlack"], 0.64)
        self.assertEqual(ren70["MaxAvailability"]["CCGTgas"], 0.47)
        self.assertEqual(ren70["MaxAvailability"]["OCGTgas"], 0.35)
        self.assertEqual(ren70["FuelPrice"]["USCBlack"], 4.4)       # Ren70 is in SF
        self.assertEqual(ren90["FuelPrice"]["USCBlack"], 3.68667)   # Ren90 is not
        self.assertEqual(pdata["FuelPrice"]["USCBlack"], 3.68667)   # input unchanged
        self.assertEqual(ren70["FuelAllowed_int"][("NucLarge", "NQ")], 0.0)
        self.assertEqual(ren70["FuelAllowed_int"][("USCBlackCCS", "NQ")], 0.0)
        self.assertEqual(ren70["FuelAllowed_int"][("USCBlack", "NQ")], 1.0)
        self.assertEqual(ren70["RenCapMax"][("WindOffFix", "NQ")], 0.0)
        self.assertEqual(ren70["FOAKProjCap"][("NucLarge", "CNSW")], 0.0)
        self.assertEqual(ren70["ElecConvCapExisting"][("NucLarge", "CNSW")], 0.0)
        # Customer batteries are 2 and 4 hours in 2026-27: the 8-hour record is not counted
        self.assertEqual(ren70["ElecStoCapExisting"], {("HydPump10", "NQ"): 2000.0, ("BattStor02", "NQ"): 20.0})
        self.assertEqual(ren70["ElecDemand"], {("NQ", 1): 100.0})
        self.assertEqual(ren70["VREprofile"], {("WindOn", "NQ", 1): 0.5})
        self.assertEqual(ren70["PeakDemand"]["NQ"], 3000.0)
        self.assertEqual(ren70["HydroChar"][("TAS", 2)], 7.0)
        self.assertEqual(len(ren70["HydroChar"]), len(regions) * 4380)
        self.assertNotIn("DdProf2050", ren70)
        with self.assertRaises(ValueError):
            sem.scenario_param_data(pdata, "NOAKStageTech")


class CompareLp(unittest.TestCase):
    def write(self, path, text):
        Path(path).write_text(text)

    def test_same_lp_with_flipped_rows_matches_and_a_changed_coefficient_does_not(self):
        gams = """NAME
ROWS
 N  Obj
 L  ConA(NQ)
 G  ConB(NQ)
 E  ConC(NQ)
COLUMNS
    x(NQ)  Obj  1.5  ConA(NQ)  2
    x(NQ)  ConB(NQ)  1  ConC(NQ)  1
    y(NQ)  ConA(NQ)  1  ConC(NQ)  -1
RHS
    RHS  ConA(NQ)  4  ConB(NQ)  1
ENDATA
"""
        ours = """minimize
Obj: 1.5 x(NQ)
subject to
c_u_ConA(NQ)_: 2 x(NQ) + y(NQ) <= 4
c_u_ConB(NQ)_: - x(NQ) <= -1
c_e_ConC(NQ)_: - x(NQ) + y(NQ) = 0
end
"""
        with tempfile.TemporaryDirectory() as d:
            g, o = f"{d}/g.mps", f"{d}/o.lp"
            self.write(g, gams)
            self.write(o, ours)
            run = lambda: subprocess.run([sys.executable, str(ROOT / "scripts/compare_lp.py"), g, o, "--append-index", "none=0"],
                                         capture_output=True, text=True)
            self.assertEqual(run().returncode, 0, run().stdout)
            self.write(o, ours.replace("2 x(NQ) + y(NQ) <= 4", "2.001 x(NQ) + y(NQ) <= 4"))
            self.assertEqual(run().returncode, 1)


if __name__ == "__main__":
    unittest.main()
