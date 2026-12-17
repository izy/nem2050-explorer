"""Demand from AEMO's 2026 ISP sub-regional traces, for test C14 (nem2050 change T5).

SEM's demand, DdProf2050 in DataUpLoad2050.gdx, is AEMO's operational demand (sent out) for the
Step Change scenario, from the traces AEMO released with the Draft 2026 ISP (CSIRO's user guide
for the July 2026 model: "Demand and renewable generation profiles updated to be consistent with
data released as part of the Draft 2026 Integrated System Plan"). LoadData2050.gms takes the year
2050 of DdAll.gdx, which is AEMO's financial year 2049-50 (1 July 2049 to 30 June 2050), and gives
each 2-hour period h the last of its four half-hours (HourMapSet!E3:F4394 in
ParameterData2050.xlsx: period h is half-hour 4h).

This module builds the same thing from the final 2026 ISP traces (June 2026) for any of AEMO's
three scenarios: the "OPSO_MODELLING" file (operational demand, sent out, as modelled) at the
asked probability of exceedance (POE 50 unless set), reference year = weather year, financial
year 2049-50, half-hour 4h for period h, in MW. PeakDemandW is the highest of the 4,380 periods,
as LoadData2050.gms sets it.

Checked against CSIRO's own data (scripts/build_demand.py --check): built this way from the
final Step Change traces, the NEM's 2050 demand in weather year 2011 is 252.0 TWh against
CSIRO's 252.2 TWh, and the two NEM-wide 2-hourly series correlate at 0.996. The sub-regions
differ more (AEMO moved demand between sub-regions between the draft and the final ISP), so a
final-trace Step Change run is the like-for-like point to compare the other scenarios with.

AEMO's scenario names changed for the 2026 ISP: Progressive Change became Slower Growth, and
Green Energy (Exports) became Accelerated Transition.

A test case asks for this with "demand": {"source": "aemo-isp2026", "scenario": "slower_growth"}
(optionally "poe": 10, 50 or 90). The model reads a file scripts/build_demand.py writes, looked for
in NEM_DEMAND, else build/demand under the repository root; its SHA-256 is checked against the
manifest beside it.

Source: Australian Energy Market Operator (AEMO), 2026 Integrated System Plan, ISP Demand Trace
Data - Sub-Regional. (c) AEMO, used under AEMO's copyright permission with AEMO as the author.
"""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIST = ROOT / "data" / "aemo" / "isp2026-traces.csv"
SOURCE = "aemo-isp2026"
SCENARIOS = {"step_change": "Step Change", "slower_growth": "Slower Growth",
             "accelerated_transition": "Accelerated Transition"}
FORMER_NAMES = {"slower_growth": "Progressive Change", "accelerated_transition": "Green Energy"}
POES = (10, 50, 90)
# SEM's 15 regions are AEMO's 2026 ISP sub-regions; the first part of AEMO's file names is the state.
STATE = {"NQ": "QLD", "CQ": "QLD", "SQ": "QLD", "GG": "QLD", "NNSW": "NSW", "CNSW": "NSW", "SNSW": "NSW",
         "SNW": "NSW", "NSA": "SA", "CSA": "SA", "SESA": "SA", "WNV": "VIC", "MEL": "VIC", "SEV": "VIC",
         "TAS": "TAS"}
REGIONS = tuple(STATE)  # SEM's order (Region_list)
YEAR = 2050  # SEM's model year: AEMO's financial year 2049-50
HALF_HOURS = 17520  # HourMapSet maps half-hours 1 to 17520
PERIODS = 4380
FORMAT = 1


class DemandError(ValueError):
    pass


def check_spec(spec: dict) -> dict:
    """The spec with its defaults, or DemandError."""
    if not isinstance(spec, dict):
        raise DemandError("demand: expected {\"source\": \"aemo-isp2026\", \"scenario\": ...}")
    extra = set(spec) - {"source", "scenario", "poe"}
    if extra:
        raise DemandError(f"demand: unknown keys {sorted(extra)}")
    if spec.get("source") != SOURCE:
        raise DemandError(f"demand: source must be {SOURCE!r}")
    if spec.get("scenario") not in SCENARIOS:
        raise DemandError(f"demand: scenario must be one of {sorted(SCENARIOS)}")
    poe = int(spec.get("poe", 50))
    if poe not in POES:
        raise DemandError(f"demand: poe must be one of {POES}")
    return {"source": SOURCE, "scenario": spec["scenario"], "poe": poe}


