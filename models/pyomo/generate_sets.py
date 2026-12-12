# generate_sets.py

def generate_HMap(hhr_max):
    """Generate HMap: maps each half-hour interval to its corresponding hour."""
    HMap = []
    for hhr in range(1, hhr_max + 1):
        h = (hhr - 1) // 2 + 1
        HMap.append((hhr, h))
    return HMap


def generate_RMap():
    """Generate RMap: maps 15 regions to 5 state regions."""
    mapping = {
        'NQ': 'QLD', 'CQ': 'QLD', 'SQ': 'QLD', 'GG': 'QLD',
        'NNSW': 'NSW', 'CNSW': 'NSW', 'SNSW': 'NSW', 'SNW': 'NSW',
        'NSA': 'SA', 'CSA': 'SA', 'SESA': 'SA',
        'WNV': 'VIC', 'MEL': 'VIC', 'SEV': 'VIC',
        'TAS': 'TAS'
    }
    return [(region, state) for region, state in mapping.items()]

def generate_AllowGen(region_list):
    """Allow all regions for generation."""
    return list(region_list)

def generate_AllowFuelMap(fuel_gen_tech, region_list):
    """Allow all fuel technologies in all regions."""
    return [(tech, region) for tech in fuel_gen_tech for region in region_list]

def generate_AllowFuelMap5(fuel_gen_tech, region5_list):
    """Allow all fuel technologies in all 5 regions."""
    return [(tech, region) for tech in fuel_gen_tech for region in region5_list]

def generate_TxAllowedSet(region_list, region_demand_list):
    """Allow transmission between all region pairs."""
    return [(r1, r2) for r1 in region_list for r2 in region_demand_list]

def generate_VREAllowedSet(vre_gen_tech, region_list):
    """Allow all VRE technologies in all regions."""
    return [(tech, region) for tech in vre_gen_tech for region in region_list]

def generate_StoAllowedSet(region_list, elec_sto_tech):
    """Allow all storage technologies in all regions."""
    return [(region, tech) for region in region_list for tech in elec_sto_tech]

