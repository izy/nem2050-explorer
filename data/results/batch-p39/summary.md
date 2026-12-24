# Batch results: batch-p39.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_5_w2019_price_350 | NUC | +3,323 | +10.24 | either | pass | 1.9e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2013_price_450 | NUC | +7,256 | +22.36 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2024_price_350 | NUC | +7,009 | +21.60 | either | pass | 0.000102 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2012_price_400 | NUC | +7,119 | +21.94 | either | pass | 3.8e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2013_price_400 | NUC | +7,174 | +22.11 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2014_price_400 | NUC | +5,593 | +17.24 | either | pass | 2.3e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2015_price_400 | NUC | +6,151 | +18.96 | either | pass | 1.4e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2017_price_400 | NUC | +7,975 | +24.58 | either | pass | 1.7e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2018_price_400 | NUC | +4,428 | +13.65 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2019_price_400 | NUC | +3,616 | +11.15 | either | pass | 4.4e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2020_price_400 | NUC | +5,369 | +16.55 | either | pass | 0.000117 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2021_price_400 | NUC | +6,947 | +21.41 | either | pass | 1.8e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2022_price_400 | NUC | +6,472 | +19.95 | either | pass | 5.7e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2023_price_400 | NUC | +7,045 | +21.71 | either | pass | 3.7e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2024_price_400 | NUC | +7,442 | +22.94 | either | pass | 1.3e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2025_price_400 | NUC | +7,101 | +21.89 | either | pass | 1.3e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 wind_1_5_w2017_price_400 (+24.58%), C19 wind_1_5_w2024_price_400 (+22.94%), C19 wind_1_5_w2013_price_450 (+22.36%)

## Label and change record

