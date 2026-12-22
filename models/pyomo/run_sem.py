#!/usr/bin/env python3
"""Build and solve one SEM 2026-27 scenario with linopy or Pyomo and HiGHS or cuOpt, and write its results.

    python3 models/pyomo/run_sem.py --gdx <DataUpLoad2050.gdx> --scenario Ren70 --out runs/output/pyomo-Ren70
    python3 models/pyomo/run_sem.py --gdx <DataUpLoad2050.gdx> --scenario Ren70 --out runs/output/cuopt-Ren70 \
        --solver cuopt --tol 1e-6          # on a CUDA GPU, in memory (see below)

Steps, each timed in the run record:
  1. read the inputs from CSIRO's DataUpLoad2050.gdx (inputs.py, gdxdump from GAMS-dev/gdx, MIT);
  2. build the scenario's model: with the linopy port (models/linopy/sem_linopy.py, the default
     builder since 13 December 2026, about 3 s), or with --builder pyomo the Pyomo instance
     (SEModel2050GenCost_pyomo.py, about 30 s), kept as a check that both build the same LP
     (scripts/check_builders.py);
  3. write it as an LP file (linopy's x<label>/c<label> names, mapped back to GAMS's names for the
     report; Pyomo's writer gives GAMS-style names), then free the model;
  4. read the LP into HiGHS and solve (by default HiPO, no crossover, 1e-4, presolve_rule_off 4096,
     1 thread, as the reference runs that passed; see README);
  5. report the scenario the way the GAMS model does (report.py), and convert and compare it
     with scripts/sem_results.py and scripts/compare_results.py; write quantities.csv beside
     results.csv (capacity, storage power and energy, and generation by technology and region,
     transmission by link; units in the header, no costs).

With --split-dense BLOCK (linopy builder only), step 3 writes the split formulation instead, as MPS:
models/linopy/speed_variants.py's exact reformulation, in which each dense column (a capacity in every
period's rows) gets a copy per block of BLOCK periods and each dense row (an annual sum) a partial sum
per block. The optimum is the same and every original column keeps its x<label> name, so step 5 is
unchanged; scripts/check_split.py checks a case's split LP against its linopy LP entry for entry. The
sweeps (data/sweeps/) use it with BLOCK 60.

Writing a file and freeing Pyomo before the solve keeps peak memory to the larger of the
two, not their sum (nem2050 change E5). The LP file is kept with --keep-lp, for
scripts/compare_lp.py.

With --solver cuopt (or highs-mem), steps 3 and 4 are instead: compile the instance to arrays in
memory (standard_form.py, Pyomo's LinearStandardFormCompiler), hand them to NVIDIA cuOpt on the GPU
(cuopt_solve.py) or to HiGHS (passModel), and check the solution's residuals against the same arrays
(scripts/check_feasibility.py, the feasibility gate). No LP or MPS file is written.

The run is safe to kill and retry: everything is written to a temporary folder next to
--out and moved into place in one rename at the end.

Run HiGHS with jemalloc preloaded (the Dockerfile does): see the repository README, "Memory".
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import platform
import resource
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))

DEFAULT_HIGHS = {
    "solver": "hipo",
    "run_crossover": "off",
    "ipm_optimality_tolerance": 1e-4,
    "presolve_rule_off": 4096,  # presolve aggregator off: it rebuilt dense rows and stalled HiPO
    "threads": 1,
    "hipo_block_size": 128,
}


def peak_mb() -> float:
    """Peak resident memory of this process and its finished children, in MB."""
    own = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    kids = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return max(own, kids) / 1024


def git_commit() -> str | None:
    if os.environ.get("NEM_MODEL_COMMIT"):  # a copy without .git, e.g. in a Modal container
        return os.environ["NEM_MODEL_COMMIT"]
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], check=True,
                              capture_output=True, text=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return None


def parse_option(s: str):
    k, _, v = s.partition("=")
    for cast in (int, float):
        try:
            return k, cast(v)
        except ValueError:
            pass
    return k, v


def finish(args, record, tmp, out, levels, pd_, sv, param_data, status_ok: bool) -> int:
    """Report the solution the way the GAMS model does, compare it with CSIRO's results, and move
    the run folder into place."""
    import report
    t = time.time()
    rep = report.compute(args.scenario, levels, pd_, sv)
    carried = ((record.get("test") or {}).get("pathway_log") or {}).get("carried_cost_dollars")
    if carried and rep.get("AverageCost"):  # C19's 2050 step (change T7): the 2035 step's builds still being paid for
        report.add_cost_item(rep, args.scenario, "CarriedCost", float(carried))
    report.write_dumps(tmp / "report", rep, param_data, sv)
    # slcoe: average cost as SEM reports it (the csiro_reporting view: annual cost at the reported fuel
    # prices, coal $4/GJ, over demand), from results.csv; None without an optimal solve.
    # average_cost_at_solve_prices: GAMS's AverageCost at the prices the solve used (coal 4.4 $/GJ,
    # A-series in the assumptions register), i.e. the cost items of the objective over demand. It sits
    # above slcoe by the ratio of objective to reported annual cost (about 1.0035 for Ren80, 1.026 for
    # Fossil97). Until 13 December 2026 this value was the record's slcoe.
    record["result"]["slcoe"] = None
    record["result"]["slcoe_view"] = "csiro_reporting"
    record["result"]["average_cost_at_solve_prices"] = next(iter(rep["AverageCost"].values()), None)
    if status_ok:
        subprocess.run([sys.executable, str(ROOT / "scripts/sem_results.py"), str(tmp / "report"), str(tmp / "results.csv")], check=True)
        # quantities.csv beside results.csv: capacity, storage (power and energy) and generation by
        # technology and region, and transmission by link, from the same levels; no costs (report.py).
        report.write_quantities(tmp / "quantities.csv", report.quantities(levels, pd_, sv))
        import csv
        with open(tmp / "results.csv", newline="") as f:
            for r in csv.DictReader(f):
                if r["table"] == "average_cost" and r["item"] == "Total" and r["view"] in ("csiro_reporting", "both"):
                    # "both": the two views agree (no coal in the mix), so sem_results.py writes one row.
                    record["result"]["slcoe"] = float(r["value"])
                    record["result"]["slcoe_csiro_reporting"] = float(r["value"])  # the same, kept for older readers
        checks = {}
        for view, suffix in (("csiro_reporting", ""), ("solved", "-solved")):
            subprocess.run([sys.executable, str(ROOT / "scripts/compare_results.py"), "--results", str(tmp / "results.csv"),
                            "--view", view, "--out", str(tmp / f"comparison{suffix}.csv"),
                            "--summary", str(tmp / f"comparison{suffix}.md")], check=False)
            md = (tmp / f"comparison{suffix}.md")
            if md.exists():
                line = next((x for x in md.read_text().splitlines() if x.startswith("Gated rows:")), None)
                checks[view] = line
        record["result"]["checks"] = checks
    record["stages"]["report"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}
    record["peak_mem_mb"] = round(peak_mb())
    if "stage_peak_mem_mb" in record:  # split stages: the run's peak is the largest stage's
        record["stage_peak_mem_mb"]["check"] = record["peak_mem_mb"]
        record["peak_mem_mb"] = max(v for v in record["stage_peak_mem_mb"].values() if v is not None)
    record["total_seconds"] = round(time.time() - record.pop("_t0"), 2)
    (tmp / "run-record.json").write_text(json.dumps(record, indent=2) + "\n")
    if out.exists():
        shutil.rmtree(out)
    tmp.rename(out)
    print(json.dumps(record, indent=2))
    return 0 if status_ok else 1


# For the GAMS check (gams-loadpoint): the rows whose duals SEM's reporting reads after its solve.
GAMS_DUAL_ROWS = {"ConElecDemandSupplyBalance"}


def write_gams_solution(raw: Path, out: Path, cols: dict, rows: dict) -> dict:
    """Copy HiGHS's raw solution file (write_solution_style 0), gzipped, with each column and each row in
    rows under its GAMS name. Names it can't map keep the LP's own (gams/loadpoint.py lists them as not
    loaded). Only the primal and dual sections are renamed; the basis section is copied as it is."""
    import gzip
    n = {"columns": 0, "columns_renamed": 0, "rows": 0, "rows_renamed": 0}
    phase, section, left = None, None, 0
    with open(raw) as f, gzip.open(out, "wt") as g:
        for line in f:
            if left:
                left -= 1
                name, sep, val = line.rstrip("\n").rpartition(" ")
                table = cols if section == "columns" else rows
                new = table.get(name)
                if phase == "primal":
                    n[section] += 1
                    n[section + "_renamed"] += new is not None
                g.write(f"{new or name} {val}\n" if sep else line)
                continue
            g.write(line)
            s = line.strip()
            if s == "# Primal solution values":
                phase = "primal"
            elif s == "# Dual solution values":
                phase = "dual"
            elif s.startswith("# Basis"):
                phase = None
            elif phase and (s.startswith("# Columns ") or s.startswith("# Rows ")):
                section, left = ("columns" if s.startswith("# Columns ") else "rows"), int(s.split()[-1])
    n["file"] = out.name
    n["bytes"] = out.stat().st_size
    return n


def case_inputs_for_gams(case: dict, pd_: dict, sv: dict) -> dict:
    """A case's inputs as SEM's GAMS model reads them, with the values our model used: every key a
    change touched, and, when a change touched the discount rate, a life or a build time, the annuity
    factors GAMS reads in their place (it works none out: they come pre-worked in DataUpLoad2050.gdx).
    unsupported lists what the GAMS check can't apply (model options, weather, traces)."""
    import overrides
    out = {"case": case.get("label"), "scalars": {}, "params": {}, "unsupported": []}
    for k in ("model", "weather_year", "weather_years", "traces", "regions", "demand", "pathway"):
        if case.get(k):
            out["unsupported"].append(k)
    conv = False
    for ch in case.get("changes", []):
        if "scalar" in ch:
            out["scalars"][ch["scalar"]] = float(sv[ch["scalar"]])
            conv |= ch["scalar"] in overrides.CONVERSION_INPUTS
        elif "param" in ch:
            p = ch["param"]
            conv |= p in overrides.CONVERSION_INPUTS
            keys = overrides._keys(p, pd_[p], ch["index"])
            out["params"].setdefault(p, {}).update({json.dumps(list(k) if isinstance(k, tuple) else [k]): float(pd_[p][k]) for k in keys})
        elif "rate_by_tech" in ch:
            conv = True  # a discount rate for each technology's annuity: the factors below carry it
        else:
            out["unsupported"].append(json.dumps(ch)[:80])
    if conv:
        for p in ("ElecConvCapCostConversion", "ElecStoCapCostConversion"):
            out["params"][p] = {json.dumps(list(k) if isinstance(k, tuple) else [k]): float(v) for k, v in pd_[p].items()}
        out["scalars"]["TxCapCostConversion"] = float(sv["TxCapCostConversion"])
    return out


