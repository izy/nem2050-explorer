"""The live panel's gap filler (scripts/live_backfill.py and scripts/live_backfill.mjs): what it asks for,
that it reads AEMO's files with the panel's own code and stops at once on a refusal, that it fills only
empty slots and never changes a reading, that it fills again what a panel run wrote over, and that it
does nothing while the panel is switched off or held."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import live_backfill as lb  # noqa: E402
from aemo import r2  # noqa: E402

from test_live import DISPATCH_CSV, SCADA_CSV, UNITS, listing, zipped  # noqa: E402

DATE = "2026-12-18"


def day_with(prices: dict, mixes: dict) -> dict:
    d = lb.blank_day("nsw", DATE)
    for i, p in prices.items():
        d["price"][i], d["demand"][i], d["net_imports"][i] = p, 1000.0, 10.0
    for i, v in mixes.items():
        for g in lb.GROUPS:
            d["output"][g][i] = v if g == "coal" else 0.0
        d["charging"][i] = 0.0
    return d


class Bucket(r2.LocalBucket):
    """A local bucket whose live panel runs on every look at its status; `overwrite` makes the next run
    write back a region's file as it was before (as a run that read it just before a fill would)."""

    def __init__(self, root):
        super().__init__(root)
        self.runs, self.overwrite = 0, None

    def get_bytes(self, key):
        if key == "live/status.json":
            self.runs += 1
            if self.overwrite:
                k, old = self.overwrite
                self.overwrite = None
                super().put_bytes(k, old)
            super().put_bytes(key, json.dumps({"checked_at": f"run {self.runs}"}).encode())
        return super().get_bytes(key)


class Prepare(unittest.TestCase):
    def test_empty_slots_up_to_the_newest_reading_and_checks(self):
        with tempfile.TemporaryDirectory() as t:
            b = r2.LocalBucket(os.path.join(t, "site"))
            for r in lb.REGIONS:
                d = day_with({i: 50.0 for i in range(100, 111)}, {i: 900.0 for i in range(100, 111, 2)})
                d["region"] = lb.REGIONS[r]
                b.put_bytes(lb.key(r, DATE), json.dumps(d).encode())
            b.put_bytes("live/units.json", json.dumps({"units": UNITS}).encode())
            need = lb.prepare(b, os.path.join(t, "work"), DATE)
            self.assertEqual(need["price"], list(range(100)))
            self.assertEqual(need["mix"], list(range(100)) + [101, 103, 105, 107, 109])
            self.assertEqual((need["check_price"], need["check_mix"]), ([108, 109, 110], [108, 110]))
            self.assertEqual(json.load(open(os.path.join(t, "work", "units.json")))["units"], UNITS)

    def test_interconnector_intervals_no_link_has(self):
        with tempfile.TemporaryDirectory() as t:
            b = r2.LocalBucket(os.path.join(t, "site"))
            for r in lb.REGIONS:
                d = day_with({i: 50.0 for i in range(0, 111)}, {i: 900.0 for i in range(0, 111)})
                d["region"] = lb.REGIONS[r]
                b.put_bytes(lb.key(r, DATE), json.dumps(d).encode())
            ends = {"vic1-nsw1": {"id": "VIC1-NSW1", "from": "VIC1", "to": "NSW1"}, "t-v-mnsp1": {"id": "T-V-MNSP1", "from": "TAS1", "to": "VIC1"}}
            b.put_bytes("index.json", json.dumps({"links": ends}).encode())
            lk = lb.blank_link("vic1-nsw1", ends["vic1-nsw1"], DATE)
            for i in range(100, 111):
                lk["flow"][i] = 300.0
            b.put_bytes(lb.lkey("vic1-nsw1", DATE), json.dumps(lk).encode())
            need = lb.prepare(b, os.path.join(t, "work"), DATE)
            self.assertEqual((need["price"], need["link"]), ([], list(range(100))),
                             "the store began at slot 100; the other link has no file yet, but one dispatch file gives both")
            self.assertEqual(need["ends"], ends)

    def test_filling_a_links_empty_slots_only(self):
        ends = {"vic1-nsw1": {"id": "VIC1-NSW1", "from": "VIC1", "to": "NSW1"}}
        links = {"vic1-nsw1": lb.blank_link("vic1-nsw1", ends["vic1-nsw1"], DATE)}
        links["vic1-nsw1"]["flow"][5] = 111.0
        got = {"flow": 300.0, "export_limit": 1000.0, "import_limit": -400.0, "price_from": 50.0, "price_to": 60.0}
        filled = lb.fill_links(links, [{"slot": 4, "links": {"vic1-nsw1": got, "other": got}}, {"slot": 5, "links": {"vic1-nsw1": got}}])
        self.assertEqual(filled, {"vic1-nsw1": [4]}, "a slot with a flow is never changed")
        lk = links["vic1-nsw1"]
        self.assertEqual([lk[f][4] for f in lb.LINK_FIELDS], [300.0, 1000.0, -400.0, 50.0, 60.0])
        self.assertEqual((lk["flow"][5], lk["link"], lk["live"]), (111.0, "VIC1-NSW1", True))

    def test_nothing_while_the_panel_is_off_or_held(self):
        for name, body in (("live/off.json", {}), ("live/status.json", {"paused": "waiting after a refusal from AEMO"}),
                           ("status.json", {"aemo_refusal": {"code": 403}})):
            with tempfile.TemporaryDirectory() as t:
                b = r2.LocalBucket(os.path.join(t, "site"))
                b.put_bytes(name, json.dumps(body).encode())
                with self.assertRaises(SystemExit, msg=name):
                    lb.prepare(b, os.path.join(t, "work"), DATE)


