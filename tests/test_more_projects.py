"""Expected closures and new projects: the extract of AEMO's two workbooks (scripts/aemo_projects.py, data/aemo/projects.json), the
file built from it (scripts/display/more/projects.py) and the MCP server's tool (nemdata/src/more/projects.js), on a made-up list."""
import datetime as dt
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import aemo_projects  # noqa: E402
from display import build, more  # noqa: E402
from display.more import projects  # noqa: E402

# AEMO's own totals, from the Summary sheet of the October 2026 workbook: MW by status and technology, without non-scheduled units.
SUMMARY = {"2026-10-30": {
    "Announced Withdrawal": {"Coal": 6010, "Gas Turbine": 1162.5}, "In Commissioning": {"Gas Turbine": 750, "Solar PV": 1169.58, "Wind": 2182.4, "Battery Storage": 187.6},
    "In Service": {"Coal": 15325, "Gas Turbine": 10366.88, "Hydro": 7864.82, "Solar PV": 11993.98, "Wind": 12507.34, "Battery Storage": 7828.62},
    "Committed": {"Hydro": 2452, "Solar PV": 1750.92, "Wind": 1832.56, "Battery Storage": 7917.79}, "Committed*": {"Solar PV": 1142.3, "Wind": 204.6, "Battery Storage": 1660.25},
    "Anticipated": {"Gas Turbine": 516.6, "Hydro": 1998, "Solar PV": 5972.8, "Wind": 6223.2, "Battery Storage": 13904.71, "Other": 189},
    "Publicly Announced": {"Gas Turbine": 9424, "Hydro": 14599.5, "Solar PV": 56177.12, "Wind": 104809.84, "Battery Storage": 161794.59, "Other": 7223.01}}}


def unit(n, region, station, name, tech, detail, mw, status, **more_):
    """A row of the made-up first workbook."""
    return {"Gen Info Unit ID": n, "Region": region, "Site Name": station, "Unit Name": name, "DUID": None, "Technology Type": tech, "Technology Detail": detail,
            "Gas Turbine Fuel Type": None, "Dispatch Type": "Scheduled", "Agg Nameplate Capacity (MW AC)": mw, "Agg Nameplate Storage Capacity (MWh)": None,
            "Max Site Capacity (AC)": mw, "Commitment Status": status, "Full Commercial Use Date": None, "Expected Closure Year": None, "Closure Date": None, "Site Owner": "Owner Pty Ltd", **more_}


