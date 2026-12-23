"""Records: the files (scripts/display/more/records.py) from made-up yearly and day files, and the MCP server's tool that
gives them (nemdata/src/more/records.js), run under Node."""
import copy
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from display import build, more  # noqa: E402
from display.more import records  # noqa: E402

NOW = datetime(2026, 1, 4, 22, tzinfo=timezone.utc)
DAYS = ["2025-12-29", "2025-12-30", "2025-12-31", "2026-01-01", "2026-01-02", "2026-01-03"]
FUELS = ("coal", "gas", "hydro", "wind", "solar", "battery", "other")

JS = r"""
import { readFileSync } from "node:fs";
import { serveMcp } from "@/mcp.js";
const objects = JSON.parse(readFileSync(process.argv[2], "utf8")), out = {};
const env = { SITE: { async get(k) { return k in objects ? { text: async () => JSON.stringify(objects[k]) } : null; }, async head() { return null; } } };
let id = 0;
const call = async (args) => JSON.parse((await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name: "records", arguments: args } }) }), env, Date.parse("2026-01-04T22:00:00Z"), {}, null)).json()).result.content[0].text);
out.all = await call({}); out.nem = await call({ region: "the NEM" }); out.sa = await call({ region: "South Australia", about: "prices" });
out.bad = [(await call({ region: "wa" })).error, (await call({ region: "nem", about: "prices" })).error];
for (const k of Object.keys(objects)) if (k.startsWith("records/")) delete objects[k];
out.none = (await call({ region: "vic" })).error;
process.stdout.write(JSON.stringify(out));
"""


class Bucket:
    """The public bucket: day d of DAYS has figures that rise by the day; South Australia has no coal or hydro."""

    def __init__(self):
        self.m = {}
        for r in build.REGIONS.values():
            sa = r == "sa"
            for y in range(2009, 2027):
                dates = [d for d in DAYS if d[:4] == str(y)]
                n = [DAYS.index(d) for d in dates]
                self.put(f"summary/{r}/{y}.json", {"dates": dates, "price_weighted": [50.0 + (k == 3) * 100 for k in n], "price_high": [300.0 if k in (2, 4) else 100.0 for k in n],
                                                   "price_low": [-1000.0 if k in (1, 3) else 5.0 for k in n], "below_0": [k * 12 for k in n], "output_intervals": [280 if k == 3 else 288 for k in n],
                                                   "mwh": {"coal": [0 if sa else 100 - k for k in n], "gas": [50 for _ in n], "hydro": [0 if sa else 10 for _ in n], "wind": [20 + 10 * k for k in n],
                                                           "solar": [10 for _ in n], "battery": [5 for _ in n], "other": [0 for _ in n], "rooftop": [None if k == 5 else 10 for k in n], "net_imports": [-7 * k for k in n]}})
            for k, d in enumerate(DAYS):
                self.put(f"day/{r}/{d}.json", {"price": [(300.0 if k in (2, 4) else -1000.0 if k in (1, 3) else 5.0) if i == 10 + k else 50.0 for i in range(288)],
                                               "demand": [1000.0 + k * 10 if i == 215 else 500.0 - k if i == 50 else 700.0 for i in range(288)],
                                               "output": {f: [None if k == 3 and i < 8 else 100.0 + k if f == "wind" and i == 5 else 0.0 if sa and f == "hydro" else 20.0 for i in range(288)] for f in FUELS},
                                               "rooftop_solar": None if k == 5 else {"mw": [30.0 + k if i == 23 else 0.0 for i in range(48)]}, "provisional": False})
        self.put("status.json", {"latest_day": DAYS[-2]})

    def put(self, k, doc):
        self.m[k] = json.dumps(doc).encode()

    def get_bytes(self, k):
        return self.m[k]

    def put_bytes(self, k, v):
        self.m[k] = v

    def list(self, prefix=""):
        return {k: len(v) for k, v in self.m.items() if k.startswith(prefix)}


