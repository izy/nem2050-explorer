#!/usr/bin/env python3
"""The price book for the slider estimator, and its checks against the model's own data.

    PATH=gdx:$PATH python3 scripts/slider_prices.py --gdx DataUpLoad2050.gdx --out data/sliders/prices.json \
        [--check data/sliders/pilot-1.json] [--check-lp base,C20:high,C01:csiro_price_316] [--report check.md]

SEM's objective (GAMS TotalCost, lines 300-315, as models/linopy/sem_linopy.py builds it) is a sum
of unit cost times quantity: new generating capacity (ElecConvCap), new storage energy (ElecStoCap),
energy produced (ElecEnergyProd), new transmission (TxCap), plus the first nuclear plants' fixed cost
when they are built. quantities.csv holds every one of those quantities, so a solved system can be
priced again at other prices. A slider that only changes prices (discount rate, economic life, gas
price, carbon price with no fossil share target, the first plants' premium, nuclear build cost)
changes only these unit costs, never what is allowed, so a stored system stays feasible.

The book holds, for Renewable 70% after the GAMS code's own assignments (the scenario's data, as
every solve reads it), the pieces each unit cost is made from, split by what the sliders change.
Nuclear's pieces are taken with the first plants restored, as C01 csiro does. coefficients() turns a
slider setting into every unit cost. The checks:

  --check     every case the pilot names: the unit costs coefficients() gives for the case's
              setting against those computed from the case's own data (models/pyomo/overrides.py,
              the path every solve takes): the setting means what the case does.
  --check-lp  the unit costs computed from a case's data against the objective of the built linopy
              model (the production builder): the formula here is the model's.

A setting: {"rate": 0.07, "gas": null or $/GJ for every gas technology, "life": "csiro", "cap25" (C04
low), "by_record" (C04 by_record: real-world lives) or {"plus": years}, "carbon": null (CSIRO's fossil share target) or $/tCO2e (no target),
"nuclear": null (not built), "low", "csiro" or "high" (C01's first-of-a-kind premiums), "nuclear_cost":
null or $/kW for large-scale nuclear, first plants scaled alike (C02), "tx": null or a multiplier on
interconnector and renewable zone transmission costs (C11), "renewables": null or a position from -1
(solar, wind and battery build costs from GenCost's Global NZE by 2050 scenario) through 0 (CSIRO's
central costs) to 1 (GenCost's Current policies scenario), each cost in a straight line between (C12)}.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "models" / "pyomo"), str(ROOT / "models" / "linopy")]

SCENARIO = "Ren70"
GAS = ["CCGTgas", "OCGTgas", "CCGTgasCCS", "RecipGas"]  # C13's technologies
NUC = "NucLarge"  # C02's technology
# The renewables build-cost slider's technologies: solar, wind and batteries (C12's values for them)
RENEWABLES = ["SolLargePV", "WindOn", "WindOffFix", "WindOffFloat", "BattStor02", "BattStor04", "BattStor08"]


def key(*k) -> str:
    return "|".join(k)


def annuity(rate: float, life: float, build: float) -> float:
    """LoadData2050.gms lines 483-485, as models/pyomo/overrides.annuity."""
    if rate == 0:
        return 1.0 / life
    g = (1 + rate) ** life
    return (1 + rate) ** build * rate * g / (g - 1)


# ---------------------------------------------------------------- the model's unit costs, from a case's data

def unit_costs_from_data(pd_: dict, sv: dict, model: dict | None) -> dict:
    """Every unit cost in the objective, from one case's parameter data (pd_ after the case, sv after
    overrides.apply_scalars), written as sem_linopy.build writes the objective. Units: $ a year per MW
    of new capacity (cap), per MWh of new storage energy (sto), per MW of new transmission (tx), $ per
    MWh produced (gen), and $ a year for the first nuclear plants (const)."""
    import SEModel2050GenCost_pyomo as sem
    g = lambda p, *k: float(pd_.get(p, {}).get(k if len(k) > 1 else k[0], 0.0))  # noqa: E731
    dt, gj, tx_conv = float(sv["dt"]), float(sv["GJperMWh"]), float(sv["TxCapCostConversion"])
    F, V, CCS, EM = set(sem.FuelGenTech_list), set(sem.VREGenTech_list), set(sem.CCSGenTech_list), set(sem.EmissGenTech_list)
    carbon = float((model or {}).get("carbon_price", 0.0))
    out = {"cap": {}, "gen": {}, "sto": {}, "tx": {}, "const": 0.0}
    for t in sem.GenTech_list:
        conv = g("ElecConvCapCostConversion", t)
        eff = g("FuelEfficiency", t)
        for r in sem.Region_list:
            c = ((g("ElecConvCapCost", t) * g("RegGenCostFactor", r, t) + g("ElecConnectCost", t, r) + g("IBRRemediationCost", t)) * conv
                 + (g("FuelConnectCost", t) * conv if t in F else 0.0) + g("ElecConvFixedOM", t)
                 + (g("REZTxCost", r) * tx_conv if t in V else 0.0))
            out["cap"][key(t, r)] = c
            e = 0.0
            if t in F and eff:
                e += g("FuelPrice", t) / eff * gj
            e += g("ElecConvVariableOM", t) + (g("CarbStoCost", t) if t in CCS else 0.0)
            if carbon and t in EM and eff:
                e += carbon * (1 - g("CaptureRate", t)) * g("FuelEmissionFactor", t, r) * gj / eff
            out["gen"][key(t, r)] = e  # c_eep / dt: per MWh
            fk = g("FOAKProjCap", t, r)
            if fk:
                out["const"] += fk * g("FOAKProjCapCost", t, r) * conv + fk * g("ElecConvFixedOM", t)
    for s in sem.ElecStoTech_list:
        dur, conv = g("Duration_Hrs", s), g("ElecStoCapCostConversion", s)
        for r in sem.Region_list:
            out["sto"][key(s, r)] = ((g("ElecStoCapCost", s) * g("RegStoCostFactor", r, s) + g("ElecStoConnectCost", s, r) / dur) * conv
                                     + g("ElecStoFixedOM", s) / dur)
    for (a, b), v in pd_.get("TxCapCost", {}).items():
        if a != b and v:
            out["tx"][f"{a}-{b}"] = float(v) * tx_conv
    del dt
    return out


def case_data(sv0: dict, raw: dict, case: dict | None) -> tuple[dict, dict]:
    import overrides
    import SEModel2050GenCost_pyomo as sem
    sv = overrides.apply_scalars(case, sv0) if case else dict(sv0)
    return sem.scenario_param_data(raw, SCENARIO, sem.WEATHER_YEAR, case=case, sv=sv), sv


# ---------------------------------------------------------------- the book

def make_book(sv0: dict, raw: dict, tests: dict, gdx_sha: str) -> dict:
    import overrides
    import SEModel2050GenCost_pyomo as sem
    base, sv = case_data(sv0, raw, None)
    nuc, _ = case_data(sv0, raw, overrides.get_case(tests, "C01", "csiro"))
    g = lambda pd_, p, *k: float(pd_.get(p, {}).get(k if len(k) > 1 else k[0], 0.0))  # noqa: E731
    F, V, CCS, EM = set(sem.FuelGenTech_list), set(sem.VREGenTech_list), set(sem.CCSGenTech_list), set(sem.EmissGenTech_list)
    book = {
        "about": "Unit-cost pieces of SEM's objective for Renewable 70% (CSIRO's DataUpLoad2050.gdx after the scenario's own "
                 "assignments; nuclear's first plants as in C01 csiro), split by what the sliders change. Written by "
                 "scripts/slider_prices.py. Source data: CSIRO, SEM 2026-27, CC BY 4.0.",
        "source": {"gdx_sha256": gdx_sha, "scenario": SCENARIO},
        "scalars": {k: float(sv[k]) for k in ("DiscountRate", "TxEconomicLife_Yrs", "TxConstructPeriod_Yrs", "TxCapCostConversion", "GJperMWh", "dt")},
        "gen": {}, "gen_region": {}, "rez": {}, "sto": {}, "sto_region": {}, "tx": {}, "foak": {}, "levers": {}}
    for t in sem.GenTech_list:
        book["gen"][t] = {"life": g(base, "ElecConvEconomicLife_Yrs", t), "build": g(base, "ElecConvConstructPeriod_Yrs", t),
                          "capex": g(base, "ElecConvCapCost", t), "ibr": g(base, "IBRRemediationCost", t),
                          "fuel_connect": g(base, "FuelConnectCost", t) if t in F else 0.0, "fom": g(base, "ElecConvFixedOM", t),
                          "fuel_price": g(base, "FuelPrice", t) if t in F else 0.0, "efficiency": g(base, "FuelEfficiency", t),
                          "vom": g(base, "ElecConvVariableOM", t), "ccs": g(base, "CarbStoCost", t) if t in CCS else 0.0,
                          "capture": g(base, "CaptureRate", t), "vre": t in V, "emits": t in EM,
                          "conversion": g(base, "ElecConvCapCostConversion", t)}
        for r in sem.Region_list:
            book["gen_region"][key(t, r)] = {"regfac": g(base, "RegGenCostFactor", r, t), "connect": g(base, "ElecConnectCost", t, r),
                                             "emission_factor": g(base, "FuelEmissionFactor", t, r)}
            fk = g(nuc, "FOAKProjCap", t, r)
            if fk:
                book["foak"][key(t, r)] = {"cap": fk, "cost": g(nuc, "FOAKProjCapCost", t, r), "connect": g(base, "ElecConnectCost", t, r)}
    for r in sem.Region_list:
        book["rez"][r] = g(base, "REZTxCost", r)
    for s in sem.ElecStoTech_list:
        book["sto"][s] = {"life": g(base, "ElecStoEconomicLife_Yrs", s), "build": g(base, "ElecStoConstructPeriod_Yrs", s),
                          "capex": g(base, "ElecStoCapCost", s), "fom": g(base, "ElecStoFixedOM", s), "duration": g(base, "Duration_Hrs", s),
                          "conversion": g(base, "ElecStoCapCostConversion", s)}
        for r in sem.Region_list:
            book["sto_region"][key(s, r)] = {"regfac": g(base, "RegStoCostFactor", r, s), "connect": g(base, "ElecStoConnectCost", s, r)}
    for (a, b), v in base.get("TxCapCost", {}).items():
        if a != b and v:
            book["tx"][f"{a}-{b}"] = float(v)
    # What each lever's steps do, read from the test file so the cases stay the one source.
    T = tests["tests"]
    # The premium on each first plant: its cost less its connection, over its technology's own cost.
    premium = {"low": {}, "csiro": {}, "high": {}}
    for k, f in book["foak"].items():
        own = book["gen"][k.split("|")[0]]["capex"]
        premium["csiro"][k] = (f["cost"] - f["connect"]) / own - 1
        for step in ("low", "high"):
            at = {key(*ch["index"]["keys"][0]): ch["value"] for ch in T["C01"]["cases"][step]["changes"] if ch.get("param") == "FOAKProjCapCost"}
            p = (at[k] - f["connect"]) / own - 1
            premium[step][k] = 0.0 if abs(p) < 1e-9 else p
    ren = {"low": {ch["index"]: float(ch["value"]) for ch in T["C12"]["cases"]["low"]["changes"]},
           "high": {ch["index"]: float(ch["value"]) for ch in T["C12"]["cases"]["high"]["changes"]}}
    book["levers"] = {
        "renewables": {t: {"low": ren["low"][t], "high": ren["high"][t]} for t in RENEWABLES},
        "gas_technologies": GAS,
        "life_cap25": {ch["index"]: float(ch["value"]) for ch in T["C04"]["cases"]["low"]["changes"]},
        "life_plus_technologies": [ch["index"] for ch in T["C04"]["cases"]["plus_10"]["changes"]],
        # Real-world lives (C04 by_record): coal, gas and hydrogen engines 40 years, nuclear and pumped hydro 60, others as CSIRO
        "life_by_record": {ch["index"]: float(ch["value"]) for ch in T["C04"]["cases"]["by_record"]["changes"]},
        "foak_premium": premium,
        "nuclear_technology": NUC,
        "nuclear_cost_csiro": g(base, "ElecConvCapCost", NUC),
        # CSIRO's published tables price black coal at the data's default price, though the solve uses
        # 4.4 $/GJ (scripts/sem_results.py, the csiro_reporting view); the cards use that view.
        "coal_price_solved": g(base, "FuelPrice", "USCBlack"),
        "coal_price_reported": float(raw["FuelPrice"]["USCBlack"]),
    }
    return book


def lives(book: dict, setting: dict) -> tuple[dict, dict]:
    life = setting.get("life") or "csiro"
    gl = {t: v["life"] for t, v in book["gen"].items()}
    sl = {s: v["life"] for s, v in book["sto"].items()}
    if life == "cap25":
        for t, v in book["levers"]["life_cap25"].items():
            (gl if t in gl else sl)[t] = v
    elif life == "by_record":
        for t, v in book["levers"]["life_by_record"].items():
            (gl if t in gl else sl)[t] = v
    elif isinstance(life, dict):
        for t in book["levers"]["life_plus_technologies"]:
            (gl if t in gl else sl)[t] += float(life["plus"])
    elif life != "csiro":
        raise ValueError(f"life setting {life!r}")
    return gl, sl


def conversions(book: dict, setting: dict) -> tuple[dict, dict, float]:
    """The annuity factors at a setting. At CSIRO's rate and lives, the data's own factors (which the
    annuity formula reproduces to 12 places; tests/test_test_scenarios.py)."""
    r = float(setting.get("rate", book["scalars"]["DiscountRate"]))
    gl, sl = lives(book, setting)
    sc = book["scalars"]
    same_rate = abs(r - sc["DiscountRate"]) < 1e-15
    gc = {t: (v["conversion"] if same_rate and gl[t] == v["life"] else annuity(r, gl[t], v["build"])) for t, v in book["gen"].items()}
    stc = {s: (v["conversion"] if same_rate and sl[s] == v["life"] else annuity(r, sl[s], v["build"])) for s, v in book["sto"].items()}
    txc = sc["TxCapCostConversion"] if same_rate else annuity(r, sc["TxEconomicLife_Yrs"], sc["TxConstructPeriod_Yrs"])
    return gc, stc, txc


def capex(book: dict, setting: dict, tech: str) -> float:
    """A technology's build cost at a setting: nuclear's scaled by the nuclear cost slider, solar's, wind's
    and batteries' moved by the renewables slider, the rest as CSIRO has them."""
    lv = book["levers"]
    base = (book["gen"].get(tech) or book["sto"][tech])["capex"]
    if tech == lv["nuclear_technology"] and setting.get("nuclear_cost"):
        return base * float(setting["nuclear_cost"]) / lv["nuclear_cost_csiro"]
    x = setting.get("renewables")
    if x and tech in lv.get("renewables", {}):
        end = lv["renewables"][tech]["high" if x > 0 else "low"]
        return base + abs(float(x)) * (end - base)
    return base


