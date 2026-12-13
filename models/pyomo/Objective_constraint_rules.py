from pyomo.environ import value
from pyomo.environ import *



""" Define objective function """

# Define objective directly
def TotalCost_expr(m):
    return (
        # 1. Generation capex (GAMS: # sum((GenTech,Region),ElecConvCap(GenTech,Region) * (ElecConvCapCost(GenTech) * RegGenCostFactor(Region,GenTech) + ElecConnectCost(GenTech,Region) + IBRRemediationCost(GenTech)) * ElecConvCapCostConversion(GenTech) ))
        sum(
            m.ElecConvCap[g, r]* (m.ElecConvCapCost[g] * m.RegGenCostFactor[r, g] + m.ElecConnectCost[g, r] + m.IBRRemediationCost[g])  * m.ElecConvCapCostConversion[g] 
           
            for g in m.GenTech for r in m.Region
        )

        # 2. Storage capex (GAMS: # sum((ElecStoTech,Region),ElecStoCap(ElecStoTech,Region) * (ElecStoCapCost(ElecStoTech) * RegStoCostFactor(Region,ElecStoTech) + (ElecStoConnectCost(ElecStoTech,Region)/Duration_Hrs(ElecStoTech))) * ElecStoCapCostConversion(ElecStoTech) )
        + sum(
            m.ElecStoCap[sto, r]
            * (m.ElecStoCapCost[sto] * m.RegStoCostFactor[r, sto] + ( m.ElecStoConnectCost[sto, r] / m.Duration_Hrs[sto])) 
            * m.ElecStoCapCostConversion[sto]
            for sto in m.ElecStoTech for r in m.Region
        )

        # 3. Fuel cost ( GAMS: # sum((FuelGenTech,Region,h), ElecEnergyProd(FuelGenTech,Region,h) * dt * 52.14 * FuelPrice(FuelGenTech) /FuelEfficiency(FuelGenTech) * GJperMWh ))
        + sum(
            m.ElecEnergyProd[f, r, h]
            * m.dt 
            * (m.FuelPrice[f] / value(m.FuelEfficiency[f])) * m.GJperMWh 
            for f in m.FuelGenTech for r in m.Region for h in m.h
            if value(m.FuelEfficiency[f]) != 0
        )

        # 4. Fuel connection cost (GAMS: # Sum((FuelGenTech,Region), FuelConnectCost(FuelGenTech) * ElecConvCap(FuelGenTech,Region) * ElecConvCapCostConversion(FuelGenTech)))
        + sum(
            m.FuelConnectCost[f] * m.ElecConvCap[f, r] * m.ElecConvCapCostConversion[f] 
            for f in m.FuelGenTech for r in m.Region
        )

        # 5. Variable O&M (GAMS: sum((GenTech,Region,h),ElecConvVariableOM(GenTech) * ElecEnergyProd(GenTech,Region,h) * dt))
        + sum(
            m.ElecConvVariableOM[g] * m.ElecEnergyProd[g, r, h] * m.dt  
            for g in m.GenTech for r in m.Region for h in m.h
        )

        # 6. Fixed O&M (GAMS: sum((GenTech,Region),ElecConvFixedOM(GenTech) * ElecConvCap(GenTech,Region) ))
        + sum(
            m.ElecConvFixedOM[g] * m.ElecConvCap[g, r] 
            for g in m.GenTech for r in m.Region
        )

        # 7. CCS storage cost (GAMS: sum((CCSGenTech,Region,h),CarbStoCost(CCSGenTech) * ElecEnergyProd(CCSGenTech,Region,h) * dt))
        + sum(
            m.CarbStoCost[c] * m.ElecEnergyProd[c, r, h] * m.dt  
            for c in m.CCSGenTech for r in m.Region for h in m.h
        )

        # 8. REZ connection (GAMS: sum((VREGenTech,Region),REZTxCost(Region) * ElecConvCap(VREGenTech,Region) * TxCapCostConversion))
        + sum(
            m.REZTxCost[r] * m.ElecConvCap[v, r] * m.TxCapCostConversion 
            for v in m.VREGenTech for r in m.Region
        )

        # 9. Storage fixed O&M (GAMS: sum((ElecStoTech,Region),ElecStoFixedOM(ElecStoTech) / Duration_Hrs(ElecStoTech) * ElecStoCap(ElecStoTech,Region)))
        + sum(
            m.ElecStoFixedOM[sto] / m.Duration_Hrs[sto] * m.ElecStoCap[sto, r] 
            for sto in m.ElecStoTech for r in m.Region
        )
       
        # 10. Transmission capex (GAMS: Sum((Region,Region_al),TxCap(Region,Region_al) * TxCapCost(Region,Region_al) * TxCapCostConversion))
        + sum(
            m.TxCap[r, r_a1] * m.TxCapCost[r, r_a1] * m.TxCapCostConversion  
            for r in m.Region for r_a1 in m.Region_al1
        )

        # 11. FOAK capital cost (GAMS: Sum((GenTech,Region), FOAKProjCap(GenTech,Region) * FOAKProjCapCost(GenTech,Region) * ElecConvCapCostConversion(GenTech)))
        + sum(
            m.FOAKProjCap[g, r] * m.FOAKProjCapCost[g, r] * m.ElecConvCapCostConversion[g] 
            for g in m.GenTech for r in m.Region
        )

        # 12. FOAK fixed O&M (GAMS: sum((GenTech,Region),FOAKProjCap(GenTech,Region) * ElecConvFixedOM(GenTech)))
        + sum(
            m.FOAKProjCap[g, r] * m.ElecConvFixedOM[g] # sum((GenTech,Region),FOAKProjCap(GenTech,Region) * ElecConvFixedOM(GenTech))
            for g in m.GenTech for r in m.Region
        )
    )

