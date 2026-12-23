# Batch results: batch-p37.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2018_price_350 | NUC | +3,554 | +10.95 | either | pass | 0.000222 | the answer is the NUC's | yes |
| Which year's weather | 2022_nuc_price_350 | NUC | +8,682 | +26.76 | either | pass | 0.000156 | the answer is the NUC's | yes |
| Which year's weather | 2023_price_200 | NUC | +3,697 | +11.39 | either | pass | 0.000211 | the answer is the NUC's | yes |
| Which year's weather | 2025_nuc_price_200 | NUC | +7,370 | +22.71 | either | pass | 0.000322 | the answer is the NUC's | yes |
| Which year's weather | 2012_nuc_price_300 | NUC | +8,285 | +25.53 | either | pass | 5.4e-05 | the answer is the NUC's | yes |
| Which year's weather | 2012_price_300 | NUC | +4,997 | +15.40 | either | pass | 7.4e-05 | the answer is the NUC's | yes |
| Which year's weather | 2013_nuc_price_300 | NUC | +8,462 | +26.08 | either | pass | 2.5e-05 | the answer is the NUC's | yes |
| Which year's weather | 2013_price_300 | NUC | +5,142 | +15.85 | either | pass | 5.4e-05 | the answer is the NUC's | yes |
| Which year's weather | 2014_nuc_price_300 | NUC | +7,237 | +22.30 | either | pass | 3.4e-05 | the answer is the NUC's | yes |
| Which year's weather | 2014_price_300 | NUC | +3,932 | +12.12 | either | pass | 0.000233 | the answer is the NUC's | yes |
| Which year's weather | 2015_nuc_price_300 | NUC | +7,738 | +23.85 | either | pass | 8.5e-05 | the answer is the NUC's | yes |
| Which year's weather | 2015_price_300 | NUC | +4,462 | +13.75 | either | pass | 9.5e-05 | the answer is the NUC's | yes |
| Which year's weather | 2016_nuc_price_300 | NUC | +8,130 | +25.06 | either | pass | 0.000139 | the answer is the NUC's | yes |
| Which year's weather | 2016_price_300 | NUC | +4,815 | +14.84 | either | pass | 0.000422 | the answer is the NUC's | yes |
| Which year's weather | 2017_nuc_price_300 | NUC | +9,404 | +28.98 | either | pass | 0.000117 | the answer is the NUC's | yes |
| Which year's weather | 2017_price_300 | NUC | +6,295 | +19.40 | either | pass | 0.000295 | the answer is the NUC's | yes |
| Which year's weather | 2018_nuc_price_300 | NUC | +6,542 | +20.16 | either | pass | 9.1e-05 | the answer is the NUC's | yes |
| Which year's weather | 2018_price_300 | NUC | +3,086 | +9.51 | either | pass | 0.00031 | the answer is the NUC's | yes |
| Which year's weather | 2019_nuc_price_300 | NUC | +5,978 | +18.42 | either | pass | 0.000275 | the answer is the NUC's | yes |
| Which year's weather | 2020_nuc_price_300 | NUC | +7,464 | +23.00 | either | pass | 0.000242 | the answer is the NUC's | yes |
| Which year's weather | 2020_price_300 | NUC | +4,154 | +12.80 | either | pass | 0.000141 | the answer is the NUC's | yes |
| Which year's weather | 2021_price_300 | NUC | +5,169 | +15.93 | either | pass | 9.4e-05 | the answer is the NUC's | yes |
| Which year's weather | 2022_nuc_price_300 | NUC | +8,125 | +25.04 | either | pass | 9.8e-05 | the answer is the NUC's | yes |
| Which year's weather | 2022_price_300 | NUC | +4,751 | +14.64 | either | pass | 6.9e-05 | the answer is the NUC's | yes |
| Which year's weather | 2023_nuc_price_300 | NUC | +8,247 | +25.42 | either | pass | 0.000283 | the answer is the NUC's | yes |
| Which year's weather | 2023_price_300 | NUC | +4,807 | +14.81 | either | pass | 0.000142 | the answer is the NUC's | yes |
| Which year's weather | 2024_nuc_price_300 | NUC | +9,176 | +28.28 | either | pass | 4.1e-05 | the answer is the NUC's | yes |
| Which year's weather | 2024_price_300 | NUC | +5,938 | +18.30 | either | pass | 6.1e-05 | the answer is the NUC's | yes |
| Which year's weather | 2025_nuc_price_300 | NUC | +8,709 | +26.84 | either | pass | 0.00022 | the answer is the NUC's | yes |
| Which year's weather | 2025_price_300 | NUC | +5,405 | +16.66 | either | pass | 0.000191 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C08 2017_nuc_price_300 (+28.98%), C08 2024_nuc_price_300 (+28.28%), C08 2025_nuc_price_300 (+26.84%)

