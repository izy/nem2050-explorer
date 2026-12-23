"""The collectors beside the live panel (nemdata/src/collect.js), run in Node with made-up AEMO files, a fake NEMWEB and a
fake public bucket: everything kept from a dispatch file and a unit output file; one request at a time, after the panel's
run, at most three, and six with the panel's; gaps filled from the last 24 hours; held off by a refusal and stopped
for good by a third in a day; an alert when they stop or fall behind; their own off switch; and their files let past the builds' check, never served."""
import base64
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
from test_live import SCADA_CSV, listing, zipped  # noqa: E402

DISPATCH_CSV = "\r\n".join([
    "C,NEMP.WORLD,DISPATCHIS,AEMO,PUBLIC,2026/12/18,09:00:34,0000000501234567,DISPATCHIS,0000000501234561",
    "I,DISPATCH,PRICE,5,SETTLEMENTDATE,RUNNO,REGIONID,DISPATCHINTERVAL,INTERVENTION,RRP,RAISE6SECRRP,RAISE60SECRRP,RAISE5MINRRP,RAISEREGRRP,LOWER6SECRRP,LOWER60SECRRP,LOWER5MINRRP,LOWERREGRRP,RAISE1SECRRP,LOWER1SECRRP",
    'D,DISPATCH,PRICE,5,"2026/12/18 09:05:00",1,NSW1,20261218107,0,95.12345,1,2,3,4,5,6,7,8,9,',
    'D,DISPATCH,PRICE,5,"2026/12/18 09:05:00",1,NSW1,20261218107,1,9999,0,0,0,0,0,0,0,0,0,0',
    'D,DISPATCH,PRICE,5,"2026/12/18 09:05:00",1,VIC1,20261218107,0,-12.5,0,0,0,0,0,0,0,0,0,0',
    "I,DISPATCH,REGIONSUM,9,SETTLEMENTDATE,RUNNO,REGIONID,DISPATCHINTERVAL,INTERVENTION,TOTALDEMAND,AVAILABLEGENERATION,NETINTERCHANGE",
    'D,DISPATCH,REGIONSUM,9,"2026/12/18 09:05:00",1,NSW1,20261218107,1,8200,12000,-500',
    'D,DISPATCH,REGIONSUM,9,"2026/12/18 09:05:00",1,NSW1,20261218107,0,8123.45,12000,-512.34',
    "I,DISPATCH,INTERCONNECTORRES,3,SETTLEMENTDATE,RUNNO,INTERCONNECTORID,DISPATCHINTERVAL,INTERVENTION,METEREDMWFLOW,MWFLOW,EXPORTLIMIT,IMPORTLIMIT",
    'D,DISPATCH,INTERCONNECTORRES,3,"2026/12/18 09:05:00",1,VIC1-NSW1,20261218107,0,500,512.34567,1350.04,-400',
    "I,DISPATCH,CONSTRAINT,5,SETTLEMENTDATE,RUNNO,CONSTRAINTID,DISPATCHINTERVAL,INTERVENTION,RHS,MARGINALVALUE,VIOLATIONDEGREE,LASTCHANGED,DUID,GENCONID_EFFECTIVEDATE,GENCONID_VERSIONNO,LHS",
    'D,DISPATCH,CONSTRAINT,5,"2026/12/18 09:05:00",1,"N>>N-NIL_A",20261218107,0,1234.5,-80.25,0,"2026/12/18 09:00:34",,,,1234.4',
    'D,DISPATCH,CONSTRAINT,5,"2026/12/18 09:05:00",1,"SLACK",20261218107,0,10,0,0,"2026/12/18 09:00:34",,,,5',
    'D,DISPATCH,CONSTRAINT,5,"2026/12/18 09:05:00",1,"BROKEN",20261218107,0,10,0,3,"2026/12/18 09:00:34",,,,13',
    'D,DISPATCH,CONSTRAINT,5,"2026/12/18 09:05:00",1,"PHYSICAL",20261218107,1,10,-5,0,"2026/12/18 09:00:34",,,,10',
    'C,"END OF REPORT",14',
]) + "\r\n"


def _forecast() -> str:
    """AEMO's pre-dispatch file: three half hours for two regions, the network limits last, as AEMO writes them."""
    ends = ["2026/12/18 09:30:00", "2026/12/18 10:00:00", "2026/12/19 04:00:00"]
    price = {"NSW1": ["95.12345", "", "-4.5"], "VIC1": ["20", "21", "22"]}
    rows = ["C,NEMP.WORLD,PREDISPATCHIS,AEMO,PUBLIC,2026/12/18,09:02:05,0000000555667667,PREDISPATCHIS,0000000555667661",
            "I,PREDISPATCH,LOCAL_PRICE,1,PREDISPATCHSEQNO,DATETIME,DUID", 'D,PREDISPATCH,LOCAL_PRICE,1,2026121811,"2026/12/18 09:30:00",ADPBA1',
            "I,PREDISPATCH,REGION_PRICES,2,PREDISPATCHSEQNO,RUNNO,REGIONID,PERIODID,INTERVENTION,RRP,LASTCHANGED,DATETIME"]
    rows += [f'D,PREDISPATCH,REGION_PRICES,2,2026121811,1,{r},{i + 1:02d},{n},{v if n == 0 else 9999},"x","{t}"' for r, vs in price.items() for i, (t, v) in enumerate(zip(ends, vs)) for n in (0, 1)]
    rows += ["I,PREDISPATCH,REGION_SOLUTION,9,PREDISPATCHSEQNO,RUNNO,REGIONID,PERIODID,INTERVENTION,TOTALDEMAND,NETINTERCHANGE,DATETIME,SS_SOLAR_CLEAREDMW,SS_WIND_CLEAREDMW"]
    rows += [f'D,PREDISPATCH,REGION_SOLUTION,9,2026121811,1,NSW1,{i + 1:02d},0,{8000.06 + i},{-500 + 500 * i},"{t}",{10 * i},{100.25 + i}' for i, t in enumerate(ends)]
    rows += ["I,PREDISPATCH,INTERCONNECTOR_SOLN,3,PREDISPATCHSEQNO,RUNNO,INTERCONNECTORID,PERIODID,INTERVENTION,MWFLOW,DATETIME,EXPORTLIMIT,IMPORTLIMIT",
             f'D,PREDISPATCH,INTERCONNECTOR_SOLN,3,2026121811,1,VIC1-NSW1,01,0,500.04,"{ends[0]}",1350.04,-400',
             "I,PREDISPATCH,CONSTRAINT_SOLUTION,5,PREDISPATCHSEQNO,RUNNO,CONSTRAINTID,PERIODID"]
    rows += [f"D,PREDISPATCH,CONSTRAINT_SOLUTION,5,2026121811,1,C{k},{k % 65}" for k in range(20000)]
    return "\r\n".join([*rows, 'C,"END OF REPORT",1']) + "\r\n"


FORECAST_CSV = _forecast()


def _roof_forecast(made: str, first: str, base: float, days: int = 8) -> str:
    """AEMO's rooftop solar forecast: a row for each half hour of eight days and each region, the parts of Queensland and Tasmania too.
    The n-th half hour's average is base + n MW; New South Wales' third is blank. The columns are in no particular order."""
    at = datetime.strptime(first, "%Y/%m/%d %H:%M")
    rows = [f"C,NEMP.WORLD,ROOFTOP_PV_FORECAST,AEMO,PUBLIC,{made.replace(' ', ',')}:12,0000000555667667,ROOFTOP_PV_FORECAST,0000000555667661",
            "I,ROOFTOP,FORECAST,1,VERSION_DATETIME,REGIONID,INTERVAL_DATETIME,POWERPOE50,POWERMEAN,POWERPOELOW,POWERPOEHIGH,LASTCHANGED"]
    for reg in ("NSW1", "QLD1", "QLDC", "SA1", "TAS1", "TASN", "VIC1"):
        for n in range(48 * days):
            mw = "" if (reg, n) == ("NSW1", 2) else f"{base + n + 0.04:.3f}" if len(reg) < 5 and reg not in ("QLDC", "TASN") else "9999"
            rows.append(f'D,ROOFTOP,FORECAST,1,"{made}:00",{reg},"{at + timedelta(minutes=30 * n):%Y/%m/%d %H:%M}:00",7777,{mw},0,8888,"{made}:12"')
    return "\r\n".join([*rows, 'C,"END OF REPORT",1']) + "\r\n"


NOTICE = """-------------------------------------------------------------------
                           MARKET NOTICE
-------------------------------------------------------------------

From :              AEMO
To   :              NEMITWEB1
Creation Date :     22/12/2026     23:14:11

-------------------------------------------------------------------

Notice ID               :         147533
Notice Type ID          :         RECLASSIFY CONTINGENCY
Notice Type Description :         Reclassify contingency events
Issue Date              :         22/12/2026
External Reference      :         Reclassification: a line in VIC1 due to Lightning.

-------------------------------------------------------------------

Reason :

AEMO ELECTRICITY MARKET NOTICE

Region: VIC1

Duration: 22/12/2026 23:14 until further notice


-------------------------------------------------------------------
END OF REPORT
-------------------------------------------------------------------
"""


def name(kind: str, stamp: str) -> str:
    return f"PUBLIC_{kind}_{stamp}_0000000501234567.zip"


