# Batch results: batch-p33.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_nuc_price_25 | NUC | +5,228 | +16.11 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_nuc_price_25 | NUC | +4,956 | +15.27 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_400 | NUC | +9,345 | +28.80 | either | pass | 2.1e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_400 | NUC | +8,501 | +26.20 | either | pass | 3.9e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_nuc_price_400 | NUC | +11,462 | +35.33 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_nuc_price_400 | NUC | +10,980 | +33.84 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_517 | NUC | +9,544 | +29.41 | either | pass | 6e-06 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_517 | NUC | +8,715 | +26.86 | either | pass | 4e-06 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_nuc_price_517 | NUC | +11,831 | +36.46 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_nuc_price_517 | NUC | +11,325 | +34.90 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_316 | NUC | +8,420 | +25.95 | either | pass | 1.9e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_316 | NUC | +7,630 | +23.51 | either | pass | 3.9e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_nuc_price_250 | NUC | +9,852 | +30.36 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_nuc_price_250 | NUC | +9,372 | +28.88 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_200 | NUC | +6,443 | +19.86 | either | pass | 3.2e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_nuc_price_60 | NUC | +6,402 | +19.73 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_nuc_price_316 | NUC | +10,209 | +31.46 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_350 | NUC | +8,896 | +27.42 | either | pass | 8e-06 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 wind_1_3_nuc_price_517 (+36.46%), C19 wind_1_3_nuc_price_400 (+35.33%), C19 wind_1_5_nuc_price_517 (+34.90%)

## Label and change record

