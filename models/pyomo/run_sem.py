#!/usr/bin/env python3
"""Build and solve one SEM 2026-27 scenario with Pyomo and HiGHS, and write its results.

    python3 models/pyomo/run_sem.py --gdx <DataUpLoad2050.gdx> --scenario Ren70 --out runs/output/pyomo-Ren70

Steps, each timed in the run record:
  1. read the inputs from CSIRO's DataUpLoad2050.gdx (inputs.py, gdxdump from GAMS-dev/gdx, MIT);
  2. build the scenario's Pyomo instance (SEModel2050GenCost_pyomo.py);
  3. write it as an LP file with GAMS-style names (Pyomo's LP writer), then free the Pyomo model;
  4. read the LP into HiGHS and solve (by default HiPO, no crossover, 1e-4, presolve_rule_off 4096,
     1 thread, as the reference runs that passed; see README);
  5. report the scenario the way the GAMS model does (report.py), and convert and compare it
     with scripts/sem_results.py and scripts/compare_results.py.

Writing a file and freeing Pyomo before the solve keeps peak memory to the larger of the
two, not their sum (nem2050 change E5). The LP file is kept with --keep-lp, for
scripts/compare_lp.py.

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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gdx", required=True, help="GenCost2026-27_Model/2050Model_GenCost20261208/Data/DataUpLoad2050.gdx")
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--obj-scale", type=float, default=1e3, help="divide the objective by this (default 1e3, as patch P6)")
    ap.add_argument("--highs", action="append", default=[], metavar="NAME=VALUE", help="HiGHS option; repeatable; wins over the defaults")
    ap.add_argument("--time-limit", type=float, default=3600.0, help="seconds (default 3600)")
    ap.add_argument("--keep-lp", action="store_true")
    ap.add_argument("--build-only", action="store_true", help="stop after writing the LP (implies --keep-lp)")
    ap.add_argument("--from-lp", type=Path, help="solve this LP file (from an earlier --keep-lp or --build-only run "
                    "of the same inputs and scenario) instead of building it again")
    args = ap.parse_args()

    import inputs
    import SEModel2050GenCost_pyomo as sem

    out: Path = args.out
    tmp = out.with_name(out.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    record: dict = {
        "workflow": "pyomo-sem", "model": "SEM 2026-27, Pyomo port", "model_commit": git_commit(),
        "scenario": args.scenario, "objective_scaled_by": f"1/{args.obj_scale:g}",
        "python": platform.python_version(), "ld_preload": os.environ.get("LD_PRELOAD"),
        "stages": {},
    }
    import highspy
    import pyomo
    record["versions"] = {"pyomo": pyomo.version.version, "highspy": highspy.Highs().version()}

    t = time.time()
    sv, param_data, prov = inputs.load_gdx(args.gdx)
    record["inputs"] = prov
    record["stages"]["read_inputs"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}

    lp_path = tmp / f"{args.scenario}.lp"
    if args.from_lp:
        if args.build_only:
            raise SystemExit("--from-lp and --build-only do not go together")
        # The report needs only the scenario's parameter data, not the Pyomo instance.
        pd_ = sem.scenario_param_data(param_data, args.scenario, sem.WEATHER_YEAR)
        shutil.copyfile(args.from_lp, lp_path)
        record["from_lp"] = {"path": str(args.from_lp), "sha256": inputs.sha256_of(lp_path),
                             "bytes": lp_path.stat().st_size}
    else:
        t = time.time()
        model = sem.build_abstract_model(sv, obj_scale=args.obj_scale)
        instance, pd_ = sem.create_scenario_instance(model, param_data, args.scenario)
        record["stages"]["build"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb())}

        t = time.time()
        instance.write(str(lp_path), io_options={"symbolic_solver_labels": True})
        del instance, model
        gc.collect()
        record["stages"]["write_lp"] = {"seconds": round(time.time() - t, 2), "peak_mem_mb": round(peak_mb()),
                                        "bytes": lp_path.stat().st_size}
    if args.build_only:
        shutil.move(str(tmp), str(out)) if not out.exists() else None
        (out / "run-record.json").write_text(json.dumps(record, indent=2) + "\n")
        print(json.dumps(record, indent=2))
        return 0

    options = dict(DEFAULT_HIGHS)
    options["time_limit"] = args.time_limit
    options.update(parse_option(s) for s in args.highs)
    record["solver"] = {"name": "HiGHS", "options": options}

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
    lp = h.getLp()
    names = [n for n in lp.col_names_]
    values = list(h.getSolution().col_value)
    del h, lp
    gc.collect()
    if not args.keep_lp:
        lp_path.unlink()

    import report
    from names import gams_name
    wanted = ("ElecConvCap(", "ElecStoCap(", "TxCap(", "ElecEnergyProd(", "HydroDischar(")
    levels = {gams_name(n): v for n, v in zip(names, values) if n.startswith(wanted)}
    del names, values
    rep = report.compute(args.scenario, levels, pd_, sv)
    report.write_dumps(tmp / "report", rep, param_data, sv)
    record["result"]["slcoe"] = next(iter(rep["AverageCost"].values()), None)

    if status == "Optimal":
        subprocess.run([sys.executable, str(ROOT / "scripts/sem_results.py"), str(tmp / "report"), str(tmp / "results.csv")], check=True)
        for view, suffix in (("csiro_reporting", ""), ("solved", "-solved")):
            subprocess.run([sys.executable, str(ROOT / "scripts/compare_results.py"), "--results", str(tmp / "results.csv"),
                            "--view", view, "--out", str(tmp / f"comparison{suffix}.csv"),
                            "--summary", str(tmp / f"comparison{suffix}.md")], check=False)
    record["peak_mem_mb"] = round(peak_mb())
    (tmp / "run-record.json").write_text(json.dumps(record, indent=2) + "\n")
    if out.exists():
        shutil.rmtree(out)
    tmp.rename(out)
    print(json.dumps(record, indent=2))
    return 0 if status == "Optimal" else 1


if __name__ == "__main__":
    sys.exit(main())