HARNESS = r"""
import fs from "node:fs";
const C = await import(process.argv[1]), L = await import(process.argv[2]), worker = await import(process.argv[3]), F = await import(process.argv[1].replace("collect.js", "forecast.js"));
const job = JSON.parse(fs.readFileSync(process.argv[4], "utf8"));
const bytes = (b64) => Uint8Array.from(Buffer.from(b64, "base64"));
function bucket(files = {}) {
  const m = new Map(Object.entries(files).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const raw = new Map();
  return { m, raw, puts: [], async get(k) { if (raw.has(k)) return { ...raw.get(k), arrayBuffer: async () => raw.get(k).body }; return m.has(k) ? { text: async () => m.get(k) } : null; }, async head(k) { return m.has(k) ? {} : null; },
    async put(k, v, o = {}) { if (typeof v === "string") m.set(k, v); else raw.set(k, { body: v, customMetadata: o.customMetadata }); this.puts.push(k); }, async delete(ks) { [].concat(ks).forEach((k) => { m.delete(k); raw.delete(k); }); },
    async list({ prefix, limit }) { return { objects: [...m.keys()].filter((k) => k.startsWith(prefix)).slice(0, limit).map((key) => ({ key })) }; } };
}
// One request at a time: a second one while the first is open is an error. Files are made up for the time in their name.
function nemweb(state, calls) {
  let open = 0;
  return async (url, init) => {
    if (open) throw new Error("two requests at once");
    open += 1; await null; open -= 1;
    calls.push([url.replace("https://nemweb.com.au/Reports/Current/", ""), init.headers["User-Agent"]]);
    const status = state.status && state.status(url);
    if (status === "timeout") throw Object.assign(new Error("t"), { name: "TimeoutError" });
    if (status) return new Response(null, { status });
    if (url === L.SCADA_DIR) return new Response(state.scada ? state.scada() : job.slist);
    if (url === L.DISPATCH_DIR) return new Response(state.dispatch ? state.dispatch() : job.dlist);
    if (url === C.ROOFTOP_DIR) return new Response(state.roof ? state.roof() : "");
    if (url === C.ROOF_WEEKS_DIR) return new Response(state.weeks ? state.weeks() : "");
    if (url === C.NOTICES_DIR) return new Response(state.notices ? state.notices() : "");
    if (url.startsWith(C.NOTICES_DIR)) return new Response(job.notice.replaceAll("147533", url.split(".R")[1]));
    if (url.endsWith("/")) return new Response(state.folders ? state.folders(url) : "");
    const key = url.split("/").pop();
    return key in job.files ? new Response(bytes(job.files[key])) : new Response(null, { status: 404 });
  };
}
const T0 = Date.parse("2026-12-17T23:03:00Z");  // 9:03 am NEM time
const live = (at, extra = {}) => ({ checked_at: new Date(at).toISOString(), dispatch: { file: job.d }, scada: { next: job.s }, requests: [1, 2, 3], ...extra });
const nopause = async () => {};
// Rooftop solar, notices and the forecasts as if just looked at, so a test of something else sees only its own requests.
const full = Object.fromEntries(["nsw", "qld", "sa", "tas", "vic"].map((k) => [k, Array(48).fill(1)]));
const held99 = { made_at: "2099-01-01T00:00", found: "2099" };
const quiet = (now) => ({ notices: { last: 1, looked: new Date(now + 6 * 3600e3).toISOString(), queue: [] }, roof: { since: "2099" }, forecast: { first: "2099" }, roof_forecast: held99, earlier: { waiting: 0 } });
const out = { constants: { cron: C.COLLECT_CRON, per: C.PER_RUN, total: C.TOTAL_PER_RUN } };
const run = async (files, state = {}, now = T0) => { files = { ...files, "_collect/status.json": { ...(state.all ? {} : quiet(now)), ...(files["_collect/status.json"] || {}) } }; const B = bucket(files), calls = []; const st = await C.collect({ SITE: B }, now, nemweb(state, calls), nopause); return { st, calls, B, files: [...B.m.keys()].filter((k) => k.startsWith("_collect/")).sort() }; };
const show = ({ st, calls, files }) => ({ note: st.note, stopped: st.stopped, requests: st.requests, calls, files });
{
  const r = await run({ "live/status.json": live(T0 - 40e3) });
  out.both = { ...show(r), dispatch: JSON.parse(r.B.m.get(C.keyFor("dispatch", "2026-12-18T09:05"))), scada: JSON.parse(r.B.m.get(C.keyFor("scada", "2026-12-18T09:05"))),
    health: await C.collectHealth({ SITE: r.B }), wroteOnlyItsOwn: r.B.puts.every((k) => k.startsWith("_collect/")), panelUntouched: r.B.m.get("live/status.json") === JSON.stringify(live(T0 - 40e3)) };
  // The same file again: nothing is fetched twice.
  const calls = [];
  const again = await C.collect({ SITE: r.B }, T0 + 60e3, nemweb({}, calls), nopause);
  out.again = { calls: calls.map((c) => c[0]), note: again.note };
}
{
  // The day files against the panel's own reading of the same two files (src/live.js), slot by slot; then a missed interval
  // put in later from its own file, and a fault in the day files that leaves everything else as it was.
  const map = { COAL1: ["nsw", "coal", "G"], WIND1: ["sa", "wind", "G"], BATT1: ["sa", "battery", "B"], PUMP1: ["qld", "hydro", "L"], SOLV: ["vic", "solar", "G"] };
  const ends = { "vic1-nsw1": { id: "VIC1-NSW1", from: "VIC1", to: "NSW1" } }, base = { "live/status.json": live(T0 - 40e3), "live/units.json": { units: map } };
  const dt = L.readDispatch(await L.unzipFirst(bytes(job.files[job.d]))), sc = L.readScada(await L.unzipFirst(bytes(job.files[job.s])), map), P = bucket();
  await L.keepReadings(P, [{ kind: "price_demand", interval: dt.interval, regions: dt.regions, links: Object.fromEntries(Object.entries(L.linkFigures(dt, ends)).map(([k, v]) => [k, { ...v, ends: ends[k] }])) },
    { kind: "mix", interval: sc.interval, regions: sc.regions }], T0);
  const r = await run(base), J = (B, k) => JSON.parse(B.m.get(k)), day = J(r.B, "_collect/day/2026-12-18.json");
  const same = [];
  for (const k of ["nsw", "qld", "sa", "tas", "vic"]) {
    const panel = P.m.has(`live/day/${k}/2026-12-18.json`) ? J(P, `live/day/${k}/2026-12-18.json`) : null, ours = day.regions[k];
    if (panel) for (const f of ["price", "demand", "net_imports", "charging", "output"]) same.push(JSON.stringify(panel[f]) === JSON.stringify(ours[f]));
  }
  const pl = J(P, "live/link/vic1-nsw1/2026-12-18.json"), ol = day.links["vic1-nsw1"];
  for (const f of ["flow", "export_limit", "import_limit"]) same.push(JSON.stringify(pl[f]) === JSON.stringify(ol[f]));
  same.push(pl.price_from[108] === day.regions.vic.price[108], pl.price_to[108] === day.regions.nsw.price[108]);
  out.gather = { same, held: r.st.gathered, nsw: [day.regions.nsw.price[108], day.regions.nsw.output.coal[108], day.regions.nsw.price[107]], sa: [day.regions.sa.charging[108], day.regions.sa.output.wind[108]],
    fcas: J(r.B, "_collect/fcas/2026-12-18.json").regions.nsw.map((x) => x[108]), units: J(r.B, "_collect/units/2026-12-18/09.json").units.COAL1, limits: J(r.B, "_collect/limits/2026-12-18/09.json").slots };
  // 8:55 am is held (from before the day files) and isn't in the day's file: this run puts it in, asking AEMO for nothing more.
  const older = { ...J(r.B, C.keyFor("dispatch", "2026-12-18T09:05")), interval: "2026-12-18T08:55" }, first = r.calls.length;
  const late = await run({ ...base, [C.keyFor("dispatch", "2026-12-18T08:55")]: older, "_collect/status.json": { started_at: "2026-12-17T22:00:00Z", counted_at: "2026-12-17T22:55:00Z", last: {} } });
  out.late = { calls: late.calls.length === first, held: J(late.B, "_collect/day/2026-12-18.json").held.dispatch.slice(104, 110), price: J(late.B, "_collect/day/2026-12-18.json").regions.nsw.price.slice(106, 109), left: late.st.backlog };
  const damaged = await run({ ...base, "_collect/day/2026-12-18.json": "not json" });
  const small = bucket({ ...base, "_collect/status.json": quiet(T0) }), put = small.put.bind(small), calls = [];
  small.put = async (k, v) => { if (k.startsWith("_collect/day/")) throw new Error("no room"); return put(k, v); };
  const st = await C.collect({ SITE: small }, T0, nemweb({}, calls), nopause);
  out.fault = { damaged: [damaged.st.gather_error, J(damaged.B, "_collect/day/2026-12-18.json").regions.nsw.price[108]],
    full: [st.gather_error, small.m.has(C.keyFor("dispatch", "2026-12-18T09:05")), small.m.has("_collect/status.json"), st.note, calls.length] };
}
out.listed = show(await run({ "live/status.json": live(T0 - 40e3, { scada: { next: null } }) }));
out.budget = show(await run({ "live/status.json": live(T0 - 40e3, { requests: [1, 2, 3, 4, 5] }) }));
out.waits = show(await run({ "live/status.json": live(T0 - 6 * 60e3) }));
out.none = show(await run({}));
out.off = show(await run({ "live/status.json": live(T0 - 40e3), "_collect/off.json": "{}" }));
out.paused = show(await run({ "live/status.json": live(T0 - 40e3, { paused: "waiting" }) }));
out.daily = show(await run({ "live/status.json": live(T0 - 40e3), "status.json": { aemo_refusal: { code: 403 } } }));
{
  const T1 = Date.parse("2026-12-24T01:03:00Z"), at = (min) => new Date(T1 - min * 60e3).toISOString().replace(".000", "");
  out.panelRefused = show(await run({ "live/status.json": live(T1 - 40e3, { last_refusal: { at: at(20), what: "dispatch listing", status: 403 } }) }, {}, T1));
}
out.panelRefusedLongAgo = show(await run({ "live/status.json": live(T0 - 40e3, { last_refusal: { at: "2026-12-19T00:00:00Z", what: "dispatch listing", status: 403 } }) }));
{
  // Refusals after the release: 30 minutes' wait, then 60; the third in 24 hours stops it for good. Spread over days, they don't.
  const T1 = Date.parse("2026-12-23T23:03:00Z"), M = 60e3, no = { status: (u) => (u.includes("SCADA/PUBLIC") ? 403 : null) };
  const r = await run({ "live/status.json": live(T1 - 40e3) }, no, T1), B = r.B;
  const go = async (min, state = {}) => {
    const now = T1 + min * M, calls = [], n = 1000 + min;
    // A new file each time, so a file left out after two refusals isn't what is tested here.
    B.m.set("live/status.json", JSON.stringify(live(now - 40e3, { scada: { next: `PUBLIC_DISPATCHSCADA_${new Date(now + 600 * M).toISOString().slice(0, 16).replace(/\D/g, "")}_000000050123${n}.zip` } })));
    const st = await C.collect({ SITE: B }, now, nemweb(state, calls), nopause);
    return { note: st.note, calls: calls.length, until: st.wait_until, stopped: st.stopped, n: st.refusals.length };
  };
  out.refused = { first: show(r), until: r.st.wait_until, at25: await go(25), at30: await go(30, no), at85: await go(85), at90: await go(90, no), hoursOn: await go(400), dayOn: await go(2000), health: await C.collectHealth({ SITE: B }), alert: await C.collectAlerts({ SITE: B }, T1 + 95 * M) };
  const rf = (h) => ({ at: new Date(T1 - h * 3600e3).toISOString(), what: "x", status: 403 });
  const spread = await run({ "live/status.json": live(T1 - 40e3), "_collect/status.json": { ...quiet(T1), refusals: [rf(30), rf(26), rf(3)] } }, {}, T1);
  out.spread = { calls: spread.calls.length, n: spread.st.refusals.length, stopped: spread.st.stopped };
  // The same file refused twice is left out, and the rest go on.
  const S1 = { "live/status.json": live(T1 - 40e3), "_collect/status.json": { ...quiet(T1), bad: { [job.s]: 2 } } }, two = await run(S1, no, T1), calls2 = [];
  two.B.m.set("live/status.json", JSON.stringify(live(T1 + 35 * M - 40e3)));
  const after = await C.collect({ SITE: two.B }, T1 + 35 * M, nemweb(no, calls2), nopause);
  out.leftOut = { n: after.refusals.length, asked: calls2.filter((c) => c[0].endsWith(job.s)).length };
}
{
  // The alert: none while readings are fresh or it is switched off by hand; one when either collector's are late.
  const now = Date.parse("2026-12-23T05:58:00Z"), st = (d, s_, x = {}) => ({ note: null, stopped: null, last: { dispatch: { interval: d }, scada: { interval: s_ } }, roof: { newest: "2026-12-23T14:30" }, ...x });
  const panel = (iv, x = {}) => ({ dispatch: { interval: iv }, ...x });
  const is = async (c, l) => C.collectAlerts({ SITE: bucket({ "_collect/status.json": c, "live/status.json": l }) }, now);
  const F = "2026-12-23T15:55";
  out.alert = { fresh: await is(st(F, F), panel(F)), late: await is(st(F, "2026-12-23T14:05"), panel(F)), panel: await is(st(F, F), panel("2026-12-22T23:55")), roof: await is(st(F, F, { roof: { newest: "2026-12-23T09:30" } }), panel(F)),
    stopped: await is(st("2026-12-23T14:15", "2026-12-23T14:05", { stopped: { at: "2026-12-23T04:13:47Z", what: "scada file", status: 403 } }), panel(F)),
    waiting: await is(st("2026-12-23T14:15", F, { wait_until: "2026-12-23T06:30:00Z" }), panel(F)), off: await is(st("2026-12-23T14:15", F, { note: "switched off" }), panel(F)), none: await C.collectAlerts({ SITE: bucket() }, now) };
}
out.timeout = show(await run({ "live/status.json": live(T0 - 40e3) }, { status: () => "timeout" }));
{
  // Gaps: running since 8:30 am, the 8:45 files missed, the clock at 9:03. A listing names them, then a file a run.
  const status = { started_at: "2026-12-17T22:30:00Z", counted_at: null, last: { dispatch: { file: job.d, interval: "2026-12-18T09:05" }, scada: { file: job.s, interval: "2026-12-18T09:05" } } };
  const files = { "live/status.json": live(T0 - 40e3), "_collect/status.json": status };
  for (let m = 30; m <= 60; m += 5) if (m !== 45) { const iv = m < 60 ? `2026-12-18T08:${m}` : "2026-12-18T09:00"; files[C.keyFor("dispatch", iv)] = "{}"; files[C.keyFor("scada", iv)] = "{}"; }
  const r = await run(files);
  out.gaps = { ...show(r), left: r.st.gaps, filled: r.B.m.has(C.keyFor("scada", "2026-12-18T08:45")), newest: r.st.last };
  // The next run, before AEMO has published anything newer: the unit output gap is filled, and the newest files aren't fetched again.
  const calls = [], now = T0 + 300e3;
  r.B.m.set("live/status.json", JSON.stringify(live(now - 40e3)));
  const next = await C.collect({ SITE: r.B }, now, nemweb({}, calls), nopause);
  const calls2 = [], later = T0 + 600e3;
  r.B.m.set("live/status.json", JSON.stringify(live(later - 40e3)));
  await C.collect({ SITE: r.B }, later, nemweb({}, calls2), nopause);
  out.afterGaps = { calls: calls.map((c) => c[0]), newest: next.last, again: calls2.map((c) => c[0]) };
}
{
  // Files AEMO lists late, at 8:53, 8:58 and 9:03 am: 8:45 held; then 8:50 isn't listed until after 9:00 is. Run by run, unit output
  // and dispatch, the panel using three requests each time and reading the listed newest itself.
  const nameOf = (list, hm) => list.match(new RegExp(`PUBLIC_[A-Z]+_20261218${hm}_\\d+\\.zip`))[0], line = (list, hms) => hms.map((x) => `<A HREF="/x/${nameOf(list, x)}">${nameOf(list, x)}</A>`).join("<br>");
  const out2 = {};
  for (const both of [["0845", "0900"], ["0845", "0850", "0900"]]) {   // still late when the newer one is taken; or both there by then
    const B = bucket({ "_collect/status.json": { ...quiet(T0 + 3600e3), started_at: "2026-12-17T22:44:00Z", counted_at: "2026-12-17T22:44:00Z", backlog: { dispatch: [], scada: [] } } }), runs = [];
    let listed = ["0845"];
    const go = async (now) => { B.m.set("live/status.json", JSON.stringify(live(now - 40e3, { dispatch: { file: nameOf(job.dlist, listed.at(-1)) }, scada: {} }))); const calls = [];
      const st = await C.collect({ SITE: B }, now, nemweb({ scada: () => line(job.slist, listed), dispatch: () => line(job.dlist, listed) }, calls), nopause);
      runs.push({ calls: calls.map((c) => c[0]), gaps: { ...st.gaps }, held: ["08:50", "08:55"].map((x) => ["dispatch", "scada"].map((k) => B.m.has(C.keyFor(k, `2026-12-18T${x}`)))), health: (await C.collectHealth({ SITE: B })).gaps }); };
    await go(T0 - 15 * 60e3); listed = both; await go(T0); listed = ["0845", "0850", "0900"]; await go(T0 + 300e3); await go(T0 + 600e3); await go(T0 + 900e3);
    out2[both.length] = runs;
  }
  out.listedLate = out2;
}
{
  // Rooftop solar and notices, run by run from 9:03 am, the panel using three requests each time.
  const B = bucket({ "_collect/status.json": { roof: { since: "2026-12-18T08:00" }, forecast: { first: "2099" }, roof_forecast: held99, earlier: { waiting: 0 } } }), calls = [], runs = [], stamps = (h, m) => `20261218${String(h).padStart(2, "0")}${String(m).padStart(2, "0")}00`;
  const roofName = (type, h, m) => `PUBLIC_ROOFTOP_PV_ACTUAL_${type}_${stamps(h, m)}_0000000555426092.zip`;
  let out0900 = false, notes = [147531, 147532, 147533];
  const roof = () => [["08", 0], ["08", 30], ...(out0900 ? [["09", 0]] : [])].flatMap(([h, m]) => ["MEASUREMENT", "SATELLITE"].map((t) => `<A HREF="/x/${roofName(t, Number(h), m)}">${roofName(t, Number(h), m)}</A>`)).join("<br>");
  const list = () => notes.map((n) => `<A HREF="/x/NEMITWEB1_MKTNOTICE_20261218.R${n}">NEMITWEB1_MKTNOTICE_20261218.R${n}</A>`).join("<br>");
  const go = async (mins) => { const now = T0 + mins * 60e3; B.m.set("live/status.json", JSON.stringify(live(now - 40e3))); const n = calls.length; const st = await C.collect({ SITE: B }, now, nemweb({ roof, notices: list }, calls), nopause);
    runs.push(calls.slice(n).map((c) => c[0].replace(/_\d{10,}\.zip/, ".zip"))); return st; };
  for (const m of [0, 5, 10]) await go(m);
  out0900 = true;
  for (const m of [15, 20, 25, 30]) await go(m);
  notes = [...notes, 147534];
  let st; for (const m of [35, 40, 45]) st = await go(m);
  const day = JSON.parse(B.m.get("_collect/rooftop/2026-12-18.json")), nd = JSON.parse(B.m.get("_collect/notices/2026-12-22.json"));
  out.more = { runs, roof: [15, 16].map((i) => [day.measurement.nsw[i], day.measurement.sa[i], day.satellite.sa[i]]), notices: nd.notices.map((x) => x.id), one: nd.notices[0], health: await C.collectHealth({ SITE: B }), names: C.roofNames(roof()), state: st.roof };
}
{
  // The same, with listings as long as AEMO's and the next half hour not out: one long one a run, and neither kept waiting for long.
  const B = bucket({ "_collect/status.json": { roof: { since: "2026-12-18T08:00" }, forecast: { first: "2099" }, roof_forecast: held99, earlier: { waiting: 0 } } }), runs = [], long = (n) => () => " ".repeat(n);
  for (let i = 0; i < 24; i += 1) { const now = T0 + i * 300e3, calls = []; B.m.set("live/status.json", JSON.stringify(live(now - 40e3))); await C.collect({ SITE: B }, now, nemweb({ roof: long(337e3), notices: long(309e3) }, calls), nopause); runs.push(calls.map((c) => c[0]).filter((x) => x === "ROOFTOP_PV/ACTUAL/" || x === "Market_Notice/")); }
  out.long = runs;
}
{
  // AEMO's price forecast, run by run from 9:03 am, the 9:00 one held: the 9:30 one is out by 9:13. Then a damaged file, and a refusal.
  const go = async (B, mins, state) => { const now = T0 + mins * 60e3, calls = []; B.m.set("live/status.json", JSON.stringify(live(now - 40e3))); const st = await C.collect({ SITE: B }, now, nemweb(state, calls), nopause);
    return { asked: calls.map((c) => c[0]).filter((x) => x.includes("Predispatch")), held: st.forecast.made_at, bad: st.unreadable !== null, refused: st.requests.some((r) => r.status === 403) }; };
  const start = () => bucket({ "_collect/status.json": { ...quiet(T0), forecast: { first: "2026-12-18T09:00", made_at: "2026-12-18T08:32" } } });
  const old = "PUBLIC_PREDISPATCHIS_202612180900_20261218083205.zip", next = "PUBLIC_PREDISPATCHIS_202612180930_20261218090205.zip";
  let list = [old];
  const state = { folders: (u) => (u === F.FORECAST_DIR ? list.map((n) => `<A HREF="/x/${n}">${n}</A>`).join("<br>") : "") }, B = start(), runs = [];
  for (const m of [0, 5]) runs.push(await go(B, m, state));
  list = [old, next];
  for (const m of [10, 15, 20]) runs.push(await go(B, m, state));
  const kept = [...B.m.keys()].filter((k) => k.includes("forecast")), health = (await C.collectHealth({ SITE: B })).forecast;
  const damaged = start(), keep = job.files[next], bad = []; job.files[next] = btoa("this is not a zip file, but it is long enough to be looked at");
  for (const m of [5, 10, 15, 20, 25]) bad.push(await go(damaged, m, state));
  job.files[next] = keep;
  const no = start(), refusing = { ...state, status: (u) => (u.endsWith(next) ? 403 : null) }; await go(no, 5, refusing); const refused = await go(no, 10, refusing);
  out.forecast = { runs, kept, health, bad, refused, latest: JSON.parse(B.m.get(F.LATEST)), same: B.m.get(F.LATEST) === B.m.get(F.runKey("2026-12-18T09:02")), doc: await F.forecastDoc({ SITE: B }, "live/forecast/nsw.json"), none: await F.forecastDoc({ SITE: bucket() }, "live/forecast/nz.json"),
    whole: F.readForecast(await F.unzipUpTo(bytes(keep), "not there")).ends.length };
}
{
  // AEMO's rooftop solar forecast, run by run from 9:03 am. The 8:30 one is held, and the newest estimate is for the half hour to 8:00.
  const X = await import(process.argv[1].replace("collect.js", "cache.js")), D = "ROOFTOP_PV/FORECAST/", regions = ["nsw", "qld", "sa", "tas", "vic"];
  const names = { 830: "PUBLIC_ROOFTOP_PV_FORECAST_20261218083000_0000000555667111.zip", 900: "PUBLIC_ROOFTOP_PV_FORECAST_20261218090000_0000000555667667.zip", 930: "PUBLIC_ROOFTOP_PV_FORECAST_20261218093000_0000000555667999.zip" };
  const ends = ["2026-12-18T08:00", "2026-12-18T08:30", "2026-12-18T09:00", "2026-12-18T09:30"], old = { made_at: "2026-12-18T08:30", ends, regions: Object.fromEntries(regions.map((k) => [k, [1, 2, 3, 4]])), file: names[830] };
  let list = [names[830]];
  const listed = () => list.map((n) => `<A HREF="/x/${n}">${n}</A>`).join("<br>"), folders = (u) => (u === F.ROOF_FORECAST_DIR ? listed() : "");
  const start = (f = {}, x = {}) => bucket({ [F.ROOF_LATEST]: old, "_collect/status.json": { ...quiet(T0), roof: { since: "2099", newest: "2026-12-18T08:00" }, roof_forecast: { made_at: "2026-12-18T08:30", file: names[830], found: "2026-12-18T08:30", ...f }, ...x } });
  const go = async (B, mins, state = { folders }, panel = {}) => { const now = T0 + mins * 60e3, calls = []; B.m.set("live/status.json", JSON.stringify(live(now - 40e3, panel))); const st = await C.collect({ SITE: B }, now, nemweb(state, calls), nopause);
    return { asked: calls.map((c) => c[0]).filter((x) => x.startsWith(D)).map((x) => x.slice(D.length)), all: calls.map((c) => c[0]), n: calls.length, held: st.roof_forecast.made_at, since: st.roof_forecast.since, unreadable: st.unreadable, note: st.note, wait: st.wait_until }; };
  const held = (B) => JSON.parse(B.m.get(F.ROOF_LATEST));
  const B = start(), runs = [];
  for (const m of [0, 5]) runs.push(await go(B, m));
  list = [names[830], names[900]];
  for (const m of [10, 15, 20, 25, 30]) runs.push(await go(B, m));
  list.push(names[930]);
  const first = held(B);
  for (const m of [35, 40]) runs.push(await go(B, m));
  const second = held(B), health = (await C.collectHealth({ SITE: B })).forecast.rooftop;
  // Served beside the price forecast, to its last half hour, and in the MCP server's answer; without either, no column.
  const MCP = await import(process.argv[1].replace("collect.js", "mcp.js")), env = (o) => ({ SITE: bucket(o) }), price = { made_at: "2026-12-18T09:02", ends: ["2026-12-18T09:30", "2026-12-18T10:00", "2026-12-18T10:30", "2026-12-18T11:00"], regions: Object.fromEntries(regions.map((k) => [k, { price: [1, 2, 3, 4], demand: [5, 6, 7, 8], net_imports: [0, 0, 0, 0], wind: [1, 1, 1, 1], solar: [2, 2, 2, 2] }])), links: {}, updated_at: "u" };
  const tool = async (o, now) => { X.forget(); const r = await MCP.serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "price_forecast", arguments: { region: "nsw" } } }) }), env(o), now, {}, null); const c = (await r.json()).result; return c.structuredContent || JSON.parse(c.content[0].text); };
  X.forget(); const doc = await F.forecastDoc(env({ [F.LATEST]: price, [F.ROOF_LATEST]: first }), "live/forecast/nsw.json"); X.forget();
  const without = await F.forecastDoc(env({ [F.LATEST]: price }), "live/forecast/nsw.json"); X.forget();
  const broken = await F.forecastDoc(env({ [F.LATEST]: price, [F.ROOF_LATEST]: "not json" }), "live/forecast/nsw.json");
  const T1 = Date.parse("2026-12-17T23:35:00Z"), served = { doc, without: without.rooftop_solar, broken: [broken.rooftop_solar, broken.price], tool: await tool({ [F.LATEST]: price, [F.ROOF_LATEST]: first }, T1), none: await tool({ [F.LATEST]: price }, T1), old: await tool({ [F.LATEST]: price, [F.ROOF_LATEST]: { ...first, made_at: "2026-12-18T06:20" } }, T1) };
  X.forget();
  // A file that comes but isn't what is expected: left out at once, the last good one stays, and the next half hour's is asked for.
  const keep = job.files[names[900]], bad = start(), badRuns = []; list = [names[830], names[900]]; job.files[names[900]] = job.odd;
  for (const m of [5, 10, 15, 20]) badRuns.push(await go(bad, m));
  const badHeld = held(bad).made_at, badHealth = (await C.collectHealth({ SITE: bad })); list.push(names[930]); badRuns.push(await go(bad, 35)); job.files[names[900]] = keep;
  // A file that isn't there: three tries. A folder that isn't: two looks a half hour. A refusal: this step rests for the day, the others go on after the wait.
  const gone = start(), goneRuns = []; list = [names[830], names[900]]; for (const m of [5, 10, 15, 20, 25]) goneRuns.push(await go(gone, m, { folders, status: (u) => (u.endsWith(names[900]) ? 404 : null) }));
  const none = start(), noneRuns = []; for (const m of [5, 10, 15, 20, 25, 35]) noneRuns.push(await go(none, m, { folders, status: (u) => (u === F.ROOF_FORECAST_DIR ? 404 : null) }));
  const T2 = 6 * 24 * 60, no = start({ made_at: "2026-12-24T08:30" }), refused = []; for (const m of [5, 10, 25, 40, 24 * 60, 24 * 60 + 15]) refused.push(await go(no, T2 + m, { folders, status: (u) => (u.startsWith(F.ROOF_FORECAST_DIR) ? 403 : null) }));
  // An old one goes first, within the run's three requests, until four have brought nothing; a newer one waits for a request to spare.
  const late = { made_at: "2026-12-18T07:00", found: "2026-12-18T07:00" }, notes = { notices: { last: 1, looked: null, queue: [] } }, one = { requests: [1, 2, 3], scada: { next: null } };
  const order = { old: await go(start(late, notes), 5, { folders }), giving: await go(start({ ...late, since: 4 }, notes), 5, { folders }), spare: await go(start({}, notes), 5, { folders }), full: await go(start(late, notes), 5, { folders }, { requests: [1, 2, 3, 4, 5] }),
    long: await go(start({}, notes), 5, { folders, notices: () => " ".repeat(308e3) }), never: await go(start({ made_at: null, file: null, found: null }), 5, { folders }) };
  // What the reader makes of files that aren't as expected.
  const read = (text, h = null) => { try { return F.readRoofForecast(text, "2026-12-18T08:00", "2026-12-20T04:00", h); } catch (e) { return e.message; } }, ok = job.roof0900;
  const odd = { table: read(ok.replaceAll("ROOFTOP,FORECAST", "ROOFTOP,FORECAST2")), column: read(ok.replace("POWERMEAN", "POWER_MEAN")), first: read(ok.replace("C,NEMP", "X,NEMP")), times: read(ok.replaceAll(":30:00", ":35:00")), twice: read(ok.replaceAll("QLDC", "QLD1")), blank: read(ok.replace(/,7777,[\d.]*,/g, ",7777,,")),
    earlier: read(ok, null).ends[0], one: read(ok.replace(/^D,ROOFTOP,FORECAST,1,"[^"]*",SA1.*$/gm, "")).regions.sa.every((v) => v === null), empty: read("") };
  const now = T0 + 4 * 3600e3, al = { note: null, stopped: null, last: {}, roof_forecast: { made_at: "2026-12-18T09:30" } }, alert = [await C.collectAlerts({ SITE: bucket({ "_collect/status.json": al }) }, now), await C.collectAlerts({ SITE: bucket({ "_collect/status.json": { ...al, roof_forecast: { made_at: "2026-12-18T10:30" } } }) }, now)];
  out.roofForecast = { runs, first, second, health, served, bad: { runs: badRuns, held: badHeld, health: [badHealth.forecast.rooftop, badHealth.unreadable.error] }, gone: goneRuns, none: noneRuns, refused, order, odd, alert, newest: [F.newestRoof(listed()), F.newestRoof("nothing"), F.newestRoof(`${" ".repeat(9000)}${listed()}`)] };
}
{
  // Rooftop solar for earlier days: 1 December 12:30 am to 5 December midnight, but for half hours already held. A bundle of the week to
  // 30 November's last file and the next one; the half-hour files of 5 December still in the folder, one of them blank in South Australia.
  const e = { from: "2026-12-01", until: "2026-12-06T00:30" }, B = bucket({ "_collect/status.json": { ...quiet(T0), roof: { since: "2026-12-18T07:30" }, earlier: e } }), runs = [];
  const roofs = () => Object.keys(job.files).filter((k) => k.startsWith("PUBLIC_ROOFTOP") && !/MEASUREMENT_\d{8}\.zip$/.test(k)).map((n) => `<A HREF="/x/${n}">${n}</A>`).join("<br>");
  const weeks = () => ["20261119", "20261126", "20261203"].map((d) => `<A HREF="/x/PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_${d}.zip">x</A>`).join("<br>");
  let st, i = 0;
  for (; i < 90; i += 1) { const now = T0 + i * 300e3, calls = []; B.m.set("live/status.json", JSON.stringify(live(now - 40e3, { scada: {} }))); st = await C.collect({ SITE: B }, now, nemweb({ roof: roofs, weeks }, calls), nopause); runs.push(calls.map((c) => c[0])); if (st.earlier.waiting === 0) break; }
  const day = (d) => JSON.parse(B.m.get(`_collect/rooftop/2026-12-0${d}.json`) || "null"), n = (d, r, t = "measurement") => (day(d) ? day(d)[t][r].filter((v) => v != null).length : 0);
  out.earlier = { runs, held: [1, 2, 3, 4, 5].map((d) => [n(d, "nsw"), n(d, "sa"), n(d, "sa", "satellite")]), first: day(1).measurement.nsw.slice(0, 2), state: st.earlier, health: (await C.collectHealth({ SITE: B })).rooftop.earlier, left: B.m.has("_collect/rooftop-week.zip") || B.raw.has("_collect/rooftop-week.zip"), asked: runs.flat() };
}
{
  // Faults in the extra steps. Each time the run's own readings and status must be saved, before the step and after it.
  const go = async (B, state, i, first = T0) => { const now = first + i * 300e3, calls = []; B.m.set("live/status.json", JSON.stringify(live(now - 40e3, { scada: {} }))); B.puts.length = 0;
    const st = await C.collect({ SITE: B }, now, async (url, init) => { calls.push([url, B.puts.includes("_collect/status.json"), B.puts.includes("_collect/day/2026-12-18.json")]); return nemweb(state, [])(url, init); }, nopause); return { st, calls }; };
  const junk = btoa("this is not a zip file, but it is long enough to be looked at as one"), faults = {}, keep = { ...job.files };
  // A damaged weekly bundle: three tries, then left out.
  { job.files["PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_20261126.zip"] = junk;
    const B = bucket({ "_collect/status.json": { ...quiet(T0), earlier: { from: "2026-12-01", until: "2026-12-02T00:30", waiting: 48, first: "2026-12-01T00:30", queue: [], weeks: [], bundles: [["2026-11-26", "PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_20261126.zip"]], skip: [], looked: new Date(T0).toISOString() } } });
    const runs = []; for (let i = 0; i < 7; i += 1) { const { st, calls } = await go(B, {}, i); runs.push({ open: st.earlier.open, saved: JSON.parse(B.m.get("_collect/status.json")).checked_at === new Date(T0 + i * 300e3).toISOString().replace(".000", ""), error: st.extra_error, week: calls.filter(([u]) => u.includes("20261126")) }); }
    const h = (await C.collectHealth({ SITE: B })); faults.bundle = { runs, left_out: h.rooftop.earlier && h.rooftop.earlier.left_out, error: h.extra_error, day: !!B.m.get("_collect/day/2026-12-18.json") }; }
  Object.assign(job.files, keep);
  // A damaged half-hour file: the satellite one stands in.
  { const f = "PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_20261218090000_0000000555426092.zip"; job.files[f] = junk;
    const names = Object.keys(job.files).filter((k) => /20261218\d{6}_\d+\.zip$/.test(k) && k.includes("ROOFTOP")), B = bucket({ "_collect/status.json": { ...quiet(T0), roof: { since: "2026-12-18T08:30" } } });
    for (let i = 0; i < 4; i += 1) await go(B, { roof: () => names.join(" ") }, i);
    const d = JSON.parse(B.m.get("_collect/rooftop/2026-12-18.json")); faults.half = [d.measurement.nsw[16], d.satellite.nsw[16], (await C.collectHealth({ SITE: B })).unreadable !== null]; }
  Object.assign(job.files, keep);
  // A step that throws (the bucket fails it): the steps after it still run.
  { const B = bucket({ "_collect/status.json": { roof: { since: "2099" }, forecast: { first: "2099" }, earlier: { waiting: 0 }, notices: { last: 147530, queue: [[147531, "NEMITWEB1_MKTNOTICE_20261218.R147531"]] } } }), get = B.get.bind(B), put = B.put.bind(B);
    B.put = async (k, v, o) => { if (k.includes("notices/")) throw new Error("the bucket said no"); return put(k, v, o); };
    await go(B, {}, 1); const again = await go(B, {}, 2); faults.step = [again.st.extra_error, again.st.note, JSON.parse(B.m.get("_collect/status.json")).last.scada.interval]; }
  // A damaged unit output file: the run is saved, and the file is given up after three tries.
  { const f = job.s; job.files[f] = junk; const B = bucket({ "_collect/status.json": quiet(T0) }), asked = [];
    for (let i = 0; i < 6; i += 1) { const { st, calls } = await go(B, {}, i); asked.push(calls.filter(([u]) => u.endsWith(f)).length); faults.scada = [st.last.dispatch.interval, st.unreadable !== null]; }
    faults.asked = asked; }
  Object.assign(job.files, keep);
  out.faults = faults;
}
{
  // The dispatch file handed over by the panel: read from the bucket, not asked for again; a different one is asked for.
  const files = { "live/status.json": live(T0 - 40e3), "_collect/status.json": quiet(T0) };
  const go = async (name) => { const B = bucket(files), calls = []; await B.put(L.HANDOVER.dispatch, bytes(job.files[job.d]).buffer, { customMetadata: { name } }); const st = await C.collect({ SITE: B }, T0, nemweb({}, calls), nopause); return { calls: calls.map((c) => c[0]), kept: B.m.has(C.keyFor("dispatch", "2026-12-18T09:05")), note: st.note }; };
  out.handed = [await go(job.d), await go("PUBLIC_DISPATCHIS_202612180900_0000000501234567.zip")];
  const none = bucket({ ...files, "live/status.json": live(T0 - 40e3, { requests: [1, 2, 3, 4, 5, 6] }) }), calls = [];
  await none.put(L.HANDOVER.dispatch, bytes(job.files[job.d]).buffer, { customMetadata: { name: job.d } });
  await C.collect({ SITE: none }, T0, nemweb({}, calls), nopause);
  out.handed.push({ calls: calls.length, kept: none.m.has(C.keyFor("dispatch", "2026-12-18T09:05")) });
}
{
  // The morning's files: at 5:08 am nothing; from 5:13 a listing a run with a request to spare, each folder once; one not in yet again an hour later.
  const day = "2026-12-24", at = (h, m) => Date.parse(`${day}T00:00:00Z`) + (h * 60 + m) * 60e3 - 10 * 3600e3;
  const B = bucket({ "_collect/status.json": { ...quiet(at(5, 0)), rebids: { [day]: { kept: true } } } }), calls = [], row = (when, file) => `   Thursday, December ${when}        8542311 <A HREF="/Reports/CURRENT/X/${file}">${file}</A><br>`;
  let late = true;
  const folders = (url) => "<pre>" + row("23, 2026  4:16 AM", "PUBLIC_OLD_20261222_1.zip") + (url.includes("Bidmove") && late ? "" : row(url.includes("SPARSE") ? "24, 2026 5:07 AM" : url.includes("Bidmove") ? "24, 2026 12:59 PM" : "24, 2026  4:15 AM", "PUBLIC_NEW_20261223_2.zip")) + "</pre>";
  const go = async (h, m) => { const now = at(h, m); B.m.set("live/status.json", JSON.stringify(live(now - 40e3, { requests: [1, 2, 3] }))); const n = calls.length; const st = await C.collect({ SITE: B }, now, nemweb({ folders }, calls), nopause); return { asked: calls.slice(n).map((c) => c[0]).filter((u) => !u.includes("ispatch")), note: st.note }; };
  await go(5, 3);   // the first run lists unit output; every later one has a request to spare
  out.morning = { before: await go(5, 8), runs: [] };
  for (let i = 0; i < 5; i += 1) out.morning.runs.push(await go(5, 13 + 5 * i));
  late = false;
  out.morning.soon = await go(5, 43); out.morning.later = await go(6, 28); out.morning.done = await go(6, 33);
  {  // The rebids' folder, whose file isn't out yet, is looked at every ten minutes.
    const B = bucket({ "_collect/status.json": { ...quiet(at(5, 0)), morning: { [day]: Object.fromEntries(["daily_report", "unit_targets", "final_bids"].map((k) => [k, { at: `${day}T05:00`, looked: "x" }])) } } }), asked = [];
    for (let i = 0; i < 8; i += 1) { const now = at(5, 13 + 5 * i), calls = []; B.m.set("live/status.json", JSON.stringify(live(now - 40e3, { requests: [1, 2, 3], scada: {} }))); await C.collect({ SITE: B }, now, nemweb({ folders: () => row("23, 2026  5:09 AM", "PUBLIC_OLD_1.zip") }, calls), nopause); asked.push(calls.filter(([u]) => u.includes("SPARSE")).length); }
    out.morning.rebids = asked;
  }
  out.morning.health = (await C.collectHealth({ SITE: B })).morning;
  {  // The day's rebids: refused by size, tried three times, kept once.
    const key = C.rebidsKey(day), run = async (bytes, statuses) => {
      const B = bucket({ "_collect/status.json": { ...quiet(at(5, 0)), morning: { [day]: Object.fromEntries(Object.keys(C.MORNING).map((k) => [k, { at: `${day}T05:07`, file: "PUBLIC_REBIDS.zip", bytes }])) } } }), asked = [];
      for (let i = 0; i < 6; i += 1) { const now = at(5, 33 + 5 * i), calls = []; B.m.set("live/status.json", JSON.stringify(live(now - 40e3, { requests: [1, 2, 3], scada: {} }))); await C.collect({ SITE: B }, now, async (url, init) => {
        if (!url.includes("PUBLIC_REBIDS")) return nemweb({}, calls)(url, init);
        asked.push([i, JSON.parse(B.m.get("_collect/status.json")).rebids[day].tries]); const s = statuses.shift(); return s ? new Response(null, { status: s }) : new Response(new Uint8Array(1234)); }, nopause); }
      return { asked, health: (await C.collectHealth({ SITE: B })).rebids[day], kept: B.raw.has(key) ? [B.raw.get(key).body.byteLength, B.raw.get(key).customMetadata.name] : null };
    };
    out.rebids = { ok: await run(9e6, []), second: await run(9e6, [503]), never: await run(9e6, [503, 503, 503, 503]), large: await run(46e6, []) };
  }
  out.landed = [C.newestLanded(job.dlist), C.newestLanded("<pre>Tuesday, December 22, 2026 12:05 PM        22004 <A HREF=\"/R/A.zip\">A.zip</A><br>   Tuesday, December 22, 2026 12:05 AM  5 <A HREF=\"/R/B.zip\">B.zip</A>"), C.newestLanded("nothing")];
}
{
  // The Worker: the collectors' timer runs only them, the panel's never runs them; the health line; the files are never served.
  const B = bucket({ "_collect/dispatch/2026-12-18/108.json": "{}", "_collect/off.json": "{}" }), waits = [];
  const ctx = { waitUntil: (p) => waits.push(p) };
  worker.default.scheduled({ cron: C.COLLECT_CRON, scheduledTime: T0 }, { SITE: B }, ctx);
  await Promise.all(waits);
  out.timer = { jobs: waits.length, puts: B.puts };
  const env = { SITE: B, SITE_ENV: "dev" };
  const w2 = []; worker.default.scheduled({ cron: C.COLLECT_CRON, scheduledTime: T0 }, env, { waitUntil: (p) => w2.push(p) });
  out.dev = w2.length;
  const h = await worker.default.fetch(new Request("https://nemdata.gencost2050.au/health/collect"), { SITE: B }, ctx);
  out.health = { status: h.status, body: await h.json() };
  out.served = [];
  for (const p of ["/data/_collect/dispatch/2026-12-18/108.json", "/data/_collect/status.json", "/data/%5Fcollect/status.json"]) out.served.push((await worker.default.fetch(new Request("https://nemdata.gencost2050.au" + p), { SITE: B }, ctx)).status);
}
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Collectors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stamps = ["202612180845", "202612180850", "202612180900", "202612180905"]
        files = {}
        for s in stamps:
            t = f"2026/12/18 {s[8:10]}:{s[10:]}:00"
            files[name("DISPATCHIS", s)] = zipped("D.CSV", DISPATCH_CSV.replace("2026/12/18 09:05:00", t))
            files[name("DISPATCHSCADA", s)] = zipped("S.CSV", SCADA_CSV.replace("2026/12/18 09:05:00", t))
        # Rooftop solar for the half hours to 7:30, 8:00 and 8:30 am; South Australia's is blank in the 8:00 am one's measurement.
        for (h, m), iv in {(8, 0): "07:30", (8, 30): "08:00", (9, 0): "08:30"}.items():
            for kind in ("MEASUREMENT", "SATELLITE"):
                mw = lambda reg: "" if (kind, iv, reg) == ("MEASUREMENT", "08:00", "SA1") else ("700.5" if kind == "SATELLITE" else "650.125")  # noqa: B023,E731
                rows = [f'D,ROOFTOP,ACTUAL,2,"2026/12/18 {iv}:00",{reg},{mw(reg)},1,{kind},"x"' for reg in ("NSW1", "QLD1", "SA1", "TAS1", "VIC1")]
                files[f"PUBLIC_ROOFTOP_PV_ACTUAL_{kind}_20261218{h:02d}{m:02d}00_0000000555426092.zip"] = zipped("R.CSV", "\r\n".join(["C,X", "I,ROOFTOP,ACTUAL,2,INTERVAL_DATETIME,REGIONID,POWER,QI,TYPE,LASTCHANGED", *rows, "C,END"]))
        # AEMO's weekly bundles of the measurement-based files (zips in a zip), by the time in each file's name; the half hour inside ends 30 minutes before.
        def roof(at, kind, blank=False):
            iv = at - timedelta(minutes=30)
            rows = [f'D,ROOFTOP,ACTUAL,2,"{iv:%Y/%m/%d %H:%M}:00",{reg},{"" if blank and reg == "SA1" else iv.hour * 10 + iv.minute / 10},1,{kind},"x"' for reg in ("NSW1", "QLD1", "SA1", "TAS1", "VIC1")]
            return zipped("R.CSV", "\r\n".join(["C,X", "I,ROOFTOP,ACTUAL,2,INTERVAL_DATETIME,REGIONID,POWER,QI,TYPE,LASTCHANGED", *rows, "C,END"]))
        for first in (datetime(2026, 11, 26), datetime(2026, 12, 3)):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
                for k in range(48 * 2 if first.month == 12 else 336):
                    at = first + timedelta(minutes=30 * k)
                    z.writestr(f"PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_{at:%Y%m%d%H%M%S}_0000000555{k:06d}.zip", base64.b64decode(roof(at, "MEASUREMENT")))
            files[f"PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_{first:%Y%m%d}.zip"] = base64.b64encode(buf.getvalue()).decode()
        for k in range(48):   # 5 December, half hours ending 00:30 to midnight
            at = datetime(2026, 12, 5, 1) + timedelta(minutes=30 * k)
            files[f"PUBLIC_ROOFTOP_PV_ACTUAL_MEASUREMENT_{at:%Y%m%d%H%M%S}_0000000666{k:06d}.zip"] = roof(at, "MEASUREMENT", k == 20)
            files[f"PUBLIC_ROOFTOP_PV_ACTUAL_SATELLITE_{at:%Y%m%d%H%M%S}_0000000777{k:06d}.zip"] = roof(at, "SATELLITE")
        files["PUBLIC_PREDISPATCHIS_202612180930_20261218090205.zip"] = zipped("P.CSV", FORECAST_CSV)
        roof0900 = _roof_forecast("2026/12/18 09:00", "2026/12/18 09:30", 100)
        files["PUBLIC_ROOFTOP_PV_FORECAST_20261218090000_0000000555667667.zip"] = zipped("F.CSV", roof0900)
        files["PUBLIC_ROOFTOP_PV_FORECAST_20261218093000_0000000555667999.zip"] = zipped("F.CSV", _roof_forecast("2026/12/18 09:30", "2026/12/18 10:00", 200))
        job = {"roof0900": roof0900, "odd": zipped("F.CSV", roof0900.replace("POWERMEAN", "POWER_MEAN")), "notice": NOTICE, "d": name("DISPATCHIS", stamps[-1]), "s": name("DISPATCHSCADA", stamps[-1]), "files": files,
               "dlist": listing("DispatchIS_Reports", [name("DISPATCHIS", s) for s in stamps]),
               "slist": listing("Dispatch_SCADA", [name("DISPATCHSCADA", s) for s in stamps])}
        src = ROOT / "nemdata" / "src"
        with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
            json.dump(job, f)
            f.flush()
            out = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (src / "collect.js").as_uri(), (src / "live.js").as_uri(), (src / "index.js").as_uri(), f.name],
                                 capture_output=True, text=True, timeout=60)
        if out.returncode:
            raise AssertionError(out.stderr[-3000:])
        cls.r, cls.job = json.loads(out.stdout), job

    def test_everything_kept_from_the_dispatch_file(self):
        d = self.r["both"]["dispatch"]
        self.assertEqual(d["interval"], "2026-12-18T09:05")
        self.assertEqual(d["regions"]["nsw"], {"price": 95.12345, "services": [9, 1, 2, 3, 4, None, 5, 6, 7, 8], "demand": 8200, "net_imports": 500},
                         "prices from the pricing run, demand and flows from the physical one; ten services, a blank as null, never zero")
        self.assertEqual(d["links"], {"vic1-nsw1": [512.34567, 1350.04, -400]}, "as AEMO gives them, not rounded")
        self.assertEqual(d["constraints"], [["N>>N-NIL_A", -80.25, 1234.5, 1234.4, 0], ["BROKEN", 0, 10, 13, 3]], "binding or violated, from the pricing run")
        self.assertEqual((d["file"], d["read_at"]), (self.job["d"], "2026-12-17T23:03:00Z"))

    def test_every_units_output(self):
        s = self.r["both"]["scada"]
        self.assertEqual(s["units"], {"COAL1": 1000.04, "WIND1": -2, "BATT1": -30, "PUMP1": 100, "SOLV": 40, "NEWBIE": 5}, "every unit, on the panel's list or not")

    def test_the_day_files_match_the_panels_own_reading(self):
        g = self.r["gather"]
        self.assertTrue(len(g["same"]) >= 15 and all(g["same"]), g["same"])
        self.assertEqual((g["nsw"], g["sa"]), ([95.12, 1000, None], [-30, 0]), "rounded as the panel rounds, a two-way unit's use as charging, a slot with no reading null")
        self.assertEqual(g["fcas"], [9, 1, 2, 3, 4, None, 5, 6, 7, 8])
        self.assertEqual(g["units"], [1000.04] + [None] * 11, "the interval ending 09:05 is the first of its hour")
        self.assertEqual(g["limits"], {"108": [["N>>N-NIL_A", -80.25, 1234.5, 1234.4, 0], ["BROKEN", 0, 10, 13, 3]]})
        self.assertEqual(g["held"], {"2026-12-18": {"dispatch": 1, "scada": 1}})

    def test_an_interval_missed_by_the_day_file_goes_in_later(self):
        self.assertEqual(self.r["late"], {"calls": True, "held": "001010", "price": [95.12, None, 95.12], "left": {"dispatch": [], "scada": []}})

    def test_a_fault_in_the_day_files_stops_nothing_else(self):
        self.assertEqual(self.r["fault"]["damaged"], [None, 95.12], "a damaged day file is made again")
        self.assertEqual(self.r["fault"]["full"], ["no room", True, True, None, 3], "noted; the readings are kept, and the status saved")

    def test_after_the_panel_within_the_budget_and_on_its_own_keys(self):
        b = self.r["both"]
        self.assertEqual((self.r["constants"]["per"], self.r["constants"]["total"]), (3, 6))
        self.assertEqual([c[0] for c in b["calls"]], ["DispatchIS_Reports/" + self.job["d"], "Dispatch_SCADA/" + self.job["s"], "Next_Day_Offer_Energy_SPARSE/"],
                         "the names the panel already has: no listing, so the third request goes to a morning file's folder")
        self.assertTrue(all(re.match(r"nem2050-explorer/collector \(\+https://nemdata\.gencost2050\.au\)$", c[1]) for c in b["calls"]), b["calls"])
        self.assertEqual(b["files"], ["_collect/day/2026-12-18.json", "_collect/dispatch/2026-12-18/108.json", "_collect/fcas/2026-12-18.json", "_collect/limits/2026-12-18/09.json",
                                      "_collect/scada/2026-12-18/108.json", "_collect/status.json", "_collect/units/2026-12-18/09.json"])
        self.assertTrue(b["wroteOnlyItsOwn"] and b["panelUntouched"])
        self.assertEqual([c[0] for c in self.r["listed"]["calls"]], ["DispatchIS_Reports/" + self.job["d"], "Dispatch_SCADA/", "Dispatch_SCADA/" + self.job["s"]],
                         "the panel has no newer name for unit output: a listing of its own, three requests in all")
        self.assertEqual(len(self.r["budget"]["calls"]), 1, "five by the panel leaves one")
        self.assertNotIn("DispatchIS_Reports/" + self.job["d"], self.r["again"]["calls"])
        for k in ("waits", "none"):
            self.assertEqual((self.r[k]["calls"], self.r[k]["note"]), ([], "skipped: the live panel's run hadn't finished"), k)

    def test_switched_off_paused_or_refused_asks_nothing(self):
        want = {"off": "switched off", "paused": "waiting: the live panel is off or paused", "daily": "waiting: the daily update recorded a refusal from AEMO",
                "panelRefused": "waiting after a refusal from AEMO"}
        for k, note in want.items():
            self.assertEqual((self.r[k]["calls"], self.r[k]["note"]), ([], note), k)
        self.assertEqual(len(self.r["panelRefusedLongAgo"]["calls"]), 3, "a refusal from before the release that started them doesn't count")

    def test_a_refusal_holds_it_off_and_a_third_in_a_day_stops_it(self):
        r, wait, stop = self.r["refused"], "waiting after a refusal from AEMO", "stopped after a refusal from AEMO"
        self.assertEqual((r["first"]["stopped"], r["until"]), (None, "2026-12-23T23:33:00Z"))
        self.assertEqual(len(r["first"]["calls"]), 2, "never retried in the run")
        self.assertEqual((r["at25"]["note"], r["at25"]["calls"]), (wait, 0))
        self.assertEqual((r["at30"]["calls"] > 0, r["at30"]["n"], r["at30"]["until"]), (True, 2, "2026-12-24T00:33:00Z"), "the second waits twice as long")
        self.assertEqual((r["at85"]["note"], r["at85"]["calls"]), (wait, 0))
        self.assertEqual((r["at90"]["n"], r["at90"]["stopped"]["at"], r["at90"]["until"]), (3, "2026-12-24T00:33:00Z", None))
        for k in ("hoursOn", "dayOn"):
            self.assertEqual((r[k]["note"], r[k]["calls"]), (stop, 0), k)
        self.assertEqual(r["health"]["stopped"]["status"], 403)
        self.assertEqual((r["alert"][0]["kind"], "won't ask again" in r["alert"][0]["text"]), ("live_data", True))
        self.assertEqual((self.r["spread"]["n"], self.r["spread"]["stopped"]), (1, None), "refusals more than a day old don't count")
        self.assertGreater(self.r["spread"]["calls"], 0)
        self.assertEqual(self.r["leftOut"], {"n": 1, "asked": 0}, "a file refused again is left out, so it can't stop the rest")

    def test_an_alert_when_readings_stop_or_fall_behind(self):
        a = self.r["alert"]
        for k in ("fresh", "off", "none"):
            self.assertEqual(a[k], [], k)
        text = {k: a[k][0]["text"] for k in ("late", "panel", "roof", "stopped", "waiting")}
        self.assertEqual(text["late"], "Out of date: each unit's output (newest 2:05 pm). Times are NEM time.")
        self.assertIn("the front page's prices (newest 11:55 pm on 2026-12-22)", text["panel"])
        self.assertIn("rooftop solar (newest 9:30 am)", text["roof"])
        self.assertIn("stopped after AEMO refused a request (scada file, 403) at 2:13 pm", text["stopped"])
        self.assertIn("waiting after a refusal from AEMO, until 4:30 pm", text["waiting"])
        self.assertEqual({a[k][0]["kind"] for k in text}, {"live_data"})

    def test_a_timeout_ends_only_that_run(self):
        t = self.r["timeout"]
        self.assertEqual((len(t["calls"]), t["stopped"], t["note"]), (1, None, "ended early: a request failed"))

    def test_gaps_are_filled_with_requests_to_spare(self):
        g = self.r["gaps"]
        self.assertEqual([c[0] for c in g["calls"]], ["Dispatch_SCADA/", "Dispatch_SCADA/" + name("DISPATCHSCADA", "202612180845"), "DispatchIS_Reports/"],
                         "a look for a newer unit output file, which names the gap, then its file; then the listing that names the dispatch gap")
        self.assertTrue(g["filled"])
        self.assertEqual(g["left"], {"dispatch": ["2026-12-18T08:45"], "scada": []}, "the dispatch file on the next run")
        a = self.r["afterGaps"]
        self.assertIn("DispatchIS_Reports/" + name("DISPATCHIS", "202612180845"), a["calls"])
        for newest in (g["newest"], a["newest"]):
            self.assertEqual({k: v["interval"] for k, v in newest.items()}, {"dispatch": "2026-12-18T09:05", "scada": "2026-12-18T09:05"}, "a filled gap is never the newest")
        for calls in (a["calls"], a["again"]):
            self.assertFalse([c for c in calls if c.endswith("202612180905_0000000501234567.zip")], "a file already held isn't fetched again")

    def test_a_file_listed_late_is_filled_within_a_run_or_two(self):
        for n, runs in self.r["listedLate"].items():
            self.assertTrue(all(len(r["calls"]) <= 3 for r in runs), runs)
            self.assertEqual(sorted(runs[1]["gaps"]["scada"] + ["2026-12-18T08:50"] * runs[1]["held"][0][1]), ["2026-12-18T08:50", "2026-12-18T08:55"], "both passed over are gaps at once, or already in")
            self.assertGreater(runs[1]["health"]["dispatch"], 0, "and the health line says so")
            self.assertEqual(runs[3]["held"][0], [True, True], f"8:50 is in by the run after next: {runs}")
            self.assertEqual(runs[4]["gaps"], {"dispatch": ["2026-12-18T08:55"], "scada": ["2026-12-18T08:55"]}, "the one AEMO never listed stays a gap")
        both = self.r["listedLate"]["3"]
        self.assertIn("Dispatch_SCADA/" + name("DISPATCHSCADA", "202612180850"), both[2]["calls"], "unit output by the next run, the listing it needs being asked for anyway")

    def test_rooftop_solar_each_half_hour_and_new_notices(self):
        m = self.r["more"]
        rest = [[x for x in run if "ispatch" not in x and "Daily" not in x and "SPARSE" not in x] for run in m["runs"]]
        folder, note = "ROOFTOP_PV/ACTUAL/", "Market_Notice/NEMITWEB1_MKTNOTICE_20261218.R"
        file = lambda kind, stamp: f"{folder}PUBLIC_ROOFTOP_PV_ACTUAL_{kind}_20261218{stamp}00.zip"  # noqa: E731
        self.assertTrue(all(len(run) <= 3 for run in m["runs"]), m["runs"])
        self.assertEqual(rest, [[folder], [folder, file("MEASUREMENT", "0830")], [folder, file("SATELLITE", "0830")],   # 9:03, 9:08, 9:13 am: the 9:00 file isn't out
                                ["Market_Notice/", note + "147531"], [note + "147532", note + "147533"], ["Market_Notice/"],
                                [folder, file("MEASUREMENT", "0900")], [folder, "Market_Notice/"], [folder, note + "147534"], ["Market_Notice/"]],   # from 9:33 am, the next half hour
                         "at most three looks a half hour, a notice asked for once")
        self.assertEqual(m["roof"], [[650.125, None, 700.5], [650.125, 650.125, None]], "the satellite estimate only where the measurement-based one has a blank")
        self.assertEqual(m["notices"], [147531, 147532, 147533, 147534], "each once")
        self.assertEqual(m["one"], {"id": 147531, "created": "2026-12-22T23:14:11", "type": "RECLASSIFY CONTINGENCY", "type_words": "Reclassify contingency events", "reference": "Reclassification: a line in VIC1 due to Lightning.",
                                    "text": "AEMO ELECTRICITY MARKET NOTICE\n\nRegion: VIC1\n\nDuration: 22/12/2026 23:14 until further notice", "file": "NEMITWEB1_MKTNOTICE_20261218.R147531"})
        self.assertEqual((m["health"]["rooftop"]["newest"], m["health"]["notices"]["newest"]["id"], m["health"]["notices"]["waiting"]), ("2026-12-18T08:30", 147534, 0))
        self.assertEqual(list(m["names"]["measurement"]), ["2026-12-18T07:30", "2026-12-18T08:00", "2026-12-18T08:30"], "a file is for the half hour before the time in its name")

    def test_the_price_forecast_once_a_half_hour(self):
        f, folder, file = self.r["forecast"], "PredispatchIS_Reports/", "PredispatchIS_Reports/PUBLIC_PREDISPATCHIS_202612180930_20261218090205.zip"
        self.assertEqual([r["asked"] for r in f["runs"]], [[], [folder], [folder, file], [], []], "nothing until four minutes past the half hour; looked for until it is out; then once")
        self.assertEqual([r["held"] for r in f["runs"]], ["2026-12-18T08:32"] * 2 + ["2026-12-18T09:02"] * 3)
        self.assertEqual(sorted(f["kept"]), ["_collect/forecast/2026-12-18/0902.json", "_collect/forecast/latest.json"])
        self.assertTrue(f["same"])
        self.assertEqual((f["health"]["made_at"], f["none"]), ("2026-12-18T09:02", None))
        n = f["latest"]["regions"]["nsw"]
        self.assertEqual(f["latest"]["ends"], ["2026-12-18T09:30", "2026-12-18T10:00", "2026-12-19T04:00"])
        self.assertEqual((n["price"], n["demand"], n["net_imports"], n["wind"], n["solar"]), ([95.12, None, -4.5], [8000.1, 8001.1, 8002.1], [500, 0, -500], [100.3, 101.3, 102.3], [0, 10, 20]),
                         "from the pricing run; a blank is null, never zero; imports above zero")
        self.assertEqual(f["latest"]["regions"]["vic"]["demand"], [None] * 3)
        self.assertEqual(f["latest"]["links"]["vic1-nsw1"], [[500, None, None], [1350, None, None], [-400, None, None]])
        self.assertEqual((f["doc"]["region"], f["doc"]["made_at"], f["doc"]["price"], f["whole"]), ("NSW1", "2026-12-18T09:02", n["price"], 3))
        tries = [x for r in f["bad"] for x in r["asked"] if x == file]
        self.assertEqual((len(tries), f["bad"][-1]["held"], f["bad"][-1]["bad"]), (3, "2026-12-18T08:32", True), "a file that can't be read: three tries, and the last forecast stays")
        self.assertEqual((f["refused"]["refused"], f["refused"]["held"]), (True, "2026-12-18T08:32"), "a refusal ends the run, and the last forecast stays")

    def test_the_rooftop_solar_forecast_once_a_half_hour(self):
        f, folder = self.r["roofForecast"], ""
        nine, half = "PUBLIC_ROOFTOP_PV_FORECAST_20261218090000_0000000555667667.zip", "PUBLIC_ROOFTOP_PV_FORECAST_20261218093000_0000000555667999.zip"
        self.assertEqual([r["asked"] for r in f["runs"]], [[], [folder], [folder], [nine], [], [], [], [folder, half], []],
                         "from four minutes past the half hour, at most two looks; its file with the next request to spare; then nothing until the next half hour")
        self.assertTrue(all(r["n"] <= 3 for r in f["runs"]))
        self.assertEqual([r["held"][11:] for r in f["runs"]], ["08:30"] * 3 + ["09:00"] * 4 + ["09:30"] * 2)
        a, b = f["first"], f["second"]
        self.assertEqual((a["made_at"], a["file"], a["ends"][:3], a["ends"][-1], len(a["ends"])), ("2026-12-18T09:00", nine, ["2026-12-18T08:30", "2026-12-18T09:00", "2026-12-18T09:30"], "2026-12-20T04:00", 88),
                         "from the half hour after the newest estimate to 4 am the day after tomorrow, not all eight days")
        self.assertEqual((a["regions"]["nsw"][:6], a["regions"]["sa"][:6]), ([2, 3, 100, 101, None, 103], [2, 3, 100, 101, 102, 103]),
                         "the average, found by its column's name; the half hours before the file's first as last forecast; a blank null, never zero")
        self.assertEqual(sorted(a["regions"]), ["nsw", "qld", "sa", "tas", "vic"], "the parts of a state left out")
        self.assertEqual(a["regions"]["qld"], a["regions"]["sa"])
        self.assertEqual(b["regions"]["sa"][:5], [2, 3, 100, 200, 201], "each half hour gone keeps the last forecast made for it")
        self.assertEqual(f["health"], {"made_at": "2026-12-18T09:30", "looks": 1, "since": 0})
        self.assertEqual(f["newest"], [nine, None, nine])

    def test_the_rooftop_solar_forecast_beside_the_price_forecast(self):
        s = self.r["roofForecast"]["served"]
        r = s["doc"]["rooftop_solar"]
        self.assertEqual((r["made_at"], r["interval_minutes"], r["first_interval_end"], r["mw"]), ("2026-12-18T09:00", 30, "2026-12-18T08:30", [2, 3, 100, 101, None, 103]), "a field of its own, to the price forecast's last half hour")
        self.assertIn("not its estimate", r["label"])
        self.assertEqual((s["without"], s["broken"]), (None, [None, [1, 2, 3, 4]]), "none on hand: null, and the price forecast all the same")
        a = s["tool"]["answer"]
        self.assertEqual((a["columns"][-2:], a["rooftop_solar_made_at"], "notes" in a), (["solar", "rooftop_solar"], "2026-12-18T09:00", False))
        self.assertEqual(a["regions"][0]["half_hours"], [["2026-12-18T10:00", 2, 6, 0, 1, 2, 101], ["2026-12-18T10:30", 3, 7, 0, 1, 2, None], ["2026-12-18T11:00", 4, 8, 0, 1, 2, 103]], "each half hour's own figure")
        self.assertLessEqual({"rooftop_solar", "rooftop_solar_made_at"}, set(s["tool"]["definitions"]))
        n = s["none"]["answer"]
        self.assertEqual((n["columns"][-1], n["notes"], "rooftop_solar" in s["none"]["definitions"]), ("solar", ["AEMO's rooftop solar forecast isn't on hand right now."], False))
        self.assertEqual(s["old"]["answer"]["notes"], ["AEMO's newest rooftop solar forecast on hand is 3 hours old."])

    def test_a_rooftop_solar_forecast_that_cant_be_read_or_fetched(self):
        f, folder, nine, half = self.r["roofForecast"], "", "PUBLIC_ROOFTOP_PV_FORECAST_20261218090000_0000000555667667.zip", "PUBLIC_ROOFTOP_PV_FORECAST_20261218093000_0000000555667999.zip"
        b = f["bad"]
        self.assertEqual(([r["asked"] for r in b["runs"]], b["held"]), ([[], [folder], [nine], [], [folder]], "2026-12-18T08:30"), "asked for once, left out, and the last good one stays; the next half hour's is looked for")
        self.assertIn("no POWERMEAN in VERSION_DATETIME,REGIONID,", b["health"][1], "the health line says which columns it found")
        self.assertEqual(b["health"][0], {"made_at": "2026-12-18T08:30", "looks": 1, "since": 2})
        self.assertEqual(sum(nine in r["asked"] for r in f["gone"]), 3, "a file that isn't there: three tries")
        self.assertEqual([r["asked"] for r in f["none"]], [[], [folder], [folder], [], [], [folder]], "a folder that isn't there: two looks a half hour")
        for want, k in (("no ROOFTOP,FORECAST table, only ROOFTOP,FORECAST2", "table"), ("no POWERMEAN in", "column"), ("no time in its first line", "first"), ("isn't a half hour's end: 2026-12-18T09:35", "times"),
                        ("two figures for QLD1", "twice"), ("no figures between", "blank"), ("only none", "empty")):
            self.assertIn(want, f["odd"][k])
        self.assertEqual((f["odd"]["earlier"], f["odd"]["one"]), ("2026-12-18T09:30", True), "none before it: from its own first half hour; a state it lacks is null")

    def test_a_refused_rooftop_solar_forecast_is_left_alone_for_a_day(self):
        r = self.r["roofForecast"]["refused"]
        self.assertEqual([x["asked"] for x in r], [[], [""], [], [], [], [""]], "one refusal can never become the three that stop the collectors")
        self.assertEqual((r[2]["n"], r[2]["note"]), (0, "waiting after a refusal from AEMO"), "the usual wait")
        self.assertGreater(r[3]["n"], 0, "then the rest go on")

    def test_an_old_rooftop_solar_forecast_goes_first_and_never_adds_a_request(self):
        o, folder = self.r["roofForecast"]["order"], [""]
        self.assertTrue(all(x["n"] <= 3 for x in o.values()))
        self.assertEqual((o["old"]["asked"], o["never"]["asked"]), (folder, folder), "more than 90 minutes old, or none held yet")
        self.assertEqual([o[k]["asked"] for k in ("giving", "spare", "full", "long")], [[]] * 4, "last of all otherwise; none once the run's requests, or its long listing, are used")
        self.assertEqual((o["spare"]["all"][-1], o["full"]["n"]), ("Market_Notice/", 1), "five by the panel leaves one")
        late, fresh = self.r["roofForecast"]["alert"]
        self.assertEqual((late[0]["text"], fresh), ("Out of date: the rooftop solar forecast (newest 9:30 am). Times are NEM time.", []), "three hours, as the price forecast")

    def test_one_long_listing_a_run(self):
        """AEMO's two longest listings take most of a run's processing time each, so never both, and notices wait at most 15 minutes."""
        runs = self.r["long"]
        self.assertEqual({len(r) for r in runs}, {0, 1})
        at = [i for i, r in enumerate(runs) if r == ["Market_Notice/"]]
        self.assertLessEqual(max(b - a for a, b in zip(at, at[1:])) * 5, 15)
        self.assertEqual(sum(r == ["ROOFTOP_PV/ACTUAL/"] for r in runs), 12, "three looks each half hour")

    def test_rooftop_solar_for_earlier_days_with_requests_to_spare(self):
        e = self.r["earlier"]
        self.assertTrue(all(len(r) <= 3 for r in e["runs"]))
        self.assertEqual(e["held"], [[48, 48, 0], [48, 48, 0], [48, 48, 0], [46, 46, 0], [48, 47, 1]], "the bundles to 4 December 11 pm; the folder's files for the 5th; what neither has stays missing")
        self.assertEqual(e["first"], [3, 10], "30 minutes before the time in the file's name")
        weeks = [x for x in e["asked"] if "Archive" in x or "MEASUREMENT_20261126.zip" in x or "MEASUREMENT_20261203.zip" in x]
        self.assertEqual(len([x for x in weeks if x.endswith(".zip")]), 2, "each bundle once, and none from before 1 December")
        self.assertEqual(len([x for x in e["asked"] if "SATELLITE" in x and "20261205" in x]), 1, "the satellite estimate only for the blank")
        self.assertEqual((e["state"]["waiting"], e["state"]["first"], e["health"]["weeks"]), (2, "2026-12-04T23:30", ["2026-11-26", "2026-12-03"]))
        self.assertFalse(e["left"], "the bundle isn't kept once read")

    def test_a_fault_in_an_extra_step_never_loses_the_run(self):
        f = self.r["faults"]
        b = f["bundle"]
        self.assertTrue(all(r["saved"] for r in b["runs"]) and b["day"], "status saved every run")
        self.assertEqual([r.get("open") and r["open"][2] for r in b["runs"]], [None, 0, 1, 2, 3, None, None], "the try is noted before the part is read")
        self.assertEqual((b["left_out"], b["error"]["step"]), (["2026-11-26"], "rooftop solar, earlier days"), "left out after three, and said")
        asked = [w for r in b["runs"] for w in r["week"]]
        self.assertEqual([w[1] for w in asked], [True], "asked for once, after the run's status was saved")
        self.assertEqual(f["half"], [None, 700.5, True], "the satellite estimate stands in for a file that can't be read")
        self.assertEqual((f["step"][0]["step"], f["step"][1:]), ("notices", [None, "2026-12-18T09:05"]))
        self.assertEqual((f["scada"], f["asked"]), (["2026-12-18T09:05", True], [1, 1, 1, 0, 0, 0]), "the dispatch file is kept all the same, and the damaged one given up after three tries")

    def test_the_panels_dispatch_file_isnt_asked_for_twice(self):
        same, other, full = self.r["handed"]
        self.assertFalse([c for c in same["calls"] if "DISPATCHIS_2" in c])
        self.assertTrue(same["kept"])
        self.assertIn("DispatchIS_Reports/" + self.job["d"], other["calls"])
        self.assertEqual(full, {"calls": 0, "kept": True}, "kept even when the panel has used every request")

    def test_when_the_morning_files_landed(self):
        m = self.r["morning"]
        self.assertEqual((m["before"]["asked"], [r["asked"] for r in m["runs"]]),
                         ([], [["Next_Day_Offer_Energy_SPARSE/"], ["Daily_Reports/"], [], ["Bidmove_Complete/"], []]), "one a run, from 5:12 am, each folder once (Next_Day_Dispatch is the third)")
        self.assertEqual(m["rebids"], [1, 0, 1, 0, 1, 0, 1, 0], "the rebids' folder every ten minutes until today's is there")
        self.assertEqual((m["soon"]["asked"], m["later"]["asked"], m["done"]["asked"]), ([], ["Bidmove_Complete/"], []), "a file not in yet is looked for again an hour later")
        self.assertEqual(m["health"], {"2026-12-24": {"daily_report": "04:15", "unit_targets": "04:15", "final_bids": "12:59", "energy_rebids": "05:07"}})
        self.assertEqual(self.r["landed"][1], {"at": "2026-12-22T12:05", "file": "A.zip", "bytes": 22004}, "12:05 pm is after 12:05 am")
        self.assertIsNone(self.r["landed"][2])

    def test_the_day_s_rebids_are_kept_once(self):
        r = self.r["rebids"]
        self.assertEqual((len(r["ok"]["asked"]), r["ok"]["kept"], r["ok"]["health"]), (1, [1234, "PUBLIC_REBIDS.zip"], {"kept": True, "bytes": 1234, "tries": None}))
        self.assertEqual((len(r["second"]["asked"]), bool(r["second"]["kept"])), (2, True))
        self.assertEqual(([t for _, t in r["never"]["asked"]], r["never"]["kept"]), ([1, 2, 3], None), "each try is noted before it is made, and there are three")
        self.assertEqual((r["large"]["asked"], r["large"]["kept"], r["large"]["health"]["bytes"]), ([], None, 46e6), "too large: left, and its size noted")

    def test_its_own_timer_and_nothing_served(self):
        self.assertEqual(self.r["timer"], {"jobs": 1, "puts": ["_collect/status.json"]}, "not the panel's run, the log's or the summary's")
        self.assertEqual(self.r["dev"], 0, "the development site collects nothing")
        self.assertEqual(self.r["served"], [404, 404, 404])
        self.assertEqual((self.r["health"]["status"], self.r["health"]["body"]["note"]), (200, "switched off"))
        cfg = (ROOT / "nemdata" / "wrangler.jsonc").read_text()
        self.assertIn(f'"{self.r["constants"]["cron"]}"', cfg)

    def test_the_health_line_has_no_figures(self):
        h = self.r["both"]["health"]
        self.assertEqual(set(h), {"running", "compared", "morning", "rebids", "started_at", "checked_at", "note", "stopped", "newest", "held", "gaps", "requests", "gathered", "backlog", "gather_error", "rooftop", "forecast", "notices", "extra_error", "unreadable", "refusals", "wait_until"})
        self.assertEqual(h["newest"], {"dispatch": "2026-12-18T09:05", "scada": "2026-12-18T09:05"})

    def test_the_builds_let_its_files_be(self):
        from display import build
        self.assertEqual(build.unexpected(["_collect/dispatch/2026-12-18/108.json", "live/now.json", "index.json", "collect/x.json", "stray.html"]), ["collect/x.json", "stray.html"])

    def test_its_own_off_switch(self):
        import live_switch
        from aemo import r2
        with tempfile.TemporaryDirectory() as d:
            site = r2.LocalBucket(d)
            live_switch.switch(site, "off", what="collectors")
            self.assertEqual(sorted(site.list("")), ["_collect/off.json"], "the panel's is left alone")
            live_switch.switch(site, "on", what="collectors")
            self.assertEqual(sorted(site.list("")), [])
            with self.assertRaises(SystemExit):
                live_switch.switch(site, "off", what="everything")


if __name__ == "__main__":
    unittest.main()
