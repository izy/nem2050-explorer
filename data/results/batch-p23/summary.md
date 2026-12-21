# Batch results: batch-p23.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2012_nuc_price_100 | NUC | +5,497 | +16.94 | either | pass | 7.7e-05 | the answer is the NUC's | yes |
| Which year's weather | 2013_nuc_price_100 | NUC | +5,432 | +16.74 | either | pass | 2.7e-05 | the answer is the NUC's | yes |
| Which year's weather | 2014_nuc_price_100 | NUC | +4,450 | +13.71 | either | pass | 0.000112 | the answer is the NUC's | yes |
| Which year's weather | 2015_nuc_price_100 | NUC | +5,004 | +15.42 | either | pass | 5.7e-05 | the answer is the NUC's | yes |
| Which year's weather | 2016_nuc_price_100 | NUC | +5,685 | +17.52 | either | pass | 4.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2017_nuc_price_100 | NUC | +6,227 | +19.19 | either | pass | 3.6e-05 | the answer is the NUC's | yes |
| Which year's weather | 2018_nuc_price_100 | NUC | +4,076 | +12.56 | either | pass | 0.000107 | the answer is the NUC's | yes |
| Which year's weather | 2019_nuc_price_100 | NUC | +3,766 | +11.61 | either | pass | 0.000103 | the answer is the NUC's | yes |
| Which year's weather | 2020_nuc_price_100 | NUC | +4,734 | +14.59 | either | pass | 0.000108 | the answer is the NUC's | yes |
| Which year's weather | 2021_nuc_price_100 | NUC | +5,454 | +16.81 | either | pass | 6e-05 | the answer is the NUC's | yes |
| Which year's weather | 2022_nuc_price_100 | NUC | +5,266 | +16.23 | either | pass | 9.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2023_nuc_price_100 | NUC | +5,806 | +17.89 | either | pass | 5.8e-05 | the answer is the NUC's | yes |
| Which year's weather | 2024_nuc_price_100 | NUC | +6,036 | +18.60 | either | pass | 1.2e-05 | the answer is the NUC's | yes |
| Which year's weather | 2025_nuc_price_100 | NUC | +5,652 | +17.42 | either | pass | 6.4e-05 | the answer is the NUC's | yes |
| Which year's weather | 2019_nuc_price_50 | NUC | +2,989 | +9.21 | either | pass | 0.0 | the answer is the NUC's | yes |
| Which year's weather | 2016_nuc_price_150 | NUC | +6,467 | +19.93 | either | pass | 7.8e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C08 2016_nuc_price_150 (+19.93%), C08 2017_nuc_price_100 (+19.19%), C08 2024_nuc_price_100 (+18.60%)

## Label and change record

