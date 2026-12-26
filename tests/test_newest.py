"""The one rule for the newest figures held for a day (nemdata/src/newest.js): AEMO's final ones, else its next-morning
report's, else the live collector's, in every file the pages and the AI connection read. Run under Node on a small made-up
bucket, at five past midnight on 23 December 2026 (NEM time), when the builds' files stop at the 21st (flows at the 20th)."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

JS = r"""
import worker from "%(root)s/nemdata/src/index.js";
import { serveData } from "%(root)s/nemdata/src/index.js";
import { serveMcp } from "%(root)s/nemdata/src/mcp.js";
import * as N from "%(root)s/nemdata/src/newest.js";
const now = Date.parse("2026-12-22T14:07:00Z");   // 00:07 on the 23rd, NEM time
const arr = (n, f) => Array.from({ length: n }, (_, i) => f(i));
const FU = ["coal", "gas", "hydro", "wind", "solar", "battery", "other"];
const day = (d, extra) => ({ region: "SA1", date: d, price: arr(288, () => 50), demand: arr(288, () => 1000), net_imports: arr(288, () => 0), charging: arr(288, () => 0),
  output: Object.fromEntries(FU.map((f) => [f, arr(288, () => (f === "gas" ? 1000 : 0))])), rooftop_solar: null, notes: [], built_at: "b", ...extra });
// The 22nd as the live collector kept it: $100, $400 for three intervals, -$5 for one, the last interval not read yet; the mix
// every other interval.
const live = day("2026-12-22", { price: arr(288, (i) => (i === 287 ? null : i >= 210 && i < 213 ? 400 : i === 3 ? -5 : 100)), notes: undefined, built_at: undefined,
  output: Object.fromEntries(FU.map((f) => [f, arr(288, (i) => (i %% 2 ? null : f === "gas" ? 600 : f === "wind" ? 400 : 0))])), charging: arr(288, (i) => (i %% 2 ? null : -24)), label: "live", updated_at: "u" });
const link = (d) => ({ link: "V-SA", from: "VIC1", to: "SA1", date: d, flow: arr(288, (i) => (i < 144 ? 300 : -200)), export_limit: arr(288, (i) => (i < 72 ? 300 : 600)), import_limit: arr(288, () => -500),
  price_from: arr(288, () => 90), price_to: arr(288, () => 110), notes: ["n"] });
