"""Model changes for the both-ways tests, each off unless a test case asks for it (nem2050 change T2).

A case in data/assumptions/test-scenarios.json may carry "model": {option: value}. The options
are applied to the built instance in create_scenario_instance, after the case's data changes.
With no "model" entry nothing here runs, so reference runs build the same LP as before
(scripts/check_default_lp.py compares the LP files byte for byte).

Options:

    "fossil_share": "off"            ConMaxFossil and ConMinFossil (or the split_fossil rows) are
                                     deactivated: no fossil share target (C20)
    "fossil_share": 0.18             the fossil share band's centre (CSIRO's +/- 0.001 kept) in place of the
                                     scenario's: test C19's 2035 step (applied at build, fossil_share_target)
    "carbon_price": p                p $/tCO2e on every tonne the model emits, added to the objective.
                                     Emissions as in ConMaxEmisIntensity and the report: generation
                                     x dt x (1 - CaptureRate) x FuelEmissionFactor x GJperMWh /
                                     FuelEfficiency, over EmissGenTech (C20)
    "intensity_limit": true          ConMaxEmisIntensity back in, as in the 2025-26 model, with the
                                     scalar EmissionIntensity (C20)
    "gas_generation_cap_mwh": x      annual generation from CCGTgas, OCGTgas, CCGTgasCCS and RecipGas,
                                     summed over regions, at most x MWh (C13)
    "unserved_energy": {"cost": c, "cap_share": s}
                                     a variable UnservedEnergy(Region,h) in MW joins supply in the
                                     demand balance, costs c $/MWh, and in each of the five NEM
                                     regions its annual energy is at most s x that region's annual
                                     demand (C18)
    "deactivate": [name, ...]        named constraints off, such as ConMaxPHES159 (C17)
    "max_new_capacity_mw": {"techs": [...], "mw": x}
                                     new capacity of the listed technologies, summed over regions,
                                     at most x MW (ConMaxNewBuild): a cumulative build-rate cap on
                                     the 2050 snapshot (C19)
    "min_inertia": {"mws": {state: MWs}, "h": {tech: seconds, "hydro": s, "pumped_hydro": s},
                    "price": $ per MWs a year}
                                     in each NEM region (state) and each period, the inertia of the
                                     synchronous plant running there plus inertia bought for that
                                     state (InertiaBought, MWs, paid each year through InertiaBuyCost)
                                     is at least mws (ConMinInertia, C07). A fuel technology with a
                                     minimum stable output (coal, combined-cycle gas, nuclear, CCS)
                                     runs every period in CSIRO's model, so all its capacity counts;
                                     open-cycle gas, engines, hydro and pumped hydro count by what
                                     they produce (or pump) in the period. Batteries, wind and solar
                                     count nothing. The cost report adds InertiaBuyCost to IBRCost
    "copperplate_within_states": true
                                     links between two sub-regions of the same NEM region (state)
                                     have no flow limit (their ConMaxElecTx rows are off) and no
                                     import loss (the demand balance becomes
                                     ConElecDemandSupplyBalanceState): each state acts as one node
                                     while keeping its sub-regions' demand, resources and traces.
                                     Our approximation of a 5-region model (C10); not with
                                     unserved_energy, which also replaces the demand balance

The carbon cost and the unserved-energy cost are in the objective, so the solver sees them; the
cost report (report.py) counts neither, so reported system cost stays comparable with the base.
"""
from __future__ import annotations

GAS_GEN_TECH = ("CCGTgas", "OCGTgas", "CCGTgasCCS", "RecipGas")
OPTIONS = ("fossil_share", "carbon_price", "intensity_limit", "gas_generation_cap_mwh", "unserved_energy", "deactivate",
           "copperplate_within_states", "max_new_capacity_mw", "min_inertia")
INERTIA_KEYS = ("hydro", "pumped_hydro")


def inertia_spec(spec: dict, states: list, fuel_techs: list) -> tuple[dict, dict, float]:
    """min_inertia's parts, checked: the minimum per state, H per technology, the price."""
    req = {s: float(v) for s, v in spec["mws"].items()}
    if sorted(req) != sorted(states):
        raise ValueError(f"min_inertia: mws needs exactly the states {sorted(states)}, not {sorted(req)}")
    hc = {k: float(v) for k, v in spec["h"].items()}
    bad = [k for k in hc if k not in fuel_techs and k not in INERTIA_KEYS]
    if bad:
        raise ValueError(f"min_inertia: h has keys that are neither fuel technologies nor {INERTIA_KEYS}: {bad}")
    price = float(spec["price"])
    if price <= 0 or any(v < 0 for v in list(req.values()) + list(hc.values())):
        raise ValueError("min_inertia: price must be above 0, and minimums and H at least 0")
    return req, hc, price