DAY = dt.datetime
YEAR, DATE, USE, MWH, DUID = "Expected Closure Year", "Closure Date", "Full Commercial Use Date", "Agg Nameplate Storage Capacity (MWh)", "DUID"
GEN = [
    unit(1, "NSW1", "Big Coal", "Big Coal:1", "Coal", "Black Coal", 700, "Announced Withdrawal", **{DUID: "BC1", DATE: DAY(2029, 4, 30), "Site Owner": " Big &amp;amp; Co Pty Ltd (ACN 123 456 789) as trustee"}),
    unit(2, "NSW1", "Big Coal", "Big Coal:2", "Coal", "Black Coal", 700.0, "Announced Withdrawal", **{DUID: "BC2", DATE: DAY(2029, 4, 30), "Site Owner": "Big & Co Pty Ltd as trustee"}),
    unit(3, "NSW1", "Big Coal Battery", "BCB1", "Battery Storage", "Lithium-ion", 460, "In Service", **{DUID: "BCB1 ", YEAR: 2045, MWH: 1073}),
    unit(4, "VIC1", "Brown A", 7, "Coal", "Brown Coal", 560, "In Service", **{DUID: "BA1", YEAR: 2035, "Max Site Capacity (AC)": 600}),
    unit(5, "VIC1", "Brown AB", "AB:1", "Coal", "Brown Coal", 500, "In Service", **{YEAR: 2200}),
    unit(6, "SA1", "Island B", "B1", "Gas Turbine", "Steam Turbine", 200, "Withdrawn", **{DATE: DAY(2026, 6, 30), "Gas Turbine Fuel Type": "Natural Gas"}),
    unit(7, "SA1", "Island B", "B2", "Gas Turbine", "Steam Turbine", 200, "Announced Withdrawal", **{DATE: DAY(2028, 6, 30), "Gas Turbine Fuel Type": "Natural Gas; Diesel/ Fuel Oil"}),
    unit(8, "SA1", "No Year", "NY", "Gas Turbine", "OCGT", 12.5, "In Service", **{"Dispatch Type": "Non-scheduled"}),
    unit(9, "QLD1", "Sunny Hybrid", "SH", "Solar PV", "Fixed", 132, "Anticipated", **{USE: DAY(2028, 6, 15), YEAR: 2054, "Dispatch Type": "Semi-scheduled"}),
    unit(10, "QLD1", "Sunny Hybrid", "SH", "Battery Storage", "Lithium-ion", 100, "Committed*", **{USE: DAY(2027, 9, 30), YEAR: 2048, MWH: 33000}),
    unit(11, "NSW1", "Pumped 2.0.", "P1", "Hydro", "Pumped Hydro", 363, "Committed", **{"Max Site Capacity (AC)": 734, USE: DAY(2029, 9, 30), YEAR: 2129, MWH: 58330}),
    unit(12, "NSW1", "Pumped 2.0.", "P2", "Hydro", "Pumped Hydro", 371, "Committed", **{"Max Site Capacity (AC)": 734, USE: DAY(2029, 3, 25), YEAR: 2129, MWH: 58330}),
    *(unit(100 + i, "TAS1", f"Windy {i:03d}", "W", "Wind", "Offshore - fixed" if i == 0 else "Onshore", 10 + i, "Publicly Announced") for i in range(300)),
]
CLOSURES = [{k: g[k] for k in ("Gen Info Unit ID", "DUID", "Commitment Status", YEAR, DATE)} for g in GEN if g["Commitment Status"] != "Publicly Announced" and g["Site Name"] != "No Year"]
for r in CLOSURES:
    r[YEAR] = r[YEAR] or r[DATE].year
CLOSURES[3]["Commitment Status"] = "Committed"   # Brown A: the lists differ


def made_up() -> dict:
    return aemo_projects.extract([dict(g) for g in GEN], [dict(c) for c in CLOSURES], "2026-10-30", "2026-10-30")


