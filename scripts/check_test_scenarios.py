"""Dry-run check of the both-ways test cases in data/assumptions/test-scenarios.json. No solves.

For every case: is it run-ready, does each change select keys that exist and set at least one
value, and (with --build) does the model build with the case applied: with linopy, the production
builder, or with Pyomo, which also checks that the built instance holds every value the case set. Each build runs in
its own process, so its time and peak memory are its own. Writes <out>/dry-run-<builder>.csv
and .md (dry-run-data.* without --build).

    PATH=/opt/gdx:$PATH python3 scripts/check_test_scenarios.py --gdx <DataUpLoad2050.gdx> \\
        --scenario Ren70 --out models/pyomo/checks/test-scenarios [--build [--builder linopy|pyomo]] [--workers 2]
        [--only C05,C08]
"""
from __future__ import annotations

import argparse
import csv
import json
import resource
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models" / "pyomo"))


def peak_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def trace_label(tl) -> str:
    """The trace file(s) a case used: one, or one per weather year (change T4)."""
    tl = tl if isinstance(tl, list) else [tl]
    return "; ".join(f"{t['file']} sha256 {t['sha256'][:12]}" for t in tl if t)


def build_linopy(gdx: str, scenario: str, test: str, case: str, tests_file: str | None) -> dict:
    """In a child process: read the inputs, apply the case, build the linopy model (the production
    builder). Rows and columns are counted as the LP will hold them."""
    import inputs
    import overrides
    sys.path.insert(0, str(ROOT / "models" / "linopy"))
    import sem_linopy
    sv, raw, prov = inputs.load_gdx(gdx)
    c = None
    if test != "base":
        c = overrides.get_case(overrides.load(tests_file), test, case)
        sv = overrides.apply_scalars(c, sv)
    t = time.time()
    m, pd_ = sem_linopy.build(sv, raw, scenario, case=c)
    rec = {"test": test, "case": case, "build_seconds": round(time.time() - t, 1), "variables": int(m.nvars),
           "constraints": int(m.ncons), "peak_mem_mb": round(peak_mb())}
    if c is not None and c.get("model_log") is not None:
        rec["model_log"] = c["model_log"]
    if c is not None and c.get("traces_log"):
        rec["traces"] = trace_label(c['traces_log'])
    return rec


def build_one(gdx: str, scenario: str, test: str, case: str, tests_file: str | None) -> dict:
    """In a child process: read the inputs, apply the case, build the Pyomo instance."""
    import inputs
    import overrides
    import SEModel2050GenCost_pyomo as sem
    from pyomo.environ import Constraint
    t0 = time.time()
    sv, raw, prov = inputs.load_gdx(gdx)
    t_read = time.time() - t0
    rec = {"test": test, "case": case}
    if test != "base":
        c = overrides.get_case(overrides.load(tests_file), test, case)
        sv = overrides.apply_scalars(c, sv)
    else:
        c = None
    t = time.time()
    model = sem.build_abstract_model(sv)
    instance, pd_ = sem.create_scenario_instance(model, raw, scenario, case=c, sv=sv)
    build_s = time.time() - t
    if c is not None:  # every value the case set must be what the built instance holds
        from pyomo.environ import value
        names = {e["param"] for e in c["log"] if "param" in e}
        names |= {n for e in c["log"] for n in e.get("recomputed", [])}
        if c.get("traces_log"):  # change T3: the instance holds the step's traces and dt
            names |= {"ElecDemand", "VREprofile", "HydroChar", "PeakDemand", "dt"}
            rec["traces"] = trace_label(c['traces_log'])
        worst = 0.0
        for n in names:
            comp = getattr(instance, n)
            data = {(): sv[n]} if n in sv and not comp.is_indexed() else pd_[n]
            for k, v in data.items():
                got = value(comp) if k == () else (value(comp[k]) if k in comp else None)
                if got is not None:
                    worst = max(worst, abs(got - v) / max(1.0, abs(v)))
        rec["instance_matches_data"] = worst < 1e-12
        rec["params_checked"] = sorted(names)
        if c.get("model_log") is not None:
            rec["model_log"] = c["model_log"]
    rec.update({"read_seconds": round(t_read, 1), "build_seconds": round(build_s, 1),
                "variables": instance.nvariables(),
                "constraints": sum(1 for _ in instance.component_data_objects(Constraint, active=True)),
                "allowed_fuel_regions": len(instance.AllowFuelMap),
                "peak_mem_mb": round(peak_mb())})
    return rec


