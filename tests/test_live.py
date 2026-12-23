"""The data site's live panel (nemdata/src/live.js), run in Node with made-up AEMO files, a fake NEMWEB and a
fake public bucket: reading listings, zips and AEMO's CSV format; at most three requests per run, one after
another, with the panel's own user-agent; taking turns for unit output; pausing on any refusal and falling
back to the dispatch file alone; the switch-off file; the daily job's refusal; and "AEMO data delayed".
"""
import base64
import io
import json
import shutil
import subprocess
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIVE = ROOT / "nemdata" / "src" / "live.js"

DISPATCH_CSV = "\r\n".join([
    "C,NEMP.WORLD,DISPATCHIS,AEMO,PUBLIC,2026/12/18,09:00:34,0000000501234567,DISPATCHIS,0000000501234561",
    "I,DISPATCH,CASE_SOLUTION,2,SETTLEMENTDATE,RUNNO,INTERVENTION,CASESUBTYPE",
    'D,DISPATCH,CASE_SOLUTION,2,"2026/12/18 09:05:00",1,0,',
    "I,DISPATCH,PRICE,5,SETTLEMENTDATE,RUNNO,REGIONID,DISPATCHINTERVAL,INTERVENTION,RRP,EEP",
    'D,DISPATCH,PRICE,5,"2026/12/18 09:05:00",1,NSW1,20261218107,0,95.123,0',
    'D,DISPATCH,PRICE,5,"2026/12/18 09:05:00",1,NSW1,20261218107,1,9999,0',
    'D,DISPATCH,PRICE,5,"2026/12/18 09:05:00",1,VIC1,20261218107,0,-12.5,0',
    "I,DISPATCH,REGIONSUM,9,SETTLEMENTDATE,RUNNO,REGIONID,DISPATCHINTERVAL,INTERVENTION,TOTALDEMAND,AVAILABLEGENERATION,NETINTERCHANGE",
    'D,DISPATCH,REGIONSUM,9,"2026/12/18 09:05:00",1,NSW1,20261218107,0,8123.45,12000,-512.34',
    'D,DISPATCH,REGIONSUM,9,"2026/12/18 09:05:00",1,VIC1,20261218107,0,5000,9000,512.34',
    "I,DISPATCH,CONSTRAINT,5,SETTLEMENTDATE,RUNNO,CONSTRAINTID,DISPATCHINTERVAL,INTERVENTION,RHS",
    'D,DISPATCH,CONSTRAINT,5,"2026/12/18 09:05:00",1,"N>>N-NIL_A",20261218107,0,"1,234"',
    "I,DISPATCH,INTERCONNECTORRES,3,SETTLEMENTDATE,RUNNO,INTERCONNECTORID,DISPATCHINTERVAL,INTERVENTION,METEREDMWFLOW,MWFLOW,EXPORTLIMIT,IMPORTLIMIT",
    'D,DISPATCH,INTERCONNECTORRES,3,"2026/12/18 09:05:00",1,VIC1-NSW1,20261218107,0,500,512.34,1350.04,-400',
    'D,DISPATCH,INTERCONNECTORRES,3,"2026/12/18 09:05:00",1,VIC1-NSW1,20261218107,1,500,999,1350,-400',
    'C,"END OF REPORT",14',
]) + "\r\n"

SCADA_CSV = "\r\n".join([
    "C,NEMP.WORLD,DISPATCHSCADA,AEMO,PUBLIC,2026/12/18,09:00:20,0000000501234570,DISPATCHSCADA,0000000501234565",
    "I,DISPATCH,UNIT_SCADA,1,SETTLEMENTDATE,DUID,SCADAVALUE,LASTCHANGED",
    'D,DISPATCH,UNIT_SCADA,1,"2026/12/18 09:05:00",COAL1,1000.04,"2026/12/18 09:00:10"',
    'D,DISPATCH,UNIT_SCADA,1,"2026/12/18 09:05:00",WIND1,-2,"2026/12/18 09:00:10"',
    'D,DISPATCH,UNIT_SCADA,1,"2026/12/18 09:05:00",BATT1,-30,"2026/12/18 09:00:10"',
    'D,DISPATCH,UNIT_SCADA,1,"2026/12/18 09:05:00",PUMP1,100,"2026/12/18 09:00:10"',
    'D,DISPATCH,UNIT_SCADA,1,"2026/12/18 09:05:00",SOLV,40,"2026/12/18 09:00:10"',
    'D,DISPATCH,UNIT_SCADA,1,"2026/12/18 09:05:00",NEWBIE,5,"2026/12/18 09:00:10"',
    'C,"END OF REPORT",8',
]) + "\r\n"