class Extract(unittest.TestCase):
    def test_a_made_up_pair_of_workbooks(self):
        doc = made_up()
        rows = {(u[1], u[2], u[4]): dict(zip(doc["columns"], u)) for u in doc["units"]}
        a = rows["Big Coal", "Big Coal:1", "Coal"]
        self.assertEqual((a["owner"], a["closure_date"], a["closure_year"], a["region"], a["mw"]), ("Big & Co Pty Ltd as trustee", "2029-04-30", 2029, "nsw", 700))
        self.assertEqual(rows["Big Coal Battery", "BCB1", "Battery Storage"]["duid"], "BCB1")
        self.assertEqual(rows["Brown A", "7", "Coal"]["status"], "In Service")
        self.assertEqual(doc["differences"], [{"region": "vic", "station": "Brown A", "unit": "7", "figure": "status", "generation_information": "In Service", "closure_list": "Committed"}])
        self.assertEqual(json.loads(aemo_projects.text(doc)), doc)
        self.assertNotIn("Gen Info Unit ID", doc["columns"])

    def test_the_check_against_aemos_summary(self):
        doc = made_up()
        head, right = (None, "Commitment Status", "Coal", "Gas Turbine", "Total"), (None, "In Service", 1060, 0, 1060)
        self.assertEqual(aemo_projects.check([("Summary",), head, right], doc), 2)   # the non-scheduled gas unit isn't counted
        for bad in ([head, (None, "In Service", 1100, 0, 1100)], [("Summary",)]):
            with self.assertRaises(SystemExit):
                aemo_projects.check(bad, doc)

    def test_layout_changes_stop_it(self):
        with self.assertRaises(SystemExit):
            aemo_projects.extract([{k: v for k, v in g.items() if k != "Site Owner"} for g in GEN], CLOSURES, "2026-10-30", "2026-10-30")
        with self.assertRaises(SystemExit):
            aemo_projects.extract(GEN, [*CLOSURES, {**CLOSURES[0], "Gen Info Unit ID": 999}], "2026-10-30", "2026-10-30")

    def test_the_kept_extract(self):
        doc = json.loads(projects.EXTRACT.read_text(encoding="utf-8"))
        at = {c: i for i, c in enumerate(doc["columns"])}
        self.assertEqual(list(at), list(aemo_projects.COLUMNS))
        self.assertGreater(len(doc["units"]), 1500)
        same = Counter(tuple(u[at[c]] for c in ("region", "station", "unit", "technology", "duid")) for u in doc["units"])
        self.assertEqual([k for k, n in same.items() if n > 1], [])
        self.assertTrue(all(u[at["mw"]] is not None and u[at["region"]] in ("nsw", "qld", "sa", "tas", "vic") for u in doc["units"]))
        theirs = SUMMARY.get(doc["published"]["generation_information"])
        if theirs is None:
            self.skipTest("a newer list: scripts/aemo_projects.py checked it against its own Summary sheet")
        ours = defaultdict(float)
        for u in doc["units"]:
            if u[at["dispatch_type"]] != "Non-scheduled":
                ours[u[at["status"]], u[at["technology"]]] += u[at["mw"]]
        self.assertEqual({k: round(v, 2) for k, v in ours.items() if round(v, 2) and k[0] != "Withdrawn"}, {(s, t): v for s, by in theirs.items() for t, v in by.items()})
        coal = lambda name: sum(u[at["mw"]] for u in doc["units"] if u[at["station"]].startswith(name) and u[at["technology"]] == "Coal")  # noqa: E731
        self.assertEqual([coal(n) for n in ("Eraring", "Bayswater", "Loy Yang A", "Yallourn")], [2880, 2715, 2210, 1450])

    def test_the_file(self):
        class Bucket(dict):
            put_bytes = dict.__setitem__
        b = Bucket()
        with tempfile.TemporaryDirectory() as t:
            projects.run(more.Context([], (0, 1), t, t, None, more.Site(b, projects.PREFIX)))
        self.assertEqual(list(b), ["projects/nem.json"])
        self.assertTrue(build.SITE_KEYS.match("projects/nem.json"))
        for change in ({"technology": "Fusion"}, {"status": "Perhaps"}):
            doc = made_up()
            for k, v in change.items():
                doc["units"][0][doc["columns"].index(k)] = v
            with self.assertRaises(SystemExit):
                projects.build_file(doc, "x")
        twice = made_up()
        twice["units"].append(twice["units"][0])
        with self.assertRaises(SystemExit):
            projects.build_file(twice, "x")


