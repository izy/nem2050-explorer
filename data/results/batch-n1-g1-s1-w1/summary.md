# Batch results: batch-n1-g1-s1-w1.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| What a nuclear plant costs to build | low_start_2040 | NUC | +2,382 | +7.34 | either | pass | 0.0 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | low_start_frontier | NUC | +2,331 | +7.19 | either | pass | 0.0 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | low_waste_us | NUC | +2,381 | +7.34 | either | pass | 4.6e-05 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | low_waste_sweden | NUC | +2,765 | +8.52 | either | pass | 4.9e-05 | the answer is the NUC's | yes |
| How many regions the model uses | aggregated | NUC | -1,838 | -5.67 | either | pass | 0.0 | the answer is the NUC's | yes |
| Keeping the grid stable | inertia_secure_new | | | | | | | | not yet solved |
| Keeping the grid stable | inertia_allocation_flywheel | NUC | +3 | +0.01 | up | pass | 0.0 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_waste_us | NUC | +3,733 | +11.51 | either | pass | 5e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_waste_sweden | NUC | +4,085 | +12.59 | either | pass | 5e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C01 csiro_waste_sweden (+12.59%), C01 csiro_waste_us (+11.51%), C02 low_waste_sweden (+8.52%)

## Label and change record

**C02 low_start_2040** (test C02/low_start_2040, test file 81ec8946be, model 2529705de2)

- Label: Nuclear allowed at 6,700 $/kW (the C02 low case), but no new nuclear beyond CSIRO's first plants (2.6 GW) by 2050: GenCost 2023-24 found the earliest deployment would be from 2040, with 4 to 6 years of construction before full operation, and CSIRO builds its first projects one after the other, so only the first plants run by 2050. Expected cost: either.
- Record: capital cost of large-scale nuclear × 0.697 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; new large-scale nuclear, small modular nuclear capped at 0 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.697 of the data's [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 15 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,887 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.06 points.

**C02 low_start_frontier** (test C02/low_start_frontier, test file 81ec8946be, model 2529705de2)

- Label: Nuclear allowed at 6,700 $/kW (the C02 low case), with new nuclear beyond CSIRO's first plants limited to 10.7 GW, so at most 13.3 GW by 2050: the programme Frontier Economics modelled for the Coalition (December 2024), from about 1 GW in 2035-36 to 13.3 GW by 2048-49. Expected cost: either.
- Record: capital cost of large-scale nuclear × 0.697 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; new large-scale nuclear, small modular nuclear capped at 10.7 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.697 of the data's [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 15 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,887 $m a year
- Mix: generation share: nuclear +12.0 points, wind −9.0 points, coal +3.8 points, gas −3.5 points, solar −3.4 points, hydro +0.1 points.

**C02 low_waste_us** (test C02/low_waste_us, test file 81ec8946be, model 2529705de2)

- Label: Nuclear allowed with large-scale plants at 6,700 $/kW (the C02 low case), and nuclear's running cost raised by the US Nuclear Waste Fund fee, $1.56 per MWh, for nuclear waste, which CSIRO counts nothing for. Expected cost: either.
- Record: variable running cost of large-scale nuclear and small modular nuclear × 1.29 [cost scaling]; capital cost of large-scale nuclear × 0.697 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.697 of the data's [forcing a build]
- Built model: costs changed: generating capacity 15 down, hourly generation 131,400 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,887 $m a year
- Mix: generation share: nuclear +11.2 points, wind −8.2 points, coal +3.4 points, solar −3.3 points, gas −3.2 points, hydro +0.07 points.

**C02 low_waste_sweden** (test C02/low_waste_sweden, test file 81ec8946be, model 2529705de2)

- Label: Nuclear allowed with large-scale plants at 6,700 $/kW (the C02 low case), and nuclear's running cost raised by Sweden's fee for a new nuclear programme, $18.76 per MWh, for nuclear waste and decommissioning, which CSIRO counts nothing for. Expected cost: either.
- Record: variable running cost of large-scale nuclear and small modular nuclear × 4.52 [cost scaling]; capital cost of large-scale nuclear × 0.697 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.697 of the data's [forcing a build]
- Built model: costs changed: generating capacity 15 down, hourly generation 131,400 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,887 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.0 points, solar −2.6 points, coal +1.6 points, gas −1.4 points, hydro +0.05 points.

**C10 aggregated** (test C10/aggregated, test file 81ec8946be, model 2529705de2)

