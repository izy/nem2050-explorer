"""models/pyomo/demand.py and scripts/build_demand.py on small made-up AEMO zips: the 2049-50 year,
the last half-hour of each 2-hour period, the peak, the size and SHA-256 checks, the file's own
checksum, and the swap reaching the model's data."""
import csv
import datetime as dt
import hashlib
import io
import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
sys.path.insert(0, str(ROOT / "scripts"))
import demand  # noqa: E402


def value(region_i: int, day: dt.date, hh: int) -> float:
    """A made-up demand that tells every region, day and half-hour apart."""
    return 1000.0 * (region_i + 1) + (day - dt.date(2049, 7, 1)).days + hh / 100.0


def trace_csv(region_i: int, first=dt.date(2048, 7, 1), last=dt.date(2050, 12, 31)) -> str:
    out = io.StringIO()
    w = csv.writer(out, quoting=csv.QUOTE_NONNUMERIC)
    w.writerow(["Year", "Month", "Day"] + [f"{i:02d}" for i in range(1, 49)])
    d = first
    while d <= last:
        out.write(f"{d.year},{d.month},{d.day}," + ",".join(repr(value(region_i, d, hh)) for hh in range(1, 49)) + "\n")
        d += dt.timedelta(1)
    return out.getvalue()


def make_zips(folder: Path, scenario: str, dotted: bool = False, w: str = "2011") -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    listed = {}
    title = demand.SCENARIOS[scenario]
    for i, r in enumerate(demand.REGIONS):
        name = demand.zip_name(r, scenario)
        path = folder / (name.replace(" ", ".") if dotted else name)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            base = f"demand_{r}_{title}/{demand.STATE[r]}_{r}_RefYear_{w}_{title.upper().replace(' ', '_')}"
            z.writestr(base + "_POE50_OPSO_MODELLING.csv", trace_csv(i))
            z.writestr(base + "_POE50_OPSO_MODELLING_PVLITE.csv", trace_csv(i + 50))
            z.writestr(base + "_POE10_OPSO_MODELLING.csv", trace_csv(i + 90))
        listed[name] = {"size": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    return listed


class Build(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.spec = {"source": "aemo-isp2026", "scenario": "slower_growth"}

    def test_year_sampling_and_peak(self):
        listed = make_zips(self.tmp / "zips", "slower_growth")
        data, meta = demand.build(self.tmp / "zips", self.spec, "2011", listed=listed)
        dd = data["DdProf2050"]
        self.assertEqual(len(dd), 15 * 4380)
        # Period 1 is half-hour 4 of 1 July 2049; period 13 is half-hour 4 of 2 July; the last is
        # half-hour 48 of 30 June 2050 (365 days, no 29 February in 2049-50).
        self.assertEqual(dd[("2011", "NQ", "1")], value(0, dt.date(2049, 7, 1), 4))
        self.assertEqual(dd[("2011", "NQ", "2")], value(0, dt.date(2049, 7, 1), 8))
        self.assertEqual(dd[("2011", "NQ", "13")], value(0, dt.date(2049, 7, 2), 4))
        self.assertEqual(dd[("2011", "TAS", "4380")], value(14, dt.date(2050, 6, 30), 48))
        self.assertEqual(data["PeakDemandW"][("2011", "TAS")], value(14, dt.date(2050, 6, 30), 48))
        self.assertEqual(meta["former_name"], "Progressive Change")
        self.assertEqual(len(meta["sources"]), 15)
        self.assertTrue(all(s["member"].endswith("_POE50_OPSO_MODELLING.csv") for s in meta["sources"]))

    def test_poe_picks_its_own_file(self):
        listed = make_zips(self.tmp / "zips", "slower_growth")
        data, _ = demand.build(self.tmp / "zips", {**self.spec, "poe": 10}, "2011", listed=listed)
        self.assertEqual(data["DdProf2050"][("2011", "NQ", "1")], value(90, dt.date(2049, 7, 1), 4))

    def test_release_names_with_dots(self):
        listed = make_zips(self.tmp / "zips", "slower_growth", dotted=True)
        data, _ = demand.build(self.tmp / "zips", self.spec, "2011", listed=listed)
        self.assertEqual(len(data["DdProf2050"]), 15 * 4380)

    def test_size_and_sha256_checked(self):
        listed = make_zips(self.tmp / "zips", "slower_growth")
        name = demand.zip_name("CQ", "slower_growth")
        bad = {**listed, name: {**listed[name], "size": listed[name]["size"] + 1}}
        with self.assertRaisesRegex(demand.DemandError, "bytes"):
            demand.build(self.tmp / "zips", self.spec, "2011", listed=bad)
        bad = {**listed, name: {**listed[name], "sha256": "0" * 64}}
        with self.assertRaisesRegex(demand.DemandError, "SHA-256"):
            demand.build(self.tmp / "zips", self.spec, "2011", listed=bad)
        demand.build(self.tmp / "zips", self.spec, "2011", listed=bad, verify_zips=False)  # size only

    def test_missing_day_refused(self):
        text = trace_csv(0)
        lines = [l for l in text.splitlines(True) if not l.startswith("2050,2,3,")]
        with self.assertRaisesRegex(demand.DemandError, "364 days"):
            demand.half_hours("".join(lines))

    def test_spec_checked(self):
        for bad in ({"source": "x", "scenario": "step_change"}, {"source": "aemo-isp2026", "scenario": "progressive"},
                    {"source": "aemo-isp2026", "scenario": "step_change", "poe": 25},
                    {"source": "aemo-isp2026", "scenario": "step_change", "year": 2040}):
            with self.assertRaises(demand.DemandError):
                demand.check_spec(bad)

    def test_write_read_load_and_tamper(self):
        listed = make_zips(self.tmp / "zips", "slower_growth")
        data, meta = demand.build(self.tmp / "zips", self.spec, "2011", listed=listed)
        out = self.tmp / "out"
        demand.write(out / demand.file_name(self.spec, "2011"), data, meta)
        got = demand.load(self.spec, "2011", out)
        self.assertEqual(got["data"], data)
        self.assertEqual(got["meta"]["nem_twh"], meta["nem_twh"])
        with self.assertRaisesRegex(demand.DemandError, "not built"):
            demand.load({**self.spec, "scenario": "step_change"}, "2011", out)
        p = out / demand.file_name(self.spec, "2011")
        p.write_bytes(p.read_bytes() + b"\0")
        with self.assertRaisesRegex(demand.DemandError, "SHA-256"):
            demand.load(self.spec, "2011", out)

    def test_cli_check_compares_with_csiro(self):
        import build_demand as bd
        listed = make_zips(self.tmp / "zips", "step_change")
        data, _ = demand.build(self.tmp / "zips", {"source": "aemo-isp2026", "scenario": "step_change"}, "2011", listed=listed)
        ok, lines = bd.check(data, dict(data["DdProf2050"]), "2011")
        self.assertTrue(ok)
        scaled = {k: v * 1.02 for k, v in data["DdProf2050"].items()}
        ok, lines = bd.check(data, scaled, "2011")
        self.assertFalse(ok)
        self.assertIn("FAIL", lines[0])


class Model(unittest.TestCase):
    """The file the model reads, found through NEM_DEMAND (the full swap in scenario_param_data is
    checked against DataUpLoad2050.gdx by tests/test_test_scenarios.py where the files are built)."""

    def test_swap_reaches_the_data(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        spec = {"source": "aemo-isp2026", "scenario": "accelerated_transition"}
        listed = make_zips(tmp / "zips", "accelerated_transition")
        data, meta = demand.build(tmp / "zips", spec, "2011", listed=listed)
        demand.write(tmp / "out" / demand.file_name(spec, "2011"), data, meta)
        import os
        old = os.environ.get("NEM_DEMAND")
        os.environ["NEM_DEMAND"] = str(tmp / "out")
        self.addCleanup(lambda: os.environ.pop("NEM_DEMAND") if old is None else os.environ.__setitem__("NEM_DEMAND", old))
        got = demand.load(spec, "2011")
        self.assertEqual(got["meta"]["scenario_name"], "Accelerated Transition")
        self.assertEqual(got["meta"]["former_name"], "Green Energy")
        # scenario_param_data's own step: the case's demand replaces the weather year's.
        case = {"demand": spec, "test": "C14", "case": "high", "changes": []}
        raw = {"DdProf2050": {("2011", "NQ", "1"): 5.0}, "PeakDemandW": {("2011", "NQ"): 5.0}}
        merged = {**raw, **demand.load(case["demand"], "2011")["data"]}
        self.assertEqual(merged["DdProf2050"][("2011", "NQ", "1")], value(0, dt.date(2049, 7, 1), 4))


if __name__ == "__main__":
    unittest.main()