JS = r"""
import { readFileSync } from "node:fs";
import { serveMcp } from "@/mcp.js";
import { UNITS_PER_PAGE } from "@/more/projects.js";
const objects = { "projects/nem.json": JSON.parse(readFileSync(process.argv[2], "utf8")), "version.json": { version: "1" } };
const env = { SITE: { async get(k) { return k in objects ? { text: async () => JSON.stringify(objects[k]) } : null; }, async head(k) { return k in objects ? {} : null; } } };
let now = Date.parse("2026-12-23T02:00:00Z");
const call = async (args) => { const c = (await (await serveMcp(new Request("https://nemdata.test/mcp", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "projects_and_closures", arguments: args } }) }), env, now, {}, null)).json()).result; return JSON.parse(c.content[0].text); };
const asks = JSON.parse(process.argv[3]), out = { per: UNITS_PER_PAGE };
for (const [k, a] of Object.entries(asks)) out[k] = await call(a);
now = Date.parse("2027-03-20T02:00:00Z"); out.later = await call({ fuel: "coal" });
process.stdout.write(JSON.stringify(out));
"""
ASKS = {
    "all": {}, "coal2035": {"fuel": "coal", "to_year": 2035}, "stations": {"fuel": "coal", "detail": "station"}, "totals": {"detail": "totals"},
    "new": {"kind": "new_projects"}, "new2": {"kind": "new_projects", "page": 2}, "newDates": {"kind": "new_projects", "sort": "date", "from_year": 2027}, "newTotals": {"kind": "new_projects", "detail": "totals"},
    "pumped": {"fuel": "pumped hydro", "status": "committed", "detail": "station"}, "committed": {"status": "committed"}, "islandB": {"station": "island b"}, "browna": {"station": "Brown A power station"},
    "code": {"station": "bc2"}, "bigcoal": {"station": "Big Coal"}, "gone": {"status": "withdrawn"}, "offshore": {"fuel": "offshore wind", "kind": "new_projects"}, "vic": {"region": "Victoria"},
    "e1": {"region": "WA"}, "e2": {"fuel": "nuclear"}, "e3": {"kind": "closures", "status": "committed"}, "e4": {"kind": "new_projects", "status": "in_service"}, "e5": {"from_year": 2030, "to_year": 2029},
    "e6": {"page": 2}, "e7": {"station": "Pumped 2.0"}, "e8": {"station": "No Year"}, "e9": {"station": "Atlantis"}, "e10": {"kind": "new_projects", "page": 9}, "e11": {"status": "proposed"},
}


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Tool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as t:
            f, d = Path(t) / "t.mjs", Path(t) / "nem.json"
            f.write_text(JS.replace("@/", f"{(ROOT / 'nemdata/src').as_uri()}/"))
            d.write_text(json.dumps(projects.build_file(made_up(), "2026-12-23T00:00:00+00:00")))
            r = subprocess.run(["node", str(f), str(d), json.dumps(ASKS)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.r = json.loads(r.stdout)

    def rows(self, k):
        a = self.r[k]["answer"]
        return [dict(zip(a["columns"], x)) for x in a["rows"]]

    def test_closures_by_date(self):
        a = self.r["all"]["answer"]
        self.assertEqual([(x["station"], x["closure_year"], x["closure_date"]) for x in self.rows("all")],
                         [("Island B", 2028, "2028-06-30"), ("Big Coal", 2029, "2029-04-30"), ("Big Coal", 2029, "2029-04-30"), ("Brown A", 2035, None), ("Big Coal Battery", 2045, None), ("Brown AB", 2200, None)])
        self.assertEqual((a["kind"], a["units_found"], a["total_mw"], a["total_mwh"], a["page"], a["pages"], a["next_page"]), ("closures", 6, 3120, 1073, 1, 1, None))
        self.assertEqual(a["mw_by_status"], {"Announced Withdrawal": 1600, "In Service": 1520})
        self.assertEqual(a["published"], {"generation_information": "2026-10-30", "closure_list": "2026-10-30"})
        notes = " ".join(a["notes"])
        for said in ("1 unit (12.5 MW) for which AEMO's list gives no expected closure year: No Year", "Island B, B1, 200 MW, closed 2026-06-30", "1 unit (500 MW) has a closure year of 2100 or later",
                     "differ on the status of Brown A, 7: In Service (used here) and Committed"):
            self.assertIn(said, notes)
        self.assertNotIn("newer lists", notes)
        self.assertIn("newer lists", " ".join(self.r["later"]["answer"]["notes"]))
        self.assertIn("plans", self.r["all"]["note"])

    def test_coal_closing_by_2035(self):
        self.assertEqual((self.r["coal2035"]["answer"]["total_mw"], self.r["coal2035"]["answer"]["units_found"]), (1960, 3))

    def test_by_station(self):
        first = self.rows("stations")[0]
        self.assertEqual((first["station"], first["units"], first["mw"]), ("Big Coal", 2, 1400))
        p = self.rows("pumped")
        self.assertEqual([(x["station"], x["units"], x["mw"], x["mwh"], x["full_use_first"], x["full_use_last"]) for x in p], [("Pumped 2.0.", 2, 734, 116660, "2029-03-25", "2029-09-30")])

    def test_totals(self):
        a = self.r["totals"]["answer"]
        self.assertEqual(a["totals"][0], ["New South Wales", "coal", "Announced Withdrawal", 2, 1400, None])
        self.assertEqual(sum(x[4] for x in a["totals"]), a["total_mw"])
        self.assertEqual(sum(x[4] for x in a["by_year"]), a["total_mw"])
        self.assertEqual(a["by_year"][0], [2028, "gas", "Announced Withdrawal", 1, 200, None])
        self.assertEqual(self.r["newTotals"]["answer"]["by_year"][-1], [None, "wind", "Publicly Announced", 300, 47850, None])

    def test_new_projects(self):
        a, b = self.r["new"]["answer"], self.r["new2"]["answer"]
        self.assertEqual((a["units_found"], a["pages"], a["next_page"], b["next_page"], len(a["rows"]), len(b["rows"])), (304, 2, 2, None, self.r["per"], 304 - self.r["per"]))
        self.assertEqual([x["mw"] for x in self.rows("new")][:3], [371, 363, 309])
        self.assertIn("47,850 MW of the 48,816 MW is only publicly announced.", a["notes"])
        self.assertTrue(any("33,000 MWh for 100 MW" in n for n in a["notes"]))
        self.assertEqual([x["full_use_date"] for x in self.rows("newDates")], ["2027-09-30", "2028-06-15", "2029-03-25", "2029-09-30"])
        self.assertTrue(any("300 units (47,850 MW) for which AEMO's list gives no date" in n for n in self.r["newDates"]["answer"]["notes"]))
        self.assertEqual((self.r["committed"]["answer"]["kind"], self.r["committed"]["answer"]["mw_by_status"]), ("new_projects", {"Committed": 734, "Committed*": 100}))
        self.assertIn("Committed*:", self.r["committed"]["definitions"]["status"])
        self.assertEqual([x["station"] for x in self.rows("offshore")], ["Windy 000"])

    def test_a_station_by_name_or_code(self):
        self.assertEqual([x["unit"] for x in self.rows("islandB")], ["B2"])
        self.assertEqual(self.rows("islandB")[0]["technology"], "Steam Turbine, Natural Gas or Diesel/Fuel Oil")
        self.assertEqual([x["station"] for x in self.rows("browna")], ["Brown A"])
        self.assertEqual([x["duid"] for x in self.rows("code")], ["BC2"])
        self.assertEqual(len(self.rows("bigcoal")), 3)
        self.assertEqual([x["unit"] for x in self.rows("gone")], ["B1"])
        self.assertEqual({x["region"] for x in self.rows("vic")}, {"Victoria"})

    def test_questions_it_cannot_answer(self):
        for k, said in {"e1": 'Unknown region "WA"', "e2": 'Unknown fuel "nuclear"', "e3": "ask for new_projects", "e4": "ask for closures", "e5": "no later than", "e6": "There is 1 page",
                        "e7": "Ask for kind: new_projects, which has 2 matching units (Pumped 2.0.)", "e8": "1 matching unit has no expected closure year", "e9": "Check the name", "e10": "There are 2 pages", "e11": "status must be one of"}.items():
            self.assertIn(said, self.r[k]["error"], k)


if __name__ == "__main__":
    unittest.main()
