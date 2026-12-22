"""The live panel and the collectors side by side for three hours (nemdata/src/live.js at :02, collect.js at :03), on a made-up NEMWEB:
never more than six requests in 5 minutes, no file or listing asked for twice, and rooftop solar and notices looked for on time even
when AEMO lists every second file late."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from test_collect import DISPATCH_CSV, NOTICE  # noqa: E402
from test_live import SCADA_CSV, zipped  # noqa: E402

JS = r"""
import * as L from "@/live.js";
import * as C from "@/collect.js";
import { readFileSync } from "node:fs";
const job = JSON.parse(readFileSync(process.argv[2], "utf8")), bytes = (b) => Uint8Array.from(Buffer.from(b, "base64")), wait = async () => {};
function bucket(files) {
  const m = new Map(Object.entries(files).map(([k, v]) => [k, { v: typeof v === "string" ? v : JSON.stringify(v) }]));
  return { m, async get(k) { const o = m.get(k); return o ? { customMetadata: o.meta, text: async () => o.v, arrayBuffer: async () => o.v } : null; }, async head(k) { return m.has(k) ? {} : null; },
    async put(k, v, o = {}) { m.set(k, { v, meta: o.customMetadata }); }, async delete(ks) { [].concat(ks).forEach((k) => m.delete(k)); },
    async list({ prefix, limit = 1000 }) { return { objects: [...m.keys()].filter((k) => k.startsWith(prefix)).slice(0, limit).map((key) => ({ key })) }; } };
}
const nem = (now) => new Date(now + 10 * 3600e3).toISOString().slice(0, 16), T0 = Date.parse("2026-12-17T23:02:00Z");   // 9:02 am
const out = {}, SIZE = { DISPATCHIS: 125e3, DISPATCHSCADA: 126e3, ROOFTOP: 337e3, MKTNOTICE: 309e3 };   // AEMO's listings, bytes
for (const [mode, late, stop] of [["on time", () => 0, 1e9], ["late", (k) => (k % 2 ? 9 : 0), 1e9], ["collectors stop", () => 0, 12]]) {
  const B = bucket({ "live/units.json": { units: job.units }, "_collect/status.json": { roof: { since: "2026-12-18T08:30" }, earlier: { waiting: 0 }, notices: { last: 1000, looked: new Date(T0).toISOString(), queue: [] }, started_at: "2026-12-17T22:58:00Z", counted_at: "2026-12-17T22:58:00Z", backlog: { dispatch: [], scada: [] } } });
  const asked = [], runs = [], serve = (now, who) => async (url) => {
    asked.push([nem(now), who, url.split("/Reports/Current/")[1] || url]);
    const t = nem(now), out_ = (n) => job.at[n] && new Date(Date.parse(`${job.at[n]}:00Z`) + (/DISPATCH/.test(n) ? late(job.order[n]) : 1) * 60e3).toISOString().slice(0, 16) <= t;
    if (url.endsWith("/")) { const want = { [L.DISPATCH_DIR]: "DISPATCHIS", [L.SCADA_DIR]: "DISPATCHSCADA", [C.ROOFTOP_DIR]: "ROOFTOP", [C.NOTICES_DIR]: "MKTNOTICE" }[url]; return new Response(Object.keys(job.at).filter((n) => want && n.includes(want) && out_(n)).join("<br>") + " ".repeat(SIZE[want] || 0)); }
    const n = url.split("/").pop();
    return n.includes("MKTNOTICE") ? new Response(job.notice.replaceAll("147533", n.split(".R")[1])) : job.files[n] && out_(n) ? new Response(bytes(job.files[n])) : new Response(null, { status: 404 });
  };
  for (let i = 0; i < 36; i += 1) {
    const at = asked.length, now = T0 + i * 300e3;
    const p = await L.tick({ SITE: B }, now, serve(now, "panel")), n = asked.length - at;
    if (i < stop) await C.collect({ SITE: B }, now + 60e3, serve(now + 60e3, "collectors"), wait);
    runs.push([n, asked.length - at - n, p.mix, p.scada.interval]);
  }
  const held = (k) => [...B.m.keys()].filter((x) => x.startsWith(`_collect/${k}/2026-12-18/`)).map((x) => +x.slice(-8, -5)).sort((a, b) => a - b), day = JSON.parse(B.m.get("live/day/nsw/2026-12-18.json").v);
  out[mode] = { asked, runs, held: { dispatch: held("dispatch"), scada: held("scada") }, panel: { price: day.price.map((v, i) => (v == null ? -1 : i)).filter((i) => i >= 0), mix: day.output.coal.map((v, i) => (v == null ? -1 : i)).filter((i) => i >= 0) },
    roof: JSON.parse((B.m.get("_collect/rooftop/2026-12-18.json") || { v: "null" }).v), notes: Object.keys(Object.fromEntries(B.m)).filter((k) => k.includes("_collect/notices/")).length, status: JSON.parse(B.m.get("_collect/status.json").v) };
}
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class SideBySide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files, at, order = {}, {}, {}
        first = datetime(2026, 12, 18, 9, 0)
        for k in range(38):
            t = first + timedelta(minutes=5 * k)
            for kind, csv in (("DISPATCHIS", DISPATCH_CSV), ("DISPATCHSCADA", SCADA_CSV)):
                n = f"PUBLIC_{kind}_{t:%Y%m%d%H%M}_{501234000 + k:016d}.zip"
                files[n], at[n], order[n] = zipped("D.CSV", csv.replace("2026/12/18 09:05:00", f"{t:%Y/%m/%d %H:%M}:00")), f"{t:%Y-%m-%dT%H:%M}", k
        for k in range(7):   # out on the half hour, for the half hour before
            t = first + timedelta(minutes=30 * k)
            iv = t - timedelta(minutes=30)
            n = f"PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_{t:%Y%m%d%H%M}00_{555000 + k:016d}.zip"
            rows = [f'D,ROOFTOP,ACTUAL,2,"{iv:%Y/%m/%d %H:%M}:00",{r},100,1,MEASUREMENT,"x"' for r in ("NSW1", "QLD1", "SA1", "TAS1", "VIC1")]
            files[n], at[n] = zipped("R.CSV", "\r\n".join(["C,X", "I,ROOFTOP,ACTUAL,2,INTERVAL_DATETIME,REGIONID,POWER,QI,TYPE,LASTCHANGED", *rows, "C,END"])), f"{t:%Y-%m-%dT%H:%M}"
        for k in range(6):
            t = first + timedelta(minutes=25 * k + 7)
            at[f"NEMITWEB1_MKTNOTICE_20261218.R{1001 + k}"] = f"{t:%Y-%m-%dT%H:%M}"
        job = {"files": files, "at": at, "order": order, "notice": NOTICE, "units": {"COAL1": ["nsw", "coal", "G"], "WIND1": ["nsw", "wind", "G"], "BATT1": ["sa", "battery", "B"]}}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "job.json").write_text(json.dumps(job))
            f = Path(d) / "t.mjs"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            r = subprocess.run(["node", str(f), str(Path(d) / "job.json")], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def gaps(self, mode, word, last="2026-12-18T12:00"):
        times = [datetime.fromisoformat(t) for t, _, u in self.r[mode]["asked"] if u == word]
        return max((b - a).total_seconds() / 60 for a, b in zip(times, times[1:]))

    def test_never_more_than_six_requests_and_nothing_twice(self):
        for mode, r in self.r.items():
            self.assertLessEqual(max(a + b for a, b, *_ in r["runs"]), 6, mode)
            files = [u for _, _, u in r["asked"] if not u.endswith("/")]
            self.assertEqual(len(files), len(set(files)), f"{mode}: a file asked for twice: {sorted(x for x in files if files.count(x) > 1)[:4]}")
        for mode in ("on time", "late"):
            who = [w for _, w, u in self.r[mode]["asked"] if u == "DispatchIS_Reports/"]
            self.assertEqual((len(who), set(who)), (36, {"panel"}), "the dispatch folder is listed once a run, by the panel")
            self.assertLessEqual(sum(u == "Dispatch_SCADA/" for _, _, u in self.r[mode]["asked"]), 37, "and the unit output folder about once a run")

    def test_every_interval_is_held(self):
        for mode in ("on time", "late"):
            h = self.r[mode]["held"]
            for kind in ("dispatch", "scada"):
                self.assertEqual(h[kind][:-1], list(range(h[kind][0], h[kind][0] + len(h[kind]) - 1)), f"{mode}, {kind}: no hole")
                self.assertGreaterEqual(len(h[kind]), 34, f"{mode}, {kind}")
            p = self.r[mode]["panel"]
            self.assertGreaterEqual((len(p["price"]), len(p["mix"])), (34, 17), "the panel's own files too, from what the collectors hold")

    def test_rooftop_solar_and_notices_on_time_even_when_files_are_late(self):
        for mode, most in (("on time", 15), ("late", 20)):
            self.assertLessEqual(self.gaps(mode, "Market_Notice/"), most, mode)
            r = self.r[mode]
            roof = [i for i, v in enumerate(r["roof"]["measurement"]["nsw"]) if v is not None]
            self.assertEqual(roof, list(range(16, 22)), f"{mode}: every half hour out so far")
            for half in range(1, 6):   # each within 15 minutes of coming out
                due = datetime(2026, 12, 18, 9, 0) + timedelta(minutes=30 * half)
                got = next(datetime.fromisoformat(t) for t, _, u in r["asked"] if f"MEASUREMENT_{due:%Y%m%d%H%M}" in u)
                self.assertLessEqual((got - due).total_seconds() / 60, 15, f"{mode}: {due:%H:%M}")

    def test_the_panel_carries_on_alone(self):
        r = self.r["collectors stop"]
        self.assertGreaterEqual(len(r["panel"]["price"]), 35)
        alone = r["runs"][14:]
        self.assertTrue(all(a <= 3 and b == 0 for a, b, *_ in alone))
        mix = [i for i in r["panel"]["mix"] if i > 108 + 14]
        self.assertTrue(mix and all(b - a <= 2 for a, b in zip(mix, mix[1:])), f"the mix every 10 minutes, as before: {mix}")


if __name__ == "__main__":
    unittest.main()
