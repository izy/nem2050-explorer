"""The MCP server's emissions_of_power_used (nemdata/src/more/emissions_used.js), run under Node on a made-up bucket at 9:07 am on
23 December 2026 (NEM time). The states' figures are simple enough to work out by hand:

  Victoria makes 1,000 t from 1,000 MWh and sends 200 MWh to New South Wales and 100 MWh to Tasmania, so it uses 700 MWh and 700 t.
  New South Wales makes 500 t from 800 MWh: with Victoria's 200 t in 200 MWh, 700 t in 1,000 MWh (0.7). It sends 100 MWh on to
  Queensland over two interconnectors, so it uses 900 MWh and 630 t, 180 t of them (nine tenths of 200) from Victoria.
  Queensland makes 300 t from 300 MWh and takes in 70 t with those 100 MWh: 370 t in 400 MWh.
  Tasmania makes nothing from 500 MWh and takes in 100 t with 100 MWh. South Australia, with no flows, makes and uses 20 t in 200 MWh."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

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
  // The second day has output for half its intervals only.
  objects[`summary/emissions/${r}/2026.json`] = { dates: D, coal_t: [24, 12, 24, 24].map((h) => h * t), gas_t: fill(4, 0), other_t: fill(4, 0), sent_out_mwh: [24, 12, 24, 24].map((h) => h * mw), intervals: [288, 144, 288, 288] };
}
for (const [k, [from, to, mw]] of Object.entries(FLOW)) {
  D.forEach((d) => { if (!(k === "v-sa" && d === D[2])) objects[`link/${k}/${d}.json`] = { link: k, from, to, date: d, flow: fill(288, mw) }; });
  const days = k === "v-sa" ? [D[0], D[1], D[3]] : D;   // the third day has no figures for one interconnector
  objects[`summary/link/${k}/2026.json`] = { from, to, dates: days, intervals: days.map(() => 288), mwh_to: days.map(() => 24 * Math.max(mw, 0)), mwh_from: days.map(() => 24 * Math.max(-mw, 0)) };
}
const asked = [], env = { SITE: { async get(k) { asked.push(k); return k in objects ? { text: async () => JSON.stringify(objects[k]) } : null; }, async head(k) { return k in objects ? {} : null; } } };
let id = 0;
const call = async (args) => { const c = (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name: "emissions_of_power_used", arguments: args } }) }), env, now, {}, null)).json()).result; return c.structuredContent || JSON.parse(c.content[0].text); };
const out = {};
out.day = await call({ from: D[0] }); asked.length = 0; out.two = await call({ from: "2026-12", region: "Tasmania" }); out.files = asked.filter((k) => k.startsWith("link/")).length;
out.gap = await call({ from: D[2] }); out.began = await call({ from: D[3] });
out.daily = await call({ from: "2026-12", detail: "daily" }); out.monthly = await call({ from: "2026-12", detail: "monthly", region: "nsw, vic" });
out.long = await call({ from: "2010-12", to: "2026-12", detail: "monthly" }); out.last = await call({ from: "2010-12", to: "2026-12", detail: "monthly", page: 9 });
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
        half = a["rows"][6]   # output for half the day: the flows are counted for the same half
        self.assertEqual((half["used"]["emissions_t"], half["used"]["mwh"], half["days_lacking_unit_output"]), (12 * 630, 12 * 900, ["2026-12-02"]))
        m = self.r["monthly"]["answer"]
        self.assertEqual([(x["period"], x["region"], x["days"], x["used"]["emissions_t"]) for x in m["rows"]], [("2026-12", "New South Wales", 2, 36 * 630), ("2026-12", "Victoria", 2, 36 * 700)])
        self.assertEqual([x["used"] for x in m["whole_period"]], [x["used"] for x in m["rows"]])

    def test_a_long_period(self):
        first, last = self.r["long"]["answer"], self.r["last"]["answer"]
        self.assertEqual((first["pages"], first["next_page"], first["rows"], first["whole_period"]), (9, 2, [], None))
        self.assertIn("3 calendar years", first["whole_period_note"])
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
        self.assertIn("No emissions figures", e[6])


if __name__ == "__main__":
    unittest.main()
