"""models/pyomo/fleet.py on a made-up copy of AEMO's sheet: which units count in a year, how they map
to SEM's technologies, and what is left out."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
import fleet  # noqa: E402

UNITS = [  # id, station, tech, fuel, sub-region, status, MW, MWh, closure
    ("BW01", "Bayswater", "Steam Sub Critical", "Black Coal", "CNSW", "Existing", 660, None, 2033),
    ("CPP_3", "Callide C", "Steam Super Critical", "Black Coal", "CQ", "Existing", 420, None, 2051),
    ("LYA1", "Loy Yang A", "Steam Sub Critical", "Brown Coal", "SEV", "Existing", 560, None, 2035),
    ("LOYYB1", "Loy Yang B", "Steam Sub Critical", "Brown Coal", "SEV", "Existing", 580, None, 2047),
    ("TALWA1", "Tallawarra", "CCGT", "Gas", "SNW", "Existing", 435, None, 2040),
    ("W1", "A wind farm", "Wind", "Wind", "WNV", "Committed", 300, None, 2055),
    ("S1", "A solar farm", "Large scale Solar PV", "Solar", "SQ", "Anticipated", 200, None, 2058),
    ("P1", "A policy project", "Wind", "Wind", "NQ", "Additional policy-supported project", 900, None, 2060),
    ("B1", "A battery", "Battery storage (1hr storage)", "Battery", "WNV", "Existing", 30, 30, 2040),
    ("B4", "Another battery", "Battery storage (4hrs storage)", "Battery", "CSA", "Committed", 50, None, 2045),
    ("H1", "A hydro scheme", "Hydro", "Water", "TAS", "Existing", 100, None, 2100),
]


def made_up(path: Path) -> None:
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = fleet.SHEET
    head = [None] * 46
    for k, name in fleet.COLUMNS.items():
        pos = {"id": 1, "station": 2, "tech": 3, "fuel": 4, "subregion": 6, "status": 9, "mw": 11, "mwh": 12,
               "fom": 35, "vom": 36, "heat_rate": 37, "fuel_cost": 38, "emissions": 39, "closure": 43}[k]
        head[pos] = name
    for j, h in enumerate(head, start=1):
        if h:
            ws.cell(fleet.HEADER_ROW, j, h)
    for i, (uid, st, tech, fuel, sub, status, mw, mwh, closure) in enumerate(UNITS):
        r = fleet.FIRST_ROW + i
        for col, v in ((2, uid), (3, st), (4, tech), (5, fuel), (7, sub), (10, status), (12, mw), (13, mwh), (44, closure)):
            if v is not None:
                ws.cell(r, col, v)
    wb.save(path)


class Fleet(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        made_up(self.tmp / "w.xlsx")
        self.units = fleet.read(self.tmp / "w.xlsx")

    def test_open_for_the_whole_year(self):
        ids = {u["id"] for u in fleet.open_in(self.units, 2035)}
        self.assertNotIn("BW01", ids)        # closes 2033
        self.assertNotIn("LYA1", ids)        # closes during calendar 2035, so not open all of 2034-35
        self.assertIn("LOYYB1", ids)
        self.assertNotIn("P1", ids)          # additional policy-supported: not committed
        self.assertEqual({u["id"] for u in fleet.open_in(self.units, 2050)} & {"CPP_3", "LOYYB1", "TALWA1"}, {"CPP_3"})

    def test_mapping_and_left_out(self):
        c = fleet.capacity(fleet.open_in(self.units, 2035))
        self.assertEqual(c["gen"][("USCBlack", "CQ")], 420)
        self.assertEqual(c["gen"][("BrownCoal", "SEV")], 580)
        self.assertEqual(c["gen"][("CCGTgas", "SNW")], 435)
        self.assertEqual(c["gen"][("WindOn", "WNV")], 300)
        self.assertEqual(c["gen"][("SolLargePV", "SQ")], 200)
        self.assertEqual(c["storage"][("BattStor02", "WNV")], 30)   # its own MWh
        self.assertEqual(c["storage"][("BattStor04", "CSA")], 200)  # 50 MW for 4 hours where no MWh is given
        self.assertEqual(c["left_out"], {"Hydro": 100})

    def test_unknown_technology_refused(self):
        with self.assertRaises(fleet.FleetError):
            fleet.map_tech("Fusion", "Deuterium")


if __name__ == "__main__":
    unittest.main()
