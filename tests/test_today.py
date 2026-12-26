"""Today's figures as everything reads them (nemdata/src/today.js): each interval the collectors' reading, the live panel's where
they have none, and the panel's alone while the off switch is set or anything goes wrong on the collectors' side. Run under Node
on a made-up bucket, at 9:07 am on 23 December 2026 (NEM time)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

JS = r"""
import { serveData } from "@/index.js";
import { serveMcp } from "@/mcp.js";
import { forget } from "@/cache.js";
import * as T from "@/today.js";
import { readings } from "@/newest.js";
const now = Date.parse("2026-12-22T23:07:00Z"), D = "2026-12-23";
const arr = (f) => Array.from({ length: 288 }, (_, i) => f(i)), FU = ["coal", "gas", "hydro", "wind", "solar", "battery", "other"], RE = ["nsw", "qld", "sa", "tas", "vic"];
const UP = 108;   // intervals so far: to 9:00 am
// The panel: every price but the fifth, output every other interval (100 MW of gas); the collectors: every interval from the
// 48th, 101 MW, one missed.
const panel = (r) => ({ region: `${r.toUpperCase()}1`, date: D, time: "NEM time", interval_minutes: 5, first_interval_end: `${D}T00:05`, price: arr((i) => (i < UP && i !== 4 ? 50 : null)), demand: arr((i) => (i < UP ? 1000 : null)),
  net_imports: arr((i) => (i < UP ? 10 : null)), output: Object.fromEntries(FU.map((f) => [f, arr((i) => (i < UP && i % 2 === 0 ? (f === "gas" ? 100 : 0) : null))])), charging: arr((i) => (i < UP && i % 2 === 0 ? -5 : null)), label: "panel", updated_at: "2026-12-22T23:02:00Z" });
const doc = T.blankDay(D), ours = (i) => i >= 48 && i < UP + 1 && i !== 60;
for (let i = 0; i < 288; i += 1) if (ours(i)) {
  T.putDispatch(doc, i, { regions: Object.fromEntries(RE.map((r) => [r, { price: 51.004, demand: 1001, net_imports: 11 }])), links: { "v-sa": [120.04, 500, -400] } });
  T.putScada(doc, i, Object.fromEntries(RE.map((r) => [r, { ...Object.fromEntries(FU.map((f) => [f, f === "gas" ? 101 : 0])), charging: -6 }])));
}
doc.updated_at = "2026-12-22T23:03:00Z";
// Rooftop solar to 8:30 am: 0 to 5:00 am, 600 MW after; South Australia's 7:00 am only from the satellite, its 7:30 am missed.
const roof = T.blankRoof(D);
for (let k = 0; k < 17; k += 1) T.putRoof(roof, k, { type: "measurement", regions: Object.fromEntries(RE.filter((r) => r !== "sa" || (k !== 13 && k !== 14)).map((r) => [r, k < 10 ? 0 : 600.04])) });
T.putRoof(roof, 13, { type: "satellite", regions: { sa: 590 } });
const link = { link: "V-SA", from: "VIC1", to: "SA1", date: D, flow: arr((i) => (i < UP ? 100 : null)), export_limit: arr(() => 400), import_limit: arr(() => -300), price_from: arr(() => 49), price_to: arr(() => 48), notes: ["n"], label: "l", live: true };
const base = { ...Object.fromEntries(RE.map((r) => [`live/day/${r}/${D}.json`, panel(r)])), [`live/link/v-sa/${D}.json`]: link, [T.dayKey(D)]: doc, [T.roofKey(D)]: roof,
  "index.json": { regions: Object.fromEntries(RE.map((r) => [r, { first: "2026-12-01", last: "2026-12-22", missing: [] }])), prices: Object.fromEntries(RE.map((r) => [r, { first: "2026-12", last: "2026-12", missing: [] }])), links: { "v-sa": { id: "V-SA", from: "VIC1", to: "SA1", first: "2026-12-01", last: "2026-12-22", missing: [] } } },
  "status.json": { latest_day: "2026-12-22" }, "live/status.json": { checked_at: "2026-12-22T23:02:00Z" },
  "live/now.json": { price_demand: { interval: `${D}T09:05`, regions: {} }, mix: { interval: `${D}T08:55`, regions: { nsw: { gas: 100 } }, units_left_out: 3 } } };