# InertiaBuyCost: C07's bought inertia, which report.py adds to IBRCost (without it here the report
# left that cost out of the total, though the solve paid it).
WANTED = ("ElecConvCap(", "ElecStoCap(", "TxCap(", "ElecEnergyProd(", "HydroDischar(", "InertiaBuyCost(")
WANTED_FAMILIES = {w[:-1] for w in WANTED}


def _load_warm(args, sf):
    """--warm-start: the primal and dual values from an earlier --stage solve of the same arrays."""
    import numpy as np

    import inputs
    if args.warm_start is None:
        return None, None
    z = np.load(args.warm_start)
    x0 = z["x"]
    y0 = z["y"] if "y" in z.files else None
    if len(x0) != len(sf.c) or (y0 is not None and len(y0) != len(sf.row_lo)):
        raise SystemExit(f"--warm-start {args.warm_start}: {len(x0)} primal and "
                         f"{None if y0 is None else len(y0)} dual values, but the arrays have "
                         f"{len(sf.c)} columns and {len(sf.row_lo)} rows")
    info = {"file": args.warm_start.name, "sha256": inputs.sha256_of(args.warm_start), "primal_values": int(len(x0)),
            "dual_values": 0 if y0 is None else int(len(y0))}
    return (x0, y0), info


def _solve_arrays(args, record, sf, tmp, initial=None):
    """Solve the arrays with cuOpt or HiGHS; returns the primal values, the status and the dual
    values (cuOpt only; None otherwise)."""
    t = time.time()
    if args.solver == "cuopt":
        import cuopt_solve
        extra = dict(parse_option(s) for s in args.cuopt)
        record["solver"] = {"name": "cuOpt", "method": args.cuopt_method, "tolerance": args.tol,
                            "time_limit": args.time_limit, "extra": extra, "model_passed": "in memory (CSR arrays)"}
        try:
            import cuopt
            record["versions"]["cuopt"] = getattr(cuopt, "__version__", None)
        except ImportError as e:
            raise SystemExit(f"cuOpt is not installed: {e}")
        res = cuopt_solve.solve(sf, args.tol, args.cuopt_method, args.time_limit, extra, initial=initial)
    else:
        if initial is not None:
            raise SystemExit("--warm-start is for --solver cuopt")
        import standard_form
        options = dict(DEFAULT_HIGHS)
        options["time_limit"] = args.time_limit
        options.update(parse_option(s) for s in args.highs)
        record["solver"] = {"name": "HiGHS", "options": options, "model_passed": "in memory (passModel)"}
        res = standard_form.solve_highs(sf, options, str(tmp / "highs.log"))
    record["stages"]["solve"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}
    record["solve_seconds"] = round(time.time() - t, 2)
    x = res.pop("x")
    y = res.pop("y", None)
    status = res["status"]
    record["result"] = {
        "model_status": status,
        "objective_scaled": res["objective"],
        "objective": res["objective"] * args.obj_scale,
        "dual_objective_scaled": res["dual_objective"],
        "solver_detail": {k: v for k, v in res.items() if k not in ("objective", "dual_objective", "status", "params")},
    }
    record["solver"]["params"] = res["params"]
    return x, status, y


