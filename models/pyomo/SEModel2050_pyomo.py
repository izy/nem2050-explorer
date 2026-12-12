import os

os.environ["GAMS_SYS_DIR"] = r"C:\GAMS\50"  # Set the GAMS system directory environment variable
os.environ["GRB_LICENSE_FILE"] = r"C:\gurobi\gurobi.lic"  # Set the Gurobi license file environment variable

# import gams
import pandas as pd
import csv
import logging
import gams # API import
from gams import GamsWorkspace

import gams.transfer as gt
from pyomo.environ import *
from pyomo.dataportal import DataPortal
from pyomo.opt import SolverFactory
from pyomo.environ import value
from pyomo.util.infeasible import log_infeasible_constraints
import logging
logging.basicConfig(level=logging.INFO)
from contextlib import redirect_stdout  # Add this import at the top of your script
import importlib.util
from pyomo.environ import Suffix
import time
import pickle
from pathlib import Path


# Record program start time
program_start_time = time.time()

# # Create Gurobi solver
solver = SolverFactory("gurobi")

# Solver options
solver.options["Method"] = 2     # Barrier (interior-point) method
solver.options["Threads"] = 8     # Use 8 threads
solver.options["Crossover"] = 0
solver.options["BarConvTol"] = 1e-8   # Barrier convergence tolerance
# Output
solver.options["OutputFlag"] = 1   # Keep logs


HERE = Path(__file__).resolve().parent # Directory of the current script
DATA_DIR = HERE / "Data"



#  Update with your actual file path where generate_sets.py
module_path = HERE / "generate_sets.py"

# Load the generates_set.py function module
spec = importlib.util.spec_from_file_location("generate_sets", module_path)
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
    ConMaxEmisIntensity_rule,
    ConReserveMargin_rule,
    
)

from data_utils_SEMModel2050 import build_dataportal # import function to build DataPortal


model = AbstractModel()

# Time sets
h_list = list(range(1, 4381))  # 2 hourly time intervals in a year
h_list_storage = list(range(2, 4381))  # 2-hourly time intervals for storage SOC dynamics (2 to 4380)
model.h = Set(initialize=h_list)  # 2 hourly time intervals in a year
model.h_storage = Set(initialize=h_list_storage)  # 2-hourly time intervals for storage SOC dynamics (2 to 4380)
model.hhr = Set(initialize=range(1, 17569))  # half-hour intervals in a year
model.y = Set(initialize=range(2022, 2056))  # projection years
model.w = Set(initialize=range(2011, 2026))  # weather years from 2011 to 2025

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
CustBattElecStoTech_list = ['BattStor02', 'BattStor08'] # battery storage technology options /BattStor02,BattStor04/
PHESExisting_list = ['HydPump10', 'HydPump48', 'HydPump159'] # storage technology already deployed /HydPump10,HydPump48,HydPump159/
PHESSnowy2_list = ['HydPump159'] # storage technology already deployed /HydPump159/
# Regions
# 15 region regions
Region_list = ['NQ', 'CQ', 'SQ', 'GG', 'NNSW', 'CNSW', 'SNSW', 'SNW','NSA', 'CSA', 'SESA', 'WNV', 'MEL', 'SEV', 'TAS'] #  Regions available 
#RegionD_list = ['NQ', 'CQ', 'SQ', 'GG', 'NNSW', 'CNSW', 'SNSW', 'SNW','CSA', 'SESA', 'WNV', 'MEL', 'SEV', 'TAS'] # subset of regions that are demand regions 
Region5_list = ['NSW', 'VIC', 'QLD', 'SA', 'TAS'] # Region5 energy supply Regions available 
# Scenarios and cost stack
S_list = ['NOAKStageTech', 'CCS', 'Nuclear', 'OffshoreWind'] # scenarios
cslist_list = ['VRECapitalCost', 'PeakingCapitalCost', 'BLFossilCapitalCost','NuclearCapitalCost', 'StorageCost', 'OandMCost', 'IBRCost','ConnectCost', 'FuelCost', 'CCSCost', 'REZTranCost', 'OtherTranCost'] # cost stack list 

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
model.cslist = Set(initialize=cslist_list)
model.Year = Set(within=model.y) # Aliases
# Mapping and control sets
model.AllowFuelMap = Set(dimen=2, within=model.FuelGenTech * model.Region) # allowable fuels by region
model.StoAllowedSet = Set(dimen=2, within=model.Region * model.ElecStoTech) # Prevents model from building storage (particularly PHES) where it is not plausible
model.TxAllowedSet = Set(dimen=2, within=model.Region * model.Region) # Prevents model considering expansion of non-viable transmission pathways

# Generate mapping data from generate_sets.py
HMap_data = generate_sets.generate_HMap(17568) # mapping half hourly to hourly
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

# #################################### PICKLE File Data Loading ###########################################

def load_param_data(filepath):
    with open(filepath, "rb") as f:
        data = pickle.load(f)
    return data["scalar_values"], data["param_data"]


scalar_values, param_data = load_param_data(DATA_DIR / "DataUpload2050_Python.pkl")


################## Assign exsiting storage capacity #######################################

param_data['ElecStoCapExisting'] = { # GAMS:ElecStoCapExisting(PHESExisting,Region)=PHESProjCap(PHESExisting,Region);
    (tech, region): float(value)
    for (tech, region), value in param_data['PHESProjCap'].items()
    if tech in PHESExisting_list
}
# Compute ElecStoCapExisting for customer battery storage 
for tech in CustBattElecStoTech_list: # GAMS: ElecStoCapExisting(CustBattElecStoTech,Region)=ExistingCustBatt(CustBattElecStoTech,Region)*Duration_Hrs(CustBattElecStoTech);
    for region in Region_list:
        key = (tech, region)
        if key in param_data['ExistingCustBatt'] and tech in param_data['Duration_Hrs']:
            cap = param_data['ExistingCustBatt'][key] * param_data['Duration_Hrs'][tech]
            param_data['ElecStoCapExisting'][key] = float(cap)
            print(f"Assigned ElecStoCapExisting[{tech}, {region}] = {cap}")


################## Assign technology scenarios specific parameters #######################################

# Initialize param_data entry if not already present
if 'FuelAllowed_Scenario' not in param_data:
    param_data['FuelAllowed_Scenario'] = {}

