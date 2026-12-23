# Batch results: batch-p36-2.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2017_nuc_price_517 | NUC | +10,659 | +32.85 | either | pass | 0.000118 | the answer is the NUC's | yes |
| Which year's weather | 2018_price_517 | NUC | +4,221 | +13.01 | either | pass | 8.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2018_nuc_price_517 | NUC | +7,702 | +23.74 | either | pass | 0.00032 | the answer is the NUC's | yes |
| Which year's weather | 2019_price_517 | NUC | +3,494 | +10.77 | either | pass | 9.5e-05 | the answer is the NUC's | yes |
| Which year's weather | 2019_nuc_price_517 | NUC | +6,988 | +21.54 | either | pass | 1.1e-05 | the answer is the NUC's | yes |
| Which year's weather | 2020_price_517 | NUC | +5,267 | +16.23 | either | pass | 0.000162 | the answer is the NUC's | yes |
| Which year's weather | 2020_nuc_price_517 | NUC | +8,594 | +26.49 | either | pass | 3.6e-05 | the answer is the NUC's | yes |
| Which year's weather | 2021_price_517 | NUC | +6,417 | +19.78 | either | pass | 0.000169 | the answer is the NUC's | yes |
| Which year's weather | 2021_nuc_price_517 | NUC | +9,772 | +30.12 | either | pass | 3.9e-05 | the answer is the NUC's | yes |
| Which year's weather | 2022_price_517 | NUC | +5,858 | +18.05 | either | pass | 0.000202 | the answer is the NUC's | yes |
| Which year's weather | 2022_nuc_price_517 | NUC | +9,283 | +28.61 | either | pass | 8.4e-05 | the answer is the NUC's | yes |
| Which year's weather | 2023_price_517 | NUC | +5,891 | +18.15 | either | pass | 0.000182 | the answer is the NUC's | yes |
| Which year's weather | 2023_nuc_price_517 | NUC | +9,354 | +28.83 | either | pass | 1.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2024_price_517 | NUC | +7,088 | +21.85 | either | pass | 0.000231 | the answer is the NUC's | yes |
| Which year's weather | 2024_nuc_price_517 | NUC | +10,333 | +31.85 | either | pass | 0.000112 | the answer is the NUC's | yes |
| Which year's weather | 2025_price_517 | NUC | +6,538 | +20.15 | either | pass | 7.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2025_nuc_price_517 | NUC | +9,857 | +30.38 | either | pass | 5e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C08 2017_nuc_price_517 (+32.85%), C08 2024_nuc_price_517 (+31.85%), C08 2025_nuc_price_517 (+30.38%)

## Label and change record