def _check_arrays(args, record, tmp, out, sf, x, status, pd_, sv, param_data) -> int:
    """Residuals on the same arrays, the feasibility gate, then the report and the 46 checks."""
    import numpy as np

    import standard_form
    t = time.time()
    label = f"cuopt-{args.cuopt_method}" if args.solver == "cuopt" else "highs-mem"
    resid = standard_form.residuals(sf, x, label=label)
    resid["solution_status"] = status
    (tmp / "residuals.json").write_text(json.dumps(resid, indent=1))
    subprocess.run([sys.executable, str(ROOT / "scripts/check_feasibility.py"), "--residuals", str(tmp / "residuals.json"),
                    "--out", str(tmp / "feasibility.json"), "--summary", str(tmp / "feasibility.md")],
                   check=True, stdout=subprocess.DEVNULL)
    feas = json.loads((tmp / "feasibility.json").read_text())[0]
    record["result"]["feasible"] = feas["feasible"]
    # The gated groups' largest misses (today only "hourly balance", 1 MW), so the run record and
    # the status page can say by how much a solution passed or missed the gate.
    record["result"]["gate"] = {g: {k: o.get(k) for k in ("worst", "max_abs_allowed", "pass", "at", "unit")}
                                for g, o in feas["groups"].items() if o.get("gate")}
    hb = feas["groups"].get("hourly balance") or {}
    record["result"]["hourly_worst_mw"] = hb.get("worst")
    record["result"]["largest_row_violation"] = resid["largest_row_violation"]
    record["result"]["largest_column_bound_violation"] = resid["largest_column_bound_violation"]
    record["stages"]["residuals"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}

    keep = np.flatnonzero(np.isin(sf.col_family, [i for i, f in enumerate(sf.col_families) if f in WANTED_FAMILIES]))
    levels = {sf.col_name(int(j)): float(x[j]) for j in keep}
    del sf, x
    gc.collect()
    return finish(args, record, tmp, out, levels, pd_, sv, param_data, status == "Optimal")


def _build_arrays(args, record, sv, param_data):
    import SEModel2050GenCost_pyomo as sem
    import standard_form
    t = time.time()
    model = sem.build_abstract_model(sv, obj_scale=args.obj_scale, split_fossil=args.split_fossil)
    instance, pd_ = sem.create_scenario_instance(model, param_data, args.scenario, case=args.case_def, sv=sv)
    record["stages"]["build"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}
    t = time.time()
    sf = standard_form.compile_instance(instance)
    record["stages"]["compile_arrays"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb()),
                                          "rows": sf.shape[0], "columns": sf.shape[1], "nonzeros": int(sf.A.nnz),
                                          "detail_seconds": sf.seconds}
    record["build_seconds"] = round(record["stages"]["build"]["seconds"] + record["stages"]["compile_arrays"]["seconds"], 2)
    return sf, pd_, instance, model


def run_arrays(args, record, tmp, out, sv, param_data) -> int:
    """--solver cuopt or highs-mem: the model goes to the solver as arrays, in memory.

    --stage all (default) does everything in this process. The split stages put the arrays in a
    file between processes, so a GPU only needs renting for the solve:
      build  read inputs, build, compile; write <arrays>/arrays.npz and build-record.json
      solve  read arrays.npz (no inputs, no Pyomo); solve; write solution.npy and solve-record.json
      check  read inputs, arrays.npz and solution.npy; residuals, gate, report, 46 checks; run record
    """
    import numpy as np

    import SEModel2050GenCost_pyomo as sem
    import standard_form
    stage = args.stage
    if stage == "all":
        sf, pd_, instance, model = _build_arrays(args, record, sv, param_data)
        x, status, _ = _solve_arrays(args, record, sf, tmp)
        del instance, model
        return _check_arrays(args, record, tmp, out, sf, x, status, pd_, sv, param_data)
    adir: Path = args.arrays
    adir.mkdir(parents=True, exist_ok=True)
    if stage == "variants":
        return run_variants_stage(args, record, tmp, adir, sv, param_data)
    if stage == "build":
        sf, pd_, instance, model = _build_arrays(args, record, sv, param_data)
        t = time.time()
        saved = sf.save(adir / "arrays.npz")
        record["stages"]["save_arrays"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb()),
                                           "bytes": saved["bytes"]}
        record["peak_mem_mb"] = round(peak_mb())
        record.pop("_t0", None)
        (adir / "build-record.json").write_text(json.dumps(record, indent=2) + "\n")
        shutil.rmtree(tmp, ignore_errors=True)
        print(json.dumps(record, indent=2))
        return 0
    # check: the build and solve records, then this stage's own
    build = json.loads((adir / "build-record.json").read_text())
    solve = json.loads((adir / "solve-record.json").read_text())
    for k in ("model_commit", "inputs", "build_seconds"):
        if k in build:
            record[k] = build[k]
    own = {f"{k}_check": v for k, v in record["stages"].items()}
    record["stages"] = {**build["stages"], **solve["stages"], **own}
    for k in ("solver", "result", "solve_seconds"):
        record[k] = solve[k]
    if "variants" in solve:  # the loaded-model test: each variant's swap and solve, and how its c was made
        vrec = json.loads((adir / "variants-record.json").read_text()) if (adir / "variants-record.json").exists() else {}
        record["variants"] = {name: {**vrec.get("variants", {}).get(name, {}), **v} for name, v in solve["variants"].items()}
        record["variants_stage"] = {"stages": vrec.get("stages"), "peak_mem_mb": vrec.get("peak_mem_mb")}
    record["versions"].update(solve.get("versions", {}))
    record["stage_peak_mem_mb"] = {"build": build.get("peak_mem_mb"), "solve": solve.get("peak_mem_mb")}
    # total_seconds: every stage's own time, build to checks (not container start-up or hand-over)
    record["_t0"] = time.time() - sum(v.get("seconds", 0) for v in record["stages"].values())
    t = time.time()
    sf = standard_form.StandardForm.load(adir / "arrays.npz")
    x = np.load(adir / "solution.npy")
    record["stages"]["load_arrays_check"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}
    pd_ = sem.scenario_param_data(param_data, args.scenario, sem.WEATHER_YEAR, case=args.case_def, sv=sv)
    return _check_arrays(args, record, tmp, out, sf, x, record["result"]["model_status"], pd_, sv, param_data)


def run_variants_stage(args, record, tmp, adir, sv, param_data) -> int:
    """--stage variants: the loaded-model step. Builds the Pyomo instance (no compile), reads the
    compiled arrays from <arrays>/arrays.npz, and for each variant in --variants (a JSON file,
    {"name": [change, ...]}, changes as in loaded.py) sets its Params and rebuilds only the
    objective's coefficients. Writes <arrays>/variants.npz (c for each, by name) and
    variants-record.json. --check-variants also compiles the whole model for the first variant and
    confirms that only c moved and that it equals the full compile."""
    import numpy as np

    import loaded
    import SEModel2050GenCost_pyomo as sem
    import standard_form
    variants = json.loads(Path(args.variants).read_text())
    t = time.time()
    model = sem.build_abstract_model(sv, obj_scale=args.obj_scale, split_fossil=args.split_fossil)
    instance, _ = sem.create_scenario_instance(model, param_data, args.scenario, case=args.case_def, sv=sv)
    record["stages"]["build"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}
    t = time.time()
    sf = standard_form.StandardForm.load(adir / "arrays.npz")
    record["stages"]["load_arrays"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}
    lm = loaded.LoadedModel(instance, sf)
    t = time.time()
    c0, off0, s0 = lm.objective()  # the first call also finds the objective's columns by name
    record["stages"]["base_objective"] = {"seconds": round(time.time() - t, 2), "objective_walk_seconds": s0,
                                          "c_equal_to_arrays": bool(np.array_equal(c0, sf.c))}
    if not np.array_equal(c0, sf.c):
        raise SystemExit("the objective rebuilt from the instance differs from the cached arrays' c")
    out, rec = {}, {}
    for name, changes in variants.items():
        t = time.time()
        n = lm.apply(changes)
        c, off, s = lm.objective()
        if args.check_variants and not rec:
            rec_check = lm.check(c)
            record["stages"]["check_first_variant"] = {**rec_check, "variant": name, "peak_mem_mb": round(peak_mb())}
            if not (rec_check["c_equal"] and rec_check["A_unchanged"] and rec_check["row_bounds_unchanged"]
                    and rec_check["col_bounds_unchanged"]):
                raise SystemExit(f"variant {name}: the loaded update differs from a full compile: {rec_check}")
        lm.reset()
        out[name] = c
        out[f"{name}__offset"] = np.array([off])
        rec[name] = {"changes": changes, "values_set": n, "coefficients_changed": int((c != c0).sum()),
                     "objective_walk_seconds": s, "seconds": round(time.time() - t, 2)}
        print(f"variant {name}: {n} values set, {rec[name]['coefficients_changed']} coefficients changed, "
              f"{rec[name]['seconds']} s", flush=True)
    tmpf = adir / "variants.tmp.npz"
    np.savez(tmpf, **out)
    os.replace(tmpf, adir / "variants.npz")
    record["variants"] = rec
    record["peak_mem_mb"] = round(peak_mb())
    record.pop("_t0", None)
    (adir / "variants-record.json").write_text(json.dumps(record, indent=2) + "\n")
    shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps(record, indent=2))
    return 0