for scen in S_list: # GAMS: FuelAllowed_Scenario(S,FuelGenTech,Region)=FuelAllowed_int(FuelGenTech,Region);
    for tech in FuelGenTech_list:
        for region in Region_list:
            key = (tech, region)
            if key in param_data['FuelAllowed_int']:
                val = param_data['FuelAllowed_int'][key]
                param_data['FuelAllowed_Scenario'][(scen, tech, region)] = float(val)
                print(f"Assigned FuelAllowed_Scenario[{scen}, {tech}, {region}] = {val}")


if 'RenCapMax_Scenario' not in param_data:
    param_data['RenCapMax_Scenario'] = {}

for scen in S_list: # GAMS: RenCapMax_Scenario(S,VREGenTech,Region)=RenCapMax(VREGenTech,Region);
    for tech in VREGenTech_list:
        for region in Region_list:
            key = (tech, region)
            if key in param_data['RenCapMax']:
                val = param_data['RenCapMax'][key]
                param_data['RenCapMax_Scenario'][(scen, tech, region)] = float(val)
                print(f"Assigned RenCapMax_Scenario[{scen}, {tech}, {region}] = {val}")


if 'FOAKProjCap_Scenario' not in param_data:
    param_data['FOAKProjCap_Scenario'] = {}


for scen in S_list: # GAMS: FOAKProjCap_Scenario(S,GenTech,Region)=FOAKProjCap(GenTech,Region);
    for tech in GenTech_list:
        for region in Region_list:
            key =(tech, region)
            if key in param_data['FOAKProjCap']:
                val = param_data['FOAKProjCap'][key]
                param_data['FOAKProjCap_Scenario'][scen, tech, region] = float(val)
                print(f"Assigned FOAKProjCap_Scenario[{scen}, {tech}, {region}] = {val}")

if 'OperatingReserve_Scenario' not in param_data:
    param_data['OperatingReserve_Scenario'] = {}

for scen in S_list: # GAMS: OperatingReserve_Scenario(S,Region5)=OperatingReserve(Region5);
    for region in Region5_list:
        key = region
        if key in param_data['OperatingReserve']:
            val = param_data['OperatingReserve'][key]
            param_data['OperatingReserve_Scenario'][scen, region] = float(val)
            print(f"Assigned OperatingReserve_Scenario[{scen}, {region}] = {val}")
     
print("\n--- Reassigning Scenario-Specific Parameters for NOAKStageOnly ---")
'''GAMS: *NOAKStageTech only
FuelAllowed_Scenario('NOAKStageTech','USCBlackCCS',Region)=0;
FuelAllowed_Scenario('NOAKStageTech','CCGTgasCCS',Region)=0;
FuelAllowed_Scenario('NOAKStageTech','NucSMR',Region)=0;
FuelAllowed_Scenario('NOAKStageTech','NucLarge',Region)=0;
RenCapMax_Scenario('NOAKStageTech','WindOffFix',Region)=0;
RenCapMax_Scenario('NOAKStageTech','WindOffFloat',Region)=0;
FOAKProjCap_Scenario('NOAKStageTech',FOAKGenTech,Region)=0;'''

for region in Region_list:
    try:
        param_data['FuelAllowed_Scenario']['NOAKStageTech', 'USCBlackCCS', region] = 0.0
        param_data['FuelAllowed_Scenario']['NOAKStageTech', 'CCGTgasCCS', region] = 0.0
        param_data['FuelAllowed_Scenario']['NOAKStageTech', 'NucSMR', region] = 0.0
        param_data['FuelAllowed_Scenario']['NOAKStageTech', 'NucLarge', region] = 0.0
        param_data['RenCapMax_Scenario']['NOAKStageTech', 'WindOffFix', region] = 0.0
        param_data['RenCapMax_Scenario']['NOAKStageTech', 'WindOffFloat', region] = 0.0
    except Exception as e:
        print(f"⚠️ Error assigning FuelAllowed or RenCapMax for NOAKStageTech, {region}: {e}")
      
    for tech in FOAKGenTech_list:
        try:
            param_data['FOAKProjCap_Scenario']['NOAKStageTech', tech, region] = 0.0
        except Exception as e:
            print(f"⚠️ Error assigning FOAKProjCap for NOAKStageTech, {tech}, {region}: {e}")

print("\n--- Reassigning Scenario-Specific Parameters for CCS ---")
'''GAMS: *CCS
FuelAllowed_Scenario('CCS','NucSMR',Region)=0;
FuelAllowed_Scenario('CCS','NucLarge',Region)=0;
RenCapMax_Scenario('CCS','WindOffFix',Region)=0;
RenCapMax_Scenario('CCS','WindOffFloat',Region)=0;
FOAKProjCap_Scenario('CCS','NucSMR',Region)=0;
FOAKProjCap_Scenario('CCS','NucLarge',Region)=0;
FOAKProjCap_Scenario('CCS','WindOffFix',Region)=0;
FOAKProjCap_Scenario('CCS','WindOffFloat',Region)=0;'''
for region in Region_list:
    try:
        param_data['FuelAllowed_Scenario']['CCS', 'NucSMR', region] = 0.0
        param_data['FuelAllowed_Scenario']['CCS', 'NucLarge', region] = 0.0
        param_data['RenCapMax_Scenario']['CCS', 'WindOffFix', region] = 0.0
        param_data['RenCapMax_Scenario']['CCS', 'WindOffFloat', region] = 0.0
    except Exception as e:
        print(f"⚠️ Error assigning FuelAllowed or RenCapMax for CCS, {region}: {e}")

    for tech in ['NucSMR', 'NucLarge', 'WindOffFix', 'WindOffFloat']:
        try:
            param_data['FOAKProjCap_Scenario']['CCS', tech, region] = 0.0
        except Exception as e:
            print(f"⚠️ Error assigning FOAKProjCap for CCS, {tech}, {region}: {e}")

