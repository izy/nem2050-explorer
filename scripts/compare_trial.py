#!/usr/bin/env python3
"""Judge and summarise a batch of both-ways tests (data/trials/<name>.json).

A case's answer is its GPU solve (gpu-pyomo-cuopt run records) when it has one, else its NUC solve
(pyomo-sem records). Each is measured against the base solve of the same kind.

A NUC answer alone (results are published from the NUC answers, with the builders workflow as the
independent check) passes when:

  1. the NUC solve ends Optimal, or stopped at its time limit and run_sem.py accepted it with
     HiPO's last gap under 1e-4;
  2. every hourly balance row is within 1 MW (run_sem.py's check, result.hourly_balance);
  3. the input gate passes (below).
The NUC base must pass 1 and 2 too; a base solved before run_sem.py recorded the 1 MW check can
stand on evidence stated in the batch file (nuc.base_check), which is copied into the results.

A GPU answer passes when it ends Optimal, every hourly balance
row is within 1 MW (the run's feasibility.json), the input gate passes, and its assumption's NUC
re-check agrees: the NUC answer counts (1 above) and the two total costs (each solve's objective)
are within 0.1% of each other. The earlier rule that each of CSIRO's 46 gated rows also sit within
its allowance against the NUC answer is superseded (14 December 2026, 4:15 pm) and no longer
applied; the annual cost in the reporting view is reported for information. CSIRO's 46 checks
against its published figures are reported for information only.

Input checks (scripts/input_gate.py): each case carries its
hand-written intent (label, expected direction of total cost, kinds of change) and its change record
(scripts/change_record.py, from the change-records workflow, in <out>/records). A result is held if
its total cost (the solve's objective) moves against the expected direction or its record does
something the label doesn't say. The NUC re-checks cover at least one case of each kind of change,
every 'either' case, every held result and the three biggest movers; a NUC solve stopped at its
30-minute limit counts when run_sem accepted it (gap under 1e-4, every hourly balance within 1 MW)
and its total cost agrees with the GPU's within 0.1%. Mix changes are stated only above the
per-technology threshold, fixed at trial batch 1's values (config/mix-thresholds.json). Each result carries its test ID,
test-file version (git blob id) and model version (the GPU run's model commit).

    python3 scripts/compare_trial.py --trial data/trials/trial-1.json \\
        --gpu <dir with base/ and <TEST>-<case>/ run records> \\
        --nuc <dir with Ren70/ and Ren70-<TEST>-<case>/ pyomo-sem records> \\
        --out data/results/trial-1
    python3 scripts/compare_trial.py --trial data/trials/batch-c.json \\
        --nuc <pyomo-sem records> --nuc-base <folder with the base's results.csv> \\
        --out data/results/batch-c          # NUC answers alone (no --gpu)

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
GAP_LIMIT = 1e-4  # a time-limited NUC answer counts below this gap
MIX_THRESHOLDS = ROOT / "config" / "mix-thresholds.json"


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
    # Candidate checks: (a) the worst row of every group, not only the hourly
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
    """Total cost: the solve's own objective (every cost at the case's own prices), in $. A pathway step's
    objective leaves out the yearly charges of what earlier steps built (fixed, so not in the LP); they
    are added here, as the report's CarriedCost line adds them, so the judged total matches the card's."""
    rec = json.loads((d / "run-record.json").read_text())
    obj = (rec.get("result") or {}).get("objective")
    carried = ((rec.get("test") or {}).get("pathway_log") or {}).get("carried_cost_dollars")
    return obj + float(carried) if obj is not None and carried else obj


def nuc_status(d: Path) -> dict:
    """How the NUC solve ended: Optimal, or stopped at its time limit and accepted (gap under
    1e-4 and every hourly balance within 1 MW). counts: the answer may be used."""
    r = json.loads((d / "run-record.json").read_text()).get("result") or {}
    gap = r.get("gap_at_time_limit")
    accepted = bool(r.get("time_limited_accepted")) and gap is not None and gap < GAP_LIMIT
    # HiGHS's final check after postsolve just over its allowance (under twice it), HiPO's gap within 1e-4
    fc = r.get("final_check") or {}
    fc_ok = (bool(r.get("final_check_accepted")) and fc.get("hipo_gap") is not None and fc["hipo_gap"] < GAP_LIMIT
             and fc.get("allowance") is not None and fc["allowance"] < fc.get("violation", 0) < 2 * fc["allowance"])
    return {"status": r.get("model_status"), "time_limited_accepted": r.get("time_limited_accepted"),
            "gap_at_time_limit": gap,
            "final_check_accepted": fc_ok, "final_check": fc or None, "accepted_as": r.get("accepted_as") if fc_ok else None,
            "hourly_balance_worst_mw": (r.get("hourly_balance") or {}).get("worst_mw"),
            "counts": r.get("model_status") == "Optimal" or accepted or fc_ok}


def nuc_checks(d: Path, run_id=None, base_check: dict | None = None) -> dict:
    """The checks on a NUC answer used on its own: it counts (Optimal, or
    time-limited and accepted under a 1e-4 gap) and every hourly balance is within 1 MW, from
    run_sem.py's own check. base_check: evidence stated in the batch file for a base solved before
    run_sem.py recorded the 1 MW check; it stands in for the missing record and is carried along."""
    rec = json.loads((d / "run-record.json").read_text())
    st = nuc_status(d)
    hb = (rec.get("result") or {}).get("hourly_balance")
    out = {"run_id": run_id or d.name, "status": st["status"], "optimal": st["counts"],
           "time_limited_accepted": st["time_limited_accepted"], "gap_at_time_limit": st["gap_at_time_limit"],
           "model_commit": rec.get("model_commit"),
           "highs_build": ((rec.get("solver") or {}).get("build") or {}).get("built_in_run"),
           "summary": f"NUC answer: {st['status']}"}
    if hb is not None:
        out.update(hourly_balance_worst_mw=round(hb["worst_mw"], 6), within_1mw=bool(hb["within_1mw"]),
                   one_mw_basis="run_sem.py's check on this answer")
    elif base_check:
        out.update(hourly_balance_worst_mw=None, within_1mw=True, one_mw_basis=base_check["evidence"])
    else:
        out.update(hourly_balance_worst_mw=None, within_1mw=False,
                   one_mw_basis="no 1 MW check recorded (solved before run_sem.py recorded it)")
    return out


def nuc_agreement(gpu: dict, nuc: dict, gpu_obj: float | None = None, nuc_obj: float | None = None) -> dict:
    """A GPU answer against its NUC re-check: total cost (each
    solve's objective) within 0.1%. The reporting view's annual cost is given for information; the
    earlier rule on CSIRO's 46 gated rows is superseded and not applied."""
    g, n = gpu[("annual_cost", "Total", VIEW)], nuc[("annual_cost", "Total", VIEW)]
    rel = (g - n) / n
    trel = (gpu_obj - nuc_obj) / nuc_obj if gpu_obj and nuc_obj else None
    return {"annual_cost_rel_diff": round(rel, 7), "total_cost_rel_diff": None if trel is None else round(trel, 8),
            "total_cost_within_0_1pct": trel is not None and abs(trel) <= COST_AGREE,
            "agrees": trel is not None and abs(trel) <= COST_AGREE}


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


def fixed_mix_thresholds(path: Path = MIX_THRESHOLDS) -> dict[str, float]:
    return {k: float(v) for k, v in json.loads(path.read_text())["thresholds_pp"].items()}


def judge(trial: dict, gpu: Path | None, nuc: Path, nuc_base: Path, records: Path, tests: dict,
          test_file_version: str, thresholds: dict[str, float]) -> dict:
    """The batch's results.json, as a dict."""
    scen = trial["scenario"]
    nuc_info = trial.get("nuc") or {}
    run_id = nuc_info.get("run_id")
    base_check = nuc_info.get("base_check")

    def has(d: Path | None) -> bool:
        return d is not None and (d / "results.csv").exists() and (d / "run-record.json").exists()

    def agreement(gdir: Path, ndir: Path) -> dict | None:
        if not (has(ndir) and has(gdir)):
            return None
        ag = nuc_agreement(load(gdir / "results.csv"), load(ndir / "results.csv"), objective(gdir), objective(ndir))
        st = nuc_status(ndir)
        ag["nuc_status"] = st
        ag["agrees"] = ag["agrees"] and st["counts"]
        return ag

    gbase_dir = gpu / "base" if gpu else None
    gbase = summary(load(gbase_dir / "results.csv")) if has(gbase_dir) else None
    gbase_obj = objective(gbase_dir) if gbase else None
    base_checks = gpu_checks(gbase_dir) if gbase else None
    nbase = summary(load(nuc_base / "results.csv")) if has(nuc_base) else None
    nbase_obj = objective(nuc_base) if nbase else None
    nbase_checks = nuc_checks(nuc_base, nuc_info.get("base_run_id"), base_check) if nbase else None
    base_ag = agreement(gbase_dir, nuc_base) if gbase else None
    out = {"trial": trial.get("_name"), "scenario": scen, "pass_test": trial["pass_test"],
           "input_checks": ig.__doc__.strip(),
           "base": {"gpu": gbase, "total_cost_musd": round(gbase_obj / 1e6, 3) if gbase_obj else None,
                    "gpu_checks": base_checks, "nuc": nbase,
                    "nuc_total_cost_musd": round(nbase_obj / 1e6, 3) if nbase_obj else None,
                    "nuc_checks": nbase_checks, "nuc_agreement": base_ag},
           "assumptions": []}
    if base_check:
        out["base"]["nuc_base_check"] = base_check
    if trial.get("builders"):  # the builders workflow's result for these cases
        out["builders"] = trial["builders"]

    # Mix thresholds: fixed at trial batch 1's values (R5, 15 December 2026); the gaps this batch's
    # GPU and NUC pairs show are reported beside them for information.
    pairs = []
    if base_ag and base_ag["agrees"]:
        pairs.append((gbase["generation_share_pct"], nbase["generation_share_pct"]))
    if gpu:
        for nd in sorted(nuc.glob(f"{scen}-*")):
            gd = gpu / nd.name[len(scen) + 1:]
            ag = agreement(gd, nd)
            if ag and ag["agrees"]:
                pairs.append((summary(load(gd / "results.csv"))["generation_share_pct"],
                              summary(load(nd / "results.csv"))["generation_share_pct"]))
    out["mix_thresholds"] = dict(thresholds)
    out["mix_thresholds_from"] = "fixed at trial batch 1's values (config/mix-thresholds.json): the largest generation share gap per technology between GPU and NUC answers that agree on cost, percentage points"
    if pairs:
        out["mix_gaps_seen"] = {"pairs": len(pairs), "gaps_pp": ig.mix_thresholds(pairs)}

    flat = []  # every case, for the NUC sample rule and the biggest movers
    for asm in trial["assumptions"]:
        t = asm["test"]
        entry = {"test": t, "name": asm["name"], "cases": []}
        sample = asm.get("nuc_sample")
        ag = agreement(gpu / f"{t}-{sample}", nuc / f"{scen}-{t}-{sample}") if gpu and sample else None
        if ag:
            nsum = summary(load(nuc / f"{scen}-{t}-{sample}" / "results.csv"))
            entry["nuc_sample"] = {"case": sample, "nuc": nsum, "nuc_change": change(nsum, nbase) if nbase else None,
                                   "agreement": ag, "gpu_checks": gpu_checks(gpu / f"{t}-{sample}")}
        else:
            entry["nuc_sample"] = {"case": sample, "status": "not solved" if sample else "none"}
        for end, case in [("low", asm.get("low")), ("high", asm.get("high"))] + [("extra", x) for x in asm.get("extra", [])]:
            if not case:
                continue
            gdir = gpu / f"{t}-{case}" if gpu else None
            ndir = nuc / f"{scen}-{t}-{case}"
            if has(gdir):
                src, adir, base_sum, base_obj = "gpu", gdir, gbase, gbase_obj
                chk = gpu_checks(gdir)
            elif has(ndir):
                src, adir, base_sum, base_obj = "nuc", ndir, nbase, nbase_obj
                chk = nuc_checks(ndir, run_id)
            else:
                entry["cases"].append({"end": end, "case": case, "status": "not yet solved"})
                continue
            if base_sum is None:
                entry["cases"].append({"end": end, "case": case, "status": f"no {src.upper()} base solve"})
                continue
            s = summary(load(adir / "results.csv"))
            obj = objective(adir)
            rel = (obj - base_obj) / base_obj if obj and base_obj else None
            ch = change(s, base_sum)
            ch["total_cost_musd"] = round((obj - base_obj) / 1e6, 3) if rel is not None else None
            ch["total_cost_pct"] = round(100 * rel, 4) if rel is not None else None
            file_case = tests.get(t, {}).get("cases", {}).get(case)
            intent = (file_case or {}).get("intent")
            rec = load_record(records, scen, t, case)
            run = json.loads((adir / "run-record.json").read_text())
            gate, held = ig.judge(intent, rec, rel, run.get("test"), file_case)
            trace = {"test_id": f"{t}/{case}", "test_file_version": test_file_version,
                     "model_version": run.get("model_commit"),
                     "run_test_file_sha256": ((run.get("test") or {}).get("file") or {}).get("sha256"),
                     f"{src}_run": chk["run_id"]}
            c = {"end": end, "case": case, "answer_from": src, "result": s,
                 "total_cost_musd": round(obj / 1e6, 3) if obj else None,
                 "change_vs_base": ch, "checks": chk,
                 "intent": {k: intent[k] for k in ("label", "expected_cost", "rule", "kinds")} if intent else None,
                 "change_record": record_for_site(rec), "gate": gate, "held_reason": held or None,
                 "trace": trace, "mix": ig.mix_statement(ch["generation_share_pp"], thresholds), "nuc_check": None}
            cw = (file_case or {}).get("compare_with")
            if cw:  # also measured from another case of the same test (C14: the final Step Change)
                cdir = (gpu / f"{t}-{cw}") if src == "gpu" else (nuc / f"{scen}-{t}-{cw}")
                if has(cdir):
                    cs, cobj = summary(load(cdir / "results.csv")), objective(cdir)
                    cc = change(s, cs)
                    cc["total_cost_musd"] = round((obj - cobj) / 1e6, 3) if obj and cobj else None
                    cc["total_cost_pct"] = round(100 * (obj - cobj) / cobj, 4) if obj and cobj else None
                    c["change_vs_compare_with"] = {"case": cw, **cc}
                else:
                    c["change_vs_compare_with"] = {"case": cw, "status": "not yet solved"}
            if src == "gpu":
                c["gpu"], c["gpu_checks"] = s, chk
                own = agreement(gdir, ndir)
                if own:
                    c["nuc_check"] = {"agreement": own}
            entry["cases"].append(c)
            flat.append({"id": f"{t} {case}", "kinds": (intent or {}).get("kinds", []),
                         "expected_cost": (intent or {}).get("expected_cost"), "gate": gate,
                         "cost_change_rel": rel, "nuc_checked": src == "nuc" or c["nuc_check"] is not None, "ref": c})
        out["assumptions"].append(entry)

    # Rule 4 (GPU answers): the NUC sample, and what each case still waits for. A NUC answer
    # is its own NUC check.
    need = ig.nuc_sample(flat)
    movers = ig.biggest_movers(flat)
    done = [f for f in flat if f["ref"]["answer_from"] == "gpu" and f["ref"]["nuc_check"]]
    all_agree = bool(done) and all(f["ref"]["nuc_check"]["agreement"]["agrees"] for f in done) \
        and bool(base_ag and base_ag["agrees"])
    for f in flat:
        c = f["ref"]
        chk = c["checks"]
        why = need.get(f["id"], [])
        if c["answer_from"] == "nuc":
            base_ok = bool(nbase_checks and nbase_checks["optimal"] and nbase_checks["within_1mw"])
            c["nuc_check"] = {"needed": bool(why), "why": why, "done": True, "answer_is_nuc": True}
            if not (chk["optimal"] and chk["within_1mw"]):
                c["passes"], c["publish"] = False, "no: " + ("the NUC answer does not count" if not chk["optimal"]
                                                            else "the 1 MW check failed or is missing")
            elif not base_ok:
                c["passes"], c["publish"] = False, "no: the NUC base fails its checks"
            elif c["gate"] == "held":
                c["passes"], c["publish"] = False, "held"
            else:
                c["passes"], c["publish"] = True, "yes"
        else:
            solved = chk["optimal"] and chk["within_1mw"] and base_checks["within_1mw"]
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
            elif (why and own_ok is None) or not all_agree:
                c["passes"], c["publish"] = False, "waiting for the NUC sample"
            else:
                c["passes"], c["publish"] = True, "yes"
        c["biggest_mover"] = f["id"] in movers
    out["nuc_sample"] = {f["id"]: {"why": need.get(f["id"], []), "done": f["ref"]["nuc_check"]["done"]}
                         for f in flat if need.get(f["id"])}
    out["for_review"] = {"held": [{"case": f["id"], "why": f["ref"]["held_reason"]} for f in flat if f["gate"] == "held"],
                        "not_passing": [{"case": f["id"], "publish": f["ref"]["publish"]} for f in flat
                                        if f["ref"]["publish"] not in ("yes", "held")],
                        "biggest_movers": [{"case": m, "total_cost_pct": next(f["ref"]["change_vs_base"]["total_cost_pct"]
                                                                              for f in flat if f["id"] == m)} for m in movers]}
    return out


def summary_md(out: dict) -> str:
    scen, b = out["scenario"], out["base"]
    lines = [f"# Batch results: {out['trial']}, from {scen}", ""]
    if b.get("gpu"):
        lines += [f"Base (GPU): total cost {b['total_cost_musd']:,.1f} $m a year (the solve's objective); "
                  f"{b['gpu']['annual_cost_musd']:,.1f} $m and {b['gpu']['average_cost_per_mwh']:.2f} $/MWh in the SEM reporting view; "
                  f"hourly balance worst {b['gpu_checks']['hourly_balance_worst_mw']} MW.", ""]
    if b.get("nuc"):
        nc = b["nuc_checks"]
        lines += [f"Base (NUC): total cost {b['nuc_total_cost_musd']:,.1f} $m a year; {b['nuc']['average_cost_per_mwh']:.2f} $/MWh "
                  f"in the SEM reporting view; {nc['status']}; 1 MW: {'pass' if nc['within_1mw'] else 'FAIL'} ({nc['one_mw_basis']}).", ""]
    lines += ["| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for e in out["assumptions"]:
        for c in e["cases"]:
            if "result" not in c:
                lines.append(f"| {e['name']} | {c['case']} | | | | | | | | {c['status']} |")
                continue
            ch, nc = c["change_vs_base"], c["nuc_check"]
            if c["answer_from"] == "nuc":
                ntxt = "the answer is the NUC's"
            else:
                ag = nc.get("agreement")
                ntxt = (("agrees" if ag["agrees"] else "DISAGREES") + (f" ({ag['total_cost_rel_diff'] * 100:+.4f}%)" if ag.get("total_cost_rel_diff") is not None else "")
                        if ag else ("needed: " + "; ".join(nc["why"]) if nc["needed"] else "covered by the batch"))
            tc = "" if ch["total_cost_musd"] is None else f"{ch['total_cost_musd']:+,.0f}"
            tp = "" if ch["total_cost_pct"] is None else f"{ch['total_cost_pct']:+.2f}"
            lines.append(f"| {e['name']} | {c['case']} | {c['answer_from'].upper()} | {tc} | {tp} | "
                         f"{(c['intent'] or {}).get('expected_cost', '?')} | {c['gate']} | {c['checks'].get('hourly_balance_worst_mw')} | "
                         f"{ntxt} | {c['publish']} |")
    measured = [(e, c) for e in out["assumptions"] for c in e["cases"] if c.get("change_vs_compare_with")]
    if measured:
        lines += ["", "Measured from another case of the same test (the like-for-like comparison its test file names):", ""]
        for e, c in measured:
            m = c["change_vs_compare_with"]
            if m.get("total_cost_pct") is None:
                lines.append(f"- {e['test']} {c['case']} against {e['test']} {m['case']}: {m.get('status', 'no total cost')}.")
            else:
                lines.append(f"- {e['test']} {c['case']} against {e['test']} {m['case']}: total cost {m['total_cost_musd']:+,.0f} $m a year "
                             f"({m['total_cost_pct']:+.2f}%).")
    lines += ["", "## For review", ""]
    held = out["for_review"]["held"]
    lines += [f"- Held: {h['case']}: " + "; ".join(h["why"]) for h in held] or ["- Held: none."]
    lines += [f"- Not passing: {n['case']}: {n['publish']}" for n in out["for_review"]["not_passing"]]
    lines += ["- Biggest movers: " + ", ".join(f"{m['case']} ({m['total_cost_pct']:+.2f}%)" for m in out["for_review"]["biggest_movers"])]
    lines += ["", "## Label and change record", ""]
    for e in out["assumptions"]:
        for c in e["cases"]:
            if "result" not in c:
                continue
            it, rec = c["intent"] or {}, c["change_record"] or {}
            lines += [f"**{e['test']} {c['case']}** (test {c['trace']['test_id']}, test file {c['trace']['test_file_version'][:10]}, "
                      f"model {str(c['trace']['model_version'])[:10]})", "",
                      f"- Label: {it.get('label', '(none)')} Expected cost: {it.get('expected_cost', '?')}.",
                      "- Record: " + ("; ".join(f"{x['text']} [{x['kind_name']}]" for x in rec.get("items", [])) or "nothing changed"),
                      "- Built model: " + "; ".join(rec.get("model_plain", ["not compared"])),
                      f"- Mix: {c['mix']['text']}.", ""]
    lines += ["Mix thresholds (fixed at trial batch 1's values, points): "
              + ", ".join(f"{k} {v}" for k, v in out["mix_thresholds"].items()) + ".", ""]
    lines += ["Generation share change against the base, percentage points:", "",
              "| Assumption | Case | " + " | ".join(GROUPS) + " |", "| --- | --- |" + " --- |" * len(GROUPS)]
    for e in out["assumptions"]:
        for c in e["cases"]:
            if "result" in c:
                sh = c["change_vs_base"]["generation_share_pp"]
                lines.append(f"| {e['name']} | {c['case']} | " + " | ".join(f"{sh[g]:+.2f}" for g in GROUPS) + " |")
    checks = [("base", b.get("nuc_agreement"))] + [(f"{e['test']} {c['case']}", (c["nuc_check"] or {}).get("agreement"))
                                                   for e in out["assumptions"] for c in e["cases"]
                                                   if c.get("answer_from") == "gpu" and (c["nuc_check"] or {}).get("agreement")]
    if any(ag for _, ag in checks):
        lines += ["", "NUC re-checks against the GPU answers:", "",
                  "| Case | Total cost GPU vs NUC | Reporting-view cost (information) | NUC ended | Agrees |",
                  "| --- | --- | --- | --- | --- |"]
        for name, ag in checks:
            if not ag:
                lines.append(f"| {name} | not yet | | | |")
                continue
            st = ag["nuc_status"]
            ended = st["status"] + (f", accepted at gap {st['gap_at_time_limit']:.1e}" if st.get("time_limited_accepted") else "")
            if st.get("final_check_accepted"):
                fc = st["final_check"]
                ended += f", accepted: final check just over ({fc['violation']:.1f} against HiGHS's {fc['allowance']:g})"
            tr = "missing" if ag["total_cost_rel_diff"] is None else f"{ag['total_cost_rel_diff'] * 100:+.4f}%"
            lines.append(f"| {name} | {tr} | {ag['annual_cost_rel_diff'] * 100:+.4f}% | {ended} | {'yes' if ag['agrees'] else 'NO'} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--trial", required=True, type=Path)
    ap.add_argument("--gpu", type=Path, help="GPU run records (base/ and <TEST>-<case>/); without it every case is judged on its NUC answer")
    ap.add_argument("--nuc", required=True, type=Path)
    ap.add_argument("--nuc-base", type=Path, help="folder with the NUC base solve (default <nuc>/<scenario>)")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--records", type=Path, help="change records (default <out>/records)")
    ap.add_argument("--tests-file", type=Path, default=ROOT / "data" / "assumptions" / "test-scenarios.json")
    ap.add_argument("--mix-thresholds", type=Path, default=MIX_THRESHOLDS)
    a = ap.parse_args()
    trial = json.loads(a.trial.read_text())
    trial["_name"] = a.trial.name
    tests = json.loads(a.tests_file.read_text())["tests"]
    out = judge(trial, a.gpu, a.nuc, a.nuc_base or a.nuc / trial["scenario"], a.records or a.out / "records", tests,
                change_record.git_blob(a.tests_file), fixed_mix_thresholds(a.mix_thresholds))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "results.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    md = summary_md(out)
    (a.out / "summary.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
