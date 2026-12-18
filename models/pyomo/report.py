"""SEM's report for one solved scenario, as SEModel2050GenCost.gms computes it.

Ports GAMS lines 444-518 (TotalGeneration, GenMix, AverageCost, CostStack, GHGEmissions,
ObjStack) and the RElecConvCapAll / RElecStoCapAll captures in the scenario loop, for the
symbols scripts/sem_results.py reads. CSIRO's July 2026 Pyomo code has its own reporting
loop; we replace it with this port of the 2026-27 GAMS report (nem2050 change E4) so that
both models are reported by the same formulas.

Like the GAMS reference jobs, which solve one scenario per job, the report prices fuel at
the price the scenario solved with. The inputs sem_results.py needs (HydroCap, FuelPrice,
FuelEfficiency, GJperMWh) are written from the input file as loaded, before any scenario
change, as the reference job dumps them from DataUpLoad2050.gdx.

Values come from `levels`, a dict of variable name (GAMS form, e.g.
"ElecEnergyProd(USCBlack,NQ,1)") to level, holding at least ElecConvCap, ElecStoCap, TxCap,
ElecEnergyProd and HydroDischar.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import SEModel2050GenCost_pyomo as sem

COST_ITEMS = ["VRECapitalCost", "PeakingCapitalCost", "BLFossilCapitalCost", "NuclearCapitalCost",
              "StorageCost", "OandMCost", "IBRCost", "ConnectCost", "FuelCost", "CCSCost",
              "REZTranCost", "OtherTranCost"]


def _split(name: str) -> tuple[str, tuple[str, ...]]:
    head, _, rest = name.partition("(")
    return head, tuple(rest[:-1].split(",")) if rest else ()


def collect(levels: dict[str, float]) -> dict[str, dict]:
    out: dict[str, dict] = defaultdict(dict)
    for name, v in levels.items():
        head, key = _split(name)
        out[head][key] = v
    return out


def compute(scen: str, levels: dict[str, float], pd_: dict, sv: dict) -> dict[str, dict]:
    """Report symbols for one scenario, keyed as in the GAMS report (scenario first)."""
    x = collect(levels)
    g = lambda p, k: pd_.get(p, {}).get(k, 0.0)  # noqa: E731  (GAMS: missing = 0)
    dt, gj = sv["dt"], sv["GJperMWh"]
    if sv.get("WeatherYearCount", 1) > 1:  # change T4: annual figures are the mean over the weather years
        dt = dt / sv["WeatherYearCount"]
    home = sv["HomeElecTxLossFactor"]
    regions, gens, stos = sem.Region_list, sem.GenTech_list, sem.ElecStoTech_list

    cap = {(t, r): x["ElecConvCap"].get((t, r), 0.0) for t in gens for r in regions}
    sto = {(t, r): x["ElecStoCap"].get((t, r), 0.0) for t in stos for r in regions}
    tx = x.get("TxCap", {})
    # Annual production in MWh by technology and region (sum over h of level * dt)
    prod = defaultdict(float)
    for (t, r, _h), v in x["ElecEnergyProd"].items():
        prod[(t, r)] += v * dt
    hydro = sum(v for v in x["HydroDischar"].values()) * dt
    foak = pd_["FOAKProjCap"]  # FOAKProjCap_Scenario(S,...) for this scenario
    existing_gen = pd_["ElecConvCapExisting"]
    existing_sto = pd_["ElecStoCapExisting"]

    rep: dict[str, dict] = {}
    rep["RElecConvCapAll"] = {(scen, t, r): cap[(t, r)] + existing_gen.get((t, r), 0.0) for t in gens for r in regions}
    rep["RElecStoCapAll"] = {(scen, t, r): sto[(t, r)] + existing_sto.get((t, r), 0.0) for t in stos for r in regions}

    total_gen = sum(prod.values()) + hydro
    rep["TotalGeneration"] = {(scen,): total_gen}
    rep["GenMix"] = {(scen, t): sum(prod[(t, r)] for r in regions) / total_gen for t in gens} if total_gen else {}

    def gen_capex(techs):
        return (sum(cap[(t, r)] * g("ElecConvCapCost", t) * g("RegGenCostFactor", (r, t)) * g("ElecConvCapCostConversion", t)
                    for t in techs for r in regions)
                + sum(foak.get((t, r), 0.0) * g("FOAKProjCapCost", (t, r)) * g("ElecConvCapCostConversion", t)
                      for t in techs for r in regions))

    obj = {
        "VRECapitalCost": gen_capex(sem.VREGenTech_list),
        "PeakingCapitalCost": gen_capex(sem.PeakingGenTech_list),
        "BLFossilCapitalCost": gen_capex(sem.BLFossilGenTech_list),
        "NuclearCapitalCost": gen_capex(sem.NuclearGenTech_list),
        "StorageCost": (sum(sto[(t, r)] * (g("ElecStoCapCost", t) * g("RegStoCostFactor", (r, t))
                                             + g("ElecStoConnectCost", (t, r)) / g("Duration_Hrs", t)) * g("ElecStoCapCostConversion", t)
                            for t in stos for r in regions)
                        + sum(g("ElecStoFixedOM", t) / g("Duration_Hrs", t) * sto[(t, r)] for t in stos for r in regions)),
        "OandMCost": (sum(g("ElecConvVariableOM", t) * prod[(t, r)] for t in gens for r in regions)
                      + sum(g("ElecConvFixedOM", t) * cap[(t, r)] for t in gens for r in regions)
                      + sum(foak.get((t, r), 0.0) * g("ElecConvFixedOM", t) for t in gens for r in regions)),
        "IBRCost": (sum(cap[(t, r)] * g("IBRRemediationCost", t) * g("ElecConvCapCostConversion", t)
                        for t in sem.VREGenTech_list for r in regions)
                    + sum(x.get("InertiaBuyCost", {}).values())),  # C07: inertia bought (change T2, min_inertia)
        "ConnectCost": sum(cap[(t, r)] * g("ElecConnectCost", (t, r)) * g("ElecConvCapCostConversion", t)
                           for t in gens for r in regions),
        "FuelCost": (sum(prod[(t, r)] * g("FuelPrice", t) / g("FuelEfficiency", t) * gj
                         for t in sem.FuelGenTech_list for r in regions)
                     + sum(g("FuelConnectCost", t) * cap[(t, r)] * g("ElecConvCapCostConversion", t)
                           for t in sem.FuelGenTech_list for r in regions)),
        "CCSCost": sum(g("CarbStoCost", t) * prod[(t, r)] for t in sem.CCSGenTech_list for r in regions),
        "REZTranCost": sum(g("REZTxCost", r) * cap[(t, r)] * sv["TxCapCostConversion"]
                           for t in sem.VREGenTech_list for r in regions),
        "OtherTranCost": sum(v * g("TxCapCost", k) * sv["TxCapCostConversion"] for k, v in tx.items()),
    }
    demand = sum(pd_["ElecDemand"].values()) / (1 - home) * dt  # MWh, GAMS: sum(ElecDemand)/(1-Home)*dt
    rep["ObjStack"] = {(scen, c): obj[c] for c in COST_ITEMS}
    rep["CostStack"] = {(scen, c): obj[c] / demand for c in COST_ITEMS}
    rep["AverageCost"] = {(scen,): sum(obj.values()) / demand} if total_gen else {}
    rep["GHGEmissions"] = {(scen,): sum(prod[(t, r)] * (1 - g("CaptureRate", t)) * g("FuelEmissionFactor", (t, r)) * gj / g("FuelEfficiency", t)
                                        for t in sem.FossilGenTech_list for r in regions)}
    return rep


# quantities.csv: one row per generating technology and region, hydro region, storage technology and
# region, and transmission link. Units are in the column names. Capacities include what exists before
# the solve (as the report's RElecConvCapAll and RElecStoCapAll do); the new_ columns are what the
# model built. Storage power is its energy over the technology's duration. Generation is annual (the
# mean over the weather years for a multi-year case), as TotalGeneration is. No costs.
QUANTITY_FIELDS = ["kind", "technology", "region", "link", "capacity_mw", "new_capacity_mw",
                   "storage_energy_mwh", "new_storage_energy_mwh", "generation_gwh"]


def quantities(levels: dict[str, float], pd_: dict, sv: dict) -> list[dict]:
    """Capacity, storage (power and energy), generation by technology and region, and transmission
    by link, from a solved scenario's levels (the same `levels` and `pd_` as compute)."""
    x = collect(levels)
    g = lambda p, k: pd_.get(p, {}).get(k, 0.0)  # noqa: E731  (GAMS: missing = 0)
    dt = sv["dt"]
    if sv.get("WeatherYearCount", 1) > 1:  # as compute: annual figures are the mean over the weather years
        dt = dt / sv["WeatherYearCount"]
    regions = sem.Region_list
    prod = defaultdict(float)
    for (t, r, _h), v in x.get("ElecEnergyProd", {}).items():
        prod[(t, r)] += v * dt
    hydro = defaultdict(float)
    for (r, _h), v in x.get("HydroDischar", {}).items():
        hydro[r] += v * dt
    existing_gen = pd_.get("ElecConvCapExisting", {})
    existing_sto = pd_.get("ElecStoCapExisting", {})
    rows: list[dict] = []

    def add(kind, technology="", region="", link="", **values):
        row = {"kind": kind, "technology": technology, "region": region, "link": link}
        row.update({k: round(v, 6) for k, v in values.items()})
        rows.append(row)

    for t in sem.GenTech_list:
        for r in regions:
            new = x.get("ElecConvCap", {}).get((t, r), 0.0)
            add("generation", t, r, capacity_mw=new + existing_gen.get((t, r), 0.0), new_capacity_mw=new,
                generation_gwh=prod[(t, r)] / 1e3)
    for r in regions:
        add("hydro", "Hydro", r, capacity_mw=g("HydroCap", r), new_capacity_mw=0.0, generation_gwh=hydro[r] / 1e3)
    for t in sem.ElecStoTech_list:
        hours = g("Duration_Hrs", t)
        for r in regions:
            new = x.get("ElecStoCap", {}).get((t, r), 0.0)
            energy = new + existing_sto.get((t, r), 0.0)
            add("storage", t, r, capacity_mw=energy / hours if hours else 0.0,
                new_capacity_mw=new / hours if hours else 0.0, storage_energy_mwh=energy, new_storage_energy_mwh=new)
    tx_new = x.get("TxCap", {})
    tx_existing = pd_.get("TxCapExisting", {})
    # Every link the model may build (TxCapCost set, as TxAllowedSet), has, or built.
    links = ({k for k, v in pd_.get("TxCapCost", {}).items() if v} | {k for k, v in tx_existing.items() if v}
             | {k for k, v in tx_new.items() if v})
    for a, b in sorted(links):
        new = tx_new.get((a, b), 0.0)
        add("transmission", link=f"{a}-{b}", capacity_mw=new + tx_existing.get((a, b), 0.0), new_capacity_mw=new)
    return rows


