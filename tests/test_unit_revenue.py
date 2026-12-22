"""A unit's revenue is worked out in three places: the monthly statistics (scripts/display/stats.py), the AI connection's daily
rows (nemdata/src/mcp.js) and the bids page's running total (nemdata/public/assets/bids.js). The same made-up battery month has
to give the same answer in the first two, on five-minute prices and, before October 2021, on half-hourly ones."""
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from display import stats  # noqa: E402

HARNESS = r"""
import fs from "node:fs";
const worker = (await import(process.argv[1])).default, objects = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const SITE = { async get(k) { return k in objects ? { text: async () => JSON.stringify(objects[k]) } : null; } };
globalThis.caches = { default: { async match() { return undefined; }, async put() {} } };
const rows = {};
for (const m of ["2021-01", "2026-11"]) {
  rows[m] = [];
  for (let page = 1; page; ) {
    const res = await worker.fetch(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" },
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "unit_history", arguments: { unit: "BATT1", from: m, detail: "daily", page } } }) }), { SITE }, { waitUntil() {} });
    const r = JSON.parse(await res.text()).result;
    if (r.isError) throw new Error(r.content[0].text);
    rows[m].push(...r.structuredContent.answer.rows); page = r.structuredContent.answer.next_page;
    rows.words = r.structuredContent.definitions.revenue;
  }
}
process.stdout.write(JSON.stringify(rows));
"""


def month(m: str, days: int) -> tuple[dict, dict]:
    rng = random.Random(m)
    n = days * 288
    target = [rng.choice([0, 0, 50, 100, -40, -80, 7.5]) for _ in range(n)]
    target[500] = None
    price = [round(rng.uniform(-50, 400), 2) for _ in range(n)]
    f = {"built_at": "a", "slug": "batt1", "duid": "BATT1", "station": "A Battery", "region": "SA1", "fuel": "battery", "type": "BIDIRECTIONAL", "company": "A Co",
         "first_day": f"{m}-01", "days": days, "month": m, "target": target, "bids": {}}
    p = {"built_at": "b", "region": "SA1", "month": m, "first_day": f"{m}-01", "days": days, "price": price}
    if m < "2021-10":
        p["trading_price"] = [round(sum(price[i:i + 6]) / 6, 2) for i in range(0, n, 6)]
    return f, p


class Across(unittest.TestCase):
    def test_output_across_an_interval(self):
        t = [30, 60, -20, None, 10]
        self.assertEqual([stats.across(t, i) for i in (0, 1, 2, 4)], [(30, 0), (45, 0), (30, 10), (10, 0)],
                         "the first alone; the mean of two; each side on its own as it turns to charging; alone after a gap")

    def test_a_battery_that_ramps_up_into_a_spike(self):
        # 0 MW, then a target of 100 MW for the end of a $1,200 interval: it averaged 50 MW across it.
        f, p = month("2026-11", 30)
        f["target"], p["price"] = [0] * 8640, [0.0] * 8640
        f["target"][100], p["price"][100] = 100, 1200.0
        u = stats.unit_stats(f, p, None)
        self.assertEqual((u["revenue"], u["energy_mwh"], u["avg_price_received"]), (5000, 8, 600.0), "8.3 MWh over the two intervals, half of it at $1,200")


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Same(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.months = {m: month(m, d) for m, d in (("2021-01", 31), ("2026-11", 30))}
        objects = {"status.json": {"latest_day": "2026-12-17", "built_at": "x"}, "index.json": {"built_at": "x", "regions": {}, "prices": {}, "links": {}, "gaps": {}}, "version.json": {"version": "1"},
                   "bids/units.json": {"built_at": "x", "latest_day": "2026-12-17", "units": {"batt1": {"duid": "BATT1", "station": "A Battery", "region": "SA1", "fuel": "battery", "type": "BIDIRECTIONAL",
                                                                                                      "company": "A Co", "first": "2021-01", "last": "2026-11", "missing": []}}}}
        for m, (f, p) in cls.months.items():
            objects[f"bids/unit/batt1/{m}.json"], objects[f"bids/price/sa/{m}.json"] = f, p
        with tempfile.NamedTemporaryFile("w", suffix=".json") as fh:
            json.dump(objects, fh)
            fh.flush()
            out = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata/src/index.js").as_uri(), fh.name], capture_output=True, text=True, timeout=60)
        if out.returncode:
            raise AssertionError(out.stderr[-3000:])
        cls.rows = json.loads(out.stdout)

    def test_days_add_up_to_the_month(self):
        for m, (f, p) in self.months.items():
            u = stats.unit_stats(f, p, None)
            rows = self.rows[m]
            self.assertEqual(len(rows), f["days"], m)
            self.assertAlmostEqual(sum(r["revenue"] for r in rows), u["revenue"], delta=len(rows) / 2 + 1, msg=m)
            self.assertAlmostEqual(sum(r["energy_mwh"] for r in rows), u["energy_mwh"], delta=2, msg=m)
            self.assertAlmostEqual(sum(r["avg_price_received"] * r["energy_mwh"] for r in rows) / sum(r["energy_mwh"] for r in rows), u["avg_price_received"], delta=1, msg=m)

    def test_the_words(self):
        self.assertIn("the dispatch targets at its start and end, averaged", self.rows["words"])
        self.assertIn("The dispatch targets at its start and its end, averaged".lower(), re.sub(r"\s+", " ", stats.METHOD).lower())
        self.assertIn("(before + target) / 2", (ROOT / "nemdata/public/assets/bids.js").read_text())
        self.assertIn("(the dispatch targets at the start and end, averaged)", (ROOT / "nemdata/public/bids.html").read_text())


if __name__ == "__main__":
    unittest.main()