""" Define constraints """ 

def get_val(p, key): # Helper function to safely get parameter values from param_data dictionary
    return p[key] if key in p else 0


# (1) Electricity Demand-Supply Balance Constraint

def ConElecDemandSupplyBalance_rule(m, r, h): # GAMS (2026-27): ConElecDemandSupplyBalance(Region,h).. Sum(Region_al,ElecRegionExport(Region,Region_al,h)) + ElecDemand(Region,h)/(1-HomeElecTxLossFactor) =l= sum(Region_al2,ElecRegionExport(Region_al2,Region,h)) * (1-ImportElecTxLossFactor) + sum(GenTech,ElecEnergyProd(GenTech,Region,h)) + HydroDischar(Region,h) + sum(ElecStoTech,ElecDischar(ElecStoTech,Region,h)) - sum(ElecStoTech, ElecChar(ElecStoTech,Region,h));
    # nem2050 change M2: two loss factors (SEModel2050GenCost.gms line 319), in place of ElecTxLossFactor
    # LHS: sum over Region_al (exports from r to others) + demand adjusted by in-region losses
    lhs = sum(m.ElecRegionExport[r, r_al, h] for r_al in m.Region_al1) +  get_val(m.ElecDemand, (r, h)) / (1 - m.HomeElecTxLossFactor)
    # RHS: imports from other regions * (1 - import losses) + generation + hydro + storage discharge - charge
    rhs = sum(m.ElecRegionExport[r_al2, r, h]  for r_al2 in m.Region_al2)* (1 - m.ImportElecTxLossFactor) \
          + sum(m.ElecEnergyProd[g, r, h] for g in m.GenTech) \
          + m.HydroDischar[r, h] \
          + sum(m.ElecDischar[s, r, h] for s in m.ElecStoTech) \
          - sum(m.ElecChar[s, r, h] for s in m.ElecStoTech)

    return lhs <= rhs

# (2) VRE Generation Definition Constraint 

def ConVREGenDefinition_rule(m, v, r, h): # GAMS:  ConVREGenDefinition(VREGenTech,Region,h).. ElecEnergyProd(VREGenTech,Region,h) =e= VREprofile(VREGenTech,Region,h) * (ElecConvCap(VREGenTech,Region) + ElecConvCapExisting(VREGenTech,Region));

   
    lhs = m.ElecEnergyProd[v, r, h] 
    rhs = get_val(m.VREprofile, (v, r, h)) * (
        m.ElecConvCap[v, r] + get_val(m.ElecConvCapExisting, (v, r))

    )
    return lhs == rhs