UNITS = {"COAL1": ["nsw", "coal", "G"], "WIND1": ["nsw", "wind", "G"], "BATT1": ["nsw", "battery", "B"],
         "PUMP1": ["nsw", "other", "L"], "SOLV": ["vic", "solar", "G"]}

D_NAME = "PUBLIC_DISPATCHIS_202612180905_0000000501234567.zip"
S_NAME = "PUBLIC_DISPATCHSCADA_202612180905_0000000501234570.zip"


def zipped(name: str, text: str) -> str:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name, text)
    return base64.b64encode(buf.getvalue()).decode()


def listing(folder: str, names: list[str]) -> str:
    rows = "".join(f'Thursday, December 18, 2026  9:00 AM        21543 <A HREF="/Reports/Current/{folder}/{n}">{n}</A><br>' for n in names)
    return f"<html><body><pre>{rows}</pre></body></html>"


HARNESS = r"""
import { newest, unzipFirst, readDispatch, readScada, tick, serveNow, slotOf, UA, DISPATCH_DIR, SCADA_DIR } from "%s";
const job = JSON.parse(await new Promise((ok) => { let s = ""; process.stdin.on("data", (d) => (s += d)); process.stdin.on("end", () => ok(s)); }));
const bytes = (b64) => Uint8Array.from(Buffer.from(b64, "base64"));
const out = {};
out.newest = newest(job.dlist, "PUBLIC_DISPATCHIS");
out.dispatch = readDispatch(await unzipFirst(bytes(job.dzip)));
out.scada = readScada(await unzipFirst(bytes(job.szip)), job.units);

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
// A fake NEMWEB: each URL answers as given; every call is recorded in order, with its user-agent.
function nemweb(answers, calls) {
  return async (url, init) => {
    calls.push({ url, ua: init.headers["User-Agent"], at: calls.length });
    const a = answers[url] || { status: 404 };
    if (a.throw) throw Object.assign(new Error("timeout"), { name: "TimeoutError" });
    const body = a.b64 ? bytes(a.b64) : new TextEncoder().encode(a.text || "");
    return new Response(a.status === 200 ? body : null, { status: a.status });
  };
}
const ok = {
  [DISPATCH_DIR]: { status: 200, text: job.dlist },
  [DISPATCH_DIR + job.dname]: { status: 200, b64: job.dzip },
  [SCADA_DIR]: { status: 200, text: job.slist },
  [SCADA_DIR + job.sname]: { status: 200, b64: job.szip },
};
const T0 = Date.parse("2026-12-17T23:02:00Z");  // 9:02 am NEM time
const units = JSON.stringify({ units: job.units });

// Normal running: run 1 lists and fetches the dispatch file and lists unit output; run 2 finds no new
// dispatch file and fetches the unit output file the listing named.
{
  const index = JSON.stringify({ links: { "vic1-nsw1": { id: "VIC1-NSW1", from: "VIC1", to: "NSW1" }, "t-v-mnsp1": { id: "T-V-MNSP1", from: "TAS1", to: "VIC1" } } });
  const B = bucket({ "live/units.json": units, "live/day/nsw/2026-11-17.json": "{}", "live/day/nsw/2026-11-18.json": "{}", "index.json": index,
                     "live/link/vic1-nsw1/2026-11-17.json": "{}" }), calls = [];
  const s1 = await tick({ SITE: B }, T0, nemweb(ok, calls));
  const c1 = calls.length;
  const days = (B2) => Object.fromEntries([...B2.m.keys()].filter((k) => k.startsWith("live/day/")).sort().map((k) => [k, JSON.parse(B2.m.get(k))]));
  const after1 = days(B);
  const s2 = await tick({ SITE: B }, T0 + 300000, nemweb(ok, calls));
  out.kept = { after1: Object.keys(after1), after2: days(B),
    links: Object.fromEntries([...B.m.keys()].filter((k) => k.startsWith("live/link/")).sort().map((k) => [k, JSON.parse(B.m.get(k))])) };
  out.normal = { calls, c1, s1, s2, now: JSON.parse(B.m.get("live/now.json")),
    served: serveNow(JSON.parse(B.m.get("live/now.json")), JSON.parse(B.m.get("live/status.json")), T0 + 300000) };
}
// A refusal: stop, wait 30 minutes, then the dispatch file alone; further refusals double the wait.
{
  const B = bucket({ "live/units.json": units }), calls = [];
  const refused = { ...ok, [DISPATCH_DIR]: { status: 403 } };
  const r1 = await tick({ SITE: B }, T0, nemweb(refused, calls));
  const during = calls.length;
  await tick({ SITE: B }, T0 + 10 * 60000, nemweb(ok, calls));
  const stillWaiting = calls.length - during;
  const before = calls.length;
  const r3 = await tick({ SITE: B }, T0 + 31 * 60000, nemweb(ok, calls));
  const after = calls.slice(before).map((c) => c.url);
  const r4 = await tick({ SITE: B }, T0 + 36 * 60000, nemweb({ ...ok, [DISPATCH_DIR]: { status: 429 } }, calls));
  out.refusal = { r1, stillWaiting, r3, after, r4, served: serveNow(JSON.parse(B.m.get("live/now.json")), r1, T0 + 60000) };
}
// Switched off, or the daily job refused: no requests at all.
{
  const calls = [];
  const off = await tick({ SITE: bucket({ "live/off.json": "{}" }) }, T0, nemweb(ok, calls));
  const daily = await tick({ SITE: bucket({ "status.json": JSON.stringify({ aemo_refusal: { code: 403 } }) }) }, T0, nemweb(ok, calls));
  out.held = { calls: calls.length, off, daily };
}
// A timeout or a server error skips that 5 minutes only.
{
  const B = bucket({ "live/units.json": units }), calls = [];
  const t = await tick({ SITE: B }, T0, nemweb({ ...ok, [DISPATCH_DIR + job.dname]: { throw: true } }, calls));
  const e = await tick({ SITE: B }, T0 + 300000, nemweb({ ...ok, [DISPATCH_DIR]: { status: 503 } }, calls));
  out.failures = { t, e, calls: calls.length };
}
// "AEMO data delayed": price and demand after 20 minutes, the mix after 25.
{
  const now = { price_demand: { interval: "2026-12-18T09:05", regions: { nsw: { price: 1 } } }, mix: { interval: "2026-12-18T09:05", regions: {} } };
  const at = (min) => serveNow(now, {}, Date.parse("2026-12-17T23:00:00Z") + min * 60000);
  out.delayed = { m13: at(13), m19: at(19), m21: at(21), m24: at(24), m26: at(26) };
}
out.slots = ["2026-12-18T00:05", "2026-12-18T09:05", "2026-12-19T00:00"].map(slotOf);
out.UA = UA;
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Live(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        job = {"dlist": listing("DispatchIS_Reports", ["PUBLIC_DISPATCHIS_202612180855_0000000501234500.zip", D_NAME,
                                                       "PUBLIC_DISPATCHIS_202612180900_0000000501234560.zip"]),
               "slist": listing("Dispatch_SCADA", [S_NAME, "PUBLIC_DISPATCHSCADA_202612180900_0000000501234562.zip"]),
               "dname": D_NAME, "sname": S_NAME, "dzip": zipped("PUBLIC_DISPATCHIS.CSV", DISPATCH_CSV),
               "szip": zipped("PUBLIC_DISPATCHSCADA.CSV", SCADA_CSV), "units": UNITS}
        out = subprocess.run(["node", "--input-type=module", "-e", HARNESS % LIVE.as_uri()], input=json.dumps(job),
                             capture_output=True, text=True, timeout=60)
        if out.returncode:
            raise AssertionError(out.stderr)
        cls.r = json.loads(out.stdout)

    def test_newest_file_in_a_listing(self):
        self.assertEqual(self.r["newest"]["name"], D_NAME)

    def test_reading_the_dispatch_file(self):
        d = self.r["dispatch"]
        self.assertEqual(d["interval"], "2026-12-18T09:05")
        self.assertEqual(d["regions"]["nsw"], {"price": 95.12, "demand": 8123.5, "net_imports": 512.3}, "the price from the pricing run, not the intervention run")
        self.assertEqual(d["regions"]["vic"]["price"], -12.5)
        self.assertEqual(d["links"], {"vic1-nsw1": 999}, "flow from AEMO's physical (intervention) run when there is one")
        self.assertEqual(d["limits"], {"vic1-nsw1": [1350.0, -400.0]}, "the export and import limits, from the physical run")

    def test_reading_unit_output_by_the_day_files_rules(self):
        s = self.r["scada"]
        nsw = s["regions"]["nsw"]
        self.assertEqual((nsw["coal"], nsw["wind"], nsw["battery"], nsw["other"]), (1000.0, 0, 0, 0))
        self.assertEqual(nsw["charging"], -130.0, "battery charging and pumping below zero")
        self.assertEqual(s["regions"]["vic"]["solar"], 40.0)
        self.assertEqual(s["left_out"], ["NEWBIE"], "a unit not on the list is left out and named")

    def test_at_most_three_requests_one_after_another_with_its_own_user_agent(self):
        n = self.r["normal"]
        urls = [c["url"] for c in n["calls"]]
        self.assertEqual(n["c1"], 3)
        self.assertEqual(urls[:3], ["https://nemweb.com.au/Reports/Current/DispatchIS_Reports/",
                                    "https://nemweb.com.au/Reports/Current/DispatchIS_Reports/" + D_NAME,
                                    "https://nemweb.com.au/Reports/Current/Dispatch_SCADA/"])
        self.assertEqual(urls[3:], ["https://nemweb.com.au/Reports/Current/DispatchIS_Reports/",
                                    "https://nemweb.com.au/Reports/Current/Dispatch_SCADA/" + S_NAME],
                         "no new dispatch file, so the second run makes two requests: the listing and the unit output file")
        self.assertEqual({c["ua"] for c in n["calls"]}, {self.r["UA"]})
        self.assertIn("live-panel", self.r["UA"])

    def test_each_reading_kept_by_region_and_day(self):
        k = self.r["kept"]
        self.assertEqual(self.r["slots"], [["2026-12-18", 0], ["2026-12-18", 108], ["2026-12-18", 287]])
        self.assertEqual(k["after1"], ["live/day/nsw/2026-11-18.json", "live/day/nsw/2026-12-18.json", "live/day/vic/2026-12-18.json"],
                         "run 1 read price and demand for NSW and Victoria; the file from 31 days before is removed")
        days = k["after2"]
        self.assertEqual(sorted(days), ["live/day/nsw/2026-11-18.json"] + [f"live/day/{r}/2026-12-18.json" for r in ("nsw", "qld", "sa", "tas", "vic")])
        nsw = days["live/day/nsw/2026-12-18.json"]
        self.assertEqual((nsw["region"], nsw["date"], nsw["first_interval_end"], len(nsw["price"])), ("NSW1", "2026-12-18", "2026-12-18T00:05", 288))
        self.assertEqual((nsw["price"][108], nsw["demand"][108], nsw["net_imports"][108]), (95.12, 8123.5, 512.3))
        self.assertEqual(sum(v is not None for v in nsw["price"]), 1, "every other slot stays empty, never zero")
        self.assertEqual((nsw["output"]["coal"][108], nsw["charging"][108]), (1000.0, -130.0))
        self.assertEqual(sum(v is not None for v in nsw["output"]["coal"]), 1)
        qld = days["live/day/qld/2026-12-18.json"]
        self.assertEqual(sum(v is not None for v in qld["price"]), 0, "no price for Queensland in the made-up file")
        self.assertIn("AEMO", nsw["credit"])

    def test_each_links_day_kept_from_the_same_dispatch_file(self):
        links = self.r["kept"]["links"]
        self.assertEqual(sorted(links), ["live/link/vic1-nsw1/2026-12-18.json"],
                         "only the link in the file; the file from 31 days before is removed; no extra request")
        f = links["live/link/vic1-nsw1/2026-12-18.json"]
        self.assertEqual((f["link"], f["from"], f["to"], f["date"], f["first_interval_end"], len(f["flow"])),
                         ("VIC1-NSW1", "VIC1", "NSW1", "2026-12-18", "2026-12-18T00:05", 288))
        self.assertEqual((f["flow"][108], f["export_limit"][108], f["import_limit"][108], f["price_from"][108], f["price_to"][108]),
                         (999, 1350.0, -400.0, -12.5, 95.12), "flow from the physical run, the price at each end from the pricing run")
        self.assertEqual(sum(v is not None for v in f["flow"]), 1, "every other slot stays empty, never zero")
        self.assertTrue(f["live"])
        self.assertIn("replaced by AEMO's final figures", f["label"])
        self.assertEqual(len(self.r["normal"]["calls"]), 5, "still at most three requests a run")

    def test_figures_written_and_served(self):
        n = self.r["normal"]
        self.assertEqual(n["now"]["price_demand"]["regions"]["nsw"]["price"], 95.12)
        self.assertEqual(n["now"]["mix"]["regions"]["nsw"]["coal"], 1000.0)
        self.assertEqual(n["now"]["mix"]["units_left_out"], 1)
        self.assertNotIn("delayed", n["served"]["price_demand"])
        self.assertNotIn("delayed", n["served"]["mix"])
        self.assertIn("without rooftop solar", n["served"]["label"])
        self.assertEqual(n["s2"]["dispatch"]["file"], D_NAME)
        self.assertEqual(n["s2"]["scada"]["file"], S_NAME)
        self.assertEqual([q["status"] for q in n["s2"]["requests"]], [200, 200], "every answer is recorded")

    def test_a_refusal_pauses_then_dispatch_alone_and_doubles(self):
        r = self.r["refusal"]
        self.assertEqual(r["r1"]["refusals"], 1)
        self.assertEqual(r["r1"]["mode"], "dispatch only")
        self.assertEqual(r["r1"]["pause_until"], "2026-12-17T23:32:00Z", "30 minutes")
        self.assertEqual(r["stillWaiting"], 0, "nothing asked while waiting")
        self.assertTrue(all("Dispatch_SCADA" not in u for u in r["after"]), "the dispatch file alone afterwards")
        self.assertEqual(len(r["after"]), 2)
        self.assertEqual((r["r4"]["refusals"], r["r4"]["pause_until"]), (2, "2026-12-18T00:38:00Z"), "the second refusal waits twice as long")
        self.assertEqual(r["served"]["price_demand"], {"delayed": True, "last_good": "2026-12-18T09:05"}, "after a refusal: delayed, no numbers")

    def test_switched_off_or_the_daily_job_refused_means_no_requests(self):
        h = self.r["held"]
        self.assertEqual(h["calls"], 0)
        self.assertTrue(h["off"]["off"])
        self.assertIn("refusal", h["daily"]["paused"])

    def test_timeouts_and_server_errors_skip_one_run_only(self):
        f = self.r["failures"]
        self.assertEqual((f["t"]["refusals"], f["t"]["mode"], f["t"]["pause_until"]), (0, "full", None))
        self.assertEqual((f["e"]["refusals"], f["e"]["mode"]), (0, "full"))
        self.assertEqual(f["calls"], 3, "dispatch listing and file (timed out), then the listing (503)")

    def test_aemo_data_delayed(self):
        d = self.r["delayed"]
        self.assertNotIn("delayed", d["m13"]["price_demand"], "one late price file doesn't blank the front page")
        self.assertNotIn("delayed", d["m19"]["price_demand"])
        self.assertEqual(d["m21"]["price_demand"], {"delayed": True, "last_good": "2026-12-18T09:05"})
        self.assertNotIn("delayed", d["m21"]["mix"])
        self.assertNotIn("delayed", d["m24"]["mix"], "the mix's normal 10-minute rhythm never shows as delayed")
        self.assertEqual(d["m26"]["mix"], {"delayed": True, "last_good": "2026-12-18T09:05"})


if __name__ == "__main__":
    unittest.main()
