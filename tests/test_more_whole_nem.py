"""The MCP server's whole-NEM price rows, today so far in fuel_mix's daily and monthly answers, search over several regions and
past its last match, and rebids' start and end. Run under Node on a made-up bucket, at 6 pm on 23 December 2026 (NEM time)."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

JS = r"""
import { serveMcp } from "@/mcp.js";
const now = Date.parse("2026-12-23T08:00:00Z"), T = "2026-12-23", list = (n, f) => Array.from({ length: n }, (_, i) => f(i)), RE = ["nsw", "qld", "sa", "tas", "vic"];
const objects = { "status.json": { latest_day: "2026-12-22" }, "version.json": { version: "1" }, "index.json": {} };
// Two days: each region's average is 10 times its place, its demand its place, so the plain average is 30 and the weighted one 1100 / 30.
RE.forEach((r, k) => { const n = k + 1, two = (v) => [v, v]; objects[`price/${r}/2026-12.json`] = { first_day: "2026-12-21", days: 2, avg5: two(10 * n), max5: two(100 * n), min5: two(-n),
  weighted: [10 * n, r === "sa" ? null : 10 * n], energy: [n, r === "sa" ? null : n], below_0: two(n), at_or_below_0: two(n), counted_days: two(1) }; });
// The 5-minute prices behind them: the 21st from the month's file, the 22nd from the day's own.
RE.forEach((r, k) => { const n = k + 1, day = (at) => list(288, (i) => (i === at + k ? 100 * n : i === 150 + k ? -n : 10 * n)); objects[`bids/price/${r}/2026-12.json`] = { first_day: "2026-12-21", days: 2, price: [...day(200), ...list(288, () => null)] }; objects[`day/${r}/2026-12-22.json`] = { date: "2026-12-22", price: day(210) }; });
objects["price/tas/2026-11.json"] = { ...objects["price/tas/2026-12.json"], first_day: "2026-11-01" };
// Today to 18:00: coal in three states, wind in all, rooftop solar to 17:30, charging in South Australia.
RE.forEach((r, k) => { const upTo = (n, v) => list(288, (i) => (i < n ? v : null)); objects[`live/day/${r}/${T}.json`] = { date: T, region: r, price: upTo(216, 50 + k), demand: upTo(216, 1000), net_imports: upTo(216, r === "sa" ? -120 : 30),
  output: { ...(k !== 2 && k !== 3 ? { coal: upTo(216, 600) } : {}), wind: upTo(216, 200) }, charging: r === "sa" ? upTo(216, -60) : upTo(216, 0), rooftop_solar: { mw: list(48, (h) => (h < 35 ? 100 : null)), to: `${T}T17:30` } }; });