def run_solve_stage(args, record, tmp) -> int:
    """--stage solve: arrays in, solution out. No inputs file and no Pyomo model are read."""
    import numpy as np

    import standard_form
    adir: Path = args.arrays
    t = time.time()
    sf = standard_form.StandardForm.load(adir / "arrays.npz", names=False)
    record["stages"]["load_arrays"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}
    initial, warm_info = _load_warm(args, sf)
    x, status, y = _solve_arrays(args, record, sf, tmp, initial)
    if warm_info:
        record["solver"]["warm_start"] = warm_info
    np.save(adir / "solution.tmp.npy", x)
    os.replace(adir / "solution.tmp.npy", adir / "solution.npy")
    if y is not None:
        # Primal and dual together, for --warm-start of a later run on the same arrays.
        with open(adir / "warm.tmp.npz", "wb") as f:
            np.savez(f, x=x, y=y)
        os.replace(adir / "warm.tmp.npz", adir / "warm.npz")
    if args.solve_variants:
        # The loaded model: the same arrays, only c swapped, solved one after another in this process.
        z = np.load(adir / "variants.npz")
        base = {k: record[k] for k in ("result", "solve_seconds")}
        base_stage = record["stages"]["solve"]
        record["variants"] = {}
        for name in [k for k in z.files if not k.endswith("__offset")]:
            t = time.time()
            sf.c = z[name]
            sf.c_offset = float(z[f"{name}__offset"][0])
            swap = round(time.time() - t, 3)
            print(f"[variant] {name}", flush=True)
            xv, st, _ = _solve_arrays(args, record, sf, tmp)
            np.save(adir / f"solution-{name}.npy", xv)
            record["variants"][name] = {"swap_seconds": swap, "solve_seconds": record["solve_seconds"],
                                        "result": record["result"], "peak_mem_mb": round(peak_mb())}
        record.update(base)
        record["stages"]["solve"] = base_stage
    record["peak_mem_mb"] = round(peak_mb())
    record.pop("_t0", None)
    (adir / "solve-record.json").write_text(json.dumps(record, indent=2) + "\n")
    shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps({k: record[k] for k in ("result", "solve_seconds", "peak_mem_mb")}, indent=2))
    return 0 if status == "Optimal" else 1


def _pdeathsig_kill():
    """In the HiGHS child: die with the parent, so killing run_sem.py (pyomo-sem's stop on stall, or
    its hard timeout) never leaves the solver running."""
    import ctypes
    import signal
    ctypes.CDLL("libc.so.6", use_errno=True).prctl(1, signal.SIGKILL)  # PR_SET_PDEATHSIG


def read_raw_solution(path: Path):
    """HiGHS's raw solution file (write_solution_style 0): the model status, then under
    "# Primal solution values" the objective and "# Columns N" followed by N "name value" lines."""
    status, objective, names, values = None, None, [], []
    with open(path) as f:
        lines = iter(f)
        for line in lines:
            line = line.strip()
            if line == "Model status":
                status = next(lines).strip()
            elif line == "# Primal solution values":
                for line in lines:
                    line = line.strip()
                    if line.startswith("Objective"):
                        objective = float(line.split()[1])
                    elif line.startswith("# Columns"):
                        n = int(line.split()[2])
                        for _ in range(n):
                            name, value = next(lines).split()
                            names.append(name)
                            values.append(float(value))
                        return status, objective, names, values
    return status, objective, names, values


def _solve_with_binary(args, record, options, lp_path: Path, tmp: Path, after=None):
    """Solve the LP file with an external HiGHS executable (--highs-binary). Same options as the
    highspy path, through an options file; the log goes to highs.log as usual. after(), if given, is called once
    the solver has ended, and what it returns comes back last."""
    import re
    import inputs
    binary = args.highs_binary.resolve()
    record["solver"]["binary"] = {"path": str(binary), "sha256": inputs.sha256_of(binary)}
    if args.highs_build is not None:
        record["solver"]["build"] = json.loads(args.highs_build.read_text())
    try:
        record["solver"]["binary"]["version"] = subprocess.run(
            [str(binary), "--version"], capture_output=True, text=True, timeout=60).stdout.strip().splitlines()[0]
    except Exception as e:  # noqa: BLE001  (recorded, not fatal)
        record["solver"]["binary"]["version"] = f"unknown ({e})"
    sol = tmp / "solution.sol"
    opt = tmp / "highs.opt"
    lines = [f"{k} = {v}" for k, v in options.items()]
    lines += [f"log_file = {tmp / 'highs.log'}", "write_solution_to_file = true",
              f"solution_file = {sol}", "write_solution_style = 0"]
    opt.write_text("\n".join(lines) + "\n")
    t = time.time()
    with open(tmp / "highs.stdout", "w") as out_f:
        rc = subprocess.run([str(binary), "--options_file", str(opt), str(lp_path)], stdout=out_f,
                            stderr=subprocess.STDOUT, preexec_fn=_pdeathsig_kill).returncode
    solve_seconds = time.time() - t
    log = (tmp / "highs.log").read_text(errors="replace") if (tmp / "highs.log").exists() else ""
    m = re.search(r"^Model status\s*:\s*(.+?)\s*$", log, re.M)
    status = m.group(1) if m else f"no model status (rc {rc})"
    kept = after() if after else None  # the build's data, back only now that the solver has ended
    names, values, objective = [], [], None
    if sol.exists():
        sol_status, objective, names, values = read_raw_solution(sol)
        status = sol_status or status
        if getattr(args, "_gams_names", None):
            record["kept_solution"] = write_gams_solution(sol, tmp / "solution-gams.sol.gz",
                                                          args._gams_names["cols"], args._gams_names["rows"])
        sol.unlink()  # 3 million lines; the levels go into results.csv
    it = re.search(r"HiPO iterations:\s*(\d+)", log) or re.search(r"IPM\s+iterations:\s*(\d+)", log)
    record["solve_seconds"] = round(solve_seconds, 2)
    record["result"] = {
        "model_status": status,
        "objective_scaled": objective,
        "objective": objective * args.obj_scale if objective is not None else None,
        "ipm_iterations": int(it.group(1)) if it else None,
        "primal_dual_gap": None,
        "max_primal_infeasibility": None,
        "max_dual_infeasibility": None,
        "binary_return_code": rc,
    }
    return status, names, values, kept


