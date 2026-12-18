"""SEM 2050 model for GenCost 2026-27, in Pyomo.

Ported from CSIRO's July 2026 Pyomo code for the 2025-26 model (SEM version 5, folder
2050Model_20260715/Pyomo, file SEModel2050_pyomo.py) to match CSIRO's 2026-27 GAMS model
(GenCost2026-27_Model/2050Model_GenCost20261208/SEModel2050GenCost.gms) as it ran. Where the
2026-27 user guide and the GAMS code differ, this file follows the GAMS code. Every change from
CSIRO's Pyomo code is listed in models/pyomo/README.md (M = model, D = data, S = solver,
E = engineering) and marked "nem2050 change" where it is made.

Source: Graham, Paul; Foster, James; Mediwaththe, Chathurika; Green, David; & Brinsmead, Thomas
(2025): Simple Electricity Model. v5. CSIRO. Data Collection. https://doi.org/10.25919/kqv8-7m04.
Licensed under CC BY 4.0. Changed by the nem2050-explorer project; not endorsed by CSIRO.

Run one scenario with run_sem.py. This module only builds the model.
"""
import importlib.util
from pathlib import Path

from pyomo.environ import *  # noqa: F401,F403  (as in CSIRO's code)

HERE = Path(__file__).resolve().parent

#  Load the generate_sets.py function module (as in CSIRO's code)
spec = importlib.util.spec_from_file_location("generate_sets", HERE / "generate_sets.py")
generate_sets = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generate_sets)

from Objective_constraint_rules import ( # import objective function and constraint rule functions
    TotalCost_expr,
    ConElecDemandSupplyBalance_rule,
    ConVREGenDefinition_rule,
    ConMaxFuelElecProd_rule,
    ConMinFuelElecProd_rule,
    ConMaxAnnFuelElecProd_rule,
    ConElecStateOfChargeBalance_rule,
    ConStoNetSOC_rule,
    ConMaxElecStateOfCharge_rule,
    ConMaxElecDischarSoC_rule,
    ConMaxElecDischarPower_rule,
    ConMaxElecCharPower_rule,
    ConMaxPHES159_rule,
    ConHydroInitSoC_rule,
    ConHydroStateOfChargeBalance_rule,
    ConMaxHydroDischarSoC_rule,
    ConMaxHydroDischarPower_rule,
    ConMaxElecTx_rule,
    ConTxSymmetry_rule,
    ConMaxRen_rule,
    ConMaxEmisIntensity_rule,  # declared but not part of the 2026-27 model
    ConReserveMargin_rule,
    ConMaxFossil_rule,
    ConMinFossil_rule,
    ConFossilGenP9_rule,
    ConTotalGenP9_rule,
    ConMaxFossilP9_rule,
    ConMinFossilP9_rule,
)

from data_utils_SEMModel2050 import build_dataportal # import function to build DataPortal


# Time sets
import traces  # noqa: E402  (nem2050 change T3: traces at other time steps, for test C06)
import demand  # noqa: E402  (nem2050 change T6: AEMO's 2026 ISP demand, for test C14)
import multiyear  # noqa: E402  (nem2050 change T4: several weather years in one run, for test C08)


def periods(dt):
    """The period set h for a step of dt hours: 1 .. 8760/dt (1 .. 4380 at SEM's 2 hours)."""
    return traces.periods(dt)


h_list = periods(2.0)  # 2 hourly time intervals in a year
h_list_storage = h_list[1:]  # 2-hourly time intervals for storage SOC dynamics (2 to 4380)

