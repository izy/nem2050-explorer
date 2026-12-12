# SEM cost inputs, and how to change them by hand

Where six cost inputs sit in CSIRO's Simple Electricity Model (SEM), how each enters the objective, and how to change it in CSIRO's GAMS 2026-27 model, in our Pyomo port ([models/pyomo](../models/pyomo/README.md)) and in CSIRO's July 2026 Pyomo model. The last section proposes a life-extension option for existing black coal.

This comes from reading CSIRO's published files. We have not asked CSIRO about any of it.

**Files read** (SEM v5, DOI [10.25919/kqv8-7m04](https://doi.org/10.25919/kqv8-7m04)):

| Short name | Path in the collection |
| --- | --- |
| GAMS model | `GenCost2026-27_Model/2050Model_GenCost20261208/SEModel2050GenCost.gms` |
| GAMS data | `GenCost2026-27_Model/2050Model_GenCost20261208/Data/DataUpLoad2050.gdx` |
| GAMS loader | `GenCost2026-27_Model/2050DataPreparartion_GenCost20261208/LoadData2050.gms` |
| Workbook | `GenCost2026-27_Model/2050DataPreparartion_GenCost20261208/Data/ParameterData2050.xlsx` |
| Pyomo model | `2050Model_20260715/Pyomo/SEModel2050_pyomo.py` and `Objective_constraint_rules.py` |
| Pyomo data | `2050Model_20260715/Pyomo/Data/DataUpload2050_Python.pkl` |
| Pyomo loader | `2050DataPreparation_20260715/Pyomo/LoadData2050_Python.py` |

## How capital costs are annualised

SEM models one year, 2050. Every capital cost is turned into an annual cost with one factor per technology:

```latex
\text{conversion} = (1+r)^{b} \times \frac{r(1+r)^{L}}{(1+r)^{L}-1}
```

Here r is the discount rate (`DiscountRate`, 0.07, sheet `Scalarlist!E8`), b is the construction period in years (interest during construction) and L is the economic life in years. `LoadData2050.gms` (lines 483–485) works these out once and stores them in the GDX as `ElecConvCapCostConversion`, `ElecStoCapCostConversion` and `TxCapCostConversion`. The model never recomputes them, so **changing `DiscountRate`, a life or a build time in the model file has no effect unless the conversion factors are recomputed too**. The Pyomo pickle stores precomputed factors in the same way.

| Technology | Life (years) | Build (years) | Conversion factor |
| --- | --- | --- | --- |
| Black coal (`USCBlack`) | 30 | 2 | 0.09226 |
| Onshore wind (`WindOn`) | 25 | 1 | 0.09182 |
| Large-scale solar (`SolLargePV`) | 30 | 0.5 | 0.08336 |
| Batteries, 2 / 4 / 8 hours | 20 | 1 / 1.15 / 1.31 | 0.1010 / 0.1021 / 0.1031 |
| Pumped hydro, 10 hours | 40 | 3.5 | 0.0951 |
| Transmission (new links and REZ) | 50 | 2 | 0.08296 |

Fixed O&M is already annual and is not annualised.

## The six inputs

Workbook values are the 2050 column of each sheet. "Objective term" quotes `SEModel2050GenCost.gms` lines 307–317.

| Input | Parameter | Workbook source (2050) | Units: workbook → model | 2026-27 value | How it enters the objective |
| --- | --- | --- | --- | --- | --- |
| Coal capex | `ElecConvCapCost('USCBlack')` | `GenCapitalCost-GloNZEpost2050!AE6` | $/kW → $/MW (×1000 in loader) | 5,755 $/kW | `ElecConvCap × (capex × RegGenCostFactor + ElecConnectCost + IBR) × conversion`, plus `FuelConnectCost × ElecConvCap × conversion` (33,979 $/MW) and `ElecConvFixedOM × ElecConvCap` (64.85 $/kW/yr). Capex alone is 531 $/kW/yr |
| Wind capex | `ElecConvCapCost('WindOn')` | `GenCapitalCost-GloNZEpost2050!AE20` | $/kW → $/MW | 2,286 $/kW | As coal, with regional factor 1.01–1.12, grid connection 142–345 $/kW and IBR remediation 60.5 $/kW; plus REZ transmission (below); FOM 29 $/kW/yr. Capex alone is 210 $/kW/yr |
| Solar capex | `ElecConvCapCost('SolLargePV')` | `GenCapitalCost-GloNZEpost2050!AE17` | $/kW → $/MW | 949 $/kW | As wind, regional factor 0.94–1.17; FOM 12 $/kW/yr. Capex alone is 79 $/kW/yr |
| Coal fuel | `FuelPrice('USCBlack')`, set per scenario from `FuelPriceS` | `FuelCost_average!AD7` | $/GJ | 3.687 in the data; 4.4 in the ten `SF` scenarios (line 261) | `ElecEnergyProd × dt × FuelPrice / FuelEfficiency × 3.6`. At 42.12% efficiency, 1 $/GJ = 8.55 $/MWh |
| New transmission | `TxCapCost(Region,Region_al)` and `REZTxCost(Region)` | `TxCost15Region!AC7:AC38` ($/MW per link); `REZTxCost!D6:D20` ($/kW) | link cost halved in the loader (line 488) because the model builds both directions; REZ ×1000 | e.g. NQ–CQ 1.83 m$/MW before halving | `TxCap × TxCapCost × TxCapCostConversion` for links; `REZTxCost × new VRE capacity × TxCapCostConversion` for REZs. Existing links (`TxCapExisting`) are free |
| Storage | `ElecStoCapCost(ElecStoTech)` | `StoCapitalCost-GloNZEpost2050!AD8:AD13` | $/kWh → $/MWh | batteries 311 / 216 / 167 $/kWh (2 / 4 / 8 h); pumped hydro 328 / 196 / 128 $/kWh (10 / 24 / 48 h) | `ElecStoCap(MWh) × (capex × RegStoCostFactor + ElecStoConnectCost / Duration) × conversion`, plus `ElecStoFixedOM / Duration × ElecStoCap` (FOM in $/MW/yr) |

Points to know:

- **Coal has no regional cost factor.** `LCF_GenTech` says coal is to take CCGT values, but its range (`C6:E80`) has no coal rows, so the loader's rule "zero becomes 1" (line 490) sets coal's factor to 1 in every region. CCGT's factors in the coal regions run from 0.99 to 1.07.
- **Coal fuel price has three values.** The data holds 3.687 $/GJ (the mean of GenCost's low 2.99 and high 4.38). The model solves the ten `SF` scenarios at 4.4 (GenCost's high value, line 261). The user guide (section 2.2) says $4/GJ. The cost report prices coal at 3.687 for every scenario, because it runs after the loop. See [assumptions register A1](assumptions-register.md) and [data/targets/README.md](../data/targets/README.md#what-we-assumed).
- **The Pyomo data are the 2025-26 inputs.** The July 2026 pickle has coal 5,993, wind 2,213 and solar 873 $/kW, batteries 320 / 229 / 180 and pumped hydro 393 / 235 / 153 $/kWh, one transmission loss factor (0.10), `MaxAvailability` 0.9 for coal and CCGT, and CCGT minimum stable generation 0.46 (0.40 in 2026-27). Transmission, REZ, connection, FOM, life and build inputs are the same in both workbooks.

## Changing an input by hand

### GAMS (2026-27 model)

**Quick route: override after loading.** Add lines after line 219 (`MaxAvailability('CCGTgas')=0.47;`), before the sets are derived on lines 241–243. GDX values are already in model units ($/MW, $/MWh), and `TxCapCost` is already halved.

```
* Capex (model units are $/MW)
ElecConvCapCost('USCBlack')   = 6500e3;
ElecConvCapCost('WindOn')     = 2286e3 * 0.9;
ElecConvCapCost('SolLargePV') = 949e3 * 1.2;
* Storage ($/MWh)
ElecStoCapCost('BattStor04')  = 216e3 * 0.8;
* Transmission: scale every link and every REZ
TxCapCost(Region,Region_al)   = 1.5 * TxCapCost(Region,Region_al);
REZTxCost(Region)             = 1.5 * REZTxCost(Region);
```

For coal fuel, edit line 261, not `FuelPrice`, because the loop copies `FuelPriceS` into `FuelPrice` before each solve (line 420):

```
FuelPriceS(S,'USCBlack') = 4.0;
```

Setting the price for all of `S`, not only `SF`, also makes the cost report use the price the scenarios were solved at.

If you change a life, a build time or the discount rate, recompute the factors after the change:

```
ElecConvCapCostConversion(GenTech) = (1+DiscountRate)**ElecConvConstructPeriod_Yrs(GenTech)
   * DiscountRate*(1+DiscountRate)**ElecConvEconomicLife_Yrs(GenTech)
   / ((1+DiscountRate)**ElecConvEconomicLife_Yrs(GenTech) - 1);
```

Do the same for `ElecStoCapCostConversion` (storage) and `TxCapCostConversion`, which needs `TxEconomicLife_Yrs` and `TxConstructPeriod_Yrs`.

**Sourced route: edit the workbook and rebuild the GDX.** Change the 2050 cell in `ParameterData2050.xlsx` and re-run `LoadData2050.gms`. It needs the full data folder (about 3.3 GB of profiles), GAMS Connect to read Excel, and the unit conversions above (enter $/kW and $/kWh in the workbook). This route recomputes the conversion factors.

### Pyomo (our port, `models/pyomo`)

The port reads `DataUpLoad2050.gdx` directly (`inputs.load_gdx`), so it starts from the same 2026-27 numbers as the GAMS model. To change an input, edit `param_data` in `models/pyomo/run_sem.py` after line 233 (`sv, param_data, prov = inputs.load_gdx(args.gdx)`). Units and keys are as in the GDX: $/MW and $/MWh, set elements as strings, `TxCapCost` keyed by `(region, region)` and already halved.

```python
param_data['ElecConvCapCost']['USCBlack'] = 6_500_000      # $/MW
param_data['ElecStoCapCost']['BattStor04'] = 216_000 * 0.8 # $/MWh
param_data['TxCapCost'] = {k: 1.5 * v for k, v in param_data['TxCapCost'].items()}
```

The coal price for the ten `SF` scenarios is `SF_COAL_PRICE` in `SEModel2050GenCost_pyomo.py` (line 95). The other three scenarios use `param_data['FuelPrice']['USCBlack']`, so set both to change the price everywhere. Life, build time and discount rate need the conversion factors recomputed, as in GAMS.

Record every such change in the run record and the assumptions register, as with any input.

### Pyomo (CSIRO's July 2026 model)

**Quick route: edit `param_data` after loading.** Add lines after line 227 (`scalar_values, param_data = load_param_data(...)`). Every scenario's instance is built from `param_data`, so the edits reach every solve.

```python
param_data['ElecConvCapCost']['USCBlack'] = 5_755_000      # $/MW
param_data['ElecConvCapCost']['WindOn'] = 2_286_000
param_data['ElecConvCapCost']['SolLargePV'] = 949_000
param_data['ElecStoCapCost']['BattStor04'] = 216_000       # $/MWh
param_data['FuelPrice']['USCBlack'] = 4.4                  # $/GJ, every scenario
param_data['TxCapCost'] = {k: 1.5 * v for k, v in param_data['TxCapCost'].items()}
param_data['REZTxCost'] = {k: 1.5 * v for k, v in param_data['REZTxCost'].items()}
```

Life, build time and discount rate follow the same rule as in GAMS: recompute `param_data['ElecConvCapCostConversion']`, `param_data['ElecStoCapCostConversion']` and `scalar_values['TxCapCostConversion']`. The builder functions are in `LoadData2050_Python.py` (lines 1583–1648).

**Sourced route: rebuild the pickle.** `LoadData2050_Python.py` reads the workbook, but it imports the GAMS Python API to read the GDX profiles, so it needs a GAMS installation. It also reads only `scal1` to `scal7` under their 2025-26 names. Pointed at the 2026-27 workbook, it would store `ImportElecTxLossFactor` as `ElecTxLossFactor` and drop `HomeElecTxLossFactor` (`scal8`). CSIRO's GAMS loader also leaves `scal8` out ([assumptions register A2](assumptions-register.md)). Our port avoids this loader by reading the GDX.

## Existing coal, and a life-extension option

### How coal is modelled now

The 2026-27 model has **no existing coal**. SEM rebuilds the 2050 system from scratch, apart from existing and committed hydro, pumped hydro (including Snowy 2.0), customer batteries and transmission (July 2026 user guide, "Existing capacity"; GenCost 2026-27 draft, section 5.5.3). The code shows this:

- `ElecConvCapExisting` is set only from first-of-a-kind project capacity (line 416), and the 2026-27 scenarios set all of that to zero (line 238). No coal, gas, wind or solar capacity exists in 2050.
- There is no retirement schedule, because there is no existing fleet to retire.
- All coal in the results is new `USCBlack`: 5,755 $/kW over 30 years, FOM 64.85 $/kW/yr, VOM 4.68 $/MWh, 42.12% efficiency, minimum stable generation 0.3. It can be built in NQ, CQ, SQ, NNSW, CNSW, SNSW and SNW (`FuelAllowedSet15`).
- The 0.64 cap (line 218) replaces the workbook's 0.9. `ConMaxAnnFuelElecProd` applies it to each technology in each region: generation is at most 0.64 × capacity × 8,760 hours.

CSIRO gives two views of this framing. The July 2026 user guide calls it "somewhat reasonable", because most capacity that exists today will have retired by 2050. The GenCost 2026-27 draft (section 5.5.3, footnotes 28 and 29) says it overstates 2050 costs, because some existing capacity would still be operating, and calls the estimates an upper bound.

### Proposal: a separate life-extended coal technology, off by default

Add one technology, `BlackCoalLE`: existing black coal units that pay a refurbishment cost to run through 2050. The model may choose any amount up to the capacity still standing in each region. New-build `USCBlack` stays as it is.

**Data** (each value is a row in the assumptions register, with a source):

| Parameter | Meaning | Candidate source |
| --- | --- | --- |
| `LECapMax(Region)` | Existing black coal capacity eligible for extension, MW | AEMO IASR existing generator data and expected closure years, mapped to SEM's 15 regions |
| `ElecConvCapCost('BlackCoalLE')` | Refurbishment capex, $/MW | Not in GenCost. Sweep it, from low to the new-build cost, and report where it breaks even |
| `ElecConvEconomicLife_Yrs`, `ElecConvConstructPeriod_Yrs` | Extension life; outage years for interest during construction | Sweep, for example 10, 15 and 20 years with a 1-year build |
| `ElecConvFixedOM`, `ElecConvVariableOM`, `FuelEfficiency`, `MinStableGen` | Existing-unit performance | AEMO IASR existing generator data |
| `FuelPrice('BlackCoalLE')` | Existing-site coal price, $/GJ | AEMO IASR existing generator coal prices. GenCost notes these are below new-build prices (draft, appendix notes on coal prices) |
| `MaxAvailability('BlackCoalLE')` | Annual capacity factor cap | 0.64, the same as new coal |

Set these to zero for `BlackCoalLE`: `ElecConnectCost`, `FuelConnectCost`, `IBRRemediationCost` and `CaptureRate`, because the units are already connected. Set `RegGenCostFactor` to 1 explicitly: the "zero becomes 1" rule runs in the loader, not the model. Copy `FuelEmissionFactor` from `USCBlack`.

**Code changes** (GAMS line numbers; in our Pyomo port the technology lists and `scenario_param_data` are in `models/pyomo/SEModel2050GenCost_pyomo.py`):

1. Add `BlackCoalLE` to `GenTech`, `FuelGenTech`, `FossilGenTech`, `BLFossilGenTech` and `EmissGenTech`. `FossilGenTech` is what puts it in the fossil-share constraints (`ConMaxFossil`, `ConMinFossil`) and the emissions report.
2. Assign its data after line 219, and compute its own `ElecConvCapCostConversion` with the formula above.
3. Allow it where it can run: `FuelAllowed_Scenario(S,'BlackCoalLE',Region) = 1$LECapMax(Region);` after line 238. The loop builds `AllowFuelMap` from this (lines 413 and 417).
4. Add `ConMaxLE(Region).. ElecConvCap('BlackCoalLE',Region) =l= LECapMax(Region);` and include it in `Model SEM1`.
5. Do not use `ElecConvCapExisting` for this. The loop overwrites it each scenario (line 416), and capacity entered there would carry no cost.
6. In `scripts/sem_results.py`, report `BlackCoalLE` as its own row and add it to black coal totals.

Annualised capex per 1,000 $/kW of refurbishment, at 7% with a 1-year build, is 261, 152, 117 and 101 $/kW/yr for 5, 10, 15 and 20 years of extra life. New coal's capex is 531 $/kW/yr. On capex alone, before O&M, efficiency and fuel price differences, extension costs the same as new build at about 2,030, 3,490, 4,520 and 5,260 $/kW for those lives.

**Keeping the base-case match.** The change is a variant patch (V1), separate from the reference-run patches, applied only in variant runs and never in reference runs. With `LECapMax` at zero everywhere, the new capacity and its generation are fixed at zero, so the optimum is unchanged. Confirm this once: run `Ren70` and one coal-heavy scenario with V1 and `LECapMax = 0`, and check that the objective matches the reference run within 1e-6 relative and that every row of the comparison tables is unchanged.

**Framing.** This option departs from CSIRO's no-existing-fleet framing, so it belongs in the register as a variant, run both ways. The same logic applies to existing wind and solar, which CSIRO notes would partly still operate in 2050 (draft footnote 28). A fair test of "existing fleet" carries over both.

## Attribution

SEM: Graham, Paul; Foster, James; Mediwaththe, Chathurika; Green, David; & Brinsmead, Thomas (2025): Simple Electricity Model. v5. CSIRO. Data Collection. https://doi.org/10.25919/kqv8-7m04. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). GenCost 2026-27 Consultation Draft, CSIRO, December 2026.