const days = arr(21, (i) => `2026-12-${String(i + 1).padStart(2, "0")}`), upTo = (n, v) => arr(31, (i) => (i < n ? v : null));
const objects = {
  "status.json": { built_at: "s", latest_day: "2026-12-21", latest_day_provisional: true },
  "index.json": { built_at: "i", regions: Object.fromEntries(["nsw", "qld", "sa", "tas", "vic"].map((r) => [r, { first: "2026-12-01", last: "2026-12-21", missing: [] }])),
    prices: Object.fromEntries(["nsw", "qld", "sa", "tas", "vic"].map((r) => [r, { first: "2026-12", last: "2026-12", missing: [] }])),
    links: { "v-sa": { id: "V-SA", from: "VIC1", to: "SA1", first: "2026-12-01", last: "2026-12-20", missing: [] } } },
  "day/sa/2026-12-20.json": day("2026-12-20", { provisional: false }), "day/sa/2026-12-21.json": day("2026-12-21", { provisional: true }),
  "price/sa/2026-12.json": { region: "SA1", month: "2026-12", first_day: "2026-12-01", days: 31, avg5: upTo(21, 50), max5: upTo(21, 60), min5: upTo(21, 40), weighted: upTo(21, 55), energy: upTo(21, 1000), below_0: upTo(21, 0), at_or_below_0: upTo(21, 0), built_at: "p" },
  "summary/sa/2026.json": { year: 2026, caps: [["2026-07-01", 23200]], dates: days, ...Object.fromEntries(["price_avg", "price_weighted", "price_high", "price_low", "price_energy", "below_0", "at_or_below_0", "demand_avg", "demand_max", "demand_mwh", "above_300", "at_cap"].map((k) => [k, days.map(() => 1)])),
    intervals: days.map(() => 288), output_intervals: days.map(() => 288), mwh: Object.fromEntries([...FU, "charging", "net_imports", "rooftop"].map((k) => [k, days.map(() => (k === "gas" ? 24000 : k === "rooftop" ? null : 0))])) },
  "summary/spikes/sa/2026.json": { level: 300, dates: ["2026-12-05"], highest: [500], intervals: [[[1, 500]]] },
  "summary/link/v-sa/2026.json": { link: "v-sa", from: "VIC1", to: "SA1", dates: days.slice(0, 20), ...Object.fromEntries(["intervals", "to_intervals", "from_intervals", "still_intervals", "mwh_to", "mwh_from", "max_to", "max_from", "at_limit_to", "at_limit_from", "held_to", "held_from"].map((k) => [k, days.slice(0, 20).map(() => (k === "intervals" ? 288 : 0))])) },
  "link/v-sa/2026-12-20.json": link("2026-12-20"),
  "live/link/v-sa/2026-12-21.json": link("2026-12-21"), "live/link/v-sa/2026-12-22.json": link("2026-12-22"),
};
for (const r of ["nsw", "qld", "sa", "tas", "vic"]) { objects[`live/day/${r}/2026-12-22.json`] = live; objects[`live/day/${r}/2026-12-21.json`] = day("2026-12-21", { price: arr(288, () => 999) }); }
objects["live/day/sa/2026-12-23.json"] = day("2026-12-23", { price: arr(288, (i) => (i < 1 ? 77 : null)) });
const asked = [];
const SITE = { async get(k) { asked.push(k); return k in objects ? { body: JSON.stringify(objects[k]), text: async () => JSON.stringify(objects[k]), httpEtag: '"e"' } : null; } };
const env = { SITE, ASSETS: { fetch: async () => new Response("x") } };
const get = async (p, headers = {}, method = "GET") => { const r = await serveData(new Request(`https://nemdata.test/data/${p}`, { headers, method }), env, `/data/${p}`, null, now);
  const text = await r.text(); let j = null; try { j = JSON.parse(text); } catch { j = null; } return { status: r.status, cache: r.headers.get("Cache-Control"), etag: r.headers.get("ETag"), j }; };
const out = { files: {} };
for (const p of ["status.json", "index.json", "day/sa/2026-12-20.json", "day/sa/2026-12-21.json", "day/sa/2026-12-22.json", "day/sa/2026-12-23.json", "day/sa/2026-10-01.json", "price/sa/2026-12.json", "price/sa/2026-10.json", "summary/sa/2026.json",
  "summary/spikes/sa/2026.json", "summary/link/v-sa/2026.json", "link/v-sa/2026-12-22.json", "link/v-sa/2026-12-20.json"]) out.files[p] = await get(p);
out.again = await get("day/sa/2026-12-22.json", { "If-None-Match": out.files["day/sa/2026-12-22.json"].etag });
out.head = await get("day/sa/2026-12-22.json", {}, "HEAD");
asked.length = 0; await get("day/sa/2020-01-01.json"); out.old = [...asked];
let id = 0;
const call = async (name, args) => { const note = {}; const r = await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" },
  body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name, arguments: args } }) }), env, now, note, null); const x = (await r.json()).result; return x.isError ? { error: x.structuredContent || JSON.parse(x.content[0].text) } : x.structuredContent; };
