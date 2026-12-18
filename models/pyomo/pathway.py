"""The pathway's 2035 step: CSIRO's model for a year other than 2050 (test C19, nem2050 change T7).

CSIRO's model is a 2050 snapshot: everything is built new at 2050 prices. The pathway asks what 2050
costs when the grid has to grow out of a 2035 grid first. Its first step solves 2035, and a case asks
for it with the key {"pathway": {"year": 2035}}. That key changes four things, all from one built file
(scripts/build_pathway.py):

  1. Costs: CSIRO's own figures for 2035 (capital, storage and transmission costs, fuel prices and
     the inverter-based remediation cost: year_costs.costs, which rebuilds CSIRO's 2050 exactly).
  2. Today's power stations still open in 2035 (fleet.open_in, from AEMO's 2025 IASR workbook) as
     existing capacity, which CSIRO's model charges no build or fixed cost for, as it does for the
     hydro schemes, the pumped hydro and the transmission lines already there.
  3. Brown coal, which CSIRO's 2050 data do not have, goes in the coal-with-carbon-capture slot:
     no Renewable 70% run may build that technology, so the slot holds only the brown coal plants. It
     takes their heat rate and running cost (capacity-weighted from AEMO's workbook), AEMO's coal
     price for them (Step Change, the year), their emissions intensity (AEMO's sheet, from the Clean
     Energy Regulator), no capture and no carbon storage cost, and the yearly output cap CSIRO gives
     black coal.
  4. Customer batteries (CSIRO's 2050 figures for virtual power plants) are scaled to 2035 by AEMO's
     forecast growth, sub-region by sub-region (Step Change, the scenario CSIRO's demand follows).
  5. Renewable zone limits are AEMO's total resource limits, so wind and solar already standing use
     part of them: new building is limited to what is left.

The case's other keys do the rest: "traces" {"year": 2035} gives CSIRO's 2035 demand and wind and
solar traces (traces.py), and "model" {"fossil_share": ...} the renewable share (extensions.py).

Not changed (CSIRO's 2050 figures kept, as stated on the card): hydro schemes and committed pumped
hydro, existing and committed transmission, reserve requirements, plant lives and technology
settings other than costs. Today's black coal and gas plants run with CSIRO's figures for plants of
their kind, since SEM has one set of figures per technology.

The built file is small and kept in data/pathway (read from NEM_PATHWAY instead if set); its
SHA-256 is checked against its manifest when it loads, and scripts/build_pathway.py rebuilds the same
data. Sources: CSIRO's ParameterData2050.xlsx (SEM v5,
CC BY 4.0) and AEMO's 2025 IASR workbook (used under AEMO's copyright permission, AEMO as the author;
not stored in this repository: data/aemo/iasr2025-workbook.csv lists it with its SHA-256).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
YEARS = (2035,)
SLOT = "USCBlackCCS"
SCENARIO = "Step Change"
REGIONS = ("NQ", "CQ", "SQ", "GG", "NNSW", "CNSW", "SNSW", "SNW", "NSA", "CSA", "SESA", "WNV", "MEL", "SEV", "TAS")
VRE_LIMITED = ("WindOn", "SolLargePV")
GJ_PER_MWH = 3.6
VPP_SHEET, VPP_HEADER = "Aggregated energy storages", 13
ROOFTOP_SHEET, ROOFTOP_TITLE = "Rooftop PV", "Rooftop PV (Energy, GWh)"
COAL_SHEET, EMISSIONS_SHEET = "Coal and Biomass price", "Emissions intensity"


class PathwayError(ValueError):
    pass


def check_spec(spec: dict) -> dict:
    if not isinstance(spec, dict) or set(spec) != {"year"}:
        raise PathwayError(f"pathway takes {{\"year\": one of {list(YEARS)}}}, got {spec!r}")
    y = spec["year"]
    if isinstance(y, bool) or y not in YEARS:
        raise PathwayError(f"pathway year must be one of {list(YEARS)}, got {y!r}")
    return {"year": int(y)}


def file_name(spec: dict) -> str:
    return f"pathway-{check_spec(spec)['year']}.json.gz"


def default_dir() -> Path:
    return Path(os.environ.get("NEM_PATHWAY") or ROOT / "data" / "pathway")


def fy(year: int) -> str:
    """AEMO's label for SEM's year (the financial year ending June of that year)."""
    return f"{year - 1}-{str(year)[2:]}"


def _fy_rows(ws, header_row: int) -> tuple[list, list]:
    head = list(next(ws.iter_rows(min_row=header_row, max_row=header_row, values_only=True)))
    rows = []
    for r in ws.iter_rows(min_row=header_row + 1, values_only=True):
        r = list(r) + [None] * (len(head) - len(r))
        if not r[head.index("Subregion")]:
            break
        rows.append(r)
    return head, rows


def _table(ws, head: list, rows: list, year: int, scenario: str) -> dict:
    col = fy(year)
    if col not in head:
        raise PathwayError(f"{ws.title}: no column {col}")
    j, isub, iscen = head.index(col), head.index("Subregion"), head.index("Scenario")
    out = {r[isub]: float(r[j] or 0.0) for r in rows if r[iscen] == scenario and r[isub] in REGIONS}
    missing = sorted(set(REGIONS) - set(out))
    if missing:
        raise PathwayError(f"{ws.title}: {scenario} {col} lacks {missing}")
    return out


def vpp_mw(wb, year: int, scenario: str = SCENARIO) -> dict:
    ws = wb[VPP_SHEET]
    head, rows = _fy_rows(ws, VPP_HEADER)
    return _table(ws, head, rows, year, scenario)


def rooftop_gwh(wb, year: int, scenario: str = SCENARIO) -> dict:
    ws = wb[ROOFTOP_SHEET]
    title = next((i for i, r in enumerate(ws.iter_rows(min_row=1, max_col=3, values_only=True), start=1)
                  if ROOFTOP_TITLE in [v for v in r if isinstance(v, str)]), None)
    if title is None:
        raise PathwayError(f"{ROOFTOP_SHEET}: no table {ROOFTOP_TITLE!r}")
    header = next(i for i, r in enumerate(ws.iter_rows(min_row=title, max_col=3, values_only=True), start=title)
                  if "Subregion" in r)
    head, rows = _fy_rows(ws, header)
    return _table(ws, head, rows, year, scenario)


def coal_price(wb, station: str, year: int, scenario: str = SCENARIO) -> float:
    """AEMO's coal price for a station ($/GJ), sheet "Coal and Biomass price"."""
    ws = wb[COAL_SHEET]
    head = None
    for r in ws.iter_rows(min_row=1, values_only=True):
        r = list(r)
        if head is None:
            if "Generator" in r and "Scenario" in r:
                head = r
            continue
        g, sc = r[head.index("Generator")], r[head.index("Scenario")]
        if g == station and sc == scenario:
            v = r[head.index(fy(year))]
            if not isinstance(v, (int, float)):
                break
            return float(v)
    raise PathwayError(f"{COAL_SHEET}: no {scenario} {fy(year)} price for {station}")


