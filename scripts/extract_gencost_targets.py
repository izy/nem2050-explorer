#!/usr/bin/env python3
"""Extract CSIRO's published 2050 SLCOE results into a long CSV of match targets.

Reads the "SLCOE Summary Results" sheet of the GenCost 2026-27 consultation draft
appendix tables (CSIRO Data Access Portal, collection csiro:44228, CC BY 4.0) and writes
one row per (table, item, scenario):

    table,item,unit,scenario,value

Tables: annual_cost (2026 $m), average_cost (2026 $/MWh), capacity (GW),
generation (GWh), emissions (MtCO2e). Scenario names are written as the SEM model names
them (Fossil97 ... Even ... Ren97).

    python3 scripts/extract_gencost_targets.py <appendix.xlsx> <out.csv>
"""
from __future__ import annotations

import csv
import re
import sys

import openpyxl

SHEET = "SLCOE Summary Results"
TABLES = {
    "Annual expenditure by component": "annual_cost",
    "Average cost by component": "average_cost",
    "Capacity by technology": "capacity",
    "Generation by technology": "generation",
    "Greenhouse gas emissions by technology": "emissions",
}


def model_scenario(label: str) -> str:
    """'Fossil 97%' -> Fossil97, 'Even mix' -> Even, 'Renewable 60%' -> Ren60."""
    label = label.strip()
    if label.lower().startswith("even"):
        return "Even"
    m = re.fullmatch(r"(Fossil|Renewable)\s+(\d+)%", label)
    if not m:
        raise ValueError(f"unknown scenario label {label!r}")
    return ("Fossil" if m.group(1) == "Fossil" else "Ren") + m.group(2)


def extract(path: str) -> list[dict]:
    ws = openpyxl.load_workbook(path, data_only=True, read_only=True)[SHEET]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    out: list[dict] = []
    table = unit = None
    scen_cols: dict[int, str] = {}
    for row in rows:
        first = row[0] if row else None
        if isinstance(first, str) and first.strip() in TABLES:
            table, unit, scen_cols = TABLES[first.strip()], None, {}
            continue
        if table is None:
            continue
        cells = {j: c for j, c in enumerate(row) if c is not None}
        if not cells:
            continue
        labels = {j: c for j, c in cells.items() if isinstance(c, str)}
        if unit is None and len(cells) == 1 and labels:
            unit = next(iter(labels.values())).strip()
            continue
        if not scen_cols and labels and all(isinstance(c, str) for c in cells.values()) and len(cells) > 1:
            scen_cols = {j: model_scenario(c) for j, c in cells.items()}
            continue
        if scen_cols:
            item_col = min(scen_cols) - 1
            item = row[item_col] if item_col < len(row) else None
            if not isinstance(item, str) or item.strip().lower() == "of which:":
                continue
            for j, scen in scen_cols.items():
                v = row[j] if j < len(row) else None
                if isinstance(v, (int, float)):
                    out.append({"table": table, "item": item.strip(), "unit": unit,
                                "scenario": scen, "value": v})
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    rows = extract(argv[1])
    found = {r["table"] for r in rows}
    missing = set(TABLES.values()) - found
    if missing:
        print(f"tables not found: {sorted(missing)}", file=sys.stderr)
        return 1
    with open(argv[2], "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["table", "item", "unit", "scenario", "value"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} targets to {argv[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
