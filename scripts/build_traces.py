"""Build SEM's traces at 2-, 1- or half-hour steps from CSIRO's half-hourly source data (change T3).

Reads, from SEM v5's data-preparation folder (GenCost2026-27_Model/2050DataPreparartion_GenCost20261208):

    Data/DdAll.gdx            DdProfAll(w,Region,Year,hhr)          demand, MW (Year 2050 used)
    Data/allvre_<w>.gdx       REZProf<w>(VREGenTech,Region,Year,hhr) capacity factors (Year 2050)
    Data/HydroData.xlsx       Flows!V3:AA263523, HydroInflowhhr(w,hhr,Region), MWh per half-hour
    Data/ParameterData2050.xlsx  CapFacAdjust_working!AQ21:BF33, CFAdjust_int(Region,w)

(the ranges LoadData2050.gms reads) and writes traces-<w>-<step>-<method>.csv.gz and a manifest
for models/pyomo/traces.py. Source: Graham, Paul; Foster, James; Mediwaththe, Chathurika; Green,
David; & Brinsmead, Thomas (2025): Simple Electricity Model. v5. CSIRO. Data Collection.
https://doi.org/10.25919/kqv8-7m04, CC BY 4.0.

--check DataUpLoad2050.gdx also builds the 2-hour "sample" traces, the ones SEM uses, and fails
unless they reproduce DdProf2050, RezProf2050, HydroInflow and PeakDemandW in that file for the
weather year (relative difference at most 1e-12). The half-hourly sources are read once and
kept in <out>/source-<w>.pkl.gz for later builds.

Usage:
    python3 scripts/build_traces.py --data <...>/Data --weather-year 2011 --step 1 0.5 \
        --method sample [--check <...>/DataUpLoad2050.gdx] [--out build/traces]
"""
from __future__ import annotations

import argparse
import gzip
import os
import pickle
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
import inputs  # noqa: E402
import traces  # noqa: E402

TOL = 1e-12