def emissions_intensity(wb) -> dict:
    """AEMO's scope 1 emissions intensity of each existing unit (kg CO2e/MWh as generated; Clean
    Energy Regulator, 2023-24), sheet "Emissions intensity", by IASR ID."""
    ws = wb[EMISSIONS_SHEET]
    out = {}
    for r in ws.iter_rows(min_row=9, max_col=5, values_only=True):
        if r[1] and isinstance(r[4], (int, float)):
            out[str(r[1])] = float(r[4])
    return out


def brown_coal_slot(units: list[dict], wb, year: int) -> dict | None:
    """The slot's figures from the brown coal units open in the year (capacity-weighted): heat rate
    and running cost from the units' rows, fuel price from AEMO's coal prices (Step Change, the
    year), emissions from AEMO's emissions intensity sheet."""
    import fleet
    bc = [u for u in units if fleet.map_tech(u["tech"], u["fuel"]) == "BrownCoal"]
    if not bc:
        return None
    ei = emissions_intensity(wb)
    bc = [dict(u, fuel_cost=coal_price(wb, u["station"], year), emissions=ei.get(str(u["id"]))) for u in bc]
    mw = sum(u["mw"] for u in bc)
    for k in ("heat_rate", "fuel_cost", "vom", "emissions"):
        bad = [u["id"] for u in bc if u[k] is None]
        if bad:
            raise PathwayError(f"brown coal units without {k}: {bad}")
    w = lambda k: sum(u[k] * u["mw"] for u in bc) / mw
    hr, kg = w("heat_rate"), w("emissions")
    return {"stations": sorted({u["station"] for u in bc}), "units": len(bc), "mw": mw,
            "heat_rate_gj_per_mwh": hr, "fuel_cost_per_gj": w("fuel_cost"), "vom_per_mwh": w("vom"),
            "emissions_kg_per_mwh": kg,
            # SEM's own units: FuelEfficiency = GJperMWh / heat rate; FuelEmissionFactor in t per GJ.
            "FuelEfficiency": GJ_PER_MWH / hr, "FuelEmissionFactor": kg / 1000.0 / hr}


