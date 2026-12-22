# Batch results: batch-p31.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_nuc_price_80 | NUC | +6,854 | +21.12 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_nuc_price_70 | NUC | +6,234 | +19.21 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_200 | NUC | +5,787 | +17.83 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2021_nuc_price_70 | NUC | +4,955 | +15.27 | either | pass | 5e-05 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_430 | NUC | +7,477 | +23.04 | either | pass | 0.000274 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_400 | NUC | +10,444 | +32.19 | either | pass | 0.00017 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C01 csiro_price_400 (+32.19%), C20 price_430 (+23.04%), C19 wind_1_3_nuc_price_80 (+21.12%)

## Label and change record

**C19 wind_1_3_nuc_price_80** (test C19/wind_1_3_nuc_price_80, test file 82bb0abfb2, model 9a7e44f3be)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 80 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 80 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +21.5 points, coal −17.6 points, wind −14.1 points, nuclear +6.8 points, gas +3.6 points, hydro −0.3 points.

**C19 wind_1_5_nuc_price_70** (test C19/wind_1_5_nuc_price_70, test file 82bb0abfb2, model 9a7e44f3be)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 70 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 70 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +16.1 points, wind −8.6 points, nuclear +6.9 points, gas +3.4 points, hydro −0.2 points.

**C19 wind_1_5_price_200** (test C19/wind_1_5_price_200, test file 82bb0abfb2, model 9a7e44f3be)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 200 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 200 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +27.5 points, coal −17.6 points, wind −10.3 points, gas +1.0 points, hydro −0.6 points.

**C19 wind_1_5_w2021_nuc_price_70** (test C19/wind_1_5_w2021_nuc_price_70, test file 82bb0abfb2, model 9a7e44f3be)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2021 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 70 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 70 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,477 coefficients changed, in wind and solar output rows (109,216 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.7 points, nuclear +6.5 points, wind −6.4 points, gas +3.3 points, hydro −1.6 points.

**C20 price_430** (test C20/price_430, test file 82bb0abfb2, model 9a7e44f3be)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 430 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 430 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +17.1 points, gas −8.6 points, hydrogen +5.2 points, wind +4.8 points, hydro −0.9 points.

**C01 csiro_price_400** (test C01/csiro_price_400, test file 82bb0abfb2, model 9a7e44f3be)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.1 points, gas −6.6 points, nuclear +5.3 points, hydrogen +2.3 points, wind +2.1 points, hydro −0.7 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_nuc_price_80 | -17.58 | +3.64 | +0.00 | -0.27 | +21.48 | -14.11 | +6.83 |
| How fast we can build | wind_1_5_nuc_price_70 | -17.58 | +3.38 | +0.00 | -0.21 | +16.14 | -8.62 | +6.88 |
| How fast we can build | wind_1_5_price_200 | -17.58 | +0.99 | +0.00 | -0.61 | +27.47 | -10.28 | +0.00 |
| How fast we can build | wind_1_5_w2021_nuc_price_70 | -17.58 | +3.28 | +0.00 | -1.59 | +15.71 | -6.37 | +6.55 |
| A fixed mix, or the cheapest mix | price_430 | -17.58 | -8.60 | +5.17 | -0.89 | +17.15 | +4.75 | +0.00 |
| If the first nuclear plants are built | csiro_price_400 | -17.58 | -6.57 | +2.30 | -0.68 | +15.11 | +2.11 | +5.31 |
