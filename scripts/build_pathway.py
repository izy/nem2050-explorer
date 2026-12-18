#!/usr/bin/env python3
"""Build the data for the pathway's 2035 step (test C19, change T7): models/pyomo/pathway.py says
what it holds and how the model uses it.

Reads CSIRO's ParameterData2050.xlsx and DataUpLoad2050.gdx (SEM v5) and AEMO's 2025 IASR workbook
(checked against data/aemo/iasr2025-workbook.csv) and writes pathway-<year>.json.gz and its manifest.

--check fails unless the cost loader rebuilds CSIRO's 2050 costs exactly from the same spreadsheet
(year_costs.check against DataUpLoad2050.gdx). --report writes what was built as Markdown, and, with
--traces (the folder build_traces.py wrote the year's traces to), the renewable shares the step's two
runs use: the large-scale share that matches the national target's 82%, which counts rooftop solar,
and the straight line from 2025's share to Renewable 70%'s 70% in 2050.

Usage:
    python3 scripts/build_pathway.py --sem-data <...>/2050DataPreparartion_GenCost20261208/Data \
        --gdx <...>/DataUpLoad2050.gdx --workbook 2025-inputs-and-assumptions-workbook.xlsm \
        --year 2035 [--out build/pathway] [--check] [--report report.md] [--traces build/traces]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
import pathway  # noqa: E402

TARGET = 0.82          # the national target, rooftop solar included (stated for 2030, held in 2035)
REN70_2050 = 0.70      # Renewable 70%'s large-scale share in 2050


def shares(year: int, base_twh: float, rooftop_twh: float, start_share: float | None, start_year: int = 2025) -> dict:
    out = {"base_twh": base_twh, "rooftop_twh": rooftop_twh,
           "target_large_scale": pathway.large_scale_share(TARGET, base_twh, rooftop_twh)}
    if start_share is not None:
        out["line_large_scale"] = start_share + (REN70_2050 - start_share) * (year - start_year) / (2050 - start_year)
        out["line_start"] = start_share
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sem-data", type=Path, required=True, help="folder holding ParameterData2050.xlsx")
    ap.add_argument("--gdx", type=Path, required=True, help="CSIRO's DataUpLoad2050.gdx")
    ap.add_argument("--workbook", type=Path, required=True, help="AEMO's 2025 IASR workbook")
    ap.add_argument("--year", type=int, nargs="+", default=[2035])
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "pathway")
    ap.add_argument("--check", action="store_true", help="rebuild CSIRO's 2050 costs and fail unless exact")
    ap.add_argument("--report", type=Path)
    ap.add_argument("--traces", type=Path, help="the year's traces (for the renewable shares in the report)")
    ap.add_argument("--start-share", type=float, help="2025's large-scale renewable share, for the straight line")
    ap.add_argument("--no-workbook-check", action="store_true")
    a = ap.parse_args(argv)
    xlsx = a.sem_data / "ParameterData2050.xlsx"
    lines, ok = [], True
    if a.check:
        import year_costs
        res = year_costs.check(xlsx, a.gdx)
        ok = all(x.endswith("ok") for x in res)
        lines += ["## CSIRO's 2050 costs rebuilt from the spreadsheet", ""] + [f"- {x}" for x in res] + [""]
    for y in a.year:
        data, meta = pathway.build(xlsx, a.workbook, a.gdx, y, check_workbook=not a.no_workbook_check)
        meta = pathway.write(a.out / pathway.file_name({"year": y}), data, meta)
        sl = meta["brown_coal_slot"] or {"mw": 0, "stations": ["none open"]}
        lines += [f"## {y} ({meta['financial_year']}): {meta['file']}, SHA-256 {meta['sha256'][:12]}", "",
                  "Today's power stations still open (MW): " + ", ".join(f"{k} {v:,.0f}" for k, v in meta["fleet_mw"].items()),
                  "", "Batteries (MWh): " + ", ".join(f"{k} {v:,.0f}" for k, v in meta["fleet_storage_mwh"].items()),
                  "", "Left out (MW; CSIRO's data hold them already, or too small): "
                  + ", ".join(f"{k} {v:,.0f}" for k, v in meta["left_out_mw"].items()), "",
                  f"Brown coal in the coal-with-capture slot: {sl.get('mw', 0):,.0f} MW ({', '.join(sl.get('stations', []))}), "
                  f"heat rate {sl.get('heat_rate_gj_per_mwh', 0):.2f} GJ/MWh, fuel ${sl.get('fuel_cost_per_gj', 0):.2f}/GJ, "
                  f"running cost ${sl.get('vom_per_mwh', 0):.2f}/MWh, {sl.get('emissions_kg_per_mwh', 0):,.0f} kg CO2e/MWh", "",
                  f"Virtual power plants (AEMO, {pathway.SCENARIO}): {meta['vpp_mw']['year']:,.0f} MW in {meta['financial_year']} "
                  f"against {meta['vpp_mw']['2050']:,.0f} MW in 2049-50", "",
                  f"Rooftop solar (AEMO, {pathway.SCENARIO}): {meta['rooftop_twh']:.2f} TWh in {meta['financial_year']}", ""]
        if a.traces:
            import traces
            tr = traces.load({"step_hours": 2, "method": "sample", "year": y}, "2011", a.traces)
            base = sum(v for (w, r, h), v in tr["data"]["DdProf2050"].items()) * 2 / 1e6
            sh = shares(y, base, meta["rooftop_twh"], a.start_share)
            lines += [f"Renewable shares for {y}: SEM's large-scale generation {base:.2f} TWh (demand; no home losses), "
                      f"rooftop {sh['rooftop_twh']:.2f} TWh.", "",
                      f"- 82% with rooftop counted, as the national target counts it: (0.82 × ({base:.2f} + "
                      f"{sh['rooftop_twh']:.2f}) − {sh['rooftop_twh']:.2f}) / {base:.2f} = "
                      f"{100 * sh['target_large_scale']:.2f}% large-scale (fossil share {1 - sh['target_large_scale']:.4f})"]
            if "line_large_scale" in sh:
                lines += [f"- straight line from 2025's {100 * sh['line_start']:.2f}% to 70% in 2050: "
                          f"{100 * sh['line_large_scale']:.2f}% (fossil share {1 - sh['line_large_scale']:.4f})"]
            lines += [""]
    text = "\n".join(lines) + "\n"
    if a.report:
        a.report.write_text(text)
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
