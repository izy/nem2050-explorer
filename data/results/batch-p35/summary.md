# Batch results: batch-p35.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_5_price_350 | NUC | +8,073 | +24.88 | either | pass | 3.3e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_nuc_price_350 | NUC | +10,587 | +32.63 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_375 | NUC | +9,156 | +28.22 | either | pass | 2e-06 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_nuc_price_350 | NUC | +11,083 | +34.16 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_375 | NUC | +8,318 | +25.64 | either | pass | 2.6e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_nuc_price_200 | NUC | +9,116 | +28.09 | either | pass | 4.1e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_nuc_price_316 | NUC | +10,701 | +32.98 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_nuc_price_375 | NUC | +10,808 | +33.31 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_330 | NUC | +7,824 | +24.11 | either | pass | 9.4e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_nuc_price_375 | NUC | +11,298 | +34.82 | either | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 wind_1_3_nuc_price_375 (+34.82%), C19 wind_1_3_nuc_price_350 (+34.16%), C19 wind_1_5_nuc_price_375 (+33.31%)

## Label and change record

**C19 wind_1_5_price_350** (test C19/wind_1_5_price_350, test file d500df82da, model 2df80b0c9e)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +31.4 points, coal −17.6 points, wind −11.1 points, gas −3.5 points, hydrogen +1.7 points, hydro −0.9 points.

**C19 wind_1_5_nuc_price_350** (test C19/wind_1_5_nuc_price_350, test file d500df82da, model 2df80b0c9e)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +22.1 points, coal −17.6 points, wind −10.1 points, nuclear +9.8 points, gas −4.8 points, hydrogen +1.1 points, hydro −0.5 points.

**C19 wind_1_3_price_375** (test C19/wind_1_3_price_375, test file d500df82da, model 2df80b0c9e)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 375 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 375 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +36.3 points, coal −17.6 points, wind −16.5 points, gas −4.0 points, hydrogen +2.6 points, hydro −0.8 points.

**C19 wind_1_3_nuc_price_350** (test C19/wind_1_3_nuc_price_350, test file d500df82da, model 2df80b0c9e)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +23.9 points, coal −17.6 points, wind −15.1 points, nuclear +13.1 points, gas −5.2 points, hydrogen +1.3 points, hydro −0.5 points.

**C19 wind_1_5_price_375** (test C19/wind_1_5_price_375, test file d500df82da, model 2df80b0c9e)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 375 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 375 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +31.8 points, coal −17.6 points, wind −11.3 points, gas −4.4 points, hydrogen +2.3 points, hydro −0.9 points.

**C19 wind_1_3_nuc_price_200** (test C19/wind_1_3_nuc_price_200, test file d500df82da, model 2df80b0c9e)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 200 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 200 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +23.3 points, coal −17.6 points, wind −14.6 points, nuclear +10.1 points, gas −0.8 points, hydro −0.4 points.

**C19 wind_1_3_nuc_price_316** (test C19/wind_1_3_nuc_price_316, test file d500df82da, model 2df80b0c9e)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +23.6 points, coal −17.6 points, wind −14.9 points, nuclear +12.8 points, gas −3.4 points, hydro −0.4 points.

**C19 wind_1_5_nuc_price_375** (test C19/wind_1_5_nuc_price_375, test file d500df82da, model 2df80b0c9e)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 375 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 375 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +22.0 points, coal −17.6 points, wind −10.2 points, nuclear +10.1 points, gas −5.5 points, hydrogen +1.6 points, hydro −0.5 points.

**C19 wind_1_5_price_330** (test C19/wind_1_5_price_330, test file d500df82da, model 2df80b0c9e)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 330 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 330 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +31.1 points, coal −17.6 points, wind −11.0 points, gas −1.6 points, hydro −0.9 points.

**C19 wind_1_3_nuc_price_375** (test C19/wind_1_3_nuc_price_375, test file d500df82da, model 2df80b0c9e)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 375 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 375 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +24.1 points, coal −17.6 points, wind −15.2 points, nuclear +13.2 points, gas −5.8 points, hydrogen +1.8 points, hydro −0.5 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_5_price_350 | -17.58 | -3.51 | +1.72 | -0.87 | +31.35 | -11.11 | +0.00 |
| How fast we can build | wind_1_5_nuc_price_350 | -17.58 | -4.82 | +1.11 | -0.48 | +22.11 | -10.09 | +9.75 |
| How fast we can build | wind_1_3_price_375 | -17.58 | -4.02 | +2.60 | -0.84 | +36.30 | -16.47 | +0.00 |
| How fast we can build | wind_1_3_nuc_price_350 | -17.58 | -5.24 | +1.32 | -0.46 | +23.95 | -15.14 | +13.14 |
| How fast we can build | wind_1_5_price_375 | -17.58 | -4.42 | +2.33 | -0.88 | +31.81 | -11.26 | +0.00 |
| How fast we can build | wind_1_3_nuc_price_200 | -17.58 | -0.85 | +0.00 | -0.37 | +23.33 | -14.63 | +10.09 |
| How fast we can build | wind_1_3_nuc_price_316 | -17.58 | -3.42 | +0.00 | -0.44 | +23.60 | -14.95 | +12.79 |
| How fast we can build | wind_1_5_nuc_price_375 | -17.58 | -5.45 | +1.56 | -0.47 | +21.99 | -10.16 | +10.10 |
| How fast we can build | wind_1_5_price_330 | -17.58 | -1.63 | +0.00 | -0.87 | +31.09 | -11.02 | +0.00 |
| How fast we can build | wind_1_3_nuc_price_375 | -17.58 | -5.85 | +1.80 | -0.48 | +24.05 | -15.18 | +13.24 |
