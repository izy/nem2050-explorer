"""The temperature files (scripts/display/more/weather.py) and the tool that uses them (nemdata/src/more/temperature.js)."""
import json
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from display import more  # noqa: E402
from display.more import weather  # noqa: E402


class Bucket:
    def __init__(self):
        self.m = {}

    def list(self, prefix=""):
        return {k: len(v) for k, v in self.m.items() if k.startswith(prefix)}

    def get_bytes(self, k):
        return self.m[k]

    def put_bytes(self, k, v):
        self.m[k] = v


def temp(day, hour):
    """A made-up temperature for an hour (0 to 23) of a day: the day of the year, and a tenth for each hour."""
    return round(day.timetuple().tm_yday / 10 + hour / 100, 2)


def archive(final_to, early_to):
    """Open-Meteo's archive: hours to the end of a day for the reanalysis, and for the forecasting model."""
    asked = []

    def fetch(region, first, last, models):
        asked.append((region, str(first), str(last), models))
        slots = [(first + timedelta(days=i), h) for i in range((last - first).days + 1) for h in range(24)]
        out = {"utc_offset_seconds": 36000, "hourly_units": {"time": "iso8601"}, "hourly": {"time": [f"{d}T{h:02d}:00" for d, h in slots]}}
        names = models.split(",")
        for m, to, add in ((weather.FINAL, final_to, 0), (weather.EARLY, early_to, 1)):
            if m in names:
                out["hourly"]["temperature_2m" + (f"_{m}" if len(names) > 1 else "")] = [temp(d, h) + add if d <= to else None for d, h in slots]
        return out
    fetch.asked = asked
    return fetch


class Files(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.b, self.t = Bucket(), t.name

    def ctx(self, *words):
        return more.Context(list(words), (0, 1), self.t, self.t, None, more.Site(self.b, weather.PREFIX))

    def at(self, now, fetch, do, *words):
        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return now
        with mock.patch.object(weather, "fetch", fetch), mock.patch.object(weather, "datetime", Clock), \
                mock.patch.object(weather.time, "sleep"), mock.patch("builtins.print"):
            return do(self.ctx(*words))

    def doc(self, key):
        return json.loads(self.b.m[f"weather/{key}.json"])

    def test_years_then_days(self):
        # 7:20 am on 3 January in Brisbane is 2 January by UTC: whole days run to the 1st, the reanalysis to 28 December.
        f = archive(date(2026, 12, 28), date(2027, 1, 2))
        said = self.at(datetime(2027, 1, 2, 21, 20, tzinfo=timezone.utc), f, weather.run, "2025-2027", "sa", "vic")
        self.assertEqual(said, "to 2027-01-01")
        self.assertEqual(f.asked[0], ("sa", "2025-01-01", "2027-01-02", "era5_seamless"))
        for r in ("nsw", "qld", "tas"):
            self.b.m[f"weather/{r}/2026.json"] = self.b.m["weather/sa/2026.json"]
        self.assertEqual(self.at(datetime(2027, 1, 2, 21, 20, tzinfo=timezone.utc), f, weather.daily), "to 2027-01-01")
        self.assertEqual([x[0] for x in f.asked], ["sa", "vic", "sa", "vic", "nsw", "qld", "sa", "tas", "vic"])
        d25, d26, d27 = (self.doc(f"sa/{y}") for y in (2025, 2026, 2027))
        self.assertEqual((d25["first_day"], d25["days"], len(d25["hourly"]), d25["provisional_days"]), ("2025-01-01", 365, 8760, []))
        # The first value of a day is 01:00 and the last 24:00, the next day's 00:00.
        self.assertEqual((d25["hourly"][0], d25["hourly"][23]), (temp(date(2025, 1, 1), 1), temp(date(2025, 1, 2), 0)))
        self.assertEqual((d25["highest"][0], d25["lowest"][0]), (temp(date(2025, 1, 1), 23), temp(date(2025, 1, 1), 1)))
        self.assertEqual((d26["last_day"], d26["provisional_days"]), ("2026-12-31", ["2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31"]))
        self.assertEqual((d27["first_day"], d27["last_day"], d27["provisional_days"]), ("2027-01-01", "2027-01-01", ["2027-01-01"]))
        # Two days on, the reanalysis has caught up with some of them.
        f = archive(date(2026, 12, 31), date(2027, 1, 4))
        self.at(datetime(2027, 1, 4, 21, 20, tzinfo=timezone.utc), f, weather.daily)
        self.assertEqual(f.asked[2][:3], ("sa", "2026-12-28", "2027-01-04"))
        self.assertEqual((self.doc("sa/2026")["provisional_days"], self.doc("sa/2027")["provisional_days"]),
                         (["2026-12-31"], ["2027-01-01", "2027-01-02", "2027-01-03"]))
        self.assertEqual(self.doc("sa/2026")["hourly"][-25], temp(date(2026, 12, 31), 0))

    def test_an_error_stops_everything_and_keeps_what_is_held(self):
        now = datetime(2026, 12, 23, 21, 20, tzinfo=timezone.utc)
        self.at(now, archive(date(2026, 12, 18), date(2026, 12, 23)), weather.run, "2026-2026")
        held, asked = dict(self.b.m), []
        self.assertEqual(sorted(held), [f"weather/{r}/2026.json" for r in ("nsw", "qld", "sa", "tas", "vic")])

        def refuse(*a):
            asked.append(a)
            raise weather.Stop("HTTP 429")
        self.assertIn("stopped after 0 of 5", self.at(now + timedelta(days=1), refuse, weather.daily))
        self.assertEqual((len(asked), self.b.m), (1, held))
        with self.assertRaises(RuntimeError):
            self.at(now + timedelta(days=20), refuse, weather.daily)

    def test_an_answer_of_another_shape_is_refused(self):
        first = date(2026, 1, 1)
        good = archive(first, first)("sa", first, first, weather.FINAL)
        self.assertEqual(len(weather.hours(good, weather.FINAL, first, first)), 24)
        for bad in ({}, {**good, "utc_offset_seconds": 0}, {**good, "hourly": {"time": good["hourly"]["time"][:5], "temperature_2m": [1] * 5}},
                    {**good, "hourly": {**good["hourly"], "temperature_2m": [99] * 24}}):
            with self.assertRaises(weather.Stop):
                weather.hours(bad, weather.FINAL, first, first)


if __name__ == "__main__":
    unittest.main()
