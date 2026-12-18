#!/usr/bin/env python3
"""The input checks on a both-ways test result.

The 1 MW check says whether the solver solved; these say whether the case did what it meant to:

  gate        a result is held if its total cost moves against the case's expected direction, or if
              its change record (scripts/change_record.py) does something the label doesn't say:
              a kind of change the intent does not list, a listed kind the record does not show, a
              record whose kinds make the cost direction certain where the intent says otherwise,
              an input the record cannot name, an edit that did not reach the built model, or a run
              whose case definition differs from the test file's. Held results and the three biggest
              movers go for review; the rest go on the site with label and record side by side.
  nuc sample  the cases to re-check on the NUC: at least one of each kind of change, every 'either'
              case, every held result and the three biggest movers.
  mix         a threshold per technology from GPU and NUC pairs that agree on cost (the largest
              generation share gap seen); a mix change is stated only above it.

Total cost is the solve's own objective (result.objective in the run record): every cost at the
case's own prices, carbon charges included, not $/MWh or the csiro_reporting view. A move smaller
than 1e-4 of the base (the solves' tolerance) is no move and fits any expected direction.
"""
from __future__ import annotations

NO_MOVE = 1e-4
KIND_NAME = {"cost": "cost scaling", "option": "adding an option", "limit": "changing a limit",
             "build": "forcing a build", "data": "swapping data", "time_steps": "changing time steps"}
UP = {"cost:dearer", "option:removed", "limit:tightened", "build:forced"}  # can't lower total cost
DOWN = {"cost:cheaper", "option:added", "limit:relaxed"}  # can't raise it
DEFINITION_KEYS = ("changes", "weather_year", "weather_years", "traces", "model", "regions", "demand", "pathway")


def kind_names(record: dict) -> list[str]:
    """The six kinds of change (the rule's names) the record shows."""
    out = []
    for it in record.get("items", []):
        fam = it["kind"].split(":")[0]
        name = KIND_NAME.get(fam)
        if name and name not in out:
            out.append(name)
    return out


def record_direction(record: dict) -> str:
    """The way the record's changes push total cost when the rules make it certain: 'up', 'down',
    'none' (nothing changed) or 'either'."""
    kinds = {it["kind"] for it in record.get("items", []) if it["kind"] not in ("input",)}
    if not kinds:
        return "none"
    if kinds <= UP:
        return "up"
    if kinds <= DOWN:
        return "down"
    return "either"


def definition(case: dict | None) -> dict:
    return {k: case.get(k) for k in DEFINITION_KEYS if case and case.get(k) not in (None, [], {})}


def judge(intent: dict | None, record: dict | None, cost_change_rel: float | None,
          run_case: dict | None = None, file_case: dict | None = None) -> tuple[str, list[str]]:
    """'pass' or 'held', with the reasons it is held."""
    why = []
    if not intent:
        why.append("no hand-written intent in the test file")
    if not record:
        why.append("no change record")
    if why:
        return "held", why
    if run_case is not None and file_case is not None and definition(run_case) != definition(file_case):
        why.append("the run used a different case definition from the test file's")
    unknown = [it["text"] for it in record["items"] if it["kind"] == "unknown"]
    if unknown:
        why.append("the record has changes it cannot name: " + "; ".join(unknown))
    if record.get("model") is None:
        why.append("the built model was not compared with the base")
    elif record["items"] and not _model_changed(record):
        why.append("the inputs changed but the built model did not")
    elif not record["items"] and _model_changed(record):
        why.append("the built model changed although no input did")
    said, done = set(intent.get("kinds", [])), set(kind_names(record))
    if done - said:
        why.append("the record does what the label doesn't say: " + ", ".join(sorted(done - said)))
    if said - done:
        why.append("the label says what the record doesn't do: " + ", ".join(sorted(said - done)))
    exp = intent.get("expected_cost")
    rd = record_direction(record)
    if exp in ("up", "down") and rd not in (exp,):
        why.append(f"the label expects cost {exp}, but the record's changes make it {rd}"
                   + (" (not certain)" if rd == "either" else ""))
    if cost_change_rel is None:
        why.append("no total cost to compare")
    elif exp == "up" and cost_change_rel < -NO_MOVE:
        why.append(f"total cost fell {cost_change_rel * 100:.3f}% where the label expects up")
    elif exp == "down" and cost_change_rel > NO_MOVE:
        why.append(f"total cost rose {cost_change_rel * 100:.3f}% where the label expects down")
    return ("held" if why else "pass"), why


def _model_changed(record: dict) -> bool:
    return record.get("model_plain", []) not in ([], ["no difference: the built model is the base's"],
                                                 ["built model not compared"])


def biggest_movers(cases: list[dict], n: int = 3) -> list[str]:
    """Case ids by size of total cost change, largest first. cases: [{id, cost_change_rel}]."""
    have = [c for c in cases if c.get("cost_change_rel") is not None]
    return [c["id"] for c in sorted(have, key=lambda c: -abs(c["cost_change_rel"]))[:n]]


def nuc_sample(cases: list[dict]) -> dict[str, list[str]]:
    """Which cases need a NUC re-check, and why. cases: [{id, kinds, expected_cost, gate,
    cost_change_rel, nuc_checked}] in the batch's order. A kind already covered by a checked case
    needs no other; otherwise the first case of that kind is picked."""
    need: dict[str, list[str]] = {}
    add = lambda cid, why: need.setdefault(cid, []).append(why)
    for kind in KIND_NAME.values():
        of_kind = [c for c in cases if kind in c.get("kinds", [])]
        if of_kind and not any(c.get("nuc_checked") for c in of_kind):
            add(of_kind[0]["id"], f"first of its kind ({kind})")
        elif of_kind:
            add(next(c for c in of_kind if c.get("nuc_checked"))["id"], f"covers its kind ({kind})")
    for c in cases:
        if c.get("expected_cost") == "either":
            add(c["id"], "expected cost 'either'")
        if c.get("gate") == "held":
            add(c["id"], "held")
    for cid in biggest_movers(cases):
        add(cid, "one of the three biggest movers")
    return need


def mix_thresholds(pairs: list[tuple[dict, dict]]) -> dict[str, float]:
    """Per technology, the largest generation share gap (percentage points) between GPU and NUC
    answers that agree on cost. pairs: [(gpu share by tech, nuc share by tech)], shares in percent."""
    out: dict[str, float] = {}
    for g, n in pairs:
        for t in set(g) | set(n):
            out[t] = max(out.get(t, 0.0), abs(g.get(t, 0.0) - n.get(t, 0.0)))
    return {t: round(v, 4) for t, v in sorted(out.items())}


def mix_statement(change_pp: dict[str, float], thresholds: dict[str, float]) -> dict:
    """The mix changes the site may state: only those bigger than the technology's threshold."""
    moved = {t: round(v, 2) for t, v in change_pp.items() if abs(v) > thresholds.get(t, 0.0) and abs(v) >= 0.005}
    if not moved:
        return {"moves": {}, "text": "the mix barely moves"}
    parts = [f"{t.lower()} {'+' if v > 0 else '−'}{abs(v):.{1 if abs(v) >= 0.1 else 2}f} points" for t, v in sorted(moved.items(), key=lambda kv: -abs(kv[1]))]
    return {"moves": moved, "text": "generation share: " + ", ".join(parts)}