def add_cost_item(rep: dict, scen: str, item: str, dollars: float) -> None:
    """Add a fixed annual cost the solve did not price (C19's 2050 step: the 2035 step's builds,
    still being paid for) to the cost stack, and to the average cost over the same demand."""
    demand = sum(rep["ObjStack"].values()) / rep["AverageCost"][(scen,)]
    rep["ObjStack"][(scen, item)] = dollars
    rep["CostStack"][(scen, item)] = dollars / demand
    rep["AverageCost"][(scen,)] += dollars / demand


def write_quantities(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=QUANTITY_FIELDS)
        w.writeheader()
        w.writerows(rows)


def write_dumps(folder: Path, rep: dict[str, dict], param_data: dict, sv: dict) -> None:
    """Write the report and the four inputs as gdxdump-style CSVs for scripts/sem_results.py."""
    folder.mkdir(parents=True, exist_ok=True)

    def dump(name, data):
        with open(folder / f"{name}.csv", "w", newline="") as f:
            w = csv.writer(f, quoting=csv.QUOTE_NONNUMERIC)
            w.writerow(["Dim"] * (len(next(iter(data))) if data and next(iter(data)) else 0) + ["Val"])
            for k, v in data.items():
                if v != 0.0:  # gdxdump writes no zero records
                    w.writerow(list(k) + [float(v)])

    for name, data in rep.items():
        dump(name, data)
    for name in ("HydroCap", "FuelPrice", "FuelEfficiency"):
        dump(name, {(k,): v for k, v in param_data[name].items()})
    dump("GJperMWh", {(): sv["GJperMWh"]})