print("\n--- Reassigning Scenario-Specific Parameters for Nuclear ---")
'''GAMS: FuelAllowed_Scenario('Nuclear','USCBlackCCS',Region)=0;
FuelAllowed_Scenario('Nuclear','CCGTgasCCS',Region)=0;
RenCapMax_Scenario('Nuclear','WindOffFix',Region)=0;
RenCapMax_Scenario('Nuclear','WindOffFloat',Region)=0;
FOAKProjCap_Scenario('Nuclear','USCBlackCCS',Region)=0;
FOAKProjCap_Scenario('Nuclear','CCGTgasCCS',Region)=0;
FOAKProjCap_Scenario('Nuclear','WindOffFix',Region)=0;
FOAKProjCap_Scenario('Nuclear','WindOffFloat',Region)=0;
OperatingReserve_Scenario('Nuclear','NSW')=FOAKProjCap('NucLarge','SNW');
OperatingReserve_Scenario('Nuclear','VIC')=FOAKProjCap('NucLarge','SEV');
OperatingReserve_Scenario('Nuclear','QLD')=FOAKProjCap('NucLarge','SNW');
OperatingReserve_Scenario('Nuclear','SA')=FOAKProjCap('NucSMR','CSA')*0.5;'''
for region in Region_list:
    try:
        param_data['FuelAllowed_Scenario']['Nuclear', 'USCBlackCCS', region] = 0.0
        param_data['FuelAllowed_Scenario']['Nuclear', 'CCGTgasCCS', region] = 0.0
        param_data['RenCapMax_Scenario']['Nuclear', 'WindOffFix', region] = 0.0
        param_data['RenCapMax_Scenario']['Nuclear', 'WindOffFloat', region] = 0.0
    except Exception as e:
        print(f"⚠️ Error assigning FuelAllowed or RenCapMax for Nuclear, {region}: {e}")

    for tech in ['USCBlackCCS', 'CCGTgasCCS', 'WindOffFix', 'WindOffFloat']:
        try:
            param_data['FOAKProjCap_Scenario']['Nuclear', tech, region] = 0.0
        except Exception as e:
            print(f"⚠️ Error assigning FOAKProjCap for Nuclear, {tech}, {region}: {e}")
    # Set OperatingReserve_Scenario for Nuclear regions
    if region == 'CNSW':
        key1 = ('NucLarge', 'CNSW')
        param_data['OperatingReserve_Scenario']['Nuclear', 'NSW'] = param_data['FOAKProjCap'].get(key1, 0.0)
        param_data['OperatingReserve_Scenario']['Nuclear', 'QLD'] = param_data['FOAKProjCap'].get(key1, 0.0)
    elif region == 'SEV':
        key = ('NucLarge', 'SEV')
        param_data['OperatingReserve_Scenario']['Nuclear', 'VIC'] = param_data['FOAKProjCap'].get(key, 0.0)
    elif region == 'CSA':
        key = ('NucSMR', 'CSA')
        param_data['OperatingReserve_Scenario']['Nuclear', 'SA'] = param_data['FOAKProjCap'].get(key, 0.0) * 0.5

print("\n--- Reassigning Scenario-Specific Parameters for Offshore wind ---")
'''GAMS: *Offshore wind
FuelAllowed_Scenario('OffshoreWind','USCBlackCCS',Region)=0;
FuelAllowed_Scenario('OffshoreWind','CCGTgasCCS',Region)=0;
FuelAllowed_Scenario('OffshoreWind','NucSMR',Region)=0;
FuelAllowed_Scenario('OffshoreWind','NucLarge',Region)=0;
FOAKProjCap_Scenario('OffshoreWind','NucSMR',Region)=0;
FOAKProjCap_Scenario('OffshoreWind','NucLarge',Region)=0;
FOAKProjCap_Scenario('OffshoreWind','USCBlackCCS',Region)=0;
FOAKProjCap_Scenario('OffshoreWind','CCGTgasCCS',Region)=0;'''
for region in Region_list:
    try:
        param_data['FuelAllowed_Scenario']['OffshoreWind', 'USCBlackCCS', region] = 0.0
        param_data['FuelAllowed_Scenario']['OffshoreWind', 'CCGTgasCCS', region] = 0.0
        param_data['FuelAllowed_Scenario']['OffshoreWind', 'NucSMR', region] = 0.0
        param_data['FuelAllowed_Scenario']['OffshoreWind', 'NucLarge', region] = 0.0
    except Exception as e:
        print(f"⚠️ Error assigning FuelAllowed for OffshoreWind, {region}: {e}")

    for tech in ['NucSMR', 'NucLarge', 'USCBlackCCS', 'CCGTgasCCS']:
        try:
            param_data['FOAKProjCap_Scenario']['OffshoreWind', tech, region] = 0.0
        except Exception as e:
            print(f"⚠️ Error assigning FOAKProjCap for OffshoreWind, {tech}, {region}: {e}")

#####################------ Assign sets defined by loaded Parameters -------##############################

model.del_component('TxAllowedSet')#  delete TxAllowedSet and StoAllowedSet components to redefine them
model.del_component('StoAllowedSet') #  delete StoAllowedSet component to redefine it
model.del_component('AllowFuelMap') #  delete AllowFuelMap component to redefine it
allow_fuel_map_init = [(tech, r) for (tech, r), val in param_data['FuelAllowed_int'].items() if val != 0.0] # Create the initialization list first
sto_allowed_set_init = [(r, tech) for (r, tech), val in param_data['RegStoCostFactor'].items() if val != 0.0]
tx_allowed_set_init = [(r, r_a1) for (r, r_a1), val in param_data['TxCapCost'].items() if val != 0.0]
model.TxAllowedSet = Set(dimen=2, initialize= tx_allowed_set_init )  # TxAllowedSet(Region,Region_a1)=yes$TxCapCost(Region,Region_a1);
model.StoAllowedSet = Set(dimen=2, initialize=sto_allowed_set_init)  # StoAllowedSet(Region,ElecStoTech)=yes$RegStoCostFactor(Region,ElecStoTech);
model.AllowFuelMap = Set(dimen=2, initialize=allow_fuel_map_init )  # AllowFuelMap(FuelGenTech,Region)=yes$FuelAllowed_int(FuelGenTech,Region);


####################### Assigning weather year 2011 data for ElecDemand, VREprofile, PeakDemand, HydroChar ###########################

### --- Prepare ElecDemand --- ###
selected_weather_year = '2011' # Specify the weather year to filter on
elec_demand_2011 = {
    (r, int(h)): val
    for (w, r, h), val in param_data['DdProf2050'].items()
    if w == selected_weather_year
}
print(f"✅ Prepared {len(elec_demand_2011)} ElecDemand entries for weather year {selected_weather_year}")

### --- Prepare VREprofile --- ###
vre_profile_2011 = {
    (tech, r, int(h)): val
    for (w, tech, r, h), val in param_data['RezProf2050'].items()
    if w == selected_weather_year
}
print(f"✅ Prepared {len(vre_profile_2011)} VREprofile entries for weather year {selected_weather_year}")
### --- Add to param_data dictionary --- ###
param_data['ElecDemand'] = elec_demand_2011 # GAMS: ElecDemand(Region,h) = DdProf2050(w,Region,h) for the selected weather year
param_data['VREprofile'] = vre_profile_2011 # GAMS: VREprofile(VREGenTech,Region,h) = RezProf2050(w,VREGenTech,Region,h) for the selected weather year

