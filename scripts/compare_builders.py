"""Check that the linopy and Pyomo builders write the same LP for chosen test cases.

For each test case: run_sem.py --build-only with --builder pyomo and with --builder linopy, then
scripts/compare_lp.py on the two files (linopy's names brought to GAMS's form with its .names
file). Writes <out>/builders.json and <out>/builders.md. The LP files are deleted after each case.

    PATH=/opt/gdx:$PATH python3 scripts/compare_builders.py --gdx <DataUpLoad2050.gdx> --scenario Ren70 \\
        --cases C20:high,C18:unserved_energy --out models/pyomo/checks/test-scenarios
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(gdx, scenario, test, case, builder, out: Path, tests_file=None) -> Path:
    cmd = [sys.executable, str(ROOT / "models/pyomo/run_sem.py"), "--gdx", gdx, "--scenario", scenario,
           "--out", str(out), "--build-only", "--builder", builder]
    if test:
        cmd += ["--test", test, "--case", case]
        if tests_file:
            cmd += ["--tests-file", str(tests_file)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"{builder} {test} {case}: run_sem.py failed\n{p.stderr[-2000:]}")
    return out / f"{scenario}.lp"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gdx", required=True)
    ap.add_argument("--scenario", default="Ren70")
    ap.add_argument("--cases", required=True, help="comma-separated TEST:CASE, or base")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tests-file", help="another test-scenarios file (default data/assumptions/test-scenarios.json)")
    args = ap.parse_args()
    results = []
    for tc in args.cases.split(","):
        test, case = (tc.split(":") + [""])[:2] if tc != "base" else ("", "")
        with tempfile.TemporaryDirectory(dir="/tmp") as td:
            td = Path(td)
            py = build(args.gdx, args.scenario, test, case, "pyomo", td / "pyomo", args.tests_file)
            lin = build(args.gdx, args.scenario, test, case, "linopy", td / "linopy", args.tests_file)
            js = td / "cmp.json"
            p = subprocess.run([sys.executable, str(ROOT / "scripts/compare_lp.py"), str(py), str(lin),
                                "--names", str(lin.with_suffix(".names")), "--append-index", "None=0",
                                "--json", str(js)], capture_output=True, text=True)
            rec = json.loads(js.read_text()) if js.exists() else {}
            o = rec.get("ours", {})
            row = {"test": test or "base", "case": case, "same_lp": p.returncode == 0 and rec.get("match") is True,
                   "rows": o.get("rows"), "columns": o.get("cols"), "nonzeros": o.get("nnz"),
                   "pyomo": rec.get("gams")}
            if p.returncode != 0:
                row["detail"] = p.stdout[-1500:]
            results.append(row)
            print(json.dumps(row), flush=True)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "builders.json").write_text(json.dumps({"scenario": args.scenario, "cases": results}, indent=1) + "\n")
    lines = [f"# linopy and Pyomo LPs compared ({args.scenario})", "",
             "`scripts/compare_lp.py` row by row and column by column, by name (rtol 1e-9).", "",
             "| Test | Case | Same LP | Rows | Columns | Non-zeros |", "| --- | --- | --- | --- | --- | --- |"]
    for r in results:
        lines.append(f"| {r['test']} | {r['case'] or '-'} | {'yes' if r['same_lp'] else 'no'} | {r.get('rows', '')} | "
                     f"{r.get('columns', '')} | {r.get('nonzeros', '')} |")
    (args.out / "builders.md").write_text("\n".join(lines) + "\n")
    return 0 if all(r["same_lp"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
