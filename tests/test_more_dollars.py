"""The consumer price index file (scripts/display/more/dollars.py) and the tool that uses it (nemdata/src/more/todays_dollars.js)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from display import more  # noqa: E402
from display.more import dollars  # noqa: E402

NOW = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)


class Bucket:
    def __init__(self):
        self.m = {}

    def list(self, prefix=""):
        return {k: len(v) for k, v in self.m.items() if k.startswith(prefix)}

    def get_bytes(self, k):
        return self.m[k]

    def put_bytes(self, k, v):
        self.m[k] = v


def quarters(last="2026-Q3", first="2009-Q3"):
    out, q = {}, first
    while q <= last:
        out[q] = round(65 * 1.0068 ** len(out), 2)
        q = dollars.after(q)
    return out


def abs_csv(figures):
    head = "DATAFLOW,MEASURE: Measure,INDEX: Index,TSEST: Adjustment,REGION: Region,FREQ: Frequency,TIME_PERIOD: Time Period,OBS_VALUE"
    rows = [f"ABS:CPI_Q(1.0.0),1: Index Numbers,10001: All groups CPI,10: Original,50: Australia,Q: Quarterly,{q},{v}" for q, v in figures.items()]
    return "\n".join([head, "ABS:CPI_Q(1.0.0),2: Change,10001: All groups CPI,10: Original,50: Australia,Q: Quarterly,2026-Q3,1.3", *rows]) + "\n"


def rba_csv(figures):
    ends = {"1": "31/03", "2": "30/06", "3": "30/09", "4": "31/12"}
    rows = [f"{ends[q[-1]]}/{q[:4]},3.0,{v}" for q, v in figures.items()]
    return "\n".join(["G1 CONSUMER PRICE INFLATION", "Title,Year-ended inflation,Consumer price index", "", "Series ID,GCPIAGYP,GCPIAG", "30/06/1922,,1.93", *rows, "31/12/2026,,"]) + "\n"


class Index(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.b = Bucket()
        self.ctx = more.Context([], (0, 1), t.name, t.name, None, more.Site(self.b, dollars.PREFIX))

    def build(self, abs_says, rba_says, now=NOW):
        asked = []

        def fetch(url, accept=None):
            asked.append(url)
            says = abs_says if "abs.gov.au" in url else rba_says
            if isinstance(says, Exception):
                raise says
            return says
        with mock.patch.object(dollars, "fetch", fetch), mock.patch("builtins.print"):
            said = dollars.build(self.ctx, now)
        return said, len(asked), json.loads(self.b.m[dollars.KEY])

    def test_both_sources_give_the_same_file(self):
        q = quarters()
        _, asked, d = self.build(abs_csv(q), AssertionError("not asked"))
        self.assertEqual((asked, d["quarters"][0], d["newest_quarter"], len(d["index"]), d["index"][-1]), (1, "2009-Q3", "2026-Q3", 69, q["2026-Q3"]))
        self.b.m.clear()
        _, asked, r = self.build(dollars.Odd("HTTP 503"), rba_csv(q))
        self.assertEqual((asked, r["quarters"], r["index"]), (2, d["quarters"], d["index"]))
        self.assertIn("Reserve Bank", r["read_from"])

    def test_an_odd_answer_never_replaces_the_figures_held(self):
        self.build(abs_csv(quarters()), "")
        held = json.loads(self.b.m[dollars.KEY])
        gap, moved, short, future = quarters("2026-Q4"), {k: v * 1.01 for k, v in quarters("2026-Q4").items()}, quarters("2026-Q2"), quarters("2027-Q1")
        del gap["2015-Q2"]
        for odd in (gap, moved, short, future, {}, {**quarters("2026-Q3"), "2026-Q4": 200.0}):
            said, _, now = self.build(abs_csv(odd), "<html>not a table</html>")
            self.assertIn("kept", said)
            self.assertEqual({k: v for k, v in now.items() if k != "looked_at"}, {k: v for k, v in held.items() if k != "looked_at"})
        with self.assertRaises(RuntimeError), mock.patch("builtins.print"):   # three quarters on with nothing new: said loudly
            self.build("", "", NOW + timedelta(days=300))

    def test_a_new_quarter_is_added_and_looks_are_a_week_apart(self):
        self.build(abs_csv(quarters()), "")
        first = json.loads(self.b.m[dollars.KEY])
        with mock.patch.object(dollars, "build", side_effect=AssertionError("asked again too soon")):
            self.b.m[dollars.KEY] = json.dumps({**first, "looked_at": (datetime.now(timezone.utc) - timedelta(days=6)).isoformat()}).encode()
            self.assertIn("last looked", dollars.daily(self.ctx))
        _, _, same = self.build(abs_csv(quarters()), "", NOW + timedelta(days=8))
        self.assertEqual((same["built_at"], same["looked_at"][:10]), (first["built_at"], "2026-12-31"))
        _, _, d = self.build(abs_csv(quarters("2026-Q4")), "", NOW + timedelta(days=40))
        self.assertEqual((d["newest_quarter"], len(d["index"])), ("2026-Q4", 70))


JS = r"""
import { serveMcp } from "@/mcp.js";
const objects = JSON.parse(process.argv[2]), now = Date.parse("2026-12-23T02:00:00Z");
const env = { SITE: { async get(k) { return k in objects ? { text: async () => JSON.stringify(objects[k]), body: "" } : null; }, async head(k) { return k in objects ? {} : null; } } };
let id = 0;
const call = async (name, args) => { const c = (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name, arguments: args } }) }), env, now, {}, null)).json()).result; return c.structuredContent || JSON.parse(c.content[0].text); };
const T = "prices_in_todays_dollars", out = {};
out.year = await call(T, { region: "sa" }); out.calendar = await call(T, { region: "SA,vic", detail: "calendar_year" }); out.quarter = await call(T, { region: "sa", detail: "quarter", from: "2026-05" });
out.month = await call(T, { detail: "month" }); out.last = await call(T, { detail: "month", page: 6 });
out.prices = await call("prices", { region: "sa", from: "2025-07", to: "2026-06", detail: "monthly" });
out.err = [];
for (const a of [{ region: "wa" }, { from: "2025-13" }, { from: "2026-02", to: "2026-01" }, { to: "2009-05" }, { from: "2027-01" }, { detail: "month", page: 7 }]) out.err.push((await call(T, a)).error);
delete objects["dollars/cpi.json"];
out.none = (await call(T, {})).error;
process.stdout.write(JSON.stringify(out));
"""


def monthly(months, newest):
    """A made-up region: each month 30 days, 1,000 MWh at $50 and an average of $40; June 2026 has 3,000 MWh at $90."""
    n = len(months)
    price, energy = [9000 if m == "2026-06" else 5000 for m in months], [30000 if m == "2026-06" else 10000 for m in months]
    return {"newest_complete_day": newest, "months": months, "days": [30] * n, "highest": [100.0] * n, "lowest": [-5.0] * n, "below_0": [1] * n, "counted_days": [30] * n,
            "pending": {}, "exact": {"weighted_energy": [p * e for p, e in zip(price, energy)], "energy": energy, "average": [4000 * 30] * n}}


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Tool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        months = [f"{y}-{m:02d}" for y in range(2009, 2027) for m in range(1, 13) if "2009-07" <= f"{y}-{m:02d}" <= "2026-12"]
        q = dict.fromkeys(quarters(), 80.0) | {"2026-Q1": 90.0, "2026-Q2": 96.0, "2026-Q3": 100.0}
        december = {"first_day": "2026-12-01", "days": 22, "avg5": [40.0] * 22, "max5": [100.0] * 22, "min5": [0.0] * 22, "weighted": [50.0] * 22, "energy": [100.0] * 22, "below_0": [0] * 22}
        objects = {"status.json": {"latest_day": "2026-12-22"}, "version.json": {"version": "1"},
                   "dollars/cpi.json": {"quarters": list(q), "index": list(q.values()), "newest_quarter": "2026-Q3", "source": dollars.CREDIT, "read_from": dollars.READ_FROM["rba"]}}
        for r in ("nsw", "qld", "sa", "tas", "vic"):
            objects[f"monthly/{r}.json"] = monthly(months, "2026-12-22")
            objects[f"price/{r}/2026-12.json"] = december
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f), json.dumps(objects)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def test_each_month_is_converted_with_its_own_quarter(self):
        a = self.r["year"]["answer"]
        self.assertEqual((len(a["rows"]), a["pages"], a["from"], a["to"]), (18, 1, "2009-07-01", "2026-12-22"))
        self.assertEqual(a["dollars_of"], "September quarter 2026 (2026-Q3), the newest quarter of the consumer price index on hand")
        self.assertIn("Australian Bureau of Statistics, Consumer Price Index, Australia", a["inflation_source"])
        self.assertIn("Reserve Bank of Australia's statistical table G1", a["inflation_source"])
        y = {x["period"]: x for x in a["rows"]}
        self.assertEqual((y["2009-10"]["weighted"], y["2009-10"]["weighted_todays_dollars"], y["2009-10"]["consumer_prices_since"]), (50, 62.5, 1.25))
        # 2025-26: six months at 80, three at 90, April and May at 96 and June (three times the energy, $90) at 96.
        real = (6 * 50 / 0.8 + 3 * 50 / 0.9 + 2 * 50 / 0.96 + 3 * 90 / 0.96) / 14
        self.assertEqual((y["2025-26"]["weighted"], y["2025-26"]["weighted_todays_dollars"]), (round((11 * 50 + 3 * 90) / 14, 2), round(real, 2)))
        self.assertEqual(y["2025-26"]["average_todays_dollars"], round(40 * (6 / 0.8 + 3 / 0.9 + 3 / 0.96) / 12, 2))
        self.assertNotIn("part_of_period", y["2025-26"])
        was = self.r["prices"]["answer"]["whole_period"][0]
        self.assertEqual((y["2025-26"]["weighted"], y["2025-26"]["average"]), (was["weighted"], was["average"]))
        self.assertIn("our calculation", self.r["year"]["note"])

    def test_quarters_not_published_yet_stay_as_they_were(self):
        a = self.r["quarter"]["answer"]
        self.assertEqual([(x["period"], x.get("part_of_period", False)) for x in a["rows"]], [("2026-Q2", True), ("2026-Q3", False), ("2026-Q4", True)])
        self.assertEqual((a["quarters_without_an_index_yet"], a["rows"][-1]["weighted"], a["rows"][-1]["weighted_todays_dollars"]), (["2026-Q4"], 50, 50))
        self.assertNotIn("quarters_without_an_index_yet", self.r["month"]["answer"])

    def test_pages_regions_and_errors(self):
        c = self.r["calendar"]["answer"]["rows"]
        self.assertEqual([(x["period"], x["region"]) for x in c[:3]], [("2009", "South Australia"), ("2009", "Victoria"), ("2010", "South Australia")])
        self.assertTrue(c[0]["part_of_period"] and c[-1]["part_of_period"] and "part_of_period" not in c[2])
        m, last = self.r["month"]["answer"], self.r["last"]["answer"]
        self.assertEqual((len(m["rows"]), m["pages"], m["next_page"], len(last["rows"]), last["next_page"]), (200, 6, 2, 50, None))
        for said, wants in zip(self.r["err"], ("Unknown region", "YYYY-MM", "from is after to", "No prices", "No prices", "There are 6 pages")):
            self.assertIn(wants, said)
        self.assertIn("isn't on hand", self.r["none"])


if __name__ == "__main__":
    unittest.main()
