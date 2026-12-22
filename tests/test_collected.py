"""The collected 5-minute figures against AEMO's final records (scripts/display/collected.py), on a small made-up store."""
import json
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from aemo import r2  # noqa: E402
from display import build, collected  # noqa: E402

DAY = "2026-12-20"


def store(raw: str, name: str = "day-20.parquet") -> None:
    import duckdb

    con = duckdb.connect()
    ts = f"TIMESTAMP '{DAY}' + i * INTERVAL 5 MINUTE AS SETTLEMENTDATE"
    fcas = ", ".join(f"{n} + 0.004 AS {s}RRP" for n, s in enumerate(collected.SERVICES))
    late = f"TIMESTAMP '{DAY}' AS LASTCHANGED"
    sql = {
        "DISPATCHPRICE": f"SELECT {ts}, r AS REGIONID, v AS INTERVENTION, CASE v WHEN 0 THEN 80.123 ELSE 9999 END AS RRP, {fcas}, {late} FROM range(1, 289) t(i), (VALUES ('NSW1'), ('SA1')) x(r), (VALUES (0), (1)) y(v) WHERE v = 0 OR i = 100",
        "DISPATCHREGIONSUM": f"SELECT {ts}, r AS REGIONID, v AS INTERVENTION, 1000.0 + v AS TOTALDEMAND, -50.0 AS NETINTERCHANGE, {late} FROM range(1, 289) t(i), (VALUES ('NSW1'), ('SA1')) x(r), (VALUES (0), (1)) y(v) WHERE v = 0 OR i = 100",
        "DISPATCHINTERCONNECTORRES": f"SELECT {ts}, 'V-SA' AS INTERCONNECTORID, 0 AS INTERVENTION, 120.0 AS MWFLOW, 600.0 AS EXPORTLIMIT, -500.0 AS IMPORTLIMIT, {late} FROM range(1, 289) t(i)",
        "DISPATCHCONSTRAINT": f"SELECT {ts}, 'C_BIND' AS CONSTRAINTID, 0 AS INTERVENTION, -12.5 AS MARGINALVALUE, 0.0 AS VIOLATIONDEGREE, {late} FROM range(1, 11) t(i)",
        "DISPATCH_UNIT_SCADA": f"SELECT {ts}, u AS DUID, 55.55 AS SCADAVALUE FROM range(1, 289) t(i), (VALUES ('A1'), ('B1')) x(u)",
    }
    for t, q in sql.items():
        d = os.path.join(raw, "parquet", t, "version=1", "month=2026-12")
        os.makedirs(d, exist_ok=True)
        con.execute(f"COPY ({q}) TO '{d}/{name}' (FORMAT parquet)")


def dispatch(s: int) -> dict:
    fcas = [n + 0.004 for n in range(10)]
    return {"regions": {r: {"price": 80.123, "services": fcas, "demand": 1001.0 if s == 99 else 1000.0, "net_imports": 50.0} for r in ("nsw", "sa")},
            "links": {"v-sa": [120.0, 600.0, -500.0]}, "constraints": [["C_BIND", -12.5, 1, 1, 0]] if s < 10 else []}