def validate(raw: dict, sv: dict, scenario: str, tests: dict) -> list[dict]:
    """Apply every run-ready case to the data (no instance) and check each change set values."""
    import overrides
    import SEModel2050GenCost_pyomo as sem
    rows = []
    for tid, t in tests["tests"].items():
        for name in t["cases"]:
            c = overrides.get_case(tests, tid, name)
            row = {"test": tid, "assumption": t["assumption"], "case": name, "label": c["label"],
                   "run_ready": overrides.run_ready(c),
                   "requires": ("report only, no solve: " + c["report_only"]) if c.get("report_only")
                   else "; ".join(c.get("requires", []))}
            if row["run_ready"]:
                try:
                    sv2 = overrides.apply_scalars(c, sv)
                    sem.scenario_param_data(raw, scenario, case=c, sv=sv2)
                    sets = [e.get("values_set") for e in c["log"] if "values_set" in e]
                    row["changes"] = len(c.get("changes", []))
                    row["values_set"] = sum(sets)
                    empty = not (c.get("changes") or c.get("weather_year") or c.get("weather_years") or c.get("model") or c.get("traces") or c.get("regions") or c.get("demand") or c.get("pathway"))
                    if c.get("traces_log"):
                        row["traces"] = trace_label(c['traces_log'])
                    row["data_check"] = "fail: a change set nothing" if (sets and min(sets) == 0) or empty else "pass"
                except (overrides.CaseError, ValueError) as e:  # traces.TraceError is a ValueError
                    row["data_check"] = f"fail: {e}"
            rows.append(row)
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gdx", required=True)
    ap.add_argument("--scenario", default="Ren70")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tests-file")
    ap.add_argument("--build", action="store_true", help="also build each run-ready case's model")
    ap.add_argument("--builder", choices=["linopy", "pyomo"], default="linopy",
                    help="linopy (production; counts the LP's rows and columns) or pyomo (the check; also "
                         "confirms the instance holds every value the case set)")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--only", help="comma-separated test ids")
    ap.add_argument("--child", nargs=2, metavar=("TEST", "CASE"), help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.child:
        fn = build_linopy if args.builder == "linopy" else build_one
        print(json.dumps(fn(args.gdx, args.scenario, *args.child, args.tests_file)))
        return 0

    import inputs
    import overrides
    tests = overrides.load(args.tests_file)
    if args.only:
        keep = set(args.only.split(","))
        tests["tests"] = {k: v for k, v in tests["tests"].items() if k in keep}
    sv, raw, prov = inputs.load_gdx(args.gdx)
    rows = validate(raw, sv, args.scenario, tests)

    if args.build:
        jobs = [("base", "")] + [(r["test"], r["case"]) for r in rows if r["run_ready"] and r.get("data_check") == "pass"]

        def run(job):
            cmd = [sys.executable, __file__, "--gdx", args.gdx, "--scenario", args.scenario, "--out", str(args.out),
                   "--builder", args.builder, "--child", job[0], job[1] or "-"]
            if args.tests_file:
                cmd += ["--tests-file", args.tests_file]
            p = subprocess.run(cmd, capture_output=True, text=True)
            if p.returncode != 0:
                return {"test": job[0], "case": job[1], "build": "fail: " + p.stderr.strip().splitlines()[-1][:300]}
            rec = json.loads(p.stdout.strip().splitlines()[-1])
            rec["build"] = "pass" if rec.get("instance_matches_data", True) else "fail: the instance differs from the data"
            print(f"{job[0]} {job[1]}: built in {rec['build_seconds']} s, {rec['variables']:,} variables, "
                  f"{rec['constraints']:,} constraints, peak {rec['peak_mem_mb']:,} MB", flush=True)
            return rec

        with ThreadPoolExecutor(args.workers) as ex:
            built = list(ex.map(run, jobs))
        base = built[0]
        by = {(b["test"], b["case"]): b for b in built[1:]}
        for r in rows:
            b = by.get((r["test"], r["case"]))
            if b:
                r["build"] = b["build"]
                for k in ("build_seconds", "variables", "constraints", "peak_mem_mb", "instance_matches_data",
                          "allowed_fuel_regions", "model_log", "traces"):
                    if k in b:
                        r[k] = b[k]
                if "variables" in b and "variables" in base:
                    r["variables_vs_base"] = b["variables"] - base["variables"]
                    r["constraints_vs_base"] = b["constraints"] - base["constraints"]
        base_row = {"test": "base", "case": "", "label": f"{args.scenario} with no test applied", "run_ready": True,
                    **{k: base.get(k) for k in ("build", "build_seconds", "variables", "constraints",
                                                "allowed_fuel_regions", "peak_mem_mb")}}
        rows.insert(0, base_row)

    args.out.mkdir(parents=True, exist_ok=True)
    cols = ["test", "assumption", "case", "label", "run_ready", "requires", "changes", "values_set", "data_check",
            "build", "instance_matches_data", "build_seconds", "variables", "constraints", "variables_vs_base", "constraints_vs_base", "allowed_fuel_regions", "model_log", "traces", "peak_mem_mb"]
    with open(args.out / f"dry-run-{args.builder if args.build else 'data'}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    cases = [r for r in rows if r["test"] != "base"]
    ready = [r for r in cases if r["run_ready"]]
    ok = [r for r in ready if r.get("data_check") == "pass" and (not args.build or r.get("build") == "pass")]
    meta = {"scenario": args.scenario, "inputs": prov, "tests_file": tests["_file"], "built": args.build,
            "builder": args.builder if args.build else None,
            "cases": len(cases), "run_ready": len(ready), "passed": len(ok)}
    lines = [f"# Dry run of the test cases ({args.scenario}, {args.builder if args.build else 'data only'}, no solves)", "",
             f"```\n{json.dumps(meta, indent=1)}\n```", "",
             "| Test | Case | Run-ready | Data check | Build | Build s | Variables vs base | Active constraints vs base | Allowed fuel-region pairs | Peak MB |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        lines.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            r["test"], r["case"] or "-", "yes" if r["run_ready"] else "needs: " + r.get("requires", ""),
            r.get("data_check", ""), r.get("build", ""), r.get("build_seconds", ""),
            r.get("variables_vs_base", r.get("variables", "")), r.get("constraints_vs_base", r.get("constraints", "")),
            r.get("allowed_fuel_regions", ""), r.get("peak_mem_mb", "")))
    (args.out / f"dry-run-{args.builder if args.build else 'data'}.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(meta))
    return 0 if len(ok) == len(ready) else 1


if __name__ == "__main__":
    sys.exit(main())