def coefficients(book: dict, setting: dict) -> dict:
    """Every unit cost at a slider setting, in unit_costs_from_data's form."""
    gc, stc, txc = conversions(book, setting)
    gj = book["scalars"]["GJperMWh"]
    lv = book["levers"]
    carbon = setting.get("carbon") or 0.0
    m = float(setting.get("tx") or 1.0)
    out = {"cap": {}, "gen": {}, "sto": {}, "tx": {}, "const": 0.0}
    cx = {t: capex(book, setting, t) for t in list(book["gen"]) + list(book["sto"])}
    for k, gr in book["gen_region"].items():
        t, r = k.split("|")
        v = book["gen"][t]
        out["cap"][k] = ((cx[t] * gr["regfac"] + gr["connect"] + v["ibr"]) * gc[t] + v["fuel_connect"] * gc[t] + v["fom"]
                         + (book["rez"][r] * m * txc if v["vre"] else 0.0))
        price = float(setting["gas"]) if (setting.get("gas") is not None and t in lv["gas_technologies"]) else v["fuel_price"]
        e = (price / v["efficiency"] * gj if v["efficiency"] and v["fuel_price"] is not None else 0.0) + v["vom"] + v["ccs"]
        if carbon and v["emits"] and v["efficiency"]:
            e += carbon * (1 - v["capture"]) * gr["emission_factor"] * gj / v["efficiency"]
        out["gen"][k] = e
    for k, sr in book["sto_region"].items():
        s = k.split("|")[0]
        v = book["sto"][s]
        out["sto"][k] = (cx[s] * sr["regfac"] + sr["connect"] / v["duration"]) * stc[s] + v["fom"] / v["duration"]
    for link, c in book["tx"].items():
        out["tx"][link] = c * m * txc
    if setting.get("nuclear"):
        out["const"] = foak_cost(book, setting, gc)
    return out


