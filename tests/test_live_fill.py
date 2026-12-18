"""The live panel fills its own gaps (nemdata/src/live.js): four hours of runs every 5 minutes against a
made-up NEMWEB that publishes a file for each interval, with three runs missed as a deploy might miss
them. Every gap fills on a later run, from files named in listings the panel already had; no run makes
more than three requests; and the mix's readings never grow more than 15 minutes apart.
"""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from tests.test_live import DISPATCH_CSV, SCADA_CSV, UNITS

ROOT = Path(__file__).resolve().parent.parent
LIVE = ROOT / "nemdata" / "src" / "live.js"

HARNESS = r"""
import { tick, emptySlots, mayFill, slotOf, UA, DISPATCH_DIR, SCADA_DIR } from "%s";
const job = JSON.parse(await new Promise((ok) => { let s = ""; process.stdin.on("data", (d) => (s += d)); process.stdin.on("end", () => ok(s)); }));
const out = {};

// A zip holding one stored (uncompressed) file, as unzipFirst reads them.
function zip(name, text) {
  const data = new TextEncoder().encode(text), nm = new TextEncoder().encode(name);
  const local = new Uint8Array(30 + nm.length + data.length), lv = new DataView(local.buffer);
  lv.setUint32(0, 0x04034b50, true); lv.setUint32(18, data.length, true); lv.setUint32(22, data.length, true); lv.setUint16(26, nm.length, true);
  local.set(nm, 30); local.set(data, 30 + nm.length);
  const cd = new Uint8Array(46 + nm.length), cv = new DataView(cd.buffer);
  cv.setUint32(0, 0x02014b50, true); cv.setUint32(20, data.length, true); cv.setUint32(24, data.length, true); cv.setUint16(28, nm.length, true);
  cd.set(nm, 46);
  const end = new Uint8Array(22), ev = new DataView(end.buffer);
  ev.setUint32(0, 0x06054b50, true); ev.setUint16(8, 1, true); ev.setUint16(10, 1, true); ev.setUint32(12, cd.length, true); ev.setUint32(16, local.length, true);
  const z = new Uint8Array(local.length + cd.length + end.length);
  z.set(local, 0); z.set(cd, local.length); z.set(end, local.length + cd.length);
  return z;
}
function bucket(files) {
  const m = new Map(Object.entries(files));
  return {
    m,
    async get(k) { return m.has(k) ? { text: async () => m.get(k) } : null; },
    async head(k) { return m.has(k) ? {} : null; },
    async put(k, v) { m.set(k, String(v)); },
    async delete(k) { m.delete(k); },
  };
}

// NEM time, as "YYYY-MM-DDTHH:MM", of a moment; a file name's 12-digit time; AEMO's time in its CSVs.
const nem = (ms) => new Date(ms + 36e6).toISOString().slice(0, 16);
const stampOf = (iv) => iv.replace(/[-T:]/g, "");
const csvTime = (iv) => `${iv.slice(0, 4)}/${iv.slice(5, 7)}/${iv.slice(8, 10)} ${iv.slice(11)}:00`;
const nameOf = (kind, iv) => `PUBLIC_${kind}_${stampOf(iv)}_${String(5e8 + Date.parse(iv + ":00Z") / 6e4).padStart(16, "0")}.zip`;
// The made-up NEMWEB at moment t: a file for every interval from 07:00 that ended at least 30 s before.
const FIRST = Date.parse("2026-12-17T21:00:00Z");  // 07:00 NEM time
function published(t) {
  const out = [];
  for (let e = FIRST; e <= t - 30000; e += 300000) out.push(nem(e));
  return out;
}
function nemweb(t, calls) {
  const ivs = published(t);
  const listing = (folder, kind) => `<html><body><pre>${ivs.map((iv) => { const n = nameOf(kind, iv); return `Friday  <A HREF="/Reports/Current/${folder}/${n}">${n}</A><br>`; }).join("")}</pre></body></html>`;
  return async (url, init) => {
    const call = { url, ua: init.headers["User-Agent"], status: 200 };
    calls.push(call);
    if (url === DISPATCH_DIR) return new Response(listing("DispatchIS_Reports", "DISPATCHIS"), { status: 200 });
    if (url === SCADA_DIR) return new Response(listing("Dispatch_SCADA", "DISPATCHSCADA"), { status: 200 });
    for (const [dir, kind, csv] of [[DISPATCH_DIR, "DISPATCHIS", job.dcsv], [SCADA_DIR, "DISPATCHSCADA", job.scsv]]) {
      const iv = ivs.find((x) => dir + nameOf(kind, x) === url);
      if (iv) return new Response(zip(`PUBLIC_${kind}.CSV`, csv.split("2026/12/18 09:05:00").join(csvTime(iv))), { status: 200 });
    }
    call.status = 404;
    return new Response(null, { status: 404 });
  };
}

// Four hours of runs, two minutes after each 5-minute mark, with three runs missed (two in a row), on a
// day already complete up to 06:55 (price every 5 minutes, the mix every 10).
{
  const blank = () => new Array(288).fill(null);
  const seed = { region: "NSW1", date: "2026-12-18", price: blank(), demand: blank(), net_imports: blank(),
    output: Object.fromEntries(["coal", "gas", "hydro", "wind", "solar", "battery", "other"].map((g) => [g, blank()])), charging: blank() };
  for (let i = 0; i <= 82; i += 1) { seed.price[i] = 50; seed.demand[i] = 7000; seed.net_imports[i] = 0; }
  for (let i = 0; i <= 82; i += 2) { seed.output.coal[i] = 5000; seed.charging[i] = 0; }
  const B = bucket({ "live/units.json": JSON.stringify({ units: job.units }), "live/day/nsw/2026-12-18.json": JSON.stringify(seed) });
  const missed = new Set(["08:32", "08:37", "09:47"]);
  const runs = [];
  for (let t = Date.parse("2026-12-17T21:02:00Z"); t <= Date.parse("2026-12-18T01:02:00Z"); t += 300000) {
    if (missed.has(nem(t).slice(11))) continue;
    const calls = [];
    const st = await tick({ SITE: B }, t + 1500, nemweb(t + 1500, calls));
    runs.push({ at: nem(t).slice(11), calls, filled: st.filled, empty: st.empty, turn: st.turn });
  }
  const nsw = JSON.parse(B.m.get("live/day/nsw/2026-12-18.json"));
  const vic = JSON.parse(B.m.get("live/day/vic/2026-12-18.json"));
  out.sim = { runs, nsw, vic, status: JSON.parse(B.m.get("live/status.json")) };
}

// Gaps found, and when a fill may happen.
{
  const day = { price: new Array(288).fill(1), demand: new Array(288).fill(1), output: { coal: new Array(288).fill(null) }, charging: new Array(288).fill(null) };
  for (const i of [107, 101, 99]) { day.price[i] = null; }       // 09:00, 08:30 and 08:20
  for (let i = 0; i < 288; i += 2) day.output.coal[i] = 1;       // every 10 minutes (slots 0, 2, ...)
  for (const i of [94, 96, 98]) day.output.coal[i] = null;       // no readings 07:55 to 08:15
  const B = bucket({ "live/day/nsw/2026-12-18.json": JSON.stringify(day) });
  out.found = await emptySlots(B, Date.parse("2026-12-17T23:08:30Z"));  // 09:08 NEM time
  const at = (hm) => Date.parse(`2026-12-18T${hm}:00Z`) - 36e6 + 30000;
  const st = (turn, L, next = null) => ({ mode: "full", turn, scada: { interval: `2026-12-18T${L}`, next: next && `PUBLIC_DISPATCHSCADA_20261218${next.replace(":", "")}_0000000500000001.zip` } });
  out.may = {
    evenOnTime: mayFill(st(4, "09:00"), at("09:12")),
    evenLate: mayFill(st(4, "08:55"), at("09:12")),
    oddOnTime: mayFill(st(5, "08:55", "09:05"), at("09:12")),
    oddAfterFill: mayFill(st(5, "08:55", "09:05"), at("09:17")),
    oddNothingToFetch: mayFill(st(5, "08:55"), at("09:12")),
    dispatchOnly: mayFill({ ...st(4, "09:00"), mode: "dispatch only" }, at("09:12")),
    noMixYet: mayFill({ mode: "full", turn: 4, scada: { interval: null } }, at("09:12")),
  };
}
out.UA = UA;
process.stdout.write(JSON.stringify(out));
"""