# (3) Max Instantaneous Fuel Generation Constraint

def ConMaxFuelElecProd_rule(m, f, r, h): # GAMS: ConMaxFuelElecProd(FuelGenTech,Region,h).. ElecEnergyProd(FuelGenTech,Region,h) =l= ElecConvCap(FuelGenTech,Region)$AllowFuelMap(FuelGenTech,Region) + ElecConvCapExisting(FuelGenTech,Region);
    
    lhs = m.ElecEnergyProd[f, r, h]  # ElecEnergyProd(FuelGenTech,Region,h)
    cap = m.ElecConvCap[f, r] if (f, r) in m.AllowFuelMap else 0
    existing_cap = get_val(m.ElecConvCapExisting, (f, r))

    rhs = cap + existing_cap  # ElecConvCap(FuelGenTech,Region)$AllowFuelMap(FuelGenTech,Region) + ElecConvCapExisting(FuelGenTech,Region)
    
    return lhs <= rhs

# (4)  Min Stable Generation Constraint

def ConMinFuelElecProd_rule(m, f, r, h): # GAMS: ConMinFuelElecProd(FuelGenTech,Region,h).. (ElecConvCap(FuelGenTech,Region) + ElecConvCapExisting(FuelGenTech,Region)) * MinStableGen(FuelGenTech) =l= ElecEnergyProd(FuelGenTech,Region,h);
    cap = m.ElecConvCap[f, r]
    existing_cap = get_val(m.ElecConvCapExisting, (f, r))
    min_stable = get_val(m.MinStableGen, f)
    elec_prod =  m.ElecEnergyProd[f, r, h]

    lhs = (cap + existing_cap) * min_stable
    return lhs <= elec_prod


# (5)Max Annual Fuel Generation Constraint

def ConMaxAnnFuelElecProd_rule(m, f, r): # GAMS: ConMaxAnnFuelElecProd(FuelGenTech,Region).. Sum(h,ElecEnergyProd(FuelGenTech,Region,h) * dt) =l= MaxAvailability(FuelGenTech) * (ElecConvCap(FuelGenTech,Region) + ElecConvCapExisting(FuelGenTech,Region)) * 8760;
    lhs = sum(m.ElecEnergyProd[f, r, h] * m.dt  for h in m.h)

    availability = get_val(m.MaxAvailability, f)
    cap = m.ElecConvCap[f, r]
    existing_cap = get_val(m.ElecConvCapExisting, (f, r))
    rhs = availability * (cap + existing_cap) * 8760

    return lhs <= rhs

# (6) State of Charge Balance for Electricity Storage 

def ConElecStateOfChargeBalance_rule(m, sto, r, h): # GAMS: ConElecStateOfChargeBalance(ElecStoTech,Region,h).. ElecStateofCharge(ElecStoTech,Region,h+1) =e= ElecStateofCharge(ElecStoTech,Region,h)+ ElecStoEfficiency(ElecStoTech)**(1/2) * ElecChar(ElecStoTech,Region,h) * dt - ElecStoEfficiency(ElecStoTech)**(-1/2) * ElecDischar(ElecStoTech,Region,h) * dt; 
    if h in m.hYearEnd:  # last period (4380 at 2-hour steps; changes T3 and T4: each year's last period)
        return Constraint.Skip
    
    eff = get_val(m.ElecStoEfficiency, sto)
    soc_next = m.ElecStateofCharge[sto, r, h+1]
    soc_now = m.ElecStateofCharge[sto, r, h]
    char = m.ElecChar[sto, r, h]
    dischar = m.ElecDischar[sto, r, h]
    
    return soc_next == soc_now + (eff**0.5) * char * m.dt - (eff**-0.5) * dischar * m.dt

# (7) First and last period state of charge 

def ConStoNetSOC_rule(m, sto, r): # GAMS: ConStoNetSOC(ElecStoTech,Region)..     ElecStateofCharge(ElecStoTech,Region,'4380') =g= ElecStateofCharge(ElecStoTech,Region,'1');
    return m.ElecStateofCharge[sto, r, m.h.last()] >= m.ElecStateofCharge[sto, r, 1]  # '4380' at 2-hour steps


