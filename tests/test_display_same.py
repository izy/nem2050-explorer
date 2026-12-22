"""Production's bid files against development's (scripts/display/same.py), on made-up buckets."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import same  # noqa: E402


class Same(unittest.TestCase):
    def test_every_file_of_the_months(self):
        with tempfile.TemporaryDirectory() as t:
            prod, dev = r2.LocalBucket(f"{t}/p"), r2.LocalBucket(f"{t}/d")
            put = lambda b, k, **v: b.put_bytes(k, json.dumps(v).encode())  # noqa: E731
            for b, at in ((prod, 1), (dev, 2)):
                put(b, "bids/unit/er01/2021-03.json", built_at=at, runs=[1, 2])
                put(b, "bids/stack/sa/2021-03-04.json", built_at=at, units=[at])
                put(b, "bids/stats/2021-03.json", built_at=at, units=[3])
                put(b, "bids/unit/er01/2026-11.json", built_at=at, runs=[at])   # not asked for
                put(b, "bids/units.json", built_at=at)
            put(prod, "bids/unit/er02/2021-03.json", x=1)
            put(dev, "bids/unit/er03/2021-03.json", x=1)
            r = same.compare(prod, dev, ["2021-03"], threads=2)
        self.assertEqual(sorted(r), ["bids/stack", "bids/stats", "bids/unit"])
        self.assertEqual(r["bids/unit"], {"both": 1, "same": 1, "only_production": ["bids/unit/er02/2021-03.json"], "only_development": ["bids/unit/er03/2021-03.json"], "differing": []})
        self.assertEqual(r["bids/stack"]["differing"], [["bids/stack/sa/2021-03-04.json", ["units"]]])
        self.assertIn("1 files in both, 0 the same", same.words(r)[0])


if __name__ == "__main__":
    unittest.main()