class Records(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.first = records.FIRST_DAY
        records.FIRST_DAY = "2025-12-01"   # not fifteen years of empty days
        cls.b = Bucket()
        with redirect_stdout(io.StringIO()):
            cls.said = records.make(cls.ctx(cls.b), True, NOW)
        cls.get = staticmethod(lambda r, b=cls.b: json.loads(b.m[f"records/{r}.json"]))

    @classmethod
    def ctx(cls, b, *words):
        return more.Context(list(words), (0, 1), cls.tmp.name, cls.tmp.name, None, more.Site(b, records.PREFIX))

    @classmethod
    def tearDownClass(cls):
        records.FIRST_DAY = cls.first
        cls.tmp.cleanup()

    def test_a_days_records(self):
        v = self.get("vic")
        r = v["records"]
        self.assertEqual((v["to"], v["years"]), ("2026-01-02", ["2024", "2025", "2026"]))
        self.assertEqual((r["price_day_highest"]["value"], r["price_day_highest"]["date"], r["price_day_highest"]["previous"]), (150.0, "2026-01-01", {"value": 50.0, "date": "2025-12-29"}))
        self.assertEqual((r["price_highest"]["date"], r["price_highest"]["time"], r["price_highest"]["days_at_it"]), ("2025-12-31", "01:05", 2), "the first day at a price, and how many reached it")
        self.assertEqual((r["price_lowest"]["value"], r["price_lowest"]["date"], r["price_lowest"]["time"]), (-1000.0, "2025-12-30", "01:00"))
        self.assertEqual((r["wind_day"]["value"], r["wind_day"]["previous"], r["wind_day"]["broken"]), (60, {"value": 40, "date": "2025-12-31"}, {"2024": 0, "2025": 2, "2026": 1}), "a day with a gap doesn't count, nor does the first day as a break")
        self.assertEqual((r["coal_day_least"]["value"], r["exports_day"]["value"]), (96, -28))
        self.assertEqual(r["renewable_share_day"]["value"], round(100 * (10 + 60 + 10 + 10) / (96 + 50 + 90), 1), "batteries are left out")
        s = self.get("sa")["records"]
        self.assertNotIn("coal_day_least", s)
        self.assertNotIn("hydro_day", s)
        self.assertNotIn("hydro_interval", s)

    def test_one_interval_and_the_nem(self):
        r, nem = self.get("vic")["records"], self.get("nsw")["nem"]
        self.assertEqual({k: r["demand_highest"][k] for k in ("value", "date", "time", "since", "previous")},
                         {"value": 1040.0, "date": "2026-01-02", "time": "18:00", "since": "2025-12-29", "previous": {"value": 1030.0, "date": "2026-01-01", "time": "18:00"}})
        self.assertEqual((r["demand_lowest"]["value"], r["wind_interval"]["previous"]["date"], r["rooftop_half_hour"]["time"]), (496.0, "2025-12-31", "12:00"), "the gap on 1 January held the most wind")
        self.assertEqual((nem["demand_highest"]["value"], nem["wind_day"]["value"], nem["hydro_day"]["value"]), (5200.0, 300, 40))
        self.assertNotIn("price_highest", nem)
        self.assertNotIn("nem", self.get("vic"))

    def test_each_morning(self):
        b = copy.deepcopy(self.b)
        with redirect_stdout(io.StringIO()):
            records.make(self.ctx(b), False, NOW)
        self.assertEqual(b.m, self.b.m, "the same again, from the kept steps and the last 45 days")
        # A new day from AEMO's next-morning report alone counts for prices and demand, not for output, and not rooftop solar (none yet).
        b.put("status.json", {"latest_day": DAYS[-1]})
        for r in build.REGIONS.values():
            doc = json.loads(b.m[f"day/{r}/{DAYS[-1]}.json"])
            b.put(f"day/{r}/{DAYS[-1]}.json", {**doc, "provisional": True, "provisional_note": build.PROVISIONAL_NOTE})
        with redirect_stdout(io.StringIO()):
            said = records.daily(self.ctx(b))
        r = self.get("vic", b)["records"]
        self.assertEqual((r["demand_highest"]["value"], r["wind_day"]["value"], r["wind_day"]["to"], r["wind_interval"]["value"], r["below_0_most"]["value"]), (1050.0, 60, "2026-01-02", 104.0, 60))
        self.assertIn("not output on 1 early days", said)
        # Once every unit's readings are in, it does.
        for g in build.REGIONS.values():
            b.put(f"day/{g}/{DAYS[-1]}.json", {**json.loads(b.m[f"day/{g}/{DAYS[-1]}.json"]), "provisional_note": build.WHOLE_UNITS_NOTE})
        with redirect_stdout(io.StringIO()):
            records.daily(self.ctx(b))
        r = self.get("vic", b)["records"]
        self.assertEqual((r["wind_day"]["value"], r["wind_interval"]["value"], r["rooftop_day"]["to"]), (70, 105.0, "2026-01-02"))

    def test_the_words(self):
        with self.assertRaises(SystemExit):
            records.run(self.ctx(self.b))

    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_the_tool(self):
        f, data = Path(self.tmp.name) / "t.mjs", Path(self.tmp.name) / "objects.json"
        f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
        data.write_text(json.dumps({k: json.loads(v) for k, v in self.b.m.items() if k.startswith("records/")}))
        r = subprocess.run(["node", str(f), str(data)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        out = json.loads(r.stdout)
        a = out["all"]["answer"]
        self.assertEqual((a["to"], [x["region"] for x in a["regions"]]), ("2026-01-02", ["New South Wales", "Queensland", "South Australia", "Tasmania", "Victoria", "the NEM"]))
        rows = {x["record"]: x for x in a["regions"][4]["records"]}
        self.assertEqual(rows["Highest demand in a 5-minute interval"], {"record": "Highest demand in a 5-minute interval", "unit": "MW", "value": 1040, "date": "2026-01-02", "interval_ending": "18:00",
                         "previous": {"value": 1030, "date": "2026-01-01", "interval_ending": "18:00"}, "times_broken": {"2024": 0, "2025": 2, "2026": 2}, "since": "2025-12-29"})
        self.assertEqual((rows["Most time with the price below $0 in a day"]["value"], rows["Most power sent to other states in a day (net)"]["value"]), (4, 28))
        self.assertEqual([x["region"] for x in out["nem"]["answer"]["regions"]], ["the NEM"])
        self.assertEqual({x["unit"] for x in out["sa"]["answer"]["regions"][0]["records"]}, {"$/MWh", "hours"})
        self.assertIn("not of all time", out["all"]["note"])
        self.assertIn("Unknown region", out["bad"][0])
        self.assertIn("each state's own", out["bad"][1])
        self.assertIn("aren't on hand", out["none"])


if __name__ == "__main__":
    unittest.main()