class Collected(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        raw = os.path.join(self.tmp.name, "raw")
        store(raw)
        self.read, self.site = r2.LocalBucket(raw), r2.LocalBucket(os.path.join(self.tmp.name, "site"))

    def put(self, change=lambda s, d, u: (d, u), day=DAY):
        for s in range(288):
            d, u = change(s, dispatch(s), {"units": {"A1": 55.55, "B1": 55.5}})
            for kind, doc in (("dispatch", d), ("scada", u)):
                if doc is not None:
                    self.site.put_bytes(f"_collect/{kind}/{day}/{s:03d}.json", json.dumps(doc).encode())

    def run_it(self, at=datetime(2026, 12, 22, 21, 0, tzinfo=timezone.utc)):
        return collected.run(self.read, self.site, os.path.join(self.tmp.name, "work"), at)

    def test_a_day_that_agrees(self):
        self.put()
        self.site.put_bytes("_collect/dispatch/2026-12-21/000.json", json.dumps(dispatch(0)).encode())
        rec = self.run_it()
        self.assertEqual((rec["compared"], rec["waiting"]), ([DAY], ["2026-12-21"]), "the next day waits for AEMO's records")
        r = rec["days"][DAY]
        self.assertTrue(r["pass"], r)
        self.assertEqual({k: c["compared"] for k, c in r["checks"].items()},
                         {"prices": 576, "service_prices": 5760, "demand": 576, "net_imports": 576, "flows_and_limits": 864, "constraints": 10, "unit_output": 576},
                         "prices from the pricing run, demand from the physical one at 8:20 am")
        self.assertEqual(collected.line(DAY, r), "2026-12-20: pass; 288 and 288 of 288 intervals; every figure agrees")
        self.assertEqual(json.loads(self.site.get_bytes(collected.COMPARE))["days"][DAY]["held"], {"dispatch": 288, "scada": 288})
        self.assertEqual(self.run_it()["compared"], [], "once a day")

    def test_what_falls_short_is_counted(self):
        def change(s, d, u):
            if s == 0:
                d["regions"]["sa"]["price"] = 80.13
            if s == 1:
                d["constraints"] = []
            if s == 200:
                d["constraints"] = [["C_NEW", 3.0, 1, 1, 0]]
            if s == 5:
                u["units"].pop("B1")
            if s == 6:
                u["units"]["A1"] = 56.0
            return (None if s == 287 else d), u
        self.put(change)
        r = self.run_it()["days"][DAY]
        c = r["checks"]
        self.assertFalse(r["pass"])
        self.assertEqual(r["held"], {"dispatch": 287, "scada": 288})
        self.assertEqual((c["prices"]["differ"], c["prices"]["largest_gap"], c["prices"]["first"]), (1, 0.007, [["00:05", "sa"]]))
        self.assertEqual((c["constraints"]["one_side_only"], c["constraints"]["first"]), (2, [["00:10", "C_BIND"], ["16:45", "C_NEW"]]))
        self.assertEqual((c["unit_output"]["one_side_only"], c["unit_output"]["differ"]), (1, 1))
        self.assertTrue(c["demand"]["pass"], "an interval not held is counted as not held, not as a difference")
        self.assertEqual(collected.line(DAY, r), "2026-12-20: short; 287 and 288 of 288 intervals; differing: prices 1 of 574 (largest gap 0.007), "
                                                 "constraints 2 of 11 (largest gap 0), unit output 2 of 576 (largest gap 0.45)")

    def test_early_figures_are_not_finals(self):
        d = os.path.join(self.tmp.name, "raw", "parquet", "DISPATCHPRICE", "version=1", "month=2026-12")
        os.rename(os.path.join(d, "day-20.parquet"), os.path.join(d, f"day-{DAY}__provisional__x.parquet"))
        self.put()
        rec = self.run_it()
        self.assertEqual((rec["compared"], rec["waiting"]), ([], [DAY]))

    def test_a_part_day_against_the_early_report(self):
        for t in collected.TABLES:
            d = os.path.join(self.tmp.name, "raw", "parquet", t, "version=1", "month=2026-12")
            if t in ("DISPATCHINTERCONNECTORRES", "DISPATCHCONSTRAINT"):
                os.remove(os.path.join(d, "day-20.parquet"))
            else:
                os.rename(os.path.join(d, "day-20.parquet"), os.path.join(d, f"day-{DAY}__provisional__x.parquet"))
        self.put(lambda s, d, u: (d, u) if s >= 168 else (None, None))   # from 2:05 pm
        r = collected.report_day(self.read, self.site, os.path.join(self.tmp.name, "w"), DAY)
        self.assertEqual((r["pass"], r["records"], sorted(r["checks"])), (True, "early (AEMO's next-morning report)", ["demand", "net_imports", "prices", "service_prices", "unit_output"]), "what the report has, for the intervals held")
        self.assertEqual(r["checks"]["prices"]["compared"], 240)
        self.assertEqual(r["checks"]["unit_output"]["units_not_in_the_report"], 0)
        self.put(lambda s, d, u: (d, {**u, "units": {**u["units"], "SMALLWF": 7.5}}) if s >= 168 else (None, None))
        r = collected.report_day(self.read, self.site, os.path.join(self.tmp.name, "w3"), DAY)
        self.assertEqual((r["pass"], r["checks"]["unit_output"]["units_not_in_the_report"]), (True, 1), "a unit the report leaves out is counted, not a fault")
        self.assertIsNone(collected.report_day(self.read, self.site, os.path.join(self.tmp.name, "w2"), "2026-12-21"))

    def test_against_the_live_panel_and_the_day_file(self):
        self.put(lambda s, d, u: (d, u) if s >= 168 else (None, None))
        full = lambda v: [v] * 288  # noqa: E731
        zero = {g: full(0) for g in ("coal", "gas", "hydro", "wind", "solar", "battery", "other")}
        put = lambda k, d: self.site.put_bytes(k, json.dumps(d).encode())  # noqa: E731
        put("live/units.json", {"units": {"A1": ["sa", "wind", "G"], "B1": ["sa", "battery", "B"]}})
        region = lambda r: {"price": full(80.12) if r in ("nsw", "sa") else full(None), "demand": [1000] * 99 + [1001] + [1000] * 188 if r in ("nsw", "sa") else full(None), "net_imports": full(50) if r in ("nsw", "sa") else full(None),  # noqa: E731
                            "output": {**zero, **({"wind": full(55.6), "battery": full(55.5)} if r == "sa" else {})}, "charging": full(0)}
        link = {"flow": full(120), "export_limit": full(600), "import_limit": full(-500)}
        for r in build.REGIONS.values():
            f = region(r)
            f["output"] = {g: [x if i % 2 == 0 else None for i, x in enumerate(v)] for g, v in f["output"].items()}
            f["charging"] = [x if i % 2 == 0 else None for i, x in enumerate(f["charging"])]
            put(f"live/day/{r}/{DAY}.json", f)
        put(f"live/link/v-sa/{DAY}.json", link)
        put(f"_collect/day/{DAY}.json", {"regions": {r: region(r) for r in build.REGIONS.values()}, "links": {"v-sa": link}})
        p = collected.panel_day(self.site, DAY)
        self.assertTrue(p["pass"], p)
        self.assertEqual((p["from"], p["to"], p["held"]), ("14:05", "24:00", {"dispatch": 120, "scada": 120}))
        self.assertEqual((p["the live panel's files"]["checks"]["output_by_fuel"]["compared"], p["the collectors' day file"]["checks"]["output_by_fuel"]["compared"]), (60 * 40, 120 * 40), "the panel's readings, and every one")
        # A wrong figure in the day file, and an interval the panel has and the collectors lack.
        d = {"regions": {r: region(r) for r in build.REGIONS.values()}, "links": {"v-sa": link}}
        d["regions"]["sa"]["output"]["wind"][200] = 60
        put(f"_collect/day/{DAY}.json", d)
        self.site.delete([f"_collect/dispatch/{DAY}/210.json"])
        p = collected.panel_day(self.site, DAY)
        self.assertEqual((p["pass"], p["the collectors' day file"]["checks"]["output_by_fuel"]["first"], p["the live panel's files"]["they_have_and_the_collectors_lack"]), (False, [["16:45", "sa", "wind"]], {"dispatch": 2, "scada": 0}))

    def test_nothing_collected_yet(self):
        self.assertEqual(self.run_it(), {"compared": [], "waiting": [], "days": {}})
        self.assertNotIn(collected.COMPARE, self.site.list(""))

    def test_the_figures_match_the_collectors_order(self):
        js = (ROOT / "nemdata/src/collect.js").read_text()
        self.assertIn("SERVICES = [" + ", ".join(f'"{s}"' for s in collected.SERVICES) + "]", js)
        self.assertEqual(build.unexpected([collected.COMPARE]), [])
        self.assertEqual(date.fromisoformat(DAY).isoformat(), DAY)


if __name__ == "__main__":
    unittest.main()
