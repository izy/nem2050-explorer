#!/usr/bin/env python3
"""Build the data file for the reality-check preview page: site/data/reality.json.

Joins data/assumptions/reality-check.json (the record, verdicts and card words) with the published
results in site/data/site.json. Only double-checked results carry numbers; same-build estimates
never reach the page (estimates stay off the page). A case nearest the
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

# The verdicts in plain words, the same for both directions (the same standard both ways). The arrow says which way going by the record would move the cost.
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
# What each card's number measures.
BASIS = {
    "at_record": "going by what has happened",
    "record_range": "in line with what has happened",
    "gencost_range": "a forecast",
    "not_measured": "not yet compared with the real world",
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


INDEX_WORDS = {"AU": "Australian consumer prices (ABS)", "US": "US consumer prices (BLS CPI-U)",
               "UK": "UK consumer prices (ONS CPI)", "FR": "French consumer prices (INSEE)"}


def money(x: float, unit: str) -> str:
    """A$ amount for the page: per-unit figures to a sensible step, totals in millions or billions."""
    if unit:
        step = 100 if x >= 5000 else (10 if x >= 1000 else 1)
        return f"${round(x / step) * step:,.0f} {unit}" if x >= 10 else f"${x:,.2f} {unit}"
    if x >= 1e9:
        return f"${x / 1e9:,.1f} billion"
    return f"${x / 1e6:,.0f} million"


def money_lines(items: list) -> list:
    """Each restated record cost as the page shows it: the figure as published, then in 2026 money and how."""
    out = []
    for it in items:
        line = {"label": it["label"], "now": f"about {money(it['aud_2026'], it['unit'])} in 2026 money"}
        if it["currency"] != "AUD":
            line["then"] = f"{money(it['aud_then'], it['unit'])} at today's exchange rate, without inflation"
        line["how"] = f"{INDEX_WORDS[it['index']]} since {it['money_year']}: \u00d7{it['factor']:.2f}"
        out.append(line)
    return out


def pct(x: float) -> str:
    """One figure as the page shows it: no change, or a signed percentage with a true minus sign."""
    r = round(x, 1)
    if r == 0:
        return "no change"
    return ("+" if r > 0 else "\u2212") + f"{abs(r):.1f}%"


def size_text(size: dict) -> str:
    """The number beside a card's title: one figure, or a range from the smaller move to the larger
    (negative first where the ends differ in sign), so "\u22120.7% to \u22125.4%" and "\u22123.3% to +3.5%"."""
    lo, hi = size["low_pct"], size["high_pct"]
    if lo is None:
        return "not yet compared"
    est = {e["pct"] for e in size.get("estimates", [])}
    show = lambda x: ("about " if x in est else "") + pct(x)
    if pct(lo) == pct(hi):
        return show(lo)
    if lo < 0 < hi:
        a, b = lo, hi
    else:
        a, b = sorted((lo, hi), key=abs)
    return f"{show(a)} to {show(b)}"


def estimate_text(size: dict) -> str:
    """Says which figure beside the title is a slider estimate, quoted until a run backs it."""
    ests = size.get("estimates", [])
    return "; " + " and ".join(pct(e["pct"]) for e in ests) + " is an estimate until a run backs it" if ests else ""


def magnitude(size: dict):
    """How far the assumption moves the cost, whichever way; None when not measured yet."""
    if size["low_pct"] is None:
        return None
    return max(abs(size["low_pct"]), abs(size["high_pct"]))


def sections(cards: list, ranking: dict, base: dict, first_plants_pct: float) -> list:
    """The page's order: the main list by size, nuclear on its own, small effects, then not measured."""
    small = ranking["small_under_pct"]
    nuclear = set(ranking["nuclear"])
    key = lambda c: (-magnitude(c["size"]), int(c["id"][1:]))
    measured = [c for c in cards if magnitude(c["size"]) is not None]
    per_mwh = base["average_cost"] * small / 100
    notes = {
        "main": "The number by each title is how far going by what has actually happened moves the 70% grid's 2050 cost. "
                "Where CSIRO's choice already matches what has happened, it is the widest spread of what has happened; "
                "where the assumption is a forecast, the spread of the forecasts. Bigger moves come first, whichever way they go.",
        "nuclear": f"The 70% grid builds no nuclear. Building the first plants adds {first_plants_pct:.1f}% at CSIRO's costs; "
                   "how much nuclear plants run is measured on top of that.",
        "small": f"Under {small:g}% either way: about ${per_mwh:.2f} per MWh, or {per_mwh / 10:.2f} cents a kWh.",
        "unmeasured": "Our tests have results for these, but they haven't yet been set against what has actually happened, so they aren't ranked.",
    }
    out = [
        {"key": "main", "title": "Largest effects first",
         "ids": [c["id"] for c in sorted(measured, key=key) if c["id"] not in nuclear and magnitude(c["size"]) >= small]},
        {"key": "nuclear", "title": "If nuclear is built",
         "ids": [c["id"] for c in sorted(measured, key=key) if c["id"] in nuclear]},
        {"key": "small", "title": f"Small effects (under {small:g}%)",
         "ids": [c["id"] for c in sorted(measured, key=key) if c["id"] not in nuclear and magnitude(c["size"]) < small]},
        {"key": "unmeasured", "title": "Not yet compared with the real world",
         "ids": [c["id"] for c in sorted(cards, key=lambda c: int(c["id"][1:])) if magnitude(c["size"]) is None]},
    ]
    for sec in out:
        sec["note"] = notes[sec["key"]]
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
            "csiro": s["csiro"], "note": s.get("note"), "verdict": a["verdict"], "verdict_label": a["card"].get("label") or LABEL[a["verdict"]],  # a card whose effect is nil on the 70% grid says so itself
            # No arrow where the effect is nil or not yet worked out: a direction with no effect reads wrong.
            "arrow": ARROW.get(a["verdict"], "") if round(magnitude(a["size"]) or 0, 1) else "", "record": a["card"]["record_line"],
            "sources": a["card"]["sources"], "nearest": near, "nearest_note": a["card"]["nearest_note"],
            "size": dict({k: a["size"][k] for k in ("basis", "low_pct", "high_pct")},
                         about_ends=[e["end"] for e in a["size"].get("estimates", [])]),
            "money": money_lines(a.get("in_2026_money", [])),
            "size_text": size_text(a["size"]),
            # A card whose number isn't the record itself says what it is instead (C06: hourly steps).
            "basis_text": (a["size"].get("basis_words") or BASIS[a["size"]["basis"]]) + (", with the first nuclear plants built" if a["size"].get("on_top_of_first_plants") else "")
                          + estimate_text(a["size"]),
        })
    # The page's order: biggest move first whichever way, nuclear on its own,
    # small effects, then not measured yet (never ranked as zero). The verdict groups follow the same order.
    first = next(c for c in cards_by_id["C01"]["cases"] if c["case"] == "csiro")["change_pct"]
    secs = sections(cards, check["ranking"], site["base"], first)
    rank = {i: n for n, i in enumerate(i for sec in secs for i in sec["ids"])}
    cards.sort(key=lambda c: rank[c["id"]])
    groups = [{"key": k, "title": t, "ids": [c["id"] for c in cards if c["verdict"] in vs]} for k, t, vs in GROUPS]
    return {
        "about": "Reality-check page (linked from the menu). Built by scripts/build_reality.py from "
                 "data/assumptions/reality-check.json and site/data/site.json; double-checked results only.",
        "base": {"label": site["base"]["label"], "average_cost": site["base"]["average_cost"],
                 "annual_cost_m": site["base"]["annual_cost_m"]},
        "groups": groups,
        "sections": secs,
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
