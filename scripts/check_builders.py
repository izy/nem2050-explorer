#!/usr/bin/env python3
"""Check that the linopy port and the Pyomo port build the same LP.

linopy is the production builder; the Pyomo port is kept as a
check on it. This builds one scenario with each (run_sem.py --build-only) and compares the two LP
files row by row and column by column with scripts/compare_lp.py, after mapping linopy's x<label>
and c<label> names to GAMS's names. Nothing is solved.

    python3 scripts/check_builders.py --gdx <DataUpLoad2050.gdx> [--scenario Ren70] --out <dir>
        [--test T --case low] [--split-fossil] [--rtol 1e-9]

Writes <dir>/pyomo/, <dir>/linopy/ (each with its LP and run record), <dir>/compare.json and
<dir>/summary.md. Exit status 0 when the two LPs match, 1 when they differ.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--gdx", required=True, type=Path)
    ap.add_argument("--scenario", default="Ren70")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--test", help="a both-ways test case to apply to both builds (run_sem.py --test)")
    ap.add_argument("--case", help="the test's case, such as low or high")
    ap.add_argument("--split-fossil", action="store_true",
                    help="build both with run_sem.py --split-fossil (the fossil-share band through two defined totals)")
    ap.add_argument("--rtol", default="1e-9")
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    records = {}
    for builder in ("linopy", "pyomo"):
        dest = args.out / builder
        if dest.exists():
            raise SystemExit(f"{dest} exists: give a new --out")
        cmd = [sys.executable, "-I", str(ROOT / "models" / "pyomo" / "run_sem.py"), "--gdx", str(args.gdx),
               "--scenario", args.scenario, "--out", str(dest), "--build-only", "--builder", builder]
        if args.test:
            cmd += ["--test", args.test] + (["--case", args.case] if args.case else [])
        if args.split_fossil:
            cmd.append("--split-fossil")
        run(cmd)
        records[builder] = json.loads((dest / "run-record.json").read_text())

    lp = f"{args.scenario}.lp"
    cmp_json = args.out / "compare.json"
    res = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "compare_lp.py"),
                          str(args.out / "pyomo" / lp), str(args.out / "linopy" / lp),
                          "--names", str(args.out / "linopy" / f"{args.scenario}.names"),
                          # Both sides index ConStoNetSOC alike, so compare_lp's GAMS-side fix-up is off.
                          "--append-index", "None=0",
                          "--rtol", args.rtol, "--json", str(cmp_json)], capture_output=True, text=True)
    print(res.stdout, end="")
    print(res.stderr, end="", file=sys.stderr)
    ok = res.returncode == 0

    def counts(path: Path) -> str:
        """Sizes, then every kind of difference compare_lp.py counted (all 0 when the LPs match)."""
        try:
            d = json.loads(path.read_text())
        except (OSError, ValueError):
            return "compare_lp.py wrote no report: see the job log."
        size = lambda k: f"{d[k]['rows']:,} rows, {d[k]['cols']:,} columns, {d[k]['nnz']:,} non-zeros"
        diffs = {k: v["count"] for k, v in d.items() if isinstance(v, dict) and "count" in v}
        return (f"Pyomo: {size('gams')}. linopy: {size('ours')}.  \n"
                + "Differences: " + ", ".join(f"{k} {n}" for k, n in diffs.items()) + ".")

    def stage(b: str, s: str, k: str):
        return records[b].get("stages", {}).get(s, {}).get(k)

    case = f" with {args.test} {args.case or ''}".rstrip() if args.test else ""
    lines = [f"## linopy and Pyomo builds of {args.scenario}{case}", "",
             ("The two LPs match" if ok else "**The two LPs differ**")
             + f" (scripts/compare_lp.py, rtol {args.rtol}).", "", counts(cmp_json), "",
             "| builder | build s | write s | peak MB | LP bytes |", "| --- | --- | --- | --- | --- |"]
    for b in ("linopy", "pyomo"):
        lines.append(f"| {b} | {stage(b, 'build', 'seconds')} | {stage(b, 'write_lp', 'seconds')} | "
                     f"{stage(b, 'write_lp', 'peak_mem_mb')} | {stage(b, 'write_lp', 'bytes')} |")
    (args.out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
