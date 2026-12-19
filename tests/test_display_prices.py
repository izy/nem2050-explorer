"""Price files (scripts/display/build.py build_prices): weighted by native demand as the AER and AEMO weight it, and
prices below $0 and at or below $0 counted before rounding."""
import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from display import build  # noqa: E402


class Prices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import duckdb

        cls.tmp = tempfile.TemporaryDirectory()
        root = cls.tmp.name
        con = duckdb.connect()

        def write(sql, table):
            path = os.path.join(root, "parquet", table, "version=1", "month=2026-11", "data.parquet")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            con.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet)")

        t = "SELECT TIMESTAMP '2026-11-15 00:05:00' + INTERVAL (i * 5) MINUTE AS t, i FROM range(288) r(i)"
        regions = "(VALUES ('NSW1'), ('QLD1'), ('SA1'), ('TAS1'), ('VIC1')) v(reg)"
        # Prices: 10 intervals at -0.004 (which round to $0.00), then $50 to the middle of the day, then $100.
        write(f"""SELECT t AS SETTLEMENTDATE, reg AS REGIONID, 0 AS INTERVENTION,
                         CASE WHEN i < 10 THEN -0.004 WHEN i < 144 THEN 50.0 ELSE 100.0 END AS RRP FROM ({t}), {regions}""", "DISPATCHPRICE")
        # Native demand (INITIALSUPPLY + TOTALINTERMITTENTGENERATION) 2,100 MW then 1,100 MW; total demand a flat 500 MW.
        write(f"""SELECT t AS SETTLEMENTDATE, reg AS REGIONID, 0 AS INTERVENTION, 500.0 AS TOTALDEMAND,
                         CASE WHEN i < 144 THEN 2000.0 ELSE 1000.0 END AS INITIALSUPPLY, 100.0 AS TOTALINTERMITTENTGENERATION
                  FROM ({t}), {regions}""", "DISPATCHREGIONSUM")
        files, _ = build.build_prices(root, [date(2026, 11, 15)], "test")
        cls.f = files["price/nsw/2026-11.json"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_weighted_by_native_demand(self):
        i = 14
        want = (sum((-0.004 if j < 10 else 50.0) * 2100 for j in range(144)) + 100.0 * 1100 * 144) / (2100 * 144 + 1100 * 144)
        self.assertEqual(self.f["weighted"][i], round(want, 2))
        self.assertEqual(self.f["energy"][i], round((2100 * 144 + 1100 * 144) / 12, 1))
        self.assertIn("native demand", self.f["method"])

    def test_below_zero_counted_before_rounding(self):
        self.assertEqual(self.f["below_0"][14], 10, "-0.004 is below $0 though it shows as $0.00")
        self.assertEqual(self.f["at_or_below_0"][14], 10)


if __name__ == "__main__":
    unittest.main()