**C19 wind_1_3_nuc_price_25** (test C19/wind_1_3_nuc_price_25, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 25 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 25 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: wind −13.3 points, solar +11.8 points, nuclear +7.2 points, coal −6.2 points, gas +0.5 points, hydro −0.1 points.

**C19 wind_1_5_nuc_price_25** (test C19/wind_1_5_nuc_price_25, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 25 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 25 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −8.6 points, solar +8.4 points, wind −7.9 points, nuclear +7.3 points, gas +0.9 points, hydro −0.07 points.

**C19 wind_1_3_price_400** (test C19/wind_1_3_price_400, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +36.5 points, coal −17.6 points, wind −16.4 points, gas −7.8 points, hydrogen +6.3 points, hydro −0.9 points.

**C19 wind_1_5_price_400** (test C19/wind_1_5_price_400, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +32.0 points, coal −17.6 points, wind −11.3 points, gas −7.4 points, hydrogen +5.2 points, hydro −0.9 points.

**C19 wind_1_3_nuc_price_400** (test C19/wind_1_3_nuc_price_400, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +24.1 points, coal −17.6 points, wind −15.2 points, nuclear +13.3 points, gas −7.5 points, hydrogen +3.5 points, hydro −0.5 points.

**C19 wind_1_5_nuc_price_400** (test C19/wind_1_5_nuc_price_400, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +21.8 points, coal −17.6 points, nuclear +10.3 points, wind −10.1 points, gas −7.3 points, hydrogen +3.4 points, hydro −0.5 points.

**C19 wind_1_3_price_517** (test C19/wind_1_3_price_517, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +36.2 points, coal −17.6 points, wind −16.4 points, gas −9.2 points, hydrogen +7.9 points, hydro −0.9 points.

**C19 wind_1_5_price_517** (test C19/wind_1_5_price_517, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +31.8 points, coal −17.6 points, wind −11.2 points, gas −9.2 points, hydrogen +7.1 points, hydro −0.8 points.

**C19 wind_1_3_nuc_price_517** (test C19/wind_1_3_nuc_price_517, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +25.6 points, coal −17.6 points, wind −15.3 points, nuclear +11.6 points, gas −9.2 points, hydrogen +5.4 points, hydro −0.5 points.

**C19 wind_1_5_nuc_price_517** (test C19/wind_1_5_nuc_price_517, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +23.8 points, coal −17.6 points, wind −10.3 points, gas −9.2 points, nuclear +8.3 points, hydrogen +5.5 points, hydro −0.5 points.

**C19 wind_1_3_price_316** (test C19/wind_1_3_price_316, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +35.4 points, coal −17.6 points, wind −16.2 points, hydro −0.8 points, gas −0.8 points.

**C19 wind_1_5_price_316** (test C19/wind_1_5_price_316, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +30.9 points, coal −17.6 points, wind −11.0 points, gas −1.4 points, hydro −0.9 points.

**C19 wind_1_3_nuc_price_250** (test C19/wind_1_3_nuc_price_250, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 250 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 250 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +23.5 points, coal −17.6 points, wind −14.8 points, nuclear +11.5 points, gas −2.2 points, hydro −0.4 points.

**C19 wind_1_5_nuc_price_250** (test C19/wind_1_5_nuc_price_250, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 250 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 250 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +21.6 points, coal −17.6 points, wind −9.7 points, nuclear +8.2 points, gas −2.1 points, hydro −0.4 points.

**C19 wind_1_3_price_200** (test C19/wind_1_3_price_200, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 200 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 200 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +31.9 points, coal −17.6 points, wind −15.4 points, gas +1.8 points, hydro −0.7 points.

**C19 wind_1_3_nuc_price_60** (test C19/wind_1_3_nuc_price_60, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 60 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 60 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +19.8 points, coal −16.6 points, wind −13.9 points, nuclear +7.0 points, gas +3.9 points, hydro −0.2 points.

**C19 wind_1_5_nuc_price_316** (test C19/wind_1_5_nuc_price_316, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +21.8 points, coal −17.6 points, wind −9.9 points, nuclear +9.4 points, gas −3.2 points, hydro −0.4 points.

**C19 wind_1_3_price_350** (test C19/wind_1_3_price_350, test file a87755b31c, model d3df0549fe)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +36.0 points, coal −17.6 points, wind −16.4 points, gas −3.2 points, hydrogen +1.9 points, hydro −0.9 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_nuc_price_25 | -6.16 | +0.47 | +0.00 | -0.10 | +11.82 | -13.28 | +7.25 |
| How fast we can build | wind_1_5_nuc_price_25 | -8.60 | +0.92 | +0.00 | -0.07 | +8.39 | -7.92 | +7.28 |
| How fast we can build | wind_1_3_price_400 | -17.58 | -7.82 | +6.30 | -0.93 | +36.46 | -16.43 | +0.00 |
| How fast we can build | wind_1_5_price_400 | -17.58 | -7.38 | +5.19 | -0.88 | +32.01 | -11.35 | +0.00 |
| How fast we can build | wind_1_3_nuc_price_400 | -17.58 | -7.54 | +3.46 | -0.46 | +24.05 | -15.21 | +13.28 |
| How fast we can build | wind_1_5_nuc_price_400 | -17.58 | -7.28 | +3.35 | -0.50 | +21.82 | -10.07 | +10.27 |
| How fast we can build | wind_1_3_price_517 | -17.58 | -9.25 | +7.86 | -0.89 | +36.24 | -16.39 | +0.00 |
| How fast we can build | wind_1_5_price_517 | -17.58 | -9.16 | +7.06 | -0.84 | +31.77 | -11.25 | +0.00 |
| How fast we can build | wind_1_3_nuc_price_517 | -17.58 | -9.22 | +5.37 | -0.48 | +25.57 | -15.27 | +11.61 |
| How fast we can build | wind_1_5_nuc_price_517 | -17.58 | -9.17 | +5.53 | -0.54 | +23.76 | -10.29 | +8.29 |
| How fast we can build | wind_1_3_price_316 | -17.58 | -0.76 | +0.00 | -0.85 | +35.36 | -16.17 | +0.00 |
| How fast we can build | wind_1_5_price_316 | -17.58 | -1.45 | +0.00 | -0.88 | +30.86 | -10.96 | +0.00 |
| How fast we can build | wind_1_3_nuc_price_250 | -17.58 | -2.21 | +0.00 | -0.38 | +23.49 | -14.80 | +11.47 |
| How fast we can build | wind_1_5_nuc_price_250 | -17.58 | -2.10 | +0.00 | -0.43 | +21.63 | -9.71 | +8.18 |
| How fast we can build | wind_1_3_price_200 | -17.58 | +1.77 | +0.00 | -0.70 | +31.90 | -15.39 | +0.00 |
| How fast we can build | wind_1_3_nuc_price_60 | -16.57 | +3.91 | +0.00 | -0.23 | +19.81 | -13.88 | +6.96 |
| How fast we can build | wind_1_5_nuc_price_316 | -17.58 | -3.25 | +0.00 | -0.43 | +21.76 | -9.95 | +9.45 |
| How fast we can build | wind_1_3_price_350 | -17.58 | -3.17 | +1.95 | -0.88 | +36.03 | -16.35 | +0.00 |