### --- Prepare PeakDemand and HydroChar--- ###
param_data['PeakDemand'] = {
    r: param_data['PeakDemandW'].get((selected_weather_year, r), 0.0) # GAMS: PeakDemand(Region)=PeakDemandW('2011',Region); 0 if not found
    for r in Region_list
}
param_data['HydroChar'] = {
    (r, h): param_data['HydroInflow'].get((selected_weather_year, r, str(h)), 0.0) # GAMS: HydroChar(Region,h)=HydroInflow('2011',Region,h); 0 if not found
    for r in Region_list
    for h in h_list
}
print("Sample HydroChar values for NQ:") # print some sample values to verify
for h in range(1, 5):
    print(f"Hour {h}: {param_data['HydroChar'].get(('NQ', h))}")

# # populate RegionWithHydro set based on hydro data before creating the model --------- Check if this RegionWithHydro set is required ?????
# # Step 1: Load HydroInflow from gdx before this step
# HydroInflow_keys = param_data['HydroInflow'].keys()  # these are tuples like (w, region, h)
# # Step 2: Extract the region set for a specific weather year (e.g., '2011')
# weather_year = '2011'
# RegionWithHydro_set = set()
# for key in HydroInflow_keys:
#     w, region, h = key
#     if str(w) == str(weather_year):  # match as string to be safe
#         RegionWithHydro_set.add(region)
# # Step 3: Convert to list
# RegionWithHydro_list = sorted(list(RegionWithHydro_set))  # optional: sort for readability
# print("\n✅ Regions with hydro data:")
# for r in RegionWithHydro_list:
#     print(f"  - {r}")
# # Step 4: Define model set using this list
# model.RegionWithHydro = Set(within=model.Region, initialize=RegionWithHydro_list)
# print("RegionWithHydro:",  RegionWithHydro_list)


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
model.ElecTxLossFactor = Param( initialize=scalar_values['ElecTxLossFactor'])
model.TxCapCostConversion = Param( initialize=scalar_values['TxCapCostConversion'])

#################################### ---- Define and declare objective function & constraints  ------ ###########################################

 # declare objective function in the model
model.Obj = Objective(rule=TotalCost_expr, sense=1)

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
model.ConMaxEmisIntensity = Constraint(rule=ConMaxEmisIntensity_rule)
model.ConReserveMargin = Constraint(model.Region5, rule=ConReserveMargin_rule)
    

################################## --------- Loop through scenarios and solve, save results --------############################

output_folder = "V3_results_Gurobi_SEMModel2050"  # specify your output folder name
os.makedirs(output_folder, exist_ok=True)

failed_scenarios = [] # to keep track of scenarios that did not solve successfully
# Dictionary of results for all scenarios
results_dict = {
    'RElecConvCap': {}, # electricity conversion technology capacity (MW)
    'RElecStoCap': {}, # electricity storage capacity (MWh)
    'RTxCap': {}, # new transmission capacity (MW)
    'RElecEnergyProd': {}, # hourly energy production (MW)
    'RElecRegionExport': {}, # total exported energy including storage discharge (GenTech in MW)
    'RElecConvCapAll': {}, # electricity conversion technology capacity includnig existing capacity (MW)
    'RElecStoCapAll': {}, # electricity storage capacity includnig existing capacity (MWh)
    'RElecStateofCharge': {}, # electricity storage state of charge (MWh)
    'RElecDischar': {}, # electricity storage discharge (MW)
    'RElecChar': {}, # electricity storage charge (MW)
    'RHydroStateofCharge': {}, # hydro state of charge (MWh)
    'RHydroDischar': {}, # hydro discharge (MW)
    'MarginalCostHour1': {}, # marginal cost on export balance
    'RTotalCost': {} # all costs of meeting demand for electricity in Australian dollars
}

total_solver_time = 0  # to accumulate solver times across scenarios
solver_times = {} # Dictionary to store solver times

