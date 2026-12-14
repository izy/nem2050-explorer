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

Input checks (Isaac, 14 December 2026, 4:15 pm; scripts/input_gate.py): each case carries its
hand-written intent (label, expected direction of total cost, kinds of change) and its change record
(scripts/change_record.py, from the change-records workflow, in <out>/records). A result is held if
its total cost (the solve's objective) moves against the expected direction or its record does
something the label doesn't say. The NUC re-checks cover at least one case of each kind of change,
every 'either' case, every held result and the three biggest movers; a NUC solve stopped at its
30-minute limit counts when run_sem accepted it (gap under 1e-4, every hourly balance within 1 MW)
and its total cost agrees with the GPU's within 0.1%. Mix changes are stated only above the
per-technology threshold from the trial's six GPU and NUC pairs. Each result carries its test ID,
test-file version (git blob id) and model version (the GPU run's model commit).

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
import change_record  # noqa: E402
import input_gate as ig  # noqa: E402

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


def objective(d: Path) -> float | None:
    """Total cost: the solve's own objective (every cost at the case's own prices), in $."""
    r = json.loads((d / "run-record.json").read_text()).get("result") or {}
    return r.get("objective")


def nuc_status(d: Path) -> dict:
    """How the NUC solve ended: Optimal, or stopped at its time limit and accepted (Isaac, 14 December
    2026: gap under 1e-4 and every hourly balance within 1 MW; cost agreement is judged here)."""
    r = json.loads((d / "run-record.json").read_text()).get("result") or {}
    return {"status": r.get("model_status"), "time_limited_accepted": r.get("time_limited_accepted"),
            "gap_at_time_limit": r.get("gap_at_time_limit"),
            "hourly_balance_worst_mw": (r.get("hourly_balance") or {}).get("worst_mw"),
            "counts": r.get("model_status") == "Optimal" or bool(r.get("time_limited_accepted"))}


def nuc_agreement(gpu: dict, nuc: dict, targets: list[dict], rules: list[dict],
                  gpu_obj: float | None = None, nuc_obj: float | None = None) -> dict:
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
    trel = (gpu_obj - nuc_obj) / nuc_obj if gpu_obj and nuc_obj else None
    total_ok = trel is None or abs(trel) <= COST_AGREE
    return {"annual_cost_rel_diff": round(rel, 7), "cost_within_0_1pct": abs(rel) <= COST_AGREE,
            "total_cost_rel_diff": None if trel is None else round(trel, 8), "total_cost_within_0_1pct": total_ok,
            "gated_rows": rows, "rows_outside_allowance": bad, "rows_agree": not bad,
            "agrees": abs(rel) <= COST_AGREE and total_ok and not bad}


def load_record(records: Path, scen: str, test: str, case: str) -> dict | None:
    """The case's change record (scripts/change_record.py): <records>/<scen>-<TEST>-<case>/record.json
    or <records>/<scen>-<TEST>-<case>.json."""
    for f in (records / f"{scen}-{test}-{case}" / "record.json", records / f"{scen}-{test}-{case}.json"):
        if f.exists():
            return json.loads(f.read_text())
    return None


def record_for_site(rec: dict | None) -> dict | None:
    if not rec:
        return None
    order = {k: i for i, k in enumerate(list(change_record.KINDS) + ["input", "unknown"])}
    items = sorted(rec["items"], key=lambda it: order.get(it["kind"], len(order)))
    return {"items": [{"kind": it["kind"], "kind_name": ig.KIND_NAME.get(it["kind"].split(":")[0], it["kind"]),
                       "text": it["text"], "count": it["count"]} for it in items],
            "structural": rec.get("structural", False),
            "model_plain": change_record.model_summary(rec["model"]) if rec.get("model") else rec.get("model_plain", []),
            "model_commit": rec.get("model_commit"), "test_file_version": rec.get("test_file_blob")}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--trial", required=True, type=Path)
    ap.add_argument("--gpu", required=True, type=Path)
    ap.add_argument("--nuc", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--records", type=Path, help="change records (default <out>/records)")
    ap.add_argument("--tests-file", type=Path, default=ROOT / "data" / "assumptions" / "test-scenarios.json")
    a = ap.parse_args()
    records = a.records or a.out / "records"

    trial = json.loads(a.trial.read_text())
    scen = trial["scenario"]
    tests = json.loads(a.tests_file.read_text())["tests"]
    test_file_version = change_record.git_blob(a.tests_file)
    tol = json.loads((ROOT / "config" / "match-tolerances.json").read_text())
    with open(ROOT / tol["targets"], newline="") as f:
        targets = [r for r in csv.DictReader(f) if r["scenario"] == scen]

    def agreement(gdir: Path, ndir: Path) -> dict | None:
        if not ((ndir / "results.csv").exists() and (gdir / "results.csv").exists()):
            return None
        ag = nuc_agreement(load(gdir / "results.csv"), load(ndir / "results.csv"), targets, tol["rules"],
                           objective(gdir), objective(ndir))
        st = nuc_status(ndir)
        ag["nuc_status"] = st
        ag["agrees"] = ag["agrees"] and st["counts"]
        return ag

    gbase_raw = load(a.gpu / "base" / "results.csv")
    gbase = summary(gbase_raw)
    gbase_obj = objective(a.gpu / "base")
    nbase_dir = a.nuc / scen
    nbase = summary(load(nbase_dir / "results.csv")) if (nbase_dir / "results.csv").exists() else None
    base_checks = gpu_checks(a.gpu / "base")
    base_ag = agreement(a.gpu / "base", nbase_dir)
    out = {"trial": a.trial.name, "scenario": scen, "pass_test": trial["pass_test"],
           "input_checks": ig.__doc__.strip(),
           "base": {"gpu": gbase, "total_cost_musd": round(gbase_obj / 1e6, 3) if gbase_obj else None,
                    "gpu_checks": base_checks, "nuc": nbase, "nuc_agreement": base_ag},
           "assumptions": []}

    # Mix thresholds: every GPU and NUC pair of the trial that agrees on total cost (Isaac set
    # the rule on the first six pairs; later NUC re-checks widen the gap seen, so they count too).
    pairs = []
    if base_ag and base_ag["agrees"]:
        pairs.append((gbase["generation_share_pct"], nbase["generation_share_pct"]))
    for nd in sorted(a.nuc.glob(f"{scen}-*")):
        gd = a.gpu / nd.name[len(scen) + 1:]
        if not (gd / "results.csv").exists() or not (nd / "results.csv").exists():
            continue
        ag = agreement(gd, nd)
        if ag and ag["agrees"]:
            pairs.append((summary(load(gd / "results.csv"))["generation_share_pct"],
                          summary(load(nd / "results.csv"))["generation_share_pct"]))
    out["mix_thresholds"] = ig.mix_thresholds(pairs)
    out["mix_thresholds_from"] = f"{len(pairs)} GPU and NUC pairs that agree on cost: the largest generation share gap per technology, percentage points"

    flat = []  # every case, for the NUC sample rule and the biggest movers
    for asm in trial["assumptions"]:
        t = asm["test"]
        entry = {"test": t, "name": asm["name"], "cases": []}
        sample = asm["nuc_sample"]
        ag = agreement(a.gpu / f"{t}-{sample}", a.nuc / f"{scen}-{t}-{sample}")
        if ag:
            nsum = summary(load(a.nuc / f"{scen}-{t}-{sample}" / "results.csv"))
            entry["nuc_sample"] = {"case": sample, "nuc": nsum, "nuc_change": change(nsum, nbase) if nbase else None,
                                   "agreement": ag, "gpu_checks": gpu_checks(a.gpu / f"{t}-{sample}")}
        else:
            entry["nuc_sample"] = {"case": sample, "status": "not solved"}
        for end, case in [("low", asm.get("low")), ("high", asm.get("high"))] + [("extra", x) for x in asm.get("extra", [])]:
            if not case:
                continue
            gdir = a.gpu / f"{t}-{case}"
            if not (gdir / "results.csv").exists():
                entry["cases"].append({"end": end, "case": case, "status": "not yet solved"})
                continue
            s = summary(load(gdir / "results.csv"))
            chk = gpu_checks(gdir)
            obj = objective(gdir)
            rel = (obj - gbase_obj) / gbase_obj if obj and gbase_obj else None
            ch = change(s, gbase)
            ch["total_cost_musd"] = round((obj - gbase_obj) / 1e6, 3) if rel is not None else None
            ch["total_cost_pct"] = round(100 * rel, 4) if rel is not None else None
            file_case = tests.get(t, {}).get("cases", {}).get(case)
            intent = (file_case or {}).get("intent")
            rec = load_record(records, scen, t, case)
            run = json.loads((gdir / "run-record.json").read_text())
            gate, held = ig.judge(intent, rec, rel, run.get("test"), file_case)
            c = {"end": end, "case": case, "gpu": s, "total_cost_musd": round(obj / 1e6, 3) if obj else None,
                 "change_vs_base": ch, "gpu_checks": chk,
                 "intent": {k: intent[k] for k in ("label", "expected_cost", "rule", "kinds")} if intent else None,
                 "change_record": record_for_site(rec), "gate": gate, "held_reason": held or None,
                 "trace": {"test_id": f"{t}/{case}", "test_file_version": test_file_version,
                           "model_version": run.get("model_commit"),
                           "run_test_file_sha256": ((run.get("test") or {}).get("file") or {}).get("sha256"),
                           "gpu_run": chk["run_id"]},
                 "mix": ig.mix_statement(ch["generation_share_pp"], out["mix_thresholds"]),
                 "nuc_check": None}
            nd = a.nuc / f"{scen}-{t}-{case}"
            own = agreement(gdir, nd)
            if own:
                c["nuc_check"] = {"agreement": own}
            entry["cases"].append(c)
            flat.append({"id": f"{t} {case}", "kinds": (intent or {}).get("kinds", []),
                         "expected_cost": (intent or {}).get("expected_cost"), "gate": gate,
                         "cost_change_rel": rel, "nuc_checked": own is not None, "ref": c})
        out["assumptions"].append(entry)

    # Isaac's rule 4: the NUC sample, and what each case still waits for.
    need = ig.nuc_sample(flat)
    movers = ig.biggest_movers(flat)
    done = [f for f in flat if f["ref"]["nuc_check"]]
    all_agree = bool(done) and all(f["ref"]["nuc_check"]["agreement"]["agrees"] for f in done) \
        and bool(base_ag and base_ag["agrees"])
    for f in flat:
        c = f["ref"]
        chk = c["gpu_checks"]
        solved = chk["optimal"] and chk["within_1mw"] and base_checks["within_1mw"]
        why = need.get(f["id"], [])
        nc = c["nuc_check"] or {}
        nc.update({"needed": bool(why), "why": why, "done": bool(nc.get("agreement"))})
        c["nuc_check"] = nc
        own_ok = nc["agreement"]["agrees"] if nc.get("agreement") else None
        if not solved:
            c["passes"], c["publish"] = False, "no"
        elif c["gate"] == "held":
            c["passes"], c["publish"] = False, "held"
        elif own_ok is False:
            c["passes"], c["publish"] = False, "no: the NUC re-check disagrees"
        elif why and own_ok is None:
            c["passes"], c["publish"] = False, "waiting for the NUC sample"
        elif not all_agree:
            c["passes"], c["publish"] = False, "waiting for the NUC sample"
        else:
            c["passes"], c["publish"] = True, "yes"
        c["biggest_mover"] = f["id"] in movers
    out["nuc_sample"] = {f["id"]: {"why": need.get(f["id"], []), "done": f["ref"]["nuc_check"]["done"]}
                         for f in flat if need.get(f["id"])}
    out["for_isaac"] = {"held": [{"case": f["id"], "why": f["ref"]["held_reason"]} for f in flat if f["gate"] == "held"],
                        "biggest_movers": [{"case": m, "total_cost_pct": next(f["ref"]["change_vs_base"]["total_cost_pct"]
                                                                              for f in flat if f["id"] == m)} for m in movers]}

    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "results.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    lines = [f"# Trial batch results: {a.trial.name}, from {scen}", "",
             f"Base (GPU): total cost {gbase_obj / 1e6:,.1f} $m a year (the solve's objective); "
             f"{gbase['annual_cost_musd']:,.1f} $m and {gbase['average_cost_per_mwh']:.2f} $/MWh in the SEM reporting view; "
             f"hourly balance worst {base_checks['hourly_balance_worst_mw']} MW.", "",
             "| Assumption | Case | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC re-check | Publish |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for e in out["assumptions"]:
        for c in e["cases"]:
            if "gpu" not in c:
                lines.append(f"| {e['name']} | {c['case']} | | | | | | | not yet solved |")
                continue
            ch, nc = c["change_vs_base"], c["nuc_check"]
            ag = nc.get("agreement")
            ntxt = (("agrees" if ag["agrees"] else "DISAGREES") + f" ({ag['total_cost_rel_diff'] * 100:+.4f}%)" if ag
                    else ("needed: " + "; ".join(nc["why"]) if nc["needed"] else "covered by the batch"))
            lines.append(f"| {e['name']} | {c['case']} | {ch['total_cost_musd']:+,.0f} | {ch['total_cost_pct']:+.2f} | "
                         f"{(c['intent'] or {}).get('expected_cost', '?')} | {c['gate']} | {c['gpu_checks']['hourly_balance_worst_mw']} | "
                         f"{ntxt} | {c['publish']} |")
    lines += ["", "## For Isaac", ""]
    held = out["for_isaac"]["held"]
    lines += [f"- Held: {h['case']}: " + "; ".join(h["why"]) for h in held] or ["- Held: none."]
    lines += ["- Biggest movers: " + ", ".join(f"{m['case']} ({m['total_cost_pct']:+.2f}%)" for m in out["for_isaac"]["biggest_movers"])]
    lines += ["", "## Label and change record", ""]
    for e in out["assumptions"]:
        for c in e["cases"]:
            if "gpu" not in c:
                continue
            it, rec = c["intent"] or {}, c["change_record"] or {}
            lines += [f"**{e['test']} {c['case']}** (test {c['trace']['test_id']}, test file {c['trace']['test_file_version'][:10]}, "
                      f"model {str(c['trace']['model_version'])[:10]})", "",
                      f"- Label: {it.get('label', '(none)')} Expected cost: {it.get('expected_cost', '?')}.",
                      "- Record: " + ("; ".join(f"{x['text']} [{x['kind_name']}]" for x in rec.get("items", [])) or "nothing changed"),
                      "- Built model: " + "; ".join(rec.get("model_plain", ["not compared"])),
                      f"- Mix: {c['mix']['text']}.", ""]
    lines += ["Mix thresholds (largest GPU and NUC generation share gap, points): "
              + ", ".join(f"{k} {v}" for k, v in out["mix_thresholds"].items()) + ".", ""]
    lines += ["Generation share change against the base, percentage points (GPU):", "",
              "| Assumption | Case | " + " | ".join(GROUPS) + " |", "| --- | --- |" + " --- |" * len(GROUPS)]
    for e in out["assumptions"]:
        for c in e["cases"]:
            if "gpu" in c:
                sh = c["change_vs_base"]["generation_share_pp"]
                lines.append(f"| {e['name']} | {c['case']} | " + " | ".join(f"{sh[g]:+.2f}" for g in GROUPS) + " |")
    lines += ["", "NUC re-checks against the GPU answers:", "",
              "| Case | Total cost GPU vs NUC | Reporting-view cost | Rows within allowance | NUC ended | Agrees |",
              "| --- | --- | --- | --- | --- | --- |"]
    checks = [("base", base_ag)] + [(f"{e['test']} {c['case']}", c["nuc_check"].get("agreement"))
                                    for e in out["assumptions"] for c in e["cases"] if "gpu" in c and c["nuc_check"].get("agreement")]
    for name, ag in checks:
        if not ag:
            lines.append(f"| {name} | not yet | | | | |")
            continue
        st = ag["nuc_status"]
        ended = st["status"] + (f", accepted at gap {st['gap_at_time_limit']:.1e}" if st.get("time_limited_accepted") else "")
        lines.append(f"| {name} | {ag['total_cost_rel_diff'] * 100:+.4f}% | {ag['annual_cost_rel_diff'] * 100:+.4f}% | "
                     f"{ag['gated_rows'] - len(ag['rows_outside_allowance'])}/{ag['gated_rows']} | {ended} | {'yes' if ag['agrees'] else 'NO'} |")
    (a.out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
