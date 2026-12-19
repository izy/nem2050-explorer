#!/usr/bin/env python3
"""The change record of a both-ways test case: what the case actually changed, in plain English.

From the test's edits and a comparison of the built model against the base: a plain-English list of
what actually changed, grouped by kind with counts, with structural changes (time steps, years)
marked as such instead of listing every number, stored with the run. The record is generated after the build and is compared with the case's intent (its
hand-written label and expected cost direction in data/assumptions/test-scenarios.json) by the gate
in scripts/compare_trial.py.

Two comparisons against the scenario's base:

  inputs  every parameter and scalar the model is built from, base against case (the scenario's
          own assignments, then the case's edits; models/pyomo/overrides.py), plus the case's model
          options (models/pyomo/extensions.py), weather year and time steps;
  model   the two built LPs, base against case, by row and column name (as scripts/compare_lp.py
          reads them): columns and rows added or removed, cost, bound, right-hand-side and
          coefficient changes, counted by family, and the objective constant.

Each input change is put in one kind (the six kinds of change in the project's rule, with the way each
pushes total cost):

  cost:dearer, cost:cheaper, cost:mixed      making something dearer or cheaper (cost scaling)
  option:added, option:removed               adding or removing an option
  limit:relaxed, limit:tightened, limit:mixed changing a limit
  build:forced                               forcing a build (capacity placed and paid for)
  data:swapped                               swapping data (a weather year)            structural
  time_steps:changed                         changing time steps                        structural

    python3 scripts/change_record.py --gdx DataUpLoad2050.gdx --scenario Ren70 --test C01 --case high \
        [--base-lp base.lp --base-names base.names --case-lp case.lp --case-names case.names] \
        --out record.json [--md record.md]

Without the LPs only the inputs are compared (the record says so, and the gate holds such a
record). Exit status 0 when a record was written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models" / "pyomo"))
sys.path.insert(0, str(ROOT / "scripts"))

KINDS = {  # kind: (its name in the rule, the way it pushes total cost)
    "cost:dearer": ("making something dearer", "up"),
    "cost:cheaper": ("making something cheaper", "down"),
    "cost:mixed": ("mixed cost changes", "either"),
    "option:added": ("adding an option", "down"),
    "option:removed": ("removing an option", "up"),
    "limit:relaxed": ("relaxing a limit", "down"),
    "limit:tightened": ("adding or tightening a limit", "up"),
    "limit:mixed": ("changing limits both ways", "either"),
    "build:forced": ("forcing a build", "up"),
    "data:swapped": ("swapping data", "either"),
    "time_steps:changed": ("changing time steps", "either"),
}
STRUCTURAL = {"data:swapped", "time_steps:changed"}
# The NUC sample (rule 4) covers at least one case of each of these.
SAMPLE_KIND = {"cost": "cost scaling", "option": "adding an option", "limit": "changing a limit",
               "build": "forcing a build", "data": "swapping data", "time_steps": "changing time steps"}

TECH = {
    "USCBlack": "black coal", "USCBlackCCS": "black coal with CCS", "CCGTgas": "combined-cycle gas",
    "OCGTgas": "open-cycle gas", "CCGTgasCCS": "combined-cycle gas with CCS", "RecipGas": "gas engines",
    "RecipH2": "hydrogen engines", "SolLargePV": "large-scale solar", "WindOn": "onshore wind",
    "WindOffFix": "fixed offshore wind", "WindOffFloat": "floating offshore wind", "NucSMR": "small modular nuclear",
    "NucLarge": "large-scale nuclear", "BattStor02": "2-hour batteries", "BattStor04": "4-hour batteries",
    "BattStor08": "8-hour batteries", "HydPump10": "10-hour pumped hydro", "HydPump24": "24-hour pumped hydro",
    "HydPump48": "48-hour pumped hydro", "HydPump159": "159-hour pumped hydro",
}

# What each input is, for the record. kind: "cost" (higher is dearer), "limit_up" (higher relaxes a
# limit), "limit_down" (higher tightens one), "option" (0 or 1: allowed), "existing" (capacity already
# there), "foak" (first-of-a-kind project sizes), "weather" (traces of the weather year), "life" and
# "rate" (inputs to the annual capital charge, which is recorded as the cost change itself).
PARAMS = {
    "ElecConvCapCost": ("cost", "capital cost"),
    "ElecStoCapCost": ("cost", "storage capital cost"),
    "TxCapCost": ("cost", "interconnector cost"),
    "REZTxCost": ("cost", "renewable zone transmission cost"),
    "FuelPrice": ("cost", "fuel price"),
    "FOAKProjCapCost": ("cost", "first-of-a-kind project cost"),
    "IBRRemediationCost": ("cost", "system strength cost"),
    "ElecConvVariableOM": ("cost", "variable running cost"),
    "ElecConvCapCostConversion": ("cost", "annual capital charge"),
    "ElecStoCapCostConversion": ("cost", "storage annual capital charge"),
    "ElecConvEconomicLife_Yrs": ("life", "economic life"),
    "ElecStoEconomicLife_Yrs": ("life", "storage economic life"),
    "ElecConvConstructPeriod_Yrs": ("life", "construction period"),
    "ElecStoConstructPeriod_Yrs": ("life", "storage construction period"),
    "FuelAllowed_int": ("option", "allowed"),
    "MaxAvailability": ("limit_up", "annual capacity factor cap"),
    "RenCapMax": ("limit_up", "resource limit"),
    "OperatingReserve": ("limit_down", "operating reserve"),
    "FOAKProjCap": ("foak", "first-of-a-kind project size"),
    "ElecConvCapExisting": ("existing", "existing capacity"),
    "ElecStoCapExisting": ("existing", "existing storage"),
    "ElecDemand": ("weather", "demand"),
    "VREprofile": ("weather", "wind and solar output"),
    "PeakDemand": ("weather", "peak demand"),
    "HydroChar": ("weather", "hydro inflows"),
}
SCALARS = {
    "DiscountRate": ("rate", "discount rate"),
    "TxCapCostConversion": ("cost", "transmission annual capital charge"),
    "dt": ("time", "time step"),
    "WeatherYearCount": ("time", "weather years in one run"),
}
MODEL_OPTIONS = {  # extensions.py option: (kind, text from its value)
    "fossil_share": ("limit:relaxed", lambda v: "fossil share target removed" if v == "off"
                     else f"fossil share target set to {v * 100:.4g}% (a {100 - v * 100:.4g}% renewable share)"),
    "carbon_price": ("cost:dearer", lambda v: f"carbon price of {v:g} $/tCO2e on every tonne emitted"),
    "intensity_limit": ("limit:tightened", lambda v: "emissions intensity limit added (the data's 2025-26 limit)"),
    "gas_generation_cap_mwh": ("limit:tightened", lambda v: f"gas-fired generation capped at {v / 1e6:g} TWh a year"),
    "unserved_energy": ("option:added", lambda v: f"unserved energy allowed (up to {v['cap_share'] * 100:g}% of each "
                                                  f"region's demand, at {v['cost']:,.0f} $/MWh)"),
    "deactivate": ("limit:relaxed", lambda v: "constraint removed: " + ", ".join(v)),
    "max_new_capacity_mw": ("limit:tightened", lambda v: f"new {', '.join(TECH.get(t, t) for t in v['techs'])} "
                                                         f"capped at {v['mw'] / 1000:g} GW in total"),
    "copperplate_within_states": ("limit:relaxed", lambda v: "links within each state unlimited and lossless"),
    "min_inertia": ("limit:tightened", lambda v: "a minimum of inertia in each state every period ("
                    + ", ".join(f"{s} {x:,.0f}" for s, x in v["mws"].items()) + " MWs), met by synchronous plant "
                    f"or by inertia bought at {float(v['price']):,.0f} $ per MWs a year"),
}
REL = 1e-9  # a value counts as changed when it moves by more than this, relatively


def _changed(a: float, b: float) -> bool:
    return abs(a - b) > REL * max(abs(a), abs(b), 1e-300)


def _tech(k) -> str:
    t = k[0] if isinstance(k, tuple) else k
    return TECH.get(t, t) if isinstance(t, str) else str(t)


def _techs(keys) -> str:
    names = sorted({_tech(k) for k in keys})
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else (names[0] if names else "")


def _places(n: int) -> str:
    return f"{n} place" + ("s" if n != 1 else "")


def _ratio(vals) -> str:
    vals = sorted(vals)
    lo, hi = vals[0], vals[-1]
    f = lambda r: f"{r:.3g}"
    return f"× {f(lo)}" if f(lo) == f(hi) else f"× {f(lo)} to {f(hi)}"


def input_diff(pd0: dict, pd1: dict, sv0: dict, sv1: dict) -> dict:
    """Every input that differs between base and case: param -> {key: (base, case)}."""
    out = {}
    for p in sorted(set(pd0) | set(pd1)):
        a, b = pd0.get(p, {}), pd1.get(p, {})
        if not isinstance(a, dict) or not isinstance(b, dict):
            if a != b:
                out[p] = {None: (a, b)}
            continue
        d = {}
        for k in set(a) | set(b):
            x, y = float(a.get(k, 0.0) or 0.0), float(b.get(k, 0.0) or 0.0)
            if _changed(x, y):
                d[k] = (x, y)
        if d:
            out[p] = d
    for s in sorted(set(sv0) | set(sv1)):
        x, y = sv0.get(s), sv1.get(s)
        try:
            if _changed(float(x), float(y)):
                out[s] = {None: (float(x), float(y))}
        except (TypeError, ValueError):
            if x != y:
                out[s] = {None: (x, y)}
    return out


def describe(case: dict, diff: dict, pd1: dict) -> list[dict]:
    """The record's items: [{kind, text, count, inputs}], from the input differences and the case's
    model options, weather year and time steps. An input this script does not know goes in kind
    "unknown", which the gate holds."""
    items: list[dict] = []
    used = set()

    def add(kind, text, count, inputs):
        items.append({"kind": kind, "text": text, "count": count, "inputs": sorted(set(inputs))})
        used.update(inputs)

    # Each state as one region (C10 aggregated): structural, one item for every input it moves.
    if case.get("regions"):
        if case.get("changes") or case.get("model") or case.get("weather_year"):
            add("unknown", "regions pooled together with other changes (not built: check)", 1, list(diff))
            return items
        n = sum(len(d) for d in diff.values())
        add("data:swapped", "each state run as one region in place of 15 sub-regions: demand, wind and solar "
            "traces and limits, hydro, storage and the links between states pooled by state "
            f"(structural: {n:,} values in {len(diff)} inputs)", 1, list(diff))
        return items

    # Weather year and time steps: structural, not listed number by number.
    weather = [p for p in diff if PARAMS.get(p, ("",))[0] == "weather"]
    years = case.get("weather_years")
    if years:
        n = sum(len(diff[p]) for p in weather)
        add("data:swapped", f"one system run through weather years {', '.join(map(str, years))} instead of 2011 "
            f"(structural: {n:,} weather values)", len(years), weather + ["WeatherYearCount"])
    elif case.get("weather_year") and weather:
        n = sum(len(diff[p]) for p in weather)
        what = ", ".join(PARAMS[p][1] for p in sorted(weather))
        add("data:swapped", f"weather year {case['weather_year']} in place of 2011: {what} swapped "
            f"(structural: {n:,} values)", 1, weather)
    if "dt" in diff:
        a, b = diff["dt"][None]
        steps = lambda h: round(8760 / h)
        tw = [p for p in weather if p not in used]
        method = (case.get("traces") or {}).get("method")
        add("time_steps:changed", f"time steps of {b:g} h ({steps(b):,} a year) in place of {a:g} h ({steps(a):,})"
            + (f", traces by {method}" if method else "") + " (structural)", 1, ["dt"] + tw)
    elif (case.get("traces") or {}).get("year") and weather and not case.get("weather_year"):
        # C19's 2035 step: CSIRO's own traces for another year, the same weather year and steps (T7).
        add("data:swapped", f"CSIRO's own {case['traces']['year']} demand, wind and solar traces in place of "
            f"2050's (weather year 2011, the same {case['traces'].get('step_hours'):g} h steps; structural: "
            f"{sum(len(diff[p]) for p in weather):,} values)", 1, weather)
    elif case.get("traces") and weather and not case.get("weather_year"):
        # Same time step, the traces made another way (C06 mean_2h): a data swap, not new time steps.
        add("data:swapped", f"traces at the same {case['traces'].get('step_hours'):g} h steps, made by "
            f"{case['traces'].get('method')} of each step's half-hours (structural: "
            f"{sum(len(diff[p]) for p in weather):,} values)", 1, weather)
    if case.get("demand"):
        # C14: AEMO's demand for another scenario in place of CSIRO's (change T6). A data swap.
        dw = [p for p in ("ElecDemand", "PeakDemand") if p in diff and p not in used]
        log = case.get("demand_log") or {}
        name = log.get("scenario_name") or case["demand"].get("scenario")
        former = f" (formerly {log['former_name']})" if log.get("former_name") else ""
        if dw:
            add("data:swapped", f"demand from AEMO's 2026 ISP {name}{former} forecast (final traces, "
                f"POE{log.get('poe', case['demand'].get('poe', 50))}, {log.get('financial_year', '2049-50')}"
                + (f", {log['nem_twh']:.1f} TWh" if log.get("nem_twh") else "")
                + ") in place of CSIRO's Step Change demand (Draft 2026 ISP): demand and peak demand swapped "
                f"(structural: {sum(len(diff[p]) for p in dw):,} values)", 1, dw)

    if case.get("pathway"):
        # C19's 2035 step (change T7): one item for each part, named from the step's log.
        pl, pm = case.get("pathway_log") or {}, case.get("pathway_meta") or {}
        year = case["pathway"]["year"]
        fy = pm.get("financial_year") or f"{year - 1}-{str(year)[2:]}"
        cost_p = [p for p in ("ElecConvCapCost", "ElecStoCapCost", "TxCapCost", "FuelPrice", "IBRRemediationCost")
                  if p in diff]
        if cost_p:
            add("data:swapped", f"CSIRO's own {year} costs in place of its 2050 ones: build costs of plant, "
                f"storage and transmission, fuel prices and inverter remediation ({sum(len(diff[p]) for p in cost_p):,} "
                "values; brown coal's fuel price in its slot, below)", 1, cost_p)
        carried = pl.get("carried")
        if carried:
            add("option:added", f"what the earlier step ({carried['after']}) and those before it built, still within "
                f"its life, stands as existing plant: {carried['gen_mw']:,.0f} MW of plant, {carried['storage_mwh']:,.0f} MWh "
                f"of storage and {carried['transmission_mw']:,.0f} MW of lines; their yearly charges at their own steps' "
                f"prices (${pl.get('carried_cost_dollars', 0) / 1e6:,.0f}m) are added to the total", 1,
                [p for p in ("ElecConvCapExisting", "ElecStoCapExisting", "TxCapExisting") if p in diff])
        if "ElecConvCapExisting" in diff or "ElecStoCapExisting" in diff:
            fl = pm.get("fleet_mw") or {}
            names = {"USCBlack": "black coal", "BrownCoal": "brown coal", "CCGTgas": "combined-cycle gas",
                     "OCGTgas": "open-cycle gas", "RecipGas": "gas engines", "WindOn": "wind", "SolLargePV": "solar"}
            parts = ", ".join(f"{names.get(t, t)} {mw:,.0f} MW" for t, mw in fl.items() if mw)
            mwh = sum((pm.get("fleet_storage_mwh") or {}).values())
            add("option:added", f"today's power stations still open in {fy} (AEMO 2025 IASR, closure years "
                f"applied) as existing plant with no build cost: {parts}; batteries {mwh:,.0f} MWh", 1,
                [p for p in ("ElecConvCapExisting", "ElecStoCapExisting") if p in diff])
        cb = pl.get("customer_batteries_mwh") or {}
        if cb and cb.get(str(year), 0) < cb.get("2050", 0):
            add("option:removed", f"customer batteries (virtual power plants) scaled to {fy} by AEMO's forecast "
                f"growth: {cb[str(year)]:,.0f} MWh in place of CSIRO's 2050 {cb['2050']:,.0f} MWh", 1,
                [p for p in ("ExistingCustBatt", "ElecStoCapExisting") if p in diff])
        if "RenCapMax" in diff:
            add("limit:tightened", f"renewable zone limits less the wind and solar already standing "
                f"({pl.get('zone_limits_used_mw', 0):,.0f} MW used in {_places(len(diff['RenCapMax']))})",
                len(diff["RenCapMax"]), ["RenCapMax"])
        slot_p = [p for p in ("FuelEfficiency", "ElecConvVariableOM", "CarbStoCost", "CaptureRate",
                              "FuelEmissionFactor", "MaxAvailability") if p in diff]
        if slot_p:
            sl = pm.get("brown_coal_slot") or {}
            add("data:swapped", f"brown coal ({sl.get('mw', 0):,.0f} MW, {', '.join(sl.get('stations', []))}) in the "
                "coal-with-carbon-capture slot, which Renewable 70% may not build: AEMO's fuel cost, heat rate "
                f"({sl.get('heat_rate_gj_per_mwh', 0):.2f} GJ/MWh), running cost and emissions, no capture or carbon "
                "storage, and black coal's yearly output cap", 1, slot_p)

    # Forced builds: existing capacity placed where a first-of-a-kind project is sized, and paid for.
    foak = {k for k, v in pd1.get("FOAKProjCap", {}).items() if float(v) > 0}
    ex = diff.get("ElecConvCapExisting", {})
    forced = {k: v for k, v in ex.items() if k in foak and v[1] > v[0]}
    if forced:
        mw = sum(v[1] - v[0] for v in forced.values())
        text = (f"{len(forced)} first-of-a-kind {_techs(forced)} project" + ("s" if len(forced) != 1 else "")
                + f" forced to build ({mw:,.0f} MW in " + ", ".join(sorted(k[1] for k in forced)) + ")")
        fc = diff.get("FOAKProjCapCost", {})
        on = {k: v for k, v in fc.items() if k in forced}
        if on:
            ratios = [v[1] / v[0] for v in on.values() if v[0]]
            text += "; their first-of-a-kind cost " + (_ratio(ratios) if ratios else "set") + " of the data's"
        off = {k: v for k, v in fc.items() if k not in forced}
        add("build:forced", text, len(forced), ["ElecConvCapExisting", "FOAKProjCap"] + (["FOAKProjCapCost"] if on else []))
        if off:  # FOAK costs changed for projects not placed: they reach no cost the model pays
            add("cost:mixed" if not _one_way(off) else ("cost:dearer" if _up(off) else "cost:cheaper"),
                f"first-of-a-kind cost {_ratio([v[1] / v[0] for v in off.values() if v[0]] or [0])} for "
                f"{len(off)} project" + ("s" if len(off) != 1 else "") + " not placed (no effect on cost)",
                len(off), ["FOAKProjCapCost"])
        if "FOAKProjCap" in diff:
            used.add("FOAKProjCap")
    for p in ("ElecConvCapExisting", "ElecStoCapExisting"):
        if case.get("pathway"):  # said above, from the step's log
            continue
        d = {k: v for k, v in diff.get(p, {}).items() if not (p == "ElecConvCapExisting" and k in forced)}
        if not d:
            continue
        up = {k: v for k, v in d.items() if v[1] > v[0]}
        down = {k: v for k, v in d.items() if v[1] < v[0]}
        unit = "MWh" if p == "ElecStoCapExisting" else "MW"
        if up:
            add("option:added", f"free existing {_techs(up)} added in {_places(len(up))} "
                f"(+{sum(v[1] - v[0] for v in up.values()):,.0f} {unit}, no capital cost)", len(up), [p])
        if down:
            add("option:removed", f"existing {_techs(down)} removed in {_places(len(down))} "
                f"(−{sum(v[0] - v[1] for v in down.values()):,.0f} {unit})", len(down), [p])
    if "FOAKProjCap" in diff and "FOAKProjCap" not in used:
        add("build:forced" if any(v[1] > v[0] for v in diff["FOAKProjCap"].values()) else "option:removed",
            f"first-of-a-kind project sizes changed in {_places(len(diff['FOAKProjCap']))}",
            len(diff["FOAKProjCap"]), ["FOAKProjCap"])

    # Options allowed or removed.
    fa = diff.get("FuelAllowed_int", {})
    on = {k: v for k, v in fa.items() if v[1] and not v[0]}
    off = {k: v for k, v in fa.items() if v[0] and not v[1]}
    if on:
        add("option:added", f"{_techs(on)} allowed in {_places(len(on))}", len(on), ["FuelAllowed_int"])
    if off:
        add("option:removed", f"{_techs(off)} no longer allowed in {_places(len(off))}", len(off), ["FuelAllowed_int"])

    # Discount rate and lives: the record names the input, and counts the cost change as the
    # annual capital charges it moves.
    for s in ("DiscountRate",):
        if s in diff:
            a, b = diff[s][None]
            used.add(s)
            items.append({"kind": "input", "text": f"discount rate {a * 100:g}% → {b * 100:g}%", "count": 1, "inputs": [s]})
    for p in ("ElecConvEconomicLife_Yrs", "ElecStoEconomicLife_Yrs", "ElecConvConstructPeriod_Yrs", "ElecStoConstructPeriod_Yrs"):
        if p in diff:
            d = diff[p]
            used.add(p)
            items.append({"kind": "input", "text": f"{PARAMS[p][1]} changed for {len(d)} technolog" + ("ies" if len(d) != 1 else "y")
                          + " (" + "; ".join(f"{_tech(k)} {a:g} → {b:g} years" for k, (a, b) in sorted(d.items())[:6])
                          + ("; …" if len(d) > 6 else "") + ")", "count": len(d), "inputs": [p]})

    # Costs and limits, one item per input.
    for p, d in sorted(diff.items()):
        if p in used:
            continue
        info = PARAMS.get(p) or SCALARS.get(p)
        if info is None:
            add("unknown", f"{p} changed in {len(d)} place" + ("s" if len(d) != 1 else "") + " (not a known input: check)",
                len(d), [p])
            continue
        kind, name = info
        if p == "VREprofile" and not (case.get("weather_year") or case.get("traces") or case.get("weather_years")):
            # Wind and solar output scaled in the case's own changes (C10's network limits): lower output
            # everywhere it changed is a tighter limit on what the farms produce; higher, a looser one.
            ratios = [b / a for a, b in d.values() if a]
            techs = _techs(d)
            if ratios and max(ratios) <= 1:
                add("limit:tightened", f"{techs} output lowered ({_ratio(ratios)} of the data's) in {len(d):,} hours and places", len(d), [p])
                continue
            if ratios and min(ratios) >= 1:
                add("limit:relaxed", f"{techs} output raised ({_ratio(ratios)} of the data's) in {len(d):,} hours and places", len(d), [p])
                continue
        if kind in ("weather", "time"):
            add("unknown", f"{name} changed without a weather year or time step in the case (check)", len(d), [p])
            continue
        dead = {k for k in d if not _live(pd1, k)}
        live = {k: v for k, v in d.items() if k not in dead}
        if dead:
            items.append({"kind": "input", "text": f"{name} of {_techs(dead)} changed, but "
                          + ("it is" if len({_tech(k) for k in dead}) == 1 else "they are") + " not allowed (no effect)",
                          "count": len(dead), "inputs": [p]})
            used.add(p)
        if not live:
            continue
        if kind == "cost":
            kd = "cost:dearer" if _up(live) and _one_way(live) else "cost:cheaper" if _one_way(live) else "cost:mixed"
            ratios = [b / a for a, b in live.values() if a]
            fresh = {k: v for k, v in live.items() if not v[0]}
            val = _ratio(ratios) if ratios else ""
            if fresh:
                vals = sorted({b for _, b in fresh.values()})
                val = (val + "; " if val else "") + "set to " + (f"{vals[0]:,.6g}" if len(vals) == 1 else f"{vals[0]:,.6g} to {vals[-1]:,.6g}") \
                    + f" where the data had none ({len(fresh)} value" + ("s" if len(fresh) != 1 else "") + ")"
            add(kd, f"{name}{_of(live)} {val}", len(live), [p])
        elif kind in ("limit_up", "limit_down"):
            up = {k: v for k, v in live.items() if v[1] > v[0]}
            relax = up if kind == "limit_up" else {k: v for k, v in live.items() if k not in up}
            tight = {k: v for k, v in live.items() if k not in relax}
            kd = "limit:relaxed" if not tight else "limit:tightened" if not relax else "limit:mixed"
            if len(live) <= 6 and all(k is not None for k in live):
                val = "; ".join(f"{_key(k)} {a:g} → {b:g}" for k, (a, b) in sorted(live.items(), key=str))
                add(kd, f"{name}: {val}", len(live), [p])
            else:
                add(kd, f"{name}{_of(live)} {_ratio([b / a for a, b in live.values() if a] or [0])}", len(live), [p])
        else:
            add("unknown", f"{name} changed in {_places(len(d))} (check)", len(d), [p])

    for opt, val in (case.get("model") or {}).items():
        kind, text = MODEL_OPTIONS.get(opt, ("unknown", lambda v: f"model option {opt} (not known: check)"))
        if opt == "fossil_share" and val != "off":
            kind = "limit:mixed"
        items.append({"kind": kind, "text": text(val), "count": 1, "inputs": [f"model.{opt}"]})
    return items


def _live(pd1, k) -> bool:
    """Whether a value keyed by technology can reach the model: the technology is allowed somewhere
    (FuelAllowed_int) or has a resource limit above zero somewhere (RenCapMax). Keys that name no
    technology are live."""
    t = k[0] if isinstance(k, tuple) else k
    if t not in TECH:
        return True
    for p, ok in (("FuelAllowed_int", lambda v: float(v) != 0), ("RenCapMax", lambda v: float(v) > 0)):
        rows = [v for kk, v in pd1.get(p, {}).items() if (kk[0] if isinstance(kk, tuple) else kk) == t]
        if rows:
            return any(ok(v) for v in rows)
    return True


def _key(k) -> str:
    if isinstance(k, tuple):
        return " ".join([_tech(k)] + [str(x) for x in k[1:]])
    return _tech(k)


def _of(d) -> str:
    """ ' of black coal and gas' for a few technologies, ' of 9 technologies' or ' for 40 values' otherwise."""
    if any(k is None for k in d):
        return ""
    techs = {_tech(k) for k in d}
    if all((k[0] if isinstance(k, tuple) else k) in TECH for k in d):
        tail = f" ({len(d)} values)" if len(d) > len(techs) else ""
        return (f" of {_techs(d)}" if len(techs) <= 4 else f" of {len(techs)} technologies") + tail
    return f" in {_places(len(d))}"


def _up(d) -> bool:
    return all(b >= a for a, b in d.values())


def _one_way(d) -> bool:
    return all(b >= a for a, b in d.values()) or all(b <= a for a, b in d.values())


def model_diff(base_lp: Path, base_names: Path | None, case_lp: Path, case_names: Path | None) -> dict:
    """The two built LPs compared by name: counts by family of everything that differs."""
    import numpy as np
    import scipy.sparse as sp
    import compare_lp as cl

    def names(p):
        if not p:
            return None
        with open(p) as f:
            return dict(line.rstrip("\n").split("\t", 1) for line in f if line.strip())

    b = _without_constant(cl.read(str(base_lp), {}, names(base_names)))
    c = _without_constant(cl.read(str(case_lp), {}, names(case_names)))
    fam = cl.family
    rep: dict = {"base": {"rows": len(b["rows"]), "cols": len(b["cols"]), "nnz": int(b["A"].nnz)},
                 "case": {"rows": len(c["rows"]), "cols": len(c["cols"]), "nnz": int(c["A"].nnz)}}
    bcol = {n: i for i, n in enumerate(b["cols"])}
    ccol = {n: i for i, n in enumerate(c["cols"])}
    rep["columns_added"] = dict(Counter(fam(n) for n in c["cols"] if n not in bcol))
    rep["columns_removed"] = dict(Counter(fam(n) for n in b["cols"] if n not in ccol))
    only_c = [n for n in c["cols"] if n not in bcol]
    union = b["cols"] + only_c
    uidx = {n: i for i, n in enumerate(union)}
    c2u = np.array([uidx[n] for n in c["cols"]], dtype=np.int64)
    shared_c = np.array([j for j, n in enumerate(c["cols"]) if n in bcol], dtype=np.int64)
    shared_b = c2u[shared_c]
    tol = lambda x, y: np.abs(x - y) > 1e-9 * np.maximum(np.abs(x), np.abs(y)) + 1e-12

    def by_family(idx_names, mask_up, mask_down):
        out = defaultdict(lambda: {"up": 0, "down": 0})
        for n, u, d in zip(idx_names, mask_up, mask_down):
            if u:
                out[fam(n)]["up"] += 1
            elif d:
                out[fam(n)]["down"] += 1
        return {k: v for k, v in out.items() if v["up"] or v["down"]}

    bc, cc = b["cost"][shared_b] * b["sense"], c["cost"][shared_c] * c["sense"]
    ch = tol(bc, cc)
    sel = np.where(ch)[0]
    rep["cost_changes"] = by_family([b["cols"][shared_b[i]] for i in sel], cc[sel] > bc[sel], cc[sel] < bc[sel])
    for key, label in (("clo", "lower_bound_changes"), ("cup", "upper_bound_changes")):
        x, y = b[key][shared_b], c[key][shared_c]
        with np.errstate(invalid="ignore"):
            ch = (x != y) & tol(np.where(np.isfinite(x), x, 0), np.where(np.isfinite(y), y, 0)) | (np.isfinite(x) != np.isfinite(y))
        sel = np.where(ch)[0]
        rep[label] = by_family([b["cols"][shared_b[i]] for i in sel], y[sel] > x[sel], y[sel] < x[sel])
    rep["objective_constant"] = {"base": float(b["offset"]), "case": float(c["offset"])}

    brow = {n: i for i, n in enumerate(b["rows"])}
    crow = {n: i for i, n in enumerate(c["rows"])}
    rep["rows_added"] = dict(Counter(fam(n) for n in c["rows"] if n not in brow))
    rep["rows_removed"] = dict(Counter(fam(n) for n in b["rows"] if n not in crow))
    ncol = len(union)
    rank = np.empty(ncol, dtype=np.int64)
    rank[np.argsort(np.array(union, dtype=object))] = np.arange(ncol)
    Ab = sp.csr_matrix((b["A"].data, b["A"].indices, b["A"].indptr), shape=(len(b["rows"]), ncol))
    Ac = b_ = c["A"].tocoo()
    Ac = sp.csr_matrix((b_.data, (b_.row, c2u[b_.col])), shape=(len(c["rows"]), ncol))
    sb, vb, kb = cl.orient({"rlo": b["rlo"], "rup": b["rup"], "A": Ab}, rank)
    sc, vc, kc = cl.orient({"rlo": c["rlo"], "rup": c["rup"], "A": Ac}, rank)
    pairs = [(brow[n], crow[n]) for n in b["rows"] if n in crow]
    bi = np.array([p[0] for p in pairs], dtype=np.int64)
    ci = np.array([p[1] for p in pairs], dtype=np.int64)
    rnames = [b["rows"][i] for i in bi]
    x, y = vb[bi], vc[ci]
    ch = tol(x, y) | (kb[bi] != kc[ci])
    sel = np.where(ch)[0]
    # In the common orientation (a <= row), a larger right-hand side relaxes the row.
    rep["rhs_changes"] = by_family([rnames[i] for i in sel], y[sel] > x[sel], y[sel] < x[sel])
    Bs = sp.diags(sb[bi]) @ Ab[bi]
    Cs = sp.diags(sc[ci]) @ Ac[ci]
    E = (abs(Bs - Cs) - 1e-9 * abs(Bs).maximum(abs(Cs))).tocoo()
    bad = E.data > 1e-12
    rows_bad = np.unique(E.row[bad])
    rep["coefficient_changes"] = {"rows": dict(Counter(fam(rnames[i]) for i in rows_bad)), "entries": int(bad.sum())}
    periods = lambda rows: len({n.rsplit(",", 1)[-1] for n in rows if n.startswith("ConElecDemandSupplyBalance(")})
    rep["periods"] = {"base": periods(b["rows"]), "case": periods(c["rows"])}
    return rep


def _without_constant(m: dict) -> dict:
    """linopy writes the objective's constant as a column ONE_VAR_CONSTANT fixed at 1: fold it into
    the offset, so a constant shows as one, not as a column added."""
    import numpy as np
    if "ONE_VAR_CONSTANT" not in m["cols"]:
        return m
    j = m["cols"].index("ONE_VAR_CONSTANT")
    keep = np.ones(len(m["cols"]), dtype=bool)
    keep[j] = False
    m["offset"] = float(m["offset"]) + float(m["cost"][j]) * float(m["clo"][j])
    m["cols"] = [n for i, n in enumerate(m["cols"]) if i != j]
    for k in ("cost", "clo", "cup"):
        m[k] = m[k][keep]
    m["A"] = m["A"].tocsc()[:, keep].tocsr()
    return m


FAMILY = {  # the LP's column and row families, in plain words
    "ElecConvCap": "generating capacity", "ElecStoCap": "storage capacity", "TxCap": "transmission capacity",
    "ElecEnergyProd": "hourly generation", "ElecRegionExport": "hourly flows between regions",
    "ElecStateofCharge": "storage levels", "ElecDischar": "storage discharge", "ElecChar": "storage charging",
    "HydroStateofCharge": "hydro storage levels", "HydroDischar": "hydro output",
    "ConElecDemandSupplyBalance": "hourly demand balances", "ConVREGenDefinition": "wind and solar output rows",
    "ConMaxFuelElecProd": "hourly output limits", "ConMinFuelElecProd": "hourly minimum output rows",
    "ConMaxAnnFuelElecProd": "annual capacity factor limits", "ConElecStateOfChargeBalance": "storage balances",
    "ConMaxElecTx": "transmission flow limits", "ConMaxRen": "resource limits", "ConReserveMargin": "reserve margins",
    "ConMaxFossil": "fossil share ceiling", "ConMinFossil": "fossil share floor", "ConMaxPHES159": "159-hour pumped hydro limit",
    "ConHydroStateOfChargeBalance": "hydro storage balances", "ConHydroInitSoC": "hydro starting level", "ConMaxHydroDischarPower": "hydro output limits",
}


def model_summary(md: dict) -> list[str]:
    """The built-model comparison in a few plain lines."""
    if not md:
        return ["built model not compared"]
    out = []
    fam = lambda k: FAMILY.get(k, k)
    b, c = md["base"], md["case"]
    if md["periods"]["base"] != md["periods"]["case"]:
        out.append(f"time periods {md['periods']['base']:,} → {md['periods']['case']:,} (structural)")
    if (b["rows"], b["cols"]) != (c["rows"], c["cols"]):
        out.append(f"size {b['rows']:,} rows and {b['cols']:,} columns → {c['rows']:,} and {c['cols']:,}")
    fmt = lambda d: ", ".join(f"{fam(k)} {v:,}" for k, v in sorted(d.items(), key=lambda kv: -kv[1]))
    fmt2 = lambda d: ", ".join(f"{fam(k)} " + " and ".join(f"{n:,} {w}" for w, n in (("up", v["up"]), ("down", v["down"])) if n)
                               for k, v in sorted(d.items()))
    for key, text in (("columns_added", "columns added"), ("columns_removed", "columns removed"),
                      ("rows_added", "rows added"), ("rows_removed", "rows removed")):
        if md.get(key):
            out.append(f"{text}: {fmt(md[key])}")
    for key, text in (("cost_changes", "costs changed"), ("lower_bound_changes", "lower bounds changed"),
                      ("upper_bound_changes", "upper bounds changed"), ("rhs_changes", "right-hand sides changed")):
        if md.get(key):
            out.append(f"{text}: {fmt2(md[key])}")
    if md["coefficient_changes"]["entries"]:
        out.append(f"{md['coefficient_changes']['entries']:,} coefficients changed, in "
                   + ", ".join(f"{fam(k)} ({v:,} rows)" for k, v in sorted(md["coefficient_changes"]["rows"].items(), key=lambda kv: -kv[1])))
    oc = md["objective_constant"]
    if _changed(oc["base"], oc["case"]):
        k = md.get("objective_scale", 1e3) / 1e6  # the LP's objective is in $ / objective_scale
        out.append(f"fixed cost in the objective {oc['base'] * k:,.0f} → {oc['case'] * k:,.0f} $m a year")
    return out or ["no difference: the built model is the base's"]


def model_changed(md: dict) -> bool:
    return bool(md) and model_summary(md) != ["no difference: the built model is the base's"]


def plain(items: list[dict]) -> list[str]:
    """Grouped by kind, with counts: the lines the site shows beside the label."""
    groups = defaultdict(list)
    for it in items:
        groups[it["kind"]].append(it)
    order = list(KINDS) + ["input", "unknown"]
    lines = []
    for k in order:
        for it in groups.get(k, []):
            tag = "structural; " if k in STRUCTURAL else ""
            name = KINDS[k][0] if k in KINDS else ("input" if k == "input" else "unrecognised change")
            lines.append(f"{it['text']} [{tag}{name}]")
    return lines or ["nothing changed"]


def record(gdx: Path, scenario: str, test: str, case: str, tests_file: Path | None = None,
           base_lp=None, base_names=None, case_lp=None, case_names=None) -> dict:
    import inputs
    import overrides
    import SEModel2050GenCost_pyomo as sem

    sv0, param_data, prov = inputs.load_gdx(str(gdx))
    tests = overrides.load(tests_file)
    cdef = overrides.get_case(tests, test, case)
    sv1 = overrides.apply_scalars(cdef, sv0)
    pd0 = sem.scenario_param_data(param_data, scenario, sem.WEATHER_YEAR, sv=sv0)
    pd1 = sem.scenario_param_data(param_data, scenario, sem.WEATHER_YEAR, case=cdef, sv=sv1)
    diff = input_diff(pd0, pd1, sv0, sv1)
    items = describe(cdef, diff, pd1)
    md = model_diff(Path(base_lp), base_names, Path(case_lp), case_names) if base_lp and case_lp else None
    if md is not None:
        rr = Path(base_lp).parent / "run-record.json"
        by = json.loads(rr.read_text()).get("objective_scaled_by", "1/1000") if rr.exists() else "1/1000"
        md["objective_scale"] = float(by.split("/", 1)[1])
    intent = (tests["tests"][test]["cases"][case] or {}).get("intent")
    return {
        "test": test, "case": case, "scenario": scenario,
        "test_file": cdef.get("file"), "test_file_blob": git_blob(tests_file),
        "model_commit": git_commit(), "inputs": prov,
        "intent": intent,
        "items": items, "plain": plain(items),
        "kinds": sorted({it["kind"] for it in items if it["kind"] not in ("input",)}),
        "structural": any(it["kind"] in STRUCTURAL for it in items),
        "inputs_changed": {p: len(d) for p, d in diff.items()},
        "model": md, "model_plain": model_summary(md) if md is not None else ["built model not compared"],
    }


def git_commit() -> str | None:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def git_blob(path: Path | None) -> str:
    """The test file's git blob id (git hash-object): its version, as git names it."""
    path = Path(path) if path else ROOT / "data" / "assumptions" / "test-scenarios.json"
    data = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--gdx", required=True, type=Path)
    ap.add_argument("--scenario", default="Ren70")
    ap.add_argument("--test", required=True)
    ap.add_argument("--case", required=True)
    ap.add_argument("--tests-file", type=Path)
    ap.add_argument("--base-lp", type=Path)
    ap.add_argument("--base-names", type=Path)
    ap.add_argument("--case-lp", type=Path)
    ap.add_argument("--case-names", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--md", type=Path)
    args = ap.parse_args()
    rec = record(args.gdx, args.scenario, args.test, args.case, args.tests_file,
                 args.base_lp, args.base_names, args.case_lp, args.case_names)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(rec, indent=1, ensure_ascii=False, default=str) + "\n")
    lines = [f"### {args.scenario} {args.test} {args.case}", "",
             f"Label: {(rec['intent'] or {}).get('label', '(none)')}  ",
             f"Expected cost: {(rec['intent'] or {}).get('expected_cost', '(none)')}", "", "What changed:", ""]
    lines += [f"- {p}" for p in rec["plain"]] + ["", "Built model against the base:", ""]
    lines += [f"- {p}" for p in rec["model_plain"]]
    text = "\n".join(lines) + "\n"
    if args.md:
        args.md.write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