# (8) Max State of Charge for Electricity Storage

def ConMaxElecStateOfCharge_rule(m, s, r, h): # GAMS: ConMaxElecStateOfCharge(ElecStoTech,Region,h).. ElecStateofCharge(ElecStoTech,Region,h) =l= ElecStoCap(ElecStoTech,Region)$StoAllowedSet(Region,ElecStoTech) + ElecStoCapExisting(ElecStoTech,Region);
    
    soc = m.ElecStateofCharge[s, r, h]
    cap_existing = get_val(m.ElecStoCapExisting, (s, r))
    cap_new = m.ElecStoCap[s, r] if (r, s) in m.StoAllowedSet else 0

    return soc <= cap_new + cap_existing


# (9) Max Discharge Based on State of Charge

def ConMaxElecDischarSoC_rule(m, s, r, h): # GAMS: ConMaxElecDischarSoC(ElecStoTech,Region,h).. ElecDischar(ElecStoTech,Region,h) =l= ElecStateofCharge(ElecStoTech,Region,h) / dt; 
    dischar = m.ElecDischar[s, r, h]
    soc = m.ElecStateofCharge[s, r, h]
    return dischar <= soc / m.dt

# (10) Max Discharge Power

def ConMaxElecDischarPower_rule(m, sto, r, h): # GAMS: ConMaxElecCharPower(ElecStoTech,Region,h).. ElecChar(ElecStoTech,Region,h) =l= ElecStoCap(ElecStoTech,Region)$StoAllowedSet(Region,ElecStoTech) / Duration_Hrs(ElecStoTech) + ElecStoCapExisting(ElecStoTech,Region) / Duration_Hrs(ElecStoTech);
    # Guard against missing Duration_Hrs[s]
    if sto not in m.Duration_Hrs or value(m.Duration_Hrs[sto]) == 0:
        return Constraint.Skip

    lhs = m.ElecDischar[sto, r, h]
    
    cap_new = m.ElecStoCap[sto, r] if (r, sto) in m.StoAllowedSet else 0
    cap_exist = get_val(m.ElecStoCapExisting, (sto, r))
    dur = value(m.Duration_Hrs[sto])  # Use value() to extract the numerical value

    rhs = (cap_new/dur) + (cap_exist/dur)
    return lhs <= rhs


# (11) Max Charge Power

def ConMaxElecCharPower_rule(m, sto, r, h): # GAMS: ConMaxElecCharPower(ElecStoTech,Region,h).. ElecChar(ElecStoTech,Region,h) =l= ElecStoCap(ElecStoTech,Region)$StoAllowedSet(Region,ElecStoTech) / Duration_Hrs(ElecStoTech) + ElecStoCapExisting(ElecStoTech,Region) / Duration_Hrs(ElecStoTech);
    # Skip if duration is missing or zero
    if sto not in m.Duration_Hrs or value(m.Duration_Hrs[sto]) == 0:
        return Constraint.Skip

    lhs = m.ElecChar[sto, r, h]

    # Apply condition: only include ElecStoCap if in StoAllowedSet
    cap_new = m.ElecStoCap[sto, r] if (r, sto) in m.StoAllowedSet else 0
    cap_exist = get_val(m.ElecStoCapExisting, (sto, r))
    dur = value(m.Duration_Hrs[sto])

    rhs = (cap_new /dur)+ (cap_exist / dur)
    return lhs <= rhs

# (12) PHES 159 Hour Constraint (Fixed Capacity = 0)

def ConMaxPHES159_rule(m): # GAMS: ConMaxPHES159.. ElecStoCap('HydPump159','SNSW') =e=0;
    # Always return constraint: default to 0 if ElecStoCap value not found
    lhs = m.ElecStoCap['HydPump159', 'SNSW']
    return lhs == 0

# 13) Hydro Initial State of Charge Constraint

def ConHydroInitSoC_rule(m, r): #GAMS: ConHydroInitSoC(Region).. HydroStateofCharge(Region,'1') =e= HydroChar(Region,'1') * dt;
    return m.HydroStateofCharge[r, 1] == m.HydroChar[r, 1] * m.dt


