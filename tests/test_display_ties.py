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

    def test_which_copy_fits_the_regions_total(self):
        import duckdb

        with tempfile.TemporaryDirectory() as t:
            def put(table, sql, part="month=2022-06"):
                f = Path(t) / f"b/parquet/{table}/version=4/{part}/x.parquet"
                f.parent.mkdir(parents=True, exist_ok=True)
                duckdb.connect().execute(f"COPY ({sql}) TO '{f}' (FORMAT parquet)")
            at = "TIMESTAMP '2022-06-14 08:35'"
            put("DISPATCHLOAD", f"SELECT * FROM (VALUES ({at}, 'A', 0, {at}, 100.0), ({at}, 'B', 0, {at}, 50.0), ({at}, 'A', 0, {at}, 90.0), ({at}, 'B', 0, {at}, 55.0), ({at}, 'C', 0, {at}, 9.0)) v(SETTLEMENTDATE, DUID, INTERVENTION, LASTCHANGED, TOTALCLEARED)")
            put("DISPATCHREGIONSUM", f"SELECT {at} AS SETTLEMENTDATE, 'NSW1' AS REGIONID, 0 AS INTERVENTION, 154.0 AS DISPATCHABLEGENERATION, 0.0 AS DISPATCHABLELOAD")
            put("DUDETAILSUMMARY", "SELECT DUID, 'NSW1' AS REGIONID, 'GENERATOR' AS DISPATCHTYPE, TIMESTAMP '2018-01-01' AS START_DATE, TIMESTAMP '2999-12-31' AS END_DATE FROM (VALUES ('A'), ('B'), ('C')) v(DUID)", "snapshot=2026-11")
            r = ties.settle(r2.LocalBucket(f"{t}/b"), f"{t}/s", ["2022-06"])["2022-06"]
        self.assertEqual((r["times"], r["regions_compared"], [r[k]["within_half_a_MW"] for k in ("first", "last", "larger", "smaller")]), (1, 1, [0, 1, 0, 0]), "90 + 55 + 9 is AEMO's 154")

    def test_a_charging_unit_with_an_offer_each_way(self):
        import duckdb

        with tempfile.TemporaryDirectory() as t:
            def put(table, sql, part="month=2024-03"):
                f = Path(t) / f"b/parquet/{table}/version=4/{part}/x.parquet"
                f.parent.mkdir(parents=True, exist_ok=True)
                duckdb.connect().execute(f"COPY ({sql}) TO '{f}' (FORMAT parquet)")
            bands = ", ".join(f"0.0 AS BANDAVAIL{k}" for k in range(2, 11))
            prices = ", ".join(f"{k}.0 AS PRICEBAND{k}" for k in range(1, 11))
            row = lambda d, mw: f"SELECT 'BALBL1' AS DUID, 'ENERGY' AS BIDTYPE, '{d}' AS DIRECTION, TIMESTAMP '2024-03-01' AS SETTLEMENTDATE, TIMESTAMP '2024-03-01 04:05' AS INTERVAL_DATETIME, TIMESTAMP '2024-02-28 10:00' AS LASTCHANGED, 30.0 AS MAXAVAIL, {mw} AS BANDAVAIL1, {bands}"  # noqa: E731
            put("BIDPEROFFER_D", f"{row('GEN', 1.0)} UNION ALL {row('LOAD', 2.0)}")
            day = lambda d: f"SELECT 'BALBL1' AS DUID, 'ENERGY' AS BIDTYPE, '{d}' AS DIRECTION, TIMESTAMP '2024-03-01' AS SETTLEMENTDATE, TIMESTAMP '2024-02-28 10:00' AS LASTCHANGED, {prices}"  # noqa: E731
            put("BIDDAYOFFER_D", f"{day('GEN')} UNION ALL {day('LOAD')}")
            put("DUDETAILSUMMARY", "SELECT 'BALBL1' AS DUID, 'LOAD' AS DISPATCHTYPE, '' AS DISPATCHSUBTYPE, TIMESTAMP '2018-01-01' AS START_DATE", "snapshot=2026-11")
            r = ties.run_bids(r2.LocalBucket(f"{t}/b"), f"{t}/s", ["2024-03"])["2024-03"]
        self.assertEqual((r["BIDPEROFFER_D"]["ties"], r["BIDPEROFFER_D"]["ties_that_differ"], r["BIDPEROFFER_D"]["units"][0][:4]), (1, 1, ["BALBL1", "LOAD", "GEN+LOAD", "1"]))
        self.assertEqual((r["BIDDAYOFFER_D"]["ties"], r["BIDDAYOFFER_D"]["ties_that_differ"]), (1, 0))


if __name__ == "__main__":
    unittest.main()
