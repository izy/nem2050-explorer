"""The last month's figures as first published (nemdata/src/recent.js): every unit's output and the frequency services' prices, as
files and through the AI connection. Run under Node on a made-up bucket, at 9:07 am on 23 December 2026 (NEM time)."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

JS = r"""
import { serveData } from "@/index.js";
import { serveMcp } from "@/mcp.js";
import * as T from "@/today.js";
import * as R from "@/recent.js";
import { SERVICES } from "@/collect.js";
const now = Date.parse("2026-12-22T23:07:00Z"), D = "2026-12-23", RE = ["nsw", "qld", "sa", "tas", "vic"], UP = 109;
const objects = { "live/units.json": { units: { ER01: ["nsw", "coal", "G"], ER02: ["nsw", "coal", "G"], HPR1: ["sa", "battery", "B"], PUMP1: ["qld", "hydro", "L"], TINY: ["vic", "other", "G"], ...Object.fromEntries(Array.from({ length: 30 }, (_, i) => [`TORR${i + 1}`, ["sa", "gas", "G"]])) } },
  "bids/units.json": { units: { er01: { duid: "ER01", station: "Eraring Power Station", region: "NSW1", fuel: "coal", type: "GENERATOR", company: "Origin" }, er02: { duid: "ER02", station: "Eraring Power Station", region: "NSW1", fuel: "coal", type: "GENERATOR", company: "Origin" },
    hpr1: { duid: "HPR1", station: "Hornsdale Power Reserve", region: "SA1", fuel: "battery", type: "BIDIRECTIONAL", company: "Neoen" }, old1: { duid: "OLD1", station: "Closed Station", region: "SA1", fuel: "coal", type: "GENERATOR" },
    ...Object.fromEntries(Array.from({ length: 30 }, (_, i) => [`torr${i + 1}`, { duid: `TORR${i + 1}`, station: "Torrens Island", region: "SA1", fuel: "gas", type: "GENERATOR" }])) } },
  "status.json": { latest_day: "2026-12-22" }, "version.json": { version: "1" } };
// Every 5 minutes to 9:05 am, but for the 60th; Eraring's second unit has no reading in the first; HPR1 charges at 6:00 am.
const units = objects["live/units.json"].units, map = async () => units, items = [];
for (let i = 0; i < UP; i += 1) {
  const iv = new Date(Date.parse(`${D}T00:00:00Z`) + (i + 1) * 3e5).toISOString().slice(0, 16);
  if (i !== 60) items.push({ kind: "scada", d: { interval: iv, units: { ER01: 600.123, ...(i ? { ER02: 500 } : {}), HPR1: i === 72 ? -90 : 30, PUMP1: 12, TINY: 1.5, NEW9: 5, ...Object.fromEntries(Array.from({ length: 30 }, (_, k) => [`TORR${k + 1}`, 10 + k])) } } });
  items.push({ kind: "dispatch", d: { interval: iv, links: {}, constraints: [], regions: Object.fromEntries(RE.map((r) => [r, { price: 50, demand: 1, net_imports: 0, services: SERVICES.map((_, n) => (i === 10 && n === 4 ? 299.004 : n + (r === "sa" ? 0.5 : 0))) }])) } });
}
await T.gather({ read: async (k) => objects[k] || null, write: async (k, v) => { objects[k] = v; }, map, services: SERVICES, stamp: "2026-12-22T23:03:00Z" }, items);
// Limits: one through the day (stronger at 8:00 am), one violated twice, twenty more from 8:30 am.
objects["constraints/words.json"] = { constraints: { "V::N_HEYWOOD": ["Out= Nil, limit on the Heywood link", "Transient stability", "Trip of a line"] } };
await T.gather({ read: async (k) => objects[k] || null, write: async (k, v) => { objects[k] = v; }, map, services: SERVICES, stamp: "2026-12-22T23:03:00Z" }, Array.from({ length: UP }, (_, i) => ({ kind: "dispatch", d: { interval: new Date(Date.parse(`${D}T00:00:00Z`) + (i + 1) * 3e5).toISOString().slice(0, 16), links: {}, regions: {},
  constraints: [["V::N_HEYWOOD", i === 95 ? -500.123 : -20, 250.555, 250.555, 0], ...(i === 3 || i === 4 ? [["BROKEN", 0, 10, 13, 3]] : []), ...(i >= 102 ? Array.from({ length: 100 }, (_, k) => [`C${k}`, 1 + k, 5, 5, 0]) : [])] } })));
