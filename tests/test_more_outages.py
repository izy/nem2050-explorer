"""Planned outages: AEMO's file read, kept and compared with the day before's (scripts/display/more/outages.py), and the MCP server's
planned_outages on the result, on made-up files."""
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import nemweb, r2  # noqa: E402
from display import more  # noqa: E402
from display.more import outages  # noqa: E402

COLUMNS = ["PUBLISH_DATETIME", "DAY", "REGIONID", "DUID", "PASAAVAILABILITY", "LATEST_OFFER_DATETIME", "LASTCHANGED", "CARRYOVERSTATUS", "PASAUNITSTATE", "PASARECALLTIME"]
FIRST, LAST = date(2026, 12, 20), date(2027, 6, 30)
OK = "NoDeratings"


def unit(station, region, kind, capacity, type_="GENERATOR"):
    return {"station": station, "region": region, "kind": kind, "capacity_mw": capacity, "type": type_}


UNITS = {"ER03": unit("Eraring", "NSW1", "black_coal", 720.0), "BW01": unit("Bayswater", "NSW1", "black_coal", 660.0), "TAR1": unit("Tarong", "QLD1", "black_coal", 350.0), "CAL3": unit("Callide", "QLD1", "black_coal", 420.0),
         "STA1": unit("Stanwell", "QLD1", "black_coal", 365.0), "GAS1": unit("Pelican", "SA1", "gas", 200.0), "MOT1": unit("Newport", "VIC1", "gas", 500.0), "OLD1": unit("Old Coal", "VIC1", "brown_coal", 300.0),
         "PUMP1": unit("Pumps", "NSW1", "hydro", 240.0, "LOAD")}
# Each unit's usual MW, then the days it differs: (first, last, MW, unit state, recall time).
PLAN = {"ER03": (680, [("2027-03-06", "2027-04-10", 0, "OutagePlanBasic", "")]), "BW01": (660, []), "TAR1": (350, [("2026-12-20", "2027-01-31", 0, "OutagePlanExtend", 21)]),
        "CAL3": (420, [("2026-12-20", "2027-01-20", 0, "OutageUnplanForced", "")]), "STA1": (365, [("2027-02-01", "2027-02-10", 0, "OutagePlanBasic", 5), ("2027-02-11", "2027-02-20", 0, "OutagePlanExtend", 5)]),
        "GAS1": (200, [("2027-01-05", "2027-01-10", 100, "DeratingsPlanBasic", 1), ("2027-01-20", "2027-01-25", 180, "DeratingPlanBasic", 1)]), "MOT1": (0, [("2026-12-20", "2027-06-30", 0, "Mothballed", 60)]),
        "OLD1": (300, [("2027-05-01", "2027-06-30", 0, "Retired", "")]), "PUMP1": (240, [("2027-01-01", "2027-06-30", 0, "OutagePlanBasic", "")]), "NEW1": (50, [])}


def csv_rows(plan, published, columns=COLUMNS, first=FIRST, table="MTPASA,DUIDAVAILABILITY,3"):
    out = ["C,NEMP.WORLD,MTPASADUIDAVAILABILITY,AEMO,PUBLIC", "I,OTHER,THING,1,DAY,DUID", 'D,OTHER,THING,1,"2026/12/20 00:00:00",ER03', f"I,{table},{','.join(columns)}"]
    for u, (usual, differs) in plan.items():
        for i in range((LAST - first).days + 1):
            d = first + timedelta(days=i)
            mw, state, recall = next(((m, s, r) for a, b, m, s, r in differs if a <= d.isoformat() <= b), (usual, OK, ""))
            cells = {"PUBLISH_DATETIME": f'"{published}"', "DAY": f'"{d:%Y/%m/%d} 00:00:00"', "REGIONID": "X1", "DUID": u, "PASAAVAILABILITY": mw, "PASAUNITSTATE": state, "PASARECALLTIME": recall}
            out.append(f"D,{table}," + ",".join(str(cells.get(c, "")) for c in columns))
    return out + ["C,END OF REPORT,1"]