- Label: 5 regions instead of 15: each state run as one region, with its demand, wind and solar traces and limits, hydro, storage and links between states pooled. Expected cost: either.
- Record: each state run as one region in place of 15 sub-regions: demand, wind and solar traces and limits, hydro, storage and the links between states pooled by state (structural: 199,284 values in 17 inputs) [swapping data]
- Built model: costs changed: generating capacity 51 up and 38 down, storage capacity 18 up and 63 down, transmission capacity 10 up and 32 down; right-hand sides changed: hourly demand balances 41,712 up and 19,608 down, hydro starting level 3 up and 3 down, hydro storage balances 13,140 up and 13,140 down, ConMaxElecCharPower 30,660 up and 61,320 down, ConMaxElecDischarPower 30,660 up and 61,320 down, ConMaxElecStateOfCharge 30,660 up and 61,320 down, transmission flow limits 43,800 up and 140,160 down, hydro output limits 13,140 up and 13,140 down, resource limits 8 up and 18 down; 1,392,059 coefficients changed, in ConMaxElecStateOfCharge (267,180 rows), ConMaxElecDischarPower (267,180 rows), ConMaxElecCharPower (267,180 rows), hourly output limits (197,100 rows), transmission flow limits (183,960 rows), wind and solar output rows (111,231 rows), reserve margins (4 rows)
- Mix: generation share: gas +6.1 points, coal −5.1 points, solar −3.5 points, wind +2.2 points, hydro +0.3 points.

**C07 inertia_allocation_flywheel** (test C07/inertia_allocation_flywheel, test file 81ec8946be, model 2529705de2)

- Label: Each state must have its share of AEMO's inertia level for the connected grid every period (Tasmania its satisfactory level), from the synchronous plant running there or from flywheels added to synchronous condensers built for system strength, at $170 per MWs a year. Expected cost: up.
- Record: a minimum of inertia in each state every period (NSW 9,600, QLD 10,500, SA 4,300, TAS 3,200, VIC 11,800 MWs), met by synchronous plant or by inertia bought at 170 $ per MWs a year [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 5,015,533 and 3,351,220; columns added: InertiaBuyCost 5, InertiaBought 5; rows added: ConMinInertia 21,900, ConInertiaBuyCost 5
- Mix: the mix barely moves.

**C01 csiro_waste_us** (test C01/csiro_waste_us, test file 81ec8946be, model 2529705de2)

- Label: Nuclear allowed at CSIRO's costs, and nuclear's running cost raised by the US Nuclear Waste Fund fee, $1.56 per MWh, for nuclear waste, which CSIRO counts nothing for. Expected cost: either.
- Record: variable running cost of large-scale nuclear and small modular nuclear × 1.29 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: costs changed: hourly generation 131,400 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.05 points.

**C01 csiro_waste_sweden** (test C01/csiro_waste_sweden, test file 81ec8946be, model 2529705de2)

- Label: Nuclear allowed at CSIRO's costs, and nuclear's running cost raised by Sweden's fee for a new nuclear programme, $18.76 per MWh, for nuclear waste and decommissioning, which CSIRO counts nothing for. Expected cost: either.
- Record: variable running cost of large-scale nuclear and small modular nuclear × 4.52 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: costs changed: hourly generation 131,400 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.0 points, solar −2.6 points, coal +1.6 points, gas −1.4 points, hydro +0.05 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| What a nuclear plant costs to build | low_start_2040 | +1.60 | -1.46 | +0.00 | +0.06 | -2.59 | -5.07 | +7.46 |
| What a nuclear plant costs to build | low_start_frontier | +3.79 | -3.55 | +0.00 | +0.12 | -3.35 | -9.01 | +12.00 |
| What a nuclear plant costs to build | low_waste_us | +3.41 | -3.17 | +0.00 | +0.07 | -3.27 | -8.21 | +11.16 |
| What a nuclear plant costs to build | low_waste_sweden | +1.58 | -1.45 | +0.00 | +0.05 | -2.62 | -5.01 | +7.45 |
| How many regions the model uses | aggregated | -5.11 | +6.12 | +0.00 | +0.28 | -3.49 | +2.20 | +0.00 |
| Keeping the grid stable | inertia_allocation_flywheel | +0.00 | -0.00 | +0.00 | -0.00 | +0.00 | +0.00 | +0.00 |
| If the first nuclear plants are built | csiro_waste_us | +1.60 | -1.46 | +0.00 | +0.05 | -2.59 | -5.06 | +7.46 |
| If the first nuclear plants are built | csiro_waste_sweden | +1.58 | -1.45 | +0.00 | +0.05 | -2.62 | -5.01 | +7.45 |