def _read_inputs(args, record):
    import inputs
    t = time.time()
    sv, param_data, prov = inputs.load_gdx(args.gdx)
    record["inputs"] = prov
    if args.test:  # nem2050 change T1: a both-ways test case, applied after the scenario's own data
        import overrides
        args.case_def = overrides.get_case(overrides.load(args.tests_file), args.test, args.case)
        if args.case_def.get("report_only"):
            raise SystemExit(f"{args.test} {args.case} needs no solve: run {args.case_def['report_only']} on a run's results.csv")
        if not overrides.run_ready(args.case_def):
            raise SystemExit(f"{args.test} {args.case} is not run-ready: it needs {args.case_def['requires']}")
        sv = overrides.apply_scalars(args.case_def, sv)
        record["test"] = args.case_def  # its "log" (values set per change) is filled in when the data are built
    record["stages"]["read_inputs"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}
    return sv, param_data


def _build_linopy(args, record, tmp, sv, param_data):
    """Build the case with the linopy port and write the file the solver reads: its path, the scenario's data, the
    LP-to-GAMS names of the columns the report reads, and the hourly balance rows to check."""
    lp_path = tmp / f"{args.scenario}.lp"
    # The linopy port (models/linopy/sem_linopy.py): the same LP, built with linopy. Its file names
    # columns x<label> and rows c<label>; rename maps the columns the report reads to GAMS's names.
    sys.path.insert(0, str(ROOT / "models" / "linopy"))
    import linopy
    import sem_linopy
    record["versions"]["linopy"] = linopy.__version__
    t = time.time()
    lmodel, pd_ = sem_linopy.build(sv, param_data, args.scenario, obj_scale=args.obj_scale,
                                   split_fossil=args.split_fossil, case=args.case_def)
    record["stages"]["build"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb()),
                                 "columns": int(lmodel.nvars), "rows": int(lmodel.ncons)}
    t = time.time()
    if args.split_dense is not None:
        lp_path = write_split(lmodel, lp_path, args, record)
    else:
        sem_linopy.write_lp(lmodel, lp_path)
    record["stages"]["write_lp"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb()),
                                    "bytes": lp_path.stat().st_size}
    t = time.time()
    rename = dict(sem_linopy.label_names(lmodel, "var", WANTED_FAMILIES))
    if getattr(args, "keep_solution", False):
        args._gams_names = {"cols": dict(sem_linopy.label_names(lmodel, "var")),
                            "rows": dict(sem_linopy.label_names(lmodel, "con", GAMS_DUAL_ROWS))}
        (tmp / "case-gams.json").write_text(json.dumps(case_inputs_for_gams(args.case_def or {}, pd_, sv), indent=1) + "\n")
        scale = args.obj_scale
        (tmp / "solution-lp.json").write_text(json.dumps({
            "scenario": args.scenario, "model_commit": record.get("model_commit"),
            "objective_scaled_by": "1/1" if scale == 1 else f"1/{scale:.0e}".replace("e+0", "e").replace("e+", "e"),
            "case": None if not args.case_def else f"{args.test} {args.case}", "builder": "linopy",
            "note": "our model's LP (linopy), not one gams-reference exported: column and row names mapped to GAMS's"}, indent=1) + "\n")
    if args.keep_lp or args.build_only:
        sem_linopy.write_names(lmodel, lp_path.with_suffix(".names"))
    balance_rows = _balance_rows(lmodel)
    del lmodel
    gc.collect()
    record["stages"]["names"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}
    return lp_path, pd_, rename, balance_rows


def _build_apart(args, record, tmp) -> Path:
    """_read_inputs and _build_linopy in a child process that ends, and gives its memory back, before the solve. What
    the solve needs comes back in build.json; what the report needs waits in build.pkl (_load_build)."""
    import multiprocessing
    child = multiprocessing.get_context("fork").Process(target=_build_child, args=(args, record, tmp))
    child.start()
    child.join()
    if child.exitcode != 0:
        raise SystemExit(f"the build ended with {child.exitcode}")
    light = json.loads((tmp / "build.json").read_text())
    (tmp / "build.json").unlink()
    t0 = record["_t0"]
    record.clear()
    record.update(light["record"], _t0=t0)
    return Path(light["lp_path"])


def _build_child(args, record, tmp):
    import pickle
    _pdeathsig_kill()
    sv, param_data = _read_inputs(args, record)
    lp_path, pd_, rename, balance_rows = _build_linopy(args, record, tmp, sv, param_data)
    with open(tmp / "build.pkl", "wb") as f:
        pickle.dump({"sv": sv, "param_data": param_data, "pd_": pd_, "rename": rename, "balance_rows": balance_rows,
                     "case_def": args.case_def, "gams_names": getattr(args, "_gams_names", None), "test": record.get("test")},
                    f, protocol=pickle.HIGHEST_PROTOCOL)
    record["stages"]["hand_over"] = {"peak_mem_mb": round(peak_mb()), "bytes": (tmp / "build.pkl").stat().st_size}
    (tmp / "build.json").write_text(json.dumps({"lp_path": str(lp_path), "record": record}, default=str))