const note = (id, day, at, type, text) => ({ id, created: `${day}T${at}`, type, type_words: "w", reference: `ref ${id}`, text, file: "NEMITWEB1_X" });
objects[T.noticesKey("2026-12-22")] = { date: "2026-12-22", updated_at: "u", notices: [note(1, "2026-12-22", "20:30:00", "RESERVE NOTICE", "Lack of reserve in SA1"), note(2, "2026-12-22", "20:31:00", "PRICES UNCHANGED", "x")] };
objects[T.noticesKey(D)] = { date: D, updated_at: "u", notices: Array.from({ length: 40 }, (_, i) => note(10 + i, D, `08:${String(i).padStart(2, "0")}:00`, "RECLASSIFY CONTINGENCY", `Victoria ${"y".repeat(1900)}`)) };
const env = { SITE: { async get(k) { return k in objects ? { text: async () => JSON.stringify(objects[k]), body: JSON.stringify(objects[k]) } : null; }, async head(k) { return k in objects ? {} : null; } } };
const get = async (p) => { const r = await serveData(new Request(`https://nemdata.test/data/${p}`), env, `/data/${p}`, null, now); const t = await r.text(); return { status: r.status, cache: r.headers.get("Cache-Control"), j: t[0] === "{" ? JSON.parse(t) : t, n: t.length }; };
let id = 0;
const call = async (name, args, at = now) => { const c = (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name, arguments: args } }) }), env, at, {}, null)).json()).result; return c.structuredContent || JSON.parse(c.content[0].text); };
const out = { services: [SERVICES, R.SERVICE_KEYS] };
out.sa = await get(`live/units/sa/${D}.json`); out.vic = await get(`live/units/vic/${D}.json`); out.fcas = await get(`live/frequency/sa/${D}.json`);
out.none = [(await get("live/units/sa/2026-12-24.json")).status, (await get("live/frequency/sa/2026-12-01.json")).status, (await get(`live/units/nz/${D}.json`)).status, (await get(`_collect/units/${D}/08.json`)).status];
out.midnight = await call("unit_output", { unit: "ER01" }, Date.parse("2026-12-23T14:02:00Z")); out.er = await call("unit_output", { station: "eraring" }); out.one = await call("unit_output", { unit: "hpr1" }); out.tiny = await call("unit_output", { unit: "tiny" }); out.pump = await call("unit_output", { unit: "PUMP1" });
out.torr = await call("unit_output", { station: "Torrens" }); out.torrLast = await call("unit_output", { station: "Torrens", page: out.torr.answer.pages });
out.fp = await call("frequency_prices", {}); out.fp3 = await call("frequency_prices", { page: 3 }); out.fsa = await call("frequency_prices", { region: "SA" });
out.notices = await call("market_notices", {}); out.notices2 = await call("market_notices", { page: 2 }); out.sa1 = await call("market_notices", { about: "sa1" });
{ const day = "2026-12-25", said = ["MSL1 condition in the SA Region", "Direction in South Australia", "VISA cards and USA", "Flow on V-SA", "Reserve in the NSW region", "Constraint on VIC1-NSW1"], b = { SITE: { get: async (k) => (k === T.noticesKey(day) ? { text: async () => JSON.stringify({ date: day, notices: said.map((x, i) => note(i + 1, day, "08:00:00", "GENERAL NOTICE", x)) }) } : null), head: async () => null } };
  const { runTool } = await import("@/mcp.js"); out.states = {}; for (const w of ["SA1", "sa", "South Australia", "SA Region", "South  Australian region", "direction in SA", "reserve NSW", "NSW, QLD", "VIC1-NSW1", "Victoria", "usa", "TAS1"]) { const r = await runTool(b, "market_notices", { about: w, from: day }, now + 2 * 864e5, null); out.states[w] = r.structuredContent.answer.notices.map((x) => x.id).sort(); } } out.one22 = await call("market_notices", { from: "2026-12-22", to: "2026-12-22" });