def zipped(rows):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("PUBLIC_MTPASADUIDAVAILABILITY.CSV", "\r\n".join(rows) + "\r\n")
    return b.getvalue()


def file_name(day, hour="1800", serial="0000000555839529"):
    return f"PUBLIC_MTPASADUIDAVAILABILITY_{day}{hour}_{serial}.zip"


def listing(*files):
    return "<pre>" + "".join(f'{when} {size} <A HREF="/Reports/CURRENT/MTPASA_DUIDAvailability/{n}">{n}</A><br>' for n, when, size in files) + "</pre>"


class Aemo:
    """AEMO's folder and files, counting what is asked of it."""

    def __init__(self, page, files=None, error=None):
        self.page, self.files, self.error, self.asked, self.slept = page, files or {}, error, [], []

    def __call__(self, url):
        self.asked.append(url)
        if self.error:
            raise self.error
        return self.page.encode() if url.endswith("/") else self.files[url.rsplit("/", 1)[1]]


THURSDAY, FRIDAY = file_name("20261224"), file_name("20261225")
LISTED = {THURSDAY: "Thursday, December 24, 2026  6:19 PM", FRIDAY: "Friday, December 25, 2026  6:19 PM"}
MOVED = {**PLAN, "ER03": (680, [("2027-03-13", "2027-04-17", 0, "OutagePlanBasic", "")]), "CAL3": (420, [("2026-12-20", "2026-12-25", 0, "OutageUnplanForced", "")])}


def aemo(name, plan, published, **kw):
    # An older file put up again late, with the time it always had in its name, isn't the newest.
    page = listing((file_name("20261222", "1100"), "Saturday, December 26, 2026  5:00 AM", 3000000), (name, LISTED[name], 3066184))
    return Aemo(page, {name: zipped(csv_rows(plan, published, **kw))})


def morning(day):
    return datetime(2026, 12, day - 1, 21, 30, tzinfo=timezone.utc)   # 7:30 am NEM time