GenTech_list = ['USCBlack','USCBlackCCS','CCGTgas','OCGTgas','CCGTgasCCS','RecipGas','RecipH2','SolLargePV','WindOn','WindOffFix','WindOffFloat','NucSMR','NucLarge'] # GenTech generation technology options 
FuelGenTech_list = ['USCBlack', 'USCBlackCCS', 'CCGTgas', 'OCGTgas', 'CCGTgasCCS','RecipGas', 'RecipH2', 'NucSMR', 'NucLarge'] # subset of GenTech which are fuel based technologies 
PeakingGenTech_list = ['OCGTgas', 'RecipGas', 'RecipH2'] # subset of GenTech which are peaking based technologies 
BLFossilGenTech_list = ['USCBlack', 'USCBlackCCS', 'CCGTgas', 'CCGTgasCCS'] # subset of GenTech which are baseload gas technologies 
NuclearGenTech_list = ['NucSMR', 'NucLarge'] # subset of GenTech which are nuclear technologies /NucSMR,NucLarge/
FossilGenTech_list = ['USCBlack', 'USCBlackCCS', 'CCGTgas', 'OCGTgas', 'CCGTgasCCS', 'RecipGas'] # FossilGenTech(FuelGenTech) subset of GenTech which are fossil fuel based technologies /USCBlack,USCBlackCCS,CCGTgas,OCGTgas,CCGTgasCCS,RecipGas/
EmissGenTech_list = ['USCBlack', 'USCBlackCCS', 'CCGTgas', 'OCGTgas', 'CCGTgasCCS','RecipGas', 'NucSMR','NucLarge'] # subset of GenTech which emit carbon dioxide /USCBlack,USCBlackCCS,CCGTgas,OCGTgas,CCGTgasCCS,RecipGas/
VREGenTech_list = ['SolLargePV', 'WindOn', 'WindOffFix', 'WindOffFloat'] # subset of GenTech which includes variable renewables /SolLargePV,WindOn,WindOffFix,WindOffFloat/
CCSGenTech_list = ['USCBlackCCS', 'CCGTgasCCS'] # subset of GenTech which store carbon dioxide /USCBlackCCS,CCGTgasCCS/
FOAKGenTech_list = ['USCBlackCCS', 'CCGTgasCCS', 'WindOffFix', 'WindOffFloat', 'NucSMR', 'NucLarge'] # subset of Gentech that is subject to a FOAK premium /USCBlackCCS,CCGTgasCCS,WindOffFix,WindOffFloat,NucSMR,NucLarge/
# Storage technologies
ElecStoTech_list = ['BattStor02', 'BattStor04', 'BattStor08','HydPump10', 'HydPump24', 'HydPump48', 'HydPump159'] # storage technology options where each technology has a defined duration /BattStor02,BattStor04,BattStor08,HydPump10,HydPump24,HydPump48,HydPump159/
BattElecStoTech_list = ['BattStor02', 'BattStor04', 'BattStor08'] # battery storage technology options /BattStor02,BattStor04,BattStor08/
CustBattElecStoTech_list = ['BattStor02', 'BattStor04'] # battery storage technology options /BattStor02,BattStor04/ (nem2050 change M7: 2026-27 GAMS line 22; was BattStor02, BattStor08)
PHESExisting_list = ['HydPump10', 'HydPump48', 'HydPump159'] # storage technology already deployed /HydPump10,HydPump48,HydPump159/
PHESSnowy2_list = ['HydPump159'] # storage technology already deployed /HydPump159/
# Regions
# 15 region regions
Region_list = ['NQ', 'CQ', 'SQ', 'GG', 'NNSW', 'CNSW', 'SNSW', 'SNW','NSA', 'CSA', 'SESA', 'WNV', 'MEL', 'SEV', 'TAS'] #  Regions available 
#RegionD_list = ['NQ', 'CQ', 'SQ', 'GG', 'NNSW', 'CNSW', 'SNSW', 'SNW','CSA', 'SESA', 'WNV', 'MEL', 'SEV', 'TAS'] # subset of regions that are demand regions 
Region5_list = ['NSW', 'VIC', 'QLD', 'SA', 'TAS'] # Region5 energy supply Regions available 
# Scenarios and cost stack
S_list = ['Fossil97', 'Fossil95', 'Fossil90', 'Fossil80', 'Fossil70', 'Fossil60', 'Even', 'Ren60', 'Ren70', 'Ren80', 'Ren90', 'Ren95', 'Ren97'] # scenarios (nem2050 change M1: 2026-27 GAMS line 38)
SF_list = ['Fossil97', 'Fossil95', 'Fossil90', 'Fossil80', 'Fossil70', 'Fossil60', 'Even', 'Ren60', 'Ren70', 'Ren80'] # SF(S) significant fossil share scenarios (2026-27 GAMS line 39)
cslist_list = ['VRECapitalCost', 'PeakingCapitalCost', 'BLFossilCapitalCost','NuclearCapitalCost', 'StorageCost', 'OandMCost', 'IBRCost','ConnectCost', 'FuelCost', 'CCSCost', 'REZTranCost', 'OtherTranCost'] # cost stack list

# Fossil energy share by scenario (2026-27 GAMS lines 246-258), nem2050 change M1
FossilEnergyShare = {
    'Fossil97': 0.97, 'Fossil95': 0.95, 'Fossil90': 0.9, 'Fossil80': 0.8, 'Fossil70': 0.7,
    'Fossil60': 0.6, 'Even': 0.5, 'Ren60': 0.4, 'Ren70': 0.3, 'Ren80': 0.2, 'Ren90': 0.1,
    'Ren95': 0.05, 'Ren97': 0.03,
}
FOSSIL_SHARE_BAND = 0.001  # FossilEnergyShare1/2 = share +/- 0.001 (GAMS lines 422-423)


def fossil_share_target(scen, case=None):
    """The fossil share the scenario's band sits around: the scenario's own, or a case's model option
    "fossil_share" given as a number from 0 to 1 (test C19's 2035 step; nem2050 change T2)."""
    v = ((case or {}).get("model") or {}).get("fossil_share")
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return FossilEnergyShare[scen]
    if not 0.0 <= float(v) <= 1.0:
        raise ValueError(f"fossil_share must be from 0 to 1, got {v}")
    return float(v)
