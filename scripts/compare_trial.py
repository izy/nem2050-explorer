#!/usr/bin/env python3
"""Judge and summarise a trial batch of both-ways tests (data/trials/<name>.json).

Each case was solved on the GPU (gpu-pyomo-cuopt run records) and one case per assumption, plus
the base, on the NUC (pyomo-sem records). The pass test is Isaac's of 14 December 2026:

  1. the GPU solve ends Optimal;
  2. every hourly balance row is within 1 MW (the run's feasibility.json);
  3. it agrees with its NUC re-check: annual cost (SEM reporting view) within 0.1%, and each of
     CSIRO's gated rows for the scenario within the allowance config/match-tolerances.json gives
     it, measured against the NUC answer instead of CSIRO's figure.

The other end of an assumption passes on 1 and 2 once its assumption's NUC sample passes 3.
CSIRO's 46 checks against the published figures are reported for information only.

    python3 scripts/compare_trial.py --trial data/trials/trial-1.json \\
        --gpu <dir with base/ and <TEST>-<case>/ run records> \\
        --nuc <dir with Ren70/ and Ren70-<TEST>-<case>/ pyomo-sem records> \\
        --out data/results/trial-1

Writes <out>/results.json (for the website) and <out>/summary.md.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from compare_results import rule_for  # noqa: E402

VIEW = "csiro_reporting"
GROUPS = {
    "Coal": ["Black coal USC", "Black coal USC with CCS"],
    "Gas": ["CCGT", "OCGT", "CCGT with CCS", "Reciprocating gas"],
    "Hydrogen": ["Reciprocating hydrogen"],
    "Hydro": ["Hydro"],
    "Solar": ["Solar PV"],
    "Wind": ["Onshore wind", "Offshore wind fixed", "Offshore wind floating"],
    "Nuclear": ["Nuclear SMR", "Nuclear large scale"],
}
COST_AGREE = 0.001


def load(path: Path) -> dict[tuple, float]:
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            views = ("solved", VIEW) if r.get("view", "both") == "both" else (r["view"],)
            for v in views:
                out[(r["table"], r["item"], v)] = float(r["value"])
    return out


def summary(res: dict) -> dict:
    gen_total = res[("generation", "Total", VIEW)]
    gen = {g: sum(res.get(("generation", i, VIEW), 0.0) for i in items) for g, items in GROUPS.items()}
    cap = {g: sum(res.get(("capacity", i, VIEW), 0.0) for i in items) for g, items in GROUPS.items()}
    cap["Batteries"] = sum(v for (t, i, w), v in res.items() if t == "capacity" and w == VIEW and i.startswith("Battery storage"))
    cap["Pumped hydro"] = sum(v for (t, i, w), v in res.items() if t == "capacity" and w == VIEW and i.startswith("Pumped hydro"))
    return {
        "annual_cost_musd": round(res[("annual_cost", "Total", VIEW)], 3),
        "average_cost_per_mwh": round(res[("average_cost", "Total", VIEW)], 4),
        "generation_share_pct": {g: round(100 * v / gen_total, 3) for g, v in gen.items()},
        "capacity_gw": {g: round(v, 3) for g, v in cap.items()},
        "emissions_mt": round(res.get(("emissions", "Total", VIEW), float("nan")), 3),
    }


def change(case: dict, base: dict) -> dict:
    return {
        "annual_cost_musd": round(case["annual_cost_musd"] - base["annual_cost_musd"], 3),
        "annual_cost_pct": round(100 * (case["annual_cost_musd"] / base["annual_cost_musd"] - 1), 3),
        "average_cost_per_mwh": round(case["average_cost_per_mwh"] - base["average_cost_per_mwh"], 4),
        "generation_share_pp": {g: round(case["generation_share_pct"][g] - base["generation_share_pct"][g], 3)
                                for g in GROUPS},
        "capacity_gw": {g: round(case["capacity_gw"][g] - base["capacity_gw"][g], 3) for g in case["capacity_gw"]},
    }


def gpu_checks(d: Path) -> dict:
    rec = json.loads((d / "run-record.json").read_text())
    feas = json.loads((d / "feasibility.json").read_text())
    feas = feas[0] if isinstance(feas, list) else feas
    hb = feas["groups"]["hourly balance"]
    status = (rec.get("result") or {}).get("model_status")
    cmp_ = (d / "comparison.md").read_text() if (d / "comparison.md").exists() else ""
    line = next((l for l in cmp_.splitlines() if l.startswith("Gated rows")), "")
    # Candidate checks (Isaac, 14 December 2026): (a) the worst row of every group, not only the hourly
    # balance, in the LP's own units (MW, or MWh for annual limits); (b) the solver's relative duality gap.
    worst = max(((v["worst"], k, v.get("at")) for k, v in feas["groups"].items() if v.get("worst") is not None),
                key=lambda x: x[0])
    log = (d / "solver.log").read_text(errors="replace") if (d / "solver.log").exists() else ""
    po = re.findall(r'"objective_scaled": ([0-9.eE+-]+)', log)
    du = re.findall(r'"dual_objective_scaled": ([0-9.eE+-]+)', log)
    gap = abs(float(po[-1]) - float(du[-1])) / abs(float(po[-1])) if po and du else None
    return {"run_id": rec.get("run_id") or d.name, "status": status, "hourly_balance_worst_mw": round(hb["worst"], 3),
            "optimal": status == "Optimal", "within_1mw": bool(hb["pass"]),
            "tolerance": (rec.get("solver") or {}).get("tolerance"),
            "candidate_all_rows_worst": {"value": round(worst[0], 3), "group": worst[1], "row": worst[2]},
            "candidate_all_rows_within_1": worst[0] <= 1.0,
            "candidate_duality_gap": gap, "candidate_gap_within_0_1pct": gap is not None and gap <= 1e-3,
            "csiro_checks_info": line, "summary": rec.get("summary")}


def nuc_agreement(gpu: dict, nuc: dict, targets: list[dict], rules: list[dict]) -> dict:
    g, n = gpu[("annual_cost", "Total", VIEW)], nuc[("annual_cost", "Total", VIEW)]
    rows, bad = 0, []
    for t in targets:
        rule = rule_for(rules, t["table"], t["item"])
        if not (rule and rule.get("gate")):
            continue
        key = (t["table"], t["item"], VIEW)
        rows += 1
        if key not in gpu or key not in nuc:
            bad.append({"table": t["table"], "item": t["item"], "status": "missing"})
            continue
        allowed = max(rule.get("abs", 0.0), rule.get("rel", 0.0) * abs(nuc[key]))
        if abs(gpu[key] - nuc[key]) > allowed + 1e-9:
            bad.append({"table": t["table"], "item": t["item"], "gpu": round(gpu[key], 4),
                        "nuc": round(nuc[key], 4), "allowed": round(allowed, 4)})
    rel = (g - n) / n
    return {"annual_cost_rel_diff": round(rel, 7), "cost_within_0_1pct": abs(rel) <= COST_AGREE,
            "gated_rows": rows, "rows_outside_allowance": bad, "rows_agree": not bad,
            "agrees": abs(rel) <= COST_AGREE and not bad}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--trial", required=True, type=Path)
    ap.add_argument("--gpu", required=True, type=Path)
    ap.add_argument("--nuc", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()

    trial = json.loads(a.trial.read_text())
    scen = trial["scenario"]
    tol = json.loads((ROOT / "config" / "match-tolerances.json").read_text())
    with open(ROOT / tol["targets"], newline="") as f:
        targets = [r for r in csv.DictReader(f) if r["scenario"] == scen]

    gbase_raw = load(a.gpu / "base" / "results.csv")
    gbase = summary(gbase_raw)
    nbase_dir = a.nuc / scen
    nbase = summary(load(nbase_dir / "results.csv")) if (nbase_dir / "results.csv").exists() else None
    base_checks = gpu_checks(a.gpu / "base")
    out = {"trial": a.trial.name, "scenario": scen, "pass_test": trial["pass_test"],
           "base": {"gpu": gbase, "gpu_checks": base_checks, "nuc": nbase,
                    "nuc_agreement": nuc_agreement(gbase_raw, load(nbase_dir / "results.csv"), targets, tol["rules"])
                    if nbase else None},
           "assumptions": []}
    for asm in trial["assumptions"]:
        t = asm["test"]
        entry = {"test": t, "name": asm["name"], "cases": []}
        sample = asm["nuc_sample"]
        sample_agrees = None
        ndir = a.nuc / f"{scen}-{t}-{sample}"
        gdir = a.gpu / f"{t}-{sample}"
        if (ndir / "results.csv").exists() and (gdir / "results.csv").exists():
            ag = nuc_agreement(load(gdir / "results.csv"), load(ndir / "results.csv"), targets, tol["rules"])
            nsum = summary(load(ndir / "results.csv"))
            entry["nuc_sample"] = {"case": sample, "nuc": nsum, "nuc_change": change(nsum, nbase) if nbase else None,
                                   "agreement": ag, "gpu_checks": gpu_checks(gdir)}
            sample_agrees = ag["agrees"]
        else:
            entry["nuc_sample"] = {"case": sample, "status": "not solved"}
            if trial["pass_test"].get("batch_sample_covers_unsampled"):
                # Isaac, 14 December 2026, 1:48 pm: the NUC cases already solved are the batch's sample;
                # every other case goes on the site once it passes the automatic checks.
                sample_agrees = "batch"
        for end, case in [("low", asm.get("low")), ("high", asm.get("high"))] + [("extra", x) for x in asm.get("extra", [])]:
            if not case:
                continue
            gdir = a.gpu / f"{t}-{case}"
            if not (gdir / "results.csv").exists():
                entry["cases"].append({"end": end, "case": case, "status": "not yet solved"})
                continue
            s = summary(load(gdir / "results.csv"))
            chk = gpu_checks(gdir)
            passed = chk["optimal"] and chk["within_1mw"] and bool(sample_agrees) and base_checks["within_1mw"]
            if sample_agrees == "batch":
                samples = [x["nuc_sample"]["agreement"]["agrees"] for x in out["assumptions"] if x["nuc_sample"].get("agreement")]
                passed = passed and bool(samples) and all(samples)
            entry["cases"].append({"end": end, "case": case, "gpu": s, "change_vs_base": change(s, gbase),
                                   "gpu_checks": chk, "passes": passed,
                                   "publish": "yes" if passed else ("waiting for the NUC sample" if sample_agrees is None
                                                                    and chk["optimal"] and chk["within_1mw"] else "no")})
        out["assumptions"].append(entry)

    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "results.json").write_text(json.dumps(out, indent=1) + "\n")
    lines = [f"# Trial batch results: {a.trial.name}, from {scen}", "",
             f"Base (GPU): {gbase['annual_cost_musd']:,.1f} $m a year, {gbase['average_cost_per_mwh']:.2f} $/MWh "
             f"(SEM reporting view); hourly balance worst {base_checks['hourly_balance_worst_mw']} MW.", "",
             "| Assumption | End | Case | Cost change, $m/yr | % | $/MWh | Optimal | Worst hour, MW | NUC sample agrees | Publish |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for e in out["assumptions"]:
        ag = e["nuc_sample"].get("agreement")
        agtxt = ("yes" if ag["agrees"] else "no") + f" ({e['nuc_sample']['case']}, cost {ag['annual_cost_rel_diff'] * 100:+.3f}%, " \
            f"{ag['gated_rows'] - len(ag['rows_outside_allowance'])}/{ag['gated_rows']} rows)" if ag else "not yet"
        for c in e["cases"]:
            if "gpu" not in c:
                lines.append(f"| {e['name']} | {c['end']} | {c['case']} | | | | | | {agtxt} | not yet solved |")
                continue
            ch = c["change_vs_base"]
            lines.append(f"| {e['name']} | {c['end']} | {c['case']} | {ch['annual_cost_musd']:+,.0f} | {ch['annual_cost_pct']:+.2f} | "
                         f"{ch['average_cost_per_mwh']:+.2f} | {c['gpu_checks']['optimal']} | {c['gpu_checks']['hourly_balance_worst_mw']} | "
                         f"{agtxt} | {c['publish']} |")
    lines += ["", "Generation share change against the base, percentage points (GPU):", "",
              "| Assumption | Case | " + " | ".join(GROUPS) + " |", "| --- | --- |" + " --- |" * len(GROUPS)]
    for e in out["assumptions"]:
        for c in e["cases"]:
            if "gpu" in c:
                sh = c["change_vs_base"]["generation_share_pp"]
                lines.append(f"| {e['name']} | {c['case']} | " + " | ".join(f"{sh[g]:+.2f}" for g in GROUPS) + " |")
    lines += ["", "Sample against the NUC, with the two candidate checks on the GPU answer:", "",
              "| Case | Cost GPU vs NUC | Rows within allowance | Agrees | Worst hour, MW | Worst row of any kind | Duality gap |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    samples = [("base", out["base"].get("nuc_agreement"), base_checks)] + [
        (f"{e['test']} {e['nuc_sample']['case']}", e["nuc_sample"].get("agreement"), e["nuc_sample"].get("gpu_checks"))
        for e in out["assumptions"]]
    for name, ag, ck in samples:
        if not ag:
            lines.append(f"| {name} | not yet | | | | | |")
            continue
        w = ck["candidate_all_rows_worst"]
        lines.append(f"| {name} | {ag['annual_cost_rel_diff'] * 100:+.4f}% | {ag['gated_rows'] - len(ag['rows_outside_allowance'])}/{ag['gated_rows']} | "
                     f"{'yes' if ag['agrees'] else 'NO'} | {ck['hourly_balance_worst_mw']} | {w['value']} ({w['row']}) | {ck['candidate_duality_gap']:.1e} |")
    (a.out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
