# Batch results: batch-p25.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2012_nuc_price_50 | NUC | +4,521 | +13.93 | either | pass | 0.000339 | the answer is the NUC's | yes |
| Which year's weather | 2013_nuc_price_50 | NUC | +4,416 | +13.61 | either | pass | 1.5e-05 | the answer is the NUC's | yes |
| Which year's weather | 2014_nuc_price_50 | NUC | +3,518 | +10.84 | either | pass | 5.9e-05 | the answer is the NUC's | yes |
| Which year's weather | 2015_nuc_price_50 | NUC | +4,084 | +12.59 | either | pass | 0.000139 | the answer is the NUC's | yes |
| Which year's weather | 2016_nuc_price_50 | NUC | +4,771 | +14.70 | either | pass | 7.2e-05 | the answer is the NUC's | yes |
| Which year's weather | 2017_nuc_price_50 | NUC | +5,159 | +15.90 | either | pass | 3e-06 | the answer is the NUC's | yes |
| Which year's weather | 2018_nuc_price_50 | NUC | +3,231 | +9.96 | either | pass | 5.6e-05 | the answer is the NUC's | yes |
| Which year's weather | 2020_nuc_price_50 | NUC | +3,830 | +11.80 | either | pass | 0.000107 | the answer is the NUC's | yes |
| Which year's weather | 2021_nuc_price_50 | NUC | +4,442 | +13.69 | either | pass | 0.000114 | the answer is the NUC's | yes |
| Which year's weather | 2022_nuc_price_50 | NUC | +4,308 | +13.28 | either | pass | 4e-05 | the answer is the NUC's | yes |
| Which year's weather | 2023_nuc_price_50 | NUC | +4,953 | +15.27 | either | pass | 3.1e-05 | the answer is the NUC's | yes |
| Which year's weather | 2024_nuc_price_50 | NUC | +4,989 | +15.37 | either | pass | 1.6e-05 | the answer is the NUC's | yes |
| Which year's weather | 2025_nuc_price_50 | NUC | +4,634 | +14.28 | either | pass | 7.2e-05 | the answer is the NUC's | yes |
| Which year's weather | 2021_nuc_price_25 | NUC | +3,761 | +11.59 | either | pass | 7.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2014_nuc_price_75 | NUC | +3,996 | +12.32 | either | pass | 4.5e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C08 2017_nuc_price_50 (+15.90%), C08 2024_nuc_price_50 (+15.37%), C08 2023_nuc_price_50 (+15.27%)

## Label and change record

