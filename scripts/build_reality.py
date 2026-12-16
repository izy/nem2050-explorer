#!/usr/bin/env python3
"""Build the data file for the reality-check preview page: site/data/reality.json.

Joins data/assumptions/reality-check.json (the record, verdicts and card words) with the published
results in site/data/site.json. Only double-checked results carry numbers; same-build estimates
never reach the page (Isaac, 16 December 2026: "Estimates stay off the page"). A case nearest the
record that has not been run and checked yet shows as "not run yet", and its number appears once
build_site.py marks it checked and this script is run again.

    python3 scripts/build_reality.py            # writes site/data/reality.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK = ROOT / "data" / "assumptions" / "reality-check.json"
SITE = ROOT / "site" / "data" / "site.json"
OUT = ROOT / "site" / "data" / "reality.json"

# The verdicts in plain words, the same for both directions (Isaac, 16 December 2026: "Same standard
# both ways"). The arrow says which way going by the record would move the cost.
LABEL = {
    "in_line": "In line with the record",
    "looks_lower": "Makes the cost look lower than the record suggests",
    "looks_higher": "Makes the cost look higher than the record suggests",
    "differs_unmeasured": "Differs from the record; effect not yet measured",
    "no_record": "No record to compare yet",
}
ARROW = {
    "looks_lower": "Going by the record would raise the cost",
    "looks_higher": "Going by the record would lower the cost",
}
GROUPS = [
    ("differs", "Differs from the record", ("looks_lower", "looks_higher")),
    ("unmeasured", "Differs, not yet measured", ("differs_unmeasured",)),
    ("in_line", "In line with the record", ("in_line",)),
    ("no_record", "No record to compare yet", ("no_record",)),
]


def result(case: dict) -> dict:
    """A case nearest the record, as the page shows it: numbers only when double-checked."""
    out = {"case": case["case"], "label": case.get("short") or case["label"], "full_label": case["label"]}
    if case.get("confidence") != "checked":
        out["status"] = "not_run"
        return out
    out.update(status="checked", change_pct=round(case["change_pct"], 3),
               annual_change_m=case.get("annual_change_m"),
               average_cost=case.get("average_cost_from_published"))
    if case.get("on_top_of"):
        t = case["on_top_of"]
        out["on_top_of"] = {"label": t["label"], "change_pct": round(t["change_pct"], 3)}
    return out


def build() -> dict:
    check = json.loads(CHECK.read_text())
    site = json.loads(SITE.read_text())
    cards_by_id = {a["id"]: a for a in site["assumptions"]}
    cards = []
    for a in check["assumptions"]:
        s = cards_by_id[a["id"]]
        cases = {c["case"]: c for c in s["cases"]}
        near = []
        for ref in a["card"]["nearest"]:
            test, name = ref.split("/")
            if test != a["id"] or name not in cases:
                raise ValueError(f"{a['id']}: nearest case {ref} is not on the site")
            near.append(result(cases[name]))
        cards.append({
            "id": a["id"], "title": s.get("short_title") or s["title"], "heading": s["title"],
            "csiro": s["csiro"], "verdict": a["verdict"], "verdict_label": LABEL[a["verdict"]],
            "arrow": ARROW.get(a["verdict"], ""), "record": a["card"]["record_line"],
            "sources": a["card"]["sources"], "nearest": near, "nearest_note": a["card"]["nearest_note"],
        })
    order = {v: i for i, (_, _, vs) in enumerate(GROUPS) for v in vs}
    cards.sort(key=lambda c: (order[c["verdict"]], int(c["id"][1:])))
    groups = [{"key": k, "title": t, "ids": [c["id"] for c in cards if c["verdict"] in vs]} for k, t, vs in GROUPS]
    return {
        "about": "Reality-check preview (not linked from the menu). Built by scripts/build_reality.py from "
                 "data/assumptions/reality-check.json and site/data/site.json; double-checked results only.",
        "base": {"label": site["base"]["label"], "average_cost": site["base"]["average_cost"],
                 "annual_cost_m": site["base"]["annual_cost_m"]},
        "groups": groups,
        "cards": cards,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    Path(args.out).write_text(json.dumps(build(), indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