objects["bids/units.json"] = { latest_day: "2026-12-22", units: Object.fromEntries([["w1", "W1", "NSW1"], ["w2", "W2", "VIC1"], ["w3", "W3", "SA1"]].map(([s, duid, region]) => [s, { duid, station: `Wind ${duid}`, region, fuel: "wind", company: "Co", type: "GENERATOR", first: "2026-12", last: "2026-12" }])) };
const env = { SITE: { async get(k) { return k in objects ? { text: async () => JSON.stringify(objects[k]), body: JSON.stringify(objects[k]) } : null; }, async head(k) { return k in objects ? {} : null; } } };
const out = [];
for (const [name, args] of JSON.parse(process.argv[2])) { const j = await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name, arguments: args } }) }), env, now)).json(); out.push(JSON.parse(j.result.content[0].text)); }
process.stdout.write(JSON.stringify(out));
"""

DAY = {"from": "2026-12-21", "to": "2026-12-23", "detail": "daily"}
ASKED = {
    "long": ("prices", {"from": "2026-12-10", "to": "2026-12-22", "detail": "monthly", "region": "sa"}), "month": ("prices", {"from": "2026-12-21", "to": "2026-12-22", "detail": "monthly", "region": "sa"}), "part": ("prices", {"from": "2026-12-21", "region": "sa", "start": "12:00"}), "each": ("prices", {"from": "2026-12-21", "region": "sa"}),
    "p": ("prices", DAY), "p4": ("prices", {**DAY, "region": "nsw,qld,sa,tas"}), "gap": ("prices", {"from": "2026-11-01", "to": "2026-11-02", "detail": "daily"}),
    "m": ("fuel_mix", {"from": "2026-12-23", "detail": "daily"}), "g": ("day_on_the_grid", {"region": "sa", "date": "2026-12-23"}), "m1": ("fuel_mix", {"from": "2026-12", "detail": "monthly", "region": "sa"}),
    "s": ("search", {"region": "nsw, Victoria", "fuel": "wind"}), "past": ("search", {"fuel": "wind", "offset": 3}), "none": ("search", {"query": "zzz"}),
    "bad": ("rebids", {"start": "17:00", "end": "16:00"}), "old": ("rebids", {"from": "17:00", "to": "16:00"}),
}


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class WholeNem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f), json.dumps(list(ASKED.values()))], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = dict(zip(ASKED, json.loads(r.stdout)))

    def a(self, k):
        self.assertNotIn("error", self.r[k], (k, self.r[k].get("error")))
        return self.r[k]["answer"]

    def test_prices_for_the_whole_nem(self):
        a = self.a("p")
        self.assertEqual([(x["period"], x["region"]) for x in a["rows"]][5:7], [("2026-12-21", "the NEM"), ("2026-12-22", "New South Wales")])
        first, second = [x for x in a["rows"] if x["region"] == "the NEM"]
        self.assertEqual((first["days"], first["average"], first["highest"], first["lowest"]), (1, 30, 500, -5))
        self.assertAlmostEqual(first["weighted"], round(sum(10 * n * n for n in range(1, 6)) / 15, 2))
        self.assertEqual(first["below_0_share_pct"], round(100 * 15 / (5 * 288), 2))
        # The second day lacks one region's demand figures: no weighted price for the NEM, but its average stands.
        self.assertEqual((second["average"], second["weighted"], second["weighted_pending"]), (30, None, ["2026-12-22"]))
        self.assertEqual((a["whole_period"][-1]["region"], a["whole_period"][-1]["days"], a["whole_period"][-1]["average"]), ("the NEM", 2, 30))
        self.assertEqual((a["today_so_far"][-1]["region"], a["today_so_far"][-1]["average"], a["today_so_far"][-1]["highest"]), ("the NEM", 52, 54))
        self.assertIn("plain average of the five regions", self.r["p"]["definitions"]["region"])
        self.assertNotIn("the NEM", [x["region"] for x in self.a("p4")["rows"]])
        self.assertEqual([x["region"] for x in self.a("gap")["rows"]], ["Tasmania"] * 2, "no NEM row from one region's days")

    def test_when_the_highest_and_lowest_were(self):
        a, at = self.a("p"), ("highest", "highest_at", "highest_in", "lowest", "lowest_at", "lowest_in")
        self.assertEqual([[x.get(k) for k in at] for x in a["rows"] if x["region"] in ("South Australia", "the NEM")],
                         [[300, "2026-12-21 16:55", None, -3, "2026-12-21 12:45", None], [500, "2026-12-21 17:05", "Victoria", -5, "2026-12-21 12:55", "Victoria"],
                          [300, "2026-12-22 17:45", None, -3, "2026-12-22 12:45", None], [500, "2026-12-22 17:55", "Victoria", -5, "2026-12-22 12:55", "Victoria"]])
        self.assertEqual((a["whole_period"][-1]["highest_at"], a["today_so_far"][-1]["highest_at"], a["today_so_far"][-1]["highest_in"]), ("2026-12-21 17:05", "2026-12-23 00:05", "Victoria"), "the first of equals")
        self.assertEqual((self.a("month")["rows"][0]["highest_at"], self.a("part")["days"][0]["highest_at"], self.a("part")["days"][0]["lowest_at"]), ("2026-12-21 16:55", "2026-12-21 16:55", "2026-12-21 12:45"))
        self.assertNotIn("when_highest_and_lowest", a)
        self.assertEqual([self.a("each")["days"][0][k] for k in at if "_in" not in k], [300, "2026-12-21 16:55", -3, "2026-12-21 12:45"], "beside the list of every price")

    def test_a_longer_time_says_which_tool_has_them(self):
        # Made-up files hold two days; the count of days asked is what matters.
        self.assertIn("highest_at", self.r["p"]["definitions"])
        self.assertTrue(all("highest_at" not in x for x in self.a("long")["rows"]))
        self.assertIn("interval_stats", self.a("long")["when_highest_and_lowest"])

    def test_todays_mix_so_far(self):
        a = self.a("m")
        self.assertEqual((a["rows"], a["whole_period"], [x["region"] for x in a["today_so_far"]][-1], len(a["today_so_far"])), ([], [], "the NEM", 6))
        g, sa, nem = self.a("g"), a["today_so_far"][2], a["today_so_far"][-1]
        self.assertEqual((sa["to"], sa["rooftop_to"]), ("18:00", "17:30"))
        for k in ("energy_mwh", "share_of_generation_pct"):   # the same figures as day_on_the_grid
            self.assertEqual({f: v for f, v in sa[k].items()}, g[k], k)
        self.assertEqual((sa["charging_mwh"], sa["net_imports_mwh"]), (g["charging_mwh"], g["net_imports_mwh"]))
        self.assertEqual((nem["energy_mwh"]["coal"], nem["energy_mwh"]["wind"], nem["energy_mwh"]["rooftop"], nem["charging_mwh"], nem["demand_mwh"]), (3 * 600 * 18, 5 * 200 * 18, 5 * 100 * 17.5, -60 * 18, 5000 * 18))
        self.assertEqual(nem["share_of_generation_pct"], {"coal": round(1800 / 33, 1), "wind": round(1000 / 33, 1), "rooftop": round(500 / 33, 1)})
        self.assertNotIn("net_imports_mwh", nem)
        self.assertEqual([x["region"] for x in self.a("m1")["today_so_far"]], ["South Australia"])
        self.assertIn("not counted in rows", self.r["m1"]["definitions"]["today_so_far"])

    def test_search_and_rebids(self):
        a = self.a("s")
        self.assertEqual((a["region"], [(x["unit"], x["kind"]) for x in a["units"]]), ("nsw,vic", [("W1", "generator"), ("W2", "generator")]))
        self.assertIn("3 units match, so there are none after the first 3", json.dumps(self.r["past"]))
        self.assertEqual(self.a("none")["found"], 0)
        for k in ("bad", "old"):
            self.assertIn("Give start no later than end", json.dumps(self.r[k]))


if __name__ == "__main__":
    unittest.main()