class Case(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp, self.bucket = t.name, r2.LocalBucket(str(Path(t.name) / "site"))
        p = mock.patch.object(outages, "registered", return_value=UNITS)
        p.start()
        self.addCleanup(p.stop)

    def make(self, source, day=25, **kw):
        ctx = more.Context([], (0, 1), self.tmp, self.tmp, None, more.Site(self.bucket, outages.PREFIX))
        return outages.make(ctx, get=source, sleep=source.slept.append, now=morning(day), **kw)

    def doc(self):
        return json.loads(self.bucket.get_bytes(outages.KEY))


class Reader(unittest.TestCase):
    PLAN = {"ER03": (680, [("2026-12-21", "2026-12-21", "", "", ""), ("2026-12-22", "2026-12-22", 0, "OutagePlanBasic", 3)])}

    def read(self, rows):
        return outages.read_file(zipped(rows), "x.zip")

    def test_the_file(self):
        got = self.read(csv_rows(self.PLAN, "2026/12/24 18:00:00"))
        self.assertEqual((got["table"], got["lacking"], got["published"]), ("MTPASA,DUIDAVAILABILITY,3", [], "2026-12-24 18:00"))
        d = got["units"]["ER03"]
        self.assertEqual([d[f"2026-12-2{n}"] for n in range(3)], [(680, OK, None), (None, None, None), (0, "OutagePlanBasic", 3)], "a blank figure is none, not nought")
        self.assertEqual((len(d), max(d)), (193, "2027-06-30"))

    def test_a_day_twice(self):
        rows = csv_rows(self.PLAN, "2026/12/24 18:00:00")
        rows.insert(4, rows[4].replace("2026/12/24 18:00:00", "2026/12/24 15:00:00").replace(",680,", ",1,"))
        rows.append(rows[5].replace("2026/12/24 18:00:00", "2026/12/24 12:00:00").replace(",680,", ",2,"))
        self.assertEqual(self.read(rows)["units"]["ER03"]["2026-12-20"][0], 680, "the newest published")

    def test_known_by_its_columns(self):
        got = self.read(csv_rows(self.PLAN, "2026/12/24 18:00:00", table="PASA,ANOTHERNAME,9"))
        self.assertEqual((got["table"], len(got["units"])), ("PASA,ANOTHERNAME,9", 1))

    def test_a_missing_column(self):
        with self.assertRaisesRegex(outages.Unreadable, "missing PASAAVAILABILITY"):
            self.read(csv_rows(self.PLAN, "2026/12/24 18:00:00", columns=[c for c in COLUMNS if c != "PASAAVAILABILITY"]))
        got = self.read(csv_rows(self.PLAN, "2026/12/24 18:00:00", columns=COLUMNS[1:8]))
        self.assertEqual((got["lacking"], got["published"], got["units"]["ER03"]["2026-12-22"]), (["PUBLISH_DATETIME", "PASAUNITSTATE", "PASARECALLTIME"], None, (0, None, None)), "one it can do without")
        with self.assertRaisesRegex(outages.Unreadable, "no rows"):
            self.read(csv_rows({}, "2026/12/24 18:00:00"))


class Builder(Case):
    def test_the_file_it_makes(self):
        source = aemo(THURSDAY, PLAN, "2026/12/24 18:00:00")
        said = self.make(source)
        self.assertEqual([u.rsplit("/", 1)[1] for u in source.asked], ["", THURSDAY], "one listing and one file")
        self.assertEqual((source.slept, source.asked[0]), ([outages.PAUSE], "https://nemweb.com.au/Reports/Current/MTPASA_DUIDAvailability/"))
        self.assertIn("2 requests to AEMO; table MTPASA,DUIDAVAILABILITY,3; columns missing: none; unit states: DeratingPlanBasic, ", said)
        d = self.doc()
        self.assertEqual((d["published"], d["first_day"], d["last_day"], d["left_out"], d["changes"], d["changes_since"]), ("2026-12-24 18:00", "2026-12-20", "2027-06-30", 2, [], None))
        self.assertEqual(sorted(d["units"]), ["BW01", "CAL3", "ER03", "GAS1", "MOT1", "OLD1", "STA1", "TAR1"], "loads and units not registered left out")
        self.assertEqual({k: d["units"]["ER03"][k] for k in ("station", "region", "fuel", "capacity_mw")}, {"station": "Eraring", "region": "nsw", "fuel": "coal", "capacity_mw": 720.0})
        self.assertEqual(d["units"]["ER03"]["spans"], [["2026-12-20", 680, OK, None, None], ["2027-03-06", 0, "OutagePlanBasic", None, "out"], ["2027-04-11", 680, OK, None, None]])
        self.assertEqual([s[4] for s in d["units"]["GAS1"]["spans"]], [None, "reduced", None, None, None], "half its capacity counts, a tenth doesn't")
        self.assertEqual((d["units"]["TAR1"]["since"], "since" in d["units"]["ER03"], d["units"]["OLD1"]["spans"][-1][4]), (["2026-12-20", False], False, "retired"))

    def test_a_low_figure_with_no_reduction(self):
        self.assertIsNone(outages.kind_of(500, OK, 720), "a hot-weather rating")
        self.assertEqual([outages.kind_of(mw, s, 100) for mw, s in ((80, None), (81, None), (0, None), (0, "Retired"), (None, None))], ["reduced", None, "out", "retired", None])

    def test_what_moved(self):
        self.make(aemo(THURSDAY, PLAN, "2026/12/24 18:00:00"))
        self.make(aemo(FRIDAY, MOVED, "2026/12/25 18:00:00"), 26)
        d = self.doc()
        self.assertEqual(d["changes"], [["2026-12-25 18:00", "CAL3", "2026-12-20", "2027-01-20", "2026-12-20", "2026-12-25"], ["2026-12-25 18:00", "ER03", "2027-03-06", "2027-04-10", "2027-03-13", "2027-04-17"]], "one back early, one put off")
        self.assertEqual((d["changes_since"], d["published"], d["units"]["TAR1"]["since"]), ("2026-12-24", "2026-12-25 18:00", ["2026-12-20", False]))

    def test_a_file_that_starts_a_week_on(self):
        # The next file has nothing before Sunday 27 December: the days until then come from the one before.
        self.make(aemo(THURSDAY, {**PLAN, "BW01": (660, [("2026-12-23", "2027-01-03", 0, "OutagePlanBasic", "")])}, "2026/12/24 18:00:00"))
        self.make(aemo(FRIDAY, {**PLAN, "BW01": (660, []), "ER03": (680, [("2026-12-27", "2027-01-05", 0, "OutageUnplanMaint", "")])}, "2026/12/25 18:00:00", first=date(2026, 12, 27)), 26)
        d = self.doc()
        self.assertEqual((d["first_day"], d["units"]["BW01"]["spans"][0], d["units"]["BW01"]["since"]), ("2026-12-26", ["2026-12-26", 0, "OutagePlanBasic", None, "out"], ["2026-12-23", True]), "when it began, from the file before")
        self.assertEqual((d["units"]["BW01"]["spans"][1][0], d["units"]["ER03"]["spans"][1][0]), ("2026-12-27", "2026-12-27"))
        self.assertIn(["2026-12-25 18:00", "BW01", "2026-12-23", "2027-01-03", "2026-12-23", "2026-12-26"], d["changes"])
        self.assertIn(["2026-12-25 18:00", "ER03", None, None, "2026-12-27", "2027-01-05"], d["changes"])

    def test_once_a_day(self):
        source = aemo(THURSDAY, PLAN, "2026/12/24 18:00:00")
        self.make(source)
        self.assertEqual((self.make(source), len(source.asked)), ("already read today", 2))
        self.assertIn("nothing newer", self.make(source, 26))
        self.assertEqual((len(source.asked), self.doc()["asked"]), (3, "2026-12-26"), "the listing alone")
        self.make(source, 26, by_hand=True)
        self.assertEqual(len(source.asked), 4)

    def test_a_refusal(self):
        self.make(aemo(THURSDAY, PLAN, "2026/12/24 18:00:00"))
        no = Aemo("", error=nemweb.Refused("x", 403))
        for day in (26, 27, 28):
            with self.assertRaisesRegex(outages.Stopped, "refused a request"):
                self.make(no, day)
            self.assertEqual(self.make(no, day), "already read today", "not asked twice in a day")
        self.assertEqual((len(no.asked), len(self.doc()["units"]), len(self.doc()["refusals"])), (3, 8, 3), "the file held stays")
        with self.assertRaisesRegex(outages.Stopped, "3 days running"):
            self.make(no, 29)
        self.assertEqual(len(no.asked), 3)
        self.make(aemo(FRIDAY, PLAN, "2026/12/25 18:00:00"), 29, by_hand=True)
        self.assertEqual(self.doc()["refusals"], [])

    def test_what_stops_it(self):
        held = aemo(THURSDAY, PLAN, "2026/12/24 18:00:00")
        self.make(held)
        before = self.doc()
        for source, words in ((Aemo("", error=RuntimeError("no answer")), "not tried again"), (Aemo(listing()), "no such files"), (Aemo(listing((FRIDAY, LISTED[FRIDAY], 90000000))), "many times its usual size"),
                              (aemo(FRIDAY, PLAN, "2026/12/25 18:00:00", columns=COLUMNS[:4]), "missing PASAAVAILABILITY")):
            with self.assertRaisesRegex(Exception, words):
                self.make(source, 26)
            self.assertLessEqual(len(source.asked), 2)
        self.assertEqual(self.doc(), before)
        with self.assertRaisesRegex(outages.Stopped, "newest file held is from 2026-12-24"):
            self.make(held, 31)
        self.bucket.put_bytes("live/off.json", b'{"note": "off"}')
        source = aemo(FRIDAY, PLAN, "2026/12/25 18:00:00")
        self.assertIn("AEMO not asked", self.make(source, 27))
        self.assertEqual(source.asked, [])

    def test_the_words(self):
        for bad in ((), ("look",), ("build", "2026")):
            with self.assertRaises(SystemExit):
                outages.run(more.Context(list(bad), (0, 1), self.tmp, self.tmp, None, None))


HARNESS = r"""
const { runTool } = await import(process.argv[1]), { unitsKey } = await import(new URL("today.js", process.argv[1])), { forget } = await import(new URL("cache.js", process.argv[1])), { readFileSync } = await import("node:fs"), files = { "outages/planned.json": readFileSync(process.argv[2], "utf8") }, now = Date.parse("2026-12-25T22:00:00Z");
const env = (f) => { const get = async (k) => (f[k] ? { text: async () => f[k], json: async () => JSON.parse(f[k]), size: 1 } : null); return { SITE: { get, head: get } }; };
const ask = async (a, f = files, at = now) => { const r = await runTool(env(f), "planned_outages", a, at, null); return r.structuredContent || JSON.parse(r.content[0].text); };
const asked = JSON.parse(process.argv[3]), out = {};
for (const [k, a] of Object.entries(asked)) out[k] = await ask(a);
out.none = await ask({}, {}); out.refused = await ask({}, { "outages/planned.json": '{"asked":"2026-12-26","refusals":[{}]}' }); out.old = await ask({}, files, Date.parse("2027-01-04T22:00:00Z"));
// Yesterday's and today's readings, an hour a file: TAR1 off all along, STA1 off from 6 am, CAL3 running, BW01 with no readings yet today.
const live = { "live/units.json": { units: { TAR1: ["qld", "coal", "G"], STA1: ["qld", "coal", "G"], CAL3: ["qld", "coal", "G"] } } };
for (const [d, n] of [["2026-12-25", 24], ["2026-12-26", 8]]) for (let h = 0; h < n; h++) live[unitsKey(d, h)] = { updated_at: `${d}T00:00:00Z`, units: { TAR1: Array(12).fill(-1.2), CAL3: Array(12).fill(300), STA1: Array(12).fill(d === "2026-12-26" && h >= 6 ? 0 : 200) } };
const withLive = { ...files, ...Object.fromEntries(Object.entries(live).map(([k, v]) => [k, JSON.stringify(v)])) };
forget(); out.now = await ask({ region: "qld", from: "2026-12-26", to: "2026-12-26" }, withLive); out.later = await ask({ region: "qld", from: "2027-02" }, withLive);
process.stdout.write(JSON.stringify(out));
"""
ASKED = {"next": {"region": "qld", "fuel": "coal"}, "march": {"unit": "er03", "from": "2027-03"}, "february": {"station": "eraring", "from": "2027-02"}, "month": {"region": "nsw,qld", "fuel": "coal", "from": "2027-01", "totals": "month"},
         "days": {"region": "qld", "from": "2027-01-30", "to": "2027-02-02", "totals": "day"}, "all": {}, "far": {"from": "2027-01", "to": "2027-06"}, "cut": {"kind": "reductions", "region": "sa"}, "one": {"limit": 1}, "back": {"unit": "CAL3"},
         "past": {"from": "2026-11", "to": "2026-11"}, "beyond": {"from": "2030-01"}, "who": {"station": "nowhere"}, "fuel": {"fuel": "uranium"}, "long": {"totals": "day", "to": "2027-12"}, "backwards": {"from": "2027-03", "to": "2027-02"}}


@unittest.skipUnless(shutil.which("node"), "node isn't installed")
class Tool(Case):
    """The tool on the file the builder makes from two days' files."""

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(outages, "registered", return_value=UNITS):
            bucket = r2.LocalBucket(t)
            for source, day in ((aemo(THURSDAY, PLAN, "2026/12/24 18:00:00"), 25), (aemo(FRIDAY, MOVED, "2026/12/25 18:00:00"), 26)):
                outages.make(more.Context([], (0, 1), t, t, None, more.Site(bucket, outages.PREFIX)), get=source, sleep=lambda s: None, now=morning(day))
            path = Path(t) / "planned.json"
            path.write_bytes(bucket.get_bytes(outages.KEY))
            run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata/src/mcp.js").as_uri(), str(path), json.dumps(ASKED)], capture_output=True, text=True, timeout=120)
        assert run.returncode == 0, run.stderr[-3000:]
        cls.out = json.loads(run.stdout)

    def test_the_next_one(self):
        a = self.out["next"]["answer"]
        self.assertEqual((a["from"], a["to"], a["published"], a["units_covered"]), ("2026-12-26", "2027-03-26", "2026-12-25 18:00", 3))
        n = a["next_outage"]
        self.assertEqual({k: n[k] for k in ("unit", "station", "what", "start", "end", "expected_back", "days", "mw_out", "state", "aemo_state", "recall_days")},
                         {"unit": "STA1", "station": "Stanwell", "what": "out", "start": "2027-02-01", "end": "2027-02-20", "expected_back": "2027-02-21", "days": 20, "mw_out": 365, "state": "planned outage", "aemo_state": "OutagePlanBasic", "recall_days": 5})
        self.assertEqual(n["then"], [{"from": "2027-02-11", "state": "planned outage, going on longer than first planned", "aemo_state": "OutagePlanExtend"}], "one outage, though its state changes")
        self.assertEqual([(r["unit"], r["start"], r["started_on_or_before"], r["expected_back"]) for r in a["already_out_or_reduced"]], [("TAR1", "2026-12-20", True, "2027-02-01")], "the one back early is no longer out")
        self.assertIn("Plans change", self.out["next"]["note"])
        self.assertIn("20%", self.out["next"]["definitions"]["what"])

    def test_one_unit_in_a_month(self):
        a = self.out["march"]["answer"]
        self.assertEqual((a["from"], a["to"], a["next_outage"]["start"], a["next_outage"]["end"]), ("2027-03-01", "2027-03-31", "2027-03-13", "2027-04-17"))
        self.assertEqual([(d["from"], d["to"], d["mw_available"]) for d in a["availability"][0]["days"]], [("2027-03-01", "2027-03-12", 680), ("2027-03-13", "2027-03-31", 0)])
        self.assertEqual(a["changes"], [{"seen": "2026-12-25 18:00", "unit": "ER03", "station": "Eraring", "region": "New South Wales", "fuel": "coal", "change": "moved later", "was": {"start": "2027-03-06", "end": "2027-04-10"}, "now": {"start": "2027-03-13", "end": "2027-04-17"}}])
        f = self.out["february"]["answer"]
        self.assertEqual((f["next_outage"], f["already_out_or_reduced"], f["coming"], f["availability"][0]["days"][0]["mw_available"], f["mw_out"]["total"]["highest_mw"]), (None, [], [], 680, 0))
        self.assertEqual(self.out["back"]["answer"]["changes"][0]["change"], "ends earlier")

    def test_the_mw_out(self):
        a = self.out["month"]["answer"]
        self.assertEqual(a["mw_out"]["coal"], {"average_mw": 350, "highest_mw": 350, "highest_on": "2027-01-01"})
        self.assertEqual(a["by_month"], [{"month": "2027-01", "days": 31, "coal": a["mw_out"]["coal"], "total": a["mw_out"]["total"]}])
        self.assertEqual(self.out["days"]["answer"]["by_day"], [{"day": "2027-01-30", "coal": 350, "total": 350}, {"day": "2027-01-31", "coal": 350, "total": 350}, {"day": "2027-02-01", "coal": 365, "total": 365}, {"day": "2027-02-02", "coal": 365, "total": 365}])

    def test_reductions_and_the_rest(self):
        a = self.out["all"]["answer"]
        self.assertEqual([(r["unit"], r["what"]) for r in a["coming"]], [("GAS1", "reduced"), ("STA1", "out"), ("ER03", "out")], "the next first")
        g = a["coming"][0]
        self.assertEqual((g["mw_out"], g["mw_available"], g["end"], g["state"], "expected_back" in g), (100, 100, "2027-01-10", "planned reduction", False), "AEMO's other spelling of the code; the small one isn't listed")
        m = next(r for r in a["already_out_or_reduced"] if r["unit"] == "MOT1")
        self.assertEqual((m["expected_back"], m["end"], m["recall_days"]), (None, "2027-06-30", 60))
        self.assertIn("mothballed", m["state"])
        self.assertNotIn("retired", a)
        far = self.out["far"]["answer"]
        self.assertEqual([(r["unit"], r["from"]) for r in far["retired"]], [("OLD1", "2027-05-01")])
        self.assertNotIn("OLD1", [r["unit"] for r in far["coming"]], "a closure isn't an outage")
        cut = self.out["cut"]["answer"]
        self.assertEqual(([r["unit"] for r in cut["coming"]], "next_outage" in cut), (["GAS1"], False))
        one = self.out["one"]["answer"]
        self.assertEqual((len(one["already_out_or_reduced"]), len(one["coming"]), one["found"], one["mw_out"]["total"]), (1, 1, {"already": 2, "coming": 3}, a["mw_out"]["total"]), "the totals cover them all")

    def test_coal_units_off_now(self):
        n = self.out["now"]["answer"]["coal_units_now"]
        self.assertEqual((n["as_of"], n["units_running"], n["running_mw"]), ("2026-12-26 08:00", 1, 300))
        self.assertEqual([{k: v for k, v in x.items() if k in ("unit", "off_since", "off_since_before", "expected_back")} for x in n["units_off"]],
                         [{"unit": "STA1", "off_since": "2026-12-26 06:05", "expected_back": None}, {"unit": "TAR1", "off_since_before": "2026-12-25 00:05", "expected_back": "2027-02-01"}])
        self.assertNotIn("coal_units_now", self.out["later"]["answer"], "about the days ahead only")
        self.assertNotIn("coal_units_now", self.out["next"]["answer"], "no readings on hand")

    def test_every_figure_is_defined(self):
        def keys(v):
            return {k for k, x in v.items() for k in {k} | keys(x)} if isinstance(v, dict) else {k for x in v for k in keys(x)} if isinstance(v, list) else set()
        plain = {"from", "to", "regions", "region", "fuel", "station", "unit", "coal", "gas", "month", "day", "by_day", "by_month", "first_day", "last_day", "already"}
        for k in [*ASKED, "now"]:
            if "answer" in self.out[k]:
                self.assertEqual(keys(self.out[k]["answer"]) - plain - set(self.out[k]["definitions"]), set(), k)

    def test_what_it_cannot_answer(self):
        for k, words in (("past", "unit_output"), ("beyond", "2026-12-20 to 2027-06-30"), ("who", "Use search"), ("fuel", "uranium"), ("long", "186 days"), ("backwards", "later than to"), ("none", "aren't on hand"), ("refused", "aren't on hand")):
            self.assertIn(words, self.out[k]["error"], k)
        self.assertIn("newest file on hand is 11 days old", self.out["old"]["note"])
        self.assertNotIn("days old", self.out["next"]["note"])


if __name__ == "__main__":
    unittest.main()