const env = (objects, broken = {}) => { forget(); return { SITE: { async get(k) { if (broken.get && k.startsWith("_collect/")) throw new Error("no"); return k in objects ? { text: async () => (typeof objects[k] === "string" ? objects[k] : JSON.stringify(objects[k])), body: typeof objects[k] === "string" ? objects[k] : JSON.stringify(objects[k]) } : null; }, async head(k) { return k in objects ? {} : null; } } }; };
const get = async (e, p, method = "GET") => { const r = await serveData(new Request(`https://nemdata.test/data/${p}`, { method }), e, `/data/${p}`, null, now); const t = await r.text(); return { status: r.status, cache: r.headers.get("Cache-Control"), cors: r.headers.get("Access-Control-Allow-Origin"), j: t ? (t[0] === "{" ? JSON.parse(t) : t) : null }; };
const out = {}, e = env(base);
out.sa = await get(e, `live/day/sa/${D}.json`);
out.head = await get(e, `live/day/sa/${D}.json`, "HEAD");
out.link = (await get(e, `live/link/v-sa/${D}.json`)).j;
out.now = (await get(e, "live/now.json")).j.mix;
out.none = (await get(e, "live/day/sa/2026-12-20.json")).status;
out.hidden = (await get(e, `${T.dayKey(D)}`)).status;
let id = 0;
const call = async (x, name, args) => (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name, arguments: args } }) }), x, now, {}, null)).json()).result.structuredContent;
out.mix = (await call(e, "fuel_mix", { region: "sa", from: D })).answer.days[0].intervals;
out.day = (await call(e, "day_on_the_grid", { region: "sa", date: D })).answer;
out.prices = (await call(e, "prices", { region: "sa", from: D })).answer.days[0];
out.flows = (await call(e, "power_flows", { link: "v-sa", date: D })).answer;
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
{ const o = { ...base }; delete o[T.roofKey(D)]; const no = env(o); out.noroof = [(await get(no, `live/day/sa/${D}.json`)).j, (await call(no, "day_on_the_grid", { region: "sa", date: D })).answer]; }
{ const o = env({ ...base, [T.roofKey(D)]: "{\"meas" }); out.tornroof = (await get(o, `live/day/sa/${D}.json`)).j; }
{ // The next day at 0:20 am: the last hour not out yet; and at 1:10 am, all in.
  const full = (n) => { const r = T.blankRoof(D); for (let k = 0; k < n; k += 1) T.putRoof(r, k, { type: "measurement", regions: Object.fromEntries(RE.map((x) => [x, 10])) }); return r; };
  const day = T.blankDay(D); for (let i = 0; i < 288; i += 1) { T.putDispatch(day, i, { regions: Object.fromEntries(RE.map((r) => [r, { price: 50, demand: 1000, net_imports: 0 }])), links: {} }); T.putScada(day, i, Object.fromEntries(RE.map((r) => [r, { ...Object.fromEntries(FU.map((f) => [f, f === "gas" ? 100 : 0])), charging: 0 }]))); }
  const year = { dates: ["2026-12-22"], caps: [], mwh: { gas: [1], rooftop: [5] } };
  out.after = [];
  for (const n of [46, 48]) { const x = env({ ...base, [T.dayKey(D)]: day, [T.roofKey(D)]: full(n), "summary/sa/2026.json": year }), at = Date.parse("2026-12-23T14:20:00Z");
    const f = async (p) => (await serveData(new Request(`https://nemdata.test/data/${p}`), x, `/data/${p}`, null, at)).json();
    const d = await f(`day/sa/${D}.json`), y = await f("summary/sa/2026.json"); out.after.push([d.rooftop_solar.mw.filter((v) => v != null).length, d.notes, y.mwh.rooftop]); }
}
{ const off = env({ ...base, [T.PRESENT]: "{}" }); out.off = [same((await get(off, `live/day/sa/${D}.json`)).j, panel("sa")), same((await get(off, `live/link/v-sa/${D}.json`)).j, link), (await get(off, "live/now.json")).j.mix.interval, (await call(off, "day_on_the_grid", { region: "sa", date: D })).answer.notes]; }
{ const bad = env(base, { get: true }); out.bad = [same((await get(bad, `live/day/sa/${D}.json`)).j, panel("sa")), (await get(bad, "live/now.json")).j.mix.interval]; }
{ const torn = env({ ...base, [T.dayKey(D)]: "{\"regions\":" }); out.torn = same((await get(torn, `live/day/sa/${D}.json`)).j, panel("sa")); }
{ const o = { ...base }; delete o[`live/day/sa/${D}.json`]; delete o[`live/link/v-sa/${D}.json`]; const only = env(o); out.only = [(await get(only, `live/day/sa/${D}.json`)).j, (await get(only, `live/link/v-sa/${D}.json`)).j]; }
out.readings = [readings({ gas: arr((i) => (i % 2 ? null : 1)) }, 5), readings({ gas: arr((i) => (i === 3 ? 1 : null)) }, 9), readings({ gas: arr(() => 1) }, 3)];
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Today(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def test_each_interval_is_the_collectors_else_the_panels(self):
        sa = self.r["sa"]
        self.assertEqual((sa["status"], sa["cache"], sa["cors"]), (200, "no-store", "*"))
        d = sa["j"]
        self.assertEqual([d["price"][i] for i in (3, 4, 48, 60, 108, 109)], [50, None, 51, 50, 51, None], "the panel's, neither, ours, the panel's where ours was missed, ours a run ahead, not yet")
        self.assertEqual([d["output"]["gas"][i] for i in (0, 1, 48, 49, 60, 61)], [100, None, 101, 101, 100, 101])
        self.assertEqual((d["demand"][50], d["net_imports"][50], d["charging"][49], d["output_minutes"], d["updated_at"]), (1001, 11, -6, 5, "2026-12-22T23:03:00Z"))
        self.assertEqual((self.r["head"]["status"], self.r["head"]["j"], self.r["none"], self.r["hidden"]), (200, None, 404, 404))

    def test_interconnectors_and_the_mix_right_now(self):
        k = self.r["link"]
        self.assertEqual([(k["flow"][i], k["export_limit"][i], k["price_from"][i], k["price_to"][i]) for i in (0, 50)], [(100, 400, 49, 48), (120, 500, 51, 51)])
        self.assertEqual((k["link"], k["from"], k["live"], k["notes"]), ("V-SA", "VIC1", True, ["n"]))
        self.assertEqual((self.r["now"]["interval"], self.r["now"]["regions"]["nsw"]["gas"], self.r["now"]["units_left_out"]), ("2026-12-23T09:05", 101, 3), "newer than the panel's 08:55")

    def test_the_ai_connection_reads_the_same(self):
        d = self.r["day"]
        self.assertEqual(d["live_so_far"], "to 09:05, as AEMO first publishes it")
        self.assertEqual(d["energy_mwh"]["gas"], round((48 * 100 + 60 * 101 + 100) / 12, 1), "each interval counted once: the panel's ten-minute readings stand for two")
        self.assertFalse([n for n in d.get("notes", []) if "every 10 minutes" in n])
        self.assertEqual((self.r["prices"]["prices"][50], self.r["prices"]["so_far"]), (51, "09:05"))
        self.assertEqual(self.r["flows"]["intervals"][50]["flow"], 120)

    def test_the_off_switch_puts_the_panels_back(self):
        a, b, mix, notes = self.r["off"]
        self.assertEqual((a, b, mix), (True, True, "2026-12-23T08:55"))
        self.assertTrue([n for n in notes if "every 10 minutes" in n])

    def test_a_fault_on_the_collectors_side_leaves_the_panels(self):
        self.assertEqual((self.r["bad"], self.r["torn"]), ([True, "2026-12-23T08:55"], True))

    def test_rooftop_solar_as_far_as_aemo_has_estimated_it(self):
        d = self.r["sa"]["j"]
        r = d["rooftop_solar"]
        self.assertEqual(([r["mw"][i] for i in (0, 9, 10, 13, 14, 16, 17)], r["to"], r["interval_minutes"]), ([0, 0, 600, 590, None, 600, None], "2026-12-23T08:30", 30),
                         "the measurement-based figure, else the satellite one; missed and not out yet are null, never zero")
        self.assertIn("rooftop solar", d["label"])
        a = self.r["day"]
        self.assertEqual(a["energy_mwh"]["rooftop"], round((5 * 600 + 590) / 2, 1))
        known = 102 - 6   # intervals to 8:30 am with an estimate
        gas = sum(100 if i < 48 or i == 60 else 101 for i in range(102) if i // 6 != 14)
        self.assertEqual(a["share_of_generation_pct"]["rooftop"], round(100 * (5 * 600 + 590) * 6 / ((5 * 600 + 590) * 6 + gas), 1), f"of the {known} intervals with both")
        self.assertTrue([n for n in a["notes"] if "to 08:30 so far" in n])
        self.assertEqual([self.r["mix"][i]["rooftop"] for i in (0, 60, 88, 101, 102)], [0, 600, None, 600, None])
        day, tool = self.r["noroof"]
        self.assertIsNone(day["rooftop_solar"])
        self.assertIn("without rooftop solar", day["label"])
        self.assertTrue([n for n in tool["notes"] if "isn't on hand yet" in n])
        self.assertNotIn("rooftop", tool["energy_mwh"])
        self.assertEqual((self.r["tornroof"]["rooftop_solar"], self.r["tornroof"]["price"][48]), (None, 51), "a fault leaves only rooftop solar out")

    def test_rooftop_solar_the_day_after(self):
        part, whole = self.r["after"]
        self.assertEqual((part[0], part[2]), (46, [5, None]))
        self.assertIn("2 of the day's 48 half hours", part[1][1])
        self.assertEqual((whole[0], len(whole[1]), whole[2]), (48, 1, [5, 240]), "the yearly file has it once every half hour is out")

    def test_without_the_panels_file(self):
        d, k = self.r["only"]
        self.assertEqual((d["region"], d["date"], d["price"][3], d["price"][48], d["first_interval_end"]), ("SA1", "2026-12-23", None, 51, "2026-12-23T00:05"))
        self.assertEqual((k["link"], k["from"], k["to"], k["flow"][48], k["price_from"][48], k["live"]), ("V-SA", "VIC1", "SA1", 120, 51, True))

    def test_one_reading_for_each_interval(self):
        self.assertEqual(self.r["readings"], [[[0, 0], [1, 0], [2, 2], [3, 2], [4, 4]], [[1, 3], [2, 3], [3, 3], [4, 3], [5, 3]], [[0, 0], [1, 1], [2, 2]]])

    def test_its_switch(self):
        import live_switch
        from aemo import r2
        with tempfile.TemporaryDirectory() as d:
            site = r2.LocalBucket(d)
            live_switch.switch(site, "off", what="today")
            self.assertEqual(sorted(site.list("")), ["_collect/present.json"])
            live_switch.switch(site, "on", what="today")
            self.assertEqual(sorted(site.list("")), [])


if __name__ == "__main__":
    unittest.main()