def file_name(spec: dict, weather_year) -> str:
    s = check_spec(spec)
    return f"demand-{SOURCE}-{s['scenario'].replace('_', '-')}-poe{s['poe']}-{weather_year}.csv.gz"


def default_dir() -> Path:
    return Path(os.environ.get("NEM_DEMAND") or ROOT / "build" / "demand")


def listed_zips(path: Path = LIST) -> dict[str, dict]:
    """AEMO's zips as the repository lists them: {file name: {size, sha256}}."""
    with open(path, newline="") as f:
        return {r["file"]: {"size": int(r["size"]), "sha256": r["sha256"]} for r in csv.DictReader(f)}


def zip_name(region: str, scenario: str) -> str:
    return f"ISP Demand Traces {region} {SCENARIOS[scenario]}.zip"


def find_zip(folder: Path, name: str) -> Path:
    """A zip by its listed name, or as a GitHub release names it (spaces become dots)."""
    for cand in (name, name.replace(" ", ".")):
        p = Path(folder) / cand
        if p.exists():
            return p
    raise DemandError(f"{name} is not in {folder}")


def member(z: zipfile.ZipFile, region: str, weather_year, poe: int) -> str:
    """The one OPSO_MODELLING file for this sub-region, reference year and POE."""
    pat = re.compile(rf"^{STATE[region]}_{region}_RefYear_{weather_year}_[A-Z_]+_POE{poe}_OPSO_MODELLING\.csv$")
    hits = [n for n in z.namelist() if pat.match(n.rsplit("/", 1)[-1])]
    if len(hits) != 1:
        raise DemandError(f"{z.filename}: expected one OPSO_MODELLING file for {region} {weather_year} POE{poe}, "
                          f"found {len(hits)}")
    return hits[0]


def half_hours(text: str, year: int = YEAR) -> list[float]:
    """The financial year's half-hours (1 July year-1 to 30 June year), in order, from an AEMO trace
    CSV (Year, Month, Day and 48 half-hour columns). Only the first 17,520 are kept, as HourMapSet
    maps no more (a financial year with 29 February loses its last day)."""
    rd = csv.reader(io.StringIO(text))
    head = next(rd)
    if [h.strip('"') for h in head[:3]] != ["Year", "Month", "Day"] or len(head) != 51:
        raise DemandError(f"unexpected header {head[:4]}... ({len(head)} columns)")
    start, end = dt.date(year - 1, 7, 1), dt.date(year, 7, 1)
    days = {}
    for row in rd:
        d = dt.date(int(row[0]), int(row[1]), int(row[2]))
        if start <= d < end:
            if d in days:
                raise DemandError(f"{d} appears twice")
            try:
                days[d] = [float(x) for x in row[3:]]
            except ValueError as e:
                raise DemandError(f"{d}: {e}") from None
    want = (end - start).days
    if len(days) != want:
        raise DemandError(f"financial year {year - 1}-{year % 100:02d}: {len(days)} days, expected {want}")
    out = [v for d in sorted(days) for v in days[d]]
    return out[:HALF_HOURS]


def periods_from(hh: list[float]) -> list[float]:
    """2-hour periods as SEM samples them: period h is half-hour 4h."""
    if len(hh) != HALF_HOURS:
        raise DemandError(f"{len(hh)} half-hours, expected {HALF_HOURS}")
    return [hh[4 * h - 1] for h in range(1, PERIODS + 1)]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build(folder: Path, spec: dict, weather_year, verify_zips: bool = True, listed: dict | None = None) -> tuple[dict, dict]:
    """DdProf2050 and PeakDemandW for one weather year from AEMO's zips in folder.

    Each zip must have the size the repository's list gives, and (verify_zips) its SHA-256."""
    s = check_spec(spec)
    w = str(weather_year)
    listed = listed if listed is not None else listed_zips()
    dd, peak, sources = {}, {}, []
    for r in REGIONS:
        name = zip_name(r, s["scenario"])
        if name not in listed:
            raise DemandError(f"{name} is not in {LIST.name}")
        p = find_zip(folder, name)
        size = p.stat().st_size
        if size != listed[name]["size"]:
            raise DemandError(f"{p.name}: {size} bytes, the list says {listed[name]['size']}")
        if verify_zips and sha256_file(p) != listed[name]["sha256"]:
            raise DemandError(f"{p.name}: SHA-256 differs from the list")
        with zipfile.ZipFile(p) as z:
            m = member(z, r, w, s["poe"])
            raw = z.read(m)
        vals = periods_from(half_hours(raw.decode("utf-8-sig")))
        for h, v in enumerate(vals, start=1):
            dd[(w, r, str(h))] = v
        peak[(w, r)] = max(vals)
        sources.append({"region": r, "zip": name, "zip_sha256": listed[name]["sha256"], "zip_checked": verify_zips,
                        "member": m.rsplit("/", 1)[-1], "member_sha256": hashlib.sha256(raw).hexdigest()})
    meta = {**s, "scenario_name": SCENARIOS[s["scenario"]], "former_name": FORMER_NAMES.get(s["scenario"]),
            "weather_year": w, "trace": "OPSO_MODELLING", "financial_year": f"{YEAR - 1}-{YEAR % 100:02d}",
            "sampling": "period h is half-hour 4h, as SEM's HourMapSet", "sources": sources,
            "nem_twh": round(sum(dd.values()) * 2 / 1e6, 4),
            "region_twh": {r: round(sum(dd[(w, r, str(h))] for h in range(1, PERIODS + 1)) * 2 / 1e6, 4) for r in REGIONS},
            "peak_mw": {r: round(peak[(w, r)], 1) for r in REGIONS}}
    return {"DdProf2050": dd, "PeakDemandW": peak}, meta


