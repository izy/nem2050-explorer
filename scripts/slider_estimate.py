#!/usr/bin/env python3
"""The slider estimator: the cheapest stored system, priced again at the slider's prices.

    python3 scripts/slider_estimate.py collect --plan data/sliders/pilot-1.json --records DIR [DIR ...]
    python3 scripts/slider_estimate.py check [--md data/sliders/accuracy-1.md] [--json data/sliders/accuracy-1.json]
    python3 scripts/slider_estimate.py page --out site/data/sliders.json

A price slider (discount rate, economic life, gas price, a carbon price with no fossil share target,
the first nuclear plants' premium, nuclear build cost) changes unit costs only, never what the model
allows, so every system solved under the same limits stays feasible at the slider's prices. Its
total cost there, priced from its quantities.csv (scripts/slider_prices.py), is at least the true
cheapest cost at those prices, and equal to it at the prices the system was solved at. The estimate
is the lowest of these over the stored systems: never below the true answer (up to the solver's
1e-4 tolerance), and exact at a stored run.

Limits come in fixed steps, each with its own stored systems (data/sliders/pilot-1.json):
S0 CSIRO's fixed fossil share, no nuclear; S1 no share target (a carbon price, possibly 0); S2 the
first nuclear plants built, with the share target; S3 both. A system is a candidate in its own set and
in the set that only relaxes it: S0's systems in S1, S2's in S3.

collect  copies each stored system's quantities.csv into data/sliders/quantities/ and writes
         data/sliders/systems.json: each system's set, role, setting, solved total cost and the sums
         the page prices it from.
check    the tests: each stored system priced at its own setting gives its solved total cost (to 1e-6),
         the page's sums give the same cost as pricing row by row, and the error on every held-back run.
page     the estimator's data for the slider page.

Two sliders that aren't prices (batch P14):
  wind_cap  a limit on new onshore wind (MW, C19's build pace). A stored system is a candidate only if it
            built no more onshore wind than the limit, so every candidate stays feasible; grids built under
            each limit are stored for this.
  weather   another year's weather (C08). The estimate at CSIRO's 2011 weather is scaled by that year's
            own published change (site.json's C08 cards); held-back runs of other years with other
            settings measure how far that is from a full run.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import slider_prices as sp  # noqa: E402

DIR = ROOT / "data" / "sliders"
PLAN = DIR / "pilot-1.json"
BOOK = DIR / "prices.json"
SYSTEMS = DIR / "systems.json"
QDIR = DIR / "quantities"
CANDIDATE_SETS = {"S0": ["S0"], "S1": ["S0", "S1"], "S2": ["S2"], "S3": ["S2", "S3"]}
NUCLEAR_TESTED_LOW = 6700000.0   # the nuclear cost slider's tested ends before batch P5 ($/MW)
NUCLEAR_TESTED_HIGH = 24000000.0
LIFE_STEPS = ["cap25", "csiro", "by_record", "plus5", "plus10"]


WIND_TOLERANCE_MW = 1.0


def feasible(sy: dict, setting: dict) -> bool:
    """A stored system can stand at this setting: under a wind limit, only if it built no more onshore wind."""
    cap = setting.get("wind_cap")
    return cap is None or sy["sums"]["new_mw"].get("WindOn", 0.0) <= float(cap) + WIND_TOLERANCE_MW


def _weather_cards() -> list:
    site = json.loads((ROOT / "site" / "data" / "site.json").read_text())
    c08 = next(a for a in site["assumptions"] if a["id"] == "C08")
    return [c for c in c08["cases"] if c["case"].isdigit() and c.get("change_pct") is not None]


def weather_changes(basis: str = "reported") -> dict:
    """Each weather year's published change from CSIRO's 2011 weather, as a fraction (site.json's C08 cards): of the cost
    per MWh, what the page shows ("reported"), or of the yearly cost ("total")."""
    k = "change_pct" if basis == "reported" else "annual_change_pct"
    return {c["case"]: round(c[k] / 100, 6) for c in _weather_cards()}


def weather_demand() -> dict:
    """Each weather year's demand against 2011's: the yearly cost's change over the change in cost per MWh. Every run in
    one year's weather serves the same demand (to 1 part in a million), so this turns its yearly cost into cost per MWh."""
    return {c["case"]: (1 + c["annual_change_pct"] / 100) / (1 + c["change_pct"] / 100) for c in _weather_cards()}


def weather_grid(sy: dict) -> bool:
    """A system solved in another year's weather: it measures that year's change, and never stands in for 2011's."""
    w = (sy.get("setting") or {}).get("weather")
    return bool(w) and str(w) != "2011"


def weather_carbon(book: dict, systems: dict) -> dict:
    """Each weather year's change under a carbon price, at every price where that year was solved with nothing else
    changed (batches P18 and on): its solve against the estimate for 2011's weather at that price, on both bases
    (total cost, and cost as CSIRO reports it). {"prices": [...], "total": {price: {year: change}}, "reported": ...}"""
    by_price: dict = {}
    for cid, sy in systems.items():
        st = sy.get("setting") or {}
        if sy["role"] == "stored" and weather_grid(sy) and set(st) == {"weather", "carbon"}:
            by_price.setdefault(float(st["carbon"]), []).append(sy)
    out = {"prices": [], "total": {}, "reported": {}}
    for price in sorted(by_price):
        ref = {"carbon": price}
        ref_total, which = estimate(book, systems, ref)
        if which is None:
            continue
        ref_rep = reported(book, ref, systems[which]["sums"], ref_total)
        k = f"{price:g}"
        out["prices"].append(price)
        out["total"][k] = {str(sy["setting"]["weather"]): round(sy["objective"] / ref_total - 1, 6) for sy in by_price[price]}
        out["reported"][k] = {str(sy["setting"]["weather"]): round(sy["reported"] / ref_rep - 1, 6) for sy in by_price[price]}
    return out


def weather_nuclear(book: dict, systems: dict) -> dict:
    """Each weather year's change with the first nuclear plants built (batch P21): its solve with nuclear at CSIRO's
    settings against the estimate for 2011's weather with the same, on both bases. {"total": {year: change}, ...}"""
    ref = {"nuclear": "csiro"}
    out = {"total": {}, "reported": {}}
    ref_total, which = estimate(book, systems, ref)
    if which is None:
        return out
    ref_rep = reported(book, ref, systems[which]["sums"], ref_total)
    for sy in systems.values():
        st = sy.get("setting") or {}
        if sy["role"] == "stored" and weather_grid(sy) and set(st) == {"weather", "nuclear"} and st["nuclear"] == "csiro":
            out["total"][str(st["weather"])] = round(sy["objective"] / ref_total - 1, 6)
            out["reported"][str(st["weather"])] = round(sy["reported"] / ref_rep - 1, 6)
    return out


def weather_wind(book: dict, systems: dict) -> dict:
    """Each weather year's change with each wind build limit (batch P22): its solve with that limit at CSIRO's other
    settings against the estimate for 2011's weather with the same limit, on both bases.
    {"total": {"31200": {year: change}, ...}, "reported": ...}"""
    out = {"total": {}, "reported": {}}
    caps = sorted({float(sy["setting"]["wind_cap"]) for sy in systems.values()
                   if sy["role"] == "stored" and weather_grid(sy) and set(sy.get("setting") or {}) == {"weather", "wind_cap"}})
    for cap in caps:
        ref = {"wind_cap": cap}
        ref_total, which = estimate(book, systems, ref)
        if which is None:
            continue
        ref_rep = reported(book, ref, systems[which]["sums"], ref_total)
        k = f"{cap:g}"
        out["total"][k], out["reported"][k] = {}, {}
        for sy in systems.values():
            st = sy.get("setting") or {}
            if sy["role"] == "stored" and weather_grid(sy) and set(st) == {"weather", "wind_cap"} and float(st["wind_cap"]) == cap:
                out["total"][k][str(st["weather"])] = round(sy["objective"] / ref_total - 1, 6)
                out["reported"][k][str(st["weather"])] = round(sy["reported"] / ref_rep - 1, 6)
    return out


def weather_wind_nuclear(book: dict, systems: dict) -> dict:
    """Each weather year's change with each wind build limit and the first nuclear plants (batch P28): its solve with
    that limit and nuclear at CSIRO's settings (and CSIRO's rule) against the estimate for 2011's weather with the
    same, on both bases. {"total": {"31200": {year: change}, ...}, "reported": ...}"""
    out = {"total": {}, "reported": {}}
    keep = lambda sy: (sy["role"] == "stored" and weather_grid(sy) and set(sy.get("setting") or {}) == {"weather", "wind_cap", "nuclear"}
                       and sy["setting"]["nuclear"] == "csiro")
    for cap in sorted({float(sy["setting"]["wind_cap"]) for sy in systems.values() if keep(sy)}):
        ref = {"wind_cap": cap, "nuclear": "csiro"}
        ref_total, which = estimate(book, systems, ref)
        if which is None:
            continue
        ref_rep = reported(book, ref, systems[which]["sums"], ref_total)
        k = f"{cap:g}"
        out["total"][k], out["reported"][k] = {}, {}
        for sy in systems.values():
            if keep(sy) and float(sy["setting"]["wind_cap"]) == cap:
                out["total"][k][str(sy["setting"]["weather"])] = round(sy["objective"] / ref_total - 1, 6)
                out["reported"][k][str(sy["setting"]["weather"])] = round(sy["reported"] / ref_rep - 1, 6)
    return out


def weather_both(book: dict, systems: dict) -> dict:
    """Each weather year's change with both a carbon price and the first nuclear plants (batches P23 and on), at every
    price where that year was solved with nuclear at CSIRO's settings: its solve against the estimate for 2011's
    weather with the same, on both bases. {"prices": [...], "total": {price: {year: change}}, "reported": ...}"""
    by_price: dict = {}
    for sy in systems.values():
        st = sy.get("setting") or {}
        if sy["role"] == "stored" and weather_grid(sy) and set(st) == {"weather", "nuclear", "carbon"} and st["nuclear"] == "csiro":
            by_price.setdefault(float(st["carbon"]), []).append(sy)
    out = {"prices": [], "total": {}, "reported": {}}
    for price in sorted(by_price):
        ref = {"nuclear": "csiro", "carbon": price}
        ref_total, which = estimate(book, systems, ref)
        if which is None:
            continue
        ref_rep = reported(book, ref, systems[which]["sums"], ref_total)
        k = f"{price:g}"
        out["prices"].append(price)
        out["total"][k] = {str(sy["setting"]["weather"]): round(sy["objective"] / ref_total - 1, 6) for sy in by_price[price]}
        out["reported"][k] = {str(sy["setting"]["weather"]): round(sy["reported"] / ref_rep - 1, 6) for sy in by_price[price]}
    return out


def weather_wind_carbon(book: dict, systems: dict) -> dict:
    """Each weather year's change with a wind build limit and a carbon price (batch P24 and on), at every price where
    that year was solved with that limit: its solve against the estimate for 2011's weather with the same limit and
    price, on both bases. {"31200": {"prices": [...], "total": {price: {year: change}}, "reported": ...}, ...}"""
    groups: dict = {}
    for sy in systems.values():
        st = sy.get("setting") or {}
        if sy["role"] == "stored" and weather_grid(sy) and set(st) == {"weather", "wind_cap", "carbon"}:
            groups.setdefault(float(st["wind_cap"]), {}).setdefault(float(st["carbon"]), []).append(sy)
    out = {}
    for cap, by_price in sorted(groups.items()):
        t = {"prices": [], "total": {}, "reported": {}}
        for price in sorted(by_price):
            ref = {"wind_cap": cap, "carbon": price}
            ref_total, which = estimate(book, systems, ref)
            if which is None:
                continue
            ref_rep = reported(book, ref, systems[which]["sums"], ref_total)
            k = f"{price:g}"
            t["prices"].append(price)
            t["total"][k] = {str(sy["setting"]["weather"]): round(sy["objective"] / ref_total - 1, 6) for sy in by_price[price]}
            t["reported"][k] = {str(sy["setting"]["weather"]): round(sy["reported"] / ref_rep - 1, 6) for sy in by_price[price]}
        out[f"{cap:g}"] = t
    return out


def weather_wind_both(book: dict, systems: dict) -> dict:
    """Each weather year's change with a wind build limit, the first nuclear plants and a carbon price (batch P29 and
    on), at every price where that year was solved with all three: its solve against the estimate for 2011's weather
    with the same, on both bases. {"31200": {"prices": [...], "total": {price: {year: change}}, "reported": ...}, ...}"""
    groups: dict = {}
    for sy in systems.values():
        st = sy.get("setting") or {}
        if (sy["role"] == "stored" and weather_grid(sy) and set(st) == {"weather", "wind_cap", "nuclear", "carbon"}
                and st["nuclear"] == "csiro"):
            groups.setdefault(float(st["wind_cap"]), {}).setdefault(float(st["carbon"]), []).append(sy)
    out = {}
    for cap, by_price in sorted(groups.items()):
        t = {"prices": [], "total": {}, "reported": {}}
        for price in sorted(by_price):
            ref = {"wind_cap": cap, "nuclear": "csiro", "carbon": price}
            ref_total, which = estimate(book, systems, ref)
            if which is None:
                continue
            ref_rep = reported(book, ref, systems[which]["sums"], ref_total)
            k = f"{price:g}"
            t["prices"].append(price)
            t["total"][k] = {str(sy["setting"]["weather"]): round(sy["objective"] / ref_total - 1, 6) for sy in by_price[price]}
            t["reported"][k] = {str(sy["setting"]["weather"]): round(sy["reported"] / ref_rep - 1, 6) for sy in by_price[price]}
        # A price solved for one year only adds a point to that year's line; the page asks for the others.
        t["needed"] = [p for p in t["prices"] if len(t["reported"][f"{p:g}"]) > 1]
        out[f"{cap:g}"] = t
    return out


WEATHER_WIND_TOP = 150.0  # the highest carbon price the page has shown for a weather year with a wind limit since batch P29


def weather_wind_tops(systems: dict) -> dict:
    """The highest carbon price shown for another weather year with each wind build limit, without and with the first
    nuclear plants: the highest solved with that same combination, or WEATHER_WIND_TOP where that is lower.
    {"36000": {"none": 517.0, "nuclear": 150.0}, ...}"""
    out: dict = {}
    for sy in systems.values():
        st = sy.get("setting") or {}
        if weather_grid(sy) and st.get("wind_cap") is not None and st.get("carbon") is not None:
            t = out.setdefault(f"{float(st['wind_cap']):g}", {"none": WEATHER_WIND_TOP, "nuclear": WEATHER_WIND_TOP})
            k = "nuclear" if st.get("nuclear") else "none"
            t[k] = max(t[k], float(st["carbon"]))
    return dict(sorted(out.items()))


def weather_points(y: str, w0: float, at_carbon: dict, basis: str) -> list:
    """(price, change) points for one year: the published change at no carbon price, then each price at which
    that year was solved. (The page shows a year with a carbon price only once it is solved at every measured
    price: sliders.js weatherMeasured.)"""
    pts = [(0.0, w0)]
    for price in at_carbon.get("prices", []):
        ch = at_carbon[basis].get(f"{price:g}", {}).get(y)
        if ch is not None:
            pts.append((price, ch))
    return pts


def _through(c: float, pts: list) -> float:
    """1 + the change at carbon price c, on straight lines through (price, change) points, held at the last."""
    if c >= pts[-1][0]:
        return 1.0 + pts[-1][1]
    for (p0, v0), (p1, v1) in zip(pts, pts[1:]):
        if c <= p1:
            return 1.0 + v0 + (v1 - v0) * (c - p0) / (p1 - p0)
    return 1.0 + pts[-1][1]


def weather_factor(setting: dict, changes: dict | None = None, at_carbon: dict | None = None, basis: str = "reported",
                   at_nuclear: dict | None = None, at_wind: dict | None = None, at_both: dict | None = None,
                   at_wind_carbon: dict | None = None, at_wind_nuclear: dict | None = None,
                   at_wind_both: dict | None = None) -> float:
    """Another year's weather scales the estimate by that year's change. With CSIRO's fossil-share rule that is the
    published C08 change; with a carbon price it runs in straight lines through the changes measured at each solved
    price, and stays at the last one above it; with the first nuclear plants (and the rule), the change measured
    with them; with a wind build limit (and the rule, no nuclear), the change measured with that limit; with both a
    carbon price and nuclear, straight lines from the change with nuclear alone through the changes measured with
    both at each solved price, held at the last above it; with a wind build limit and a carbon price, straight lines
    from the change with that limit alone through the changes measured with both; with a wind build limit and the
    first nuclear plants (and the rule), the change measured with both; with a wind build limit, nuclear and a carbon
    price, straight lines from the change with that limit and nuclear through the changes measured with all three."""
    y = setting.get("weather")
    if not y or y == "2011":
        return 1.0
    y = str(y)
    changes = changes if changes is not None else weather_changes(basis)
    w0 = changes[y]
    c = setting.get("carbon")
    wcap = setting.get("wind_cap")
    if c is not None and not setting.get("nuclear") and wcap is not None:
        t = (at_wind_carbon or {}).get(f"{float(wcap):g}")
        w_w = ((at_wind or {}).get(basis, {}).get(f"{float(wcap):g}") or {}).get(y)
        if t and t.get("prices") and w_w is not None:
            return _through(float(c), weather_points(y, w_w, t, basis))
        return 1.0 + w0
    if c is not None and setting.get("nuclear") and wcap is not None and at_wind_both:
        t = at_wind_both.get(f"{float(wcap):g}")
        w_wn = (((at_wind_nuclear or {}).get(basis) or {}).get(f"{float(wcap):g}") or {}).get(y)
        if t and t.get("prices") and w_wn is not None:
            return _through(float(c), weather_points(y, w_wn, t, basis))
    if c is not None and setting.get("nuclear"):
        if at_both and at_both.get("prices") and at_nuclear and y in at_nuclear.get(basis, {}):
            return _through(float(c), weather_points(y, at_nuclear[basis][y], at_both, basis))
        return 1.0 + w0
    if c is None and not setting.get("nuclear") and wcap is not None and at_wind:
        ch = at_wind.get(basis, {}).get(f"{float(wcap):g}", {}).get(y)
        if ch is not None:
            return 1.0 + ch
    if c is None and setting.get("nuclear") and wcap is not None and at_wind_nuclear:
        ch = at_wind_nuclear.get(basis, {}).get(f"{float(wcap):g}", {}).get(y)
        if ch is not None:
            return 1.0 + ch
    if c is None and setting.get("nuclear") and at_nuclear and y in at_nuclear.get(basis, {}):
        return 1.0 + at_nuclear[basis][y]
    if c is None or not at_carbon or not at_carbon.get("prices"):
        return 1.0 + w0
    pts = weather_points(y, w0, at_carbon, basis)
    c = float(c)
    if c >= pts[-1][0]:
        return 1.0 + pts[-1][1]
    for (p0, v0), (p1, v1) in zip(pts, pts[1:]):
        if c <= p1:
            return 1.0 + v0 + (v1 - v0) * (c - p0) / (p1 - p0)
    return 1.0 + pts[-1][1]


def set_of(setting: dict) -> str:
    no_target = setting.get("carbon") is not None
    return {(False, False): "S0", (True, False): "S1", (False, True): "S2", (True, True): "S3"}[(no_target, bool(setting.get("nuclear")))]


def folder(case_id: str) -> str:
    return "Ren70" if case_id == "base" else "Ren70-" + case_id.replace(":", "-")


def read_quantities(path: Path) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def num(x) -> float:
    return float(x) if x not in (None, "") else 0.0


def price_rows(book: dict, setting: dict, rows: list[dict]) -> float:
    """Total cost of a system at a setting, row by row: every unit cost times its quantity."""
    c = sp.coefficients(book, setting)
    total = c["const"]
    for r in rows:
        k = sp.key(r["technology"], r["region"])
        if r["kind"] == "generation":
            total += c["cap"][k] * num(r["new_capacity_mw"]) + c["gen"][k] * num(r["generation_gwh"]) * 1e3
        elif r["kind"] == "storage":
            total += c["sto"][k] * num(r["new_storage_energy_mwh"])
        elif r["kind"] == "transmission":
            new = num(r["new_capacity_mw"])
            if new:
                total += c["tx"][r["link"]] * new
    return total


def sums(book: dict, rows: list[dict]) -> dict:
    """A system's quantities summed by what the sliders change, so the page can price it quickly:
    new capacity weighted by each region's cost factor (priced at the technology's build cost at the
    setting), the rest of each technology's capital cost, renewable zone and interconnector costs,
    gas burnt, emissions, and what no slider changes (fixed)."""
    lv, gj = book["levers"], book["scalars"]["GJperMWh"]
    out = {"regcap": {}, "cap": {}, "rez": 0.0, "sto_regcap": {}, "sto": {}, "tx": 0.0, "fixed": 0.0, "gas_gj": {}, "emissions_t": 0.0,
           "coal_gj": 0.0, "new_mw": {}}
    add = lambda d, k, v: d.__setitem__(k, d.get(k, 0.0) + v)  # noqa: E731
    for r in rows:
        if r["kind"] == "generation":
            t, reg = r["technology"], r["region"]
            v, gr = book["gen"][t], book["gen_region"][sp.key(t, reg)]
            new, mwh = num(r["new_capacity_mw"]), num(r["generation_gwh"]) * 1e3
            add(out["regcap"], t, new * gr["regfac"])
            add(out["new_mw"], t, new)  # new capacity itself, for limits on what may be built (wind_cap)
            add(out["cap"], t, new * (gr["connect"] + v["ibr"] + v["fuel_connect"]))
            out["fixed"] += new * v["fom"] + mwh * (v["vom"] + v["ccs"])
            if v["vre"]:
                out["rez"] += new * book["rez"][reg]
            if v["efficiency"]:
                if t in lv["gas_technologies"]:
                    add(out["gas_gj"], t, mwh * gj / v["efficiency"])
                else:
                    out["fixed"] += mwh * v["fuel_price"] / v["efficiency"] * gj
                if t == "USCBlack":
                    out["coal_gj"] += mwh * gj / v["efficiency"]
                if v["emits"]:
                    out["emissions_t"] += mwh * (1 - v["capture"]) * gr["emission_factor"] * gj / v["efficiency"]
        elif r["kind"] == "storage":
            s, reg = r["technology"], r["region"]
            v, sr = book["sto"][s], book["sto_region"][sp.key(s, reg)]
            e = num(r["new_storage_energy_mwh"])
            add(out["sto_regcap"], s, e * sr["regfac"])
            add(out["sto"], s, e * sr["connect"] / v["duration"])
            out["fixed"] += e * v["fom"] / v["duration"]
        elif r["kind"] == "transmission":
            new = num(r["new_capacity_mw"])
            if new:
                out["tx"] += new * book["tx"][r["link"]]
    return out


def price_sums(book: dict, setting: dict, s: dict) -> float:
    """The same total as price_rows, from the sums (what the page computes)."""
    gc, stc, txc = sp.conversions(book, setting)
    m = float(setting.get("tx") or 1.0)
    total = s["fixed"] + (s["rez"] + s["tx"]) * m * txc
    for t, w in s["regcap"].items():
        total += (sp.capex(book, setting, t) * w + s["cap"][t]) * gc[t]
    for k, w in s["sto_regcap"].items():
        total += (sp.capex(book, setting, k) * w + s["sto"][k]) * stc[k]
    for t, gjs in s["gas_gj"].items():
        total += gjs * (float(setting["gas"]) if setting.get("gas") is not None else book["gen"][t]["fuel_price"])
    total += s["emissions_t"] * (setting.get("carbon") or 0.0)
    if setting.get("nuclear"):
        total += sp.foak_cost(book, setting, gc)
    return total


def reported(book: dict, setting: dict, s: dict, total: float) -> float:
    """A system's cost as CSIRO reports it, and as the cards show it, from its total cost at a setting:
    without carbon payments (a transfer, not a cost of the grid) and with black coal at the price
    CSIRO's tables use (scripts/sem_results.py, the csiro_reporting view)."""
    lv = book["levers"]
    return (total - s["emissions_t"] * (setting.get("carbon") or 0.0)
            - s["coal_gj"] * (lv["coal_price_solved"] - lv["coal_price_reported"]))


def estimate(book: dict, systems: dict, setting: dict, leave_out: str | None = None) -> tuple[float, str]:
    """The lowest total cost of any stored candidate system at this setting, and which system it is."""
    best, which = None, None
    for cid, sy in systems.items():
        if (sy["role"] != "stored" or cid == leave_out or weather_grid(sy)
                or sy["set"] not in CANDIDATE_SETS[set_of(setting)] or not feasible(sy, setting)):
            continue
        c = price_sums(book, setting, sy["sums"])
        if best is None or c < best:
            best, which = c, cid
    return best, which


# The cost shown at a carbon price between two solved ones. The total cost (carbon payments included) is estimated within
# about 0.1%, but the cost shown leaves the payments out, and near a price where the grid changes, grids with almost the
# same total differ by several per cent in it. The total itself says where between them the answer lies: each extra dollar
# a tonne adds a dollar for every tonne still emitted, so how fast the total rises between the two prices is the average
# emissions there. Emissions only fall as the price rises, from the lower price's to the higher price's, so a curve that
# falls from one to the other with that average gives the emissions at the price asked for, and the cost shown is the
# total less the payments on them. "Solved prices" are those of the stored grids with the same wind limit, weather year
# and first plants (built or not) and nothing else moved. sliders.js betweenPrices is the same rule.
def price_key(setting: dict) -> str:
    cap = setting.get("wind_cap")
    return f"{'' if cap is None else format(float(cap), 'g')}|{setting.get('weather') or '2011'}|{1 if setting.get('nuclear') else 0}"


def solved_prices(systems: dict) -> dict:
    """The carbon prices solved for each wind limit, weather year and nuclear choice with the other sliders at CSIRO's settings."""
    out: dict = {}
    for sy in systems.values():
        st = sy.get("setting")
        if sy["role"] == "stored" and st and (st.get("carbon") or 0) > 0 and st.get("nuclear") in (None, "csiro") and not others_moved(st):
            out.setdefault(price_key(st), set()).add(float(st["carbon"]))
    return {k: sorted(v) for k, v in sorted(out.items())}


_SP_CACHE: dict = {}


def prices_beside(systems: dict, setting: dict) -> tuple[float, float] | None:
    """The solved prices on either side of this setting's carbon price (None: it is one of them, or outside them)."""
    c = setting.get("carbon")
    if not c:
        return None
    k = id(systems)
    if k not in _SP_CACHE or _SP_CACHE[k][0] is not systems:
        _SP_CACHE[k] = (systems, solved_prices(systems))
    ps = _SP_CACHE[k][1].get(price_key(setting), [])
    if c in ps or not ps or c < ps[0] or c > ps[-1]:
        return None
    return max(p for p in ps if p < c), min(p for p in ps if p > c)


def between_prices(c: float, low: tuple, high: tuple, demand: float) -> float:
    """The cost shown at price c, from (price, total cost, cost shown, the coal price restatement) at the solved prices beside it."""
    (p1, t1, r1, k1), (p2, t2, r2, k2) = low, high
    e1, e2 = (t1 - r1 * demand - k1) / p1, (t2 - r2 * demand - k2) / p2
    h, t = p2 - p1, (c - p1) / (p2 - p1)
    if e1 - e2 <= 1e-9 * abs(e1):  # no fall in emissions to go by (nearly level, at low prices): a straight line
        return r1 + (r2 - r1) * t
    m = min(0.98, max(0.02, ((t2 - t1) / h - e2) / (e1 - e2)))
    if m >= 0.5:  # the emissions fall late: near the higher price
        a = m / (1 - m)
        fall, area = 1 - t ** a, t - t ** (a + 1) / (a + 1)
    else:
        b = (1 - m) / m
        fall, area = (1 - t) ** b, (1 - (1 - t) ** (b + 1)) / (b + 1)
    e = e2 + (e1 - e2) * fall
    total = t1 + h * (e2 * t + (e1 - e2) * area) + t * (t2 - t1 - h * (e2 + (e1 - e2) * m))
    shown = (total - c * e - (k1 + (k2 - k1) * t)) / demand
    return min(max(r1, r2), max(min(r1, r2), shown))


def estimate_reported(book: dict, systems: dict, setting: dict, leave_out: str | None = None) -> tuple[float, float, str]:
    """The estimate as the page shows it: the cheapest system's total cost, and the cost as CSIRO reports it (at a carbon
    price between two solved ones, from how fast the total rises between them)."""
    total, rep, which = estimate_at(book, systems, setting, leave_out)
    beside = prices_beside(systems, setting) if which is not None and leave_out is None else None
    if beside is None:
        return total, rep, which
    ends = []
    for p in beside:
        t, r, w = estimate_at(book, systems, dict(setting, carbon=p))
        ends.append((p, t, r, systems[w]["sums"]["coal_gj"] * (book["levers"]["coal_price_solved"] - book["levers"]["coal_price_reported"])))
    year = str(setting.get("weather") or "2011")
    return total, between_prices(setting["carbon"], *ends, 1.0 if year == "2011" else weather_demand()[year]), which


def estimate_at(book: dict, systems: dict, setting: dict, leave_out: str | None = None) -> tuple[float, float, str]:
    """The cheapest system's total cost and its cost as CSIRO reports it, each with the weather year's change."""
    total, which = estimate(book, systems, setting, leave_out)
    if which is None:  # no stored grid stands under this wind limit
        return None, None, None
    wc = _weather_carbon_cached(book, systems) if setting.get("weather") and setting.get("carbon") is not None else None
    wn = _weather_nuclear_cached(book, systems) if setting.get("weather") and setting.get("nuclear") and setting.get("carbon") is None else None
    ww = (_weather_wind_cached(book, systems) if setting.get("weather") and setting.get("wind_cap") is not None
          and not setting.get("nuclear") and setting.get("carbon") is None else None)
    wb = wwc = None
    if setting.get("weather") and setting.get("nuclear") and setting.get("carbon") is not None:
        wb, wn = _weather_both_cached(book, systems), _weather_nuclear_cached(book, systems)
    if setting.get("weather") and setting.get("wind_cap") is not None and setting.get("carbon") is not None and not setting.get("nuclear"):
        wwc, ww = _weather_wind_carbon_cached(book, systems), _weather_wind_cached(book, systems)
    wwn = (_weather_wind_nuclear_cached(book, systems) if setting.get("weather") and setting.get("wind_cap") is not None
           and setting.get("nuclear") else None)
    wwb = (_weather_wind_both_cached(book, systems) if setting.get("weather") and setting.get("wind_cap") is not None
           and setting.get("nuclear") and setting.get("carbon") is not None else None)
    kw = dict(at_carbon=wc, at_nuclear=wn, at_wind=ww, at_both=wb, at_wind_carbon=wwc, at_wind_nuclear=wwn, at_wind_both=wwb)
    f_total = weather_factor(setting, basis="total", **kw)
    f_rep = weather_factor(setting, basis="reported", **kw)
    return total * f_total, reported(book, setting, systems[which]["sums"], total) * f_rep, which


# How far the shown cost steps beside a setting. The estimate picks the stored grid with the lowest full cost, but the
# page shows cost without the carbon payments, which steps where the pick changes. The true shown cost lies between
# the grids on either side of the step, so the estimate can be out by as much as the whole step. "Beside" is the
# next grid up and down in carbon price on the slider, and any grid within STEP_TIE of the lowest full cost (the
# pick could change with any slider there). Above STEP_FAR dollars a tonne with another slider moved too, few runs
# were solved close by, and grids nearly equal in full cost differ most in the cost shown: STEP_TIE_FAR there, about
# twice the widest gap in full cost found at such settings. sliders.js stepBeside is the same rule.
STEP_TIE, STEP_TIE_FAR, STEP_FAR = 0.002, 0.006, 150.0
CARBON_TOP = 517.0


def others_moved(setting: dict) -> bool:
    """Whether a slider besides the carbon price, the first nuclear plants, the wind limit and the weather year is moved."""
    return bool(abs((setting.get("rate") or 0.07) - 0.07) > 1e-9 or setting.get("gas") is not None
                or (setting.get("life") or "csiro") != "csiro" or abs((setting.get("tx") or 1) - 1) > 1e-9 or setting.get("renewables")
                or (setting.get("nuclear") and (setting["nuclear"] != "csiro" or setting.get("nuclear_cost"))))


WEATHER_MOVED_TOP = 150.0


def weather_moved(setting: dict) -> bool:
    """Another weather year with a carbon price above WEATHER_MOVED_TOP and another slider moved too. The estimate scales
    2011's answer by the year's own change, measured with the other sliders at CSIRO's settings, and batch P42's full
    runs found that too rough up there. Judged on its own: until its runs pass, the page stops at that price."""
    return bool(setting.get("weather") and str(setting["weather"]) != "2011" and (setting.get("carbon") or 0.0) > WEATHER_MOVED_TOP
                and others_moved(setting))


def step_beside(book: dict, systems: dict, setting: dict, leave_out: tuple | frozenset = ()) -> float:
    """The widest gap in shown cost between the grid picked at this setting and the ones beside it, as a fraction."""
    flat = dict(setting, carbon=0.0) if setting.get("carbon") is not None else setting
    c = setting.get("carbon") or 0.0
    grids = []
    for cid, sy in systems.items():
        if (sy["role"] != "stored" or cid in leave_out or weather_grid(sy)
                or sy["set"] not in CANDIDATE_SETS[set_of(setting)] or not feasible(sy, setting)):
            continue
        a = price_sums(book, flat, sy["sums"])
        grids.append((a, sy["sums"]["emissions_t"], reported(book, flat, sy["sums"], a)))
    if not grids:
        return 0.0
    a0, e0, r0 = min(grids, key=lambda g: g[0] + c * g[1])
    t0 = a0 + c * e0
    tie = STEP_TIE_FAR if c > STEP_FAR and others_moved(setting) else STEP_TIE
    beside = [r for a, e, r in grids if (a + c * e) / t0 - 1 <= tie]
    if setting.get("carbon") is not None:
        up, down = (CARBON_TOP, None), (0.0, None)
        for a, e, r in grids:
            if e < e0 and (a - a0) / (e0 - e) < up[0]:
                up = ((a - a0) / (e0 - e), r)
            elif e > e0 and (a0 - a) / (e - e0) > down[0]:
                down = ((a0 - a) / (e - e0), r)
        beside += [r for _, r in (up, down) if r is not None]
    return max(abs(r / r0 - 1) for r in beside)


BETWEEN_TOP = 0.01


def margin_step(book: dict, systems: dict, setting: dict, leave_out: tuple | frozenset = ()) -> float:
    """step_beside, but no more than BETWEEN_TOP between two solved prices with nothing else moved: the cost shown no longer
    steps with the grid picked there, and every run kept aside at such settings was within that. sliders.js marginStep."""
    step = step_beside(book, systems, setting, leave_out)
    return min(step, BETWEEN_TOP) if prices_beside(systems, setting) is not None and not others_moved(setting) else step


def kept_aside_gap(checks: dict, setting: dict) -> float | None:
    """The widest gap to runs kept aside, for this combination and each slider with a check of its own (None: none like it)."""
    s, new = set_of(setting), checks.get("new_levers", {})
    need = [checks["sets"].get(s)]
    lev = checks.get("levers", {})
    if setting.get("tx") and abs(setting["tx"] - 1) > 1e-9:
        need.append(lev.get("tx"))
    if setting.get("renewables"):
        need.append(lev.get("renewables"))
    if setting.get("life") == "by_record":
        need.append(lev.get("life_by_record"))
    if setting.get("nuclear") and (setting.get("nuclear_cost") or 0) > NUCLEAR_TESTED_HIGH:
        need.append(lev.get("nuclear_cost_high"))
    wind, weather = setting.get("wind_cap") is not None, bool(setting.get("weather")) and str(setting["weather"]) != "2011"
    if wind:
        need.append(new.get("wind_cap", {}).get(s))
    if weather:
        need.append(new.get("weather", {}).get(s))
    if wind and weather:
        need.append(new.get("wind_cap+weather", {}).get(s))
    return None if any(not v for v in need) else max(v["worst"] for v in need)


_WC_CACHE: dict = {}


def _weather_carbon_cached(book: dict, systems: dict) -> dict:
    k = (id(book), id(systems), len(systems))
    if k not in _WC_CACHE:
        _WC_CACHE[k] = weather_carbon(book, systems)
    return _WC_CACHE[k]


_WWC_CACHE: dict = {}


def _weather_wind_carbon_cached(book: dict, systems: dict) -> dict:
    k = (id(book), id(systems), len(systems))
    if k not in _WWC_CACHE:
        _WWC_CACHE[k] = weather_wind_carbon(book, systems)
    return _WWC_CACHE[k]


_WB_CACHE: dict = {}


def _weather_both_cached(book: dict, systems: dict) -> dict:
    k = (id(book), id(systems), len(systems))
    if k not in _WB_CACHE:
        _WB_CACHE[k] = weather_both(book, systems)
    return _WB_CACHE[k]


_WWB_CACHE: dict = {}


def _weather_wind_both_cached(book: dict, systems: dict) -> dict:
    k = (id(book), id(systems), len(systems))
    if k not in _WWB_CACHE:
        _WWB_CACHE[k] = weather_wind_both(book, systems)
    return _WWB_CACHE[k]


_WWN_CACHE: dict = {}


def _weather_wind_nuclear_cached(book: dict, systems: dict) -> dict:
    k = (id(book), id(systems), len(systems))
    if k not in _WWN_CACHE:
        _WWN_CACHE[k] = weather_wind_nuclear(book, systems)
    return _WWN_CACHE[k]


_WW_CACHE: dict = {}


def _weather_wind_cached(book: dict, systems: dict) -> dict:
    k = (id(book), id(systems), len(systems))
    if k not in _WW_CACHE:
        _WW_CACHE[k] = weather_wind(book, systems)
    return _WW_CACHE[k]


_WN_CACHE: dict = {}


def _weather_nuclear_cached(book: dict, systems: dict) -> dict:
    k = (id(book), id(systems), len(systems))
    if k not in _WN_CACHE:
        _WN_CACHE[k] = weather_nuclear(book, systems)
    return _WN_CACHE[k]


def load():
    """The price book and the systems, each run's costs restated to the first plants' costs at its setting, and its
    reported cost to 2011's demand."""
    book, data = json.loads(BOOK.read_text()), json.loads(SYSTEMS.read_text())
    demand = weather_demand()
    for sy in data["systems"].values():
        add = restated(book, sy)
        if add:
            sy["objective"], sy["reported"] = sy["objective"] + add, sy["reported"] + add
        if weather_grid(sy):
            # Another year's weather brings another year's demand: the cost as reported is put on 2011's demand, so it
            # stands to CSIRO's as the costs per MWh do.
            sy["reported_yearly"] = sy["reported"]
            sy["reported"] /= demand[str(sy["setting"]["weather"])]
    return book, data


def restated(book: dict, sy: dict) -> float:
    """What to add to a run's yearly cost when it was solved with other costs for the first nuclear plants than
    its setting gives. Those plants are always built, so their cost is a constant in the total and changes nothing else."""
    st = sy.get("setting") or {}
    if not sy.get("first_plants_solved") or not st.get("nuclear"):
        return 0.0
    return sp.foak_cost(book, st) - sp.foak_cost(book, st, unit=sy["first_plants_solved"])


def first_plants_solved(book: dict, tests: dict, cid: str, setting: dict | None) -> dict | None:
    if not (setting or {}).get("nuclear") or cid == "base":
        return None
    t, c = cid.split(":")
    solved, now = sp.foak_solved(book, tests[t]["cases"][c]), sp.foak_unit_costs(book, setting)
    return solved if any(abs(solved[k] - now[k]) > 1e-3 for k in now) else None


# ---------------------------------------------------------------- commands

def cmd_collect(args) -> int:
    plan = json.loads(args.plan.read_text())
    book = json.loads(BOOK.read_text())
    QDIR.mkdir(parents=True, exist_ok=True)
    tests = json.loads((ROOT / "data" / "assumptions" / "test-scenarios.json").read_text())["tests"]
    systems, missing = {}, []
    if args.add:
        # Keep every system already collected; add only the plan's settings not yet in systems.json.
        systems = json.loads(SYSTEMS.read_text())["systems"]
    for cid, d in plan["settings"].items():
        if cid in systems:
            # the plan can move a collected run between roles (a held-back run that becomes stored)
            systems[cid]["role"], systems[cid]["source"] = d["role"], d["source"]
            systems[cid]["setting"] = d["setting"]  # a corrected definition can move it (the first nuclear plants' costs)
            systems[cid].pop("first_plants_solved", None)
            if systems[cid].get("objective") is not None and (solved := first_plants_solved(book, tests, cid, d["setting"])):
                systems[cid]["first_plants_solved"] = solved
            systems[cid].pop("kept_aside_first", None)
            if d.get("kept_aside_first"):  # tested the estimate before it was stored: cmd_check still counts it
                systems[cid]["kept_aside_first"] = d["kept_aside_first"]
            continue
        if d["role"] == "held_back_published":
            systems[cid] = {k: d[k] for k in ("set", "role", "setting", "source")}
            continue
        if d.get("awaiting_gams_check"):
            # an answer accepted only because HiGHS's final check was just over its allowance, not
            # used until it has been loaded back into GAMS on the NUC and matches
            missing.append(f"{cid} (awaiting the GAMS check)")
            continue
        src = next((Path(r) / folder(cid) for r in args.records if (Path(r) / folder(cid) / "quantities.csv").exists()), None)
        if src is None:
            missing.append(cid)
            continue
        rec = json.loads((src / "run-record.json").read_text())
        res = rec["result"]
        ok = res.get("model_status") == "Optimal" or res.get("time_limited_accepted") or res.get("final_check_accepted")
        if not ok:
            missing.append(f"{cid} ({res.get('model_status')})")
            continue
        name = cid.replace(":", "-") + ".csv"
        shutil.copyfile(src / "quantities.csv", QDIR / name)
        rows = read_quantities(QDIR / name)
        rep = next((float(x["value"]) * 1e6 for x in csv.DictReader(open(src / "results.csv", newline=""))
                    if x["table"] == "annual_cost" and x["item"] == "Total" and x["view"] in ("csiro_reporting", "both")), None)
        systems[cid] = {"set": d["set"], "role": d["role"], "setting": d["setting"], "source": d["source"],
                        "objective": res["objective"], "reported": rep, "model_status": res.get("model_status"),
                        "model_commit": rec.get("model_commit"), "quantities": f"quantities/{name}",
                        "sums": sums(book, rows)}
        if solved := first_plants_solved(book, tests, cid, d["setting"]):
            systems[cid]["first_plants_solved"] = solved
    SYSTEMS.write_text(json.dumps({"about": "Stored and held-back systems for the slider estimator (scripts/slider_estimate.py). "
                                   "objective: the solve's total cost in $ a year (every cost at its own prices).",
                                   "systems": systems}, indent=1) + "\n")
    print(f"{len(systems)} systems written; missing: {missing or 'none'}")
    return 0


def published_change(cid: str) -> float | None:
    """A published case's change from Renewable 70%, as the card shows it (CSIRO's reporting basis)."""
    site = json.loads((ROOT / "site" / "data" / "site.json").read_text())
    t, c = cid.split(":")
    for a in site["assumptions"]:
        if a["id"] == t:
            for x in a["cases"]:
                if x["case"] == c and x.get("change_pct") is not None:
                    return x["change_pct"] / 100
    return None


def cmd_resum(args) -> int:
    """Each collected system's sums again from its stored quantities.csv (after the sums gain a field)."""
    book, data = json.loads(BOOK.read_text()), json.loads(SYSTEMS.read_text())
    n = 0
    for cid, sy in data["systems"].items():
        if sy.get("quantities"):
            sy["sums"] = sums(book, read_quantities(DIR / sy["quantities"]))
            n += 1
    SYSTEMS.write_text(json.dumps(data, indent=1) + "\n")
    print(f"{n} systems' sums recomputed")
    return 0


def cmd_check(args) -> int:
    book, data = load()
    systems = data["systems"]
    base = systems["base"]
    out = {"self": [], "held_back": [], "held_back_published": []}
    worst_self = 0.0
    for cid, sy in systems.items():
        if sy["role"] != "stored" or sy.get("setting") is None:
            continue
        rows = read_quantities(DIR / sy["quantities"])
        full = price_rows(book, sy["setting"], rows)
        quick = price_sums(book, sy["setting"], sy["sums"])
        rep = reported(book, sy["setting"], sy["sums"], full)
        yearly = sy.get("reported_yearly", sy["reported"])
        e = {"total": (full - sy["objective"]) / sy["objective"], "sums_vs_rows": (quick - full) / full,
             "reported": (rep - yearly) / yearly}
        worst_self = max([worst_self] + [abs(v) for v in e.values()])
        out["self"].append({"system": cid, "solved": sy["objective"], "repriced": full, **{f"error_{k}": v for k, v in e.items()}})
    for cid, sy in systems.items():
        if sy["role"] == "held_back":
            tot, rep, which = estimate_reported(book, systems, sy["setting"])
            out["held_back"].append({"system": cid, "solved": sy["objective"], "estimate": tot, "from": which,
                                     "error": (tot - sy["objective"]) / sy["objective"],
                                     "reported": sy["reported"], "estimate_reported": rep,
                                     "error_reported": (rep - sy["reported"]) / sy["reported"]})
        elif sy["role"] == "held_back_published":
            ch = published_change(cid)
            truth = None if ch is None else base["reported"] * (1 + ch)
            tot, rep, which = estimate_reported(book, systems, sy["setting"])
            out["held_back_published"].append({"system": cid, "published_reported": truth, "estimate_reported": rep, "from": which,
                                               "error_reported": None if truth is None else (rep - truth) / truth})
    errs = [max(abs(x["error"]), abs(x["error_reported"])) for x in out["held_back"]]
    # Each newer lever shows on the page only once held-back runs that move it pass too.
    by_lever = {}
    # The two newest sliders (wind build pace, weather year) are judged on their own, combination by
    # combination; their held-back runs don't count towards the older sliders or the combinations, so a
    # new slider that isn't ready yet can't hide one that is.
    NEW = ("wind_cap", "weather")
    by_new, moved = {}, []
    for x, e in zip(out["held_back"], errs):
        st = systems[x["system"]]["setting"]
        if weather_moved(st):
            moved.append(e)
            continue
        # A run that moves both is judged as the pair: the wind limit and the weather year interact, so passing
        # one at a time doesn't vouch for both together (batch P19), and a failing pair doesn't hide either alone.
        levs = [lev for lev in NEW if st.get(lev)]
        if levs:
            by_new.setdefault("+".join(levs), {}).setdefault(systems[x["system"]]["set"], []).append(e)
    out["new_levers"] = {lev: {k: {"count": len(v), "worst": max(v), "ready": max(v) < 0.01} for k, v in sorted(sets.items())}
                         for lev, sets in by_new.items()}
    out["weather_moved"] = {"above": WEATHER_MOVED_TOP, "count": len(moved), "worst": max(moved) if moved else None,
                            "ready": bool(moved) and max(moved) < 0.01}
    for x, e in zip(out["held_back"], errs):
        st = systems[x["system"]]["setting"]
        if any(st.get(lev) for lev in NEW):
            continue
        for lev in ("tx", "renewables"):
            if st.get(lev):
                by_lever.setdefault(lev, []).append(e)
        # New steps and ends show only once held-back runs on them pass
        if st.get("life") == "by_record":
            by_lever.setdefault("life_by_record", []).append(e)
        if st.get("nuclear_cost") and st["nuclear_cost"] < NUCLEAR_TESTED_LOW:
            by_lever.setdefault("nuclear_cost_low", []).append(e)
        if st.get("nuclear_cost") and st["nuclear_cost"] > NUCLEAR_TESTED_HIGH:
            by_lever.setdefault("nuclear_cost_high", []).append(e)
    out["levers"] = {lev: {"count": len(v), "worst": max(v)} for lev, v in by_lever.items()}
    # Each combination of limits (S0 to S3) is shown only once held-back runs in it pass under 1%; the
    # published cards held back count too (another solve of the same model and settings).
    by_set = {}
    for x, e in zip(out["held_back"], errs):
        if any(systems[x["system"]]["setting"].get(lev) for lev in NEW):
            continue
        by_set.setdefault(systems[x["system"]]["set"], []).append(e)
    for x in out["held_back_published"]:
        if x["error_reported"] is not None:
            by_set.setdefault(systems[x["system"]]["set"], []).append(abs(x["error_reported"]))
    out["sets"] = {k: {"count": len(v), "worst": max(v), "ready": max(v) < 0.01} for k, v in sorted(by_set.items())}
    shown = \
        [e for k, v in by_set.items() if out["sets"][k]["ready"] for e in v]
    low = [x["error"] for x in out["held_back"]]
    out["summary"] = {"self_worst": worst_self, "held_back_worst": max(errs) if errs else None,
                      "held_back_mean": sum(errs) / len(errs) if errs else None, "held_back_count": len(errs),
                      "lowest_total_error": min(low) if low else None,
                      "lowest_reported_error": min(x["error_reported"] for x in out["held_back"]) if errs else None,
                      "under_1pct": bool(errs) and max(errs) < 0.01,
                      "shown_count": len(shown), "shown_worst": max(shown) if shown else None,
                      "page_ok": out["sets"].get("S0", {}).get("ready", False) and bool(shown) and max(shown) < 0.01}
    # What the page says about how close it is, checked against every run kept aside to test it: those still aside, and
    # those stored since, with their whole batch left out as it was when they were solved.
    published = {x["system"]: x["error_reported"] for x in out["held_back_published"] if x["error_reported"] is not None}
    aside = [(cid, frozenset()) for cid, sy in systems.items() if sy["role"] == "held_back" or cid in published]
    first = {}
    for cid, sy in systems.items():
        if sy.get("kept_aside_first"):
            first.setdefault(sy["kept_aside_first"], set()).add(cid)
    aside += [(cid, frozenset(ids)) for ids in first.values() for cid in sorted(ids)]
    out["closeness"] = []
    rests = {left: {k: v for k, v in systems.items() if k not in left} for _, left in aside}
    for cid, left in aside:
        sy, rest = systems[cid], rests[left]
        _, rep, which = estimate_reported(book, rest, sy["setting"])
        gap, step = kept_aside_gap(out, sy["setting"]), margin_step(book, rest, sy["setting"])
        said = max(gap if gap is not None else out["summary"]["shown_worst"], step)
        err = published[cid] if cid in published else rep / sy["reported"] - 1
        out["closeness"].append({"system": cid, "stored_since": bool(left), "error_reported": err,
                                 "step_beside": step, "said": said, "covered": abs(err) <= said + 1e-9})
    # Each run kept aside counts once: with its error now while it is still aside, and with the error recorded while it was
    # aside if it has been stored since (worked out again today it would gain from the runs added after it).
    out["stored_since"] = json.loads(PLAN.read_text())["stored_since"]["error_reported"]
    gaps = [abs(x["error_reported"]) for x in out["closeness"] if not x["stored_since"]] + [abs(e) for e in out["stored_since"].values()]
    out["summary"] |= {"aside_count": len(gaps), "aside_within_1pct": sum(g < 0.01 for g in gaps), "aside_worst": max(gaps) if gaps else None}
    new_lines = [f"{ {'wind_cap': 'Wind build pace', 'weather': 'Weather year', 'wind_cap+weather': 'Both together'}[lev] }: " + "; ".join(
        f"{k} {v['count']} held back, worst {v['worst']:.3%}, {'shown' if v['ready'] else 'NOT shown'}" for k, v in sets.items())
        for lev, sets in out.get("new_levers", {}).items()]
    lines = ["# Slider estimator: checks", "",
             f"Stored systems priced at their own settings: worst difference {worst_self:.2e}, in total cost (against the solve), "
             "in cost as CSIRO reports it (against results.csv's csiro_reporting view), and the page's sums against row-by-row pricing.", "",
             "Held back: total cost is what the model minimises (carbon payments included), so the estimate can be above it, never "
             "below (to the solver's 1e-4); the reported cost (no carbon payments, coal at CSIRO's report price) is what the page and "
             "the cards show. The check takes the larger of the two errors.", "",
             "| held back | total, $m a year | estimate | error | reported, $m a year | estimate | error | estimated from |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for x in out["held_back"]:
        lines.append(f"| {x['system']} | {x['solved'] / 1e6:,.1f} | {x['estimate'] / 1e6:,.1f} | {x['error'] * 100:+.3f}% | "
                     f"{x['reported'] / 1e6:,.1f} | {x['estimate_reported'] / 1e6:,.1f} | {x['error_reported'] * 100:+.3f}% | {x['from']} |")
    for x in out["held_back_published"]:
        pub = "" if x["published_reported"] is None else f"{x['published_reported'] / 1e6:,.1f}"
        err = "" if x["error_reported"] is None else f"{x['error_reported'] * 100:+.3f}%"
        lines.append(f"| {x['system']} (published card, another solve) | | | | {pub} | {x['estimate_reported'] / 1e6:,.1f} | {err} | {x['from']} |")
    sm = out["summary"]
    if sm["held_back_count"]:
        lines += ["", f"Held back: {sm['held_back_count']} runs, mean error {sm['held_back_mean'] * 100:.3f}%, worst {sm['held_back_worst'] * 100:.3f}%: "
                  + ("under 1% of total cost." if sm["under_1pct"] else "NOT under 1% of total cost.")
                  + f" Lowest signed error: total {sm['lowest_total_error'] * 100:+.3f}%, reported {sm['lowest_reported_error'] * 100:+.3f}%."]
        lines += ["", "By combination of limits (S0 CSIRO's fixed share; S1 no share target, a carbon price; S2 the first nuclear plants; S3 both): "
                  + "; ".join(f"{k} {v['count']} held back, worst {v['worst'] * 100:.3f}%, {'shown' if v['ready'] else 'NOT shown'}" for k, v in out["sets"].items())
                  + f". The page shows the combinations that pass: {sm['shown_count']} runs held back, worst {sm['shown_worst'] * 100:.3f}%."]
    if new_lines:
        lines += ["", "The newest sliders, judged on their own by combination (their held-back runs aren't counted above): " + ". ".join(new_lines) + "."]
    wm = out["weather_moved"]
    if wm["count"]:
        lines += ["", f"Another weather year with a carbon price above ${WEATHER_MOVED_TOP:g} a tonne and another slider moved, judged on its own: "
                  f"{wm['count']} held back, worst {wm['worst']:.3%}, {'shown' if wm['ready'] else 'NOT shown: the page stops at that price'}."]
    cl = out["closeness"]
    since = out["stored_since"]
    lines += ["", f"How close the page says it is: the wider of the gap above and the step in shown cost beside the setting. It covers "
              f"{sum(x['covered'] for x in cl)} of the {len(cl)} runs kept aside that can be worked out again, counting those stored since "
              "(each batch left out in turn, with the other runs solved by now):", "",
              "| kept aside first, stored since | error recorded while aside | worked out again without it | step beside it | the page would say, within |",
              "| --- | --- | --- | --- | --- |"]
    lines += [f"| {x['system']} | {since[x['system']] * 100:+.3f}% | {x['error_reported'] * 100:+.3f}% | {x['step_beside'] * 100:.3f}% | {x['said'] * 100:.3f}% |"
              for x in cl if x["stored_since"]]
    again = {x["system"] for x in cl}
    lines += ["", "Weather runs stored since that can't be worked out again (without them the page would not offer those years), with the error "
              "recorded while they were aside: " + "; ".join(f"{k} {e * 100:+.3f}%" for k, e in since.items() if k not in again) + "."]
    lines += ["", f"In all, {sm['aside_within_1pct']} of {sm['aside_count']} full runs kept aside to test the estimate were within 1% of it, "
              f"and the widest gap was {sm['aside_worst'] * 100:.1f}%."]
    text = "\n".join(lines) + "\n"
    print(text)
    if args.md:
        args.md.write_text(text)
    if args.json:
        args.json.write_text(json.dumps(out, indent=1) + "\n")
    return 0 if worst_self < 1e-6 else 1


def mix_gwh(rows: list[dict]) -> dict:
    """Electricity made in 2050 by group, as the home page's starting point groups it (compare_trial.GROUPS)."""
    import compare_trial
    import sem_results
    name = dict(sem_results.GEN_TECH, Hydro="Hydro")
    group = {n: g for g, names in compare_trial.GROUPS.items() for n in names}
    out = {g: 0.0 for g in compare_trial.GROUPS}
    for r in rows:
        if r["kind"] in ("generation", "hydro"):
            out[group[name[r["technology"]]]] += num(r["generation_gwh"])
    return {g: round(v, 1) for g, v in out.items()}


def weather_mixes(systems: dict) -> list:
    """The mix of every full run in another year's weather, in per cent, with the settings it was run at: the page shows
    a run's own mix at exactly those settings."""
    share = lambda m: {k: round(v / sum(m.values()) * 100, 1) for k, v in m.items() if v}  # noqa: E731
    out = [{"setting": {"weather": c["case"]}, "mix": share(c["mix_share_pct"])} for c in _weather_cards()]
    for sy in systems.values():
        if weather_grid(sy) and sy.get("quantities"):
            out.append({"setting": sy["setting"], "mix": share(mix_gwh(read_quantities(DIR / sy["quantities"])))})
    return out


def real_world_marks() -> list[dict]:
    """The real-world marks, each with the reality-check record it names: the record's own words, who published
    it, its date and the link the mark opens (or the mark's own link: the weather marks open our weather card)."""
    rc = {x["id"]: x for x in json.loads((ROOT / "data" / "assumptions" / "reality-check.json").read_text())["assumptions"]}
    marks = json.loads((DIR / "real-world.json").read_text())["marks"]
    out = []
    for m in marks:
        card = rc[m.get("source_card", m["card"])]
        rec = next((r for r in card["record"] if r["what"] == m["record"]), None)
        if rec is None or rec["kind"] == "none":
            raise SystemExit(f"real-world mark {m['label']!r} on {m['slider']}: no such record on {card['id']}")
        if rc[m["card"]].get("verdict") == "no_record" and not m.get("pin"):
            raise SystemExit(f"real-world mark {m['label']!r} on {m['slider']}: {m['card']} has no record to place a figure by")
        out.append(dict(m, src=rec["source"], date=rec.get("date"), link=m.get("link", rec["link"])))
    return out


def slider_ranges() -> dict:
    """Each range slider's min, max and step, as the page's HTML sets them."""
    import re
    html = (ROOT / "site" / "sliders.html").read_text()
    return {m.group(1): (float(m.group(2)), float(m.group(3)), float(m.group(4)))
            for m in re.finditer(r'<input type="range" id="([\w-]+)" min="([-\d.]+)" max="([-\d.]+)" step="([\d.]+)"', html)}


def reachable(v: float, lo: float, hi: float, step: float) -> bool:
    k = (v - lo) / step
    return lo - 1e-9 <= v <= hi + 1e-9 and abs(k - round(k)) < 1e-6


def nuclear_cost_range(systems: dict, ready: dict) -> list:
    """The nuclear cost slider's ends in $/kW: the dearest and cheapest stored grids, never past them, and below
    the tested 6,700 or above the tested 24,000 only once held-back runs there pass: never extrapolate past a stored end."""
    vals = [sy["setting"].get("nuclear_cost") or NUC_CSIRO for sy in systems.values()
            if sy["role"] == "stored" and sy.get("setting") and sy["setting"].get("nuclear")]
    vals = [v for v in vals if (v >= NUCLEAR_TESTED_LOW or ready.get("nuclear_cost_low"))
            and (v <= NUCLEAR_TESTED_HIGH or ready.get("nuclear_cost_high"))]
    return [min(vals) / 1000, max(vals) / 1000]


NUC_CSIRO = 9606000.0


def shown_marks(marks: list, ranges: dict, life_steps: list, stored: set | frozenset = frozenset()) -> list:
    """The real-world marks the page can show: a mark that names a figure sits only where the slider can
    reach that exact position. A carbon mark waits for a stored run at its price (its "needs") and the page adds
    that price as a stop; a pinned mark names no position; a nuclear mark names one of the buttons."""
    out = []
    for m in marks:
        if not set(m.get("needs", [])) <= set(stored):
            continue
        if m.get("pin"):
            out.append(m)
        elif m["slider"] == "sl-life":
            if m.get("step") in life_steps:
                out.append(dict(m, at=life_steps.index(m["step"])))
        elif m["slider"] == "sl-nuc":
            if m.get("step") in ("none", "low", "csiro", "high"):
                out.append(m)
        elif m["slider"] == "sl-emis":
            if m.get("at") == 0 or (m.get("carbon") is not None and 0 < m["carbon"] <= 517 and float(m["carbon"]).is_integer()):
                out.append(m)  # position 0 is CSIRO's fixed share; a carbon mark becomes a stop of its own
        else:
            lo, hi, step = ranges[m["slider"]]
            vals = [m[k] for k in ("at", "from", "to") if k in m]
            if vals and all(reachable(v, lo, hi, step) for v in vals):
                out.append(m)
    return out


def cmd_page(args) -> int:
    """What the page needs: the book's lever pieces, each stored system's sums, and the accuracy."""
    book, data = load()
    keep_gen = ("life", "build", "conversion", "fuel_price", "capex")
    page = {
        "scalars": {k: book["scalars"][k] for k in ("DiscountRate", "TxEconomicLife_Yrs", "TxConstructPeriod_Yrs", "TxCapCostConversion")},
        "gen": {t: {k: v[k] for k in keep_gen} | {"fom": v["fom"]} for t, v in book["gen"].items()},
        "sto": {s: {k: v[k] for k in ("life", "build", "conversion", "capex")} for s, v in book["sto"].items()},
        "foak": {k: {"cap": f["cap"], "connect": f["connect"]} for k, f in book["foak"].items()}, "levers": book["levers"],
        "systems": {cid: {"set": sy["set"], "sums": sy["sums"], "setting": sy["setting"],
                          "mix": mix_gwh(read_quantities(DIR / sy["quantities"]))}
                    for cid, sy in data["systems"].items() if sy["role"] == "stored" and not weather_grid(sy)},
        "real_world": real_world_marks(),
        "weather": weather_changes(),
        "weather_total": weather_changes("total"),
        "weather_mixes": weather_mixes(data["systems"]),
        "weather_carbon": weather_carbon(book, data["systems"]),
        "weather_nuclear": weather_nuclear(book, data["systems"]),
        "weather_wind": weather_wind(book, data["systems"]),
        "weather_both": weather_both(book, data["systems"]),
        "weather_wind_carbon": weather_wind_carbon(book, data["systems"]),
        "weather_wind_nuclear": weather_wind_nuclear(book, data["systems"]),
        "weather_wind_both": weather_wind_both(book, data["systems"]),
        # The highest carbon price any other weather year was solved at, kept aside or stored: the page stops there.
        # With a wind build limit as well: weather_wind_tops.
        "weather_carbon_top": max((v["setting"]["carbon"] for v in data["systems"].values() if v.get("setting") and weather_grid(v)
                                   and v["setting"].get("carbon") is not None and v["setting"].get("wind_cap") is None), default=None),
        "weather_wind_tops": weather_wind_tops(data["systems"]),
        "solved_prices": solved_prices(data["systems"]),
        "weather_demand": weather_demand(),
        # With another weather year and another slider moved, the page stops here until runs like batch P42's pass.
        "weather_moved_top": WEATHER_MOVED_TOP,
        "base_objective": data["systems"]["base"]["objective"],
        "base_reported": data["systems"]["base"]["reported"],
    }
    acc = DIR / "accuracy-1.json"
    if acc.exists():
        a = json.loads(acc.read_text())
        page["accuracy"] = a["summary"]
        # By combination of limits and by slider, so the ask box can state the figure for a visitor's own kind of setting.
        page["accuracy_sets"] = {k: {"count": v["count"], "worst": v["worst"]} for k, v in a.get("sets", {}).items()}
        page["accuracy_levers"] = {k: {"count": v["count"], "worst": v["worst"]} for k, v in a.get("levers", {}).items()}
        page["sets_ready"] = {k: v["ready"] for k, v in a.get("sets", {}).items()}
        page["ready"] = {lev: bool(page["accuracy"].get("page_ok")) and v["count"] > 0 and v["worst"] < 0.01
                         for lev, v in a.get("levers", {}).items()}
        # The newest sliders show where their own held-back runs pass (S0, CSIRO's fixed share, at least),
        # and say "still being checked" in the combinations where they don't.
        page["new_sets_ready"] = {lev: {k: v["ready"] for k, v in sets.items()} for lev, sets in a.get("new_levers", {}).items()}
        page["accuracy_new"] = a.get("new_levers", {})
        if a.get("weather_moved", {}).get("ready"):
            page["weather_moved_top"] = None
        for lev, sets in page["new_sets_ready"].items():
            page["ready"][lev] = bool(page["accuracy"].get("page_ok")) and bool(sets.get("S0"))
    ready = page.get("ready", {})
    page["nuclear_cost_range"] = nuclear_cost_range(data["systems"], ready)
    page["life_steps"] = [x for x in LIFE_STEPS if x != "by_record" or ready.get("life_by_record")]
    ranges = slider_ranges()
    ranges["sl-nuccost"] = (page["nuclear_cost_range"][0], page["nuclear_cost_range"][1], ranges["sl-nuccost"][2])
    stored = {cid for cid, sy in data["systems"].items() if sy["role"] == "stored"}
    page["real_world"] = shown_marks(page["real_world"], ranges, page["life_steps"], stored)
    # CSIRO's own answer in $/MWh, as the site shows it (site/data/site.json), so the 2050 model module
    # (site/assets/explorer-model.js) needs only this file.
    page["base_average_cost"] = json.loads((ROOT / "site" / "data" / "site.json").read_text())["base"]["average_cost"]
    args.out.write_text(json.dumps(page, separators=(",", ":")) + "\n")
    print(f"wrote {args.out} ({args.out.stat().st_size:,} bytes, {len(page['systems'])} systems)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--plan", type=Path, default=PLAN)
    c.add_argument("--records", nargs="+", required=True, help="pyomo-records folders, newest first")
    c.add_argument("--add", action="store_true", help="keep the systems already in systems.json and add the plan's new ones")
    k = sub.add_parser("check")
    k.add_argument("--md", type=Path)
    k.add_argument("--json", type=Path)
    sub.add_parser("resum")
    p = sub.add_parser("page")
    p.add_argument("--out", type=Path, default=ROOT / "site" / "data" / "sliders.json")
    args = ap.parse_args()
    return {"collect": cmd_collect, "check": cmd_check, "page": cmd_page, "resum": cmd_resum}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
