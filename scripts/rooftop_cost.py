"""Test C15, rooftop PV cost: add the annual cost of rooftop and other small-scale solar to SEM's
system cost (a reporting step; no solve).

SEM's system cost covers the large-scale system only: demand is operational demand, net of
rooftop PV, and rooftop PV's cost is not in the objective (assumptions register, Q3). This
script takes a results CSV (scripts/sem_results.py's form, or the published targets in
data/targets/gencost-2026-27-draft-slcoe.csv) and, for each scenario, adds

    rooftop annual cost = capacity x (capital cost x annuity(r, life) + fixed O&M)

with the inputs in data/assumptions/rooftop-pv.json, and reports the average cost two ways:

    over_operational_demand   (system cost + rooftop cost) / operational demand
    over_all_demand           (system cost + rooftop cost) / (operational demand + rooftop generation)

The first keeps CSIRO's denominator; the second counts rooftop output as supply, the way the
82% target counts it.

    python3 scripts/rooftop_cost.py <results.csv> <out.csv> [--inputs data/assumptions/rooftop-pv.json] [--md out.md]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
from overrides import annuity  # noqa: E402

INPUTS = ROOT / "data" / "assumptions" / "rooftop-pv.json"


def rooftop_annual_cost(inp: dict) -> float:
    """2026 $ a year."""
    kw = inp["capacity_gw_2050"]["value"] * 1e6
    capex = inp["capital_cost_per_kw_2050"]["value"]
    a = annuity(inp["discount_rate"]["value"], inp["economic_life_years"]["value"], 0.0)
    return kw * (capex * a + inp["fixed_om_per_kw_year"]["value"])


def compute(results: list[dict], inp: dict) -> list[dict]:
    view_ok = lambda r: r.get("view", "both") in ("both", "solved", "")  # noqa: E731
    total = {r["scenario"]: float(r["value"]) for r in results
             if r["table"] == "annual_cost" and r["item"] == "Total" and view_ok(r)}
    avg = {r["scenario"]: float(r["value"]) for r in results
           if r["table"] == "average_cost" and r["item"] == "Total" and view_ok(r)}
    roof = rooftop_annual_cost(inp)
    roof_mwh = inp["generation_twh_2050"]["value"] * 1e6
    out = []
    for s in total:
        if s not in avg:
            continue
        demand_mwh = total[s] * 1e6 / avg[s]
        with_roof = total[s] * 1e6 + roof
        row = {"scenario": s, "system_cost_m": total[s], "rooftop_cost_m": roof / 1e6,
               "system_plus_rooftop_m": with_roof / 1e6, "operational_demand_twh": demand_mwh / 1e6,
               "average_cost": avg[s], "average_over_operational_demand": with_roof / demand_mwh,
               "average_over_all_demand": with_roof / (demand_mwh + roof_mwh),
               "rooftop_cost_per_mwh": roof / roof_mwh}
        out.append(row)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--inputs", type=Path, default=INPUTS)
    ap.add_argument("--md", type=Path)
    args = ap.parse_args()
    inp = json.loads(args.inputs.read_text())
    with open(args.results, newline="") as f:
        rows = compute(list(csv.DictReader(f)), inp)
    if not rows:
        raise SystemExit("no scenario has both annual_cost Total and average_cost Total")
    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    if args.md:
        r0 = rows[0]
        lines = [f"# C15: system cost with rooftop PV added ({args.results.name})", "",
                 f"Rooftop PV: {inp['capacity_gw_2050']['value']} GW at {inp['capital_cost_per_kw_2050']['value']} $/kW, "
                 f"{inp['economic_life_years']['value']}-year life at {inp['discount_rate']['value']:.0%}, "
                 f"{inp['fixed_om_per_kw_year']['value']} $/kW/year fixed O&M: {r0['rooftop_cost_m']:,.0f} 2026 $m a year, "
                 f"{r0['rooftop_cost_per_mwh']:.1f} $/MWh of its {inp['generation_twh_2050']['value']} TWh. "
                 "Inputs and sources: data/assumptions/rooftop-pv.json.", "",
                 "| Scenario | System cost ($m) | With rooftop PV ($m) | Average ($/MWh) | With rooftop, over operational demand | With rooftop, over all demand |",
                 "| --- | --- | --- | --- | --- | --- |"]
        for r in rows:
            lines.append(f"| {r['scenario']} | {r['system_cost_m']:,.0f} | {r['system_plus_rooftop_m']:,.0f} | "
                         f"{r['average_cost']:.1f} | {r['average_over_operational_demand']:.1f} | {r['average_over_all_demand']:.1f} |")
        args.md.write_text("\n".join(lines) + "\n")
    print(f"rooftop PV {rows[0]['rooftop_cost_m']:,.0f} $m a year; wrote {len(rows)} scenarios to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