**C19 wind_1_5_w2019_price_350** (test C19/wind_1_5_w2019_price_350, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2019 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
- Mix: generation share: solar +34.7 points, coal −17.6 points, wind −10.0 points, gas −5.8 points, hydro −2.1 points, hydrogen +0.8 points.

**C19 wind_1_5_w2013_price_450** (test C19/wind_1_5_w2013_price_450, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2013 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 450 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 450 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, reserve margins 1 up and 4 down; 111,931 coefficients changed, in wind and solar output rows (109,259 rows)
- Mix: generation share: solar +34.0 points, coal −17.6 points, wind −11.7 points, gas −9.6 points, hydrogen +7.5 points, hydro −2.6 points.

**C19 wind_1_5_w2024_price_350** (test C19/wind_1_5_w2024_price_350, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2024 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, reserve margins 1 up and 4 down; 112,067 coefficients changed, in wind and solar output rows (109,302 rows)
- Mix: generation share: solar +36.3 points, coal −17.6 points, wind −13.8 points, gas −3.9 points, hydro −2.5 points, hydrogen +1.5 points.

**C19 wind_1_5_w2012_price_400** (test C19/wind_1_5_w2012_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2012 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 4 up and 1 down; 111,661 coefficients changed, in wind and solar output rows (109,266 rows)
- Mix: generation share: solar +33.5 points, coal −17.6 points, wind −11.4 points, gas −6.9 points, hydrogen +4.0 points, hydro −1.6 points.

**C19 wind_1_5_w2013_price_400** (test C19/wind_1_5_w2013_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2013 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, reserve margins 1 up and 4 down; 111,931 coefficients changed, in wind and solar output rows (109,259 rows)
- Mix: generation share: solar +34.1 points, coal −17.6 points, wind −11.8 points, gas −6.7 points, hydrogen +4.7 points, hydro −2.6 points.

**C19 wind_1_5_w2014_price_400** (test C19/wind_1_5_w2014_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2014 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 3 up and 2 down; 111,746 coefficients changed, in wind and solar output rows (109,168 rows)
- Mix: generation share: solar +30.7 points, coal −17.6 points, wind −9.2 points, gas −7.4 points, hydrogen +4.8 points, hydro −1.3 points.

**C19 wind_1_5_w2015_price_400** (test C19/wind_1_5_w2015_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2015 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, reserve margins 3 up and 2 down; 111,996 coefficients changed, in wind and solar output rows (109,189 rows)
- Mix: generation share: solar +35.2 points, coal −17.6 points, wind −12.2 points, gas −6.7 points, hydrogen +3.7 points, hydro −2.5 points.

**C19 wind_1_5_w2017_price_400** (test C19/wind_1_5_w2017_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2017 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
- Mix: generation share: solar +35.6 points, coal −17.6 points, wind −14.6 points, gas −7.0 points, hydrogen +5.0 points, hydro −1.5 points.

**C19 wind_1_5_w2018_price_400** (test C19/wind_1_5_w2018_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2018 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, reserve margins 1 up and 4 down; 111,897 coefficients changed, in wind and solar output rows (109,242 rows)
- Mix: generation share: solar +33.1 points, coal −17.6 points, wind −9.5 points, gas −6.3 points, hydrogen +2.1 points, hydro −1.8 points.

**C19 wind_1_5_w2019_price_400** (test C19/wind_1_5_w2019_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2019 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
- Mix: generation share: solar +35.0 points, coal −17.6 points, wind −10.2 points, gas −7.0 points, hydro −2.1 points, hydrogen +1.9 points.

**C19 wind_1_5_w2020_price_400** (test C19/wind_1_5_w2020_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2020 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, reserve margins 1 up and 4 down; 111,859 coefficients changed, in wind and solar output rows (109,246 rows)
- Mix: generation share: solar +35.0 points, coal −17.6 points, wind −12.1 points, gas −6.6 points, hydrogen +2.9 points, hydro −1.7 points.

**C19 wind_1_5_w2021_price_400** (test C19/wind_1_5_w2021_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2021 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, reserve margins 1 up and 4 down; 111,877 coefficients changed, in wind and solar output rows (109,216 rows)
- Mix: generation share: solar +33.8 points, coal −17.6 points, wind −11.4 points, gas −7.1 points, hydrogen +4.6 points, hydro −2.4 points.

**C19 wind_1_5_w2022_price_400** (test C19/wind_1_5_w2022_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2022 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 1 up and 4 down; 111,646 coefficients changed, in wind and solar output rows (109,162 rows)
- Mix: generation share: solar +33.2 points, coal −17.6 points, wind −11.0 points, gas −6.8 points, hydrogen +3.6 points, hydro −1.5 points.

**C19 wind_1_5_w2023_price_400** (test C19/wind_1_5_w2023_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2023 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, reserve margins 5 down; 111,688 coefficients changed, in wind and solar output rows (109,224 rows)
- Mix: generation share: solar +36.9 points, coal −17.6 points, wind −12.3 points, gas −7.1 points, hydrogen +2.8 points, hydro −2.7 points.

**C19 wind_1_5_w2024_price_400** (test C19/wind_1_5_w2024_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2024 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, reserve margins 1 up and 4 down; 112,067 coefficients changed, in wind and solar output rows (109,302 rows)
- Mix: generation share: solar +36.8 points, coal −17.6 points, wind −14.1 points, gas −6.5 points, hydrogen +3.9 points, hydro −2.5 points.

**C19 wind_1_5_w2025_price_400** (test C19/wind_1_5_w2025_price_400, test file 4108279ac7, model 8d6bfb333c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2025 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, reserve margins 1 up and 4 down; 111,837 coefficients changed, in wind and solar output rows (109,114 rows)
- Mix: generation share: solar +34.8 points, coal −17.6 points, wind −11.9 points, gas −7.0 points, hydrogen +4.5 points, hydro −2.8 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_5_w2019_price_350 | -17.58 | -5.78 | +0.78 | -2.08 | +34.71 | -10.04 | +0.00 |
| How fast we can build | wind_1_5_w2013_price_450 | -17.58 | -9.57 | +7.51 | -2.60 | +33.97 | -11.73 | +0.00 |
| How fast we can build | wind_1_5_w2024_price_350 | -17.58 | -3.88 | +1.51 | -2.54 | +36.32 | -13.82 | +0.00 |
| How fast we can build | wind_1_5_w2012_price_400 | -17.58 | -6.91 | +4.04 | -1.59 | +33.45 | -11.41 | +0.00 |
| How fast we can build | wind_1_5_w2013_price_400 | -17.58 | -6.74 | +4.65 | -2.59 | +34.06 | -11.80 | +0.00 |
| How fast we can build | wind_1_5_w2014_price_400 | -17.58 | -7.42 | +4.76 | -1.30 | +30.69 | -9.16 | +0.00 |
| How fast we can build | wind_1_5_w2015_price_400 | -17.58 | -6.67 | +3.68 | -2.46 | +35.24 | -12.22 | +0.00 |
| How fast we can build | wind_1_5_w2017_price_400 | -17.58 | -7.00 | +5.03 | -1.54 | +35.64 | -14.55 | +0.00 |
| How fast we can build | wind_1_5_w2018_price_400 | -17.58 | -6.34 | +2.11 | -1.80 | +33.08 | -9.47 | +0.00 |
| How fast we can build | wind_1_5_w2019_price_400 | -17.58 | -7.05 | +1.89 | -2.10 | +35.05 | -10.21 | +0.00 |
| How fast we can build | wind_1_5_w2020_price_400 | -17.58 | -6.58 | +2.88 | -1.68 | +35.03 | -12.07 | +0.00 |
| How fast we can build | wind_1_5_w2021_price_400 | -17.58 | -7.12 | +4.63 | -2.35 | +33.77 | -11.36 | +0.00 |
| How fast we can build | wind_1_5_w2022_price_400 | -17.58 | -6.78 | +3.58 | -1.50 | +33.24 | -10.96 | +0.00 |
| How fast we can build | wind_1_5_w2023_price_400 | -17.58 | -7.06 | +2.77 | -2.69 | +36.87 | -12.31 | +0.00 |
| How fast we can build | wind_1_5_w2024_price_400 | -17.58 | -6.55 | +3.93 | -2.54 | +36.80 | -14.06 | +0.00 |
| How fast we can build | wind_1_5_w2025_price_400 | -17.58 | -7.04 | +4.48 | -2.77 | +34.79 | -11.87 | +0.00 |