def _load_build(args, record, tmp) -> dict:
    import pickle
    with open(tmp / "build.pkl", "rb") as f:
        b = pickle.load(f)
    (tmp / "build.pkl").unlink()
    args.case_def = b["case_def"]
    if b["gams_names"] is not None:
        args._gams_names = b["gams_names"]
    if b["test"] is not None:
        record["test"] = b["test"]
    return b


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gdx", help="GenCost2026-27_Model/2050Model_GenCost20261208/Data/DataUpLoad2050.gdx")
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--obj-scale", type=float, default=1e3, help="divide the objective by this (default 1e3, as patch P6)")
    ap.add_argument("--highs", action="append", default=[], metavar="NAME=VALUE", help="HiGHS option; repeatable; wins over the defaults")
    ap.add_argument("--time-limit", type=float, default=3600.0, help="seconds (default 3600)")
    ap.add_argument("--accept-time-limit-gap", type=float, default=None, metavar="GAP",
                    help="HiGHS from an LP file: count a solve stopped by the time limit as an answer when it returned a "
                    "solution and HiPO's last relative primal-dual gap is at most GAP (NUC "
                    "re-checks get a 30-minute limit, and a time-limited answer counts when its gap is under 1e-4, it "
                    "passes 1 MW and its cost agrees with the GPU's within 0.1%)")
    ap.add_argument("--keep-lp", action="store_true")
    ap.add_argument("--keep-solution", action="store_true",
                    help="keep the solution for the GAMS check (gams-loadpoint): solution-gams.sol.gz (HiGHS's raw solution "
                    "with every column and the demand-balance rows under GAMS's names), case-gams.json (the inputs a case "
                    "changed, as GAMS reads them) and solution-lp.json (scenario, model commit, objective scaling); "
                    "linopy builder only")
    ap.add_argument("--build-only", action="store_true", help="stop after writing the LP (implies --keep-lp)")
    ap.add_argument("--solver", choices=["highs", "highs-mem", "cuopt"], default="highs",
                    help="highs (default: LP file, HiPO on the CPU), highs-mem (HiGHS, arrays in memory) "
                         "or cuopt (arrays in memory, on a CUDA GPU)")
    ap.add_argument("--tol", type=float, default=1e-6, help="cuOpt relative primal, dual and gap tolerance (default 1e-6)")
    ap.add_argument("--cuopt-method", choices=["pdlp", "barrier", "concurrent", "dual-simplex"], default="pdlp")
    ap.add_argument("--cuopt", action="append", default=[], metavar="NAME=VALUE", help="cuOpt parameter; repeatable")
    ap.add_argument("--split-fossil", action="store_true",
                    help="restate ConMaxFossil and ConMinFossil through two defined totals, as patch P9 in gams-reference "
                         "(same feasible set and optimum, a different matrix for the solver)")
    ap.add_argument("--variants", type=Path, help="--stage variants: JSON file of variants, {name: [change, ...]} (see loaded.py)")
    ap.add_argument("--check-variants", action="store_true", help="--stage variants: compile the whole model for the first variant and confirm only c moved")
    ap.add_argument("--solve-variants", action="store_true", help="--stage solve: after the base, solve each variant in <arrays>/variants.npz")
    ap.add_argument("--warm-start", type=Path,
                    help="--stage solve with --solver cuopt: start PDLP from the primal and dual values in this file "
                    "(warm.npz, written by an earlier --stage solve of the same arrays)")
    ap.add_argument("--test", help="a both-ways test from data/assumptions/test-scenarios.json, such as C05 (with --case)")
    ap.add_argument("--case", help="the test's case, such as low or high")
    ap.add_argument("--tests-file", type=Path, help="test definitions (default data/assumptions/test-scenarios.json)")
    ap.add_argument("--stage", choices=["all", "build", "variants", "solve", "check"], default="all",
                    help="with --solver cuopt or highs-mem: run one stage, the arrays passed through --arrays (see run_arrays)")
    ap.add_argument("--arrays", type=Path, help="folder for arrays.npz, solution.npy and the stage records (--stage build, solve, check)")
    ap.add_argument("--from-lp", type=Path, help="solve this LP file (from an earlier --keep-lp or --build-only run "
                    "of the same inputs and scenario) instead of building it again")
    ap.add_argument("--builder", choices=["pyomo", "linopy"],
                    help="--solver highs: build the LP with the linopy port (models/linopy/sem_linopy.py; the "
                    "default) or the Pyomo port, which is kept as a check "
                    "that both build the same LP (scripts/check_builders.py). The in-memory solvers (cuopt, "
                    "highs-mem) and --from-lp use the Pyomo port")
    ap.add_argument("--highs-binary", type=Path,
                    help="--solver highs: solve the LP with this HiGHS executable instead of highspy (a build of the "
                    "same release with one documented change, e.g. HiPO's kMaxBadIter); options go in through an "
                    "options file and the solution comes back through HiGHS's raw solution file, matched by name")
    ap.add_argument("--split-dense", type=int, metavar="BLOCK",
                    help="--builder linopy: write the split formulation of the LP (models/linopy/speed_variants.py, "
                    "an exact reformulation with the same optimum): each dense column and row split into blocks of "
                    "BLOCK periods, such as 60. The file is MPS with the same x<label> column names, so the results "
                    "read back as usual")
    ap.add_argument("--split-threshold", type=int, default=1000,
                    help="with --split-dense: a row or column with more entries than this is dense (default 1000)")
    ap.add_argument("--highs-build", type=Path,
                    help="with --highs-binary: JSON describing the build (tag, commit, patch, binary checksum), "
                    "copied into the run record")
    args = ap.parse_args()
    if args.builder == "linopy" and (args.solver != "highs" or args.from_lp):
        raise SystemExit("--builder linopy goes with --solver highs and without --from-lp")
    if args.builder is None:
        args.builder = "linopy" if args.solver == "highs" and not args.from_lp else "pyomo"
    if args.highs_binary is not None and args.solver != "highs":
        raise SystemExit("--highs-binary is for --solver highs (the LP-file path)")
    if args.stage != "all" and (args.solver == "highs" or args.arrays is None):
        raise SystemExit("--stage build, solve or check needs --solver cuopt or highs-mem and --arrays")
    if args.warm_start is not None and (args.stage != "solve" or args.solver != "cuopt"):
        raise SystemExit("--warm-start goes with --stage solve and --solver cuopt")
    if args.stage == "variants" and args.variants is None:
        raise SystemExit("--stage variants needs --variants")
    if args.gdx is None and args.stage != "solve":
        raise SystemExit("--gdx is required")
    if args.split_dense is not None and (args.builder != "linopy" or args.solver != "highs"):
        raise SystemExit("--split-dense goes with --builder linopy and --solver highs")
    if args.split_dense is not None and args.split_dense < 1:
        raise SystemExit("--split-dense takes a positive number of periods per block")
    if (args.test is None) != (args.case is None):
        raise SystemExit("--test and --case go together")
    args.case_def = None

    import inputs
    import SEModel2050GenCost_pyomo as sem

    out: Path = args.out
    tmp = out.with_name(out.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    record: dict = {
        "workflow": "pyomo-sem", "model": f"SEM 2026-27, {'linopy' if args.builder == 'linopy' else 'Pyomo'} port",
        "model_commit": git_commit(),
        "scenario": args.scenario, "objective_scaled_by": f"1/{args.obj_scale:g}",
        "python": platform.python_version(), "ld_preload": os.environ.get("LD_PRELOAD"),
        "stages": {}, "_t0": time.time(),
        "model_options": {"split_fossil": args.split_fossil}, "builder": args.builder,
        **({"formulation": {"split_dense": {"block_periods": args.split_dense, "threshold": args.split_threshold}}}
           if args.split_dense is not None else {}),
    }
    import pyomo
    record["versions"] = {"pyomo": pyomo.version.version}
    if args.solver != "cuopt":
        import highspy
        record["versions"]["highspy"] = highspy.Highs().version()
    if args.stage == "solve":
        record["workflow"] = f"pyomo-{args.solver}"
        return run_solve_stage(args, record, tmp)

    # With the solver in a process of its own, the inputs and the build are in one too: it ends before the solve
    # starts, so this process waits out the solve without holding them (about 1.6 GB), and loads what the report needs
    # afterwards.
    apart = args.builder == "linopy" and args.highs_binary is not None and not (args.build_only or args.keep_lp)
    if apart:
        lp_path = _build_apart(args, record, tmp)
    else:
        sv, param_data = _read_inputs(args, record)
    if args.solver != "highs":
        if args.from_lp or args.build_only or args.keep_lp:
            raise SystemExit("--from-lp, --build-only and --keep-lp are for --solver highs: the in-memory paths write no file")
        record["workflow"] = f"pyomo-{args.solver}"
        return run_arrays(args, record, tmp, out, sv, param_data)

    if not apart:
        lp_path = tmp / f"{args.scenario}.lp"
    rename = None  # LP name to GAMS name, for the linopy builder's x<label> columns
    if apart:
        pass
    elif args.from_lp:
        if args.build_only:
            raise SystemExit("--from-lp and --build-only do not go together")
        # The report needs only the scenario's parameter data, not the Pyomo instance.
        pd_ = sem.scenario_param_data(param_data, args.scenario, sem.WEATHER_YEAR, case=args.case_def, sv=sv)
        shutil.copyfile(args.from_lp, lp_path)
        record["from_lp"] = {"path": str(args.from_lp), "sha256": inputs.sha256_of(lp_path),
                             "bytes": lp_path.stat().st_size}
    elif getattr(args, "keep_solution", False) and args.builder != "linopy":
        raise SystemExit("--keep-solution needs the linopy builder (it maps the LP's x<label> and c<label> names to GAMS's)")
    elif args.builder == "linopy":
        lp_path, pd_, rename, balance_rows = _build_linopy(args, record, tmp, sv, param_data)
    else:
        t = time.time()
        model = sem.build_abstract_model(sv, obj_scale=args.obj_scale, split_fossil=args.split_fossil)
        instance, pd_ = sem.create_scenario_instance(model, param_data, args.scenario, case=args.case_def, sv=sv)
        record["stages"]["build"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}

        t = time.time()
        instance.write(str(lp_path), io_options={"symbolic_solver_labels": True})
        del instance, model
        gc.collect()
        record["stages"]["write_lp"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb()),
                                        "bytes": lp_path.stat().st_size}
    if args.build_only:
        record.pop("_t0", None)
        shutil.move(str(tmp), str(out)) if not out.exists() else None
        (out / "run-record.json").write_text(json.dumps(record, indent=2) + "\n")
        print(json.dumps(record, indent=2))
        return 0

    if args.builder != "linopy" or args.from_lp:
        balance_rows = None
    options = dict(DEFAULT_HIGHS)
    options["time_limit"] = args.time_limit
    options.update(parse_option(s) for s in args.highs)
    record["solver"] = {"name": "HiGHS", "options": options}

    if args.highs_binary is not None:
        after = (lambda: _load_build(args, record, tmp)) if apart else None
        status, names, values, b = _solve_with_binary(args, record, options, lp_path, tmp, after)
        if apart:
            sv, param_data, pd_, rename, balance_rows = (b[k] for k in ("sv", "param_data", "pd_", "rename", "balance_rows"))
        if not args.keep_lp:
            lp_path.unlink()
        ok = _judge_lp_answer(args, record, tmp, status, names, values, balance_rows)
        levels = _levels(names, values, rename)
        del names, values
        return finish(args, record, tmp, out, levels, pd_, sv, param_data, ok)

    h = highspy.Highs()
    t = time.time()
    h.readModel(str(lp_path))
    record["stages"]["read_lp"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}
    for k, v in options.items():
        if h.setOptionValue(k, v) != highspy.HighsStatus.kOk:
            raise SystemExit(f"HiGHS refused option {k}={v}")
    h.setOptionValue("log_file", str(tmp / "highs.log"))
    t = time.time()
    h.run()
    solve_seconds = time.time() - t
    status = h.modelStatusToString(h.getModelStatus())
    info = h.getInfo()
    record["solve_seconds"] = round(solve_seconds, 2)
    record["result"] = {
        "model_status": status,
        "objective_scaled": info.objective_function_value,
        "objective": info.objective_function_value * args.obj_scale,
        "ipm_iterations": info.ipm_iteration_count,
        "primal_dual_gap": getattr(info, "primal_dual_objective_error", None),
        "max_primal_infeasibility": info.max_primal_infeasibility,
        "max_dual_infeasibility": info.max_dual_infeasibility,
    }
    if getattr(args, "_gams_names", None):
        raw = tmp / "solution.sol"
        h.writeSolution(str(raw), 0)
        record["kept_solution"] = write_gams_solution(raw, tmp / "solution-gams.sol.gz",
                                                      args._gams_names["cols"], args._gams_names["rows"])
        raw.unlink()
    lp = h.getLp()
    names = [n for n in lp.col_names_]
    values = list(h.getSolution().col_value)
    del h, lp
    gc.collect()
    if not args.keep_lp:
        lp_path.unlink()

    ok = _judge_lp_answer(args, record, tmp, status, names, values, balance_rows)
    levels = _levels(names, values, rename)
    del names, values
    return finish(args, record, tmp, out, levels, pd_, sv, param_data, ok)


