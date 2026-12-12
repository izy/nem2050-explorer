#!/usr/bin/env python3
"""Compare one or more runs' results with CSIRO's published targets.

    python3 scripts/compare_results.py --results results.csv [--results more.csv ...]
        [--tolerances config/match-tolerances.json] [--targets <csv>] [--view csiro_reporting]
        [--out comparison.csv] [--summary comparison.md] [--strict]

Only scenarios present in the results are compared. A target with no matching result
row is reported as "missing" and does not pass a gate. Each scenario gets a verdict:
"match", "mix check needed" (every cost rule passes but a mix rule does not; see mix_check
in the tolerances file) or "cost mismatch". Exit status is 0 unless --strict is given and
a scenario is not a match.
"""
from __future__ import annotations

import argparse
import csv
import fnmatch
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def rule_for(rules: list[dict], table: str, item: str) -> dict | None:
    for r in rules:
        if fnmatch.fnmatchcase(table, r["table"]) and fnmatch.fnmatchcase(item, r["item"]):
            return r
    return None


def compare(targets: list[dict], results: dict[tuple, float], rules: list[dict]) -> list[dict]:
    scenarios = {k[2] for k in results}
    out = []
    for t in targets:
        if t["scenario"] not in scenarios:
            continue
        key = (t["table"], t["item"], t["scenario"])
        rule = rule_for(rules, t["table"], t["item"])
        target = float(t["value"])
        row = {"table": t["table"], "item": t["item"], "unit": t["unit"], "scenario": t["scenario"],
               "target": target, "result": "", "diff": "", "rel_diff": "", "allowed": "",
               "gate": bool(rule and rule.get("gate")), "group": (rule or {}).get("group", ""), "status": ""}
        if key not in results:
            row["status"] = "missing"
        else:
            res = results[key]
            diff = res - target
            allowed = max(rule.get("abs", 0.0), rule.get("rel", 0.0) * abs(target)) if rule else 0.0
            row.update(result=round(res, 6), diff=round(diff, 6),
                       rel_diff=round(diff / target, 6) if target else "",
                       allowed=round(allowed, 6),
                       status="pass" if abs(diff) <= allowed + 1e-9 else "fail")
        out.append(row)
    return out


def verdicts(rows: list[dict]) -> dict[str, str]:
    """match, mix check needed (costs pass, mix does not), or cost mismatch, per scenario."""
    out = {}
    for s in sorted({r["scenario"] for r in rows}):
        bad = {r["group"] for r in rows if r["scenario"] == s and r["gate"] and r["status"] != "pass"}
        out[s] = "cost mismatch" if "cost" in bad or not bad <= {"mix"} else ("mix check needed" if bad else "match")
    return out


def summary_md(rows: list[dict], view: str) -> str:
    gated = [r for r in rows if r["gate"]]
    bad = [r for r in gated if r["status"] != "pass"]
    lines = [f"## Match against CSIRO's published results ({view})", "",
             f"Gated rows: {len(gated)}, passed {len(gated) - len(bad)}, failed or missing {len(bad)}.", "",
             "| Scenario | Verdict |", "| --- | --- |"]
    lines += [f"| {s} | {v} |" for s, v in verdicts(rows).items()]
    lines.append("")
    totals = [r for r in rows if r["item"] == "Total" and r["table"] in ("average_cost", "annual_cost")]
    if totals:
        lines += ["| Scenario | Table | Target | Result | Difference | Status |", "| --- | --- | --- | --- | --- | --- |"]
        for r in totals:
            rel = f"{r['rel_diff'] * 100:+.2f}%" if isinstance(r["rel_diff"], float) else ""
            lines.append(f"| {r['scenario']} | {r['table']} ({r['unit']}) | {r['target']:g} | {r['result']} | {rel} | {r['status']} |")
        lines.append("")
    if bad:
        lines += ["Gated rows that did not pass:", "", "| Scenario | Table | Item | Target | Result | Allowed | Status |",
                  "| --- | --- | --- | --- | --- | --- | --- |"]
        for r in bad[:60]:
            lines.append(f"| {r['scenario']} | {r['table']} | {r['item']} | {r['target']:g} | {r['result']} | {r['allowed']} | {r['status']} |")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--results", action="append", required=True)
    p.add_argument("--tolerances", default=str(ROOT / "config" / "match-tolerances.json"))
    p.add_argument("--targets")
    p.add_argument("--view")
    p.add_argument("--out", default="comparison.csv")
    p.add_argument("--summary", default="comparison.md")
    p.add_argument("--strict", action="store_true")
    a = p.parse_args()

    tol = json.loads(Path(a.tolerances).read_text())
    view = a.view or tol.get("view", "csiro_reporting")
    targets_path = Path(a.targets) if a.targets else ROOT / tol["targets"]
    with open(targets_path, newline="") as f:
        targets = list(csv.DictReader(f))
    results: dict[tuple, float] = {}
    for path in a.results:
        with open(path, newline="") as f:
            for r in csv.DictReader(f):
                if r.get("view", "both") in ("both", view):
                    results[(r["table"], r["item"], r["scenario"])] = float(r["value"])

    rows = compare(targets, results, tol["rules"])
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["table"])
        w.writeheader()
        w.writerows(rows)
    md = summary_md(rows, view)
    Path(a.summary).write_text(md + "\n")
    print(md)
    v = verdicts(rows)
    return 1 if (a.strict and (not rows or any(x != "match" for x in v.values()))) else 0


if __name__ == "__main__":
    sys.exit(main())
