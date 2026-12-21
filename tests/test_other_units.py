"""The units outside the site's main fuel groups (data/display/other-units.csv, from AEMO's NEM Registration and
Exemption List of 17 Dec 2026, and GENUNITS for units no longer listed): the batteries' charging halves go with their
batteries, the pumped hydro loads with hydro, and the rest keep "other" with AEMO's words for them, everywhere a
unit's fuel is worked out or shown."""
import csv
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "display"))
import build  # noqa: E402
from display import bids  # noqa: E402

ROWS = {r["duid"]: r for r in csv.DictReader(l for l in open(ROOT / "data/display/other-units.csv", encoding="utf-8") if not l.startswith("#"))}


class OtherUnits(unittest.TestCase):
    def test_batteries_charging_halves(self):
        charging = {d: r for d, r in ROWS.items() if r["detail"].startswith("charging half of ")}
        self.assertEqual(len(charging), 23)
        self.assertTrue(all(r["group"] == "battery" and r["aemo_fuel"] == "Battery Storage" for r in charging.values()))
        for l, b in (("HPRL1", "HPR1"), ("LBBL1", "LBB1"), ("VBBL1", "VBB1"), ("ADPBA1L", "ADPBA1"), ("BOWWBA1L", "BOWWBA1"),
                     ("CBWWBA1L", "CBWWBA1"), ("HVWWBA1L", "HVWWBA1")):
            self.assertEqual(ROWS[l]["detail"], f"charging half of {b}, now one unit")
            self.assertEqual(build.FUEL_OVERRIDE[l], "battery")

    def test_pumped_hydro(self):
        for u in ("KIDSPHL1", "KIDSPHL2", "SNOWYP", "SHPUMP"):
            self.assertEqual((ROWS[u]["group"], build.FUEL_OVERRIDE[u]), ("hydro", "hydro"), u)
        self.assertIn("KIDSPHG1 (Hydro, Pump Storage)", ROWS["KIDSPHL1"]["detail"])
        self.assertIn("its station is hydro", ROWS["SHPUMP"]["detail"])

    def test_bioenergy_demand_response_liquid_fuel(self):
        listed_bio = [r for r in ROWS.values() if r["detail"].startswith("bioenergy") and r["source"] == "list"]
        # 36 rows on the list (35 listed as Renewable/ Biomass / Waste, and Tully, bagasse and diesel); 5 have no unit code.
        self.assertEqual(len(listed_bio), 31)
        self.assertEqual(ROWS["TULLYSM1"]["detail"], "bioenergy (bagasse and diesel)")
        self.assertEqual(Counter(r["detail"] for r in listed_bio)["bioenergy (landfill gas)"], 19)
        dr = [r for r in ROWS.values() if r["detail"] == "demand response"]
        self.assertEqual(len(dr), 32, "34 rows on the sheet, two codes listed twice")
        self.assertTrue(all(r["source"].endswith("Wholesale Demand Response Units") for r in dr))
        for u, fuel in (("MSTUART1", "kerosene"), ("SNUG1", "diesel"), ("LONSDALE", "diesel")):
            self.assertEqual((ROWS[u]["detail"], ROWS[u]["source"]), (f"liquid fuel ({fuel})", "list"), u)
        for u in ("HVGTS", "MACKAYGT", "SATGN1", "SATGS1", "ANGAS1", "ANGAS2"):
            self.assertEqual(ROWS[u]["source"], "GENUNITS", u)
            self.assertTrue(ROWS[u]["detail"].startswith("liquid fuel"), u)
        self.assertEqual(ROWS["HVGTS"]["detail"], "liquid fuel (kerosene); no longer listed")

    def test_closed_units(self):
        self.assertEqual(ROWS["REDBANK1"]["detail"], "other solid fossil fuels (closed 2015)")
        self.assertEqual(ROWS["REDBANK1"]["aemo_fuel"], "Other solid fossil fuels")
        for u in ("BELLBAY1", "BELLBAY2"):
            self.assertEqual((ROWS[u]["group"], ROWS[u]["detail"]), ("other", "closed; fuel not recorded by AEMO"))

    def test_aemos_own_units_are_named(self):
        for u in ("RT_NSW1", "RT_VIC9", "RT_SA2"):
            self.assertEqual(build.fuel_detail(u), "Reliability and Emergency Reserve Trader (AEMO's emergency reserves)", u)
        for u in ("DG_NSW1", "DG_TAS1"):
            self.assertEqual(build.fuel_detail(u), "Dummy Generator (AEMO Reserve Trader)", u)
        self.assertEqual(build.fuel_detail("INVICTA"), "bioenergy (bagasse)", "the list's words first")
        self.assertIsNone(build.fuel_detail("BW01"))
        self.assertIsNone(build.fuel_detail(None))
        prev = {"units": {"rt-nsw1": {"duid": "RT_NSW1", "station": "RESERVE TRADER NSW1", "region": "NSW1", "fuel": "other", "type": "LOAD", "company": "AEMO Reserve Trader"}}}
        idx = bids.index({"bids/unit/rt-nsw1/2025-01.json": 1}, {}, prev, "now")
        self.assertEqual(idx["units"]["rt-nsw1"]["fuel_detail"], "Reliability and Emergency Reserve Trader (AEMO's emergency reserves)")

    def test_waste_coal_mine_gas_stays_in_gas(self):
        self.assertEqual(build.FUEL_OVERRIDE["GERMCRK"], "gas")
        self.assertNotIn("GERMCRK", ROWS)

    def test_the_fuel_expression_and_the_units_index_use_it(self):
        sql = build.fuel_case("src")
        self.assertIn("WHEN DUID = 'HPRL1' THEN 'battery'", sql)
        self.assertIn("WHEN DUID = 'SHPUMP' THEN 'hydro'", sql)
        prev = {"units": {"hprl1": {"duid": "HPRL1", "station": "Hornsdale", "region": "SA1", "fuel": "other", "type": "LOAD", "company": "x"},
                          "invicta": {"duid": "INVICTA", "station": "Invicta", "region": "QLD1", "fuel": "other", "type": "GENERATOR", "company": "y"}}}
        idx = bids.index({"bids/unit/hprl1/2025-01.json": 1, "bids/unit/invicta/2025-01.json": 1}, {}, prev, "now")
        self.assertEqual((idx["units"]["hprl1"]["fuel"], idx["units"]["hprl1"]["fuel_detail"]), ("battery", "charging half of HPR1, now one unit"))
        self.assertEqual((idx["units"]["invicta"]["fuel"], idx["units"]["invicta"]["fuel_detail"]), ("other", "bioenergy (bagasse)"))


if __name__ == "__main__":
    unittest.main()