for scen in ['NOAKStageTech', 'CCS', 'Nuclear', 'OffshoreWind']:
    print(f"\n🔄 Solving scenario: {scen}")
    
    # Reset or reinitialize the scenario-specific parameters in param_data
    param_data['FuelAllowed_int'] = {}
    param_data['RenCapMax'] = {}
    param_data['FOAKProjCap'] = {}
    param_data['ElecConvCapExisting'] = {}
    param_data['OperatingReserve'] = {}

    # Populate FuelAllowed_int from FuelAllowed_Scenario for the current scenario
    for (scenario, tech, region), val in param_data['FuelAllowed_Scenario'].items(): # GAMS: FuelAllowed_int(FuelGenTech,Region)=FuelAllowed_Scenario(S,FuelGenTech,Region);
        if scenario == scen:
            param_data['FuelAllowed_int'][(tech, region)] = float(val)

    # Populate RenCapMax from RenCapMax_Scenario for the current scenario
    for (scenario, tech, region), val in param_data['RenCapMax_Scenario'].items(): # GAMS: RenCapMax(VREGenTech,Region)=RenCapMax_Scenario(S,VREGenTech,Region);
        if scenario == scen:
            param_data['RenCapMax'][(tech, region)] = float(val)

    # Populate FOAKProjCap and ElecConvCapExisting from FOAKProjCap_Scenario for the current scenario
    for tech in GenTech_list:
        for region in Region_list:
            key = (scen, tech, region)
            if key in param_data['FOAKProjCap_Scenario']:
                val = param_data['FOAKProjCap_Scenario'][key]
                param_data['FOAKProjCap'][(tech, region)] = float(val)
                param_data['ElecConvCapExisting'][(tech, region)] = float(val)
            else:
                param_data['FOAKProjCap'][(tech, region)] = 0.0
                param_data['ElecConvCapExisting'][(tech, region)] = 0.0

    # Populate OperatingReserve from OperatingReserve_Scenario for the current scenario
    for (scenario, region) in param_data['OperatingReserve_Scenario'].keys(): # GAMS: OperatingReserve(Region5)=OperatingReserve_Scenario(S,Region5);
        if scenario == scen:
            param_data['OperatingReserve'][region] = float(param_data['OperatingReserve_Scenario'][(scenario, region)])

    # Create the initialization list first for AllowFuelMap (fuels allowed in each region) for the current scenario
    allow_fuel_map_init_list_scen = [(tech, r) for (tech, r), val in param_data['FuelAllowed_int'].items() if val != 0.0] # get the initialization list for AllowFuelMap
  
   
    data = build_dataportal(param_data, Region_list, allow_fuel_map_init_list_scen ) # build DataPortal for the scenario
    instance = model.create_instance(data)# create model instance for the scenario using the DataPortal

    try:
        for var in instance.component_objects(Var, active=True): # initializing all active variables to zero
            for index in var:
                try:
                    var[index].set_value(0)
                except:
                    continue
        
        instance.dual = Suffix(direction=Suffix.IMPORT) # import dual suffix to capture dual values after solving    
        start_time = time.time() # ⏱ Start timer before solving
        results = solver.solve(instance, tee=True)    
        solver_time = time.time() - start_time # ⏱ End timer after solving 
        total_solver_time += solver_time
        solver_times[scen] = solver_time  # Save solver time for scenario

        print(f"⏳ Solver time for {scen}: {solver_time:.2f} seconds")

        instance.solutions.load_from(results)
        
        # Check infeasibility
        if (results.solver.status != SolverStatus.ok) or \
            (results.solver.termination_condition != TerminationCondition.optimal):

            print(f"\n❌ Scenario {scen} did not solve to optimality.")
            print(f"Status: {results.solver.status}")
            print(f"Termination: {results.solver.termination_condition}")

            log_file = f"Scenario_Results_V3_Gurobi/infeasibility_log_{scen}.txt"
            with open(log_file, "w") as f:
                with redirect_stdout(f):
                    print(f" Full infeasibility diagnostics for scenario: {scen}")
                    log_infeasible_constraints(instance, log_expression=True, tol=1e-6)

                    print("\n First violated constraint (if any):")
                    for c in instance.component_objects(Constraint, active=True):
                        c_obj = getattr(instance, c.name)
                        for index in c_obj:
                            if c_obj[index].body() is not None and c_obj[index].active:
                                try:
                                    violation = abs(value(c_obj[index].body) - value(c_obj[index].lower or 0))
                                    if violation > 1e-4:
                                        print(f"⚠️ Constraint {c.name}[{index}] might be violated.")
                                        c_obj[index].display()
                                        break
                                except:
                                    continue
                        break  # only first problematic constraint

            print(f"📄 Detailed infeasibility log saved to: {log_file}")

            failed_scenarios.append((scen, f"Infeasible model. See log: {log_file}"))
            continue

        # Capture results into Python dictionery if solved optimally 
        for tech in instance.GenTech:
            for region in instance.Region:
                results_dict['RElecConvCap'][(scen, tech, region)] = instance.ElecConvCap[tech, region].value
                results_dict['RElecConvCapAll'][(scen, tech, region)] = (instance.ElecConvCap[tech, region].value + instance.ElecConvCapExisting[tech, region].value)

        for tech in instance.ElecStoTech:
            for region in instance.Region:
                results_dict['RElecStoCap'][(scen, tech, region)] = instance.ElecStoCap[tech, region].value
                results_dict['RElecStoCapAll'][(scen, tech, region)] = (
                    instance.ElecStoCap[tech, region].value + instance.ElecStoCapExisting[tech, region].value
                )

        for (r, rd) in instance.TxAllowedSet:
            results_dict['RTxCap'][(scen, r, rd)] = instance.TxCap[r, rd].value

        for (f, r, h) in instance.ElecEnergyProd:
            results_dict['RElecEnergyProd'][(scen, f, r, h)] = instance.ElecEnergyProd[f, r, h].value

        for (r, r2, h) in instance.ElecRegionExport:
            results_dict['RElecRegionExport'][(scen, r, r2, h)] = instance.ElecRegionExport[r, r2, h].value    

        for (sto, r, h) in instance.ElecStateofCharge:
            results_dict['RElecStateofCharge'][(scen, sto, r, h)] = instance.ElecStateofCharge[sto, r, h].value

        for (sto, r, h) in instance.ElecDischar:
            results_dict['RElecDischar'][(scen, sto, r, h)] = instance.ElecDischar[sto, r, h].value

        for (sto, r, h) in instance.ElecChar:
            results_dict['RElecChar'][(scen, sto, r, h)] = instance.ElecChar[sto, r, h].value

        for (r, h) in instance.HydroStateofCharge:
            results_dict['RHydroStateofCharge'][(scen, r, h)] = instance.HydroStateofCharge[r, h].value

        for (r, h) in instance.HydroDischar:
            results_dict['RHydroDischar'][(scen, r, h)] = instance.HydroDischar[r, h].value

        for (r, h) in instance.ConElecDemandSupplyBalance: # # MarginalCostHour1(S,Region,h)=ConElecDemandSupplyBalance.m(Region,h);
            results_dict['MarginalCostHour1'][(scen, r, h)] = instance.dual[instance.ConElecDemandSupplyBalance[r, h]]

        results_dict['RTotalCost'][(scen,)] = value(instance.Obj)

        # Calculate additional reporting variables for the scenario
        dt = value(instance.dt)
        GenTech_list = list(instance.GenTech)
        Region_list = list(instance.Region)
        Hour_list = list(instance.h)
        # ----- Total Electricity Generation -----
        results_dict.setdefault("TotalGeneration", {"data": {}, "index_names": ["Scenario"]})
        total_gen = sum(
            value(instance.ElecEnergyProd[g, r, h]) * dt
            for g in instance.GenTech
            for r in instance.Region
            for h in instance.h
        ) + sum(
            value(instance.HydroDischar[r, h]) * dt
            for r in instance.Region
            for h in instance.h
        )
        results_dict["TotalGeneration"]["data"][(scen,)] = total_gen

        # ----- generation mix national -----
        results_dict.setdefault("GenMix", {"data": {}, "index_names": ["Scenario", "GenTech"]})
        if total_gen != 0:
            for g in instance.GenTech:
                gen_sum = sum(
                    value(instance.ElecEnergyProd[g, r, h]) * dt
                    for r in instance.Region
                    for h in instance.h
                )
                results_dict["GenMix"]["data"][(scen, g)] = gen_sum / total_gen
        else:
            # If total_gen is zero, you can store zero or skip
            for g in instance.GenTech:
                results_dict["GenMix"]["data"][(scen, g)] = 0

        # ----- total state generation TotalGenerationS & total state gernation by technology TechGenerationS -----   
        results_dict.setdefault("TotalGenerationS", {"data": {}, "index_names": ["Scenario", "Region5"]})
        results_dict.setdefault("TechGenerationS", {"data": {}, "index_names": ["Scenario", "GenTech", "Region5"]})
        results_dict.setdefault("GenMixS", {"data": {}, "index_names": ["Scenario", "GenTech", "Region5"]})

        for r5 in instance.Region5:
            total_gen_s = sum(
                value(instance.ElecEnergyProd[g, r, h]) * dt
                for g in instance.GenTech
                for r in instance.Region
                for h in instance.h
                if (r, r5) in instance.RMap
            ) + sum(
                value(instance.HydroDischar[r, h]) * dt
                for r in instance.Region
                for h in instance.h
                if (r, r5) in instance.RMap
            )
            results_dict["TotalGenerationS"]["data"][(scen, r5)] = total_gen_s

            for g in instance.GenTech:
                tech_gen_s = sum(
                    value(instance.ElecEnergyProd[g, r, h]) * dt
                    for r in instance.Region
                    for h in instance.h
                    if (r, r5) in instance.RMap
                )
                results_dict["TechGenerationS"]["data"][(scen, g, r5)] = tech_gen_s

                if total_gen_s != 0:
                    results_dict["GenMixS"]["data"][(scen, g, r5)] = tech_gen_s / total_gen_s
                else:
                    results_dict["GenMixS"]["data"][(scen, g, r5)] = 0

        # ----- total regional generation: TotalGenerationR & generation mix region: GenMixR -----        
        results_dict.setdefault("TotalGenerationR", {"data": {}, "index_names": ["Scenario", "Region"]})
        results_dict.setdefault("GenMixR", {"data": {}, "index_names": ["Scenario", "GenTech", "Region"]})
        for r in instance.Region:
            total_gen_r = sum(
                value(instance.ElecEnergyProd[g, r, h]) * dt
                for g in instance.GenTech
                for h in instance.h
            ) + sum(
                value(instance.HydroDischar[r, h]) * dt
                for h in instance.h
            )
            results_dict["TotalGenerationR"]["data"][(scen, r)] = total_gen_r

            for g in instance.GenTech:
                gen_sum_r = sum(
                    value(instance.ElecEnergyProd[g, r, h]) * dt
                    for h in instance.h
                )
                results_dict["GenMixR"]["data"][(scen, g, r)] = gen_sum_r / total_gen_r if total_gen_r != 0 else 0

        # ----- Average cost of generation -----
        demand_sum = sum(
            value(instance.ElecDemand[r, h])
            for r in instance.Region
            for h in instance.h
        ) / (1 - value(instance.ElecTxLossFactor)) * dt

        if total_gen != 0 and demand_sum != 0:
            avg_cost = (
                sum( # conventional generation costs
                    value(instance.ElecConvCap[ g, r]) *
                    (value(instance.ElecConvCapCost[g]) * value(instance.RegGenCostFactor[r, g])
                    + value(instance.ElecConnectCost[g, r])
                    + value(instance.IBRRemediationCost[g])) *
                    value(instance.ElecConvCapCostConversion[g])
                    for g in instance.GenTech
                    for r in instance.Region
                ) +
                sum( # storage capital costs
                    value(instance.ElecStoCap[e,r]) * 
                    (value(instance.ElecStoCapCost[e]) *
                    value(instance.RegStoCostFactor[r,e]) +
                    (value(instance.ElecStoConnectCost[e,r]) / value(instance.Duration_Hrs[e]))) *
                    value(instance.ElecStoCapCostConversion[e])
                    for e in instance.ElecStoTech
                    for r in instance.Region
                ) +
                sum( # fuel costs
                    value(instance.ElecEnergyProd[ g, r, h]) * dt *
                    value(instance.FuelPrice[g]) /
                    value(instance.FuelEfficiency[g]) *
                    value(instance.GJperMWh)
                    for g in instance.FuelGenTech
                    for r in instance.Region
                    for h in instance.h
                ) +
                sum( # fuel connection costs
                    value(instance.FuelConnectCost[g]) *
                    value(instance.ElecConvCap[ g, r]) *
                    value(instance.ElecConvCapCostConversion[g])
                    for g in instance.FuelGenTech
                    for r in instance.Region
                ) +
                sum( # variable O&M costs
                    value(instance.ElecConvVariableOM[g]) *
                    value(instance.ElecEnergyProd[ g, r, h]) * dt
                    for g in instance.GenTech
                    for r in instance.Region
                    for h in instance.h
                ) +
                sum( # fixed O&M costs
                    value(instance.ElecConvFixedOM[g]) *
                    value(instance.ElecConvCap[ g, r])
                    for g in instance.GenTech
                    for r in instance.Region
                ) +
                sum( # CCS storage costs
                    value(instance.CarbStoCost[g]) *
                    value(instance.ElecEnergyProd[ g, r, h]) * dt
                    for g in instance.CCSGenTech
                    for r in instance.Region
                    for h in instance.h
                ) +
                sum( # REZ Tx costs for VRE technologies
                    value(instance.REZTxCost[r]) *
                    value(instance.ElecConvCap[ g, r]) *
                    value(instance.TxCapCostConversion)
                    for g in instance.VREGenTech
                    for r in instance.Region
                ) +
                sum( # storage fixed O&M costs
                    value(instance.ElecStoFixedOM[s]) /
                    value(instance.Duration_Hrs[s]) *
                    value(instance.ElecStoCap[ s, r])
                    for s in instance.ElecStoTech
                    for r in instance.Region
                ) +
                sum( # Transmission capital costs
                    value(instance.TxCap[ r1, r2]) *
                    value(instance.TxCapCost[r1, r2]) *
                    value(instance.TxCapCostConversion)
                    for r1 in instance.Region
                    for r2 in instance.Region_al1
                ) +
                sum( # FOAK capital costs
                    value(instance.FOAKProjCap_Scenario[ scen, g, r]) *
                    value(instance.FOAKProjCapCost[g, r]) *
                    value(instance.ElecConvCapCostConversion[g])
                    for g in instance.GenTech
                    for r in instance.Region
                ) +
                sum( # FOAK fixed O&M costs
                    value(instance.FOAKProjCap_Scenario[scen, g, r]) *
                    value(instance.ElecConvFixedOM[g])
                    for g in instance.GenTech
                    for r in instance.Region
                )
            ) / demand_sum

            # Use nested dict with index names
            results_dict.setdefault("AverageCost", {"data": {}, "index_names": ["Scenario"]})
            results_dict["AverageCost"]["data"][(scen,)] = avg_cost

            # ----- MarginalCost1 -----
            results_dict.setdefault("MarginalCost1", {"data": {}, "index_names": ["Scenario", "Region"]})

            for r in instance.Region:
                total_gen_r = results_dict.get("TotalGenerationR", {}).get("data", {}).get((scen, r), 0)
                if total_gen_r != 0:
                    denom = total_gen_r - sum(value(instance.HydroDischar[r, h]) * dt for h in instance.h)
                    if denom != 0:
                        mc1_num = 0
                        for h in instance.h:
                            marginal_cost = results_dict.get('MarginalCostHour1', {}).get((scen, r, h), 0)
                            elec_energy_prod = sum(value(instance.ElecEnergyProd[g, r, h]) * dt for g in instance.GenTech)
                            mc1_num += marginal_cost * elec_energy_prod
                        results_dict["MarginalCost1"]["data"][(scen, r)] = mc1_num / denom
                    else:
                        results_dict["MarginalCost1"]["data"][(scen, r)] = 0
                else:
                    results_dict["MarginalCost1"]["data"][(scen, r)] = 0


            # ------- Cost Stack -------
            # Ensure 'CostStack' dictionary initialized properly
            results_dict.setdefault("CostStack", {"data": {}, "index_names": ["Scenario", "CostComponent"]})

            # VRECapitalCost
            vre_cost = (
                sum(
                    value(instance.ElecConvCap[ g, r]) *
                    value(instance.ElecConvCapCost[g]) *
                    value(instance.RegGenCostFactor[r, g]) *
                    value(instance.ElecConvCapCostConversion[g])
                    for g in instance.VREGenTech
                    for r in instance.Region
                ) +
                sum(
                    value(instance.FOAKProjCap_Scenario[ scen, g, r]) *
                    value(instance.FOAKProjCapCost[g, r]) *
                    value(instance.ElecConvCapCostConversion[g])
                    for g in instance.VREGenTech
                    for r in instance.Region
                )
            ) / demand_sum
            results_dict["CostStack"]["data"][(scen, "VRECapitalCost")] = vre_cost

            # PeakingCapitalCost
            peaking_capital_cost = (
                sum(
                    value(instance.ElecConvCap[ g, r]) *
                    value(instance.ElecConvCapCost[g]) *
                    value(instance.RegGenCostFactor[r, g]) *
                    value(instance.ElecConvCapCostConversion[g])
                    for g in instance.PeakingGenTech
                    for r in instance.Region
                ) +
                sum(
                    value(instance.FOAKProjCap_Scenario[ scen, g, r]) *
                    value(instance.FOAKProjCapCost[g, r]) *
                    value(instance.ElecConvCapCostConversion[g])
                    for g in instance.PeakingGenTech
                    for r in instance.Region
                )
            ) / demand_sum
            results_dict["CostStack"]["data"][(scen, "PeakingCapitalCost")] = peaking_capital_cost

            # BLFossilCapitalCost
            blfossil_capital_cost = (
                sum(
                    value(instance.ElecConvCap[ g, r]) *
                    value(instance.ElecConvCapCost[g]) *
                    value(instance.RegGenCostFactor[r, g]) *
                    value(instance.ElecConvCapCostConversion[g])
                    for g in instance.BLFossilGenTech
                    for r in instance.Region
                ) +
                sum(
                    value(instance.FOAKProjCap_Scenario[ scen, g, r]) *
                    value(instance.FOAKProjCapCost[g, r]) *
                    value(instance.ElecConvCapCostConversion[g])
                    for g in instance.BLFossilGenTech
                    for r in instance.Region
                )
            ) / demand_sum
            results_dict["CostStack"]["data"][(scen, "BLFossilCapitalCost")] = blfossil_capital_cost

            # NuclearCapitalCost
            nuclear_capital_cost = (
                sum(
                    value(instance.ElecConvCap[ g, r]) *
                    value(instance.ElecConvCapCost[g]) *
                    value(instance.RegGenCostFactor[r, g]) *
                    value(instance.ElecConvCapCostConversion[g])
                    for g in instance.NuclearGenTech
                    for r in instance.Region
                ) +
                sum(
                    value(instance.FOAKProjCap_Scenario[scen, g, r]) *
                    value(instance.FOAKProjCapCost[g, r]) *
                    value(instance.ElecConvCapCostConversion[g])
                    for g in instance.NuclearGenTech
                    for r in instance.Region
                )
            ) / demand_sum
            results_dict["CostStack"]["data"][(scen, "NuclearCapitalCost")] = nuclear_capital_cost

            # StorageCost
            storage_cost = (
                sum(
                    value(instance.ElecStoCap[ s, r]) *
                    (value(instance.ElecStoCapCost[s]) * value(instance.RegStoCostFactor[r, s]) +
                    (value(instance.ElecStoConnectCost[s, r]) / value(instance.Duration_Hrs[s]))) *
                    value(instance.ElecStoCapCostConversion[s])
                    for s in instance.ElecStoTech
                    for r in instance.Region
                ) +
                sum(
                    value(instance.ElecStoFixedOM[s]) / value(instance.Duration_Hrs[s]) *
                    value(instance.ElecStoCap[ s, r])
                    for s in instance.ElecStoTech
                    for r in instance.Region
                )
            ) / demand_sum
            results_dict["CostStack"]["data"][(scen, "StorageCost")] = storage_cost

            # OandMCost (O&M Cost)
            o_and_m_cost = (
                sum(
                    value(instance.ElecConvVariableOM[g]) *
                    value(instance.ElecEnergyProd[ g, r, h]) * dt
                    for g in instance.GenTech
                    for r in instance.Region
                    for h in instance.h  # corrected from 'instance.h'
                ) +
                sum(
                    value(instance.ElecConvFixedOM[g]) *
                    value(instance.ElecConvCap[ g, r])
                    for g in instance.GenTech
                    for r in instance.Region
                ) +
                sum(
                    value(instance.FOAKProjCap_Scenario[scen, g, r]) *
                    value(instance.ElecConvFixedOM[g])
                    for g in instance.GenTech
                    for r in instance.Region
                )
            ) / demand_sum
            results_dict["CostStack"]["data"][(scen, "OandMCost")] = o_and_m_cost

            # IBRCost
            ibr_cost = sum(
                value(instance.ElecConvCap[ g, r]) *
                value(instance.IBRRemediationCost[g]) *
                value(instance.ElecConvCapCostConversion[g])
                for g in instance.VREGenTech
                for r in instance.Region
            ) / demand_sum
            results_dict["CostStack"]["data"][(scen, "IBRCost")] = ibr_cost

            # ConnectCost
            connect_cost = sum(
                value(instance.ElecConvCap[ g, r]) *
                value(instance.ElecConnectCost[g, r]) *
                value(instance.ElecConvCapCostConversion[g])
                for g in instance.GenTech
                for r in instance.Region
            ) / demand_sum
            results_dict["CostStack"]["data"][(scen, "ConnectCost")] = connect_cost

            # FuelCost
            fuel_cost = (
                sum(
                    value(instance.ElecEnergyProd[ g, r, h]) * dt *
                    value(instance.FuelPrice[g]) / value(instance.FuelEfficiency[g]) *
                    value(instance.GJperMWh)
                    for g in instance.FuelGenTech
                    for r in instance.Region
                    for h in instance.h  # corrected from 'instance.h'
                ) +
                sum(
                    value(instance.FuelConnectCost[g]) *
                    value(instance.ElecConvCap[ g, r]) *
                    value(instance.ElecConvCapCostConversion[g])
                    for g in instance.FuelGenTech
                    for r in instance.Region
                )
            ) / demand_sum
            results_dict["CostStack"]["data"][(scen, "FuelCost")] = fuel_cost

            # CCSCost
            ccs_cost = sum(
                value(instance.CarbStoCost[g]) *
                value(instance.ElecEnergyProd[ g, r, h]) * dt
                for g in instance.CCSGenTech
                for r in instance.Region
                for h in instance.h  # corrected from 'instance.h'
            ) / demand_sum
            results_dict["CostStack"]["data"][(scen, "CCSCost")] = ccs_cost

            # REZTranCost
            rez_tran_cost = sum(
                value(instance.REZTxCost[r]) *
                value(instance.ElecConvCap[ g, r]) *
                value(instance.TxCapCostConversion)
                for g in instance.VREGenTech
                for r in instance.Region
            ) / demand_sum
            results_dict["CostStack"]["data"][(scen, "REZTranCost")] = rez_tran_cost

            # OtherTranCost
            other_tran_cost = sum(
                value(instance.TxCap[ r, r_a1]) *
                value(instance.TxCapCost[r, r_a1]) *
                value(instance.TxCapCostConversion)
                for r in instance.Region
                for r_a1 in instance.Region
            ) / demand_sum
            results_dict["CostStack"]["data"][(scen, "OtherTranCost")] = other_tran_cost

            #-------- capacity factors ---------
            results_dict.setdefault("CapacityFactor", {"data": {}, "index_names": ["Scenario", "GenTech"]})
            results_dict.setdefault("CapacityFactorR", {"data": {}, "index_names": ["Scenario", "Region", "GenTech"]})

            # ----- CapacityFactor (aggregated over regions) -----
            for g in instance.GenTech:
                cap_sum = sum(
                    results_dict['RElecConvCapAll'][(scen, g, r)]
                    for r in instance.Region
                )
                if cap_sum > 0:
                    gen_prod = sum(
                        value(instance.ElecEnergyProd[g, r, h]) * dt
                        for r in instance.Region
                        for h in instance.h
                    )
                    results_dict["CapacityFactor"]["data"][(scen, g)] = gen_prod / (cap_sum * 8760)

            # ----- CapacityFactorR (per region) -----
            for r in instance.Region:
                for g in instance.GenTech:
                    cap_val = results_dict['RElecConvCapAll'][(scen, g, r)]
                    if cap_val > 0:
                        gen_prod_r = sum(
                            value(instance.ElecEnergyProd[g, r, h]) * dt
                            for h in instance.h
                        )
                        results_dict["CapacityFactorR"]["data"][(scen, r, g)] = gen_prod_r / (cap_val * 8760)


    except Exception as e:
        error_msg = f"❌ Exception occurred in scenario {scen}: {e}"
        print(error_msg)
        failed_scenarios.append((scen, error_msg))
        continue

