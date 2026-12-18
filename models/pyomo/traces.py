"""Demand, wind, solar and hydro traces at other time steps (nem2050 change T3, test C06).

SEM runs in 2-hour steps. LoadData2050.gms builds its traces from half-hourly source data:
DdAll.gdx (demand), allvre_<year>.gdx (wind and solar capacity factors) and HydroData.xlsx
(hydro inflows), mapped to periods by HourMapSet!E3:F4394 in ParameterData2050.xlsx, which
gives each 2-hour period h one half-hour, 4h (the last of the four). The same sheet has an
hourly map in columns B:C (half-hour 2h to hour h) and a 4-hourly one in H:I; the sheet notes
that "SEM is a 2 hourly model and so only columns E and F are uploaded".

build() makes the traces at a step of 4, 2, 1 or 0.5 hours, either the way SEM does ("sample": the
last half-hour of each period) or as the mean of the period's half-hours ("mean"). As in
LoadData2050.gms lines 436-446, for every step and method:

    DdProf2050(w,Region,h)        = demand of the period's half-hour(s)
    RezProf2050(w,VREGenTech,..,h) = capacity factor of the period's half-hour(s); then WindOn
                                    times CFAdjust_int(Region,w) (1 where the sheet has 0),
                                    capped at 1
    HydroInflow(w,Region,h)       = inflow of the period's half-hour(s) * 2
    PeakDemandW(w,Region)         = max over h of DdProf2050

The hydro factor: LoadData2050.gms multiplies HydroInflowhhr by ScalData('scal1'), which is 2
and is also dt. The source values are energy per half-hour (MWh), so the factor that turns
them into the average flow in MW is 2 at every step, and we keep it at 2 (our reading). With
it, the annual inflow the model sees stays at the source's total at every step: for 2011,
Tasmania's half-hours sum to 10.28 TWh, against 10.24 TWh in the 2-hourly model. A factor of
dt would halve the annual inflow at hourly steps and quarter it at half-hourly ones.

A test case asks for these with "traces": {"step_hours": 1, "method": "sample"}. dt becomes the
step, the period set h becomes 1 .. 8760/step, and the traces come from a file that
scripts/build_traces.py writes (the source data are 1.4 GB, so the model does not read them
itself). The file is looked for in NEM_TRACES, else build/traces under the repository root.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STEPS = {4.0: 8, 2.0: 4, 1.0: 2, 0.5: 1}  # step in hours: half-hours per period (4-hourly: HourMapSet H:I)
METHODS = ("sample", "mean")
HALF_HOURS = 17520  # 365 days: HourMapSet maps half-hours 1 to 17520 (the sources have 17568)
HYDRO_FACTOR = 2.0  # MWh per half-hour to MW
FORMAT = 1
YEAR, FIRST_YEAR, LAST_YEAR = 2050, 2022, 2055


class TraceError(ValueError):
    pass


def check_spec(spec: dict) -> tuple[float, str]:
    if not isinstance(spec, dict) or set(spec) - {"step_hours", "method", "year"}:
        raise TraceError(f"traces: expected {{'step_hours': ..., 'method': ..., optional 'year'}}, got {spec!r}")
    spec_year(spec)
    step = float(spec.get("step_hours", 2.0))
    method = spec.get("method", "sample")
    if step not in STEPS:
        raise TraceError(f"traces: step_hours must be one of {sorted(STEPS)}, got {step}")
    if method not in METHODS:
        raise TraceError(f"traces: method must be one of {METHODS}, got {method!r}")
    return step, method


def spec_year(spec: dict) -> int:
    """The data year the traces come from: 2050, SEM's own, unless the spec names another (test
    C19's 2035 step). CSIRO's demand and wind and solar files hold 2022 to 2055."""
    y = int(spec.get("year", YEAR))
    if not FIRST_YEAR <= y <= LAST_YEAR:
        raise TraceError(f"traces: year must be {FIRST_YEAR} to {LAST_YEAR}, got {y}")
    return y


def periods(step: float) -> list[int]:
    """The period set h at this step: 1 .. 8760/step."""
    n = 8760.0 / float(step)
    if n != int(n):
        raise TraceError(f"a step of {step} hours does not divide the year")
    return list(range(1, int(n) + 1))


def groups(step: float, method: str) -> dict[int, list[int]]:
    """The half-hours each period takes its value from. "sample" follows HourMapSet: the last
    half-hour of the period (2-hourly: 4h, hourly: 2h, half-hourly: h)."""
    n = STEPS[float(step)]
    if method == "sample":
        return {h: [n * h] for h in periods(step)}
    return {h: list(range(n * (h - 1) + 1, n * h + 1)) for h in periods(step)}


def build(dd: dict, vre: dict, hydro: dict, cfa: dict, weather_year: str, step: float, method: str) -> dict:
    """Traces for one weather year, keyed as DataUpLoad2050.gdx is.

    dd: {(Region, hhr): MW} for 2050; vre: {(VREGenTech, Region, hhr): capacity factor} for 2050;
    hydro: {(Region, hhr): MWh in the half-hour}; cfa: {Region: CFAdjust_int(Region, weather_year)}.
    hhr are ints. A missing value is 0, as in GAMS."""
    w = str(weather_year)
    gr = groups(step, method)

    def agg(src: dict, key_head: tuple) -> dict:
        heads = sorted({k[:-1] for k in src})
        out = {}
        for head in heads:
            for h, hh in gr.items():
                v = sum(src.get(head + (i,), 0.0) for i in hh)
                if len(hh) > 1:
                    v = v / len(hh)
                out[head + (h,)] = v
        return out

    demand = agg(dd, ())
    prof = agg(vre, ())
    inflow = agg(hydro, ())
    out = {"DdProf2050": {}, "RezProf2050": {}, "HydroInflow": {}, "PeakDemandW": {}}
    for (r, h), v in demand.items():
        if v != 0.0:
            out["DdProf2050"][(w, r, str(h))] = v
    for r in sorted({k[0] for k in demand}):
        out["PeakDemandW"][(w, r)] = max(v for (rr, h), v in demand.items() if rr == r)
    for (t, r, h), v in prof.items():
        if t == "WindOn":
            f = cfa.get(r, 0.0) or 1.0
            v = min(1.0, f * v)
        if v != 0.0:
            out["RezProf2050"][(w, t, r, str(h))] = v
    for (r, h), v in inflow.items():
        if v != 0.0:
            out["HydroInflow"][(w, r, str(h))] = v * HYDRO_FACTOR
    return out


def tag(step: float) -> str:
    return {4.0: "4h", 2.0: "2h", 1.0: "1h", 0.5: "30min"}[float(step)]


def file_name(weather_year: str, step: float, method: str, year: int = YEAR) -> str:
    """The 2050 files keep their names; another year's carry it (traces-2011-2h-sample-y2035)."""
    return f"traces-{weather_year}-{tag(step)}-{method}" + (f"-y{year}" if int(year) != YEAR else "") + ".csv.gz"