# (14) Hydro State of Charge Balance

def ConHydroStateOfChargeBalance_rule(m, r, h): # GAMS: ConHydroStateOfChargeBalance(Region,h).. HydroStateofCharge(Region,h+1) =l= HydroStateofCharge(Region,h) + HydroChar(Region,h) * dt - HydroDischar(Region,h) * dt; 

    #h_succ = value(m.h_successor[h])
    if h in m.hYearEnd:  # last period (each year's, change T4): GAMS still generates this row, with HydroStateofCharge(Region,h+1) dropped
        # nem2050 change M5: CSIRO's July 2026 Pyomo code skipped it; the GAMS model (both versions) has it
        return 0 <= m.HydroStateofCharge[r, h] + m.HydroChar[r, h] * m.dt - m.HydroDischar[r, h] * m.dt
    
    Hydro_soc_next = m.HydroStateofCharge[r, h+1]
    Hydro_soc_now = m.HydroStateofCharge[r, h]
    Hydro_char = m.HydroChar[r, h]
    Hydro_dischar = m.HydroDischar[r, h]
    
    return Hydro_soc_next  <= (Hydro_soc_now + Hydro_char * m.dt - Hydro_dischar * m.dt)


# (15) Max Hydro Discharge by State of Charge

def ConMaxHydroDischarSoC_rule(m, r, h): # GAMS: ConMaxHydroDischarSoC(Region,h).. HydroDischar(Region,h) =l= HydroStateofCharge(Region,h) / dt; 
    lhs = m.HydroDischar[r, h]
    rhs = m.HydroStateofCharge[r, h] / m.dt
    
    return lhs <= rhs


# (16) Max Hydro Discharge Power by Capacity

def ConMaxHydroDischarPower_rule(m, r, h): # GAMS: ConMaxHydroDischarPower(Region,h).. HydroDischar(Region,h) =l= HydroCap(Region);
    lhs = m.HydroDischar[r, h]
    rhs = get_val(m.HydroCap, r)  # Use get_val to handle missing keys gracefully
    
    return lhs <= rhs


# (17) Max Electricity Transmission 

def ConMaxElecTx_rule(m, r, r_a1, h): #GAMS: ConMaxElecTx(Region,Region_al,h).. ElecRegionExport(Region,Region_al,h) =l= TxCap(Region,Region_al)$TxAllowedSet(Region,Region_al) + TxCapExisting(Region,Region_al);
    lhs = m.ElecRegionExport[r, r_a1, h]
    cap_new = m.TxCap[r, r_a1] if (r, r_a1) in m.TxAllowedSet else 0
    cap_existing = get_val(m.TxCapExisting, (r, r_a1))
    return lhs <= cap_new + cap_existing

# (18)  Transmission Symmetry 

def ConTxSymmetry_rule(m, r, r_a1): # GAMS: ConTxSymmetry(Region,Region_al).. TxCap(Region,Region_al) =e= TxCap(Region_al,Region);
    if r == r_a1:  # nem2050 change M6: the row is empty (TxCap cancels); GAMS leaves it out of the LP
        return Constraint.Skip
    lhs = m.TxCap[r, r_a1]
    rhs = m.TxCap [r_a1, r]
    return lhs == rhs 

# (19) Max Renewable Deployment

def ConMaxRen_rule(m, v, r): # GAMS: ConMaxRen(VREGenTech,Region).. ElecConvCap(VREGenTech,Region) =l= RenCapMax(VREGenTech,Region);
    lhs = m.ElecConvCap[v, r] 
    rhs = get_val(m.RenCapMax, (v, r))  # Use get_val to handle missing keys gracefully
    return lhs <= rhs


# (20)  Max Emission Intensity

