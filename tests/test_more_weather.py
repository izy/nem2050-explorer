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


def archive(to):
    """Open-Meteo's archive, with hours to the end of a day."""
    asked = []

    def fetch(region, first, last):
        asked.append((region, str(first), str(last)))
        slots = [(first + timedelta(days=i), h) for i in range((last - first).days + 1) for h in range(24)]
        return {"utc_offset_seconds": 36000, "hourly_units": {"time": "iso8601"}, "hourly": {"time": [f"{d}T{h:02d}:00" for d, h in slots],
                "temperature_2m": [temp(d, h) if d <= to else None for d, h in slots]}}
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
        # 7:20 am on 3 January in Brisbane is 2 January by UTC; the reanalysis runs to the end of 28 December, so whole days to the 27th.
        f = archive(date(2026, 12, 28))
        said = self.at(datetime(2027, 1, 2, 21, 20, tzinfo=timezone.utc), f, weather.run, "2025-2027", "sa", "vic")
        self.assertEqual(said, "to 2026-12-27")
        self.assertEqual(f.asked, [("sa", "2025-01-01", "2027-01-02"), ("vic", "2025-01-01", "2027-01-02"), ("sa", "2026-12-28", "2027-01-02"), ("vic", "2026-12-28", "2027-01-02")])
        d25, d26 = self.doc("sa/2025"), self.doc("sa/2026")
        self.assertEqual((d25["first_day"], d25["days"], len(d25["hourly"]), d25["place"], d25["model"]), ("2025-01-01", 365, 8760, "Parafield, north of Adelaide", "era5"))
        # The first value of a day is 01:00 and the last 24:00, the next day's 00:00.
        self.assertEqual((d25["hourly"][0], d25["hourly"][23]), (temp(date(2025, 1, 1), 1), temp(date(2025, 1, 2), 0)))
        self.assertEqual((d25["highest"][0], d25["lowest"][0]), (temp(date(2025, 1, 1), 23), temp(date(2025, 1, 1), 1)))
        self.assertEqual((d26["last_day"], "weather/sa/2027.json" in self.b.m), ("2026-12-27", False))
        # Days on, it has caught up into the new year: both years' files are written, and nothing already held is asked for again.
        f = archive(date(2027, 1, 3))
        self.assertEqual(self.at(datetime(2027, 1, 8, 21, 20, tzinfo=timezone.utc), f, lambda ctx: weather.daily(ctx, ("sa", "vic"))), "to 2027-01-02")
        self.assertEqual(f.asked[0], ("sa", "2026-12-28", "2027-01-08"))
        self.assertEqual((self.doc("sa/2026")["days"], self.doc("sa/2027")["first_day"], self.doc("sa/2027")["last_day"]), (365, "2027-01-01", "2027-01-02"))
        self.assertEqual(self.doc("sa/2026")["hourly"][-1], temp(date(2027, 1, 1), 0))

    def test_files_from_another_place_or_model_are_never_added_to(self):
        now = datetime(2026, 12, 23, 21, 20, tzinfo=timezone.utc)
        self.at(now, archive(date(2026, 12, 18)), weather.run, "2026-2026", "sa")
        held = self.doc("sa/2026")
        for change in ({"model": "era5_seamless"}, {"latitude": -34.9285}):
            self.b.m["weather/sa/2026.json"] = json.dumps({**held, **change}).encode()
            self.assertIn("another place or model", self.at(now + timedelta(days=3), archive(date(2026, 12, 21)), lambda ctx: weather.daily(ctx, ("sa",))))
            self.assertEqual(self.doc("sa/2026")["last_day"], held["last_day"])

    def test_an_error_stops_everything_and_keeps_what_is_held(self):
        now = datetime(2026, 12, 23, 21, 20, tzinfo=timezone.utc)
        self.at(now, archive(date(2026, 12, 18)), weather.run, "2026-2026")
        held, asked = dict(self.b.m), []
        self.assertEqual(sorted(held), [f"weather/{r}/2026.json" for r in ("nsw", "qld", "sa", "tas", "vic")])

        def refuse(*a):
            asked.append(a)
            raise weather.Stop("HTTP 429")
        self.assertIn("stopped after 0 of 5 cities, HTTP 429", self.at(now + timedelta(days=1), refuse, weather.daily))
        self.assertEqual((len(asked), self.b.m), (1, held))
        with self.assertRaises(RuntimeError):
            self.at(now + timedelta(days=20), refuse, weather.daily)

    def test_a_connection_that_never_answers_is_tried_once_more_and_a_refusal_never(self):
        import io
        import urllib.error
        for faults, asked, said in (([TimeoutError()], 2, None), ([urllib.error.URLError(TimeoutError())] * 2, 2, "no answer"), ([urllib.error.HTTPError("u", 429, "", {}, io.BytesIO(b"limit"))], 1, "429"),
                                    ([ConnectionRefusedError()], 1, "no answer")):
            calls = []

            def urlopen(req, timeout):
                calls.append(req)
                if len(calls) <= len(faults):
                    raise faults[len(calls) - 1]
                return io.BytesIO(b"{}")
            with mock.patch.object(weather.urllib.request, "urlopen", urlopen), mock.patch.object(weather.time, "sleep"), mock.patch("builtins.print"):
                if said:
                    with self.assertRaisesRegex(weather.Stop, said):
                        weather.ask("q", 1)
                else:
                    self.assertEqual(weather.ask("q", 1), {})
            self.assertEqual(len(calls), asked)

    def test_look_compare_prints_each_places_error_and_writes_nothing(self):
        asked, lines = [], []

        def ask(query, timeout):
            q = dict(x.split("=") for x in query.split("&"))
            first, last = date.fromisoformat(q["start_date"]), date.fromisoformat(q["end_date"])
            times = [(first + timedelta(days=i)).isoformat() for i in range((last - first).days + 1)]
            asked.append(q["latitude"].count(",") + 1)
            values = {"era5": 20.0, "ecmwf_ifs": 21.5}
            models = q["models"].split(",")
            return [{"daily": {"time": times, **{"temperature_2m_max" + (f"_{m}" if len(models) > 1 else ""): [values[m]] * len(times) for m in models}}} for _ in range(asked[-1])]
        with mock.patch.object(weather, "ask", ask), mock.patch.object(weather.time, "sleep"), mock.patch("builtins.print", lambda *a, **k: lines.append(a[0])):
            weather.run(self.ctx("look", "compare"))
        text = "\n".join(lines)
        self.assertEqual((self.b.m, asked, len(lines)), ({}, [8, 8, 8, 8, 16], 5 + 16))
        self.assertIn("2019 -4.0  2020 -3.5  2019-01-31 -19.6", text)
        self.assertIn("avg 2013 20.0", text)
        self.assertIn("60 days: +1.5 on average, +1.5 to +1.5", text)

    def test_an_answer_of_another_shape_is_refused(self):
        first = date(2026, 1, 1)
        good = archive(first)("sa", first, first)
        self.assertEqual(len(weather.hours(good, first, first)), 24)
        for bad in ({}, {**good, "utc_offset_seconds": 0}, {**good, "hourly": {"time": good["hourly"]["time"][:5], "temperature_2m": [1] * 5}},
                    {**good, "hourly": {**good["hourly"], "temperature_2m": [99] * 24}}):
            with self.assertRaises(weather.Stop):
                weather.hours(bad, first, first)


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
const held = objects["weather/sa/2026.json"]; objects["weather/sa/2026.json"] = { ...held, place: undefined }; out.earlier = await call({ region: "sa", from: "2026-12-20", detail: "daily" }); objects["weather/sa/2026.json"] = held;
out.err = [];
for (const a of [{}, { region: "wa", from: "2026-12" }, { from: "2009-01", to: "2009-06" }, { from: "2026-12-23" }, { from: "2026-13", detail: "daily" }, { from: "2026-12", step: 5 }, { from: "2026-12", detail: "by_temperature", step: 0 }, { from: "2010-01", to: "2026-12", detail: "by_temperature" }, { from: "2026-12", page: 40 }, { from: "2026-12", detail: "by_temperature", page: 2 }]) out.err.push((await call(a)).error);
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Tool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def year(region, first, tops):
            got = {(first + timedelta(days=i)).isoformat(): [top - 10 + h / 10 for h in range(23)] + [top] for i, top in enumerate(tops)}
            return weather.document(region, first.year, got, "2026-12-23T00:00:00+00:00")
        tops = [24.9, 25, *[27.0] * 17, 40, 41.5]   # 1 to 21 December: the 22nd isn't in yet
        demand = [1000, 1200, *[1300] * 17, 2900.5, 3100, 1500]
        objects = {"status.json": {"latest_day": "2026-12-22"}, "version.json": {"version": "1"}, "bids/price/sa/2010-10.json": {"price": [50 + i // 288 for i in range(31 * 288)]},
                   "weather/sa/2010.json": year("sa", date(2010, 10, 30), [20, 21, 22])}
        for r in ("nsw", "qld", "sa", "tas", "vic"):
            objects[f"weather/{r}/2026.json"] = year(r, date(2026, 12, 1), tops)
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
        self.assertEqual((a["from"], a["to"], a["pages"], len(a["days"]), a["days"][0]["region"], a["cities"]["Tasmania"]), ("2026-12-20", "2026-12-22", 1, 15, "New South Wales", "Hobart Airport"))
        h = a["days"][0]["hours"]
        self.assertEqual(h[0], {"hour_ending": "01:00", "temperature": 30, "demand": 1006, "price": 0, "rooftop_solar": None})   # an interval with no demand is left out
        self.assertEqual((h[23]["hour_ending"], h[23]["temperature"], h[23]["price"], h[23]["rooftop_solar"]), ("24:00", 40, 23, 465))
        self.assertEqual({x["temperature"] for x in a["days"][-1]["hours"]}, {None})
        self.assertEqual(a["temperatures_run_to"], "2026-12-21")
        self.assertIn("Open-Meteo.com", a["weather_credit"])
        self.assertIn("doesn't show what moved", self.r["hourly"]["note"])
        old = self.r["old"]["answer"]["days"][0]   # before the day files: prices only
        self.assertEqual((old["hours"][0]["temperature"], old["hours"][0]["demand"], old["hours"][0]["price"]), (11, None, 80))
        p = self.r["pages"]["answer"]
        self.assertEqual((p["pages"], p["next_page"], p["days"][0]["date"], len(p["days"])), (3, None, "2010-10-23", 18))

    def test_daily_rows(self):
        d = self.r["daily"]["answer"]["days"]
        self.assertEqual(d[1], {"date": "2026-12-20", "region": "South Australia", "highest_temperature": 40, "lowest_temperature": 30,
                                "peak_demand": {"value": 1210, "interval_ending": "17:35"}, "average_price": 100})
        self.assertEqual(d[0]["peak_demand"], {"value": 1300, "interval_ending": None})   # no day file: the summary's peak
        self.assertEqual((d[3]["highest_temperature"], d[3]["average_price"]), (None, 60))

    def test_a_file_from_an_earlier_build_is_passed_over(self):
        a = self.r["earlier"]["answer"]
        self.assertEqual((a["days"][0]["highest_temperature"], a["days"][0]["average_price"], a["temperatures"], a["cities"]), (None, 100, "none on hand for this period", {}))

    def test_days_grouped_by_temperature(self):
        a = self.r["heat"]["answer"]
        g = a["groups"]
        self.assertEqual([(x["highest_temperature"], x["days"]) for x in g], [("20 to under 25", 1), ("25 to under 30", 18), ("40 to under 45", 2)])
        self.assertEqual((g[2]["average_peak_demand"], g[2]["average_price"], g[2]["middle_price"], g[2]["largest_peak_demand"]), (3000.3, 2550, 2550, {"value": 3100, "date": "2026-12-21"}))
        self.assertEqual((g[1]["average_peak_demand"], g[1]["average_demand"], a["days_left_out"]), (1294.4, 794.4, [{"region": "South Australia", "days": 1}]))
        self.assertEqual([(x["region"], x["highest_temperature"], x["days"]) for x in self.r["wide"]["answer"]["groups"]],
                         [(r, b, n) for r in ("South Australia", "Victoria") for b, n in (("20 to under 40", 19), ("40 to under 60", 2))])

    def test_errors_a_person_can_fix(self):
        for said, wants in zip(self.r["err"], ("Missing from", "Unknown region", "1 July 2009", "temperatures run from 1 July 2009 to", "YYYY-MM", "step goes with", "1 to 20", "one region at a time", "ask for page 1 to", "There is 1 page")):
            self.assertIn(wants, said)


if __name__ == "__main__":
    unittest.main()