class Fill(unittest.TestCase):
    def test_only_empty_slots_never_a_reading(self):
        days = {"nsw": day_with({5: 50.0}, {5: 900.0})}
        reads = [{"kind": "price_demand", "slot": s, "regions": {"nsw": {"price": 99.0, "demand": 1.0, "net_imports": 2.0}}} for s in (4, 5)]
        reads += [{"kind": "mix", "slot": s, "regions": {"nsw": {**{g: 7.0 for g in lb.GROUPS}, "charging": -1.0}}} for s in (4, 5)]
        filled = lb.fill(days, reads)
        d = days["nsw"]
        self.assertEqual((d["price"][4], d["price"][5]), (99.0, 50.0), "slot 5 already had a reading")
        self.assertEqual((d["output"]["coal"][4], d["output"]["coal"][5], d["charging"][4]), (7.0, 900.0, -1.0))
        self.assertEqual(sorted(filled["nsw"]), [("mix", 4), ("price_demand", 4)])

    def test_merge_fills_after_a_run_and_again_if_a_run_wrote_over(self):
        with tempfile.TemporaryDirectory() as t:
            b = Bucket(os.path.join(t, "site"))
            for r in lb.REGIONS:
                b.put_bytes(lb.key(r, DATE), json.dumps(day_with({10: 50.0}, {10: 900.0})).encode())
            work = os.path.join(t, "work")
            os.makedirs(work)
            json.dump({"date": DATE, "price": [9], "mix": [9], "check_price": [10], "check_mix": [10]}, open(os.path.join(work, "need.json"), "w"))
            regions = {r: {"price": 40.0, "demand": 1000.0, "net_imports": 10.0} for r in lb.REGIONS}
            mixes = {r: {**{g: (900.0 if g == "coal" else 0.0) for g in lb.GROUPS}, "charging": 0.0} for r in lb.REGIONS}
            json.dump({"requests": 6, "readings": [{"kind": "price_demand", "slot": 9, "regions": regions}, {"kind": "mix", "slot": 9, "regions": mixes}],
                       "checks": [{"kind": "price_demand", "slot": 10, "regions": {r: {**v, "price": 50.0} for r, v in regions.items()}},
                                  {"kind": "mix", "slot": 10, "regions": mixes}]},
                      open(os.path.join(work, "readings.json"), "w"))
            # The first fill is written over by the next run, as if that run had read the file just before.
            original = b.get_bytes(lb.key("vic", DATE))
            real_write = lb.write_filled

            def write_then_overwrite(bucket, date, readings, now, ends=None):
                out = real_write(bucket, date, readings, now, ends)
                if not hasattr(write_then_overwrite, "done"):
                    write_then_overwrite.done = True
                    bucket.overwrite = (lb.key("vic", DATE), original)
                return out
            lb.write_filled = write_then_overwrite
            try:
                rec = lb.merge(b, work, sleep=lambda s: None, now=lambda: datetime(2026, 12, 18, 3, tzinfo=timezone.utc))
            finally:
                lb.write_filled = real_write
            self.assertEqual([x["lost"] for x in rec["rounds"]], [2, 0], "vic's two fills were lost once, then filled again")
            self.assertEqual(rec["check_differences"], [])
            for r in lb.REGIONS:
                d = json.loads(b.get_bytes(lb.key(r, DATE)))
                self.assertEqual((d["price"][9], d["output"]["coal"][9], d["price"][10]), (40.0, 900.0, 50.0), r)

    def test_a_different_figure_fails_the_check(self):
        with tempfile.TemporaryDirectory() as t:
            b = Bucket(os.path.join(t, "site"))
            b.put_bytes(lb.key("nsw", DATE), json.dumps(day_with({10: 50.0}, {})).encode())
            work = os.path.join(t, "work")
            os.makedirs(work)
            json.dump({"date": DATE, "price": [], "mix": [], "check_price": [10], "check_mix": []}, open(os.path.join(work, "need.json"), "w"))
            json.dump({"readings": [], "checks": [{"kind": "price_demand", "slot": 10, "regions": {"nsw": {"price": 51.0, "demand": 1000.0, "net_imports": 10.0}}}]},
                      open(os.path.join(work, "readings.json"), "w"))
            with self.assertRaises(SystemExit):
                lb.merge(b, work, sleep=lambda s: None)