def default_dir() -> Path:
    return Path(os.environ.get("NEM_TRACES") or ROOT / "build" / "traces")


def write(path: Path, traces: dict, meta: dict) -> dict:
    """Write traces as CSV (gzip, fixed mtime so the bytes depend only on the values) and a
    manifest beside it. Values are written with repr(), which reads back to the same double."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gz:
        lines = ["param,VREGenTech,Region,h,value\n"]
        for name in ("DdProf2050", "RezProf2050", "HydroInflow", "PeakDemandW"):
            for key, v in traces[name].items():
                if name == "RezProf2050":
                    _, t, r, h = key
                elif name == "PeakDemandW":
                    t, (_, r), h = "", key, ""
                else:
                    t, (_, r, h) = "", key
                lines.append(f"{name},{t},{r},{h},{v!r}\n")
        gz.write("".join(lines).encode())
    meta = {**meta, "format": FORMAT, "file": path.name, "sha256": sha256(path),
            "records": {k: len(v) for k, v in traces.items()}}
    path.with_suffix("").with_suffix(".json").write_text(json.dumps(meta, indent=1) + "\n")
    return meta


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path: Path, weather_year: str) -> dict:
    w = str(weather_year)
    out = {"DdProf2050": {}, "RezProf2050": {}, "HydroInflow": {}, "PeakDemandW": {}}
    with gzip.open(path, "rt", newline="") as f:
        rd = csv.reader(f)
        next(rd)
        for name, t, r, h, v in rd:
            if name == "RezProf2050":
                out[name][(w, t, r, h)] = float(v)
            elif name == "PeakDemandW":
                out[name][(w, r)] = float(v)
            else:
                out[name][(w, r, h)] = float(v)
    return out


def load(spec: dict, weather_year: str, directory: Path | str | None = None) -> dict:
    """{"data": the four weather-indexed parameters, "periods": h, "meta": what the run record
    keeps}. Refuses a file whose manifest or checksum doesn't match."""
    step, method = check_spec(spec)
    year = spec_year(spec)
    d = Path(directory) if directory else default_dir()
    path = d / file_name(str(weather_year), step, method, year)
    man = path.with_suffix("").with_suffix(".json")
    if not path.exists() or not man.exists():
        raise TraceError(f"{path} not found: build it with scripts/build_traces.py --weather-year {weather_year} "
                         f"--step {step:g} --method {method}" + (f" --year {year}" if year != YEAR else "")
                         + " (set NEM_TRACES to use another folder)")
    meta = json.loads(man.read_text())
    if meta.get("format") != FORMAT or float(meta.get("step_hours")) != step or meta.get("method") != method \
            or str(meta.get("weather_year")) != str(weather_year) or int(meta.get("year", YEAR)) != year:
        raise TraceError(f"{man}: manifest does not describe {weather_year}, {step:g} h, {method}, year {year}")
    got = sha256(path)
    if got != meta.get("sha256"):
        raise TraceError(f"{path}: checksum {got[:12]} does not match its manifest ({str(meta.get('sha256'))[:12]})")
    return {"data": read(path, weather_year), "periods": periods(step),
            "meta": {k: meta[k] for k in ("file", "sha256", "weather_year", "year", "step_hours", "method", "records",
                                           "sources", "builder") if k in meta}}