def _key(k) -> str:
    return "|".join(k) if isinstance(k, tuple) else str(k)


def _unkey(s: str):
    parts = s.split("|")
    return tuple(parts) if len(parts) > 1 else parts[0]


def build(sem_xlsx: Path, workbook: Path, gdx: Path, year: int, check_workbook: bool = True) -> tuple[dict, dict]:
    """(data, meta) for the year's step. gdx is CSIRO's DataUpLoad2050.gdx: its keys say which rows
    of each cost sheet SEM keeps."""
    import inputs
    import openpyxl
    import fleet
    import year_costs
    check_spec({"year": year})
    wb_meta = fleet.check_file(workbook) if check_workbook else {"file": Path(workbook).name}
    techs = {n: list(inputs.read_symbol(Path(gdx), n)) for n in year_costs.NAMES}
    costs = year_costs.costs(sem_xlsx, year, techs)
    units = fleet.open_in(fleet.read(workbook), year)
    cap = fleet.capacity(units)
    wb = openpyxl.load_workbook(workbook, read_only=True, data_only=True)
    slot = brown_coal_slot(units, wb, year)
    gen = {}
    for (t, r), mw in sorted(cap["gen"].items()):
        t = SLOT if t == "BrownCoal" else t
        gen[(t, r)] = gen.get((t, r), 0.0) + mw
    vpp_y, vpp_2050 = vpp_mw(wb, year), vpp_mw(wb, 2050)
    scale = {r: (vpp_y[r] / vpp_2050[r] if vpp_2050[r] else 0.0) for r in REGIONS}
    roof = rooftop_gwh(wb, year)
    data = {
        "year": year,
        "costs": {n: {_key(k): v for k, v in vals.items()} for n, vals in costs.items()},
        "existing_gen_mw": {_key(k): v for k, v in gen.items()},
        "existing_storage_mwh": {_key(k): v for k, v in sorted(cap["storage"].items())},
        "brown_coal_slot": slot,
        "customer_battery_scale": scale,
    }
    by_tech = {}
    for (t, r), v in cap["gen"].items():
        by_tech[t] = by_tech.get(t, 0.0) + v
    sto_tech = {}
    for (t, r), v in cap["storage"].items():
        sto_tech[t] = sto_tech.get(t, 0.0) + v
    meta = {
        "year": year, "financial_year": fy(year),
        "fleet_mw": {k: round(v, 1) for k, v in sorted(by_tech.items())},
        "fleet_storage_mwh": {k: round(v, 1) for k, v in sorted(sto_tech.items())},
        "left_out_mw": {k: round(v, 1) for k, v in sorted(cap["left_out"].items())},
        "brown_coal_slot": slot,
        "vpp_mw": {"year": round(sum(vpp_y.values()), 1), "2050": round(sum(vpp_2050.values()), 1)},
        "rooftop_twh": round(sum(roof.values()) / 1000.0, 3), "rooftop_scenario": SCENARIO,
        "sources": [{"file": Path(sem_xlsx).name, "sha256": _sha(Path(sem_xlsx))},
                    {"file": wb_meta["file"], "sha256": wb_meta.get("sha256") or _sha(Path(workbook))}],
    }
    return data, meta


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write(path: Path, data: dict, meta: dict) -> dict:
    """The data, gzipped with a fixed time stamp (the same bytes on every build with the same zlib), and its manifest."""
    raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        with gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as g:
            g.write(raw)
    meta = dict(meta, file=path.name, sha256=_sha(path))
    path.with_suffix("").with_suffix(".json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")
    return meta


def load(spec: dict, directory: Path | str | None = None) -> dict:
    """{"data": the year's data with tuple keys, "meta": the manifest}."""
    s = check_spec(spec)
    folder = Path(directory) if directory else default_dir()
    path = folder / file_name(s)
    man = path.with_suffix("").with_suffix(".json")
    if not path.exists() or not man.exists():
        raise PathwayError(f"{path.name} is not built in {folder}: run scripts/build_pathway.py")
    meta = json.loads(man.read_text())
    got = _sha(path)
    if got != meta.get("sha256"):
        raise PathwayError(f"{path.name}: SHA-256 {got} differs from its manifest's {meta.get('sha256')}")
    with gzip.open(path) as g:
        raw = json.loads(g.read())
    if raw.get("year") != s["year"]:
        raise PathwayError(f"{path.name} holds year {raw.get('year')}")
    data = dict(raw)
    data["costs"] = {n: {_unkey(k): v for k, v in vals.items()} for n, vals in raw["costs"].items()}
    data["existing_gen_mw"] = {_unkey(k): v for k, v in raw["existing_gen_mw"].items()}
    data["existing_storage_mwh"] = {_unkey(k): v for k, v in raw["existing_storage_mwh"].items()}
    return {"data": data, "meta": {k: v for k, v in meta.items() if k != "sources"} | {"sources": len(meta.get("sources", []))}}