**C08 2017_nuc_price_517** (test C08/2017_nuc_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2017 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,277 coefficients changed, in wind and solar output rows (109,125 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +21.2 points, coal −17.6 points, gas −9.5 points, hydrogen +6.0 points, nuclear +5.0 points, wind −3.8 points, hydro −1.3 points.

**C08 2018_price_517** (test C08/2018_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2018 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, reserve margins 1 up and 4 down; 111,897 coefficients changed, in wind and solar output rows (109,242 rows)
- Mix: generation share: solar +20.7 points, coal −17.6 points, gas −9.2 points, hydrogen +4.5 points, wind +3.4 points, hydro −1.8 points.

**C08 2018_nuc_price_517** (test C08/2018_nuc_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2018 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,497 coefficients changed, in wind and solar output rows (109,242 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +18.4 points, coal −17.6 points, gas −9.3 points, nuclear +4.9 points, hydrogen +4.1 points, hydro −1.6 points, wind +1.1 points.

**C08 2019_price_517** (test C08/2019_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2019 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
- Mix: generation share: solar +23.8 points, coal −17.6 points, gas −9.3 points, hydrogen +4.1 points, hydro −2.0 points, wind +1.1 points.

**C08 2019_nuc_price_517** (test C08/2019_nuc_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2019 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,494 coefficients changed, in wind and solar output rows (109,273 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +20.6 points, coal −17.6 points, gas −9.3 points, nuclear +5.0 points, hydrogen +3.6 points, hydro −1.8 points, wind −0.3 points.

**C08 2020_price_517** (test C08/2020_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2020 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, reserve margins 1 up and 4 down; 111,859 coefficients changed, in wind and solar output rows (109,246 rows)
- Mix: generation share: solar +25.9 points, coal −17.6 points, gas −9.5 points, hydrogen +5.5 points, wind −2.7 points, hydro −1.6 points.

**C08 2020_nuc_price_517** (test C08/2020_nuc_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2020 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,459 coefficients changed, in wind and solar output rows (109,246 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +23.5 points, coal −17.6 points, gas −9.5 points, hydrogen +5.0 points, nuclear +4.9 points, wind −4.9 points, hydro −1.4 points.

**C08 2021_price_517** (test C08/2021_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2021 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, reserve margins 1 up and 4 down; 111,877 coefficients changed, in wind and solar output rows (109,216 rows)
- Mix: generation share: solar +19.1 points, coal −17.6 points, gas −9.3 points, hydrogen +6.3 points, wind +3.8 points, hydro −2.3 points.

**C08 2021_nuc_price_517** (test C08/2021_nuc_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2021 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,477 coefficients changed, in wind and solar output rows (109,216 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +17.1 points, gas −9.3 points, hydrogen +5.4 points, nuclear +4.4 points, hydro −2.2 points, wind +2.1 points.

**C08 2022_price_517** (test C08/2022_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2022 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 1 up and 4 down; 111,646 coefficients changed, in wind and solar output rows (109,162 rows)
- Mix: generation share: coal −17.6 points, solar +17.5 points, gas −9.5 points, hydrogen +6.0 points, wind +4.9 points, hydro −1.4 points.

**C08 2022_nuc_price_517** (test C08/2022_nuc_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2022 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,246 coefficients changed, in wind and solar output rows (109,162 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.7 points, gas −9.5 points, hydrogen +5.6 points, nuclear +5.1 points, wind +2.7 points, hydro −1.1 points.

**C08 2023_price_517** (test C08/2023_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2023 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, reserve margins 5 down; 111,688 coefficients changed, in wind and solar output rows (109,224 rows)
- Mix: generation share: coal −17.6 points, solar +16.9 points, gas −9.1 points, wind +7.8 points, hydrogen +4.5 points, hydro −2.5 points.

**C08 2023_nuc_price_517** (test C08/2023_nuc_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2023 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,288 coefficients changed, in wind and solar output rows (109,224 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.0 points, gas −9.1 points, wind +5.8 points, nuclear +4.6 points, hydrogen +3.8 points, hydro −2.4 points.

**C08 2024_price_517** (test C08/2024_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2024 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, reserve margins 1 up and 4 down; 112,067 coefficients changed, in wind and solar output rows (109,302 rows)
- Mix: generation share: solar +25.9 points, coal −17.6 points, gas −9.5 points, hydrogen +5.8 points, hydro −2.6 points, wind −2.1 points.

**C08 2024_nuc_price_517** (test C08/2024_nuc_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2024 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,667 coefficients changed, in wind and solar output rows (109,302 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +23.4 points, coal −17.6 points, gas −9.5 points, hydrogen +5.3 points, nuclear +4.6 points, wind −3.8 points, hydro −2.4 points.

**C08 2025_price_517** (test C08/2025_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2025 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, reserve margins 1 up and 4 down; 111,837 coefficients changed, in wind and solar output rows (109,114 rows)
- Mix: generation share: solar +22.0 points, coal −17.6 points, gas −9.6 points, hydrogen +6.1 points, hydro −2.7 points, wind +1.8 points.

**C08 2025_nuc_price_517** (test C08/2025_nuc_price_517, test file 9c739863e8, model eebb04bd0a)

- Label: Weather year 2025 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,437 coefficients changed, in wind and solar output rows (109,114 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +19.9 points, coal −17.6 points, gas −9.6 points, hydrogen +5.6 points, nuclear +4.6 points, hydro −2.6 points, wind −0.3 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2017_nuc_price_517 | -17.58 | -9.50 | +6.04 | -1.34 | +21.19 | -3.81 | +5.00 |
| Which year's weather | 2018_price_517 | -17.58 | -9.23 | +4.47 | -1.77 | +20.68 | +3.43 | +0.00 |
| Which year's weather | 2018_nuc_price_517 | -17.58 | -9.27 | +4.06 | -1.55 | +18.36 | +1.06 | +4.91 |
| Which year's weather | 2019_price_517 | -17.58 | -9.32 | +4.06 | -2.01 | +23.75 | +1.09 | +0.00 |
| Which year's weather | 2019_nuc_price_517 | -17.58 | -9.33 | +3.58 | -1.84 | +20.55 | -0.35 | +4.96 |
| Which year's weather | 2020_price_517 | -17.58 | -9.46 | +5.46 | -1.64 | +25.90 | -2.69 | +0.00 |
| Which year's weather | 2020_nuc_price_517 | -17.58 | -9.48 | +4.98 | -1.43 | +23.49 | -4.87 | +4.88 |
| Which year's weather | 2021_price_517 | -17.58 | -9.32 | +6.33 | -2.30 | +19.13 | +3.75 | +0.00 |
| Which year's weather | 2021_nuc_price_517 | -17.58 | -9.31 | +5.43 | -2.16 | +17.11 | +2.12 | +4.40 |
| Which year's weather | 2022_price_517 | -17.58 | -9.46 | +5.99 | -1.38 | +17.49 | +4.94 | +0.00 |
| Which year's weather | 2022_nuc_price_517 | -17.58 | -9.47 | +5.59 | -1.09 | +14.74 | +2.67 | +5.14 |
| Which year's weather | 2023_price_517 | -17.58 | -9.13 | +4.50 | -2.54 | +16.93 | +7.81 | +0.00 |
| Which year's weather | 2023_nuc_price_517 | -17.58 | -9.12 | +3.76 | -2.42 | +15.00 | +5.75 | +4.60 |
| Which year's weather | 2024_price_517 | -17.58 | -9.52 | +5.82 | -2.56 | +25.95 | -2.11 | +0.00 |
| Which year's weather | 2024_nuc_price_517 | -17.58 | -9.52 | +5.28 | -2.39 | +23.42 | -3.77 | +4.57 |
| Which year's weather | 2025_price_517 | -17.58 | -9.63 | +6.13 | -2.72 | +21.98 | +1.81 | +0.00 |
| Which year's weather | 2025_nuc_price_517 | -17.58 | -9.62 | +5.57 | -2.58 | +19.90 | -0.34 | +4.64 |
