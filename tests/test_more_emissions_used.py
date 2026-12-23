"""The MCP server's emissions_of_power_used (nemdata/src/more/emissions_used.js), run under Node on a made-up bucket at 9:07 am on
23 December 2026 (NEM time). The states' figures are simple enough to work out by hand:

  Victoria makes 1,000 t from 1,000 MWh and sends 200 MWh to New South Wales and 100 MWh to Tasmania, so it uses 700 MWh and 700 t.
  New South Wales makes 500 t from 800 MWh: with Victoria's 200 t in 200 MWh, 700 t in 1,000 MWh (0.7). It sends 100 MWh on to
  Queensland over two interconnectors, so it uses 900 MWh and 630 t, 180 t of them (nine tenths of 200) from Victoria.
  Queensland makes 300 t from 300 MWh and takes in 70 t with those 100 MWh: 370 t in 400 MWh.
  Tasmania makes nothing from 500 MWh and takes in 100 t with 100 MWh. South Australia, with no flows, makes and uses 20 t in 200 MWh."""
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from display import build  # noqa: E402
from display.more import used  # noqa: E402

JS = r"""
import { serveMcp } from "@/mcp.js";
import { usedByState } from "@/more/emissions_used.js";
const now = Date.parse("2026-12-22T23:07:00Z"), fill = (n, v) => Array(n).fill(v), M = 31 * 288;
const MADE = { nsw: [500, 800], qld: [300, 300], sa: [20, 200], tas: [0, 500], vic: [1000, 1000] };
const FLOW = { "n-q-mnsp1": ["NSW1", "QLD1", 40], "nsw1-qld1": ["NSW1", "QLD1", 60], "t-v-mnsp1": ["TAS1", "VIC1", -100], "v-sa": ["VIC1", "SA1", 0], "vic1-nsw1": ["VIC1", "NSW1", 200] };
const D = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"], link = (from, to, first) => ({ from, to, first, last: "2026-12-04", missing: [] });
const objects = { "status.json": { latest_day: "2026-12-04" }, "version.json": { version: "1" },
  "index.json": { links: { ...Object.fromEntries(Object.entries(FLOW).map(([k, [a, b]]) => [k, link(a, b, "2009-07-01")])), "nsw1-sa1": link("NSW1", "SA1", "2026-12-04") } } };
for (const [r, [t, mw]] of Object.entries(MADE)) {
  const sent = fill(M, mw); if (r === "qld") sent[1] = null;   // no reading in the first day's second interval
  objects[`emissions/${r}/2026-12.json`] = { region: r, coal: fill(M, t), gas: fill(M, 0), other: fill(M, 0), sent_out_mw: sent, factors_from: "2026-11" };
}
// The days' figures as scripts/display/more/used.py writes them: the second day has figures for half its intervals only, and the last two have none.
const USED = { nsw: [630, 180, 900], qld: [370, 70, 400], sa: [20, 0, 200], tas: [100, 100, 600], vic: [700, 0, 700] }, two = (v) => [24 * v, 12 * v];
objects["summary/used/2026.json"] = { year: 2026, dates: [D[0], D[1]], intervals: [288, 144], states: Object.fromEntries(Object.entries(USED).map(([r, [t, i, mwh]]) =>
  [r, { used_t: two(t), from_imports_t: two(i), used_mwh: two(mwh), made_t: two(MADE[r][0]), sent_out_mwh: two(MADE[r][1]) }])) };
for (const [k, [from, to, mw]] of Object.entries(FLOW)) {
  D.forEach((d) => { if (!(k === "v-sa" && d === D[2])) objects[`link/${k}/${d}.json`] = { link: k, from, to, date: d, flow: fill(288, mw) }; });
}
const asked = [], env = { SITE: { async get(k) { asked.push(k); return k in objects ? { text: async () => JSON.stringify(objects[k]) } : null; }, async head(k) { return k in objects ? {} : null; } } };
let id = 0;
const call = async (args) => { const c = (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name: "emissions_of_power_used", arguments: args } }) }), env, now, {}, null)).json()).result; return c.structuredContent || JSON.parse(c.content[0].text); };
const out = {};
out.day = await call({ from: D[0] }); asked.length = 0; out.two = await call({ from: "2026-12", region: "Tasmania" }); out.files = asked.filter((k) => k.startsWith("link/")).length;
out.gap = await call({ from: D[2] }); out.began = await call({ from: D[3] });
out.daily = await call({ from: "2026-12", detail: "daily" }); out.monthly = await call({ from: "2026-12", detail: "monthly", region: "nsw, vic" });
out.long = await call({ from: "2010-12", to: "2026-12", detail: "monthly" }); out.last = await call({ from: "2010-12", to: "2026-12", detail: "monthly", page: 5 });
// Power going round: 1 sends to 2, 2 to 3 and 3 back to 1; and a state that sends out more than it was supplied.
out.loop = usedByState([100, 0, 60], [100, 50, 100], [[0, 30, 0], [0, 0, 20], [10, 0, 0]]);
out.roof = usedByState([50, 100], [100, 100], [[0, 150], [0, 0]]);
out.empty = usedByState([0, 10], [0, 10], [[0, 0], [0, 0]]);
out.err = [];
for (const a of [{}, { from: "2026-12", region: "WA" }, { from: "2010-11" }, { from: "2026-12-23" }, { from: "yesterday" }, { from: D[0], page: 2 }, { from: D[2], detail: "daily" }]) out.err.push((await call(a)).error);
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class EmissionsUsed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    HOURLY = {"New South Wales": (630, 180, 900, 0.7, 0.625), "Queensland": (370, 70, 400, 0.925, 1), "South Australia": (20, 0, 200, 0.1, 0.1),
              "Tasmania": (100, 100, 600, 0.167, 0), "Victoria": (700, 0, 700, 1, 1)}

    def test_every_five_minutes(self):
        a = self.r["day"]["answer"]
        self.assertEqual((a["pages"], a["next_page"], [d["region"] for d in a["days"]]), (1, None, list(self.HOURLY)))
        self.assertEqual(a["interval_columns"], ["interval_ending", "used_t_an_hour", "from_imports_t_an_hour", "used_mw", "used_intensity", "made_intensity"])
        for d in a["days"]:
            self.assertEqual(len(d["intervals"]), 288)
            self.assertEqual(d["intervals"][0], ["00:05", *self.HOURLY[d["region"]]])
            self.assertEqual(d["intervals"][-1][0], "24:00")
            # One state's missing reading leaves that interval without an answer for all five; what a state made still shows.
            own = None if d["region"] == "Queensland" else self.HOURLY[d["region"]][4]
            self.assertEqual(d["intervals"][1], ["00:10", None, None, None, None, own])
            self.assertEqual(d["intervals_with_figures"], 287)
        # The five states' emissions of power used are what all the power stations made.
        total = lambda k: sum(d["day_total"][k]["emissions_t"] for d in a["days"])  # noqa: E731
        self.assertAlmostEqual(total("used"), 1820 * 287 / 12, delta=3)
        self.assertAlmostEqual(total("used"), total("made"), delta=3)
        self.assertTrue(self.r["day"]["note"].startswith("These are estimates"))
        self.assertLessEqual(set(a["interval_columns"]), set(self.r["day"]["definitions"]))

    def test_pages_and_days_without_figures(self):
        a = self.r["two"]["answer"]
        self.assertEqual(([d["date"] for d in a["days"]], a["pages"], a["next_page"], self.r["files"]), (["2026-12-01", "2026-12-02"], 2, 2, 10))
        self.assertEqual((self.r["gap"]["answer"]["days"], self.r["gap"]["answer"]["days_without_figures"]), ([], ["2026-12-03"]))
        self.assertEqual(self.r["began"]["answer"]["days_without_figures"], ["2026-12-04"])   # an interconnector that has begun, with no file

    def test_daily_and_monthly(self):
        a = self.r["daily"]["answer"]
        self.assertEqual(sorted({x["period"] for x in a["rows"]}), ["2026-12-01", "2026-12-02"])
        for x in a["rows"][:5]:
            t, imported, mwh, used, made = self.HOURLY[x["region"]]
            self.assertEqual(x["used"], {"emissions_t": 24 * t, "from_imports_t": 24 * imported, "mwh": 24 * mwh, "intensity": used})
            self.assertEqual(x["made"]["intensity"], made)
        self.assertEqual((a["rows"][5]["region"], a["rows"][5]["used"]["emissions_t"], a["rows"][5]["made"]["emissions_t"], a["rows"][5]["used"]["from_imports_t"]), ("the NEM", 24 * 1820, 24 * 1820, 0))
        half = a["rows"][6]   # figures for half the day
        self.assertEqual((half["used"]["emissions_t"], half["used"]["mwh"], half["days_with_some_intervals_missing"]), (12 * 630, 12 * 900, ["2026-12-02"]))
        m = self.r["monthly"]["answer"]
        self.assertEqual([(x["period"], x["region"], x["days"], x["used"]["emissions_t"]) for x in m["rows"]], [("2026-12", "New South Wales", 2, 36 * 630), ("2026-12", "Victoria", 2, 36 * 700)])
        self.assertEqual([x["used"] for x in m["whole_period"]], [x["used"] for x in m["rows"]])

    def test_a_long_period(self):
        first, last = self.r["long"]["answer"], self.r["last"]["answer"]
        self.assertEqual((first["pages"], first["next_page"], first["rows"], first["to"]), (5, 2, [], "2026-12-02"))
        self.assertEqual([x["used"]["emissions_t"] for x in first["whole_period"]], [36 * x[0] for x in self.HOURLY.values()] + [36 * 1820])
        self.assertEqual((last["next_page"], len(last["rows"])), (None, 6))

    def test_the_sums(self):
        loop = self.r["loop"]
        self.assertAlmostEqual(sum(x["tonnes"] for x in loop), 160)
        self.assertAlmostEqual(sum(x["mwh"] for x in loop), 250)
        # x1 = (100 + 10 x3) / 110, x2 = 30 x1 / 80, x3 = (60 + 20 x2) / 120
        x1, x2, x3 = (x["tonnes"] / x["mwh"] for x in loop)
        self.assertAlmostEqual(110 * x1, 100 + 10 * x3)
        self.assertAlmostEqual(80 * x2, 30 * x1)
        self.assertAlmostEqual(120 * x3, 60 + 20 * x2)
        roof = self.r["roof"]   # 150 sent out of 100 made: 50 t go with it, and nothing is left to use
        self.assertEqual([round(x["tonnes"], 6) for x in roof], [0, 150])
        self.assertEqual([round(x["mwh"], 6) for x in roof], [0, 250])
        self.assertEqual(self.r["empty"][0], {"tonnes": 0, "imported": 0, "mwh": 0})

    def test_questions_it_cannot_answer(self):
        e = self.r["err"]
        self.assertIn("Missing from", e[0])
        self.assertIn('Unknown region "WA"', e[1])
        self.assertIn("days run from 1 December 2010 to the newest complete day (2026-12-04)", e[2])
        self.assertIn("days run from 1 December 2010", e[3])
        self.assertIn("YYYY-MM-DD", e[4])
        self.assertIn("There is 1 page", e[5])
        self.assertIn("Daily and monthly figures run to 2026-12-02", e[6])


class UsedFiles(unittest.TestCase):
    """The yearly file (scripts/display/more/used.py) from the same made-up figures."""

    def setUp(self):
        flow = {"n-q-mnsp1": ("NSW1", "QLD1", 40), "nsw1-qld1": ("NSW1", "QLD1", 60), "t-v-mnsp1": ("TAS1", "VIC1", -100), "v-sa": ("VIC1", "SA1", 0), "vic1-nsw1": ("VIC1", "NSW1", 200)}
        made = {"nsw": (500, 800), "qld": (300, 300), "sa": (20, 200), "tas": (0, 500), "vic": (1000, 1000)}
        days = [f"2026-12-{d:02}" for d in range(1, 5)]
        links = {k: {"from": a, "to": b, "first": "2009-07-01"} for k, (a, b, _) in flow.items()} | {"nsw1-sa1": {"from": "NSW1", "to": "SA1", "first": days[3]}}
        self.files = {"status.json": {"latest_day": days[3]}, "index.json": {"links": links}}
        for r, (t, mw) in made.items():
            sent = [float(mw)] * (31 * 288)
            if r == "qld":
                sent[1] = None
            self.files[f"emissions/{r}/2026-12.json"] = {"coal": [t] * (31 * 288), "gas": [0] * (31 * 288), "other": [0] * (31 * 288), "sent_out_mw": sent}
        for k, (_, _, mw) in flow.items():
            for d in days:
                if (k, d) != ("v-sa", days[2]):   # the third day has no figures for one interconnector
                    self.files[f"link/{k}/{d}.json"] = {"flow": [mw] * (144 if d == days[1] else 288)}
        self.put = {}

    def test_days_added_up(self):
        site = type("Site", (), {"get": lambda _, k: self.files.get(k), "put": lambda _, k, doc: self.put.update({k: doc})})()
        with redirect_stdout(io.StringIO()):
            said = used.daily(type("Ctx", (), {"site": site})())
        self.assertIn("2026: 2 days", said)
        doc = self.put["summary/used/2026.json"]
        self.assertTrue(build.SITE_KEYS.match("summary/used/2026.json"))
        self.assertEqual((doc["dates"], doc["intervals"]), (["2026-12-01", "2026-12-02"], [287, 144]))   # a missing reading, and half a day of flows
        for r, (name, (t, imported, mwh, _, _)) in zip(used.STATES, EmissionsUsed.HOURLY.items()):
            s = doc["states"][r]
            for k, v in (("used_t", t), ("from_imports_t", imported), ("used_mwh", mwh)):
                self.assertAlmostEqual(s[k][0], v * 287 / 12, delta=0.01, msg=f"{name} {k}")
                self.assertAlmostEqual(s[k][1], v * 12, delta=0.01, msg=f"{name} {k}")
        self.assertAlmostEqual(sum(doc["states"][r]["used_t"][0] for r in used.STATES), sum(doc["states"][r]["made_t"][0] for r in used.STATES), delta=0.05)

    def test_the_newest_days_flows_as_first_collected(self):
        self.files["live/link/v-sa/2026-12-03.json"] = {"flow": [0] * 288}
        site = type("Site", (), {"get": lambda _, k: self.files.get(k), "put": lambda _, k, doc: self.put.update({k: doc})})()
        with redirect_stdout(io.StringIO()):
            used.daily(type("Ctx", (), {"site": site})())
        self.assertEqual(self.put["summary/used/2026.json"]["dates"], ["2026-12-01", "2026-12-02", "2026-12-03"])

    def test_the_same_sums_as_the_tool(self):
        import numpy as np

        made, sent = np.array([[100, 0, 60], [0, 10, 0]], float), np.array([[100, 50, 100], [0, 10, 0]], float)
        flows = np.array([[[0, 30, 0], [0, 0, 20], [10, 0, 0]], np.zeros((3, 3))])
        t, _, mwh = used.used_by_state(made, sent, flows)
        x1, x2, x3 = t[0] / mwh[0]
        self.assertAlmostEqual(110 * x1, 100 + 10 * x3)
        self.assertAlmostEqual(80 * x2, 30 * x1)
        self.assertAlmostEqual(120 * x3, 60 + 20 * x2)
        self.assertEqual((t[1].tolist(), mwh[1].tolist()), ([0, 10, 0], [0, 10, 0]))


if __name__ == "__main__":
    unittest.main()
