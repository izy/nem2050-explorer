#!/usr/bin/env python3
"""Build the data file the public website reads: site/data/site.json.

    python3 scripts/build_site.py [--out site/data/site.json]

Joins three sources, all in this repository:

- data/site/content.json: the page's words, the assumptions shown and which stored run answers
  each test case;
- data/targets/gencost-2026-27-draft-slcoe.csv: CSIRO's published 2050 results for the thirteen
  GenCost 2026-27 scenarios (CC BY 4.0);
- data/runs/<workflow>-<run number>/<case>/results.csv and run-record.json: our stored runs, as
  the ops workflows wrote them;
- data/results/<batch>/results.json: batches of assumption tests (scripts/compare_trial.py), each
  case with its checks and a publish flag; only cases marked publish "yes" are shown. A case's
  answer is its GPU solve, checked against its assumption's NUC re-check, or (from 15 December
  2026) its NUC solve alone, measured against the NUC base.

A test case's effect is its run against its base run, both from our copy of the model and both
in the SEM reporting view (the view CSIRO publishes), so a difference between our base and
CSIRO's rounded figure does not leak into the change. The page shows that change on top of
CSIRO's published starting point.

Between the thirteen published scenarios the cost curve is a PCHIP fit on the renewable share
(the surrogate scored in data/surrogate/loo-1.md). The curve is computed here, once, so the page
needs no maths library.

The output is deterministic: numbers are rounded and keys sorted, so tests/test_site.py can check
that the committed file matches a fresh build.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
CONTENT = ROOT / "data/site/content.json"
TARGETS = ROOT / "data/targets/gencost-2026-27-draft-slcoe.csv"
RANGES = ROOT / "data/assumptions/test-ranges.csv"
LOO = ROOT / "data/surrogate/loo-1.json"
OUT = ROOT / "site/data/site.json"
TESTS = ROOT / "data/assumptions/test-scenarios.json"
PRICES = ROOT / "data/sliders/prices.json"

# Renewable share (%) each published scenario is named for, as in scripts/surrogate_loo.py.
SHARE = {
    "Fossil97": 3, "Fossil95": 5, "Fossil90": 10, "Fossil80": 20, "Fossil70": 30,
    "Fossil60": 40, "Even": 50, "Ren60": 60, "Ren70": 70, "Ren80": 80, "Ren90": 90,
    "Ren95": 95, "Ren97": 97,
}
REPORTING_VIEWS = {"both", "csiro_reporting"}
# Only results that pass both checks are shown: checked. A case that has
# run but not passed both checks is being_checked and the page shows no number for it.
CONFIDENCE = {"checked", "being_checked", "not_tested"}
SHOWN = {"checked"}


def rnd(x: float, nd: int = 4) -> float:
    return float(round(float(x), nd))


def load_targets(path: Path = TARGETS) -> dict:
    """{(table, item): {scenario: value}}"""
    out: dict = defaultdict(dict)
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            out[(r["table"], r["item"])][r["scenario"]] = float(r["value"])
    return out


def load_run(folder: Path) -> dict:
    """{(table, item): value} from a stored run's results.csv, SEM reporting view."""
    out = {}
    with open(folder / "results.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["view"] in REPORTING_VIEWS:
                out[(r["table"], r["item"])] = float(r["value"])
    return out


def run_meta(folder: Path) -> dict:
    rec = json.loads((folder / "run-record.json").read_text())
    res = rec.get("result", {})
    return {
        "model": rec.get("model"),
        "model_commit": rec.get("model_commit"),
        "builder": rec.get("builder"),
        "solver": (rec.get("solver") or {}).get("name"),
        "status": res.get("model_status"),
        "solve_seconds": rec.get("solve_seconds"),
        "peak_mem_mb": rec.get("peak_mem_mb"),
    }


def mix(values: dict, groups: list[dict]) -> dict:
    """Generation (GWh) by public group, from {item: GWh}."""
    return {g["name"]: rnd(sum(values.get(i, 0.0) for i in g["items"]), 1) for g in groups}


def shares(m: dict) -> dict:
    total = sum(m.values()) or 1.0
    return {k: rnd(v / total * 100, 2) for k, v in m.items()}


def run_summary(folder: Path, groups: list[dict]) -> dict:
    v = load_run(folder)
    gen = {item: val for (t, item), val in v.items() if t == "generation"}
    return {
        "average_cost": v[("average_cost", "Total")],
        "annual_cost_m": v[("annual_cost", "Total")],
        "emissions_mt": v.get(("emissions", "Total")),
        "generation_gwh": v[("generation", "Total")],
        "mix_gwh": mix(gen, groups),
    }


def mix_thresholds(trial: dict) -> dict:
    """Per technology, the largest generation-share gap (percentage points) between the GPU and NUC
    answers of the same case in this batch: its base and each NUC sample.
    A mix change no bigger than this is not stated on the page."""
    if trial.get("mix_thresholds"):  # written by the trial batch itself, so the gate and the page share it
        return {t: float(v) for t, v in trial["mix_thresholds"].items()}
    pairs = [(trial["base"]["gpu"], trial["base"]["nuc"])]
    for a in trial["assumptions"]:
        ns = a["nuc_sample"]
        if "nuc" in ns:
            c = next(x for x in a["cases"] if x["case"] == ns["case"])
            pairs.append((c["gpu"], ns["nuc"]))
    techs = pairs[0][0]["generation_share_pct"].keys()
    return {t: max(abs(g["generation_share_pct"][t] - n["generation_share_pct"][t]) for g, n in pairs) for t in techs}


def sample_agrees(trial: dict, a: dict) -> bool:
    """The assumption's own NUC sample agrees; or, where the batch records that its NUC cases stand
    as the sample for a case with none of its own, every NUC case solved in the batch agrees."""
    own = (a.get("nuc_sample") or {}).get("agreement")
    if own is not None:
        return bool(own["agrees"])
    if not trial["pass_test"].get("batch_sample_covers_unsampled"):
        return False
    solved = [x["nuc_sample"]["agreement"] for x in trial["assumptions"] if (x.get("nuc_sample") or {}).get("agreement")]
    return bool(solved) and all(g["agrees"] for g in solved)


NO_MOVE_PCT = 0.01  # 1e-4 of the base, in per cent


class NotPublishable(Exception):
    """A trial case that may not go on the page yet: held, waiting for its NUC check, or moving
    against its expected direction. The page shows it as being checked, with no number."""


def answer(trial: dict, c: dict) -> tuple[str, dict, dict, dict]:
    """(where the answer came from, its checks, its summary, the base summary it is measured
    against): the GPU solve and GPU base, or a NUC solve alone and the NUC base. Batches written
    before 15 December 2026 have GPU answers only."""
    src = c.get("answer_from", "gpu")
    if src == "nuc":
        return src, c["checks"], c["result"], trial["base"]["nuc"]
    return src, c["gpu_checks"], c["gpu"], trial["base"]["gpu"]


def nuc_base_passes(trial: dict) -> bool:
    nc = trial["base"].get("nuc_checks") or {}
    return bool(nc.get("optimal") and nc.get("within_1mw"))


def first_plants(trial: dict, test: str, c: dict) -> None:
    """Restate a run solved before the first nuclear plants' costs were corrected (its definition's
    first_plants_before names the runs). Those plants are always built, so their cost is a constant in the total:
    the change is exact, and the grid stands. Changes c and its change record in place."""
    import slider_prices as sp
    from change_record import _ratio
    case = json.loads(TESTS.read_text())["tests"].get(test, {}).get("cases", {}).get(c["case"], {})
    if case.get("relabelled") and c.get("intent"):  # words corrected since the run, nothing else
        c["intent"] = dict(c["intent"], label=case["intent"]["label"])
    before = case.get("first_plants_before")
    src, chk, res, tb = answer(trial, c)
    if not before or str(chk["run_id"]) not in before["runs"]:
        return
    book = json.loads(PRICES.read_text())
    gc, _, _ = sp.conversions(book, {})
    now = sp.foak_solved(book, {"changes": case["changes"]})
    total = lambda unit: sum(f["cap"] * unit[k] * gc[k.split("|")[0]] for k, f in book["foak"].items()) / 1e6  # noqa: E731
    add = total(now) - total(sp.foak_solved(book, case))  # $ million a year
    per_mwh = add * res["average_cost_per_mwh"] / res["annual_cost_musd"]
    c["restated"] = {"why": "The first nuclear plants' costs were corrected after this run. They are always built, so only the total changes.",
                     "annual_cost_musd": rnd(add, 3), "average_cost_per_mwh": rnd(per_mwh, 4),
                     "first_plants_per_kw": {k: rnd(v / 1000, 0) for k, v in now.items()}}
    res["annual_cost_musd"] += add
    res["average_cost_per_mwh"] += per_mwh
    ch = c["change_vs_base"]
    ch["annual_cost_musd"] += add
    ch["annual_cost_pct"] += add / tb["annual_cost_musd"] * 100
    ch["average_cost_per_mwh"] += per_mwh
    if "total_cost_pct" in ch:
        base_total = ch["total_cost_musd"] / ch["total_cost_pct"] * 100
        ch["total_cost_musd"] += add
        ch["total_cost_pct"] = ch["total_cost_musd"] / base_total * 100
    if c.get("intent"):
        c["intent"] = dict(c["intent"], label=case["intent"]["label"])
    rec = c.get("change_record")
    if rec:
        ratio = _ratio([now[k] / f["cost"] for k, f in book["foak"].items()])
        fixed = sum(f["cap"] * (now[k] * gc[k.split("|")[0]] + book["gen"][k.split("|")[0]]["fom"]) for k, f in book["foak"].items()) / 1e6
        for i in rec["items"]:
            if i["kind"] == "build:forced":
                i["text"] = i["text"].split("; their first-of-a-kind cost")[0] + f"; their first-of-a-kind cost {ratio} of the data's"
        rec["model_plain"] = [re.sub(r"(fixed cost in the objective 0 \u2192 )[\d,]+", lambda m: m[1] + f"{fixed:,.0f}", x)
                              for x in rec.get("model_plain", [])]


def trial_case(path: Path, test: str, case: str, base: dict, names: list[str]) -> dict:
    """A case from a batch's results.json (data/results/<batch>/), published only if the batch
    marks it so and its checks hold here too: a GPU answer passes (Optimal, hourly balance within
    1 MW) and the NUC re-solve of its assumption's sample case agrees; a NUC answer alone counts
    (Optimal, or time-limited under a 1e-4 gap), is within 1 MW, and so is the NUC base."""
    trial = json.loads(path.read_text())
    a = next(x for x in trial["assumptions"] if x["test"] == test)
    c = next(x for x in a["cases"] if x["case"] == case)
    if "gpu_checks" not in c and "checks" not in c:
        raise NotPublishable(f"{test} {case}: not solved yet in {path}")
    first_plants(trial, test, c)
    src, chk, res, tb = answer(trial, c)
    if c.get("gate", "pass") != "pass":
        raise NotPublishable(f"{test} {case}: held ({c.get('held_reason', 'no reason given')})")
    own = c.get("nuc_check") or {}
    if src == "gpu" and own.get("needed") and not (own.get("agreement") or {}).get("agrees"):
        raise NotPublishable(f"{test} {case}: its own NUC re-check is needed and has not agreed yet")
    checked = sample_agrees(trial, a) if src == "gpu" else nuc_base_passes(trial)
    # A case published from its NUC answer alone needs the builders workflow
    # to have found that the Pyomo and linopy ports build the same LP for it (the batch's "builders").
    matched = set((trial.get("builders") or {}).get("matched", []))
    if (src == "nuc" or trial.get("builders")) and f"{test}:{case}" not in matched:
        raise NotPublishable(f"{test} {case}: no builders check showing Pyomo and linopy build the same LP")
    if not (c.get("publish") == "yes" and c.get("passes") and chk["optimal"] and chk["within_1mw"] and checked):
        raise NotPublishable(f"{test} {case}: not marked for publishing ({c.get('publish')!r}) in {path}")
    ch = c["change_vs_base"]
    intent = c.get("intent")
    if intent:
        expected = intent["expected_cost"]
        if expected not in ("up", "down", "either"):
            raise ValueError(f"{test} {case}: expected_cost must be up, down or either")
        # Total system cost (the solve's objective) where the batch gives it, else the reporting view's
        # annual cost; a move under 1e-4 of the base counts as no move.
        pct = ch.get("total_cost_pct", ch["annual_cost_pct"])
        if abs(pct) >= NO_MOVE_PCT and ((expected == "up" and pct < 0) or (expected == "down" and pct > 0)):
            raise NotPublishable(f"{test} {case}: total cost moved {pct:+.3f}% against the expected {expected}")
    thr = mix_thresholds(trial)
    share_pp = {n: ch["generation_share_pp"].get(n, 0.0) for n in names}
    moves = sorted(([n, rnd(v, 1)] for n, v in share_pp.items() if abs(v) > thr.get(n, 0.0) and abs(v) >= 0.05),
                   key=lambda m: -abs(m[1]))
    trace = {"test_id": f"{test}/{case}"}
    trace.update({k: v for k, v in (c.get("trace") or {}).items() if k in ("test_id", "test_file_version", "model_version") and v})
    pct_avg = ch["average_cost_per_mwh"] / tb["average_cost_per_mwh"] * 100
    extra = {"mix_moves": moves, "trace": trace}
    if c.get("restated"):
        extra["restated"] = c["restated"]
    if intent:
        extra["intent"] = {"label": intent["label"], "expected_cost": intent["expected_cost"]}
    if c.get("change_record"):
        rec = c["change_record"]
        extra["change_record"] = {"items": [{"kind": i["kind"], "text": i["text"]} for i in rec["items"]],
                                  "structural": bool(rec.get("structural"))}
        if rec.get("model_plain"):
            extra["change_record"]["model_plain"] = list(rec["model_plain"])
    return extra | {
        "change_pct": rnd(pct_avg, 3),
        "change_per_mwh": rnd(ch["average_cost_per_mwh"], 3),
        "annual_change_pct": rnd(ch["annual_cost_pct"], 3),
        "annual_change_m": rnd(ch["annual_cost_musd"], 0),
        "average_cost_from_published": rnd(base["average_cost"] * (1 + pct_avg / 100), 2),
        "mix_share_pct": {n: rnd(res["generation_share_pct"].get(n, 0.0), 2) for n in names},
        "base_mix_share_pct": {n: rnd(tb["generation_share_pct"].get(n, 0.0), 2) for n in names},
        "emissions_mt": rnd(res["emissions_mt"], 2),
        "base_emissions_mt": rnd(tb["emissions_mt"], 2),
        "run": f"{'/'.join(path.parts[-4:])}#{test}/{case}",
        "record": ({"gpu_run_id": chk["run_id"], "summary": chk["summary"],
                    "nuc_sample_case": a["nuc_sample"]["case"],
                    "nuc_annual_cost_rel_diff": (a["nuc_sample"].get("agreement") or {}).get("annual_cost_rel_diff"),
                    "nuc_sample": "own" if a["nuc_sample"].get("agreement") else "batch"} if src == "gpu" else
                   {"answer": "nuc", "nuc_run_id": chk["run_id"], "summary": chk["summary"],
                    "hourly_balance_worst_mw": chk.get("hourly_balance_worst_mw")}),
    }


FOAK_SCALED = re.compile(r"^(?P<build>.*); their first-of-a-kind cost × (?P<f>[0-9.]+) of the data's$")
BUILD_COST = re.compile(r"^capital cost of .* × (?P<f>[0-9.]+)$")


def same_forced_builds(c: dict, rc: dict) -> tuple[bool, str]:
    """Whether case c forces exactly the plants its reference rc forces, in the same places, at the same
    first-of-a-kind costs, or at those costs scaled only by c's own build-cost change (same factor)."""
    items = lambda cc: (cc.get("change_record") or {}).get("items", [])  # noqa: E731
    forced = lambda cc: sorted(i["text"] for i in items(cc) if i["kind"].startswith("build:"))  # noqa: E731
    mine, theirs = forced(c), forced(rc)
    if not theirs:
        return False, "the reference forces no plants"
    if mine == theirs:  # the same plants at the same costs, the data's or scaled the same (C02 low's cases)
        return True, "same plants, same costs"
    if any(FOAK_SCALED.match(t) for t in theirs):
        return False, "the reference's first plants are not at the data's costs"
    factors = {m["f"] for i in items(c) if i["kind"].startswith("cost:") and (m := BUILD_COST.match(i["text"]))}
    stripped = []
    for t in mine:
        m = FOAK_SCALED.match(t)
        if m:
            if m["f"] not in factors:
                return False, f"first-of-a-kind cost × {m['f']} is not the case's own build-cost change ({sorted(factors) or 'none'})"
            t = m["build"]
        stripped.append(t)
    if sorted(stripped) != theirs:
        return False, f"{mine} against {theirs}"
    return True, "same plants; first plants' cost scaled by the case's own build-cost change"


DEMAND_SWAP = "demand from AEMO's 2026 ISP "


def same_basis(c: dict, rc: dict) -> tuple[bool, str]:
    """Whether case c can be measured from its reference rc: both swap only the demand (C14 low and
    high from step_final, all built from AEMO's final traces), or the forced-builds rule below."""
    items = lambda cc: (cc.get("change_record") or {}).get("items", [])  # noqa: E731
    only_demand = lambda cc: bool(items(cc)) and all(  # noqa: E731
        i["kind"] == "data:swapped" and i["text"].startswith(DEMAND_SWAP) for i in items(cc))
    if only_demand(c) and only_demand(rc):
        return True, "both swap only the demand, from the same traces"
    if only_demand(c) or only_demand(rc):
        return False, "one swaps only the demand and the other does not"
    return same_forced_builds(c, rc)


UP_KINDS = {"cost:dearer", "option:removed", "limit:tightened", "build:forced"}  # can't lower total cost
DOWN_KINDS = {"cost:cheaper", "option:added", "limit:relaxed"}  # can't raise it


def own_direction(c: dict, rc: dict) -> str:
    """The way a case's own change pushes the cost on top of its reference: the change-record items
    the case has and the reference does not, by the input gate's rule (up, down or either)."""
    items = lambda cc: (cc.get("change_record") or {}).get("items", [])  # noqa: E731
    theirs = {(i["kind"], i["text"]) for i in items(rc)}
    own = {i["kind"] for i in items(c) if (i["kind"], i["text"]) not in theirs and i["kind"] != "input"}
    if own and own <= UP_KINDS:
        return "up"
    if own and own <= DOWN_KINDS:
        return "down"
    return "either"


def on_top(item: dict, path: Path, test: str, case: str, ref: dict, ref_label: str, base: dict,
           names: list[str], ref_short: str | None = None) -> dict:
    """Measure a published case against another published case of the same scenario instead of the
    base (each nuclear assumption is shown on top of the first plants being built, C01 csiro, not
    against Renewable 70%). Both answers must come from the same base solve.
    The change stays a share of the base's average cost and annual cost, so it is comparable with
    every other number on the site; the mix and emissions are compared with the reference case."""
    def entry(p, t, k):
        trial = json.loads(p.read_text())
        a = next(x for x in trial["assumptions"] if x["test"] == t)
        c = next(x for x in a["cases"] if x["case"] == k)
        first_plants(trial, t, c)
        src, _chk, res, tb = answer(trial, c)
        return trial, c, res, tb
    _, c, res, tb = entry(path, test, case)
    rtrial, rc, rres, rtb = entry(ref["path"], ref["test"], ref["case"])
    if rtb != tb:
        raise ValueError(f"{test} {case}: measured from {ref['test']} {ref['case']}, which has another base solve")
    # Only where the case builds the same forced plants, in the same places,
    # at the same first-of-a-kind costs as its reference; the change records must say exactly the same.
    # The one difference allowed (C02): the first plants' cost scaled by the
    # case's own build-cost change, the same factor as its "capital cost of ... × F" line.
    same, why = same_basis(c, rc)
    kind = "demand" if why.startswith("both swap only the demand") else "first plants"
    if not same:
        raise ValueError(f"{test} {case}: it differs from {ref['test']} {ref['case']} in more than its own change, "
                         f"so it can't be measured from it: {why}")
    d_avg = res["average_cost_per_mwh"] - rres["average_cost_per_mwh"]
    pct_avg = d_avg / tb["average_cost_per_mwh"] * 100
    d_ann = res["annual_cost_musd"] - rres["annual_cost_musd"]
    thr = mix_thresholds(json.loads(path.read_text()))
    share_pp = {n: res["generation_share_pct"].get(n, 0.0) - rres["generation_share_pct"].get(n, 0.0) for n in names}
    moves = sorted(([n, rnd(v, 1)] for n, v in share_pp.items() if abs(v) > thr.get(n, 0.0) and abs(v) >= 0.05),
                   key=lambda m: -abs(m[1]))
    ref_pct = ref["item"]["change_pct"]
    return item | {
        "on_top_of": {"test_id": f"{ref['test']}/{ref['case']}", "label": ref_label, "change_pct": ref_pct,
                      "average_cost_from_published": ref["item"]["average_cost_from_published"],
                      "kind": kind, "short": ref_short or ("first plants" if kind == "first plants" else ref_label)},  # what the chart names
        "change_pct": rnd(pct_avg, 3),
        # Which way the case's own change can push the cost on top of its reference (the card's
        # "Expected" line; the intent's own direction is against CSIRO's base).
        "expected_on_top": own_direction(c, rc),
        # The same change against the reference case itself (C14's cards state this one).
        "change_pct_vs_reference": rnd(d_avg / rres["average_cost_per_mwh"] * 100, 3),
        "change_per_mwh": rnd(d_avg, 3),
        "annual_change_pct": rnd(d_ann / tb["annual_cost_musd"] * 100, 3),
        "annual_change_m": rnd(d_ann, 0),
        "effect_per_mwh": rnd(base["average_cost"] * pct_avg / 100, 3),
        "mix_moves": moves,
        "base_mix_share_pct": {n: rnd(rres["generation_share_pct"].get(n, 0.0), 2) for n in names},
        "base_emissions_mt": rnd(rres["emissions_mt"], 2),
    }


def signed_pct(v: float) -> str:
    """A change as the page shows it: +5.6%, \u22122.9%."""
    return ("\u2212" if v < 0 else "+") + f"{abs(v):.1f}%"


def combined_case(content: dict, base: dict, root: Path, names: list[str], assumptions: list[dict]) -> dict:
    """The home page's headline: every measured real-world assumption at once, at CSIRO's own weather year
    (2011, the base's year), so it compares like for like with the base. Shown only once the run passes the
    same checks as every published case; until then it is "being worked out". The explanation and the
    weather line are filled from the published cards, and the weather is never added into the headline."""
    spec = content["site"]["what_matters"]["combined"]
    cards = {f"{a['id']}/{c['case']}": c.get("change_pct") for a in assumptions for c in a["cases"]}
    years = [cards[f"C08/{y}"] for y in range(2012, 2026) if cards.get(f"C08/{y}") is not None]
    out = {"status": "being_worked_out"}
    if len(years) == 14:
        out["weather"] = spec["weather"].format(weather_low=f"{abs(max(years)):.1f}%", weather_high=f"{abs(min(years)):.1f}%")
    c = spec["case"]
    if not c.get("result"):
        return out
    test, case = c["case"].split(":")
    try:
        item = trial_case(root / c["result"], test, case, base, names)
    except NotPublishable:
        return out
    why = spec["why"].replace("{combined}", signed_pct(item["change_pct"]))
    for k in [m[1:-1] for m in re.findall(r"\{[A-Z0-9]+/[a-z0-9_]+\}", why)]:
        if cards.get(k) is None:
            return out  # a card the explanation quotes isn't published
        why = why.replace("{" + k + "}", signed_pct(cards[k]))
    # The same figures in other years' weather, each once its own run has passed.
    years = {}
    for y, yc in (spec.get("years") or {}).items():
        if not yc.get("result"):
            continue
        try:
            yi = trial_case(root / yc["result"], *yc["case"].split(":"), base, names)
        except NotPublishable:
            continue
        own = cards.get(f"C08/{y}")
        if own is None:
            continue
        # Compared with CSIRO's settings in the same year's weather (the weather card's own run), never with 2011's.
        # Three decimals, so a figure shown to one is rounded once.
        years[y] = {"case": yc["case"], "change_pct": yi["change_pct"], "run": yi["run"],
                    "average_cost": rnd(base["average_cost"] * (1 + yi["change_pct"] / 100), 3),
                    "before": rnd(base["average_cost"] * (1 + own / 100), 3)}
    mid, low = spec.get("middle_year"), "2019"
    swap = lambda y: {"before": f"${years[y]['before']:.1f}", "after": f"${years[y]['average_cost']:.1f}"}  # noqa: E731
    if low in years and out.get("weather"):
        out["weather"] += " " + spec["years_words"].format(low_year=low, **swap(low))
    # What the swap does in every year, once all 15 have passed: the middle year's rise isn't the middle rise.
    rises = sorted([item["change_pct"] / 100 * base["average_cost"]] + [v["average_cost"] - v["before"] for v in years.values()])
    if len(rises) == 15 and rises[0] > 0 and out.get("weather"):
        out["weather"] += " " + spec["every_year"].format(least=f"${rises[0]:.1f}", mid=f"${rises[7]:.1f}", most=f"${rises[-1]:.1f}")
    # Without the middle year's run, its sentences are left out.
    fill = lambda text: text.format(**swap(mid)) if mid in years else " ".join(  # noqa: E731
        s for s in re.split(r"(?<=\.) ", text) if "{" not in s)
    return dict(out, status="worked_out", what=fill(spec["what"]), middle=fill(spec["middle"]), case=c["case"], change_pct=item["change_pct"],
                average_cost=item["average_cost_from_published"], run=item["run"], why=why, years=years)


def build(content_path: Path = CONTENT, targets_path: Path = TARGETS, root: Path = ROOT) -> dict:
    content = json.loads(content_path.read_text())
    t = load_targets(targets_path)
    groups = content["mix_groups"]
    scen = sorted(SHARE, key=SHARE.get)

    def published(s: str) -> dict:
        gen = {item: vals[s] for (table, item), vals in t.items() if table == "generation"}
        return {
            "id": s,
            "renewable_share": SHARE[s],
            "average_cost": rnd(t[("average_cost", "Total")][s], 2),
            "annual_cost_m": rnd(t[("annual_cost", "Total")][s], 0),
            "emissions_mt": rnd(t[("emissions", "Total")][s], 2),
            "generation_gwh": rnd(t[("generation", "Total")][s], 0),
            "mix_gwh": mix(gen, groups),
        }

    scenarios = [published(s) for s in scen]
    base_id = content["base"]["scenario"]
    base = next(s for s in scenarios if s["id"] == base_id)

    # Cost curve between published scenarios: PCHIP on the renewable share, every whole per cent.
    x = np.array([SHARE[s] for s in scen], dtype=float)
    y = np.array([t[("average_cost", "Total")][s] for s in scen])
    f = PchipInterpolator(x, y, extrapolate=False)
    xs = np.arange(int(x[0]), int(x[-1]) + 1)
    loo = json.loads(LOO.read_text()) if LOO.exists() else {}
    curve = {
        "method": "PCHIP on the renewable share, fitted to the thirteen published scenarios",
        "points": [[int(xi), rnd(f(xi), 2)] for xi in xs],
        "accuracy": surrogate_accuracy(loo),
    }

    rep = content["base"]["reproduced"]
    rep_folder = root / rep["run"]
    reproduced = {
        "statement": rep["statement"],
        "average_cost": rnd(load_run(rep_folder)[("average_cost", "Total")], 2),
        "run": rep["run"],
        "record": run_meta(rep_folder),
    }

    assumptions = []
    for a in content["assumptions"]:
        cases = []
        for c in a["cases"]:
            conf = c["confidence"]
            if conf not in CONFIDENCE:
                raise ValueError(f"{a['id']} {c['case']}: unknown confidence {conf!r}")
            item = {"case": c["case"], "label": c["label"], "confidence": conf}
            for k in ("short", "note", "flag"):
                if c.get(k):
                    item[k] = c[k]
            if conf in SHOWN and c.get("result"):
                names = [g["name"] for g in groups]
                try:
                    item.update(trial_case(root / c["result"], a["id"], c["case"], base, names))
                    if c.get("measured_from"):
                        # The reference case must itself be published on the page.
                        mf = c["measured_from"]
                        rt, rk = mf["case"].split(":")
                        rcontent = next(x for aa in content["assumptions"] if aa["id"] == rt
                                        for x in aa["cases"] if x["case"] == rk)
                        if rcontent.get("confidence") not in SHOWN or not rcontent.get("result"):
                            raise NotPublishable(f"{a['id']} {c['case']}: its reference {mf['case']} is not published")
                        ritem = trial_case(root / rcontent["result"], rt, rk, base, names)
                        ritem["average_cost_from_published"] = rnd(base["average_cost"] * (1 + ritem["change_pct"] / 100), 2)
                        item.update(on_top(item, root / c["result"], a["id"], c["case"],
                                           {"path": root / rcontent["result"], "test": rt, "case": rk, "item": ritem},
                                           mf["label"], base, names, mf.get("short")))
                except NotPublishable:
                    item["confidence"] = "being_checked"
            elif conf in SHOWN:
                case_run = run_summary(root / c["run"], groups)
                base_run = run_summary(root / c["base_run"], groups)
                d_avg = case_run["average_cost"] - base_run["average_cost"]
                pct_avg = d_avg / base_run["average_cost"] * 100
                pct_annual = (case_run["annual_cost_m"] / base_run["annual_cost_m"] - 1) * 100
                item.update({
                    "change_pct": rnd(pct_avg, 3),
                    "change_per_mwh": rnd(d_avg, 3),
                    "annual_change_pct": rnd(pct_annual, 3),
                    "average_cost_from_published": rnd(base["average_cost"] * (1 + pct_avg / 100), 2),
                    "mix_share_pct": shares(case_run["mix_gwh"]),
                    "base_mix_share_pct": shares(base_run["mix_gwh"]),
                    "emissions_mt": rnd(case_run["emissions_mt"], 2) if case_run["emissions_mt"] is not None else None,
                    "base_emissions_mt": rnd(base_run["emissions_mt"], 2) if base_run["emissions_mt"] is not None else None,
                    "run": c["run"],
                    "base_run": c["base_run"],
                    "run_ref": c.get("run_ref"),
                    "record": run_meta(root / c["run"]),
                })
            if item["confidence"] in SHOWN and "effect_per_mwh" not in item:
                item["effect_per_mwh"] = rnd(item["average_cost_from_published"] - base["average_cost"], 3)
            cases.append(item)
        tested = [c for c in cases if c["confidence"] in SHOWN]
        assumptions.append({
            "id": a["id"],
            "title": a["title"],
            "short_title": a.get("short_title", a["title"]),
            "csiro": a["csiro"],
            "note": a.get("note"),
            "detail": a.get("detail"),
            "why_it_matters": a.get("why_it_matters"),
            "lead": a.get("lead"),
            "cases": cases,
            "tested": len(tested),
            "being_checked": sum(c["confidence"] == "being_checked" for c in cases),
            "range_pct": [min(c["change_pct"] for c in tested), max(c["change_pct"] for c in tested)] if tested else None,
        })
    # Tested first, biggest effect first; untested keep the content file's order.
    order = {a["id"]: i for i, a in enumerate(content["assumptions"])}
    assumptions.sort(key=lambda a: (a["tested"] == 0,
                                    -max(abs(v) for v in a["range_pct"]) if a["range_pct"] else 0,
                                    order[a["id"]]))

    # The renewable target counts against demand plus network losses; the bar shows all generation,
    # which also counts spilled wind and solar output and storage losses, so the shares differ.
    fossil_groups = {"Coal", "Gas"}
    gen_total = sum(base["mix_gwh"].values())
    fossil_gen = sum(v for k, v in base["mix_gwh"].items() if k in fossil_groups)
    generation_basis = {
        "target_renewable_pct": SHARE[base_id],
        "renewable_pct_of_generation": rnd((1 - fossil_gen / gen_total) * 100, 1),
        "fossil_pct_of_generation": rnd(fossil_gen / gen_total * 100, 1),
        "generation_twh": rnd(gen_total / 1000, 1),
        "fossil_groups": sorted(fossil_groups),
    }

    # Mix thresholds, one set per trial batch the page draws on.
    trials = sorted({c["result"] for a in content["assumptions"] for c in a["cases"] if c.get("result")})
    mix_thr = {t: {k: rnd(v, 3) for k, v in mix_thresholds(json.loads((root / t).read_text())).items()} for t in trials}

    return {
        "site": content["site"],
        "mix_thresholds_pp": mix_thr,
        "generation_basis": generation_basis,
        "base": {**base, "label": content["base"]["label"], "why": content["base"]["why"], "reproduced": reproduced},
        "mix_groups": [{k: g[k] for k in ("name", "note") if k in g} for g in groups],
        "scenarios": scenarios,
        "curve": curve,
        "assumptions": assumptions,
        "combined": combined_case(content, base, root, [g["name"] for g in groups], assumptions),
    }


def surrogate_accuracy(loo: dict) -> dict:
    """Mean and worst leave-one-out error on average cost for interior scenarios, PCHIP."""
    ac = loo.get("summary", {}).get("pchip", {}).get("average_cost_pct_interior", {})
    return {"mean_pct": ac.get("mean_abs"), "max_pct": ac.get("max_abs"),
            "source": "data/surrogate/loo-1.md"}


def dumps(data: dict) -> str:
    return json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def updated(root: Path = ROOT) -> dict:
    """When the results were last updated, for the shared footer (assets/chrome.js reads results_date):
    the newest builders-check date among the stored trials, so it moves only when results do."""
    from datetime import datetime
    dates = []
    for f in sorted((root / "data" / "trials").glob("*.json")):
        d = (json.loads(f.read_text()).get("builders") or {}).get("date")
        if d:
            dates.append(datetime.strptime(d, "%d %B %Y").date())
    return {"about": "When the results on gencost2050.au were last updated: the newest builders-check date among "
                     "data/trials (scripts/build_site.py); the shared footer shows it.",
            "results_date": max(dates).isoformat() if dates else None}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(dumps(build()))
    (args.out.parent / "updated.json").write_text(dumps(updated()))
    print(f"wrote {args.out} and updated.json")


if __name__ == "__main__":
    main()
