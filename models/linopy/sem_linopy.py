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

LAST_H = sem.h_list[-1]


def _index(values, name):
    return pd.Index(values, name=name)


class Data:
    """One scenario's parameters as xarray arrays (0 where GAMS has no value, as Pyomo's default)."""

    def __init__(self, pd_: dict):
        self.pd_ = pd_
        self.G = _index(sem.GenTech_list, "GenTech")
        self.R = _index(sem.Region_list, "Region")
        self.Ra = _index(sem.Region_list, "Region_al")
        self.ST = _index(sem.ElecStoTech_list, "ElecStoTech")
        self.H = _index(sem.h_list, "h")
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
    d = Data(pd_)
    G, R, Ra, ST, H, R5 = d.G, d.R, d.Ra, d.ST, d.H, d.R5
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
    m.add_constraints((eep.sel(GenTech=F) * dt).sum("h") - avail * 8760 * ecc.sel(GenTech=F)
                      <= avail * 8760 * exist_gen.sel(GenTech=F), name="ConMaxAnnFuelElecProd")
    # ConElecStateOfChargeBalance(ElecStoTech,Region,h)$(ord(h) < card(h)).. ElecStateofCharge(h+1) =e= ElecStateofCharge(h)
    #   + ElecStoEfficiency**(1/2) * ElecChar * dt - ElecStoEfficiency**(-1/2) * ElecDischar * dt;
    sto_eff = d.par("ElecStoEfficiency", ST)
    not_last = xr.DataArray(np.asarray(H) < LAST_H, coords=[H])
    m.add_constraints(soc.shift(h=-1) - soc - (sto_eff ** 0.5 * dt) * cha + (sto_eff ** -0.5 * dt) * dis == 0,
                      name="ConElecStateOfChargeBalance", mask=not_last)
    # ConStoNetSOC(ElecStoTech,Region).. ElecStateofCharge('4380') =g= ElecStateofCharge('1');
    m.add_constraints(soc.sel(h=LAST_H, drop=True) - soc.sel(h=1, drop=True) >= 0, name="ConStoNetSOC")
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
    m.add_constraints(hsoc.sel(h=1, drop=True) == hchar.sel(h=1, drop=True) * dt, name="ConHydroInitSoC")
    # ConHydroStateOfChargeBalance(Region,h).. HydroStateofCharge(h+1) =l= HydroStateofCharge(h) + HydroChar * dt - HydroDischar * dt;
    # (in the last period, h+1 does not exist and drops out, as in GAMS; nem2050 change M5)
    m.add_constraints(hsoc.shift(h=-1) - hsoc + dt * hdis <= hchar * dt, name="ConHydroStateOfChargeBalance")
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
    share1 = sem.FossilEnergyShare[scen] + sem.FOSSIL_SHARE_BAND
    share2 = sem.FossilEnergyShare[scen] - sem.FOSSIL_SHARE_BAND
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
    return m, pd_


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