############## --------------------- Post-processing and saving results to Excel files ----------------------------#################

print("\n🔚 Scenario Run Summary:")

if failed_scenarios:
    print("❌ The following scenarios failed:")
    for scen, msg in failed_scenarios:
        print(f" - {scen}: {msg}")
else:
    print("✅ All scenarios solved successfully.")

csv_file = os.path.join(output_folder, 'solver_times.csv')

# Save all solver times to CSV
with open(csv_file, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['Scenario', 'SolverTime_seconds'])
    for scen, t in solver_times.items():
        writer.writerow([scen, t])

print(f"\n✅ Solver times saved to {csv_file}")

excel_path = os.path.join(output_folder, "Results.xlsx")
excel_writer = pd.ExcelWriter(excel_path, engine="xlsxwriter")

for varname, varinfo in results_dict.items():
    if isinstance(varinfo, dict) and "data" in varinfo:
        vardata = varinfo["data"]
        index_names = varinfo.get("index_names", [])
    else:
        vardata = varinfo
        index_names = []

    # Auto-fix: ensure index_names matches tuple length
    if vardata:
        first_key = next(iter(vardata))
        if not index_names:
            index_names = [f"Index{i+1}" for i in range(len(first_key))]
        elif len(index_names) != len(first_key):
            print(f"⚠️ Adjusting index_names for '{varname}' to match tuple size")
            index_names = (index_names + 
                        [f"Index{i+1}" for i in range(len(first_key) - len(index_names))])

    if not vardata:
        print(f"⚠️ Warning: No data found for variable '{varname}'. Skipping export.")
        continue

    # Convert dict to DataFrame
    df = pd.DataFrame(
        [list(k) + [v if v is not None else "NA"] for k, v in vardata.items()]
    )

    # Assign column names: all index names + the variable name
    df.columns = index_names + [varname]

    # Save CSV
    csv_path = os.path.join(output_folder, f"{varname}_ALL.csv")
    df.to_csv(csv_path, index=False)
    print(f"✅ Results for '{varname}' exported to {csv_path}")

# Finish Excel export
excel_writer.close()

print(f"\n🕒 Total solver time for all scenarios: {total_solver_time:.2f} seconds")
print(f"📊 All results combined into {excel_path}")


############## --------------------- Program runtime tracking ----------------------------#################

program_end_time = time.time()
total_program_runtime = program_end_time - program_start_time

# Save total program run time to CSV
runtime_csv = os.path.join(output_folder, 'program_runtime.csv')
with open(runtime_csv, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['TotalRuntime_seconds'])
    writer.writerow([total_program_runtime])

print(f" Total program runtime: {total_program_runtime:.2f} seconds")
print(f"✅ Program runtime saved to {runtime_csv}")