def costs_for(data: dict) -> dict:
    """The year's cost parameters, to replace CSIRO's 2050 ones before the scenario is assigned."""
    return {n: dict(v) for n, v in data["costs"].items()}


def apply(data: dict, pd_: dict, param_data: dict, cust_techs, duration: dict) -> dict:
    """Changes 2 to 5 above on the scenario's data (after its existing capacity, fuel prices and
    availability are assigned). Returns a log; pd_ is changed in place."""
    log = {"year": data["year"]}
    conv = dict(pd_["ElecConvCapExisting"])
    for k, mw in data["existing_gen_mw"].items():
        conv[k] = conv.get(k, 0.0) + mw
    pd_["ElecConvCapExisting"] = conv
    sto = dict(pd_["ElecStoCapExisting"])
    scale = data["customer_battery_scale"]
    cust_before = cust_after = 0.0
    for (t, r), v in param_data["ExistingCustBatt"].items():
        if t in cust_techs:
            mwh = float(v) * float(duration[t])
            cust_before += mwh
            cust_after += mwh * scale[r]
            sto[(t, r)] = sto.get((t, r), 0.0) - mwh * (1.0 - scale[r])
    if "ExistingCustBatt" in pd_:
        pd_["ExistingCustBatt"] = {(t, r): float(v) * scale.get(r, 1.0) for (t, r), v in pd_["ExistingCustBatt"].items()}
    for k, mwh in data["existing_storage_mwh"].items():
        sto[k] = sto.get(k, 0.0) + mwh
    pd_["ElecStoCapExisting"] = sto
    log["customer_batteries_mwh"] = {"2050": round(cust_before, 1), str(data["year"]): round(cust_after, 1)}
    rcm = dict(pd_["RenCapMax"])
    used = 0.0
    for (t, r), mw in data["existing_gen_mw"].items():
        if t in VRE_LIMITED and (t, r) in rcm:
            before = float(rcm[(t, r)])
            rcm[(t, r)] = max(0.0, before - mw)
            used += before - rcm[(t, r)]
    pd_["RenCapMax"] = rcm
    log["zone_limits_used_mw"] = round(used, 1)
    slot = data.get("brown_coal_slot")
    if slot:
        pd_["FuelPrice"] = dict(pd_["FuelPrice"], **{SLOT: slot["fuel_cost_per_gj"]})
        for name, val in (("FuelEfficiency", slot["FuelEfficiency"]), ("ElecConvVariableOM", slot["vom_per_mwh"]),
                          ("CarbStoCost", 0.0), ("CaptureRate", 0.0)):
            pd_[name] = dict(pd_.get(name) or param_data[name], **{SLOT: val})
        ef = dict(pd_.get("FuelEmissionFactor") or param_data["FuelEmissionFactor"])
        for r in REGIONS:
            ef[(SLOT, r)] = slot["FuelEmissionFactor"]
        pd_["FuelEmissionFactor"] = ef
        pd_["MaxAvailability"] = dict(pd_["MaxAvailability"], **{SLOT: pd_["MaxAvailability"]["USCBlack"]})
        log["brown_coal_mw"] = round(slot["mw"], 1)
    log["existing_gen_mw"] = round(sum(data["existing_gen_mw"].values()), 1)
    log["existing_storage_mwh"] = round(sum(data["existing_storage_mwh"].values()), 1)
    return log


def large_scale_share(target_incl_rooftop: float, base_twh: float, rooftop_twh: float) -> float:
    """The large-scale renewable share that gives a target share counted with rooftop solar, as the
    national target counts it: (target x (large-scale generation + rooftop) - rooftop) / large-scale."""
    return (target_incl_rooftop * (base_twh + rooftop_twh) - rooftop_twh) / base_twh


def label(meta: dict) -> str:
    slot = meta.get("brown_coal_slot") or {}
    return (f"CSIRO's {meta.get('year')} costs; today's power stations open in {meta.get('financial_year')} "
            f"(AEMO 2025 IASR), brown coal {slot.get('mw', 0):,.0f} MW in the coal-with-capture slot")