def write(path: Path, data: dict, meta: dict) -> dict:
    """Write the demand as CSV (gzip, fixed mtime so the bytes depend only on the values) and a
    manifest beside it. Values are written with repr(), which reads back to the same double."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["param,Region,h,value\n"]
    for (_, r, h), v in data["DdProf2050"].items():
        lines.append(f"DdProf2050,{r},{h},{v!r}\n")
    for (_, r), v in data["PeakDemandW"].items():
        lines.append(f"PeakDemandW,{r},,{v!r}\n")
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gz:
        gz.write("".join(lines).encode())
    meta = {**meta, "format": FORMAT, "file": path.name, "sha256": sha256_file(path),
            "records": {k: len(v) for k, v in data.items()}}
    path.with_suffix("").with_suffix(".json").write_text(json.dumps(meta, indent=1) + "\n")
    return meta


def read(path: Path, weather_year) -> dict:
    w = str(weather_year)
    out = {"DdProf2050": {}, "PeakDemandW": {}}
    with gzip.open(path, "rt", newline="") as f:
        rd = csv.reader(f)
        if next(rd) != ["param", "Region", "h", "value"]:
            raise DemandError(f"{path.name}: unexpected header")
        for name, r, h, v in rd:
            if name == "DdProf2050":
                out[name][(w, r, h)] = float(v)
            elif name == "PeakDemandW":
                out[name][(w, r)] = float(v)
            else:
                raise DemandError(f"{path.name}: unexpected parameter {name}")
    return out


def load(spec: dict, weather_year, directory: Path | str | None = None) -> dict:
    """{"data": {DdProf2050, PeakDemandW} for the weather year, "meta": the manifest}. The file must
    match its manifest's SHA-256 and hold every region and period."""
    folder = Path(directory) if directory else default_dir()
    path = folder / file_name(spec, weather_year)
    man = path.with_suffix("").with_suffix(".json")
    if not path.exists() or not man.exists():
        raise DemandError(f"{path.name} is not built in {folder}: run scripts/build_demand.py")
    meta = json.loads(man.read_text())
    got = sha256_file(path)
    if got != meta.get("sha256"):
        raise DemandError(f"{path.name}: SHA-256 {got} differs from its manifest's {meta.get('sha256')}")
    s = check_spec(spec)
    if (meta.get("scenario"), meta.get("poe"), str(meta.get("weather_year"))) != (s["scenario"], s["poe"], str(weather_year)):
        raise DemandError(f"{path.name}: manifest is for {meta.get('scenario')} POE{meta.get('poe')} {meta.get('weather_year')}")
    data = read(path, weather_year)
    if len(data["DdProf2050"]) != len(REGIONS) * PERIODS or len(data["PeakDemandW"]) != len(REGIONS):
        raise DemandError(f"{path.name}: {len(data['DdProf2050'])} demand values and {len(data['PeakDemandW'])} peaks")
    return {"data": data, "meta": {k: v for k, v in meta.items() if k != "sources"} | {"sources": len(meta.get("sources", []))}}


def label(meta: dict) -> str:
    """One line for records and reports."""
    former = f" (formerly {meta['former_name']})" if meta.get("former_name") else ""
    return (f"AEMO 2026 ISP {meta.get('scenario_name')}{former} demand, POE{meta.get('poe')}, "
            f"{meta.get('financial_year')}, weather year {meta.get('weather_year')}: {meta.get('nem_twh')} TWh")
