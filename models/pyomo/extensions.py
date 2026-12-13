"""Model changes for the both-ways tests, each off unless a test case asks for it (nem2050 change T2).

A case in data/assumptions/test-scenarios.json may carry "model": {option: value}. The options
are applied to the built instance in create_scenario_instance, after the case's data changes.
With no "model" entry nothing here runs, so reference runs build the same LP as before
(scripts/check_default_lp.py compares the LP files byte for byte).

Options:

    "fossil_share": "off"            ConMaxFossil and ConMinFossil (or the split_fossil rows) are
                                     deactivated: no fossil share target (C20)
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
           "copperplate_within_states", "max_new_capacity_mw")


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
        raise ValueError("fossil_share takes only \"off\"")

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
