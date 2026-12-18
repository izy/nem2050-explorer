"""models/pyomo/year_costs.py: another year's costs from CSIRO's workbook, read as LoadData2050.gms
reads 2050 (units and the halved transmission cost). A made-up workbook with the same ranges; and,
where NEM_SEM_WORKBOOK and NEM_SEM_GDX name CSIRO's files and gdxdump is available, the 2050
rebuild against DataUpLoad2050.gdx."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
import year_costs as yc  # noqa: E402

YEARS = list(range(2025, 2056))


def made_up(path: Path) -> None:
    import openpyxl
    from openpyxl.utils import column_index_from_string as ci
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    def table(sheet, top, rows, dims):
        ws = wb.create_sheet(sheet)
        col, row = ci("".join(c for c in top if c.isalpha())), int("".join(c for c in top if c.isdigit()))
        for j, y in enumerate(YEARS):
            ws.cell(row, col + dims + j, y)
        for i, (key, base) in enumerate(rows, start=1):
            for d, k in enumerate(key):
                ws.cell(row + i, col + d, k)
            for j, y in enumerate(YEARS):
                ws.cell(row + i, col + dims + j, base + (y - 2025))
    table("GenCapitalCost-GloNZEpost2050", "D5", [(("WindOn",), 2000), (("SolLargePV",), 1000)], 1)
    table("StoCapitalCost-GloNZEpost2050", "C7", [(("BattStor04",), 300)], 1)
    table("TxCostX", "B6", [(("NQ", "CQ"), 900000)], 2)
    wb["TxCostX"].title = "TxCost15Region"
    table("FuelCost_average", "C6", [(("CCGTgas",), 13)], 1)
    ws = wb.create_sheet("IBRRemediationCost")
    for i, y in enumerate(YEARS):
        ws.cell(6 + i, 3, y)
        ws.cell(6 + i, 4, 60 + (y - 2025) * 0.5)
    wb.save(path)


class MadeUp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.wb = self.tmp / "p.xlsx"
        made_up(self.wb)

    def test_2035_as_gams_takes_2050(self):
        c = yc.costs(self.wb, 2035)
        self.assertEqual(c["ElecConvCapCost"]["WindOn"], (2000 + 10) * 1000)
        self.assertEqual(c["ElecStoCapCost"]["BattStor04"], (300 + 10) * 1000)
        self.assertEqual(c["TxCapCost"][("NQ", "CQ")], (900000 + 10) * 0.5)
        self.assertEqual(c["FuelPrice"]["CCGTgas"], 13 + 10)
        self.assertEqual(c["IBRRemediationCost"]["WindOn"], (60 + 5) * 1000)
        self.assertEqual(set(c["IBRRemediationCost"]), set(yc.VRE_TECHS))

    def test_keys_kept_as_asked(self):
        techs = {n: [] for n in yc.NAMES}
        techs["ElecConvCapCost"] = ["WindOn", "NucLarge"]
        techs["IBRRemediationCost"] = ["WindOn"]
        c = yc.costs(self.wb, 2050, techs=techs)
        self.assertEqual(c["ElecConvCapCost"], {"WindOn": 2025000.0, "NucLarge": 0.0})
        self.assertEqual(c["IBRRemediationCost"], {"WindOn": 72500.0})

    def test_missing_year_refused(self):
        with self.assertRaises(yc.YearError):
            yc.costs(self.wb, 2060)


def have_sem() -> bool:
    w, g = os.environ.get("NEM_SEM_WORKBOOK"), os.environ.get("NEM_SEM_GDX")
    return bool(w and g and Path(w).exists() and Path(g).exists()
                and (os.environ.get("NEM_GDXDUMP") or shutil.which("gdxdump")))


@unittest.skipUnless(have_sem(), "needs NEM_SEM_WORKBOOK, NEM_SEM_GDX and gdxdump")
class AgainstCsiro(unittest.TestCase):
    def test_2050_rebuilt_exactly(self):
        lines = yc.check(os.environ["NEM_SEM_WORKBOOK"], os.environ["NEM_SEM_GDX"])
        self.assertEqual(len(lines), len(yc.NAMES))
        for line in lines:
            self.assertTrue(line.endswith(" ok"), line)


if __name__ == "__main__":
    unittest.main()