def foak_unit_costs(book: dict, setting: dict) -> dict:
    """What each of the first three plants costs to build at a setting, in $/MW: its technology's own cost (a
    large plant's at the build cost slider's figure, the small reactor's always CSIRO's), the premium on it
    for being first, and its connection to the grid."""
    lv, step = book["levers"], setting["nuclear"]
    if step not in ("low", "csiro", "high"):
        raise ValueError(f"nuclear setting {step!r}")
    return {k: capex(book, setting, k.split("|")[0]) * (1 + lv["foak_premium"][step][k]) + f["connect"] for k, f in book["foak"].items()}


def foak_cost(book: dict, setting: dict, gc: dict | None = None, unit: dict | None = None) -> float:
    """The first plants' yearly cost at a setting: a constant in the total, as they are always built.
    unit: their costs in $/MW, when not the setting's own (a run solved with other figures)."""
    if gc is None:
        gc, _, _ = conversions(book, setting)
    unit = unit or foak_unit_costs(book, setting)
    total = 0.0
    for k, f in book["foak"].items():
        t = k.split("|")[0]
        total += f["cap"] * unit[k] * gc[t] + f["cap"] * book["gen"][t]["fom"]
    return total


def foak_solved(book: dict, case: dict | None) -> dict:
    """The first plants' costs a case was solved with, in $/MW: the data's, after the case's own changes
    (or those it had when it was solved, where its definition has been corrected since)."""
    out = {k: f["cost"] for k, f in book["foak"].items()}
    changes = ((case or {}).get("first_plants_before") or {}).get("changes") or [c for c in (case or {}).get("changes", []) if c.get("param") == "FOAKProjCapCost"]
    for ch in changes:
        ix = ch["index"]
        keys = [key(*x) for x in ix["keys"]] if "keys" in ix else [k for k in out if k.split("|")[0] in
                                                                  ([ix["first"]] if isinstance(ix["first"], str) else ix["first"])]
        for k in keys:
            out[k] = float(ch["value"]) if "value" in ch else out[k] * float(ch["scale"])
    return out