SF_COAL_PRICE = 4.4  # FuelPriceS(SF,'USCBlack')=4.4 (GAMS line 261); the user guide says $4/GJ. nem2050 change D2
FLEET_CAP = {'USCBlack': 0.64, 'CCGTgas': 0.47}  # MaxAvailability overrides (GAMS lines 218-219). nem2050 change D1
WEATHER_YEAR = '2011'  # GAMS lines 402-405 assign weather year 2011



def build_abstract_model(scalar_values, obj_scale=1e3, split_fossil=False):
    """CSIRO's AbstractModel declarations, with the 2026-27 changes.

    Returns the model; create an instance per scenario with create_scenario_instance()."""
    model = AbstractModel()

    hl = periods(scalar_values['dt'])  # 1 .. 4380 at SEM's dt of 2 hours (nem2050 change T3)
    # nem2050 change T4: several weather years laid end to end (multiyear.py); one year unless a case asks
    hl, _, year_ends = multiyear.blocks(len(hl), multiyear.count(scalar_values))
    model.h = Set(initialize=hl)  # 2 hourly time intervals in a year
    model.h_storage = Set(initialize=hl[1:])  # 2-hourly time intervals for storage SOC dynamics (2 to 4380)
    model.hYearEnd = Set(initialize=year_ends)  # each year's last period: 4380 for one year (change T4)
    model.hhr = Set(initialize=range(1, 17569))  # half-hour intervals in a year
    model.y = Set(initialize=range(2022, 2056))  # projection years
    model.w = Set(initialize=range(2011, 2026))  # weather years from 2011 to 2025

    ############################### Define sets in the model #############################################

    # Generation technologies
    model.GenTech = Set(initialize=GenTech_list)
    model.FuelGenTech = Set(within=model.GenTech, initialize=FuelGenTech_list)
    model.PeakingGenTech = Set(within=model.GenTech, initialize=PeakingGenTech_list)
    model.BLFossilGenTech = Set(within=model.GenTech, initialize=BLFossilGenTech_list)
    model.NuclearGenTech = Set(within=model.GenTech, initialize=NuclearGenTech_list)
    model.FossilGenTech = Set(within=model.FuelGenTech, initialize=FossilGenTech_list)
    model.EmissGenTech = Set(within=model.FuelGenTech, initialize=EmissGenTech_list)
    model.VREGenTech = Set(within=model.GenTech, initialize=VREGenTech_list)
    model.CCSGenTech = Set(within=model.GenTech, initialize=CCSGenTech_list)
    model.FOAKGenTech = Set(within=model.GenTech, initialize=FOAKGenTech_list) 
    # Storage technologies
    model.ElecStoTech = Set(initialize=ElecStoTech_list)    
    model.BattElecStoTech = Set(within=model.ElecStoTech, initialize=BattElecStoTech_list)
    model.CustBattElecStoTech = Set(within=model.ElecStoTech, initialize=CustBattElecStoTech_list)
    model.PHESExisting = Set(within=model.ElecStoTech, initialize=PHESExisting_list)
    model.PHESSnowy2 = Set(within=model.ElecStoTech, initialize=PHESSnowy2_list)
    # Regions
    model.Region = Set(initialize=Region_list)
    model.Region_al1 = Set(initialize=Region_list)  # Alias for Region used in some constraints (NEW on 24th October 2025)
    model.Region_al2 = Set(initialize=Region_list)  # Alias for Region used in some constraints (NEW on 24th October 2025)
    #model.RegionD = Set(within=model.Region, initialize=RegionD_list)
    model.Region5 = Set(initialize=Region5_list)
    # Scenarios and cost stack
    model.S = Set(initialize=S_list)
    model.SF = Set(within=model.S, initialize=SF_list)
    model.cslist = Set(initialize=cslist_list)
    model.Year = Set(within=model.y) # Aliases
    # Mapping and control sets
    model.AllowFuelMap = Set(dimen=2, within=model.FuelGenTech * model.Region) # allowable fuels by region
    model.StoAllowedSet = Set(dimen=2, within=model.Region * model.ElecStoTech) # Prevents model from building storage (particularly PHES) where it is not plausible
    model.TxAllowedSet = Set(dimen=2, within=model.Region * model.Region) # Prevents model considering expansion of non-viable transmission pathways

    # Generate mapping data from generate_sets.py
    RMap_data = generate_sets.generate_RMap() # map of 15 and state regions 
    model.RMap = Set(dimen=2, within=model.Region * model.Region5, initialize=RMap_data) # define RMap in the model

    #################################### Define parameters in the model ###################################

    model.ElecConvCapCost = Param(model.GenTech, mutable=True, default=0.0)  # electricity conversion technology capital cost dollars per MW
    model.RegGenCostFactor = Param(model.Region, model.GenTech, mutable=True, default = 0.0)  # regional cost factor for generation technologies
    model.ElecStoCapCost = Param(model.ElecStoTech, mutable=True, default=0.0)  # electricity storage capacity cost in dollars per MWh
    model.RegStoCostFactor = Param(model.Region, model.ElecStoTech, mutable=True, default=0.0)  # regional cost factor for storage technologies
    model.TxCapCost = Param(model.Region, model.Region_al1,mutable=True, default = 0.0)  # transmission capacity cost in dollars per MW
    model.REZTxCost = Param(model.Region, mutable=True, default= 0.0)  # average transmission cost applicable to VRE capacity dollars per MW
    model.TxCapExisting = Param(model.Region, model.Region_al1, mutable=True, default= 0.0) # existing transmission capacity MW
    model.Duration_Hrs = Param(model.ElecStoTech, mutable=True, default = 0.0)  # nameplate duration associated with each electricity storage technology
    model.ElecConvEconomicLife_Yrs = Param(model.GenTech, mutable=True, default = 0.0) # electricity conversion capacity cost amortisation period
    model.ElecStoEconomicLife_Yrs = Param(model.ElecStoTech, mutable=True, default = 0.0)  # electricity storage capacity cost amortisation period
    model.ElecConvConstructPeriod_Yrs = Param(model.GenTech, mutable=True, default = 0.0)  # capacity construction period
    model.ElecStoConstructPeriod_Yrs = Param(model.ElecStoTech, mutable=True, default = 0.0) # storage capacity cost construction period
    model.FuelPrice = Param(model.FuelGenTech, mutable=True, default = 0.0)  # fuel price in dollars per GJ
    model.FuelEfficiency = Param(model.FuelGenTech, mutable=True, default = 0.0)  # fuel efficiency expressed as the ratio of energy out per energy in
    model.FuelConnectCost = Param(model.FuelGenTech,mutable=True, default = 0.0)  # fuel connetion cost in dollars per MW
    model.CarbStoCost = Param(model.CCSGenTech, mutable=True, default = 0.0)  # CO2 storage cost dollars per MWh
    model.ElecConvVariableOM = Param(model.GenTech, mutable=True, default = 0.0)  # electricity variable operating and maintenance costs dollars per MWh
    model.ElecConvFixedOM = Param(model.GenTech, mutable=True, default = 0.0)  # electricity fixed operating and maintenance costs dollars per MW
    model.ElecStoFixedOM = Param(model.ElecStoTech, mutable=True, default = 0.0)  # electricity storage fixed operating and maintenance costs dollars per MW
    model.ElecConnectCost = Param(model.GenTech, model.Region, mutable=True, default = 0.0)  # electricity generator grid connection cost dollars per MW
    model.IBRRemediationCost = Param(model.GenTech, mutable=True, default=0.0)  # remediation cost for non-synchronous inverter based resources based on cost of synchronous condensers and grid forming inverters (zero otherwise) dollars per MW
    model.ElecStoConnectCost = Param( model.ElecStoTech,model.Region, mutable =True, default = 0.0)  # electricity generator grid connection cost dollars per MW
    model.RenCapMax = Param(model.VREGenTech, model.Region, within=NonNegativeReals, mutable=True, default = 0.0)  # maximum renewable capacity that can be deployed by region (MW)
    model.RenCapMax_Scenario = Param(model.S, model.VREGenTech, model.Region, mutable=True, default = 0.0)  # maximum renewable capacity that can be deployed by region by scenario (MW)
    model.ElecStoEfficiency = Param(model.ElecStoTech, mutable=True, default = 0.0)  # round trip electricity storage efficiency
    model.MinStableGen = Param(model.FuelGenTech, mutable=True, default = 0.0)  # minimum stable generation rate (between 0 and 1)
    model.MaxAvailability = Param(model.FuelGenTech, mutable=True, default = 0.0)  # maximum annual availability rate (between 0 and 1)
    model.OperatingReserve = Param(model.Region5, mutable=True, default = 0.0)  # the continuous operating reserve requirement in MW
    model.OperatingReserve_Scenario = Param(model.S, model.Region5,  mutable=True, default = 0.0)  #  the continuous operating reserve requirement by scenario in MW
    model.PeakContribution = Param(model.VREGenTech, model.Region, mutable=True, default = 0.0)  # the expected contribution of variable renewables at peak demand (between 0 and 1)
    model.FuelEmissionFactor = Param(model.FuelGenTech, model.Region, mutable=True, default = 0.0)  # fuel emission factor in (tCO2e per GJ)
    model.CaptureRate = Param(model.FuelGenTech, mutable=True, default = 0.0)  # carbon dioxide capture rate
    model.ElecConvCapCostConversion = Param(model.GenTech, mutable=True, default = 0.0)  # converts electricity conversion capacity upfront costs to annual cost and accounts for interest lost during construction
    model.ElecStoCapCostConversion = Param(model.ElecStoTech, mutable=True, default = 0.0)  # converts electricity storage capacity upfront costs to annual cost and accounts for interest lost during construction
    model.HydroCap = Param(model.Region, mutable=True, default = 0.0)  # hydro capacity in MW
    model.FOAKProjCap = Param(model.GenTech, model.Region, mutable=True, default = 0.0)  # capacity of FOAK projects deployed by region and technology in MW
    model.FOAKProjCap_Scenario = Param(model.S, model.GenTech, model.Region,  mutable=True, default = 0.0)  # capacity of FOAK projects deployed by region and technology and scenario in MW
    model.FOAKProjCapCost = Param( model.GenTech, model.Region, mutable=True, default = 0.0)  # cost of the capacity of FOAK projects deployed dolars per MW
    model.PHESProjCap = Param(model.ElecStoTech, model.Region, mutable=True, default = 0.0)  # capacity of PHES existing projects by region in MWh
    model.ElecStoCapExisting = Param(model.ElecStoTech, model.Region, mutable=True, default = 0.0)  # existing electricity storage capacity in MWh
    model.ElecConvCapExisting = Param(model.GenTech, model.Region,  mutable=True, default = 0.0)  # existing electricity generation capacity in MW
    model.ExistingCustBatt = Param(model.ElecStoTech, model.Region, mutable=True, default = 0.0)  # existing customer owned batteries in MW
    model.PeakDemand = Param(model.Region, mutable=True, default = 0.0) # the highest demand by region experienced across all hours
    model.ElecDemand = Param(model.Region, model.h, mutable=True, default = 0.0) # hourly demand profile data
    model.VREprofile = Param(model.VREGenTech, model.Region, model.h, mutable=True, default = 0.0) # hourly REZ profile data
    model.HydroChar = Param(model.Region, model.h, mutable=True, default = 0.0) # hourly hydro inflow
    model.FuelAllowed_int = Param(model.FuelGenTech, model.Region, mutable=True, default = 0.0) # one if the fuel type is allowed in that region
    model.FuelAllowed_Scenario = Param( model.S, model.FuelGenTech, model.Region, mutable=True, default = 0.0) # one if the fuel type is allowed in that region by scenario
    # Not directly in model but used to assign data in loop
    model.RezProf2050 = Param(model.w, model.VREGenTech, model.Region, model.h, mutable=True, default = 0.0) # hourly REZ profile data for 2050
    model.DdProf2050 = Param(model.w, model.Region, model.h, mutable=True, default = 0.0) # hourly demand profile data for 2050
    model.PeakDemandW = Param(model.w, model.Region,  mutable=True, default = 0.0) # the highest demand by region experienced in that weather year across all hours
    model.HydroInflow = Param(model.w, model.Region, model.h,  mutable=True, default = 0.0) # hourly hydro inflow by weather year

    #################################### ---- Define variables in the model ------ ###########################################

    # Positive variables
    model.ElecConvCap = Var(model.GenTech, model.Region, domain=NonNegativeReals) # electricity conversion technology capacity (MW)
    model.ElecStoCap = Var(model.ElecStoTech, model.Region, domain=NonNegativeReals) # electricity storage capacity (MWh)
    model.TxCap = Var(model.Region, model.Region, domain=NonNegativeReals) # new transmission capacity (MW)
    model.ElecEnergyProd = Var(model.GenTech, model.Region, model.h, domain=NonNegativeReals) #  hourly energy production (MW)
    model.ElecRegionExport = Var(model.Region, model.Region, model.h, domain=NonNegativeReals) # total exported energy including storage discharge (GenTech in MW)
    model.ElecStateofCharge = Var(model.ElecStoTech, model.Region, model.h, domain=NonNegativeReals) # electricity storage state of charge (MWh)
    model.ElecDischar = Var(model.ElecStoTech, model.Region, model.h, domain=NonNegativeReals) # electricity storage discharge (MW)
    model.ElecChar = Var(model.ElecStoTech, model.Region, model.h, domain=NonNegativeReals) # electricity storage charge (MW)
    model.HydroStateofCharge = Var(model.Region, model.h, domain=NonNegativeReals) # hydro state of charge (MWh)
    model.HydroDischar = Var(model.Region, model.h, domain=NonNegativeReals) # hydro discharge (MW)

    ######################### ---- Define scalar parameters in the model using scalar_values dict------ ###########################################

    ''' After creating the scalar_values dict, manually set the scalar parameters in the model (because Scalars are not properly stored or accessible via DataPortal like parameters are.)'''

    model.dt = Param( initialize=scalar_values['dt'])
    model.DiscountRate = Param( initialize=scalar_values['DiscountRate'])
    model.GJperMWh = Param( initialize=scalar_values['GJperMWh'])
    model.EmissionIntensity = Param( initialize=scalar_values['EmissionIntensity'])
    model.TxEconomicLife_Yrs = Param( initialize=scalar_values['TxEconomicLife_Yrs'])
    model.TxConstructPeriod_Yrs = Param( initialize=scalar_values['TxConstructPeriod_Yrs'])
    model.ImportElecTxLossFactor = Param( initialize=scalar_values['ImportElecTxLossFactor'])  # nem2050 change M2 (was ElecTxLossFactor)
    model.HomeElecTxLossFactor = Param( initialize=scalar_values['HomeElecTxLossFactor'])  # nem2050 change M2
    model.TxCapCostConversion = Param( initialize=scalar_values['TxCapCostConversion'])
    model.FossilEnergyShare1 = Param( mutable=True, initialize=1.0)  # upper share of fossil generation, set per scenario (nem2050 change M3)
    model.FossilEnergyShare2 = Param( mutable=True, initialize=0.0)  # lower share of fossil generation, set per scenario (nem2050 change M3)
    model.ObjScale = Param( mutable=True, initialize=obj_scale)  # nem2050 change S1

    #################################### ---- Define and declare objective function & constraints  ------ ###########################################

     # declare objective function in the model
    # nem2050 change S1: the objective is divided by ObjScale (1,000 by default), as patch P6 does in the GAMS
    # reference runs (Obj.scale = TotalCost.scale = 1e3). Every equation is otherwise unchanged; results are
    # reported in dollars by multiplying back.
    model.Obj = Objective(rule=lambda m: TotalCost_expr(m) / m.ObjScale, sense=1)

    # declare constraints in the model
    model.ConElecDemandSupplyBalance = Constraint(model.Region, model.h, rule=ConElecDemandSupplyBalance_rule)
    model.ConVREGenDefinition = Constraint(model.VREGenTech, model.Region, model.h, rule=ConVREGenDefinition_rule)
    model.ConMaxFuelElecProd = Constraint(model.FuelGenTech, model.Region, model.h, rule=ConMaxFuelElecProd_rule)
    model.ConMinFuelElecProd = Constraint(model.FuelGenTech, model.Region, model.h, rule=ConMinFuelElecProd_rule)
    model.ConMaxAnnFuelElecProd = Constraint(model.FuelGenTech, model.Region, rule=ConMaxAnnFuelElecProd_rule)
    model.ConElecStateOfChargeBalance = Constraint(model.ElecStoTech, model.Region, model.h, rule=ConElecStateOfChargeBalance_rule)
    model.ConStoNetSOC = Constraint(model.ElecStoTech, model.Region, rule=ConStoNetSOC_rule)
    model.ConMaxElecStateOfCharge = Constraint(model.ElecStoTech, model.Region, model.h, rule=ConMaxElecStateOfCharge_rule)
    model.ConMaxElecDischarSoC = Constraint(model.ElecStoTech, model.Region, model.h, rule=ConMaxElecDischarSoC_rule)
    model.ConMaxElecDischarPower = Constraint(model.ElecStoTech, model.Region, model.h, rule=ConMaxElecDischarPower_rule)
    model.ConMaxElecCharPower = Constraint(model.ElecStoTech, model.Region, model.h, rule=ConMaxElecCharPower_rule)
    model.ConMaxPHES159 = Constraint(rule=ConMaxPHES159_rule)
    model.ConHydroInitSoC = Constraint(model.Region, rule=ConHydroInitSoC_rule)
    model.ConHydroStateOfChargeBalance = Constraint(model.Region, model.h, rule=ConHydroStateOfChargeBalance_rule)
    model.ConMaxHydroDischarSoC = Constraint(model.Region, model.h, rule=ConMaxHydroDischarSoC_rule)
    model.ConMaxHydroDischarPower = Constraint(model.Region, model.h, rule=ConMaxHydroDischarPower_rule)
    model.ConMaxElecTx = Constraint(model.Region, model.Region_al1, model.h, rule=ConMaxElecTx_rule)
    model.ConTxSymmetry = Constraint(model.Region, model.Region_al1, rule=ConTxSymmetry_rule)
    model.ConMaxRen = Constraint(model.VREGenTech, model.Region, rule=ConMaxRen_rule)
    model.ConReserveMargin = Constraint(model.Region5, rule=ConReserveMargin_rule)
    # 2026-27: ConMaxEmisIntensity leaves the model (GAMS line 391 comments it out) and two fossil-share
    # constraints join it (nem2050 change M3).
    if split_fossil:
        # Option split_fossil (patch P9 in gams-reference): the same band through two defined totals.
        model.FossilGenP9 = Var(domain=NonNegativeReals)
        model.TotalGenP9 = Var(domain=NonNegativeReals)
        model.ConFossilGenP9 = Constraint(rule=ConFossilGenP9_rule)
        model.ConTotalGenP9 = Constraint(rule=ConTotalGenP9_rule)
        model.ConMaxFossilP9 = Constraint(rule=ConMaxFossilP9_rule)
        model.ConMinFossilP9 = Constraint(rule=ConMinFossilP9_rule)
    else:
        model.ConMaxFossil = Constraint(rule=ConMaxFossil_rule)
        model.ConMinFossil = Constraint(rule=ConMinFossil_rule)

    return model


