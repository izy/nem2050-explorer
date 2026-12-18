"""Several weather years in one run (nem2050 change T4, test C08).

SEM solves one weather year: 4,380 two-hour periods of 2011's demand, wind, solar and hydro. A test
case with "weather_years": [y1, y2, ...] builds one 2050 system that must operate through each of
those years. Capacity is shared; operation is per year. The periods of the years are laid end to end
(period h of year b is h + (b-1) x n, with n periods a year), and each year is a separate year:

    storage and hydro are not carried from one year into the next: the state-of-charge balances
    skip each year's last period (as they skip 4380), ConStoNetSOCYear asks each year to end with
    at least the storage it started with (ConStoNetSOC per year), and ConHydroInitSoCYear starts
    each year's hydro as ConHydroInitSoC starts 2011's;
    ConMaxAnnFuelElecProdYear applies the annual fleet availability cap in each year;
    the operating costs (fuel, variable O&M, CO2 storage) are the mean over the years, so the
    objective stays an annual cost; capital and fixed costs are counted once;
    the fossil share target applies to the years' total generation; peak demand for the reserve
    margin is the highest of the years'.

The rows that change are new families (...Year) indexed by each year's first period, so a run with
one weather year builds exactly the LP it built before. Options that add an annual cost or cap
(carbon_price, gas_generation_cap_mwh, unserved_energy) are refused with weather_years for now.
"""
from __future__ import annotations

STACKED = ("ElecDemand", "VREprofile", "HydroChar")
NOT_WITH = ("carbon_price", "gas_generation_cap_mwh", "unserved_energy", "min_inertia")


def count(sv: dict) -> int:
    return int(sv.get("WeatherYearCount", 1))


def blocks(n: int, k: int) -> tuple[list[int], list[int], list[int]]:
    """(all periods, each year's first period, each year's last period) for k years of n periods."""
    return list(range(1, n * k + 1)), [b * n + 1 for b in range(k)], [(b + 1) * n for b in range(k)]


def check_case(case: dict) -> list[str]:
    years = [str(y) for y in case["weather_years"]]
    if len(years) < 2:
        raise ValueError("weather_years needs two or more years")
    if case.get("weather_year"):
        raise ValueError("a case sets weather_year or weather_years, not both")
    bad = [o for o in NOT_WITH if o in (case.get("model") or {})]
    if bad:
        raise ValueError(f"weather_years cannot yet be combined with {bad}: they add annual costs or caps")
    return years


def stack(parts: list[dict], n: int) -> dict:
    """One scenario's data for k years from k single-year data sets of n periods each."""
    out = dict(parts[0])
    for name in STACKED:
        merged = {}
        for b, pd_ in enumerate(parts):
            for key, v in pd_[name].items():
                merged[key[:-1] + (key[-1] + b * n,)] = v
        out[name] = merged
    out["PeakDemand"] = {r: max(p["PeakDemand"].get(r, 0.0) for p in parts) for r in parts[0]["PeakDemand"]}
    return out


def apply_pyomo(m, k: int) -> list:
    """The per-year rows on a built Pyomo instance (the linopy builder makes the same rows)."""
    from pyomo.environ import Constraint, Set, value
    from Objective_constraint_rules import get_val

    n = len(m.h) // k
    _, starts, ends = blocks(n, k)
    m.hYearStart = Set(initialize=starts)
    m.ConStoNetSOC.deactivate()
    m.ConStoNetSOCYear = Constraint(
        m.ElecStoTech, m.Region, m.hYearStart,
        rule=lambda mm, s, r, h0: mm.ElecStateofCharge[s, r, h0 + n - 1] >= mm.ElecStateofCharge[s, r, h0])
    m.ConHydroInitSoC.deactivate()
    m.ConHydroInitSoCYear = Constraint(
        m.Region, m.hYearStart, rule=lambda mm, r, h0: mm.HydroStateofCharge[r, h0] == mm.HydroChar[r, h0] * mm.dt)
    m.ConMaxAnnFuelElecProd.deactivate()
    m.ConMaxAnnFuelElecProdYear = Constraint(
        m.FuelGenTech, m.Region, m.hYearStart,
        rule=lambda mm, f, r, h0: sum(mm.ElecEnergyProd[f, r, h] * mm.dt for h in range(h0, h0 + n))
        <= get_val(mm.MaxAvailability, f) * (mm.ElecConvCap[f, r] + get_val(mm.ElecConvCapExisting, (f, r))) * 8760)
    # Operating costs as the mean over the years: take (1 - 1/k) of them back out of the objective.
    oper = (
        sum(m.ElecEnergyProd[f, r, h] * m.dt * (m.FuelPrice[f] / value(m.FuelEfficiency[f])) * m.GJperMWh
            for f in m.FuelGenTech for r in m.Region for h in m.h if value(m.FuelEfficiency[f]) != 0)
        + sum(m.ElecConvVariableOM[g] * m.ElecEnergyProd[g, r, h] * m.dt for g in m.GenTech for r in m.Region for h in m.h)
        + sum(m.CarbStoCost[c] * m.ElecEnergyProd[c, r, h] * m.dt for c in m.CCSGenTech for r in m.Region for h in m.h))
    m.Obj.set_value(m.Obj.expr - (1.0 - 1.0 / k) * oper / m.ObjScale)
    return [{"weather_years": k, "periods_per_year": n, "year_starts": starts, "year_ends": ends}]