**C08 2012_nuc_price_100** (test C08/2012_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2012 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 5 up; 199,261 coefficients changed, in wind and solar output rows (109,266 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +8.5 points, nuclear +6.2 points, wind +2.9 points, hydro −0.9 points, gas +0.9 points.

**C08 2013_nuc_price_100** (test C08/2013_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2013 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,531 coefficients changed, in wind and solar output rows (109,259 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +11.6 points, nuclear +6.1 points, hydro −2.0 points, gas +1.6 points, wind +0.3 points.

**C08 2014_nuc_price_100** (test C08/2014_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2014 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,346 coefficients changed, in wind and solar output rows (109,168 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +7.3 points, nuclear +6.2 points, wind +4.2 points, hydro −0.6 points, gas +0.4 points.

**C08 2015_nuc_price_100** (test C08/2015_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2015 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 5 up; 199,596 coefficients changed, in wind and solar output rows (109,189 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +12.4 points, nuclear +6.4 points, hydro −1.9 points, wind +0.3 points, gas +0.3 points.

**C08 2016_nuc_price_100** (test C08/2016_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2016 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,505 coefficients changed, in wind and solar output rows (109,323 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +11.9 points, nuclear +5.8 points, hydro −1.9 points, wind +1.8 points, gas −0.02 points.

**C08 2017_nuc_price_100** (test C08/2017_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2017 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,277 coefficients changed, in wind and solar output rows (109,125 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.0 points, nuclear +6.2 points, wind −3.9 points, gas +2.0 points, hydro −0.7 points.

**C08 2018_nuc_price_100** (test C08/2018_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2018 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,497 coefficients changed, in wind and solar output rows (109,242 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.8 points, nuclear +6.0 points, wind −1.3 points, hydro −1.1 points, gas −0.9 points.

**C08 2019_nuc_price_100** (test C08/2019_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2019 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,494 coefficients changed, in wind and solar output rows (109,273 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.1 points, nuclear +6.1 points, gas −1.7 points, hydro −1.5 points, wind +0.6 points.

**C08 2020_nuc_price_100** (test C08/2020_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2020 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,459 coefficients changed, in wind and solar output rows (109,246 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +16.5 points, nuclear +6.2 points, wind −3.9 points, hydro −1.0 points, gas −0.1 points.

**C08 2021_nuc_price_100** (test C08/2021_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2021 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,477 coefficients changed, in wind and solar output rows (109,216 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +10.3 points, nuclear +5.9 points, wind +1.6 points, hydro −1.6 points, gas +1.4 points.

**C08 2022_nuc_price_100** (test C08/2022_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2022 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,246 coefficients changed, in wind and solar output rows (109,162 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +9.7 points, nuclear +6.1 points, wind +2.0 points, hydro −0.7 points, gas +0.5 points.

**C08 2023_nuc_price_100** (test C08/2023_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2023 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,288 coefficients changed, in wind and solar output rows (109,224 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +10.2 points, nuclear +5.9 points, wind +4.7 points, hydro −2.2 points, gas −1.0 points.

**C08 2024_nuc_price_100** (test C08/2024_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2024 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,667 coefficients changed, in wind and solar output rows (109,302 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +17.0 points, nuclear +5.9 points, wind −5.5 points, gas +1.9 points, hydro −1.7 points.

**C08 2025_nuc_price_100** (test C08/2025_nuc_price_100, test file b3099de127, model 687aa5677e)

- Label: Weather year 2025 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,437 coefficients changed, in wind and solar output rows (109,114 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +13.2 points, nuclear +5.8 points, hydro −2.0 points, gas +1.7 points, wind −1.1 points.

**C08 2019_nuc_price_50** (test C08/2019_nuc_price_50, test file b3099de127, model 687aa5677e)

- Label: Weather year 2019 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,494 coefficients changed, in wind and solar output rows (109,273 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +12.1 points, nuclear +6.4 points, hydro −1.4 points, wind +0.7 points, gas −0.2 points.

**C08 2016_nuc_price_150** (test C08/2016_nuc_price_150, test file b3099de127, model 687aa5677e)

- Label: Weather year 2016 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,505 coefficients changed, in wind and solar output rows (109,323 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +13.2 points, nuclear +5.5 points, wind +2.5 points, hydro −2.0 points, gas −1.6 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2012_nuc_price_100 | -17.58 | +0.92 | +0.00 | -0.93 | +8.49 | +2.89 | +6.20 |
| Which year's weather | 2013_nuc_price_100 | -17.58 | +1.61 | +0.00 | -2.01 | +11.56 | +0.33 | +6.09 |
| Which year's weather | 2014_nuc_price_100 | -17.58 | +0.44 | +0.00 | -0.61 | +7.30 | +4.24 | +6.20 |
| Which year's weather | 2015_nuc_price_100 | -17.58 | +0.32 | +0.00 | -1.89 | +12.45 | +0.33 | +6.37 |
| Which year's weather | 2016_nuc_price_100 | -17.58 | -0.02 | +0.00 | -1.94 | +11.86 | +1.84 | +5.83 |
| Which year's weather | 2017_nuc_price_100 | -17.58 | +2.00 | +0.00 | -0.72 | +13.99 | -3.94 | +6.24 |
| Which year's weather | 2018_nuc_price_100 | -17.58 | -0.90 | +0.00 | -1.13 | +14.85 | -1.26 | +6.02 |
| Which year's weather | 2019_nuc_price_100 | -17.58 | -1.68 | +0.00 | -1.52 | +14.13 | +0.58 | +6.07 |
| Which year's weather | 2020_nuc_price_100 | -17.58 | -0.14 | +0.00 | -1.02 | +16.47 | -3.90 | +6.16 |
| Which year's weather | 2021_nuc_price_100 | -17.58 | +1.41 | +0.00 | -1.63 | +10.27 | +1.64 | +5.89 |
| Which year's weather | 2022_nuc_price_100 | -17.58 | +0.54 | +0.00 | -0.68 | +9.68 | +1.98 | +6.06 |
| Which year's weather | 2023_nuc_price_100 | -17.58 | -0.99 | +0.00 | -2.23 | +10.21 | +4.69 | +5.90 |
| Which year's weather | 2024_nuc_price_100 | -17.58 | +1.87 | +0.00 | -1.68 | +17.01 | -5.49 | +5.87 |
| Which year's weather | 2025_nuc_price_100 | -17.58 | +1.66 | +0.00 | -2.00 | +13.19 | -1.05 | +5.78 |
| Which year's weather | 2019_nuc_price_50 | -17.58 | -0.23 | +0.00 | -1.45 | +12.09 | +0.74 | +6.43 |
| Which year's weather | 2016_nuc_price_150 | -17.58 | -1.64 | +0.00 | -2.00 | +13.15 | +2.55 | +5.51 |