BALANCE_ROWS = ("ConElecDemandSupplyBalance", "ConElecDemandSupplyBalanceUSE", "ConElecDemandSupplyBalanceState")


def _balance_rows(lmodel) -> dict | None:
    """The hourly demand-supply balance rows of a linopy model, as plain arrays, so the answer's 1 MW
    check needs no LP file and no residuals pass: coefficients and column labels per row, the
    right-hand side and the sign, and each row's region and period for naming the worst one."""
    import numpy as np
    # Two extensions replace the balance rows under another name (sem_linopy.apply_extensions):
    # unserved_energy (ConElecDemandSupplyBalanceUSE: unserved energy joins supply) and
    # copperplate_within_states (ConElecDemandSupplyBalanceState). Check whichever the model has.
    name = next((n for n in BALANCE_ROWS if n in lmodel.constraints), None)
    if name is None:
        return None
    c = lmodel.constraints[name]
    dims = [d for d in c.labels.dims]
    coords = [c.labels.coords[d].values for d in dims]
    n = int(np.prod([len(x) for x in coords])) if coords else 1
    nterm = c.vars.shape[-1]
    return {"name": name, "dims": dims, "coords": [list(map(str, x)) for x in coords],
            "coeffs": np.asarray(c.coeffs.values, dtype=float).reshape(n, nterm),
            "vars": np.asarray(c.vars.values, dtype=np.int64).reshape(n, nterm),
            "rhs": np.asarray(c.rhs.values, dtype=float).reshape(n),
            "sign": np.asarray(c.sign.values).reshape(n),
            "labels": np.asarray(c.labels.values, dtype=np.int64).reshape(n)}


def _balance_check(rows: dict, names: list, values: list) -> dict:
    """The largest violation of an hourly balance row (MW), from the solution's x<label> columns."""
    import numpy as np
    lab = np.full(int(rows["vars"].max()) + 1, np.nan)
    for nm, v in zip(names, values):
        if nm.startswith("x") and nm[1:].isdigit():
            k = int(nm[1:])
            if k < lab.size:
                lab[k] = v
    vars_ = rows["vars"]
    x = np.where(vars_ >= 0, lab[np.clip(vars_, 0, None)], 0.0)
    missing = int(np.isnan(x[vars_ >= 0]).sum())
    x = np.nan_to_num(x)
    lhs = (rows["coeffs"] * x).sum(axis=1)
    sign = rows["sign"].astype(str)
    viol = np.where(sign == "=", np.abs(lhs - rows["rhs"]),
                    np.where(sign == "<=", np.maximum(lhs - rows["rhs"], 0), np.maximum(rows["rhs"] - lhs, 0)))
    viol = np.where(rows["labels"] >= 0, viol, 0.0)
    i = int(np.argmax(viol))
    idx = np.unravel_index(i, [len(c) for c in rows["coords"]]) if rows["coords"] else ()
    at = f"{rows['name']}({','.join(rows['coords'][d][j] for d, j in enumerate(idx))})"
    return {"rows": int((rows["labels"] >= 0).sum()), "worst_mw": float(viol[i]), "at": at,
            "over_1mw": int((viol > 1.0).sum()), "within_1mw": bool(viol[i] <= 1.0), "columns_missing": missing}


def _last_hipo_gap(log: str) -> float | None:
    """HiPO's relative primal-dual gap at its last iteration row: |primal - dual| / |primal|."""
    import re
    last = None
    for m in re.finditer(r"^\s*\d+\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+[-+0-9.eE]+\s+[-+0-9.eE]+\s+[-+0-9.eE]+\s+[0-9.]+\s", log, re.M):
        last = m
    if not last:
        return None
    p, d = float(last.group(1)), float(last.group(2))
    return abs(p - d) / abs(p) if p else None


