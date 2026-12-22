"""Published offers against what units were dispatched to do (scripts/display/fit.py)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import fit  # noqa: E402

BAND = [0] * 10


class Fit(unittest.TestCase):
    def test_counts_by_side(self):
        f = {"type": "BIDIRECTIONAL", "bids": {"GEN": {"runs": [[0, 50, *BAND]]}, "LOAD": {"runs": [[0, 30, *BAND], [3, 10, *BAND], [5, None, *[None] * 10]]}}, "target": [50, 50.4, -30, -30, 0, -5, None]}
        self.assertEqual(fit.count(f), {"GEN": [2, 0], "LOAD": [3, 2]}, "above the later, smaller offer, and with no offer at all")
        load = {"type": "LOAD", "bids": {"LOAD": {"runs": [[0, 30, *BAND]]}}, "target": [-20, -40]}
        self.assertEqual(fit.count(load)["LOAD"], [2, 1])

    def test_a_month_of_wrong_offers_is_named(self):
        with tempfile.TemporaryDirectory() as t:
            b = r2.LocalBucket(t)
            b.put_bytes("bids/units.json", json.dumps({"units": {"l1": {"type": "LOAD"}, "g1": {"type": "GENERATOR"}}}).encode())
            for m, mw in (("2024-01", 30), ("2024-02", 10)):
                b.put_bytes(f"bids/unit/l1/{m}.json", json.dumps({"type": "LOAD", "bids": {"LOAD": {"runs": [[0, mw, *BAND]]}}, "target": [-20] * 400}).encode())
                b.put_bytes(f"bids/unit/g1/{m}.json", json.dumps({"type": "GENERATOR", "bids": {"GEN": {"runs": [[0, 30, *BAND]]}}, "target": [20] * 400}).encode())
            r = fit.run(b, None, threads=2)
        self.assertEqual((fit.faults(r), r["2024-02"]["units"], r["2024-01"]["LOAD"]), (["2024-02"], {"l1 LOAD": 100.0}, [400, 0]))


if __name__ == "__main__":
    unittest.main()