def clock(i: int) -> str:
    """The end of slot i, as HH:MM."""
    m = (i + 1) * 5
    return f"{m // 60:02d}:{m % 60:02d}"


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class FillsItsOwnGaps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        job = {"dcsv": DISPATCH_CSV, "scsv": SCADA_CSV, "units": UNITS}
        out = subprocess.run(["node", "--input-type=module", "-e", HARNESS % LIVE.as_uri()], input=json.dumps(job),
                             capture_output=True, text=True, timeout=120)
        if out.returncode:
            raise AssertionError(out.stderr)
        cls.r = json.loads(out.stdout)
        cls.sim = cls.r["sim"]

    def test_every_gap_fills_on_a_later_run(self):
        nsw = self.sim["nsw"]
        first, last = 83, 127  # 07:00, and 10:40: older than 20 minutes at the last run (11:02)
        self.assertEqual([clock(i) for i in range(first, last + 1) if nsw["price"][i] is None], [],
                         "the missed runs' price and demand (08:30, 08:35, 09:45) are all filled")
        self.assertTrue(all(nsw["demand"][i] is not None for i in range(first, last + 1)))
        self.assertTrue(all(self.sim["vic"]["price"][i] is not None for i in range(first, last + 1)), "every region at once")
        filled = [(r["at"], r["filled"]["kind"], r["filled"]["interval"][11:]) for r in self.sim["runs"] if r["filled"]]
        self.assertEqual(sorted(f[2] for f in filled if f[1] == "price_demand"), ["08:30", "08:35", "09:45"])
        self.assertEqual([f[2] for f in filled if f[1] == "mix"], ["08:30"], "the one 20-minute break in the mix")
        self.assertTrue(all(r["filled"]["ok"] for r in self.sim["runs"] if r["filled"]))
        when = {f[2] + f[1]: f[0] for f in filled}
        self.assertLessEqual(when["09:45price_demand"], "10:02", "a single missed run's gap fills within about 15 minutes")

    def test_the_mix_stays_at_most_15_minutes_apart(self):
        coal = self.sim["nsw"]["output"]["coal"]
        read = [i for i, v in enumerate(coal) if v is not None]
        read = [i for i in read if i >= 82]  # from the seeded day's last reading, 06:55
        apart = [(clock(a), clock(b)) for a, b in zip(read, read[1:]) if b - a > 3]
        self.assertEqual(apart, [], "no two readings more than 15 minutes apart, once the gap is filled")
        self.assertGreater(sum(1 for a, b in zip(read, read[1:]) if b - a == 2), 15, "mostly every 10 minutes")

    def test_never_more_than_three_requests_and_only_files_it_was_shown(self):
        runs = self.sim["runs"]
        self.assertEqual(len(runs), 46)
        self.assertLessEqual(max(len(r["calls"]) for r in runs), 3)
        calls = [c for r in runs for c in r["calls"]]
        self.assertEqual({c["ua"] for c in calls}, {self.r["UA"]})
        self.assertEqual([c["url"] for c in calls if c["status"] != 200], [], "every file it asked for was in a listing")
        self.assertEqual(sum(r["calls"][0]["url"].endswith("DispatchIS_Reports/") for r in runs), 46, "each run starts with the listing")

    def test_status_records_counts_not_figures(self):
        st = self.sim["status"]
        self.assertEqual(st["empty"], {"price": 0, "mix": 0})
        self.assertIsNone(st["filled"])
        self.assertNotIn("regions", json.dumps(st))

    def test_gaps_found(self):
        f = self.r["found"]
        self.assertEqual([iv[11:] for iv in f["price"]], ["08:30", "08:20"], "newest first; 09:00 is under 10 minutes old")
        self.assertEqual([iv[11:] for iv in f["mix"]], ["08:15", "08:10", "08:05", "08:00", "07:55"],
                         "no reading within 5 minutes, between readings at 07:45 and 08:25")

    def test_when_a_fill_may_happen(self):
        m = self.r["may"]
        self.assertTrue(m["evenOnTime"]["ok"], "a listing turn with the mix on time")
        self.assertFalse(m["evenLate"]["ok"], "the mix 15 minutes behind: a fill would leave 20")
        self.assertTrue(m["oddOnTime"]["ok"])
        self.assertFalse(m["oddAfterFill"]["ok"], "the file named is 10 minutes old: read it first")
        self.assertEqual(m["oddNothingToFetch"], {"ok": True, "spare": True})
        self.assertFalse(m["dispatchOnly"]["ok"], "after a refusal, no fills")
        self.assertFalse(m["noMixYet"]["ok"])


if __name__ == "__main__":
    unittest.main()