def ConMaxEmisIntensity_rule(m): # GAMS: ConMaxEmisIntensity.. Sum((EmissGenTech,Region,h),ElecEnergyProd(EmissGenTech,Region,h) * dt * (1-CaptureRate(EmissGenTech)) * FuelEmissionFactor(EmissGenTech,Region) * GJperMWh / FuelEfficiency(EmissGenTech) ) =l= EmissionIntensity * sum((Region,h),ElecDemand(Region,h) * dt / (1-ElecTxLossFactor));

    lhs = sum(
        m.ElecEnergyProd[f, r, h]
        * m.dt 
        * (1 - get_val(m.CaptureRate,f))
        * get_val(m.FuelEmissionFactor,(f, r))
        * m.GJperMWh
        / get_val(m.FuelEfficiency, f)
        for f in m.EmissGenTech for r in m.Region for h in m.h
    )

    rhs = m.EmissionIntensity * sum(
        get_val(m.ElecDemand,(rd, h))
        * m.dt 
        / (1 - m.HomeElecTxLossFactor)  # 2026-27 GAMS line 357; this constraint is not in the 2026-27 model
        for rd in m.Region for h in m.h
    )

    return lhs <= rhs


# (21)  Reserve Margin Constraint 

def ConReserveMargin_rule(m, r5): # GAMS: ConReserveMargin(Region5).. OperatingReserve(Region5) =l= sum(Region$RMap(Region,Region5),Sum(FuelGenTech,ElecConvCap(FuelGenTech,Region)+ElecConvCapExisting(FuelGenTech,Region)) + sum(VREGenTech,PeakContribution(VREGenTech,Region) * (ElecConvCap(VREGenTech,Region)+ElecConvCapExisting(VREGenTech,Region))) + HydroCap(Region) + sum(ElecStoTech,(ElecStoCap(ElecStoTech,Region)$StoAllowedSet(Region,ElecStoTech)+ElecStoCapExisting(ElecStoTech,Region))/Duration_Hrs(ElecStoTech))-PeakDemand(Region) );

    lhs = m.OperatingReserve[r5]
    rhs = sum(
        (
            sum(m.ElecConvCap[f, r] + get_val(m.ElecConvCapExisting,(f, r)) for f in m.FuelGenTech) +
            sum(get_val(m.PeakContribution,(v, r)) * (m.ElecConvCap[v, r] + get_val(m.ElecConvCapExisting,(v, r))) for v in m.VREGenTech) +
            get_val(m.HydroCap,r) +
            sum(
                (m.ElecStoCap[sto, r] * (1 if (r, sto) in m.StoAllowedSet else 0) + m.ElecStoCapExisting[sto, r]) / m.Duration_Hrs[sto]
                for sto in m.ElecStoTech
            ) -
            get_val(m.PeakDemand,r)
        )
        for r in m.Region if (r, r5) in m.RMap
    )

    return lhs <= rhs




# (22) and (23) Fossil share of generation, new in the 2026-27 model (nem2050 change M3)
# GAMS (SEModel2050GenCost.gms lines 363-368):
# ConMaxFossil.. Sum((FossilGenTech,Region,h),ElecEnergyProd(FossilGenTech,Region,h)) =l= FossilEnergyShare1 * ( sum((Region,h),ElecDemand(Region,h) / (1-HomeElecTxLossFactor)) +
#               Sum((Region,Region_al,h),ElecRegionExport(Region,Region_al,h)) -  (sum((Region_al2,Region,h),ElecRegionExport(Region_al2,Region,h)) * (1-HomeElecTxLossFactor) ) );
# ConMinFossil.. the same sum =g= FossilEnergyShare2 * ( the same base );
# Both loss factors in the base are HomeElecTxLossFactor, as in the GAMS code.

def _fossil_share_base(m):
    demand = sum(
        get_val(m.ElecDemand, (r, h)) / (1 - m.HomeElecTxLossFactor)
        for r in m.Region for h in m.h
    )
    exports = sum(m.ElecRegionExport[r, r_al, h] for r in m.Region for r_al in m.Region_al1 for h in m.h)
    imports = sum(m.ElecRegionExport[r_al2, r, h] for r_al2 in m.Region_al2 for r in m.Region for h in m.h) * (1 - m.HomeElecTxLossFactor)
    return demand + exports - imports


def _fossil_generation(m):
    return sum(m.ElecEnergyProd[f, r, h] for f in m.FossilGenTech for r in m.Region for h in m.h)


