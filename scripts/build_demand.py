#!/usr/bin/env python3
"""Build SEM's 2050 demand from AEMO's 2026 ISP sub-regional traces (test C14, change T5).

Reads the zips scripts/fetch_aemo_traces.py keeps (data/aemo/isp2026-traces.csv lists them; a
GitHub release's copies, with dots for spaces, also do) and writes, per scenario and weather year,
demand-aemo-isp2026-<scenario>-poe<poe>-<w>.csv.gz and a manifest for models/pyomo/demand.py.
models/pyomo/demand.py says how the values are taken.

--check DataUpLoad2050.gdx compares the Step Change build with CSIRO's DdProf2050 for the same
weather year. CSIRO built theirs from the Draft 2026 ISP's traces and these are the final ones, so
the check cannot ask for equal numbers. It fails unless, NEM-wide, annual demand is within 1% of
CSIRO's and the two 2-hourly series correlate at 0.99 or more; it reports each sub-region's
annual demand and peak beside CSIRO's (--report writes them as Markdown).

Usage:
    python3 scripts/build_demand.py --zips <folder> --scenario step_change slower_growth \
        accelerated_transition --weather-year 2011 [--poe 50] [--out build/demand] \
        [--check <...>/DataUpLoad2050.gdx] [--report check.md] [--no-zip-hash]
"""
from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
import demand  # noqa: E402

TOTAL_TOL = 0.01  # NEM annual demand within 1% of CSIRO's (draft against final traces)
MIN_CORR = 0.99  # NEM-wide 2-hourly correlation


def corr(a: list[float], b: list[float]) -> float:
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    saa = sum((x - ma) ** 2 for x in a)
    sbb = sum((y - mb) ** 2 for y in b)
    return sab / math.sqrt(saa * sbb)


def check(data: dict, csiro: dict, w: str) -> tuple[bool, list[str]]:
    """Compare a Step Change build with CSIRO's DdProf2050 for weather year w."""
    P = range(1, demand.PERIODS + 1)
    ours = [sum(data["DdProf2050"][(w, r, str(h))] for r in demand.REGIONS) for h in P]
    theirs = [sum(csiro.get((w, r, str(h)), 0.0) for r in demand.REGIONS) for h in P]
    t_ours, t_theirs = sum(ours) * 2 / 1e6, sum(theirs) * 2 / 1e6
    rel = abs(t_ours - t_theirs) / t_theirs
    c = corr(ours, theirs)
    ok = rel <= TOTAL_TOL and c >= MIN_CORR
    lines = [f"NEM, weather year {w}: {t_ours:.2f} TWh against CSIRO's {t_theirs:.2f} TWh ({100 * (t_ours / t_theirs - 1):+.2f}%, "
             f"limit {100 * TOTAL_TOL:g}%); 2-hourly correlation {c:.4f} (limit {MIN_CORR}); "
             f"highest period {max(ours):,.0f} MW against {max(theirs):,.0f} MW: {'pass' if ok else 'FAIL'}", "",
             "| Sub-region | TWh (final Step Change) | TWh (CSIRO) | Peak MW (final) | Peak MW (CSIRO) | Correlation |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in demand.REGIONS:
        a = [data["DdProf2050"][(w, r, str(h))] for h in P]
        b = [csiro.get((w, r, str(h)), 0.0) for h in P]
        lines.append(f"| {r} | {sum(a) * 2 / 1e6:.2f} | {sum(b) * 2 / 1e6:.2f} | {max(a):,.0f} | {max(b):,.0f} | {corr(a, b):.3f} |")
    return ok, lines


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--zips", required=True, type=Path)
    ap.add_argument("--scenario", nargs="+", required=True, choices=sorted(demand.SCENARIOS))
    ap.add_argument("--weather-year", nargs="+", default=["2011"])
    ap.add_argument("--poe", type=int, default=50, choices=demand.POES)
    ap.add_argument("--out", type=Path, default=demand.default_dir())
    ap.add_argument("--check", type=Path, help="DataUpLoad2050.gdx: compare the Step Change build with CSIRO's")
    ap.add_argument("--report", type=Path, help="write the check and the totals as Markdown")
    ap.add_argument("--no-zip-hash", action="store_true", help="check each zip's size only, not its SHA-256")
    a = ap.parse_args()
    if a.check and "step_change" not in a.scenario:
        ap.error("--check compares the Step Change build: include step_change")
    csiro = None
    if a.check:
        import inputs
        csiro = inputs.read_symbol(a.check, "DdProf2050")
    report, failed = ["# AEMO 2026 ISP demand for SEM", ""], False
    listed = demand.listed_zips()
    for w in a.weather_year:
        for s in a.scenario:
            t0 = time.time()
            spec = {"source": demand.SOURCE, "scenario": s, "poe": a.poe}
            data, meta = demand.build(a.zips, spec, w, verify_zips=not a.no_zip_hash, listed=listed)
            meta = demand.write(a.out / demand.file_name(spec, w), data, meta)
            print(f"{demand.label(meta)}; peak sum {sum(meta['peak_mw'].values()):,.0f} MW; "
                  f"{meta['file']} ({time.time() - t0:.0f} s)", flush=True)
            report += [f"- {demand.label(meta)}; the sub-regions' peaks add to {sum(meta['peak_mw'].values()):,.0f} MW"]
            if csiro is not None and s == "step_change":
                ok, lines = check(data, csiro, str(w))
                print("\n".join(lines[:1]), flush=True)
                report += ["", f"## Check against CSIRO's DdProf2050 (Draft 2026 ISP Step Change)", ""] + lines + [""]
                failed = failed or not ok
    if a.report:
        a.report.write_text("\n".join(report) + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
