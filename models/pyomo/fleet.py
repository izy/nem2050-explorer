"""Today's power stations, and which are still open in a given year (test C19's pathway steps).

CSIRO's 2050 model builds every coal, gas, wind, solar and battery plant new; its data hold no
existing fleet. The pathway's 2035 step needs one: each existing, committed and anticipated unit in
AEMO's 2025 Inputs and Assumptions Workbook (2025-26 IASR, sheet "Existing Gen Data Summary"), in
its sub-region (AEMO's sub-regions are SEM's 15 regions), with AEMO's expected closure year (the
same sheet, from AEMO's Generation Information, July 2025).

open_in(units, year) keeps the units open for the whole of SEM's year (the financial year ending
30 June of that year): a unit counts only if its expected closure year (a calendar year) is after
the year itself, since a unit closing during calendar 2035 may close before July.

Mapped to SEM's technologies (map_tech):
  - black coal (sub- and super-critical) -> USCBlack
  - brown coal -> "BrownCoal", kept apart: SEM has no brown coal plant; the pathway case decides how
    it enters the model and says so
  - CCGT (whole plants and their gas and steam turbine units) -> CCGTgas; OCGT, gas or liquid fuel
    -> OCGTgas; reciprocating engines, gas or liquid fuel -> RecipGas
  - wind -> WindOn; large-scale solar -> SolLargePV
  - batteries -> BattStor02 (1- and 2-hour), BattStor04, BattStor08, by their stated duration, in MWh
  - hydro and pumped hydro: left out, because CSIRO's data already hold the hydro schemes and the
    committed pumped hydro (HydroCap, PHESProjCap); biomass (one 32 MW unit): left out
AEMO's "additional policy-supported projects" are left out: they are not committed.

The workbook is AEMO's, used under AEMO's copyright permission with AEMO as the author; it is not
stored in this repository (data/aemo/iasr2025-workbook.csv lists it with its SHA-256).
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIST = ROOT / "data" / "aemo" / "iasr2025-workbook.csv"
SHEET = "Existing Gen Data Summary"
HEADER_ROW, FIRST_ROW = 10, 13
STATUSES = ("Existing", "Committed", "Anticipated")
REGIONS = ("NQ", "CQ", "SQ", "GG", "NNSW", "CNSW", "SNSW", "SNW", "NSA", "CSA", "SESA", "WNV", "MEL", "SEV", "TAS")
COLUMNS = {"id": "IASR ID", "station": "Power Station", "tech": "Technology Type", "fuel": "Fuel Type",
           "subregion": "Sub-region", "status": "Status", "mw": "Maximum capacity (MW)",
           "mwh": "Storage capacity (MWh)", "fom": "FOM ($/kW/annum)", "vom": "VOM \n($/MWh sent-out)",
           "heat_rate": "Heat rate\n(GJ/MWh HHV s.o.)", "fuel_cost": "Fuel cost ($/GJ)",
           "emissions": "Scope 1 Emissions (kg/MWh)", "closure": "Expected Closure Year (Calendar year)"}
LEFT_OUT = {"Hydro", "Pumped Hydro (10hrs storage)", "Pumped Hydro (24hrs storage)", "Pumped Hydro (1wk storage)",
            "Pumped Hydro (48hrs storage)", "Biomass"}
BATTERY = {"Battery storage (1hr storage)": "BattStor02", "Battery storage (2hrs storage)": "BattStor02",
           "Battery storage (4hrs storage)": "BattStor04", "Battery storage (8hrs storage)": "BattStor08"}


class FleetError(ValueError):
    pass


def map_tech(tech: str, fuel: str) -> str | None:
    """SEM's technology for one of AEMO's units; None where it is left out (see above)."""
    if tech in LEFT_OUT:
        return None
    if tech in BATTERY:
        return BATTERY[tech]
    if tech.startswith("Steam"):
        if fuel == "Black Coal":
            return "USCBlack"
        if fuel == "Brown Coal":
            return "BrownCoal"
    if tech.startswith("CCGT"):
        return "CCGTgas"
    if tech.startswith("OCGT"):
        return "OCGTgas"
    if tech == "Reciprocating engine":
        return "RecipGas"
    if tech == "Wind":
        return "WindOn"
    if tech == "Large scale Solar PV":
        return "SolLargePV"
    raise FleetError(f"no mapping for {tech!r} ({fuel})")


def check_file(path: Path | str, listed: Path = LIST) -> dict:
    """The workbook must have the size and SHA-256 the repository's list gives."""
    with open(listed, newline="") as f:
        row = next(csv.DictReader(f))
    p = Path(path)
    size = p.stat().st_size
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    if size != int(row["size"]) or h != row["sha256"]:
        raise FleetError(f"{p.name}: {size} bytes, SHA-256 {h[:12]}; the list says {row['size']} and {row['sha256'][:12]}")
    return {"file": row["file"], "size": size, "sha256": h, "published": row["published"]}


def read(path: Path | str) -> list[dict]:
    """Every unit on the sheet, with the columns above (numbers as floats where AEMO gives one)."""
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[SHEET]
    head = list(next(ws.iter_rows(min_row=HEADER_ROW, max_row=HEADER_ROW, values_only=True)))
    idx = {}
    for k, name in COLUMNS.items():
        if name not in head:
            raise FleetError(f"{SHEET}: no column {name!r}")
        idx[k] = head.index(name)
    units = []
    for r in ws.iter_rows(min_row=FIRST_ROW, values_only=True):
        if not r[idx["id"]]:
            continue
        u = {k: r[i] for k, i in idx.items()}
        for k in ("mw", "mwh", "fom", "vom", "heat_rate", "fuel_cost", "emissions", "closure"):
            v = u[k]
            u[k] = float(v) if isinstance(v, (int, float)) else None
        units.append(u)
    return units


def open_in(units: list[dict], year: int, statuses=STATUSES) -> list[dict]:
    """Units of the given statuses open for the whole of SEM's year (closure year after it)."""
    out = []
    for u in units:
        if u["status"] not in statuses:
            continue
        if u["closure"] is None:
            raise FleetError(f"{u['id']}: no expected closure year")
        if u["closure"] > year:
            out.append(u)
    return out


def capacity(units: list[dict]) -> dict:
    """{"gen": {(SEM tech, region): MW}, "storage": {(SEM tech, region): MWh}, "left_out": {tech: MW}}."""
    gen, sto, left = {}, {}, {}
    for u in units:
        t = map_tech(u["tech"], u["fuel"])
        r = u["subregion"]
        if r not in REGIONS:
            raise FleetError(f"{u['id']}: sub-region {r!r} is not one of SEM's")
        if t is None:
            left[u["tech"]] = left.get(u["tech"], 0.0) + (u["mw"] or 0.0)
        elif t.startswith("BattStor"):
            mwh = u["mwh"] if u["mwh"] else (u["mw"] or 0.0) * {"BattStor02": 2, "BattStor04": 4, "BattStor08": 8}[t]
            sto[(t, r)] = sto.get((t, r), 0.0) + mwh
        else:
            gen[(t, r)] = gen.get((t, r), 0.0) + (u["mw"] or 0.0)
    return {"gen": gen, "storage": sto, "left_out": left}