# ---------------------------------------------------------------- checks

def compare(a: dict, b: dict) -> tuple[float, str]:
    """Largest relative difference between two unit-cost sets, and where."""
    worst, where = 0.0, ""
    for part in ("cap", "gen", "sto", "tx"):
        for k in set(a[part]) | set(b[part]):
            x, y = a[part].get(k, 0.0), b[part].get(k, 0.0)
            d = abs(x - y) / max(abs(x), abs(y), 1e-9)
            if d > worst:
                worst, where = d, f"{part} {k}: {x} vs {y}"
    x, y = a["const"], b["const"]
    d = abs(x - y) / max(abs(x), abs(y), 1e-9)
    if d > worst:
        worst, where = d, f"const: {x} vs {y}"
    return worst, where


def lp_unit_costs(sv0: dict, raw: dict, case: dict | None) -> dict:
    """The unit costs read back from the objective of the built linopy model."""
    import numpy as np
    import overrides
    import sem_linopy
    sv = overrides.apply_scalars(case, sv0) if case else dict(sv0)
    m, pd_ = sem_linopy.build(sv, raw, SCENARIO, case=case)
    obj_scale = 1e3
    expr = m.objective.expression if hasattr(m.objective, "expression") else m.objective
    flat = expr.flat
    coef = np.zeros(int(max(int(flat["vars"].max()) + 1, m._xCounter)))
    np.add.at(coef, flat["vars"].to_numpy(dtype=int), flat["coeffs"].to_numpy())
    coef *= obj_scale
    dt = float(sv["dt"])
    out = {"cap": {}, "gen": {}, "sto": {}, "tx": {}, "const": 0.0}

    def read(name, part, dims, per=1.0, first_h=False):
        lab = m.variables[name].labels
        if first_h:
            lab_all = lab.values
            vals_all = np.where(lab_all >= 0, coef[np.maximum(lab_all, 0)], np.nan)
            spread = np.nanmax(vals_all, axis=-1) - np.nanmin(vals_all, axis=-1)
            if np.nanmax(np.abs(spread)) > 1e-6:
                raise SystemExit(f"{name}: objective coefficients differ across hours")
            lab = lab.isel(h=0)
        for idx in np.ndindex(lab.shape):
            lb = int(lab.values[idx])
            names = [str(lab.coords[d].values[i]) for d, i in zip(dims, idx)]
            if lb < 0:
                continue
            k = f"{names[0]}-{names[1]}" if part == "tx" else key(*names)
            if part == "tx" and coef[lb] == 0:
                continue
            out[part][k] = coef[lb] / per

    read("ElecConvCap", "cap", ("GenTech", "Region"))
    read("ElecStoCap", "sto", ("ElecStoTech", "Region"))
    read("ElecEnergyProd", "gen", ("GenTech", "Region"), per=dt, first_h=True)
    read("TxCap", "tx", ("Region", "Region_al"))
    if "ONE_VAR_CONSTANT" in m.variables:
        out["const"] = float(coef[int(m.variables["ONE_VAR_CONSTANT"].labels.values.ravel()[0])])
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--gdx", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tests-file", type=Path)
    ap.add_argument("--check", type=Path, help="a slider pilot file: check every case it gives a setting for")
    ap.add_argument("--check-lp", default="", help="cases (TEST:CASE or base) to check against the built linopy model")
    ap.add_argument("--report", type=Path)
    args = ap.parse_args()
    import inputs
    import overrides
    sv0, raw, _ = inputs.load_gdx(args.gdx)
    tests = overrides.load(args.tests_file)
    sha = hashlib.sha256(Path(args.gdx).read_bytes()).hexdigest()
    book = make_book(sv0, raw, tests, sha)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(book, indent=1, sort_keys=False) + "\n")
    lines = ["# Slider price book checks", "", f"Book: {args.out} (DataUpLoad2050.gdx sha256 {sha[:12]})", ""]
    bad = 0
    # The book at CSIRO's settings is the base's own unit costs.
    base_pd, base_sv = case_data(sv0, raw, None)
    w, where = compare(coefficients(book, {"rate": book["scalars"]["DiscountRate"]}), unit_costs_from_data(base_pd, base_sv, None))
    lines += ["| case | setting | largest relative difference | where |", "| --- | --- | --- | --- |",
              f"| base | CSIRO | {w:.2e} | {where} |"]
    bad += w > 1e-9
    if args.check:
        plan = json.loads(args.check.read_text())
        for cid, sysdef in plan["settings"].items():
            if cid == "base" or sysdef.get("setting") is None:
                continue  # a price no slider has (C07, C17, nuclear-only lives): still a candidate, not checkable here
            t, c = cid.split(":")
            case = overrides.get_case(tests, t, c)
            pd_, sv = case_data(sv0, raw, case)
            mine, data = coefficients(book, sysdef["setting"]), unit_costs_from_data(pd_, sv, case.get("model"))
            raw_case = tests["tests"][t]["cases"][c]
            if any(ch.get("param") == "FOAKProjCapCost" and "scale" in ch for ch in raw_case["changes"]):
                # these runs scaled the first plants' costs, connection included; the page prices each plant from its
                # own cost, premium and connection, and slider_estimate.py restates the runs for it
                mine["const"] = foak_cost(book, sysdef["setting"], unit=foak_solved(book, raw_case))
            w, where = compare(mine, data)
            lines.append(f"| {cid} | {json.dumps(sysdef['setting'], sort_keys=True)} | {w:.2e} | {where} |")
            bad += w > 1e-9
    if args.check_lp:
        lines += ["", "## Against the built linopy model's objective", "", "| case | largest relative difference | where |", "| --- | --- | --- |"]
        for cid in [c for c in args.check_lp.split(",") if c]:
            case = None if cid == "base" else overrides.get_case(tests, *cid.split(":"))
            pd_, sv = case_data(sv0, raw, case)
            mine = unit_costs_from_data(pd_, sv, (case or {}).get("model"))
            lp = lp_unit_costs(sv0, raw, case)
            # the LP has no column for a unit cost whose variable it leaves out (tx links it cannot build)
            for part in ("cap", "gen", "sto", "tx"):
                for k in list(mine[part]):
                    if k not in lp[part] and mine[part][k] == 0:
                        del mine[part][k]
            w, where = compare(mine, lp)
            lines.append(f"| {cid} | {w:.2e} | {where} |")
            bad += w > 1e-9
            print(cid, w, where, flush=True)
    lines += ["", "All within 1e-9." if not bad else f"{bad} outside 1e-9."]
    text = "\n".join(lines) + "\n"
    if args.report:
        args.report.write_text(text)
    print(text)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
