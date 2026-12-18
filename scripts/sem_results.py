#!/usr/bin/env python3
"""Turn one SEM run's reported results into the long CSV used for matching.

Input is a folder of CSV dumps of the SEM report symbols (from gdxdump ... format=csv, or
written the same way by our own models later):

    from the run's report:  ObjStack, CostStack, AverageCost, RElecConvCapAll,
                            RElecStoCapAll, GenMix, TotalGeneration, GHGEmissions
    from the model inputs:  HydroCap, FuelPrice, FuelEfficiency, GJperMWh

Each dump has key columns followed by a value column; a header row is optional.

Output rows: table,item,unit,scenario,value,view, with the same tables, items and units
as data/targets/gencost-2026-27-draft-slcoe.csv.

view is "solved" for costs as the model solved them, "csiro_reporting" for costs as
CSIRO's published tables report them, and "both" where the two agree.

Why two views: SEModel2050GenCost.gms computes its cost report after the scenario loop,
using FuelPrice as the last scenario (Ren97) left it. The solve itself uses black coal at
4.4 $/GJ in the ten scenarios of set SF (Fossil97 to Ren80; line 261), but the report
prices that coal at the default price. CSIRO's published fuel cost for Fossil 97% (13,486
$m) matches the default price exactly. We run one scenario per job, so our report prices
coal as solved; "csiro_reporting" re-prices it the way CSIRO's report does.

    python3 scripts/sem_results.py <dump folder> <out.csv>
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

GEN_TECH = {
    "USCBlack": "Black coal USC",
    "USCBlackCCS": "Black coal USC with CCS",
    "CCGTgas": "CCGT",
    "OCGTgas": "OCGT",
    "CCGTgasCCS": "CCGT with CCS",
    "RecipGas": "Reciprocating gas",
    "RecipH2": "Reciprocating hydrogen",
    "SolLargePV": "Solar PV",
    "WindOn": "Onshore wind",
    "WindOffFix": "Offshore wind fixed",
    "WindOffFloat": "Offshore wind floating",
    "NucSMR": "Nuclear SMR",
    "NucLarge": "Nuclear large scale",
}
STORAGE = {  # storage technology: (CSIRO row, duration in hours)
    "BattStor02": ("Battery storage 2hrs", 2),
    "BattStor04": ("Battery storage 4hrs", 4),
    "BattStor08": ("Battery storage 8hrs", 8),
    "HydPump10": ("Pumped hydro 10 hrs", 10),
    "HydPump24": ("Pumped hydro 24 hrs", 24),
    "HydPump48": ("Pumped hydro 48 hrs", 48),
    "HydPump159": ("Pumped hydro 159 hrs", 159),
}
COST_ITEMS = ["VRECapitalCost", "PeakingCapitalCost", "BLFossilCapitalCost", "NuclearCapitalCost",
              "StorageCost", "OandMCost", "IBRCost", "ConnectCost", "FuelCost", "CCSCost",
              "REZTranCost", "OtherTranCost"]
# SEModel2050GenCost.gms (SEM version 5), lines 39 and 261.
SF = {"Fossil97", "Fossil95", "Fossil90", "Fossil80", "Fossil70", "Fossil60", "Even", "Ren60", "Ren70", "Ren80"}
SF_COAL_PRICE = 4.4


def num(s: str) -> float:
    s = s.strip().strip('"')
    if s.upper() in ("EPS", ""):
        return 0.0
    return float(s)


def load(folder: Path, name: str) -> dict[tuple, float]:
    path = folder / f"{name}.csv"
    out: dict[tuple, float] = {}
    with open(path, newline="") as f:
        for row in csv.reader(f):
            if not row:
                continue
            try:
                v = num(row[-1])
            except ValueError:
                continue  # header row
            out[tuple(c.strip() for c in row[:-1])] = v
    return out


def scalar(d: dict[tuple, float]) -> float:
    (v,) = d.values()
    return v


def convert(folder: Path) -> list[dict]:
    obj = load(folder, "ObjStack")
    cost = load(folder, "CostStack")
    avg = load(folder, "AverageCost")
    cap = load(folder, "RElecConvCapAll")
    sto = load(folder, "RElecStoCapAll")
    mix = load(folder, "GenMix")
    totgen = load(folder, "TotalGeneration")
    ghg = load(folder, "GHGEmissions")
    hydro_mw = sum(load(folder, "HydroCap").values())
    price = {k[0]: v for k, v in load(folder, "FuelPrice").items()}
    eff = {k[0]: v for k, v in load(folder, "FuelEfficiency").items()}
    gj_per_mwh = scalar(load(folder, "GJperMWh"))

    scenarios = sorted({k[0] for k in totgen})
    rows: list[dict] = []

    def add(table, item, unit, scen, value, view="both"):
        rows.append({"table": table, "item": item, "unit": unit, "scenario": scen,
                     "value": round(value, 6), "view": view})

    for s in scenarios:
        # Generation (GWh). Hydro is what the technologies leave of total generation.
        total_mwh = totgen[(s,)]
        gen = {t: mix.get((s, t), 0.0) * total_mwh for t in GEN_TECH}
        add("generation", "Hydro", "GWh", s, (total_mwh - sum(gen.values())) / 1e3)
        for t, label in GEN_TECH.items():
            add("generation", label, "GWh", s, gen[t] / 1e3)
        add("generation", "Total", "GWh", s, total_mwh / 1e3)

        # Capacity (GW). Storage is held in MWh: divide by duration.
        cap_gw = defaultdict(float)
        for (sc, t, _r), v in cap.items():
            if sc == s:
                cap_gw[t] += v / 1e3
        sto_gw = defaultdict(float)
        for (sc, t, _r), v in sto.items():
            if sc == s:
                sto_gw[t] += v / STORAGE[t][1] / 1e3
        add("capacity", "Hydro", "GW", s, hydro_mw / 1e3)
        for t, label in GEN_TECH.items():
            add("capacity", label, "GW", s, cap_gw[t])
        add("capacity", "Storage", "GW", s, sum(sto_gw.values()))
        for t, (label, _h) in STORAGE.items():
            add("capacity", label, "GW", s, sto_gw[t])
        add("capacity", "Total", "GW", s, hydro_mw / 1e3 + sum(cap_gw.values()) + sum(sto_gw.values()))

        # Emissions (MtCO2e; the model reports tonnes). Only the total is reported.
        add("emissions", "Total", "MtCO2e", s, ghg.get((s,), 0.0) / 1e6)

        # Costs. Annual in 2026 $m, average in 2026 $/MWh of demand.
        # CSIRO's items, then any a case adds (C19's 2050 step: CarriedCost, the 2035 step's builds).
        items = COST_ITEMS + sorted({c for (sc, c) in obj if sc == s and c not in COST_ITEMS})
        annual = {c: obj.get((s, c), 0.0) for c in items}
        average = {c: cost.get((s, c), 0.0) for c in items}
        total_annual = sum(annual.values())
        demand_mwh = total_annual / avg[(s,)] if avg.get((s,)) else 0.0
        solve_price = SF_COAL_PRICE if s in SF else price["USCBlack"]
        fuel_delta = gen["USCBlack"] * (price["USCBlack"] - solve_price) / eff["USCBlack"] * gj_per_mwh
        for view, delta in (("solved", 0.0), ("csiro_reporting", fuel_delta)):
            if view == "csiro_reporting" and delta == 0.0:
                continue
            v = "both" if fuel_delta == 0.0 else view
            for c in items:
                extra = delta if c == "FuelCost" else 0.0
                add("annual_cost", c, "2026 $m", s, (annual[c] + extra) / 1e6, v)
                add("average_cost", c, "2026 $/MWh", s,
                    average[c] + (extra / demand_mwh if demand_mwh else 0.0), v)
            add("annual_cost", "Total", "2026 $m", s, (total_annual + delta) / 1e6, v)
            add("average_cost", "Total", "2026 $/MWh", s,
                avg[(s,)] + (delta / demand_mwh if demand_mwh else 0.0), v)
    return rows


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    rows = convert(Path(argv[1]))
    with open(argv[2], "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["table", "item", "unit", "scenario", "value", "view"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} results to {argv[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