# Weather-year inputs: CSIRO's code passes all fifteen weather years to the DataPortal and then
# selects one. We select first and pass only the selected year (nem2050 change E2).
WEATHER_INDEXED = ('DdProf2050', 'RezProf2050', 'HydroInflow', 'PeakDemandW')


def scenario_param_data(param_data, scen, weather_year=WEATHER_YEAR, case=None, sv=None):
    """The data one scenario solves with, assigned the way SEModel2050GenCost.gms does.

    Follows GAMS lines 218-261 (before the scenario loop), 402-405 (weather year) and 412-424 (the loop). param_data is
    not changed. case, a test case from overrides.get_case, is applied last, with sv the scalar data after
    overrides.apply_scalars; its log goes in case["log"] (nem2050 change T1)."""
    if case and case.get("weather_years"):  # nem2050 change T4: each year's data, laid end to end
        years = multiyear.check_case(case)
        one = {k: v for k, v in case.items() if k != "weather_years"}
        parts, logs = [], []
        for y in years:
            c = dict(one, weather_year=y)
            parts.append(scenario_param_data(param_data, scen, y, case=c, sv=sv))
            logs.append(c.get("traces_log"))
        case["log"] = c.get("log")
        if any(logs):
            case["traces_log"] = logs
        return multiyear.stack(parts, len(parts[0]["HydroChar"]) // len(Region_list))
    if case and case.get("weather_year"):
        weather_year = str(case["weather_year"])
    hl = h_list
    if case and case.get("traces"):  # nem2050 change T3: traces at another time step (test C06)
        step, _ = traces.check_spec(case["traces"])
        if sv is None or float(sv["dt"]) != step:
            raise ValueError(f"traces at {step:g} h need dt = {step:g}: pass sv from overrides.apply_scalars")
        tr = traces.load(case["traces"], weather_year)
        param_data = {**param_data, **tr["data"]}
        hl = tr["periods"]
        case["traces_log"] = tr["meta"]
    if case and case.get("demand"):  # nem2050 change T6: demand from AEMO's 2026 ISP traces (test C14)
        if float((sv or {}).get("dt", 2.0)) != 2.0:
            raise ValueError("demand from AEMO's traces is built for 2-hour steps only")
        dm = demand.load(case["demand"], weather_year)
        param_data = {**param_data, **dm["data"]}
        case["demand_log"] = dm["meta"]
    pw = None
    if case and case.get("pathway"):  # nem2050 change T7: the pathway's 2035 step (test C19)
        import pathway
        pw = pathway.load(case["pathway"])
        param_data = {**param_data, **pathway.costs_for(pw["data"])}
        case["pathway_meta"] = pw["meta"]
    if scen not in S_list:
        raise ValueError(f"unknown scenario {scen!r}; expected one of {S_list}")
    pd_ = {k: v for k, v in param_data.items() if k not in WEATHER_INDEXED}

    # MaxAvailability('USCBlack')=0.64; MaxAvailability('CCGTgas')=0.47; (nem2050 change D1)
    pd_['MaxAvailability'] = dict(param_data['MaxAvailability'])
    pd_['MaxAvailability'].update(FLEET_CAP)

    # ElecStoCapExisting(PHESExisting,Region)=PHESProjCap(PHESExisting,Region);
    # ElecStoCapExisting(CustBattElecStoTech,Region)=ExistingCustBatt(CustBattElecStoTech,Region)*Duration_Hrs(CustBattElecStoTech);
    sto_existing = {(t, r): float(v) for (t, r), v in param_data['PHESProjCap'].items() if t in PHESExisting_list}
    for (t, r), v in param_data['ExistingCustBatt'].items():
        if t in CustBattElecStoTech_list:
            sto_existing[(t, r)] = float(v) * float(param_data['Duration_Hrs'][t])
    pd_['ElecStoCapExisting'] = sto_existing

    # FuelAllowed_Scenario(S,FuelGenTech,Region)=FuelAllowed_int(FuelGenTech,Region); then, for every S,
    # CCS and nuclear are not allowed, offshore wind gets no capacity and no FOAK projects are placed
    # (GAMS lines 225-238; nem2050 change M4). In the loop these become FuelAllowed_int, RenCapMax,
    # FOAKProjCap and ElecConvCapExisting.
    excluded_fuel = {'USCBlackCCS', 'CCGTgasCCS', 'NucSMR', 'NucLarge'}
    fuel_allowed = {k: (0.0 if k[0] in excluded_fuel else float(v)) for k, v in param_data['FuelAllowed_int'].items()}
    pd_['FuelAllowed_int'] = fuel_allowed
    pd_['RenCapMax'] = {k: (0.0 if k[0] in ('WindOffFix', 'WindOffFloat') else float(v))
                        for k, v in param_data['RenCapMax'].items()}
    foak = {k: (0.0 if k[0] in FOAKGenTech_list else float(v)) for k, v in param_data['FOAKProjCap'].items()}
    pd_['FOAKProjCap'] = foak
    pd_['ElecConvCapExisting'] = dict(foak)
    pd_['OperatingReserve'] = dict(param_data['OperatingReserve'])

    # FuelPrice(FuelGenTech)=FuelPriceS(S,FuelGenTech); FuelPriceS(SF,'USCBlack')=4.4; (nem2050 change D2)
    pd_['FuelPrice'] = dict(param_data['FuelPrice'])
    if scen in SF_list:
        pd_['FuelPrice']['USCBlack'] = SF_COAL_PRICE
    if pw:  # today's fleet, brown coal's slot, customer batteries and zone limits for the year (T7)
        case["pathway_log"] = pathway.apply(pw["data"], pd_, param_data, CustBattElecStoTech_list,
                                            param_data['Duration_Hrs'])

    # Assigning weather year (GAMS lines 402-405)
    pd_['ElecDemand'] = {(r, int(h)): v for (w, r, h), v in param_data['DdProf2050'].items() if w == weather_year}
    pd_['VREprofile'] = {(t, r, int(h)): v for (w, t, r, h), v in param_data['RezProf2050'].items() if w == weather_year}
    pd_['PeakDemand'] = {r: param_data['PeakDemandW'].get((weather_year, r), 0.0) for r in Region_list}
    inflow = param_data['HydroInflow']
    pd_['HydroChar'] = {(r, h): inflow.get((weather_year, r, str(h)), 0.0) for r in Region_list for h in hl}
    if case:
        import overrides
        pd_, case["log"] = overrides.apply(case, pd_, param_data, sv)
        if case.get("regions"):  # nem2050 change T5: each state as one region (test C10 aggregated)
            import regions
            if case.get("traces") or case.get("weather_years"):
                raise ValueError("regions: not with traces or several weather years")
            pd_, case["regions_log"] = regions.apply(case["regions"], pd_, param_data,
                                                     generate_sets.generate_RMap(), Region_list)
    return pd_


def create_scenario_instance(model, param_data, scen, weather_year=WEATHER_YEAR, case=None, sv=None):
    """Build one scenario's concrete model (CSIRO's loop body, without the solve)."""
    pd_ = scenario_param_data(param_data, scen, weather_year, case=case, sv=sv)
    # AllowFuelMap(FuelGenTech,Region)=yes$FuelAllowed_int(FuelGenTech,Region); (in the loop)
    allow_fuel_map = [(t, r) for (t, r), v in pd_['FuelAllowed_int'].items() if v != 0.0]
    data = build_dataportal(pd_, Region_list, allow_fuel_map)
    # TxAllowedSet(Region,Region_al)=yes$TxCapCost(Region,Region_al);
    # StoAllowedSet(Region,ElecStoTech)=yes$RegStoCostFactor(Region,ElecStoTech);
    # CSIRO's code deletes and redeclares these sets; we pass them as data (nem2050 change E3).
    data['TxAllowedSet'] = [(r, ra) for (r, ra), v in pd_['TxCapCost'].items() if v != 0.0]
    data['StoAllowedSet'] = [(r, t) for (r, t), v in pd_['RegStoCostFactor'].items() if v != 0.0]
    instance = model.create_instance(data)
    # FossilEnergyShare1=FossilEnergyShare(S)+0.001; FossilEnergyShare2=FossilEnergyShare(S)-0.001;
    share = fossil_share_target(scen, case)
    instance.FossilEnergyShare1 = share + FOSSIL_SHARE_BAND
    instance.FossilEnergyShare2 = share - FOSSIL_SHARE_BAND
    if case and case.get("model"):  # nem2050 change T2: model changes a test case asks for; none otherwise
        import extensions
        case["model_log"] = extensions.apply(instance, case["model"])
    if case and case.get("weather_years"):  # nem2050 change T4: per-year rows and mean operating cost
        case["years_log"] = multiyear.apply_pyomo(instance, len(case["weather_years"]))
    return instance, pd_