out.nfile = await get("live/notices/2026-12-22.json"); out.nerr = [(await call("market_notices", { from: "2026-12-01", to: "2026-12-10" })).error, (await call("market_notices", { page: 9 })).error];
out.lfile = await get(`live/limits/${D}.json`); out.lim = await call("network_limits", {}); out.lim2 = await call("network_limits", { page: 2 }); out.hey = await call("network_limits", { constraint: "heywood", start: "07:55", end: "08:05" }); out.sum = await call("network_limits", { detail: "constraints" });
out.lerr = [(await call("network_limits", { start: "10:00", end: "09:00" })).error, (await call("network_limits", { date: "2026-12-22" })).error];
out.fcNone = (await call("price_forecast", {})).error;
{
  // AEMO's forecast made at 9:02 am: the half hour to 9:00 has gone; New South Wales has a blank, South Australia nothing at all.
  const ends = ["2026-12-23T09:00", "2026-12-23T09:30", "2026-12-23T18:00", "2026-12-24T04:00"], one = (price) => ({ price, demand: [1, 2, 3, 4], net_imports: [0, -5, 5, 0], wind: [7, 8, 9, 10], solar: [0, 50, 20, 0] });
  objects["_collect/forecast/latest.json"] = { made_at: "2026-12-23T09:02", ends, regions: { nsw: one([999, 80.5, 310.25, null]), qld: one([1, 2, 3, 4]), tas: one([1, 2, 3, 4]), vic: one([-900, -12.3, 45, 20]) }, links: {}, updated_at: "2026-12-22T23:08:00Z", file: "x" };
  const real = Date.now; Date.now = () => real() + 60e3;   // past the 20 seconds an answer is kept in memory
  out.fcFile = await get("live/forecast/vic.json"); out.fcGone = [(await get("live/forecast/sa.json")).status, (await get("live/forecast/nz.json")).status];
  out.fcAll = await call("price_forecast", {}); out.fcVic = await call("price_forecast", { region: "Victoria" }); out.fcBad = (await call("price_forecast", { region: "WA" })).error;
  Date.now = real;
}
out.err = [];
for (const [n, a] of [["unit_output", {}], ["unit_output", { unit: "NOPE" }], ["unit_output", { unit: "OLD1" }], ["unit_output", { unit: "ER01", date: "2026-12-01" }], ["unit_output", { unit: "ER01", date: "2026-12-25" }], ["frequency_prices", { date: "2026-12-22" }], ["frequency_prices", { page: 4 }], ["unit_output", { unit: "ER01", date: "yesterday" }]]) out.err.push((await call(n, a)).error);
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Recent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def test_the_files(self):
        sa = self.r["sa"]
        self.assertEqual((sa["status"], sa["cache"], len(sa["j"]["units"]), sorted(self.r["vic"]["j"]["units"])), (200, "no-store", 31, ["TINY"]), "a region's units only; one AEMO's list doesn't have is left out")
        hpr = sa["j"]["units"]["HPR1"]
        self.assertEqual(([hpr[i] for i in (0, 60, 72, 108, 109)], len(hpr), sa["j"]["about"]["HPR1"]), ([30, None, -90, 30, None], 288, {"fuel": "battery", "kind": "bidirectional"}))
        f = self.r["fcas"]["j"]
        self.assertEqual((f["prices"]["raise_1_second"][0], f["prices"]["lower_regulation"][0], f["prices"]["raise_1_second"][109]), (0.5, 9.5, None))
        self.assertEqual(self.r["none"], [404] * 4)

    def test_the_services_are_in_the_collectors_order(self):
        aemo, ours = self.r["services"]
        plain = [re.sub(r"REG$", "_regulation", re.sub(r"(\d+)(SEC|MIN)", lambda m: f"_{m[1]}_{'second' if m[2] == 'SEC' else 'minute'}", x)).lower() for x in aemo]
        self.assertEqual(plain, ours)

    def test_just_after_midnight_the_newest_readings_are_yesterdays(self):
        a = self.r["midnight"]["answer"]
        self.assertEqual((a["date"], a["so_far"], a["newest"]["mw"]), ("2026-12-23", False, {"ER01": 600.12}))
        self.assertIn("2026-12-24 has no readings yet, so these are 2026-12-23's, the newest there are.", a["notes"])

    def test_a_stations_output(self):
        a = self.r["er"]["answer"]
        self.assertEqual((a["station"], a["so_far"], sorted(a["units"]), a["readings_held"], a["pages"]), ("Eraring Power Station", True, ["ER01", "ER02"], 108, 1))
        self.assertEqual(a["newest"], {"read_at": "09:00", "mw": {"ER01": 600.12, "ER02": 500}, "total": 1100.12}, "read at the start of the 5 minutes to 9:05")
        self.assertEqual((a["readings"][0]["read_at"], a["readings"][0]["mw"]["ER02"], a["readings"][0]["total"]), ("00:00", None, None), "no total where a unit has no reading")
        self.assertNotIn("05:00", [x["read_at"] for x in a["readings"]], "a missing reading is left out, never zero")
        self.assertEqual(a["energy_mwh"]["ER02"], {"out": round(107 * 500 / 12, 1), "used": 0})
        self.assertEqual(self.r["er"]["data_version"]["days_with_first_figures"], ["2026-12-23"])

    def test_batteries_loads_and_small_units(self):
        one = self.r["one"]["answer"]
        self.assertEqual((one["unit"], one["energy_mwh"]["HPR1"]), ("HPR1", {"out": round(107 * 30 / 12, 1), "used": 7.5}))
        self.assertNotIn("total", one["newest"])
        self.assertEqual((self.r["tiny"]["answer"]["units"], self.r["tiny"]["answer"]["station"]), ({"TINY": {"region": "Victoria", "fuel": "other", "kind": "generator"}}, None), "a unit that doesn't bid")
        self.assertEqual(self.r["pump"]["answer"]["energy_mwh"]["PUMP1"], {"out": 0, "used": 108})

    def test_pages(self):
        a, z = self.r["torr"]["answer"], self.r["torrLast"]["answer"]
        self.assertEqual((a["page"], a["next_page"], len(a["readings"]), z["next_page"]), (1, 2, 48, None))
        self.assertEqual((a["pages"], a["readings_held"], len(z["readings"])), (3, 108, 12))
        self.assertLess(len(json.dumps(self.r["torr"])), 60000)

    def test_frequency_prices(self):
        a = self.r["fp"]["answer"]
        self.assertEqual((a["pages"], [d["region"] for d in a["days"]], a["columns"][1], a["next_page"]), (3, ["New South Wales", "Queensland"], "raise_1_second", 2))
        self.assertEqual((a["days"][0]["newest"], a["days"][0]["intervals"][0], a["days"][0]["highest"]["raise_regulation"]), ("09:05", ["00:05", *range(10)], 299))
        self.assertEqual(([d["region"] for d in self.r["fp3"]["answer"]["days"]], self.r["fp3"]["answer"]["next_page"]), (["Victoria"], None))
        self.assertEqual(self.r["fsa"]["answer"]["days"][0]["average"]["lower_regulation"], 9.5)

    def test_the_price_forecast(self):
        f = self.r["fcFile"]
        self.assertEqual((f["status"], f["cache"], f["j"]["region"], f["j"]["made_at"], f["j"]["price"]), (200, "no-store", "VIC1", "2026-12-23T09:02", [-900, -12.3, 45, 20]))
        self.assertEqual(self.r["fcGone"], [404, 404], "a region AEMO's run lacks, and no such region")
        self.assertIn("isn't on hand right now", self.r["fcNone"])
        a = self.r["fcAll"]["answer"]
        self.assertEqual((a["made_at"], a["minutes_old"], a["from"], a["to"]), ("2026-12-23T09:02", 5, "2026-12-23T09:30", "2026-12-24T04:00"), "from the first half hour still to come")
        self.assertEqual([len(r["half_hours"]) for r in a["regions"]], [3, 3, 0, 3, 3], "New South Wales, Queensland, none for South Australia, Tasmania, Victoria")
        nsw = a["regions"][0]
        self.assertEqual(nsw["half_hours"][-1], ["2026-12-24T04:00", None, 4, 0, 10, 0], "a blank is null, never zero")
        self.assertEqual((nsw["highest"], nsw["lowest"]), ({"price": 310.25, "half_hour_ending": "2026-12-23T18:00"}, {"price": 80.5, "half_hour_ending": "2026-12-23T09:30"}))
        self.assertEqual(self.r["fcVic"]["answer"]["regions"][0]["lowest"]["price"], -12.3, "not the half hour already gone")
        self.assertEqual(self.r["fcAll"]["note"], "This is AEMO's forecast, not what happened, and not a prediction by this site.")
        self.assertTrue(self.r["fcBad"])

    def test_network_limits(self):
        f = self.r["lfile"]["j"]
        self.assertEqual((f["constraints"][0], f["intervals"][0], f["intervals"][3][1], f["intervals"][109]), (["V::N_HEYWOOD", "Out= Nil, limit on the Heywood link", "Transient stability", "Trip of a line"], [[0, -20, 250.56, 250.56, 0]], [1, 0, 10, 13, 3], None),
                         "as the daily files have them, an interval not on hand null")
        a, b = self.r["lim"]["answer"], self.r["lim2"]["answer"]
        self.assertEqual((a["pages"], a["next_page"], b["next_page"], len(a["intervals"]) + len(b["intervals"]), a["intervals_held"]), (2, 2, None, 109, 109))
        self.assertEqual(a["intervals"][3]["limits"][1], ["BROKEN", 0, 10, 13, 3])
        self.assertEqual((a["constraints"]["BROKEN"]["description"], b["intervals"][-1]["limits"][0][0]), (None, "C99"), "no words on hand yet; the largest marginal value first")
        self.assertLess(max(len(json.dumps(self.r[k])) for k in ("lim", "lim2")), 62000)
        self.assertIn("the penalty AEMO's dispatch puts on breaking a limit", self.r["lim"]["definitions"]["marginal_value"], "each column is explained, though the rows are lists")
        self.assertLessEqual({"limit", "dispatched", "violated_by"}, set(self.r["lim"]["definitions"]))
        h = self.r["hey"]["answer"]
        self.assertEqual([(x["interval_ending"], x["limits"][0][1]) for x in h["intervals"]], [("08:00", -500.12), ("08:05", -20)])
        s = self.r["sum"]["answer"]["constraints"]
        self.assertEqual((s[0]["constraint"], s[0]["intervals_binding"], s[0]["largest_marginal_value"], s[0]["largest_at"], next(x for x in s if x["constraint"] == "BROKEN")["intervals_violated"]), ("V::N_HEYWOOD", 109, -500.12, "08:00", 2))
        self.assertIn("start before end", self.r["lerr"][0])
        self.assertIn("No binding limits on hand", self.r["lerr"][1])

    def test_market_notices(self):
        a, b = self.r["notices"]["answer"], self.r["notices2"]["answer"]
        self.assertEqual((a["from"], a["to"], a["found"], a["pages"], a["next_page"], b["next_page"]), ("2026-12-22", "2026-12-23", 42, 2, 2, None))
        self.assertEqual((a["notices"][0]["id"], b["notices"][-1]["id"], len(a["notices"]) + len(b["notices"])), (49, 1, 42), "newest first, none lost between pages")
        self.assertLess(len(json.dumps(self.r["notices"])), 60000)
        self.assertEqual([x["id"] for x in self.r["sa1"]["answer"]["notices"]], [1])
        self.assertEqual([x["id"] for x in self.r["one22"]["answer"]["notices"]], [2, 1])
        self.assertIn("on hand from 2026-12-22", self.r["sa1"]["answer"]["on_hand"])
        f = self.r["nfile"]["j"]
        self.assertEqual((f["notices"][0], "file" in f["notices"][0]), ({"id": 1, "created": "2026-12-22T20:30:00", "type": "RESERVE NOTICE", "type_words": "w", "reference": "ref 1", "text": "Lack of reserve in SA1"}, False))
        self.assertIn("from 2026-12-22", self.r["nerr"][0])
        self.assertIn("page 1 to 2", self.r["nerr"][1])

    def test_a_state_in_any_form_finds_all_of_its_forms(self):
        s, sa = self.r["states"], [1, 2, 4]
        self.assertEqual([s[k] for k in ("SA1", "sa", "South Australia", "SA Region", "South  Australian region")], [sa] * 5, "whole words: not VISA or USA")
        self.assertEqual((s["direction in SA"], s["reserve NSW"], s["NSW, QLD"]), ([2], [5], [5, 6]), "with the rest of the words; either of two states")
        self.assertEqual((s["VIC1-NSW1"], s["Victoria"], s["usa"], s["TAS1"]), ([6], [6], [3], []), "a line's code as it stands")

    def test_what_cant_be_answered_says_why(self):
        e = self.r["err"]
        for got, want in zip(e, ("Give a unit code", 'no unit with the code "NOPE"', 'no unit with the code "OLD1"', "No readings on hand for 2026-12-01", "hasn't happened yet", "No frequency service prices on hand", "ask for page 1 to 3", "YYYY-MM-DD")):
            self.assertIn(want, got)


if __name__ == "__main__":
    unittest.main()