# HiGHS's final check (after postsolve) allows each relative error up to this many times its own
# tolerance before it changes "Optimal" to "Unknown". HiPO stops on the same allowance, so every run
# ends just under it and a run can drift just over it in the clean-up step.
FINAL_CHECK_ALLOWANCE = 100.0
FINAL_CHECK_LABEL = "accepted: final check just over"


def _final_check(log: str) -> dict | None:
    """When HiGHS changed "Optimal" to "Unknown" in its final check after postsolve, and only then:
    the check before postsolve, the violation it found after (the largest relative error over its
    tolerance; the P-D objective error from the summary's full-precision line) and that error itself.
    None for any other ending."""
    import re
    num = r"([-+0-9.eE]+)"
    down = re.findall(r'Model status changed from "Optimal" to "Unknown" since relative violation of tolerances is\s+' + num, log)
    before = re.findall(r'Model status is "Optimal" since relative violation of tolerances is no more than\s+' + num, log)
    if len(down) != 1 or not before or "Performed postsolve" not in log:
        return None
    after = log.split("Performed postsolve", 1)[1]
    ratios = {}
    for m in re.finditer(r"num/max\s+\d+\s*/\s*\S+\s*\(relative\s+\d+\s*/\s*" + num + r"\)\s*([a-zA-Z -]+?)\s*\(tolerance = " + num + r"\)", after):
        ratios[m.group(2).strip()] = float(m.group(1)) / float(m.group(3))
    pdm = re.search(r"^\s*\d+\s*/\s*\S+\s+P-D objective error\s*\(tolerance = " + num + r"\)", after, re.M)
    full = re.search(r"^P-D objective error\s*:\s*" + num, log, re.M)
    pd_err = pd_tol = None
    if pdm and full:
        pd_tol, pd_err = float(pdm.group(1)), float(full.group(1))
        ratios["P-D objective error"] = pd_err / pd_tol
    if not ratios:
        return None
    worst = max(ratios, key=ratios.get)
    return {"before_postsolve": float(before[-1]), "violation": ratios[worst], "worst": worst,
            "printed_violation": float(down[0]), "allowance": FINAL_CHECK_ALLOWANCE,
            "pd_objective_error": pd_err, "pd_limit": None if pd_tol is None else round(pd_tol * FINAL_CHECK_ALLOWANCE, 15)}


def _judge_lp_answer(args, record, tmp, status, names, values, balance_rows) -> bool:
    """Whether an LP-file solve's answer counts: Optimal; or, with --accept-time-limit-gap (our 1e-4
    acceptance standard), stopped by the time limit with a solution and a small enough gap; or marked
    "Unknown" by HiGHS only because its final check after postsolve came out over its own allowance by
    less than twice it, with the check before postsolve passed and HiPO's last gap within the standard
    (recorded as "accepted: final check just over", with both numbers). Any other ending doesn't
    count. Records the 1 MW balance check either way; both accepted kinds also need it."""
    ok = status == "Optimal"
    if balance_rows is not None and values:
        record["result"]["hourly_balance"] = _balance_check(balance_rows, names, values)
    if not ok and args.accept_time_limit_gap is not None and str(status) == "Unknown":
        log = (tmp / "highs.log").read_text(errors="replace") if (tmp / "highs.log").exists() else ""
        fc = _final_check(log)
        gap = _last_hipo_gap(log)
        hb = record["result"].get("hourly_balance") or {}
        accepted = (fc is not None and bool(values) and gap is not None and gap <= args.accept_time_limit_gap
                    and fc["before_postsolve"] <= FINAL_CHECK_ALLOWANCE
                    and FINAL_CHECK_ALLOWANCE < fc["violation"] < 2 * FINAL_CHECK_ALLOWANCE
                    and hb.get("within_1mw", False))
        record["result"]["final_check"] = None if fc is None else dict(fc, hipo_gap=gap)
        record["result"]["final_check_accepted"] = accepted
        if accepted:
            record["result"]["accepted_as"] = (f"{FINAL_CHECK_LABEL}: {fc['worst']} {fc['violation']:.1f} times its tolerance "
                                              f"against HiGHS's allowance of {FINAL_CHECK_ALLOWANCE:g}; HiPO's last gap {gap:.2e}")
        record["result"]["final_check_rule"] = (f"accepted when HiGHS changed Optimal to Unknown only in its final check after "
                                                f"postsolve, over its allowance ({FINAL_CHECK_ALLOWANCE:g} times its tolerance) by less "
                                                f"than twice it, the check before postsolve passed, HiPO's last gap <= "
                                                f"{args.accept_time_limit_gap:g} and every hourly balance within 1 MW")
        return accepted
    if not ok and args.accept_time_limit_gap is not None and "time limit" in str(status).lower():
        log = (tmp / "highs.log").read_text(errors="replace") if (tmp / "highs.log").exists() else ""
        gap = _last_hipo_gap(log)
        record["result"]["gap_at_time_limit"] = gap
        hb = record["result"].get("hourly_balance") or {}
        accepted = bool(values) and gap is not None and gap <= args.accept_time_limit_gap and hb.get("within_1mw", False)
        record["result"]["time_limited_accepted"] = accepted
        record["result"]["time_limited_rule"] = (f"accepted when a solution came back, HiPO's last gap <= "
                                                 f"{args.accept_time_limit_gap:g} and every hourly balance within 1 MW; "
                                                 "cost agreement with the GPU (0.1%) is judged by scripts/compare_trial.py")
        ok = accepted
    return ok


def write_split(lmodel, lp_path: Path, args, record) -> Path:
    """Write the split formulation of the linopy model (speed_variants.split_dense) as MPS beside
    lp_path, and record its size. Exact: every original column keeps its name and its value at the
    optimum; the added columns (SplitCopy, SplitPart) and rows (SplitPartDef, SplitLink) are the block copies and partial sums."""
    import highspy
    import speed_variants
    h = lmodel.to_highspy(set_names=True)
    lp = h.getLp()
    del h
    before = {"rows": lp.num_row_, "columns": lp.num_col_, "nnz": len(lp.a_matrix_.index_)}
    lp2, stats = speed_variants.split_dense(lp, speed_variants.label_period(lmodel.variables),
                                            speed_variants.label_period(lmodel.constraints),
                                            args.split_dense, args.split_threshold)
    del lp
    gc.collect()
    h2 = highspy.Highs()
    h2.setOptionValue("output_flag", False)
    h2.passModel(lp2)
    stats.update({"before": before,
                  "after": {"rows": lp2.num_row_, "columns": lp2.num_col_, "nnz": len(lp2.a_matrix_.index_)}})
    del lp2
    path = lp_path.with_suffix(".mps")
    h2.writeModel(str(path))
    del h2
    gc.collect()
    record["formulation"]["split_dense"].update(stats)
    return path


def _levels(names, values, rename=None) -> dict:
    """The report's columns (WANTED families) by GAMS name. rename maps linopy's x<label> names."""
    from names import gams_name
    if rename is not None:
        return {rename[n]: v for n, v in zip(names, values) if n in rename}
    return {gams_name(n): v for n, v in zip(names, values) if n.startswith(WANTED)}


if __name__ == "__main__":
    sys.exit(main())
