"""Check that the reference runs' LP is unchanged: write each scenario's default LP (no test case)
with models/pyomo/run_sem.py --build-only and compare its SHA-256 with a recorded one.

    PATH=/opt/gdx:$PATH python3 scripts/check_default_lp.py --gdx <DataUpLoad2050.gdx> \\
        --scenarios Ren70,Fossil97,Ren97 --builder linopy --expect models/pyomo/checks/default-lp/linopy.json [--write]

--write records the hashes in --expect instead of comparing (do it on the commit to compare
against). Each LP is about 1 GB and is deleted once hashed. Exit status 1 if any differs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def lp_sha(gdx: str, scenario: str, work: Path, builder: str) -> dict:
    out = work / scenario
    p = subprocess.run([sys.executable, str(ROOT / "models/pyomo/run_sem.py"), "--gdx", gdx, "--scenario", scenario,
                        "--out", str(out), "--build-only", "--builder", builder], capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"{scenario}: run_sem.py failed\n{p.stderr[-2000:]}")
    lp = out / f"{scenario}.lp"
    h = hashlib.sha256()
    with open(lp, "rb") as f:
        for block in iter(lambda: f.read(1 << 24), b""):
            h.update(block)
    rec = {"sha256": h.hexdigest(), "bytes": lp.stat().st_size}
    shutil.rmtree(out)
    return rec


def git_commit() -> str | None:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gdx", required=True)
    ap.add_argument("--scenarios", default="Ren70")
    ap.add_argument("--expect", type=Path, required=True)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--builder", choices=["pyomo", "linopy"], default="linopy")
    args = ap.parse_args()
    scen = args.scenarios.split(",")
    with tempfile.TemporaryDirectory() as td:
        got = {s: lp_sha(args.gdx, s, Path(td), args.builder) for s in scen}
    if args.write:
        args.expect.parent.mkdir(parents=True, exist_ok=True)
        args.expect.write_text(json.dumps({"commit": git_commit(), "builder": args.builder, "lp": got}, indent=1) + "\n")
        print(json.dumps(got, indent=1))
        return 0
    want = json.loads(args.expect.read_text())
    if want.get("builder", "pyomo") != args.builder:
        raise SystemExit(f"{args.expect} holds {want.get('builder', 'pyomo')} LPs, not {args.builder}")
    bad = 0
    for s in scen:
        w = want["lp"].get(s)
        same = w is not None and w["sha256"] == got[s]["sha256"]
        bad += not same
        print(f"{s}: {'identical' if same else 'DIFFERS'} ({got[s]['bytes']:,} bytes, {got[s]['sha256'][:16]}; "
              f"recorded at {str(want.get('commit'))[:7]})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
