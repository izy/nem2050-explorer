# Batch results: batch-p19.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_w2019 | NUC | -1,661 | -5.12 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2015 | NUC | -918 | -2.83 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_nuc_price_50 | NUC | +6,124 | +18.87 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_nuc_price_150 | | | | | | | | not yet solved |
| How fast we can build | wind_1_5_nuc_price_50 | NUC | +5,768 | +17.78 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_nuc_price_150 | | | | | | | | not yet solved |
| How fast we can build | wind_1_3_nuc_price_100 | NUC | +7,283 | +22.44 | either | pass | 0.0 | the answer is the NUC's | yes |
| Which year's weather | 2019_nuc | NUC | +2,267 | +6.99 | either | pass | 4.2e-05 | the answer is the NUC's | yes |
| Which year's weather | 2015_nuc_r5 | NUC | -2,854 | -8.80 | either | pass | 3.2e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 wind_1_3_nuc_price_100 (+22.44%), C19 wind_1_3_nuc_price_50 (+18.87%), C19 wind_1_5_nuc_price_50 (+17.78%)

## Label and change record

**C19 wind_1_3_w2019** (test C19/wind_1_3_w2019, test file 37ded6305e, model 52cde878fa)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2019 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down; 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
- Mix: generation share: solar +11.9 points, wind −9.9 points, hydro −1.4 points, coal −0.7 points, gas +0.01 points.

**C19 wind_1_5_w2015** (test C19/wind_1_5_w2015, test file 37ded6305e, model 52cde878fa)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2015 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 3 up and 2 down; 111,996 coefficients changed, in wind and solar output rows (109,189 rows)
- Mix: generation share: solar +7.7 points, wind −5.4 points, hydro −1.9 points, gas −0.3 points, coal −0.2 points.

**C19 wind_1_3_nuc_price_50** (test C19/wind_1_3_nuc_price_50, test file 37ded6305e, model 52cde878fa)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +17.4 points, wind −13.7 points, coal −12.8 points, nuclear +7.1 points, gas +2.2 points, hydro −0.2 points.

**C19 wind_1_5_nuc_price_50** (test C19/wind_1_5_nuc_price_50, test file 37ded6305e, model 52cde878fa)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −14.5 points, solar +13.4 points, wind −8.4 points, nuclear +7.1 points, gas +2.6 points, hydro −0.1 points.

**C19 wind_1_3_nuc_price_100** (test C19/wind_1_3_nuc_price_100, test file 37ded6305e, model 52cde878fa)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +22.6 points, coal −17.6 points, wind −14.2 points, nuclear +6.7 points, gas +2.8 points, hydro −0.3 points.

**C08 2019_nuc** (test C08/2019_nuc, test file 37ded6305e, model 52cde878fa)

- Label: Weather year 2019 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,494 coefficients changed, in wind and solar output rows (109,273 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.4 points, wind −7.0 points, hydro −1.2 points, solar +0.9 points, gas −0.4 points, coal +0.3 points.

**C08 2015_nuc_r5** (test C08/2015_nuc_r5, test file 37ded6305e, model 52cde878fa)

- Label: Weather year 2015 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); everything new is paid off at 5% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 0.724 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 5 up; 199,596 coefficients changed, in wind and solar output rows (109,189 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,663 $m a year
- Mix: generation share: wind −9.1 points, nuclear +7.4 points, gas −4.4 points, coal +4.2 points, solar +3.6 points, hydro −1.8 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_w2019 | -0.66 | +0.01 | +0.00 | -1.36 | +11.94 | -9.93 | +0.00 |
| How fast we can build | wind_1_5_w2015 | -0.20 | -0.26 | +0.00 | -1.85 | +7.72 | -5.40 | +0.00 |
| How fast we can build | wind_1_3_nuc_price_50 | -12.81 | +2.20 | +0.00 | -0.20 | +17.45 | -13.74 | +7.10 |
| How fast we can build | wind_1_5_nuc_price_50 | -14.49 | +2.56 | +0.00 | -0.15 | +13.36 | -8.40 | +7.13 |
| How fast we can build | wind_1_3_nuc_price_100 | -17.58 | +2.80 | +0.00 | -0.31 | +22.62 | -14.23 | +6.70 |
| Which year's weather | 2019_nuc | +0.33 | -0.40 | +0.00 | -1.24 | +0.90 | -6.99 | +7.39 |
| Which year's weather | 2015_nuc_r5 | +4.25 | -4.41 | +0.00 | -1.75 | +3.58 | -9.05 | +7.38 |
