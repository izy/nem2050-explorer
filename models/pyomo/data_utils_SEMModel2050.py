
from pyomo.environ import *


def build_dataportal(param_data, Region_list, allow_fuel_map_init_list_scen): # a function to build a DataPortal from the cleaned and validated parameter data
    """
    Constructs a Pyomo DataPortal object from cleaned and validated parameter data.

    Args:
        param_data (dict): Dictionary of parameter name to indexed values.
        Region_list (list): List of valid regions.
        RegionD_list (list): List of valid destination regions.
        RegionWithHydro_list (list): List of regions with hydro.

    Returns:
        pyomo.environ.DataPortal: Populated DataPortal object.
    """
    data = DataPortal()
    data['AllowFuelMap'] = allow_fuel_map_init_list_scen

    # Step 1: Define valid sets and parameter-specific settings
    valid_region_set = set(Region_list)
    valid_region_al1_set = set(Region_list)  # Assuming Region_al1 uses the same regions as Region

    # Parameters indexed by two regions (Region, RegionD)
    two_region_indexed_params = ['TxCapCost', 'TxCapExisting']

    # Parameter-specific key types for cleaning
    param_key_types = {
        'RezProf2050': [int, str, str, int],     # (w, VREGenTech, Region, h)
        'DdProf2050': [int, str, int],           # (w, Region, h)
        'HydroInflow': [int, str, int],          # (w, Region, h)
        'PeakDemandW': [int, str],               # (w, Region)
        # Add more if needed
    }

    # Local function to clean up key types
    def clean_indexed_keys(pdata, expected_types):
        cleaned = {}
        skipped = 0
        for key, val in pdata.items():
            try:
                new_key = tuple(typ(k) for k, typ in zip(key, expected_types))
                cleaned[new_key] = val
            except Exception:
                skipped += 1
                continue
        if skipped:
            print(f"⚠️ Skipped {skipped} keys due to type coercion issues.")
        return cleaned

    # Step 2: Populate DataPortal from param_data
    for name, pdata in param_data.items():
        try:
            # 2a: Remove invalid keys for two-region-indexed params
            if name in two_region_indexed_params:
                invalid_keys = [
                    (r, r_a1) for (r, r_a1) in pdata
                    #if r not in valid_region_set or rd not in valid_regionD_set
                    if r not in valid_region_set or r_a1 not in valid_region_al1_set
                ]
                if invalid_keys:
                    print(f"⚠️ Skipping {len(invalid_keys)} invalid {name} keys like: {invalid_keys[:5]}")
                pdata = {
                    (r, r_a1): v for (r, r_a1), v in pdata.items()
                    #if r in valid_region_set and rd in valid_regionD_set
                    if r in valid_region_set and r_a1 in valid_region_al1_set
                }

            # 2b: Clean key types where needed
            if name in param_key_types:
                pdata = clean_indexed_keys(pdata, param_key_types[name])

            # 2c: Add to DataPortal
            if not pdata:
                print(f"⚠️ No valid data found for parameter '{name}', skipping.")
                continue

            first_key = next(iter(pdata))
            if isinstance(first_key, tuple):
                data[name] = {tuple(k): v for k, v in pdata.items()}
            else:
                data[name] = pdata

        except Exception as e:
            print(f"⚠️ Failed to load parameter '{name}': {e}")

    return data