def ConMaxFossil_rule(m):
    return _fossil_generation(m) <= m.FossilEnergyShare1 * _fossil_share_base(m)


def ConMinFossil_rule(m):
    return _fossil_generation(m) >= m.FossilEnergyShare2 * _fossil_share_base(m)


# Option split_fossil, as patch P9 in the ops repository's gams-reference (gams/splitfossil.gms):
# the two dense, nearly parallel fossil-share rows restated through two defined totals. Same
# feasible set and optimum (both totals are non-negative at every feasible point); a different
# matrix for the solver. Names as in P9, so the two can be compared.
def ConFossilGenP9_rule(m):
    return m.FossilGenP9 == _fossil_generation(m)


def ConTotalGenP9_rule(m):
    return m.TotalGenP9 == _fossil_share_base(m)


def ConMaxFossilP9_rule(m):
    return m.FossilGenP9 <= m.FossilEnergyShare1 * m.TotalGenP9


def ConMinFossilP9_rule(m):
    return m.FossilGenP9 >= m.FossilEnergyShare2 * m.TotalGenP9


# ''' Function to attach all components to the model '''

# def add_constraints_and_objective(model):

#     # Constraints
#     model.ConElecDemandSupplyBalance = Constraint(model.Region, model.h, rule=ConElecDemandSupplyBalance_rule)
#     model.ConVREGenDefinition = Constraint(model.VREGenTech, model.Region, model.h, rule=ConVREGenDefinition_rule)
#     model.ConMaxFuelElecProd = Constraint(model.FuelGenTech, model.Region, model.h, rule=ConMaxFuelElecProd_rule)
#     model.ConMinFuelElecProd = Constraint(model.FuelGenTech, model.Region, model.h, rule=ConMinFuelElecProd_rule)
#     model.ConMaxAnnFuelElecProd = Constraint(model.FuelGenTech, model.Region, rule=ConMaxAnnFuelElecProd_rule)
#     model.ConElecStateOfChargeBalance = Constraint(model.ElecStoTech, model.Region, model.h, rule=ConElecStateOfChargeBalance_rule)
#     model.ConStoNetSOC = Constraint(model.ElecStoTech, model.Region, rule=ConStoNetSOC_rule)
#     model.ConMaxElecStateOfCharge = Constraint(model.ElecStoTech, model.Region, model.h, rule=ConMaxElecStateOfCharge_rule)
#     model.ConMaxElecDischarSoC = Constraint(model.ElecStoTech, model.Region, model.h, rule=ConMaxElecDischarSoC_rule)
#     model.ConMaxElecDischarPower = Constraint(model.ElecStoTech, model.Region, model.h, rule=ConMaxElecDischarPower_rule)
#     model.ConMaxElecCharPower = Constraint(model.ElecStoTech, model.Region, model.h, rule=ConMaxElecCharPower_rule)
#     model.ConMaxPHES159 = Constraint(rule=ConMaxPHES159_rule)
#     model.ConHydroInitSoC = Constraint(model.Region, rule=ConHydroInitSoC_rule)
#     model.ConHydroStateOfChargeBalance = Constraint(model.Region, model.h, rule=ConHydroStateOfChargeBalance_rule)
#     model.ConMaxHydroDischarSoC = Constraint(model.Region, model.h, rule=ConMaxHydroDischarSoC_rule)
#     model.ConMaxHydroDischarPower = Constraint(model.Region, model.h, rule=ConMaxHydroDischarPower_rule)
#     model.ConMaxElecTx = Constraint(model.Region, model.Region_al1, model.h, rule=ConMaxElecTx_rule)
#     model.ConTxSymmetry = Constraint(model.Region, model.Region_al1, rule=ConTxSymmetry_rule)
#     model.ConMaxRen = Constraint(model.VREGenTech, model.Region, rule=ConMaxRen_rule)
#     model.ConMaxEmisIntensity = Constraint(rule=ConMaxEmisIntensity_rule)
#     model.ConReserveMargin = Constraint(model.Region5, rule=ConReserveMargin_rule)
    


#     # Objective
#     model.TotalCost = Objective(rule=TotalCost_expr, sense=1)

#     return model