out.tools = {
  prices_5: await call("prices", { region: "sa", from: "2026-12-21", to: "2026-12-23" }), prices_daily: await call("prices", { region: "sa", from: "2026-12-20", to: "2026-12-22", detail: "daily" }),
  day: await call("day_on_the_grid", { region: "sa" }), mix: await call("fuel_mix", { region: "sa", from: "2026-12-22" }), mix_daily: await call("fuel_mix", { region: "sa", from: "2026-12-22", detail: "daily" }),
  spikes: await call("price_spikes", { region: "sa", from: "2026-12" }), flows: await call("power_flows", { link: "v-sa" }), flows_daily: await call("interconnector_flows", { link: "v-sa", from: "2026-12-20", to: "2026-12-22", detail: "daily" }),
  flows_5: await call("interconnector_flows", { link: "v-sa", from: "2026-12-22" }), final: await call("day_on_the_grid", { region: "sa", date: "2026-12-20" }), what: await call("whats_available", {}),
};
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node not on this machine")
class Newest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "t.mjs"
            f.write_text(JS.replace("%(root)s", str(ROOT)).replace("%%", "%"))
            r = subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout.strip().splitlines()[-1])
        cls.f = cls.r["files"]

    def j(self, p):
        self.assertEqual(self.f[p]["status"], 200, p)
        return self.f[p]["j"]

    def test_yesterday_is_on_hand_after_midnight(self):
        s = self.j("status.json")
        self.assertEqual((s["latest_day"], s["newest_day"]), ("2026-12-21", "2026-12-22"), "the daily update's own newest day still shows if it stops")
        ix = self.j("index.json")
        self.assertEqual({r["last"] for r in ix["regions"].values()}, {"2026-12-22"})
        self.assertEqual((ix["links"]["v-sa"]["last"], ix["links"]["v-sa"]["missing"]), ("2026-12-22", []))
        self.assertEqual(ix["first_figures"]["v-sa"], ["2026-12-21", "2026-12-22"])
        d = self.j("day/sa/2026-12-22.json")
        self.assertEqual((d["price"][211], d["first_figures"], d["provisional"], d["rooftop_solar"]), (400, True, True, None))
        self.assertIn("first figures", d["notes"][0])

    def test_final_figures_come_first(self):
        self.assertEqual(self.j("day/sa/2026-12-21.json")["price"][0], 50, "the morning report's, not the live collector's 999")
        self.assertNotIn("first_figures", self.j("day/sa/2026-12-20.json"))
        self.assertEqual(self.j("price/sa/2026-12.json")["avg5"][20], 50)

    def test_today_is_not_put_in(self):
        self.assertEqual(self.f["day/sa/2026-12-23.json"]["status"], 404, "still going: asked for as so far, from the live files")
        self.assertIsNone(self.j("price/sa/2026-12.json")["avg5"][22])

    def test_the_month_and_year_files(self):
        p = self.j("price/sa/2026-12.json")
        n = 287
        self.assertEqual((p["avg5"][21], p["max5"][21], p["min5"][21], p["weighted"][21], p["below_0"][21], p["first_figures"]),
                         (round((3 * 400 - 5 + (n - 4) * 100) / n, 2), 400, -5, None, 1, ["2026-12-22"]))
        y = self.j("summary/sa/2026.json")
        self.assertEqual((y["dates"][-1], y["intervals"][-1], y["above_300"][-1], y["price_weighted"][-1], y["at_cap"][-1]), ("2026-12-22", 287, 3, None, 0))
        self.assertEqual({k: y["mwh"][k][-1] for k in ("gas", "wind", "coal", "charging", "rooftop")}, {"gas": 14350, "wind": 9567, "coal": 0, "charging": 574, "rooftop": None},
                         "the readings' average over the time covered")
        self.assertEqual({len(v) for k, v in y.items() if isinstance(v, list) and k not in ("caps", "first_figures")}, {22})
        self.assertEqual(self.j("summary/spikes/sa/2026.json")["dates"], ["2026-12-05", "2026-12-22"])
        k = self.j("summary/link/v-sa/2026.json")
        self.assertEqual((k["dates"][-2:], k["mwh_to"][-1], k["mwh_from"][-1], k["at_limit_to"][-1]), (["2026-12-21", "2026-12-22"], 3600, 2400, 72))

    def test_kept_a_minute_and_checked_by_etag(self):
        self.assertEqual(self.f["day/sa/2026-12-22.json"]["cache"], "public, max-age=60")
        self.assertEqual((self.r["again"]["status"], self.r["head"]["status"], self.r["head"]["j"]), (304, 200, None))
        self.assertEqual(self.f["day/sa/2026-12-20.json"]["cache"], "public, max-age=300")
        self.assertEqual(self.r["old"], ["day/sa/2020-01-01.json"], "an older day costs nothing more")

    def test_every_tool_uses_it_and_says_so(self):
        t = self.r["tools"]
        for k, v in t.items():
            self.assertNotIn("error", v, k)
        self.assertEqual((t["what"]["answer"]["newest_complete_day"], t["what"]["answer"]["days_by_region"]["sa"]["last"]), ("2026-12-22", "2026-12-22"), "the list of what's on hand names the same newest day")
        first = lambda k: t[k]["data_version"].get("days_with_first_figures")  # noqa: E731
        p = t["prices_5"]["answer"]
        self.assertEqual([(d["date"], d["prices"][0], d.get("so_far")) for d in p["days"]], [("2026-12-21", 50, None), ("2026-12-22", 100, None), ("2026-12-23", 77, "00:05")])
        self.assertEqual(first("prices_5"), ["2026-12-21", "2026-12-22", "2026-12-23"])
        self.assertEqual([(r["period"], r["highest"], r.get("weighted_pending")) for r in t["prices_daily"]["answer"]["rows"]], [("2026-12-20", 60, None), ("2026-12-21", 60, None), ("2026-12-22", 400, ["2026-12-22"])])
        self.assertEqual((t["day"]["answer"]["date"], t["day"]["answer"]["live_so_far"], t["day"]["answer"]["energy_mwh"]["gas"]), ("2026-12-22", False, 14350))
        self.assertEqual((t["mix"]["answer"]["days"][0]["date"], t["mix_daily"]["answer"]["rows"][0]["energy_mwh"]["gas"]), ("2026-12-22", 14350))
        self.assertEqual([d["date"] for d in t["spikes"]["answer"]["days"]], ["2026-12-05", "2026-12-22"])
        self.assertEqual((t["flows"]["answer"]["date"], first("flows")), ("2026-12-22", ["2026-12-22"]))
        self.assertEqual([r["period"] for r in t["flows_daily"]["answer"]["rows"]], ["2026-12-20", "2026-12-21", "2026-12-22"])
        self.assertEqual(first("flows_daily"), ["2026-12-21", "2026-12-22"])
        self.assertEqual(len(t["flows_5"]["answer"]["days"][0]["intervals"]), 288)
        self.assertIsNone(first("final"), "a day with its final figures isn't named")
        self.assertIn("final figures", t["day"]["data_version"]["first_and_final"])

    def test_rooftop_solar_once_the_whole_day_is_out(self):
        """A newest day's rooftop solar counts once all 48 half hours are out, and the day is listed as a first estimate."""
        js = """
const N = await import(process.argv[1]), arr = (n, f) => Array.from({ length: n }, (_, i) => f(i)), at = Date.parse("2026-12-22T22:00:00Z");
const live = (roof) => ({ date: "2026-12-22", price: arr(288, () => 50), demand: arr(288, () => 1000), net_imports: arr(288, () => 0), output: { gas: arr(288, () => 1000) }, rooftop_solar: { mw: roof }, notes: [], built_at: "b" });
const year = { dates: ["2026-12-21"], caps: [["2026-07-01", 23200]], price_avg: [1], mwh: { gas: [1], rooftop: [5] }, rooftop_first_published: ["2026-12-21"] };
const get = async (r0, roof) => { const f = { [`live/day/${r0}/2026-12-22.json`]: live(roof) }; const r = await N.newest({ SITE: { get: async (k) => (f[k] ? { json: async () => f[k], text: async () => JSON.stringify(f[k]), httpEtag: "x" } : null) } }, `summary/${r0}/2026.json`, year, { now: at }); return [r.doc.dates, r.doc.mwh.rooftop, r.doc.rooftop_first_published]; };
console.log(JSON.stringify([await get("sa", arr(48, () => 10)), await get("qld", arr(48, (i) => (i < 47 ? 10 : null)))]));"""
        run = subprocess.run(["node", "--input-type=module", "-e", js, (ROOT / "nemdata/src/newest.js").as_uri()], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr[-1500:])
        days = ["2026-12-21", "2026-12-22"]
        self.assertEqual(json.loads(run.stdout), [[days, [5, 240], days], [days, [5, None], days[:1]]])


if __name__ == "__main__":
    unittest.main()
