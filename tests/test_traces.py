"""Checks on traces at other time steps (models/pyomo/traces.py, change T3, test C06), on made-up
data. The check that the 2-hour build reproduces DataUpLoad2050.gdx needs CSIRO's 1.4 GB of
half-hourly source data: scripts/build_traces.py --check.

Run with: python3 -m unittest discover -s tests
"""
import gzip
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
import overrides as ov  # noqa: E402
import traces  # noqa: E402

N = traces.HALF_HOURS


def made_up():
    dd = {("NQ", i): 1000.0 + i for i in range(1, N + 1)}
    vre = {("WindOn", "NQ", i): 0.6 for i in range(1, N + 1)}
    vre.update({("SolLargePV", "NQ", i): (0.2 if i % 4 == 0 else 0.0) for i in range(1, N + 1)})
    hydro = {("NQ", i): 10.0 for i in range(1, N + 1)}
    return dd, vre, hydro, {"NQ": 2.0}


class Periods(unittest.TestCase):
    def test_period_sets(self):
        self.assertEqual(len(traces.periods(2)), 4380)
        self.assertEqual(len(traces.periods(1)), 8760)
        self.assertEqual(len(traces.periods(0.5)), 17520)

    def test_sample_follows_hourmapset(self):
        # HourMapSet: 2-hourly E:F maps half-hour 4h to h, hourly B:C maps 2h to h.
        self.assertEqual(traces.groups(2, "sample")[1], [4])
        self.assertEqual(traces.groups(2, "sample")[4380], [17520])
        self.assertEqual(traces.groups(1, "sample")[3], [6])
        self.assertEqual(traces.groups(0.5, "sample")[7], [7])
        self.assertEqual(traces.groups(2, "mean")[2], [5, 6, 7, 8])

    def test_bad_spec_refused(self):
        for bad in ({"step_hours": 3}, {"method": "max"}, {"step": 1}):
            with self.assertRaises(traces.TraceError):
                traces.check_spec(bad)


class Build(unittest.TestCase):
    def setUp(self):
        self.src = made_up()

    def test_sample_and_mean(self):
        s = traces.build(*self.src, "2011", 2, "sample")
        m = traces.build(*self.src, "2011", 2, "mean")
        self.assertEqual(s["DdProf2050"][("2011", "NQ", "1")], 1004.0)
        self.assertEqual(m["DdProf2050"][("2011", "NQ", "1")], 1002.5)
        self.assertEqual(s["PeakDemandW"][("2011", "NQ")], 1000.0 + N)
        self.assertEqual(s["RezProf2050"][("2011", "SolLargePV", "NQ", "1")], 0.2)
        self.assertAlmostEqual(m["RezProf2050"][("2011", "SolLargePV", "NQ", "1")], 0.05)

    def test_wind_adjusted_and_capped(self):
        s = traces.build(*self.src, "2011", 1, "sample")
        self.assertEqual(s["RezProf2050"][("2011", "WindOn", "NQ", "5")], 1.0)  # 0.6 * 2 capped at 1
        dd, vre, hydro, _ = self.src
        s = traces.build(dd, vre, hydro, {"NQ": 0.0}, "2011", 1, "sample")  # 0 in the sheet means 1
        self.assertEqual(s["RezProf2050"][("2011", "WindOn", "NQ", "5")], 0.6)

    def test_hydro_energy_kept_at_every_step(self):
        # MWh per half-hour * 2 = MW at every step, so sum over h of HydroInflow * dt is the source total.
        total = sum(self.src[2].values())
        for step in (2, 1, 0.5):
            for method in traces.METHODS:
                b = traces.build(*self.src, "2011", step, method)
                self.assertAlmostEqual(sum(b["HydroInflow"].values()) * step, total, places=6, msg=f"{step} {method}")

    def test_write_read_and_load(self):
        b = traces.build(*self.src, "2011", 1, "sample")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / traces.file_name("2011", 1, "sample")
            meta = traces.write(path, b, {"weather_year": "2011", "step_hours": 1.0, "method": "sample"})
            self.assertEqual(traces.write(path, b, {"weather_year": "2011", "step_hours": 1.0, "method": "sample"})["sha256"],
                             meta["sha256"])  # same values, same bytes
            got = traces.load({"step_hours": 1, "method": "sample"}, "2011", d)
            self.assertEqual(got["data"], b)
            self.assertEqual(len(got["periods"]), 8760)
            with self.assertRaises(traces.TraceError):  # another step's file is not there
                traces.load({"step_hours": 0.5, "method": "sample"}, "2011", d)
            with gzip.open(path, "ab") as f:  # changed bytes are refused
                f.write(b"x")
            with self.assertRaises(traces.TraceError):
                traces.load({"step_hours": 1, "method": "sample"}, "2011", d)


class Overrides(unittest.TestCase):
    def test_dt_follows_step(self):
        sv = {"dt": 2.0, "DiscountRate": 0.07}
        self.assertEqual(ov.apply_scalars({"traces": {"step_hours": 0.5, "method": "sample"}}, sv)["dt"], 0.5)
        self.assertEqual(ov.apply_scalars({"changes": []}, sv)["dt"], 2.0)

    def test_c06_cases(self):
        c06 = ov.load()["tests"]["C06"]["cases"]
        self.assertEqual({k: c["traces"]["step_hours"] for k, c in c06.items()}, {"low": 1, "high": 0.5, "mean_2h": 2})
        self.assertTrue(all(ov.run_ready(c) for c in c06.values()))


if __name__ == "__main__":
    unittest.main()


class DataYear(unittest.TestCase):
    """Test C19's 2035 step reads another year of the same files; 2050's files keep their names."""

    def test_year_in_spec_and_file_name(self):
        self.assertEqual(traces.spec_year({"step_hours": 2, "method": "sample"}), 2050)
        self.assertEqual(traces.spec_year({"step_hours": 2, "method": "sample", "year": 2035}), 2035)
        self.assertEqual(traces.file_name("2011", 2.0, "sample"), "traces-2011-2h-sample.csv.gz")
        self.assertEqual(traces.file_name("2011", 2.0, "sample", 2035), "traces-2011-2h-sample-y2035.csv.gz")
        for bad in (2021, 2056):
            with self.assertRaises(traces.TraceError):
                traces.check_spec({"step_hours": 2, "method": "sample", "year": bad})

    def test_load_checks_the_year(self):
        built = traces.build(*made_up(), "2011", 2.0, "sample")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / traces.file_name("2011", 2.0, "sample", 2035)
            traces.write(path, built, {"weather_year": "2011", "year": 2035, "step_hours": 2.0, "method": "sample"})
            got = traces.load({"step_hours": 2, "method": "sample", "year": 2035}, "2011", d)
            self.assertEqual(got["meta"]["year"], 2035)
            with self.assertRaises(traces.TraceError):
                traces.load({"step_hours": 2, "method": "sample", "year": 2040}, "2011", d)
