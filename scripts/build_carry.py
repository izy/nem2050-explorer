#!/usr/bin/env python3
"""What C19's 2035 step built, carried into its 2050 step (change T7): data/pathway/carry-<case>.json.

Reads a solved 2035 case's quantities.csv (pyomo-sem's records: new capacity by technology and
region, new storage energy, new lines by link) and works out what those builds cost each year at
the 2035 step's own prices (pathway.carried_cost: every term of the objective that scales with what
is built, at CSIRO's annuities). The 2050 step counts the builds as standing plant and adds that
yearly charge to its total, so its cost stays comparable with CSIRO's.

It fails unless each of the solve's own capital lines in results.csv (generation capital by group,
storage, inverter remediation, connection, zone and network lines) is rebuilt from the quantities
within 1e-6 of the line, or $1,000 a year where a line is near zero: so the carried cost uses the
same formulas and prices the 2035 solve paid. Every life in CSIRO's data is 20 years or more, so
everything built for 2035 still stands in 2050.

Usage:
    python3 scripts/build_carry.py --gdx <...>/DataUpLoad2050.gdx --run <folder with quantities.csv,
        results.csv and run-record.json> [--test C19 --case pathway_2035_target] [--out data/pathway]
        [--check-only]
NEM_TRACES must hold the case's traces (the 2035 ones for a 2035 case).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
import pathway  # noqa: E402

CHECKED = ("VRECapitalCost", "PeakingCapitalCost", "BLFossilCapitalCost", "NuclearCapitalCost", "StorageCost",
           "IBRCost", "ConnectCost", "REZTranCost", "OtherTranCost")
REL, ABS = 1e-6, 1000.0


def read_quantities(path: Path) -> tuple[dict, dict, dict]:
    gen, sto, tx = {}, {}, {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["kind"] == "generation" and r["new_capacity_mw"]:
                v = float(r["new_capacity_mw"])
                if v > 0:
                    gen[(r["technology"], r["region"])] = v
            elif r["kind"] == "storage" and r["new_storage_energy_mwh"]:
                v = float(r["new_storage_energy_mwh"])
                if v > 0:
                    sto[(r["technology"], r["region"])] = v
            elif r["kind"] == "transmission" and r["new_capacity_mw"]:
                v = float(r["new_capacity_mw"])
                if v > 0:
                    a, b = r["link"].split("-")
                    tx[(a, b)] = v
    return gen, sto, tx


def solved_lines(path: Path, scenario: str = "Ren70") -> dict:
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["table"] == "annual_cost" and r["scenario"] == scenario and r["view"] in ("solved", "both"):
                out[r["item"]] = float(r["value"]) * 1e6
    return out


def check(ours: dict, solved: dict) -> tuple[bool, list[str]]:
    lines, ok = [], True
    for k in CHECKED:
        a, b = ours.get(k, 0.0), solved.get(k, 0.0)
        good = abs(a - b) <= max(REL * abs(b), ABS)
        ok &= good
        lines.append(f"{k}: rebuilt {a / 1e6:,.3f} $m, solved {b / 1e6:,.3f} $m: {'ok' if good else 'FAIL'}")
    return ok, lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gdx", type=Path, required=True)
    ap.add_argument("--run", type=Path, required=True, help="the solved case's folder: quantities.csv, results.csv, run-record.json")
    ap.add_argument("--test", default="C19")
    ap.add_argument("--case", help="the 2035 case (omit to check the formulas on a base run)")
    ap.add_argument("--scenario", default="Ren70")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "pathway")
    ap.add_argument("--run-id", help="the pyomo-sem run that solved it")
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args(argv)
    import inputs
    import overrides
    import SEModel2050GenCost_pyomo as sem
    sv, param_data, _ = inputs.load_gdx(a.gdx)
    case = None
    if a.case:
        case = overrides.get_case(overrides.load(), a.test, a.case)
        sv = overrides.apply_scalars(case, sv)
    pd1 = sem.scenario_param_data(param_data, a.scenario, sem.WEATHER_YEAR, case=case, sv=sv)
    q = a.run / "quantities.csv"
    gen, sto, tx = read_quantities(q)
    cost = pathway.carried_cost(pd1, sv, gen, sto, tx)
    ok, lines = check(cost, solved_lines(a.run / "results.csv", a.scenario))
    rec = json.loads((a.run / "run-record.json").read_text())
    print("\n".join(lines))
    print(f"carried each year: {cost['total'] / 1e6:,.3f} $m ({len(gen)} plant entries, {len(sto)} storage, {len(tx)} links)")
    if not ok:
        print("FAIL: the rebuilt capital lines differ from the solve's")
        return 1
    if a.check_only or not a.case:
        return 0
    status = (rec.get("result") or {}).get("model_status")
    accepted = (rec.get("result") or {}).get("final_check_accepted") or (rec.get("result") or {}).get("time_limited_accepted")
    if status != "Optimal" and not accepted:
        print(f"FAIL: the run ended {status}, not optimal or accepted")
        return 1
    if not ((rec.get("result") or {}).get("hourly_balance") or {}).get("within_1mw"):
        print("FAIL: the run did not pass the 1 MW check")
        return 1
    # Every build of this step, with the year it was built, its life and its yearly charge; and,
    # for a step that itself built on an earlier one, that step's items too (a chain).
    year = case["pathway"]["year"]
    items = pathway.carried_items(pd1, sv, gen, sto, tx, year)
    if abs(sum(i["charge"] for i in items) - cost["total"]) > max(REL * cost["total"], ABS):
        print("FAIL: the builds' own charges do not add up to the step's carried cost")
        return 1
    earlier, runs = [], {str(year): a.run_id}
    if case["pathway"].get("after"):
        prev = json.loads((a.out / pathway.carry_name(case["pathway"]["after"])).read_text())
        if "items" not in prev:
            print("FAIL: the earlier step's carry file has no items (a two-step file)")
            return 1
        earlier, runs = prev["items"], dict(prev.get("from_runs") or {}, **runs)
    carry = {
        "after": a.case, "test": a.test, "scenario": a.scenario, "year": year,
        "from_run": a.run_id, "from_runs": runs, "model_commit": rec.get("model_commit"),
        "quantities_sha256": hashlib.sha256(q.read_bytes()).hexdigest(),
        "items": earlier + [dict(i, charge=round(i["charge"], 2)) for i in items],
        "this_step_cost": {kk: round(v, 2) for kk, v in cost.items()},
        "about": "What this pathway step and the steps before it built, each with the year it was built, its economic life "
                 "and its yearly charge at its own step's prices; a later step counts what still stands "
                 "(scripts/build_carry.py; the solve's own capital lines rebuilt within 1e-6).",
    }
    out = a.out / pathway.carry_name(a.case)
    out.write_text(json.dumps(carry, indent=1, sort_keys=True) + "\n")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