HARNESS = r"""
import { fillReadings, filesByStamp, stampOf } from "%s";
const job = JSON.parse(await new Promise((ok) => { let s = ""; process.stdin.on("data", (d) => (s += d)); process.stdin.on("end", () => ok(s)); }));
const bytes = (b64) => Uint8Array.from(Buffer.from(b64, "base64"));
const D = "https://nemweb.com.au/Reports/Current/DispatchIS_Reports/", S = "https://nemweb.com.au/Reports/Current/Dispatch_SCADA/";
function nemweb(answers, calls) {
  return async (url, init) => {
    calls.push({ url, ua: init.headers["User-Agent"] });
    const a = answers[url] || { status: 404 };
    return new Response(a.status === 200 ? (a.b64 ? bytes(a.b64) : new TextEncoder().encode(a.text)) : null, { status: a.status });
  };
}
const ok = { [D]: { status: 200, text: job.dlist }, [D + job.dname]: { status: 200, b64: job.dzip },
             [S]: { status: 200, text: job.slist }, [S + job.sname]: { status: 200, b64: job.szip } };
const need = { date: "2026-12-18", price: [108, 109], mix: [108], check_price: [], check_mix: [] };
const out = { stamp: [stampOf("2026-12-18", 0), stampOf("2026-12-18", 108), stampOf("2026-12-18", 287)],
              stamps: [...filesByStamp(job.dlist, "PUBLIC_DISPATCHIS").keys()] };
{ const calls = [], pauses = [];
  const rec = await fillReadings(need, job.units, nemweb(ok, calls), { pace: 2000, sleep: async (ms) => pauses.push(ms) });
  out.normal = { rec, calls, pauses }; }
{ const calls = [];
  const rec = await fillReadings(need, job.units, nemweb({ ...ok, [D + job.dname]: { status: 429 } }, calls), { sleep: async () => {} });
  out.refused = { rec, calls: calls.length }; }
// Interconnectors: an interval no link has, filled from the same dispatch file, fetched once.
{ const calls = [];
  const ends = { "vic1-nsw1": { id: "VIC1-NSW1", from: "VIC1", to: "NSW1" } };
  const rec = await fillReadings({ date: "2026-12-18", price: [108], mix: [], link: [108], ends, check_price: [], check_mix: [] }, job.units,
    nemweb(ok, calls), { sleep: async () => {} });
  out.links = { rec, calls: calls.map((c) => c.url) }; }
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class ReadingAemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dname = "PUBLIC_DISPATCHIS_202612180905_0000000501234567.zip"
        sname = "PUBLIC_DISPATCHSCADA_202612180905_0000000501234570.zip"
        job = {"dlist": listing("DispatchIS_Reports", ["PUBLIC_DISPATCHIS_202612180900_0000000501234560.zip", dname]),
               "slist": listing("Dispatch_SCADA", [sname]), "dname": dname, "sname": sname,
               "dzip": zipped("PUBLIC_DISPATCHIS.CSV", DISPATCH_CSV), "szip": zipped("PUBLIC_DISPATCHSCADA.CSV", SCADA_CSV), "units": UNITS}
        out = subprocess.run(["node", "--input-type=module", "-e", HARNESS % (ROOT / "scripts" / "live_backfill.mjs").as_uri()],
                             input=json.dumps(job), capture_output=True, text=True, timeout=60)
        if out.returncode:
            raise AssertionError(out.stderr)
        cls.r = json.loads(out.stdout)

    def test_interconnectors_from_the_same_dispatch_file(self):
        lk = self.r["links"]
        self.assertEqual(lk["calls"].count("https://nemweb.com.au/Reports/Current/DispatchIS_Reports/PUBLIC_DISPATCHIS_202612180905_0000000501234567.zip"), 1,
                         "one dispatch file for the interval's prices and its links")
        reading = lk["rec"]["readings"][0]
        self.assertEqual(reading["slot"], 108)
        self.assertEqual(reading["links"]["vic1-nsw1"]["flow"], 999, "flow from AEMO's physical (intervention) run when there is one")
        self.assertEqual(reading["links"]["vic1-nsw1"]["price_to"], 95.12, "the price at each end from the same file")

    def test_names_and_slots(self):
        self.assertEqual(self.r["stamp"], ["202612180005", "202612180905", "202612190000"])
        self.assertEqual(self.r["stamps"], ["202612180900", "202612180905"])

    def test_one_file_at_a_time_from_nemweb_only_with_the_panels_reading(self):
        n = self.r["normal"]
        urls = [c["url"] for c in n["calls"]]
        self.assertTrue(all(u.startswith("https://nemweb.com.au/Reports/Current/") for u in urls))
        self.assertEqual(len(urls), 4, "two listings, the dispatch file for 09:05 (09:10 isn't listed) and the unit output file")
        self.assertEqual(n["pauses"], [2000] * 3, "a pause between requests")
        self.assertEqual({c["ua"] for c in n["calls"]}, {"nem2050-explorer/live-panel (+https://nemdata.gencost2050.au)"})
        rec = n["rec"]
        self.assertEqual(rec["missing"], [{"kind": "price_demand", "slot": 109}])
        self.assertEqual([(x["kind"], x["slot"], x["interval"]) for x in rec["readings"]],
                         [("price_demand", 108, "2026-12-18T09:05"), ("mix", 108, "2026-12-18T09:05")])
        self.assertEqual(rec["readings"][0]["regions"]["nsw"], {"price": 95.12, "demand": 8123.5, "net_imports": 512.3})
        self.assertEqual(rec["readings"][1]["regions"]["nsw"]["charging"], -130.0)

    def test_a_refusal_stops_at_once(self):
        r = self.r["refused"]
        self.assertEqual(r["rec"]["refused"]["status"], 429)
        self.assertEqual(r["calls"], 3, "the two listings, then the refused file, and nothing after")
        self.assertEqual(r["rec"]["readings"], [])


if __name__ == "__main__":
    unittest.main()
