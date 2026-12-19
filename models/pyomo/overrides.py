"""Input overrides for the both-ways tests C01 to C20 (data/assumptions/test-scenarios.json).

A test case is a list of changes to one scenario's inputs, applied after the scenario's own data
assignments (SEModel2050GenCost_pyomo.scenario_param_data), so a change always wins over the
GAMS code's overrides (fleet caps, the 4.4 $/GJ coal price, the exclusion of nuclear and CCS).

A change is one of:

    {"param": P, "index": I, "value": x}        set P[k] = x for every key k that I selects
    {"param": P, "index": I, "scale": x}        P[k] = P[k] * x
    {"param": P, "index": I, "restore": true}   P[k] = the value in DataUpLoad2050.gdx (undoes a
                                                code override, such as nuclear's exclusion)
    {"param": P, "index": I, "restore_from": Q} P[k] = Q[k] from DataUpLoad2050.gdx, for the keys
                                                of Q that I selects (FOAK capacity placed as
                                                existing capacity, as GAMS line 422 does);
                                                with "factor": f, P[k] = Q[k] * f
    {"scalar": S, "value": x}                   a scalar, such as DiscountRate
    {"rate_by_tech": {tech: rate}, "default": r} a discount rate for each technology's annuity

I selects keys: "*" (every key P has), one key (a string, or a list for a tuple key),
{"keys": [key, ...]}, or {"first": name or [names]} (every key whose first element is one of
the names; with "second": name or [names], only those whose second element is one of those too). Every
key must already exist in P: a change that names a missing key is refused, so a typo cannot
silently do nothing. "add": true on a "value" change lets it add one-dimensional keys that P lacks
(a capital cost for a technology the data price at nothing), and only those.

When a change touches the discount rate, an economic life or a construction period, the
annuity factors are computed again with LoadData2050.gms lines 483-485:

    (1+r)^build * r(1+r)^life / ((1+r)^life - 1)

A case may also set "weather_year" (2011 to 2025), "model": options for extensions.py (model
changes that are off unless asked for), "traces": {"step_hours": 2, 1 or 0.5, "method": "sample"
or "mean"} (traces.py: dt becomes the step and the demand, wind, solar and hydro traces come from
a file scripts/build_traces.py writes), "weather_years": [2011, ...] (multiyear.py: one system
operated through several weather years), "regions": {"aggregate": "states"} (regions.py: each
state as one region, test C10 aggregated), "demand": {"source": "aemo-isp2026", "scenario":
"step_change", "slower_growth" or "accelerated_transition"} (demand.py: AEMO's 2026 ISP demand in
place of CSIRO's, from a file scripts/build_demand.py writes), and list "requires": model changes it needs that are not
built yet. A case with an empty "requires" is run-ready, unless it is "report_only": the name of a
script that computes the case from a solved run's results, with no solve of its own.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

DEFAULT_FILE = Path(__file__).resolve().parents[2] / "data" / "assumptions" / "test-scenarios.json"

# Inputs the annuity factors are computed from (LoadData2050.gms lines 483-485).
CONVERSION_INPUTS = {"DiscountRate", "ElecConvEconomicLife_Yrs", "ElecStoEconomicLife_Yrs",
                     "ElecConvConstructPeriod_Yrs", "ElecStoConstructPeriod_Yrs",
                     "TxEconomicLife_Yrs", "TxConstructPeriod_Yrs"}
CHANGE_KINDS = ("value", "scale", "restore", "restore_from")


class CaseError(ValueError):
    pass


def load(path: Path | str | None = None) -> dict:
    path = Path(path) if path else DEFAULT_FILE
    data = json.loads(path.read_text())
    root = DEFAULT_FILE.parents[2]
    shown = path.resolve().relative_to(root) if path.resolve().is_relative_to(root) else path
    data["_file"] = {"path": str(shown), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    return data


def get_case(tests: dict, test_id: str, case: str) -> dict:
    t = tests["tests"].get(test_id)
    if t is None:
        raise CaseError(f"unknown test {test_id!r}; expected one of {sorted(tests['tests'])}")
    c = t["cases"].get(case)
    if c is None:
        raise CaseError(f"test {test_id} has no case {case!r}; expected one of {sorted(t['cases'])}")
    return {**c, "test": test_id, "case": case, "file": tests.get("_file")}


def run_ready(case: dict) -> bool:
    """A case the model can be built and solved for. A "report_only" case (C15's rooftop cost) needs
    no solve: it names the script that computes it from a run's results."""
    return not case.get("requires") and not case.get("report_only")


def annuity(rate: float, life: float, build: float) -> float:
    if rate == 0:
        return 1.0 / life
    g = (1 + rate) ** life
    return (1 + rate) ** build * rate * g / (g - 1)


def _keys(param: str, table: dict, index) -> list:
    if index == "*":
        return list(table)
    if isinstance(index, dict) and "first" in index:
        names = index["first"]
        names = {names} if isinstance(names, str) else set(names)
        # "second" narrows to keys whose second element is one of these (a technology in some regions).
        second = index.get("second")
        second = None if second is None else ({second} if isinstance(second, str) else set(second))
        keys = [k for k in table if isinstance(k, tuple) and k[0] in names and (second is None or (len(k) > 1 and k[1] in second))]
        if not keys:
            raise CaseError(f"{param}: no keys start with {sorted(names)}" + (f" then {sorted(second)}" if second else ""))
        return keys
    items = index["keys"] if isinstance(index, dict) else [index]
    keys = [tuple(k) if isinstance(k, list) else k for k in items]
    missing = [k for k in keys if k not in table]
    if missing:
        raise CaseError(f"{param}: keys not in the data: {missing[:5]}")
    return keys


def apply_scalars(case: dict, sv: dict) -> dict:
    """The scalar values the abstract model is built with, after the case's scalar changes."""
    sv = dict(sv)
    touched = False
    if case.get("weather_years"):  # change T4: several weather years in one run
        import multiyear
        sv["WeatherYearCount"] = len(multiyear.check_case(case))
    if case.get("traces"):  # change T3: dt is the traces' step
        import traces
        sv["dt"], _ = traces.check_spec(case["traces"])
    for ch in case.get("changes", []):
        if "scalar" in ch:
            if ch["scalar"] not in sv:
                raise CaseError(f"unknown scalar {ch['scalar']!r}")
            sv[ch["scalar"]] = float(ch["value"])
            touched = touched or ch["scalar"] in CONVERSION_INPUTS
    if touched:
        sv["TxCapCostConversion"] = annuity(sv["DiscountRate"], sv["TxEconomicLife_Yrs"], sv["TxConstructPeriod_Yrs"])
    return sv


def apply(case: dict, pd_: dict, raw: dict, sv: dict) -> tuple[dict, list]:
    """One scenario's parameter data with the case applied. pd_ (from scenario_param_data) and raw
    (the whole of DataUpLoad2050.gdx) are not changed. sv is the scalar data after apply_scalars.
    Returns the new data and a log: one entry per change, with how many values it set."""
    out = dict(pd_)
    log = []
    recompute = False
    rates = None
    for ch in case.get("changes", []):
        if "scalar" in ch:
            recompute = recompute or ch["scalar"] in CONVERSION_INPUTS
            log.append({"scalar": ch["scalar"], "value": sv[ch["scalar"]]})
            continue
        if "rate_by_tech" in ch:
            rates = (ch["rate_by_tech"], float(ch["default"]))
            recompute = True
            log.append({"rate_by_tech": len(ch["rate_by_tech"])})
            continue
        p = ch["param"]
        kinds = [k for k in CHANGE_KINDS if k in ch]
        if len(kinds) != 1:
            raise CaseError(f"{p}: a change needs exactly one of {CHANGE_KINDS}, found {kinds}")
        if "restore_from" in ch:
            src = raw[ch["restore_from"]]
            keys = _keys(ch["restore_from"], src, ch.get("index", "*"))
            table = dict(out.get(p, {}))
            f = float(ch.get("factor", 1.0))
            for k in keys:
                table[k] = float(src[k]) * f
        else:
            if p not in out:
                raise CaseError(f"unknown parameter {p!r}")
            table = dict(out[p])
            if ch.get("add"):
                if "value" not in ch or not isinstance(ch.get("index"), str):
                    raise CaseError(f"{p}: \"add\" goes with \"value\" and one string key")
                table.setdefault(ch["index"], 0.0)
            keys = _keys(p, table, ch.get("index", "*"))
            for k in keys:
                if "value" in ch:
                    table[k] = float(ch["value"])
                elif "scale" in ch:
                    table[k] = float(table[k]) * float(ch["scale"])
                else:
                    if k not in raw.get(p, {}):
                        raise CaseError(f"{p}: {k} is not in DataUpLoad2050.gdx, nothing to restore")
                    table[k] = float(raw[p][k])
        out[p] = table
        recompute = recompute or p in CONVERSION_INPUTS
        log.append({"param": p, kinds[0]: ch[kinds[0]], "values_set": len(keys)})
    if recompute:
        r0 = sv["DiscountRate"]
        rate = (lambda t: rates[0].get(t, rates[1])) if rates else (lambda t: r0)
        out["ElecConvCapCostConversion"] = {
            t: annuity(rate(t), out["ElecConvEconomicLife_Yrs"][t], out["ElecConvConstructPeriod_Yrs"].get(t, 0.0))
            for t in out["ElecConvCapCostConversion"]}
        out["ElecStoCapCostConversion"] = {
            t: annuity(rate(t), out["ElecStoEconomicLife_Yrs"][t], out["ElecStoConstructPeriod_Yrs"].get(t, 0.0))
            for t in out["ElecStoCapCostConversion"]}
        log.append({"recomputed": ["ElecConvCapCostConversion", "ElecStoCapCostConversion", "TxCapCostConversion"]})
    return out, log


def summary(case: dict, log: list) -> dict:
    """What the run record keeps about the case."""
    return {"test": case["test"], "case": case["case"], "label": case.get("label"),
            "file": case.get("file"), "weather_year": case.get("weather_year"),
            "traces": case.get("traces_log") or case.get("traces"), "regions": case.get("regions_log"),
            "demand": case.get("demand_log") or case.get("demand"),
            "pathway": ({"meta": case.get("pathway_meta"), "log": case.get("pathway_log")}
                        if case.get("pathway") else None), "changes": log}
