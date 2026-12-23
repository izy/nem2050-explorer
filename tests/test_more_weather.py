"""The temperature files (scripts/display/more/weather.py) and the tool that uses them (nemdata/src/more/temperature.js)."""
import json
import shutil
import subprocess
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
        self.assertIn("stopped after 0 of 5 cities, HTTP 429", self.at(now + timedelta(days=1), refuse, weather.daily))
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


JS = r"""
import { serveMcp } from "@/mcp.js";
const objects = JSON.parse(process.argv[2]), now = Date.parse("2026-12-23T02:00:00Z");
const env = { SITE: { async get(k) { return k in objects ? { text: async () => JSON.stringify(objects[k]), body: "" } : null; }, async head(k) { return k in objects ? {} : null; } } };
let id = 0;
const call = async (args) => { const c = (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name: "temperature", arguments: args } }) }), env, now, {}, null)).json()).result; return c.structuredContent || JSON.parse(c.content[0].text); };
const out = {};
out.hourly = await call({ from: "2026-12-20", to: "2026-12-23" }); out.old = await call({ region: "Adelaide", from: "2010-10-31" }); out.pages = await call({ region: "sa,vic", from: "2010-10", page: 3 });
out.daily = await call({ region: "sa", from: "2026-12-19", to: "2026-12-22", detail: "daily" });
out.heat = await call({ region: "sa", from: "2026-12", detail: "by_temperature" }); out.wide = await call({ region: "sa,vic", from: "2026-12", detail: "by_temperature", step: 20 });
out.err = [];
for (const a of [{}, { region: "wa", from: "2026-12" }, { from: "2009-01", to: "2009-06" }, { from: "2026-12-23" }, { from: "2026", detail: "daily" }, { from: "2026-12", step: 5 }, { from: "2026-12", detail: "by_temperature", step: 0 }, { from: "2010-01", to: "2026-12", detail: "by_temperature" }, { from: "2026-12", page: 40 }, { from: "2026-12", detail: "by_temperature", page: 2 }]) out.err.push((await call(a)).error);
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Tool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def year(region, first, tops, early=()):
            got = {(first + timedelta(days=i)).isoformat(): [top - 10 + h / 10 for h in range(23)] + [top] for i, top in enumerate(tops)}
            return weather.document(region, first.year, got, set(early), "2026-12-23T00:00:00+00:00")
        tops = [24.9, 25, *[27.0] * 17, 40, 41.5]   # 1 to 21 December: the 22nd isn't in yet
        demand = [1000, 1200, *[1300] * 17, 2900.5, 3100, 1500]
        objects = {"status.json": {"latest_day": "2026-12-22"}, "version.json": {"version": "1"}, "bids/price/sa/2010-10.json": {"price": [50 + i // 288 for i in range(31 * 288)]},
                   "weather/sa/2010.json": year("sa", date(2010, 10, 30), [20, 21, 22])}
        for r in ("nsw", "qld", "sa", "tas", "vic"):
            objects[f"weather/{r}/2026.json"] = year(r, date(2026, 12, 1), tops, ["2026-12-20", "2026-12-21"])
            objects[f"summary/{r}/2026.json"] = {"dates": [f"2026-12-{d:02d}" for d in range(1, 23)], "demand_max": demand, "demand_avg": [v - 500 for v in demand], "price_avg": [50.0] * 19 + [100.0, 5000.0, 60.0]}
            for d in (20, 21, 22):
                objects[f"day/{r}/2026-12-{d}.json"] = {"date": f"2026-12-{d}", "price": [float(i // 12) for i in range(288)], "demand": [None if i == 0 else 1000 + i if i <= 210 else 900 for i in range(288)],
                                                        "rooftop_solar": {"mw": [None if i < 2 else 10 * i for i in range(48)]}}
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f), json.dumps(objects)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def test_hourly_rows_side_by_side(self):
        a = self.r["hourly"]["answer"]
        self.assertEqual((a["from"], a["to"], a["pages"], len(a["days"]), a["days"][0]["region"], a["cities"]["Tasmania"]), ("2026-12-20", "2026-12-22", 1, 15, "New South Wales", "Hobart"))
        h = a["days"][0]["hours"]
        self.assertEqual(h[0], {"hour_ending": "01:00", "temperature": 30, "demand": 1006, "price": 0, "rooftop_solar": None})   # an interval with no demand is left out
        self.assertEqual((h[23]["hour_ending"], h[23]["temperature"], h[23]["price"], h[23]["rooftop_solar"]), ("24:00", 40, 23, 465))
        self.assertEqual({x["temperature"] for x in a["days"][-1]["hours"]}, {None})
        self.assertEqual((a["temperatures_run_to"], a["provisional_temperature_days"]), ("2026-12-21", ["2026-12-20", "2026-12-21"]))
        self.assertEqual((a["days"][0]["temperatures_from"], a["days"][-1]["temperatures_from"]), ("IFS (provisional)", None))
        self.assertIn("Open-Meteo.com", a["weather_credit"])
        self.assertIn("doesn't show what moved", self.r["hourly"]["note"])
        old = self.r["old"]["answer"]["days"][0]   # before the day files: prices only
        self.assertEqual((old["hours"][0]["temperature"], old["hours"][0]["demand"], old["hours"][0]["price"]), (11, None, 80))
        p = self.r["pages"]["answer"]
        self.assertEqual((p["pages"], p["next_page"], p["days"][0]["date"], len(p["days"])), (3, None, "2010-10-23", 18))

    def test_daily_rows(self):
        d = self.r["daily"]["answer"]["days"]
        self.assertEqual(d[1], {"date": "2026-12-20", "region": "South Australia", "highest_temperature": 40, "lowest_temperature": 30, "temperatures_from": "IFS (provisional)",
                                "peak_demand": {"value": 1210, "interval_ending": "17:35"}, "average_price": 100})
        self.assertEqual((d[0]["temperatures_from"], d[0]["peak_demand"]), ("ERA5", {"value": 1300, "interval_ending": None}))   # no day file: the summary's peak
        self.assertEqual((d[3]["highest_temperature"], d[3]["average_price"]), (None, 60))

    def test_days_grouped_by_temperature(self):
        a = self.r["heat"]["answer"]
        g = a["groups"]
        self.assertEqual([(x["highest_temperature"], x["days"]) for x in g], [("20 to under 25", 1), ("25 to under 30", 18), ("40 to under 45", 2)])
        self.assertEqual((g[2]["average_peak_demand"], g[2]["average_price"], g[2]["middle_price"], g[2]["largest_peak_demand"]), (3000.3, 2550, 2550, {"value": 3100, "date": "2026-12-21"}))
        self.assertEqual((g[1]["average_peak_demand"], g[1]["average_demand"], a["days_left_out"]), (1294.4, 794.4, [{"region": "South Australia", "days": 1}]))
        self.assertEqual([(x["region"], x["highest_temperature"], x["days"]) for x in self.r["wide"]["answer"]["groups"]],
                         [(r, b, n) for r in ("South Australia", "Victoria") for b, n in (("20 to under 40", 19), ("40 to under 60", 2))])

    def test_errors_a_person_can_fix(self):
        for said, wants in zip(self.r["err"], ("Missing from", "Unknown region", "1 July 2009", "newest complete day", "YYYY-MM", "step goes with", "1 to 20", "one region at a time", "ask for page 1 to", "There is 1 page")):
            self.assertIn(wants, said)


if __name__ == "__main__":
    unittest.main()