## Label and change record

**C08 2018_price_350** (test C08/2018_price_350, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2018 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, reserve margins 1 up and 4 down; 111,897 coefficients changed, in wind and solar output rows (109,242 rows)
- Mix: generation share: solar +19.6 points, coal −17.6 points, gas −5.0 points, wind +4.5 points, hydro −1.8 points, hydrogen +0.2 points.

**C08 2022_nuc_price_350** (test C08/2022_nuc_price_350, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2022 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,246 coefficients changed, in wind and solar output rows (109,162 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.4 points, nuclear +5.2 points, gas −4.9 points, wind +2.8 points, hydrogen +1.1 points, hydro −1.1 points.

**C08 2023_price_200** (test C08/2023_price_200, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2023 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 200 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 200 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, reserve margins 5 down; 111,688 coefficients changed, in wind and solar output rows (109,224 rows)
- Mix: generation share: coal −17.6 points, solar +15.6 points, wind +7.1 points, gas −2.7 points, hydro −2.5 points.

**C08 2025_nuc_price_200** (test C08/2025_nuc_price_200, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2025 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 200 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 200 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,437 coefficients changed, in wind and solar output rows (109,114 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +16.6 points, nuclear +5.2 points, hydro −2.3 points, gas −1.3 points, wind −0.7 points.

**C08 2012_nuc_price_300** (test C08/2012_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2012 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 5 up; 199,261 coefficients changed, in wind and solar output rows (109,266 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +12.2 points, wind +5.3 points, nuclear +5.2 points, gas −3.8 points, hydro −1.3 points.

**C08 2012_price_300** (test C08/2012_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2012 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 4 up and 1 down; 111,661 coefficients changed, in wind and solar output rows (109,266 rows)
- Mix: generation share: coal −17.6 points, solar +14.4 points, wind +7.7 points, gas −3.1 points, hydro −1.5 points.

**C08 2013_nuc_price_300** (test C08/2013_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2013 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,531 coefficients changed, in wind and solar output rows (109,259 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.4 points, nuclear +4.7 points, wind +4.2 points, gas −3.3 points, hydro −2.4 points.

**C08 2013_price_300** (test C08/2013_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2013 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, reserve margins 1 up and 4 down; 111,931 coefficients changed, in wind and solar output rows (109,259 rows)
- Mix: generation share: coal −17.6 points, solar +16.1 points, wind +6.8 points, gas −2.7 points, hydro −2.6 points.

**C08 2014_nuc_price_300** (test C08/2014_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2014 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,346 coefficients changed, in wind and solar output rows (109,168 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +13.1 points, nuclear +4.9 points, wind +4.7 points, gas −4.0 points, hydro −1.1 points.

**C08 2014_price_300** (test C08/2014_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2014 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 3 up and 2 down; 111,746 coefficients changed, in wind and solar output rows (109,168 rows)
- Mix: generation share: coal −17.6 points, solar +14.8 points, wind +7.2 points, gas −3.1 points, hydro −1.3 points.

**C08 2015_nuc_price_300** (test C08/2015_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2015 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 5 up; 199,596 coefficients changed, in wind and solar output rows (109,189 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +16.8 points, nuclear +4.9 points, gas −4.0 points, hydro −2.2 points, wind +2.1 points.

**C08 2015_price_300** (test C08/2015_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2015 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, reserve margins 3 up and 2 down; 111,996 coefficients changed, in wind and solar output rows (109,189 rows)
- Mix: generation share: solar +19.4 points, coal −17.6 points, wind +4.1 points, gas −3.5 points, hydro −2.4 points.

**C08 2016_nuc_price_300** (test C08/2016_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2016 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,505 coefficients changed, in wind and solar output rows (109,323 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +16.5 points, gas −5.1 points, nuclear +4.8 points, wind +3.6 points, hydro −2.3 points.

**C08 2016_price_300** (test C08/2016_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2016 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, reserve margins 1 up and 4 down; 111,905 coefficients changed, in wind and solar output rows (109,323 rows)
- Mix: generation share: solar +19.1 points, coal −17.6 points, wind +5.5 points, gas −4.5 points, hydro −2.5 points.

**C08 2017_nuc_price_300** (test C08/2017_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2017 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,277 coefficients changed, in wind and solar output rows (109,125 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +19.7 points, coal −17.6 points, nuclear +5.2 points, wind −3.3 points, gas −2.8 points, hydro −1.2 points.

**C08 2017_price_300** (test C08/2017_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2017 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
- Mix: generation share: solar +22.2 points, coal −17.6 points, gas −1.9 points, hydro −1.4 points, wind −1.3 points.

**C08 2018_nuc_price_300** (test C08/2018_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2018 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,497 coefficients changed, in wind and solar output rows (109,242 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +16.9 points, nuclear +5.2 points, gas −4.6 points, wind +1.6 points, hydro −1.5 points.

**C08 2018_price_300** (test C08/2018_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2018 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, reserve margins 1 up and 4 down; 111,897 coefficients changed, in wind and solar output rows (109,242 rows)
- Mix: generation share: solar +19.2 points, coal −17.6 points, wind +4.1 points, gas −4.1 points, hydro −1.7 points.

**C08 2019_nuc_price_300** (test C08/2019_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2019 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,494 coefficients changed, in wind and solar output rows (109,273 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +19.2 points, coal −17.6 points, gas −5.2 points, nuclear +5.2 points, hydro −1.8 points, wind +0.1 points.

**C08 2020_nuc_price_300** (test C08/2020_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2020 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,459 coefficients changed, in wind and solar output rows (109,246 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +22.0 points, coal −17.6 points, nuclear +5.1 points, wind −4.1 points, gas −4.0 points, hydro −1.4 points.

**C08 2020_price_300** (test C08/2020_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2020 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, reserve margins 1 up and 4 down; 111,859 coefficients changed, in wind and solar output rows (109,246 rows)
- Mix: generation share: solar +24.1 points, coal −17.6 points, gas −3.3 points, wind −1.7 points, hydro −1.6 points.

**C08 2021_price_300** (test C08/2021_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2021 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, reserve margins 1 up and 4 down; 111,877 coefficients changed, in wind and solar output rows (109,216 rows)
- Mix: generation share: coal −17.6 points, solar +17.4 points, wind +4.5 points, hydro −2.2 points, gas −2.1 points.

**C08 2022_nuc_price_300** (test C08/2022_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2022 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,246 coefficients changed, in wind and solar output rows (109,162 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +13.8 points, nuclear +5.3 points, gas −3.4 points, wind +3.0 points, hydro −1.0 points.

**C08 2022_price_300** (test C08/2022_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2022 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 1 up and 4 down; 111,646 coefficients changed, in wind and solar output rows (109,162 rows)
- Mix: generation share: coal −17.6 points, solar +16.2 points, wind +5.6 points, gas −3.0 points, hydro −1.3 points.

**C08 2023_nuc_price_300** (test C08/2023_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2023 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,288 coefficients changed, in wind and solar output rows (109,224 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.2 points, wind +5.2 points, nuclear +5.2 points, gas −4.6 points, hydro −2.4 points.

**C08 2023_price_300** (test C08/2023_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2023 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, reserve margins 5 down; 111,688 coefficients changed, in wind and solar output rows (109,224 rows)
- Mix: generation share: coal −17.6 points, solar +16.8 points, wind +7.4 points, gas −4.1 points, hydro −2.5 points.

**C08 2024_nuc_price_300** (test C08/2024_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2024 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,667 coefficients changed, in wind and solar output rows (109,302 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +21.8 points, coal −17.6 points, nuclear +4.7 points, wind −3.4 points, gas −3.4 points, hydro −2.2 points.

**C08 2024_price_300** (test C08/2024_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2024 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, reserve margins 1 up and 4 down; 112,067 coefficients changed, in wind and solar output rows (109,302 rows)
- Mix: generation share: solar +24.4 points, coal −17.6 points, gas −2.7 points, hydro −2.4 points, wind −1.7 points.

**C08 2025_nuc_price_300** (test C08/2025_nuc_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2025 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,437 coefficients changed, in wind and solar output rows (109,114 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +18.6 points, coal −17.6 points, nuclear +4.8 points, gas −3.2 points, hydro −2.5 points, wind −0.1 points.

**C08 2025_price_300** (test C08/2025_price_300, test file 42939d2bcc, model 9a9cdc55f8)

- Label: Weather year 2025 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, reserve margins 1 up and 4 down; 111,837 coefficients changed, in wind and solar output rows (109,114 rows)
- Mix: generation share: solar +20.3 points, coal −17.6 points, hydro −2.7 points, gas −2.6 points, wind +2.5 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2018_price_350 | -17.58 | -4.98 | +0.22 | -1.76 | +19.61 | +4.49 | +0.00 |
| Which year's weather | 2022_nuc_price_350 | -17.58 | -4.86 | +1.11 | -1.08 | +14.44 | +2.80 | +5.16 |
| Which year's weather | 2023_price_200 | -17.58 | -2.72 | +0.00 | -2.45 | +15.64 | +7.11 | +0.00 |
| Which year's weather | 2025_nuc_price_200 | -17.58 | -1.29 | +0.00 | -2.32 | +16.65 | -0.68 | +5.21 |
| Which year's weather | 2012_nuc_price_300 | -17.58 | -3.80 | +0.00 | -1.30 | +12.16 | +5.32 | +5.21 |
| Which year's weather | 2012_price_300 | -17.58 | -3.07 | +0.00 | -1.50 | +14.43 | +7.72 | +0.00 |
| Which year's weather | 2013_nuc_price_300 | -17.58 | -3.32 | +0.00 | -2.40 | +14.43 | +4.17 | +4.70 |
| Which year's weather | 2013_price_300 | -17.58 | -2.71 | +0.00 | -2.61 | +16.12 | +6.78 | +0.00 |
| Which year's weather | 2014_nuc_price_300 | -17.58 | -4.00 | +0.00 | -1.12 | +13.08 | +4.70 | +4.92 |
| Which year's weather | 2014_price_300 | -17.58 | -3.09 | +0.00 | -1.29 | +14.76 | +7.21 | +0.00 |
| Which year's weather | 2015_nuc_price_300 | -17.58 | -4.03 | +0.00 | -2.20 | +16.79 | +2.13 | +4.88 |
| Which year's weather | 2015_price_300 | -17.58 | -3.47 | +0.00 | -2.38 | +19.35 | +4.08 | +0.00 |
| Which year's weather | 2016_nuc_price_300 | -17.58 | -5.08 | +0.00 | -2.29 | +16.54 | +3.58 | +4.82 |
| Which year's weather | 2016_price_300 | -17.58 | -4.54 | +0.00 | -2.48 | +19.05 | +5.55 | +0.00 |
| Which year's weather | 2017_nuc_price_300 | -17.58 | -2.77 | +0.00 | -1.19 | +19.67 | -3.32 | +5.18 |
| Which year's weather | 2017_price_300 | -17.58 | -1.91 | +0.00 | -1.39 | +22.16 | -1.29 | +0.00 |
| Which year's weather | 2018_nuc_price_300 | -17.58 | -4.56 | +0.00 | -1.47 | +16.85 | +1.57 | +5.20 |
| Which year's weather | 2018_price_300 | -17.58 | -4.07 | +0.00 | -1.68 | +19.21 | +4.12 | +0.00 |
| Which year's weather | 2019_nuc_price_300 | -17.58 | -5.20 | +0.00 | -1.77 | +19.20 | +0.14 | +5.20 |
| Which year's weather | 2020_nuc_price_300 | -17.58 | -4.02 | +0.00 | -1.37 | +21.99 | -4.11 | +5.08 |
| Which year's weather | 2020_price_300 | -17.58 | -3.30 | +0.00 | -1.55 | +24.13 | -1.71 | +0.00 |
| Which year's weather | 2021_price_300 | -17.58 | -2.11 | +0.00 | -2.21 | +17.43 | +4.46 | +0.00 |
| Which year's weather | 2022_nuc_price_300 | -17.58 | -3.36 | +0.00 | -1.02 | +13.75 | +2.95 | +5.26 |
| Which year's weather | 2022_price_300 | -17.58 | -2.95 | +0.00 | -1.33 | +16.21 | +5.64 | +0.00 |
| Which year's weather | 2023_nuc_price_300 | -17.58 | -4.60 | +0.00 | -2.37 | +14.19 | +5.19 | +5.17 |
| Which year's weather | 2023_price_300 | -17.58 | -4.14 | +0.00 | -2.51 | +16.80 | +7.43 | +0.00 |
| Which year's weather | 2024_nuc_price_300 | -17.58 | -3.36 | +0.00 | -2.20 | +21.84 | -3.44 | +4.73 |
| Which year's weather | 2024_price_300 | -17.58 | -2.67 | +0.00 | -2.44 | +24.35 | -1.66 | +0.00 |
| Which year's weather | 2025_nuc_price_300 | -17.58 | -3.20 | +0.00 | -2.50 | +18.60 | -0.13 | +4.82 |
| Which year's weather | 2025_price_300 | -17.58 | -2.61 | +0.00 | -2.66 | +20.30 | +2.55 | +0.00 |
