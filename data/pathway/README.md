# The pathway's steps (test C19)

`pathway-2035.json.gz` holds what the pathway's first step changes in CSIRO's model
(models/pyomo/pathway.py says how each part is used), and `pathway-2035.json` is its manifest with
its SHA-256, which the model checks when it loads the file. `scripts/build_pathway.py` rebuilds the
same data from the two sources below (the compressed bytes can differ between zlib versions).

What it holds:

- CSIRO's own 2035 costs: build costs of plant, storage and transmission, fuel prices and the
  inverter-based remediation cost, read from ParameterData2050.xlsx the way LoadData2050.gms reads
  2050 (the same reading rebuilds CSIRO's 2050 figures exactly).
- Today's power stations still open in 2034-35, by technology and sub-region: each existing,
  committed and anticipated unit in AEMO's workbook whose expected closure year is after 2035.
  Hydro, pumped hydro and one 32 MW biomass unit are left out, because CSIRO's data already hold
  the hydro schemes and the committed pumped hydro.
- Brown coal's figures for the slot it takes in the model (Loy Yang B, 1,160 MW): heat rate and
  running cost from the units' rows, AEMO's Step Change coal price for 2034-35, and the emissions
  intensity in AEMO's emissions sheet (Clean Energy Regulator, 2023-24).
- How much customer batteries in virtual power plants grow from 2034-35 to 2049-50 in each
  sub-region (AEMO's aggregated embedded storage forecast, Step Change), to scale CSIRO's 2050
  figure back to 2035.

The two renewable shares the step runs at:

- **82% national target.** The target counts rooftop solar; CSIRO's model counts only large-scale
  generation. AEMO's Step Change rooftop solar for 2034-35 is 49.12 TWh and the model's 2035
  large-scale generation 221.04 TWh, so 82% of the whole is
  (0.82 × (221.04 + 49.12) − 49.12) / 221.04 = 78.0% from large-scale plants.
- **Straight line from 2025 to Renewable 70%.** 2025's large-scale share is from AEMO's 5-minute
  output of every NEM generating unit, July 2024 to June 2025, as stored for the data site
  (data/aemo/queries/output_by_fuel_2024_25.sql): wind 31.12 TWh, large-scale solar 16.89, hydro
  14.57 and bioenergy 0.47, against black coal 86.07, brown coal 30.48 and gas and oil 10.77, so
  33.1% (batteries left out; 32.9% to 33.5% whichever way the 1.17 TWh from units the registration
  list does not match is counted). A straight line to 70% in 2050 gives
  33.1 + (70 − 33.1) × 10 / 25 = 47.9% in 2035.

The 2050 step:

- `pathway-2050.json.gz`: today's power stations still open in 2049-50, the same way (no brown coal
  is still open then; costs are CSIRO's own 2050 figures, so none are stored).
- `carry-<2035 case>.json`: what that 2035 run built (plant by technology and sub-region, storage,
  new lines) and what those builds cost each year at the 2035 step's prices, written by
  `scripts/build_carry.py` from the run's quantities, which fails unless the 2035 solve's own capital
  lines are rebuilt to within 1e-6. Every life in CSIRO's data is 20 years or more, so all of it
  still stands in 2050.

Sources:

- Graham, P., Foster, J., Mediwaththe, C., Green, D. and Brinsmead, T. (2025): Simple Electricity
  Model, v5, CSIRO data collection, https://doi.org/10.25919/kqv8-7m04 (CC BY 4.0):
  ParameterData2050.xlsx and DataUpLoad2050.gdx.
- AEMO, 2025-26 Inputs, Assumptions and Scenarios workbook (published 28 August 2025;
  data/aemo/iasr2025-workbook.csv lists the file and its SHA-256). AEMO material, used under
  AEMO's copyright permission with AEMO as its author. The workbook itself is not stored here.
- AEMO, DISPATCH_UNIT_SCADA, DUALLOC and GENUNITS (NEMWEB), for 2025's share.
