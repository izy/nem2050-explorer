"""Rows AEMO's records hold twice with nothing to say which is newer (scripts/display/ties.py)."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import ties  # noqa: E402


class Ties(unittest.TestCase):
    def test_counts_what_differs_and_what_could_settle_it(self):
        import duckdb

        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "b/parquet/DISPATCHLOAD/version=4/month=2022-02/x.parquet"
            f.parent.mkdir(parents=True)
            duckdb.connect().execute(f"""COPY (SELECT * FROM (VALUES
                (TIMESTAMP '2022-02-01 18:30', 'A', 0, TIMESTAMP '2022-02-01 18:25', 1, 100.0), (TIMESTAMP '2022-02-01 18:30', 'A', 0, TIMESTAMP '2022-02-01 18:25', 2, 90.0),
                (TIMESTAMP '2022-02-01 18:30', 'B', 0, TIMESTAMP '2022-02-01 18:25', 1, 5.0), (TIMESTAMP '2022-02-01 18:30', 'B', 0, TIMESTAMP '2022-02-01 18:25', 2, 5.0),
                (TIMESTAMP '2022-02-01 18:30', 'C', 0, TIMESTAMP '2022-02-01 18:25', 1, 5.0), (TIMESTAMP '2022-02-01 18:30', 'C', 1, TIMESTAMP '2022-02-01 18:25', 1, 7.0))
                v(SETTLEMENTDATE, DUID, INTERVENTION, LASTCHANGED, RUNNO, TOTALCLEARED)) TO '{f}' (FORMAT parquet)""")
            r = ties.run(r2.LocalBucket(f"{t}/b"), f"{t}/s", ["2022-02"], ("DISPATCHLOAD",))["DISPATCHLOAD"]["2022-02"]
        self.assertEqual((r["rows"], r["ties"], r["ties_that_differ"], r["times"]), (6, 2, 1, 1))
        self.assertEqual((r["columns_differing"], r["settled_by"]), ({"RUNNO": 1, "TOTALCLEARED": 1}, {"RUNNO": 1}))
        self.assertEqual(r["first"], [["2022-02-01 18:30:00", "A"]])


if __name__ == "__main__":
    unittest.main()