**C08 2012_nuc_price_50** (test C08/2012_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2012 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 5 up; 199,261 coefficients changed, in wind and solar output rows (109,266 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +6.9 points, nuclear +6.7 points, gas +2.9 points, wind +1.9 points, hydro −0.9 points.

**C08 2013_nuc_price_50** (test C08/2013_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2013 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,531 coefficients changed, in wind and solar output rows (109,259 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +10.2 points, nuclear +6.6 points, gas +3.2 points, hydro −1.9 points, wind −0.5 points.

**C08 2014_nuc_price_50** (test C08/2014_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2014 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,346 coefficients changed, in wind and solar output rows (109,168 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, nuclear +6.5 points, solar +5.4 points, wind +4.3 points, gas +1.9 points, hydro −0.5 points.

**C08 2015_nuc_price_50** (test C08/2015_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2015 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 5 up; 199,596 coefficients changed, in wind and solar output rows (109,189 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +11.4 points, nuclear +6.5 points, hydro −1.9 points, gas +1.4 points, wind +0.2 points.

**C08 2016_nuc_price_50** (test C08/2016_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2016 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,505 coefficients changed, in wind and solar output rows (109,323 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +10.9 points, nuclear +6.3 points, hydro −1.9 points, gas +1.9 points, wind +0.4 points.

**C08 2017_nuc_price_50** (test C08/2017_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2017 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,277 coefficients changed, in wind and solar output rows (109,125 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +11.6 points, nuclear +6.8 points, wind −4.0 points, gas +3.8 points, hydro −0.6 points.

**C08 2018_nuc_price_50** (test C08/2018_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2018 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,497 coefficients changed, in wind and solar output rows (109,242 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +13.7 points, nuclear +6.9 points, wind −2.8 points, hydro −1.1 points, gas +0.9 points.

**C08 2020_nuc_price_50** (test C08/2020_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2020 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,459 coefficients changed, in wind and solar output rows (109,246 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.7 points, nuclear +6.4 points, wind −3.8 points, gas +1.2 points, hydro −0.9 points.

**C08 2021_nuc_price_50** (test C08/2021_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2021 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,477 coefficients changed, in wind and solar output rows (109,216 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +8.9 points, nuclear +6.5 points, gas +3.3 points, hydro −1.5 points, wind +0.3 points.

**C08 2022_nuc_price_50** (test C08/2022_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2022 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,246 coefficients changed, in wind and solar output rows (109,162 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +8.2 points, nuclear +6.7 points, gas +2.4 points, wind +1.0 points, hydro −0.6 points.

**C08 2023_nuc_price_50** (test C08/2023_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2023 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,288 coefficients changed, in wind and solar output rows (109,224 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +8.3 points, nuclear +6.2 points, wind +4.3 points, hydro −2.1 points, gas +1.0 points.

**C08 2024_nuc_price_50** (test C08/2024_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2024 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,667 coefficients changed, in wind and solar output rows (109,302 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.8 points, wind −6.3 points, nuclear +6.2 points, gas +3.4 points, hydro −1.6 points.

**C08 2025_nuc_price_50** (test C08/2025_nuc_price_50, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2025 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,437 coefficients changed, in wind and solar output rows (109,114 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +11.3 points, nuclear +6.3 points, gas +3.4 points, hydro −1.9 points, wind −1.5 points.

**C08 2021_nuc_price_25** (test C08/2021_nuc_price_25, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2021 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 25 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 25 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,477 coefficients changed, in wind and solar output rows (109,216 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −11.6 points, solar +7.7 points, nuclear +7.0 points, wind −2.9 points, hydro −1.5 points, gas +1.3 points.

**C08 2014_nuc_price_75** (test C08/2014_nuc_price_75, test file 0863a4aeca, model ceadd6699e)

- Label: Weather year 2014 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,346 coefficients changed, in wind and solar output rows (109,168 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +6.5 points, nuclear +6.3 points, wind +4.2 points, gas +1.1 points, hydro −0.6 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2012_nuc_price_50 | -17.58 | +2.94 | +0.00 | -0.87 | +6.91 | +1.86 | +6.74 |
| Which year's weather | 2013_nuc_price_50 | -17.58 | +3.24 | +0.00 | -1.95 | +10.16 | -0.45 | +6.58 |
| Which year's weather | 2014_nuc_price_50 | -17.58 | +1.87 | +0.00 | -0.51 | +5.42 | +4.31 | +6.48 |
| Which year's weather | 2015_nuc_price_50 | -17.58 | +1.37 | +0.00 | -1.90 | +11.39 | +0.24 | +6.48 |
| Which year's weather | 2016_nuc_price_50 | -17.58 | +1.90 | +0.00 | -1.91 | +10.92 | +0.37 | +6.30 |
| Which year's weather | 2017_nuc_price_50 | -17.58 | +3.81 | +0.00 | -0.61 | +11.64 | -4.04 | +6.78 |
| Which year's weather | 2018_nuc_price_50 | -17.58 | +0.88 | +0.00 | -1.05 | +13.67 | -2.84 | +6.92 |
| Which year's weather | 2020_nuc_price_50 | -17.58 | +1.20 | +0.00 | -0.94 | +14.72 | -3.81 | +6.42 |
| Which year's weather | 2021_nuc_price_50 | -17.58 | +3.31 | +0.00 | -1.54 | +8.93 | +0.34 | +6.54 |
| Which year's weather | 2022_nuc_price_50 | -17.58 | +2.36 | +0.00 | -0.59 | +8.17 | +0.99 | +6.65 |
| Which year's weather | 2023_nuc_price_50 | -17.58 | +0.98 | +0.00 | -2.15 | +8.26 | +4.29 | +6.20 |
| Which year's weather | 2024_nuc_price_50 | -17.58 | +3.42 | +0.00 | -1.58 | +15.84 | -6.26 | +6.16 |
| Which year's weather | 2025_nuc_price_50 | -17.58 | +3.42 | +0.00 | -1.92 | +11.28 | -1.53 | +6.33 |
| Which year's weather | 2021_nuc_price_25 | -11.58 | +1.28 | +0.00 | -1.47 | +7.67 | -2.90 | +7.00 |
| Which year's weather | 2014_nuc_price_75 | -17.58 | +1.10 | +0.00 | -0.56 | +6.52 | +4.17 | +6.34 |