def _stream(gdx: Path, symbol: str):
    """gdxdump's CSV rows of one symbol, as lists of strings (quotes removed)."""
    env_run = [inputs.gdxdump_path(), str(gdx), f"symb={symbol}", "format=csv"]
    env = dict(os.environ)
    here = str(Path(env_run[0]).resolve().parent)
    env["LD_LIBRARY_PATH"] = here + (":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
    with subprocess.Popen(env_run, stdout=subprocess.PIPE, text=True, env=env, bufsize=1 << 20) as p:
        next(p.stdout)  # header
        for line in p.stdout:
            yield line.rstrip("\n").replace('"', "").split(",")
        if p.wait() != 0:
            raise SystemExit(f"gdxdump failed on {gdx} {symbol}")


def read_sources(data: Path, workbook: Path, w: str, year: str = "2050") -> dict:
    import openpyxl
    t0 = time.time()
    dd = {}
    for row in _stream(data / "DdAll.gdx", "DdProfAll"):
        if row[0] == w and row[2] == year:
            dd[(row[1], int(row[3]))] = inputs._num(row[4])
    print(f"demand: {len(dd):,} values ({time.time() - t0:.0f} s)", flush=True)
    vre = {}
    for t, r, y, hhr, v in _stream(data / f"allvre_{w}.gdx", f"REZProf{w}"):
        if y == year:
            vre[(t, r, int(hhr))] = inputs._num(v)
    print(f"wind and solar: {len(vre):,} values ({time.time() - t0:.0f} s)", flush=True)
    wb = openpyxl.load_workbook(data / "HydroData.xlsx", read_only=True, data_only=True)
    rows = wb["Flows"].iter_rows(min_row=3, max_row=263523, min_col=22, max_col=27, values_only=True)
    regions = [str(c) for c in next(rows)[2:]]
    hydro = {}
    for row in rows:
        if row[0] is not None and str(int(row[0])) == w:
            for r, v in zip(regions, row[2:]):
                if v:
                    hydro[(r, int(row[1]))] = float(v)
    print(f"hydro: {len(hydro):,} values for {regions} ({time.time() - t0:.0f} s)", flush=True)
    wb = openpyxl.load_workbook(workbook, read_only=True, data_only=True)
    cf = list(wb["CapFacAdjust_working"].iter_rows(min_row=21, max_row=33, min_col=43, max_col=58, values_only=True))
    years = [str(int(y)) for y in cf[0][1:]]
    if w not in years:
        raise SystemExit(f"CFAdjust_int has no column for {w}")
    j = years.index(w) + 1
    cfa = {str(r[0]): float(r[j] or 0.0) for r in cf[1:] if r[0]}
    return {"dd": dd, "vre": vre, "hydro": hydro, "cfa": cfa}


def check(built: dict, gdx: Path, w: str) -> list[str]:
    bad = []
    for name in ("DdProf2050", "RezProf2050", "HydroInflow", "PeakDemandW"):
        ref = {k: v for k, v in inputs.read_symbol(gdx, name).items() if k[0] == w}
        mine = built[name]
        worst, n = 0.0, 0
        for k in set(ref) | set(mine):
            a, b = mine.get(k, 0.0), ref.get(k, 0.0)
            worst = max(worst, abs(a - b) / max(1.0, abs(b)))
            n += 1
        ok = worst <= TOL
        print(f"check {name}: {n:,} values, worst relative difference {worst:.1e} {'ok' if ok else 'FAIL'}")
        if not ok:
            bad.append(name)
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True, help="SEM v5's 2050DataPreparartion_.../Data folder")
    ap.add_argument("--workbook", type=Path, help="ParameterData2050.xlsx (default: in --data)")
    ap.add_argument("--weather-year", default="2011")
    ap.add_argument("--step", type=float, nargs="+", default=[1.0, 0.5])
    ap.add_argument("--method", nargs="+", default=["sample"], choices=traces.METHODS)
    ap.add_argument("--check", type=Path, help="DataUpLoad2050.gdx: the 2-hour sample build must reproduce it")
    ap.add_argument("--year", type=int, default=traces.YEAR,
                    help="data year (default 2050, SEM's; test C19's 2035 step uses 2035). --check always rebuilds 2050")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    w = str(args.weather_year)
    out = args.out or traces.default_dir()
    workbook = args.workbook or args.data / "ParameterData2050.xlsx"
    files = [args.data / "DdAll.gdx", args.data / f"allvre_{w}.gdx", args.data / "HydroData.xlsx", workbook]
    sources = {f.name: inputs.sha256_of(f) for f in files}
    year = str(args.year)
    cache = out / (f"source-{w}.pkl.gz" if args.year == traces.YEAR else f"source-{w}-y{year}.pkl.gz")
    src = None
    if cache.exists():
        with gzip.open(cache, "rb") as f:
            got = pickle.load(f)
        if got.get("sources") == sources:
            src = got["data"]
            print(f"half-hourly sources from {cache}")
    if src is None:
        src = read_sources(args.data, workbook, w, year)
        out.mkdir(parents=True, exist_ok=True)
        with gzip.open(cache, "wb") as f:
            pickle.dump({"sources": sources, "data": src}, f)
    builder = {"script": "scripts/build_traces.py", "module": "models/pyomo/traces.py",
               "module_sha256": traces.sha256(Path(traces.__file__))}
    if args.check:
        # The check rebuilds SEM's own year, 2050, whatever --year is: the same reading, checked.
        ref = src if args.year == traces.YEAR else read_sources(args.data, workbook, w, str(traces.YEAR))
        built = traces.build(ref["dd"], ref["vre"], ref["hydro"], ref["cfa"], w, 2.0, "sample")
        bad = check(built, args.check, w)
        if bad:
            print(f"FAIL: the 2-hour build does not reproduce {bad} in {args.check.name}")
            return 1
        print(f"The 2-hour sample build reproduces {args.check.name} for weather year {w}.")
    for step in args.step:
        for method in args.method:
            t0 = time.time()
            built = traces.build(src["dd"], src["vre"], src["hydro"], src["cfa"], w, step, method)
            path = out / traces.file_name(w, step, method, args.year)
            meta = traces.write(path, built, {"weather_year": w, "year": args.year, "step_hours": step, "method": method,
                                              "periods": len(traces.periods(step)), "sources": sources,
                                              "builder": builder})
            print(f"{path}: {meta['records']} sha256 {meta['sha256'][:12]} ({time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
