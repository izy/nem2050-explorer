#!/usr/bin/env python3
"""Judge a solution's feasibility from its residuals (the ops repo's gpu/residuals.py JSON):
the largest violation and the rows over the threshold, per group of config/match-tolerances.json
"feasibility", and a verdict from the groups marked gate.

    python3 scripts/check_feasibility.py --residuals residuals.json [--residuals more.json ...]
        [--tolerances config/match-tolerances.json] [--out feasibility.json] [--summary feasibility.md] [--strict]

A gated group passes when its largest violation is at most max_abs. A gated group that matches
no rows fails, with the reason in the record and the summary, because it checked nothing. The count of rows over the
threshold is exact when max_abs is one of the levels residuals.py counts (1e-6, 1e-3, 0.01, 0.1,
1, 10, 100, 1000), and is otherwise left out. Exit status is 0 unless --strict is given and a
solution fails a gate.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEVELS = {1e-6: "over_1e-6", 1e-3: "over_1e-3", 0.01: "over_0.01", 0.1: "over_0.1", 1.0: "over_1",
          10.0: "over_10", 100.0: "over_100", 1000.0: "over_1000"}


def judge(res: dict, groups: list[dict]) -> dict:
    out = {g["group"]: {"unit": g.get("unit", ""), "max_abs_allowed": g["max_abs"], "gate": bool(g.get("gate")),
                        "rows": 0, "worst": 0.0, "at": None, "bound": None, "value": None, "over": 0,
                        "over_known": True, "equations": []} for g in groups}
    for kind, table in (("rows", res.get("rows_by_equation", {})), ("columns", res.get("columns_by_variable", {}))):
        for name, d in table.items():
            g = next((g for g in groups if bool(g.get("columns")) == (kind == "columns")
                      and any(fnmatch.fnmatchcase(name, p) for p in g["equations"])), None)
            if g is None:
                continue
            o = out[g["group"]]
            o["rows"] += d["rows"]
            o["equations"].append(name)
            key = LEVELS.get(float(g["max_abs"]))
            if key and key in d:
                o["over"] += d[key]
            else:
                o["over_known"] = False
            if d["max_abs"] > o["worst"]:
                o.update(worst=d["max_abs"], at=d["at"], bound=d["bound"], value=d["value"])
    for o in out.values():
        o["pass"] = o["worst"] <= o["max_abs_allowed"]
        o["reason"] = None
        if o["gate"] and not o["rows"]:
            # A gate that checked nothing must not say the solution balances: the names in the
            # residuals did not match the group (renamed equations, or a solution without names).
            o["pass"] = False
            o["reason"] = "no rows matched this gated group, so nothing was checked"
        if not o["over_known"]:
            o["over"] = None
    gated = [o for o in out.values() if o["gate"]]
    return {"solution": res.get("solution"), "solution_status": res.get("solution_status"),
            "feasible": all(o["pass"] for o in gated), "groups": out}


def summary_md(verdicts: list[dict]) -> str:
    lines = ["## Feasibility (residuals in the LP's own units)", ""]
    for v in verdicts:
        lines += [f"**{v['solution']}** ({v['solution_status']}): "
                  f"{'balances' if v['feasible'] else 'does NOT balance'} within the gated thresholds.", "",
                  "| group | gate | rows | largest miss | at | rows over threshold | threshold | status |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for name, o in v["groups"].items():
            if not o["rows"]:
                if o["gate"]:
                    lines.append(f"| {name} | yes | 0 | | | | {o['max_abs_allowed']:g} | fail: {o['reason']} |")
                continue
            over = "?" if o["over"] is None else f"{o['over']:,}"
            lines.append(f"| {name} | {'yes' if o['gate'] else 'no'} | {o['rows']:,} | {o['worst']:.3g} {o['unit']} | "
                         f"{o['at'] or ''} | {over} | {o['max_abs_allowed']:g} | "
                         f"{('pass' if o['pass'] else 'fail') if o['gate'] else ('within' if o['pass'] else 'above (reported only)')} |")
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--residuals", action="append", required=True)
    p.add_argument("--tolerances", default=str(ROOT / "config" / "match-tolerances.json"))
    p.add_argument("--out", default="feasibility.json")
    p.add_argument("--summary", default="feasibility.md")
    p.add_argument("--strict", action="store_true")
    a = p.parse_args()
    groups = json.loads(Path(a.tolerances).read_text())["feasibility"]["groups"]
    verdicts = [judge(json.loads(Path(r).read_text()), groups) for r in a.residuals]
    Path(a.out).write_text(json.dumps(verdicts, indent=1))
    md = summary_md(verdicts)
    Path(a.summary).write_text(md)
    print(md)
    return 1 if a.strict and not all(v["feasible"] for v in verdicts) else 0


if __name__ == "__main__":
    sys.exit(main())
