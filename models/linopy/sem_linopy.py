"""SEM 2050 model for GenCost 2026-27, in linopy.

The same linear program as models/pyomo/SEModel2050GenCost_pyomo.py, which follows CSIRO's
2026-27 GAMS model (GenCost2026-27_Model/2050Model_GenCost20261208/SEModel2050GenCost.gms) as it
ran. Equation for equation, with the GAMS line quoted above each; the scenario's data comes from the
Pyomo port's scenario_param_data(), so both builds solve the same numbers. Built for the side-by-side
comparison of Pyomo and linopy (project plan, step 2): matching results, build time, peak memory,
solve time, update-and-re-solve time and how easy the code is to maintain.

Source: Graham, Paul; Foster, James; Mediwaththe, Chathurika; Green, David; & Brinsmead, Thomas
(2025): Simple Electricity Model. v5. CSIRO. Data Collection. https://doi.org/10.25919/kqv8-7m04.
Licensed under CC BY 4.0. Changed by the nem2050-explorer project; not endorsed by CSIRO.

The LP file uses linopy's own names, x<label> for columns and c<label> for rows: linopy's
explicit_coordinate_names option looks each name up in Python and took over 10 minutes on this
model. label_names() gives the GAMS name of each label instead, e.g. ElecEnergyProd(USCBlack,NQ,1)
and ConMaxElecTx(NQ,CQ,7), the form scripts/compare_lp.py and run_sem.py use for Pyomo's names.

Every row the GAMS model generates is generated here too, including rows whose only term is one
variable bounded by 0 (e.g. ElecEnergyProd <= 0 where a fuel has no capacity). linopy drops zero
coefficients and merges repeated terms when it writes the file, as GAMS does.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import linopy
import numpy as np
import pandas as pd
import xarray as xr

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pyomo"))
import SEModel2050GenCost_pyomo as sem  # noqa: E402  (sets, lists and scenario_param_data only)

# An absent term (a shifted state of charge past the last period, a masked TxCap) adds nothing
# to its row: linopy's "legacy" arithmetic, set explicitly so a change of default can't alter the LP.
linopy.options["semantics"] = "legacy"
try:
    from linopy.config import LinopySemanticsWarning
    warnings.filterwarnings("ignore", category=LinopySemanticsWarning)
except ImportError:
    pass

def _index(values, name):
    return pd.Index(values, name=name)


class Data:
    """One scenario's parameters as xarray arrays (0 where GAMS has no value, as Pyomo's default)."""

    def __init__(self, pd_: dict, h_list: list | None = None):
        self.pd_ = pd_
        self.G = _index(sem.GenTech_list, "GenTech")
        self.R = _index(sem.Region_list, "Region")
        self.Ra = _index(sem.Region_list, "Region_al")
        self.ST = _index(sem.ElecStoTech_list, "ElecStoTech")
        self.H = _index(h_list or sem.h_list, "h")  # 1 .. 8760/dt (change T3)
        self.R5 = _index(sem.Region5_list, "Region5")

    def par(self, name: str, *idx: pd.Index) -> xr.DataArray:
        arr = np.zeros(tuple(len(i) for i in idx))
        pos = [{k: j for j, k in enumerate(i)} for i in idx]
        for key, v in self.pd_.get(name, {}).items():
            key = key if isinstance(key, tuple) else (key,)
            try:
                arr[tuple(p[k] for p, k in zip(pos, key))] = v
            except KeyError:  # outside the model's sets (Pyomo would refuse it; none occur)
                raise SystemExit(f"{name}{key}: index outside the model's sets")
        return xr.DataArray(arr, coords=list(idx))


def build(scalar_values: dict, param_data: dict, scen: str, obj_scale: float = 1e3,
          split_fossil: bool = False, case: dict | None = None) -> tuple[linopy.Model, dict]:
    """The scenario's linopy model and its parameter data (for the report). case: a both-ways test
    case (models/pyomo/overrides.py, change T1), applied to the data as the Pyomo port applies it;
    scalar_values is then the scalar data after overrides.apply_scalars."""
    pd_ = sem.scenario_param_data(param_data, scen, sem.WEATHER_YEAR, case=case, sv=scalar_values)
    k_years = sem.multiyear.count(scalar_values)  # change T4: weather years in this run (1 unless a case asks)
    n_per = len(sem.periods(scalar_values["dt"]))
    all_h, year_starts, year_ends = sem.multiyear.blocks(n_per, k_years)
    d = Data(pd_, all_h)
    G, R, Ra, ST, H, R5 = d.G, d.R, d.Ra, d.ST, d.H, d.R5
    LAST_H = int(H[-1])  # 4380 at SEM's 2-hour steps
    F = sem.FuelGenTech_list
    V = sem.VREGenTech_list
    sv = scalar_values
    dt = float(sv["dt"])
    home_loss = float(sv["HomeElecTxLossFactor"])
    import_loss = float(sv["ImportElecTxLossFactor"])
    tx_conv = float(sv["TxCapCostConversion"])
    gj = float(sv["GJperMWh"])

    exist_gen = d.par("ElecConvCapExisting", G, R)
    exist_sto = d.par("ElecStoCapExisting", ST, R)
    duration = d.par("Duration_Hrs", ST)
    # AllowFuelMap(FuelGenTech,Region)=yes$FuelAllowed_int; StoAllowedSet=yes$RegStoCostFactor;
    # TxAllowedSet=yes$TxCapCost (GAMS loop and lines 412-417)
    allow_fuel = (d.par("FuelAllowed_int", G, R) != 0).astype(float)
    allow_sto = (d.par("RegStoCostFactor", R, ST) != 0).astype(float).transpose("ElecStoTech", "Region")
    allow_tx = (d.par("TxCapCost", R, Ra) != 0).astype(float)
    off_diag = xr.DataArray(~np.eye(len(R), dtype=bool), coords=[R, Ra])

    m = linopy.Model()
    # Positive variables (GAMS lines 270-282). TxCap(Region,Region) appears in no equation and has no
    # cost, so GAMS leaves it out of the LP; so does this model (mask).
    ecc = m.add_variables(lower=0, coords=[G, R], name="ElecConvCap")
    esc = m.add_variables(lower=0, coords=[ST, R], name="ElecStoCap")
    txc = m.add_variables(lower=0, coords=[R, Ra], name="TxCap", mask=off_diag)
    eep = m.add_variables(lower=0, coords=[G, R, H], name="ElecEnergyProd")
    exp_ = m.add_variables(lower=0, coords=[R, Ra, H], name="ElecRegionExport")
    soc = m.add_variables(lower=0, coords=[ST, R, H], name="ElecStateofCharge")
    dis = m.add_variables(lower=0, coords=[ST, R, H], name="ElecDischar")
    cha = m.add_variables(lower=0, coords=[ST, R, H], name="ElecChar")
    hsoc = m.add_variables(lower=0, coords=[R, H], name="HydroStateofCharge")
    hdis = m.add_variables(lower=0, coords=[R, H], name="HydroDischar")

    # ---- Objective (GAMS TotalCost, lines 300-315), divided by ObjScale as patch P6 (nem2050 S1)
    cap_conv = d.par("ElecConvCapCostConversion", G)
    is_fuel = xr.DataArray(np.isin(G, F).astype(float), coords=[G])
    is_vre = xr.DataArray(np.isin(G, V).astype(float), coords=[G])
    is_ccs = xr.DataArray(np.isin(G, sem.CCSGenTech_list).astype(float), coords=[G])
    c_ecc = ((d.par("ElecConvCapCost", G) * d.par("RegGenCostFactor", R, G).transpose("GenTech", "Region")
              + d.par("ElecConnectCost", G, R) + d.par("IBRRemediationCost", G)) * cap_conv
             + is_fuel * d.par("FuelConnectCost", G) * cap_conv
             + d.par("ElecConvFixedOM", G)
             + is_vre * d.par("REZTxCost", R) * tx_conv)
    c_esc = ((d.par("ElecStoCapCost", ST) * d.par("RegStoCostFactor", R, ST).transpose("ElecStoTech", "Region")
              + d.par("ElecStoConnectCost", ST, R) / duration) * d.par("ElecStoCapCostConversion", ST)
             + d.par("ElecStoFixedOM", ST) / duration)
    eff = d.par("FuelEfficiency", G)
    fuel_c = xr.where(eff != 0, dt * d.par("FuelPrice", G) / eff.where(eff != 0, 1.0) * gj, 0.0) * is_fuel
    c_eep = fuel_c + d.par("ElecConvVariableOM", G) * dt + is_ccs * d.par("CarbStoCost", G) * dt
    if k_years > 1:  # change T4: operating costs as the mean over the years
        c_eep = c_eep - (1.0 - 1.0 / k_years) * c_eep
    c_tx = d.par("TxCapCost", R, Ra) * tx_conv
    foak = d.par("FOAKProjCap", G, R)
    const = float((foak * d.par("FOAKProjCapCost", G, R) * cap_conv).sum() + (foak * d.par("ElecConvFixedOM", G)).sum())
    obj = (c_ecc * ecc).sum() + (c_esc * esc).sum() + (c_eep * eep).sum() + (c_tx * txc).sum()
    if const != 0.0:
        # The FOAK terms are a constant. linopy takes no constant in an objective, so it goes on a column
        # fixed at 1, as Pyomo's LP writer does with ONE_VAR_CONSTANT (only when the constant is not 0).
        one = m.add_variables(lower=1, upper=1, name="ONE_VAR_CONSTANT")
        obj = obj + const * one
    m.add_objective(obj * (1.0 / obj_scale))

    # ---- Constraints (GAMS lines 319-368)
    # ConElecDemandSupplyBalance(Region,h).. Sum(Region_al,ElecRegionExport(Region,Region_al,h)) + ElecDemand(Region,h)/(1-HomeElecTxLossFactor)
    #   =l= sum(Region_al2,ElecRegionExport(Region_al2,Region,h)) * (1-ImportElecTxLossFactor) + sum(GenTech,ElecEnergyProd(GenTech,Region,h))
    #   + HydroDischar(Region,h) + sum(ElecStoTech,ElecDischar(ElecStoTech,Region,h)) - sum(ElecStoTech, ElecChar(ElecStoTech,Region,h));
    demand = d.par("ElecDemand", R, H)
    imports = exp_.sum("Region").rename({"Region_al": "Region"})
    m.add_constraints(exp_.sum("Region_al") - imports * (1 - import_loss) - eep.sum("GenTech") - hdis
                      - dis.sum("ElecStoTech") + cha.sum("ElecStoTech") <= -demand / (1 - home_loss),
                      name="ConElecDemandSupplyBalance")
    # ConVREGenDefinition(VREGenTech,Region,h).. ElecEnergyProd =e= VREprofile * (ElecConvCap + ElecConvCapExisting);
    prof = d.par("VREprofile", G, R, H).sel(GenTech=V)
    m.add_constraints(eep.sel(GenTech=V) - prof * ecc.sel(GenTech=V) == prof * exist_gen.sel(GenTech=V),
                      name="ConVREGenDefinition")
    # ConMaxFuelElecProd(FuelGenTech,Region,h).. ElecEnergyProd =l= ElecConvCap$AllowFuelMap + ElecConvCapExisting;
    m.add_constraints(eep.sel(GenTech=F) - allow_fuel.sel(GenTech=F) * ecc.sel(GenTech=F) <= exist_gen.sel(GenTech=F),
                      name="ConMaxFuelElecProd")
    # ConMinFuelElecProd(FuelGenTech,Region,h).. (ElecConvCap + ElecConvCapExisting) * MinStableGen =l= ElecEnergyProd;
    msg = d.par("MinStableGen", G).sel(GenTech=F)
    m.add_constraints(msg * ecc.sel(GenTech=F) - eep.sel(GenTech=F) <= -msg * exist_gen.sel(GenTech=F),
                      name="ConMinFuelElecProd")
    # ConMaxAnnFuelElecProd(FuelGenTech,Region).. Sum(h,ElecEnergyProd * dt) =l= MaxAvailability * (ElecConvCap + ElecConvCapExisting) * 8760;
    avail = d.par("MaxAvailability", G).sel(GenTech=F)
    if k_years == 1:
        m.add_constraints((eep.sel(GenTech=F) * dt).sum("h") - avail * 8760 * ecc.sel(GenTech=F)
                          <= avail * 8760 * exist_gen.sel(GenTech=F), name="ConMaxAnnFuelElecProd")
    else:  # change T4: the annual cap in each year, indexed by the year's first period
        year_of = xr.DataArray([year_starts[(int(h) - 1) // n_per] for h in H], coords=[H], name="h")
        per_year = (eep.sel(GenTech=F) * dt).groupby(year_of).sum()
        m.add_constraints(per_year - avail * 8760 * ecc.sel(GenTech=F) <= avail * 8760 * exist_gen.sel(GenTech=F),
                          name="ConMaxAnnFuelElecProdYear")
    # ConElecStateOfChargeBalance(ElecStoTech,Region,h)$(ord(h) < card(h)).. ElecStateofCharge(h+1) =e= ElecStateofCharge(h)
    #   + ElecStoEfficiency**(1/2) * ElecChar * dt - ElecStoEfficiency**(-1/2) * ElecDischar * dt;
    sto_eff = d.par("ElecStoEfficiency", ST)
    not_last = xr.DataArray(~np.isin(np.asarray(H), year_ends), coords=[H])  # each year's last period (T4)
    m.add_constraints(soc.shift(h=-1) - soc - (sto_eff ** 0.5 * dt) * cha + (sto_eff ** -0.5 * dt) * dis == 0,
                      name="ConElecStateOfChargeBalance", mask=not_last)
    # ConStoNetSOC(ElecStoTech,Region).. ElecStateofCharge('4380') =g= ElecStateofCharge('1');
    is_start = xr.DataArray(np.isin(np.asarray(H), year_starts), coords=[H])
    if k_years == 1:
        m.add_constraints(soc.sel(h=LAST_H, drop=True) - soc.sel(h=1, drop=True) >= 0, name="ConStoNetSOC")
    else:  # change T4: each year ends with at least the storage it started with
        m.add_constraints(soc.shift(h=-(n_per - 1)) - soc >= 0, name="ConStoNetSOCYear", mask=is_start)
    # ConMaxElecStateOfCharge.. ElecStateofCharge =l= ElecStoCap$StoAllowedSet + ElecStoCapExisting;
    m.add_constraints(soc - allow_sto * esc <= exist_sto, name="ConMaxElecStateOfCharge")
    # ConMaxElecDischarSoC.. ElecDischar =l= ElecStateofCharge / dt;
    m.add_constraints(dis - soc / dt <= 0, name="ConMaxElecDischarSoC")
    # ConMaxElecDischarPower.. ElecDischar =l= ElecStoCap$StoAllowedSet / Duration_Hrs + ElecStoCapExisting / Duration_Hrs;
    m.add_constraints(dis - allow_sto * esc / duration <= exist_sto / duration, name="ConMaxElecDischarPower")
    # ConMaxElecCharPower.. ElecChar =l= ElecStoCap$StoAllowedSet / Duration_Hrs + ElecStoCapExisting / Duration_Hrs;
    m.add_constraints(cha - allow_sto * esc / duration <= exist_sto / duration, name="ConMaxElecCharPower")
    # ConMaxPHES159.. ElecStoCap('HydPump159','SNSW') =e= 0;
    m.add_constraints(esc.sel(ElecStoTech="HydPump159", Region="SNSW") == 0, name="ConMaxPHES159")
    # ConHydroInitSoC(Region).. HydroStateofCharge(Region,'1') =e= HydroChar(Region,'1') * dt;
    hchar = d.par("HydroChar", R, H)
    if k_years == 1:
        m.add_constraints(hsoc.sel(h=1, drop=True) == hchar.sel(h=1, drop=True) * dt, name="ConHydroInitSoC")
    else:  # change T4: each year's hydro starts as 2011's does
        m.add_constraints(hsoc == hchar * dt, name="ConHydroInitSoCYear", mask=is_start)
    # ConHydroStateOfChargeBalance(Region,h).. HydroStateofCharge(h+1) =l= HydroStateofCharge(h) + HydroChar * dt - HydroDischar * dt;
    # (in the last period, h+1 does not exist and drops out, as in GAMS; nem2050 change M5)
    hsoc_next = hsoc.shift(h=-1)
    if k_years > 1:  # change T4: no carry from one year's last period into the next year
        hsoc_next = hsoc_next * xr.DataArray((~np.isin(np.asarray(H), year_ends)).astype(float), coords=[H])
    m.add_constraints(hsoc_next - hsoc + dt * hdis <= hchar * dt, name="ConHydroStateOfChargeBalance")
    # ConMaxHydroDischarSoC.. HydroDischar =l= HydroStateofCharge / dt;
    m.add_constraints(hdis - hsoc / dt <= 0, name="ConMaxHydroDischarSoC")
    # ConMaxHydroDischarPower.. HydroDischar =l= HydroCap;
    m.add_constraints(hdis <= d.par("HydroCap", R), name="ConMaxHydroDischarPower")
    # ConMaxElecTx(Region,Region_al,h).. ElecRegionExport =l= TxCap$TxAllowedSet + TxCapExisting;
    m.add_constraints(exp_ - allow_tx * txc <= d.par("TxCapExisting", R, Ra), name="ConMaxElecTx")
    # ConTxSymmetry(Region,Region_al).. TxCap(Region,Region_al) =e= TxCap(Region_al,Region);  (empty when equal; nem2050 M6)
    tx_t = txc.rename({"Region": "_r"}).rename({"Region_al": "Region"}).rename({"_r": "Region_al"})
    m.add_constraints(txc - tx_t == 0, name="ConTxSymmetry", mask=off_diag)
    # ConMaxRen(VREGenTech,Region).. ElecConvCap =l= RenCapMax;
    m.add_constraints(ecc.sel(GenTech=V) <= d.par("RenCapMax", G, R).sel(GenTech=V), name="ConMaxRen")
    # ConReserveMargin(Region5).. OperatingReserve(Region5) =l= sum(Region$RMap(Region,Region5), Sum(FuelGenTech,ElecConvCap+ElecConvCapExisting)
    #   + sum(VREGenTech,PeakContribution * (ElecConvCap+ElecConvCapExisting)) + HydroCap
    #   + sum(ElecStoTech,(ElecStoCap$StoAllowedSet+ElecStoCapExisting)/Duration_Hrs) - PeakDemand );
    pc = d.par("PeakContribution", G, R).sel(GenTech=V)
    per_region = (ecc.sel(GenTech=F).sum("GenTech") + (pc * ecc.sel(GenTech=V)).sum("GenTech")
                  + (allow_sto * esc / duration).sum("ElecStoTech"))
    per_region_const = (exist_gen.sel(GenTech=F).sum("GenTech") + (pc * exist_gen.sel(GenTech=V)).sum("GenTech")
                        + d.par("HydroCap", R) + (exist_sto / duration).sum("ElecStoTech") - d.par("PeakDemand", R))
    rmap = dict(sem.generate_sets.generate_RMap())
    group = xr.DataArray([rmap[r] for r in R], coords=[R], name="Region5")
    lhs = per_region.groupby(group).sum().reindex(Region5=list(R5))
    rhs = d.par("OperatingReserve", R5) - per_region_const.groupby(group).sum().reindex(Region5=list(R5))
    m.add_constraints(lhs >= rhs, name="ConReserveMargin")
    # ConMaxFossil.. Sum((FossilGenTech,Region,h),ElecEnergyProd) =l= FossilEnergyShare1 * ( sum((Region,h),ElecDemand/(1-HomeElecTxLossFactor))
    #   + Sum((Region,Region_al,h),ElecRegionExport) - (sum((Region_al2,Region,h),ElecRegionExport) * (1-HomeElecTxLossFactor)) );
    # ConMinFossil.. the same sum =g= FossilEnergyShare2 * ( the same base );  (nem2050 change M3)
    share = sem.fossil_share_target(scen, case)  # the scenario's, or a case's numeric fossil_share (C19)
    share1 = share + sem.FOSSIL_SHARE_BAND
    share2 = share - sem.FOSSIL_SHARE_BAND
    fossil = eep.sel(GenTech=sem.FossilGenTech_list).sum()
    base_vars = exp_.sum() - exp_.sum() * (1 - home_loss)
    base_const = float((demand / (1 - home_loss)).sum())
    if split_fossil:
        # Patch P9's form: the same band through two defined totals.
        fg = m.add_variables(lower=0, name="FossilGenP9")
        tg = m.add_variables(lower=0, name="TotalGenP9")
        m.add_constraints(fg - fossil == 0, name="ConFossilGenP9")
        m.add_constraints(tg - base_vars == base_const, name="ConTotalGenP9")
        m.add_constraints(fg - share1 * tg <= 0, name="ConMaxFossilP9")
        m.add_constraints(fg - share2 * tg >= 0, name="ConMinFossilP9")
    else:
        m.add_constraints(fossil - share1 * base_vars <= share1 * base_const, name="ConMaxFossil")
        m.add_constraints(fossil - share2 * base_vars >= share2 * base_const, name="ConMinFossil")
    if case and case.get("model"):  # nem2050 change T2: model changes a test case asks for; none otherwise
        case["model_log"] = apply_model_options(m, d, sv, case["model"], obj_scale)
    if k_years > 1:
        case["years_log"] = [{"weather_years": k_years, "periods_per_year": n_per, "year_starts": year_starts,
                              "year_ends": year_ends}]
    return m, pd_



# ---- Model changes for the both-ways tests (nem2050 change T2), off unless a test case asks ----

def apply_model_options(m: linopy.Model, d: "Data", sv: dict, options: dict, obj_scale: float) -> list:
    """The linopy form of models/pyomo/extensions.py: the same rows, columns and objective terms,
    named as the Pyomo port names them, so scripts/compare_lp.py can compare the two LPs."""
    import extensions  # the Pyomo port's option list and gas technologies
    unknown = set(options) - set(extensions.OPTIONS)
    if unknown:
        raise ValueError(f"unknown model options {sorted(unknown)}; expected some of {extensions.OPTIONS}")
    G, R, H, R5 = d.G, d.R, d.H, d.R5
    if sem.multiyear.count(sv) > 1:
        bad = [o for o in sem.multiyear.NOT_WITH if o in options]
        if bad:
            raise ValueError(f"weather_years cannot yet be combined with {bad}: they add annual costs or caps")
    eep = m.variables["ElecEnergyProd"]
    dt = float(sv["dt"])
    gj = float(sv["GJperMWh"])
    home_loss = float(sv["HomeElecTxLossFactor"])
    demand = d.par("ElecDemand", R, H)
    log = []
    extra = None

    def emissions_coef():
        # dt * (1 - CaptureRate) * FuelEmissionFactor * GJperMWh / FuelEfficiency, over EmissGenTech
        eff = d.par("FuelEfficiency", G)
        ef = d.par("FuelEmissionFactor", G, R)
        is_emit = xr.DataArray(np.isin(G, sem.EmissGenTech_list).astype(float), coords=[G])
        coef = xr.where(eff != 0, dt * (1 - d.par("CaptureRate", G)) * ef * gj / eff.where(eff != 0, 1.0), 0.0)
        return coef * is_emit

    if options.get("fossil_share") == "off":
        names = [n for n in ("ConMaxFossil", "ConMinFossil", "ConMaxFossilP9", "ConMinFossilP9") if n in m.constraints]
        for n in names:
            m.remove_constraints(n)
        log.append({"fossil_share": "off", "deactivated": names})
    elif "fossil_share" in options:
        # A number sets the band's centre; the build has already used it (fossil_share_target).
        v = options["fossil_share"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0.0 <= float(v) <= 1.0:
            raise ValueError("fossil_share takes \"off\" or a share from 0 to 1")
        log.append({"fossil_share": float(v)})

    if "carbon_price" in options:
        p = float(options["carbon_price"])
        extra = (p * emissions_coef() * eep).sum()
        log.append({"carbon_price": p})

    if options.get("intensity_limit"):
        ei = float(sv["EmissionIntensity"])
        m.add_constraints((emissions_coef() * eep).sum() <= ei * float((demand * dt / (1 - home_loss)).sum()),
                          name="ConMaxEmisIntensity")
        log.append({"intensity_limit": ei})

    if "gas_generation_cap_mwh" in options:
        cap = float(options["gas_generation_cap_mwh"])
        techs = [f for f in extensions.GAS_GEN_TECH if f in sem.FuelGenTech_list]
        m.add_constraints((eep.sel(GenTech=techs) * dt).sum() <= cap, name="ConMaxGasGeneration")
        log.append({"gas_generation_cap_mwh": cap, "technologies": techs})

    if "unserved_energy" in options:
        u = options["unserved_energy"]
        cost, share = float(u["cost"]), float(u["cap_share"])
        use = m.add_variables(lower=0, coords=[R, H], name="UnservedEnergy")
        old = m.constraints["ConElecDemandSupplyBalance"]
        lhs, rhs = old.lhs, old.rhs
        m.remove_constraints("ConElecDemandSupplyBalance")
        m.add_constraints(lhs - use <= rhs, name="ConElecDemandSupplyBalanceUSE")
        rmap = dict(sem.generate_sets.generate_RMap())
        group = xr.DataArray([rmap[r] for r in R], coords=[R], name="Region5")
        lhs5 = (use * dt).sum("h").groupby(group).sum().reindex(Region5=list(R5))
        rhs5 = (share * (demand * dt).sum("h")).groupby(group).sum().reindex(Region5=list(R5))
        m.add_constraints(lhs5 <= rhs5, name="ConMaxUnservedEnergy")
        term = (cost * dt * use).sum()
        extra = term if extra is None else extra + term
        log.append({"unserved_energy": {"cost": cost, "cap_share": share}})

    if "max_new_capacity_mw" in options:
        b = options["max_new_capacity_mw"]
        techs = list(b["techs"])
        unknown_t = [t for t in techs if t not in sem.GenTech_list]
        if unknown_t:
            raise ValueError(f"max_new_capacity_mw: unknown technologies {unknown_t}")
        m.add_constraints(m.variables["ElecConvCap"].sel(GenTech=techs).sum() <= float(b["mw"]), name="ConMaxNewBuild")
        log.append({"max_new_capacity_mw": float(b["mw"]), "technologies": techs})

    if "min_inertia" in options:
        req, hc, price = extensions.inertia_spec(options["min_inertia"], list(R5), sem.FuelGenTech_list)
        msg = {t: float(d.pd_.get("MinStableGen", {}).get(t, 0.0)) for t in sem.FuelGenTech_list}
        always = [t for t in sem.FuelGenTech_list if t in hc and msg[t] > 0]
        flex = [t for t in sem.FuelGenTech_list if t in hc and t not in always]
        phes = [s for s in sem.ElecStoTech_list if s not in sem.BattElecStoTech_list]
        ecc, dis, cha, hdis = (m.variables[n] for n in ("ElecConvCap", "ElecDischar", "ElecChar", "HydroDischar"))
        h_of = lambda ts: xr.DataArray([hc[t] for t in ts], coords=[ts], dims="GenTech")  # noqa: E731
        per_r = hc.get("hydro", 0.0) * hdis
        if phes and hc.get("pumped_hydro"):
            per_r = per_r + hc["pumped_hydro"] * (dis.sel(ElecStoTech=phes) + cha.sel(ElecStoTech=phes)).sum("ElecStoTech")
        if flex:
            per_r = per_r + (h_of(flex) * eep.sel(GenTech=flex)).sum("GenTech")
        const_r = xr.zeros_like(d.par("HydroCap", R))
        if always:
            per_r = per_r + (h_of(always) * ecc.sel(GenTech=always)).sum("GenTech")
            const_r = (h_of(always) * d.par("ElecConvCapExisting", G, R).sel(GenTech=always)).sum("GenTech")
        rmap = dict(sem.generate_sets.generate_RMap())
        group = xr.DataArray([rmap[r] for r in R], coords=[R], name="Region5")
        lhs = per_r.groupby(group).sum().reindex(Region5=list(R5))
        need = xr.DataArray([req[s] for s in R5], coords=[R5])
        rhs = need - const_r.groupby(group).sum().reindex(Region5=list(R5))
        bought = m.add_variables(lower=0, coords=[R5], name="InertiaBought")
        buy_cost = m.add_variables(lower=0, coords=[R5], name="InertiaBuyCost")
        m.add_constraints(lhs + bought >= rhs, name="ConMinInertia")
        m.add_constraints(buy_cost - price * bought == 0, name="ConInertiaBuyCost")
        term = buy_cost.sum()
        extra = term if extra is None else extra + term
        log.append({"min_inertia": {"mws": req, "price": price, "by_capacity": always, "by_output": flex
                                    + [k for k in extensions.INERTIA_KEYS if hc.get(k)]}})

    if options.get("copperplate_within_states"):
        if "unserved_energy" in options:
            raise ValueError("copperplate_within_states and unserved_energy both replace the demand balance")
        Ra = d.Ra
        rmap = dict(sem.generate_sets.generate_RMap())
        pairs = extensions.intra_state_pairs(rmap.items())
        intra = xr.DataArray([[(r, ra) in pairs for ra in Ra] for r in R], coords=[R, Ra])
        exp_, txc = m.variables["ElecRegionExport"], m.variables["TxCap"]
        allow_tx = (d.par("TxCapCost", R, Ra) != 0).astype(float)
        m.remove_constraints("ConMaxElecTx")
        keep = (~intra).expand_dims(h=H).transpose("Region", "Region_al", "h")
        m.add_constraints(exp_ - allow_tx * txc <= d.par("TxCapExisting", R, Ra), name="ConMaxElecTx", mask=keep)
        old = m.constraints["ConElecDemandSupplyBalance"]
        lhs, rhs = old.lhs, old.rhs
        same = (exp_ * intra.astype(float)).sum("Region").rename({"Region_al": "Region"})
        m.remove_constraints("ConElecDemandSupplyBalance")
        m.add_constraints(lhs - float(sv["ImportElecTxLossFactor"]) * same <= rhs, name="ConElecDemandSupplyBalanceState")
        log.append({"copperplate_within_states": True, "links": len(pairs),
                    "ConMaxElecTx_rows_off": int(intra.sum()) * len(H)})

    for n in options.get("deactivate", []):
        m.remove_constraints(n)
    if options.get("deactivate"):
        log.append({"deactivated": list(options["deactivate"])})

    if extra is not None:
        m.add_objective(m.objective.expression + extra * (1.0 / obj_scale), overwrite=True)
    return log


def write_lp(m: linopy.Model, path: Path | str) -> Path:
    """The LP file, with linopy's x<label> and c<label> names (see label_names)."""
    return m.to_file(Path(path), progress=False)


def label_names(m: linopy.Model, kind: str = "var", families=None):
    """(LP name, GAMS name) for each column (kind "var") or row ("con") of the model, in label
    order within each family; families limits it to those names."""
    coll, prefix = (m.variables, "x") if kind == "var" else (m.constraints, "c")
    for fam in coll:
        if families is not None and fam not in families:
            continue
        lab = coll[fam].labels
        vals = np.asarray(lab.values)
        if vals.ndim == 0:
            if vals >= 0:
                yield f"{prefix}{int(vals)}", fam
            continue
        coords = [[str(c) for c in lab.coords[dim].values] for dim in lab.dims]
        for pos in zip(*np.nonzero(vals >= 0)):
            yield f"{prefix}{vals[pos]}", f"{fam}({','.join(coords[k][i] for k, i in enumerate(pos))})"


def write_names(m: linopy.Model, path: Path | str) -> int:
    """Every column's and row's LP name and GAMS name, tab separated (for scripts/compare_lp.py --names)."""
    n = 0
    with open(path, "w") as f:
        for kind in ("var", "con"):
            for lp_name, gams in label_names(m, kind):
                f.write(f"{lp_name}\t{gams}\n")
                n += 1
    return n