def intra_state_pairs(rmap) -> set:
    """Ordered pairs of different sub-regions in the same NEM region, from RMap's (Region, Region5)."""
    rmap = list(rmap)
    return {(r, ra) for (r, s) in rmap for (ra, s2) in rmap if s == s2 and r != ra}


def _emissions(m):
    from pyomo.environ import value
    from Objective_constraint_rules import get_val
    return sum(
        m.ElecEnergyProd[f, r, h] * m.dt * (1 - get_val(m.CaptureRate, f)) * get_val(m.FuelEmissionFactor, (f, r))
        * m.GJperMWh / get_val(m.FuelEfficiency, f)
        for f in m.EmissGenTech for r in m.Region for h in m.h
        if value(get_val(m.FuelEfficiency, f)) != 0 and value(get_val(m.FuelEmissionFactor, (f, r))) != 0)


def apply(instance, options: dict) -> list:
    """Apply the options to a built instance. Returns a log of what changed."""
    from pyomo.environ import Constraint, NonNegativeReals, Param, Var, value
    from Objective_constraint_rules import ConElecDemandSupplyBalance_rule, ConMaxEmisIntensity_rule, get_val

    unknown = set(options) - set(OPTIONS)
    if unknown:
        raise ValueError(f"unknown model options {sorted(unknown)}; expected some of {OPTIONS}")
    m = instance
    log = []
    extra_cost = 0

    if options.get("fossil_share") == "off":
        names = [n for n in ("ConMaxFossil", "ConMinFossil", "ConMaxFossilP9", "ConMinFossilP9") if hasattr(m, n)]
        for n in names:
            getattr(m, n).deactivate()
        log.append({"fossil_share": "off", "deactivated": names})
    elif "fossil_share" in options:
        # A number sets the band's centre; the build has already used it (fossil_share_target).
        v = options["fossil_share"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0.0 <= float(v) <= 1.0:
            raise ValueError("fossil_share takes \"off\" or a share from 0 to 1")
        log.append({"fossil_share": float(v)})

    if "carbon_price" in options:
        m.CarbonPrice = Param(mutable=True, initialize=float(options["carbon_price"]))
        extra_cost += m.CarbonPrice * _emissions(m)
        log.append({"carbon_price": float(options["carbon_price"])})

    if options.get("intensity_limit"):
        m.ConMaxEmisIntensity = Constraint(rule=ConMaxEmisIntensity_rule)
        log.append({"intensity_limit": value(m.EmissionIntensity)})

    if "gas_generation_cap_mwh" in options:
        m.GasGenerationCap = Param(mutable=True, initialize=float(options["gas_generation_cap_mwh"]))
        techs = [f for f in GAS_GEN_TECH if f in m.FuelGenTech]
        m.ConMaxGasGeneration = Constraint(expr=sum(
            m.ElecEnergyProd[f, r, h] * m.dt for f in techs for r in m.Region for h in m.h) <= m.GasGenerationCap)
        log.append({"gas_generation_cap_mwh": float(options["gas_generation_cap_mwh"]), "technologies": techs})

    if "unserved_energy" in options:
        u = options["unserved_energy"]
        m.UnservedEnergyCost = Param(mutable=True, initialize=float(u["cost"]))
        m.UnservedEnergyCapShare = Param(mutable=True, initialize=float(u["cap_share"]))
        m.UnservedEnergy = Var(m.Region, m.h, domain=NonNegativeReals)
        m.ConElecDemandSupplyBalance.deactivate()

        def balance(mm, r, h):
            rel = ConElecDemandSupplyBalance_rule(mm, r, h)  # lhs <= rhs
            return rel.args[0] <= rel.args[1] + mm.UnservedEnergy[r, h]
        m.ConElecDemandSupplyBalanceUSE = Constraint(m.Region, m.h, rule=balance)

        def cap(mm, r5):
            regions = [r for (r, s) in mm.RMap if s == r5]
            return sum(mm.UnservedEnergy[r, h] * mm.dt for r in regions for h in mm.h) <= mm.UnservedEnergyCapShare * sum(
                get_val(mm.ElecDemand, (r, h)) * mm.dt for r in regions for h in mm.h)
        m.ConMaxUnservedEnergy = Constraint(m.Region5, rule=cap)
        extra_cost += m.UnservedEnergyCost * sum(m.UnservedEnergy[r, h] * m.dt for r in m.Region for h in m.h)
        log.append({"unserved_energy": {"cost": float(u["cost"]), "cap_share": float(u["cap_share"])}})

    if "max_new_capacity_mw" in options:
        b = options["max_new_capacity_mw"]
        techs = list(b["techs"])
        unknown_t = [t for t in techs if t not in m.GenTech]
        if unknown_t:
            raise ValueError(f"max_new_capacity_mw: unknown technologies {unknown_t}")
        m.MaxNewCapacity = Param(mutable=True, initialize=float(b["mw"]))
        m.ConMaxNewBuild = Constraint(expr=sum(m.ElecConvCap[t, r] for t in techs for r in m.Region) <= m.MaxNewCapacity)
        log.append({"max_new_capacity_mw": float(b["mw"]), "technologies": techs})

    if "min_inertia" in options:
        req, hc, price = inertia_spec(options["min_inertia"], list(m.Region5), list(m.FuelGenTech))
        m.InertiaPrice = Param(mutable=True, initialize=price)
        m.InertiaBought = Var(m.Region5, domain=NonNegativeReals)
        m.InertiaBuyCost = Var(m.Region5, domain=NonNegativeReals)
        always = [t for t in m.FuelGenTech if t in hc and value(get_val(m.MinStableGen, t)) > 0]
        flex = [t for t in m.FuelGenTech if t in hc and t not in always]
        phes = [s for s in m.ElecStoTech if s not in m.BattElecStoTech]
        in_state = {s: [r for (r, s2) in m.RMap if s2 == s] for s in m.Region5}

        def inertia(mm, s, h):
            rs = in_state[s]
            return (sum(hc[t] * (mm.ElecConvCap[t, r] + mm.ElecConvCapExisting[t, r]) for t in always for r in rs)
                    + sum(hc[t] * mm.ElecEnergyProd[t, r, h] for t in flex for r in rs)
                    + hc.get("hydro", 0.0) * sum(mm.HydroDischar[r, h] for r in rs)
                    + hc.get("pumped_hydro", 0.0) * sum(mm.ElecDischar[p, r, h] + mm.ElecChar[p, r, h] for p in phes for r in rs)
                    + mm.InertiaBought[s] >= req[s])
        m.ConMinInertia = Constraint(m.Region5, m.h, rule=inertia)
        m.ConInertiaBuyCost = Constraint(m.Region5, rule=lambda mm, s: mm.InertiaBuyCost[s] - mm.InertiaPrice * mm.InertiaBought[s] == 0)
        extra_cost += sum(m.InertiaBuyCost[s] for s in m.Region5)
        log.append({"min_inertia": {"mws": req, "price": price, "by_capacity": always, "by_output": flex
                                    + [k for k in INERTIA_KEYS if hc.get(k)]}})

    if options.get("copperplate_within_states"):
        if "unserved_energy" in options:
            raise ValueError("copperplate_within_states and unserved_energy both replace the demand balance")
        pairs = intra_state_pairs([(r, s5) for (r, s5) in m.RMap])
        off = 0
        for (r, ra) in pairs:
            for h in m.h:
                if (r, ra, h) in m.ConMaxElecTx:
                    m.ConMaxElecTx[r, ra, h].deactivate()
                    off += 1
        m.ConElecDemandSupplyBalance.deactivate()

        def balance_state(mm, r, h):
            rel = ConElecDemandSupplyBalance_rule(mm, r, h)  # lhs <= rhs
            same = sum(mm.ElecRegionExport[ra, r, h] for ra in mm.Region_al2 if (ra, r) in pairs)
            return rel.args[0] <= rel.args[1] + mm.ImportElecTxLossFactor * same
        m.ConElecDemandSupplyBalanceState = Constraint(m.Region, m.h, rule=balance_state)
        log.append({"copperplate_within_states": True, "links": len(pairs), "ConMaxElecTx_rows_off": off})

    for n in options.get("deactivate", []):
        getattr(m, n).deactivate()
    if options.get("deactivate"):
        log.append({"deactivated": list(options["deactivate"])})

    if extra_cost is not 0:
        m.Obj.set_value(m.Obj.expr + extra_cost / m.ObjScale)
    return log
