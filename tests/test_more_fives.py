"""A year of 5-minute figures in one file (scripts/display/more/fives.py), on made-up day files."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build, more  # noqa: E402
from display.more import fives  # noqa: E402

NOW = datetime(2026, 1, 4, 22, tzinfo=timezone.utc)   # 8 am on 5 January 2026, NEM time


def day(price, demand, coal=None, wind=100.0, roof=60.0):
    out = {f: [None] * 288 for f in fives.FUELS}
    out["wind"] = [wind] * 288
    if coal is not None:
        out["coal"] = [coal] * 288
    return {"price": [price] * 288, "demand": [demand] * 288, "net_imports": [5.0] * 288, "charging": [0.0] * 288, "output": out,
            "rooftop_solar": {"mw": [0.0] * 24 + [roof] * 24} if roof is not None else None}


class Fives(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bucket = r2.LocalBucket(os.path.join(self.tmp.name, "site"))
        put = lambda k, d: self.bucket.put_bytes(k, json.dumps(d).encode())  # noqa: E731
        put("index.json", {"links": {"v-sa": {}}})
        for d in ("2026-01-01", "2026-01-02", "2026-01-04"):   # the 3rd is missing
            for i, s in enumerate(fives.STATES):
                put(f"day/{s}/{d}.json", day(10.0 * (i + 1), 1000.0 * (i + 1), coal=500.0 if s in ("nsw", "qld") else None, roof=None if d.endswith("04") else 60.0))
                put(f"units/output/{s}/{d}.json", {"units": {f"{s.upper()} #1": [1.5] * 288}, "about": {f"{s.upper()} #1": {"fuel": "wind", "kind": "generator", "station": "S"}}})
            put(f"link/v-sa/{d}.json", {"from": "VIC1", "to": "SA1", "flow": [100.0, -50.0, 20.0, 0.0] + [10.0] * 284, "export_limit": [100.5] * 288, "import_limit": [-50.0, -50.0, 21.0, 0.0] + [-400.0] * 284})
        for s in fives.STATES:
            put(f"emissions/{s}/2026-01.json", {"coal": [2.0] * 1152, "gas": [1.0] * 1152, "other": [0.0] * 1152, "sent_out_mw": [10.0] * 1152})
        self.put = put

    def ctx(self, *args):
        out = os.path.join(self.tmp.name, "out")
        return more.Context(list(args), (0, 1), os.path.join(self.tmp.name, "store"), out, None, more.Site(self.bucket, fives.PREFIX))

    def get(self, key):
        self.assertRegex(key, build.SITE_KEYS)
        return json.loads(self.bucket.get_bytes(key))

    def build(self):
        now = fives.datetime
        class Fixed(datetime):  # noqa: E306
            @classmethod
            def now(cls, tz=None):
                return NOW
        fives.datetime = Fixed
        real = build.market_today
        build.market_today = lambda n=None: real(NOW)
        self.addCleanup(lambda: (setattr(fives, "datetime", now), setattr(build, "market_today", real)))
        fives.run(self.ctx("build", "grid", "2026", "2026"))
        fives.run(self.ctx("build", "units", "2026-01", "2026-01"))

    def test_a_year_of_figures(self):
        self.build()
        p = self.get("fives/qld/price/2026.json")
        self.assertEqual((p["days"], p["a_day"], len(p["values"]), p["first_day"]), (4, 288, 1152, "2026-01-01"))
        self.assertEqual((p["values"][0], p["values"][2 * 288], p["values"][3 * 288]), (20.0, None, 20.0), "a missing day is null")
        nem = self.get("fives/nem/price/2026.json")["values"][0]
        self.assertEqual(nem, 30.0, "the plain average of the five")
        self.assertEqual(self.get("fives/nem/demand/2026.json")["values"][0], 15000.0)
        self.assertEqual(self.get("fives/nem/coal/2026.json")["values"][0], 1000.0, "states without coal add nothing")
        g = self.get("fives/qld/generation/2026.json")["values"]
        self.assertEqual((g[0], g[200], len(g)), (600.0, 660.0, 576), "rooftop in; none on the day without it")
        self.assertEqual((self.get("fives/sa/rooftop/2026.json")["a_day"], len(self.get("fives/sa/rooftop/2026.json")["values"])), (48, 96))
        self.assertEqual(self.get("fives/nem/emissions/2026.json")["values"][0], 15.0)
        coal = self.get("fives/sa/coal/2026.json")["values"]
        self.assertEqual((coal[0], coal[2 * 288]), (0, None), "a state without coal has nought, not a gap")

    def test_generation_has_rooftop_solar_in_it_from_august_2016(self):
        with_it, without = day(1.0, 1.0, coal=500.0), day(1.0, 1.0, coal=500.0, roof=None)
        self.assertEqual([fives.day_series(d, when)["generation"][200] for d, when in ((without, "2016-07-31"), (with_it, "2016-08-01"), (without, "2016-08-01"))], [600.0, 660.0, None], "from the 1st a day without the estimate is a gap")

    def test_flows_and_units(self):
        self.build()
        f = self.get("fives/link/v-sa/2026.json")
        self.assertEqual((f["from"], f["to"], f["flow"][:5], f["at_limit"][:5]), ("vic", "sa", [100.0, -50.0, 20.0, 0.0, 10.0], [1, -1, 2, 0, 0]))
        u = self.get("fives/unit/nsw-1/2026-01.json")
        self.assertEqual((u["unit"], u["region"], u["fuel"], u["days"], u["values"][0], u["values"][2 * 288]), ("NSW #1", "nsw", "wind", 4, 1.5, None))

    def test_each_morning_lays_the_newest_days_over(self):
        self.build()
        self.put("day/qld/2026-01-03.json", day(77.0, 1.0))
        self.put("day/qld/2026-01-04.json", day(99.0, 1.0))
        fives.daily(self.ctx())
        v = self.get("fives/qld/price/2026.json")["values"]
        self.assertEqual((v[0], v[2 * 288], v[3 * 288], len(v)), (20.0, 77.0, 99.0, 1152))


if __name__ == "__main__":
    unittest.main()
