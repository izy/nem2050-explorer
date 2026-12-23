# Batch results: batch-p36.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2019_price_300 | NUC | +2,521 | +7.77 | either | pass | 0.000142 | the answer is the NUC's | yes |
| Which year's weather | 2021_nuc_price_300 | NUC | +8,528 | +26.28 | either | pass | 0.000146 | the answer is the NUC's | yes |
| Which year's weather | 2017_price_400 | NUC | +7,359 | +22.68 | either | pass | 0.000115 | the answer is the NUC's | yes |
| Which year's weather | 2014_nuc_price_400 | NUC | +8,053 | +24.82 | either | pass | 9.9e-05 | the answer is the NUC's | yes |
| Which year's weather | 2012_price_517 | NUC | +6,037 | +18.61 | either | pass | 0.000119 | the answer is the NUC's | yes |
| Which year's weather | 2012_nuc_price_517 | NUC | +9,368 | +28.87 | either | pass | 0.000139 | the answer is the NUC's | yes |
| Which year's weather | 2013_price_517 | NUC | +6,264 | +19.30 | either | pass | 3.9e-05 | the answer is the NUC's | yes |
| Which year's weather | 2013_nuc_price_517 | NUC | +9,611 | +29.62 | either | pass | 0.000185 | the answer is the NUC's | yes |
| Which year's weather | 2014_price_517 | NUC | +4,977 | +15.34 | either | pass | 3.6e-05 | the answer is the NUC's | yes |
| Which year's weather | 2014_nuc_price_517 | NUC | +8,270 | +25.49 | either | pass | 0.000168 | the answer is the NUC's | yes |
| Which year's weather | 2015_price_517 | NUC | +5,592 | +17.23 | either | pass | 0.000262 | the answer is the NUC's | yes |
| Which year's weather | 2015_nuc_price_517 | NUC | +8,883 | +27.38 | either | pass | 0.000172 | the answer is the NUC's | yes |
| Which year's weather | 2016_price_517 | NUC | +5,787 | +17.84 | either | pass | 5.1e-05 | the answer is the NUC's | yes |
| Which year's weather | 2016_nuc_price_517 | NUC | +9,131 | +28.14 | either | pass | 0.000107 | the answer is the NUC's | yes |
| Which year's weather | 2017_price_517 | NUC | +7,544 | +23.25 | either | pass | 7e-05 | the answer is the NUC's | yes |
| Which year's weather | 2017_nuc_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2018_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2018_nuc_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2019_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2019_nuc_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2020_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2020_nuc_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2021_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2021_nuc_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2022_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2022_nuc_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2023_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2023_nuc_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2024_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2024_nuc_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2025_price_517 | | | | | | | | not yet solved |
| Which year's weather | 2025_nuc_price_517 | | | | | | | | not yet solved |

## For review

- Held: none.
- Biggest movers: C08 2013_nuc_price_517 (+29.62%), C08 2012_nuc_price_517 (+28.87%), C08 2016_nuc_price_517 (+28.14%)

## Label and change record

**C08 2019_price_300** (test C08/2019_price_300, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2019 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
- Mix: generation share: solar +22.2 points, coal −17.6 points, gas −4.7 points, wind +2.0 points, hydro −1.9 points.

**C08 2021_nuc_price_300** (test C08/2021_nuc_price_300, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2021 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,477 coefficients changed, in wind and solar output rows (109,216 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.3 points, nuclear +5.0 points, gas −2.8 points, hydro −2.0 points, wind +2.0 points.

**C08 2017_price_400** (test C08/2017_price_400, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2017 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
- Mix: generation share: solar +23.5 points, coal −17.6 points, gas −6.6 points, hydrogen +3.7 points, wind −1.6 points, hydro −1.5 points.

**C08 2014_nuc_price_400** (test C08/2014_nuc_price_400, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2014 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,346 coefficients changed, in wind and solar output rows (109,168 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.4 points, gas −7.0 points, nuclear +4.4 points, wind +4.0 points, hydrogen +2.0 points, hydro −1.3 points.

**C08 2012_price_517** (test C08/2012_price_517, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2012 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 4 up and 1 down; 111,661 coefficients changed, in wind and solar output rows (109,266 rows)
- Mix: generation share: coal −17.6 points, solar +15.6 points, gas −9.4 points, wind +7.5 points, hydrogen +5.5 points, hydro −1.6 points.

**C08 2012_nuc_price_517** (test C08/2012_nuc_price_517, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2012 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 5 up; 199,261 coefficients changed, in wind and solar output rows (109,266 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +12.8 points, gas −9.4 points, wind +5.4 points, nuclear +5.1 points, hydrogen +5.0 points, hydro −1.4 points.

**C08 2013_price_517** (test C08/2013_price_517, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2013 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, reserve margins 1 up and 4 down; 111,931 coefficients changed, in wind and solar output rows (109,259 rows)
- Mix: generation share: coal −17.6 points, solar +17.4 points, gas −9.6 points, wind +6.6 points, hydrogen +5.8 points, hydro −2.7 points.

**C08 2013_nuc_price_517** (test C08/2013_nuc_price_517, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2013 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,531 coefficients changed, in wind and solar output rows (109,259 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.0 points, gas −9.6 points, hydrogen +5.4 points, wind +4.8 points, nuclear +4.5 points, hydro −2.5 points.

**C08 2014_price_517** (test C08/2014_price_517, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2014 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 3 up and 2 down; 111,746 coefficients changed, in wind and solar output rows (109,168 rows)
- Mix: generation share: coal −17.6 points, solar +17.1 points, gas −9.5 points, wind +5.9 points, hydrogen +5.5 points, hydro −1.4 points.

**C08 2014_nuc_price_517** (test C08/2014_nuc_price_517, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2014 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,346 coefficients changed, in wind and solar output rows (109,168 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.1 points, gas −9.5 points, hydrogen +4.7 points, nuclear +4.5 points, wind +4.1 points, hydro −1.2 points.

**C08 2015_price_517** (test C08/2015_price_517, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2015 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, reserve margins 3 up and 2 down; 111,996 coefficients changed, in wind and solar output rows (109,189 rows)
- Mix: generation share: solar +20.6 points, coal −17.6 points, gas −9.3 points, hydrogen +5.1 points, wind +3.6 points, hydro −2.5 points.

**C08 2015_nuc_price_517** (test C08/2015_nuc_price_517, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2015 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 5 up; 199,596 coefficients changed, in wind and solar output rows (109,189 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +17.9 points, coal −17.6 points, gas −9.3 points, nuclear +4.8 points, hydrogen +4.5 points, hydro −2.3 points, wind +2.0 points.

**C08 2016_price_517** (test C08/2016_price_517, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2016 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, reserve margins 1 up and 4 down; 111,905 coefficients changed, in wind and solar output rows (109,323 rows)
- Mix: generation share: solar +20.1 points, coal −17.6 points, gas −9.2 points, wind +5.3 points, hydrogen +4.0 points, hydro −2.5 points.

**C08 2016_nuc_price_517** (test C08/2016_nuc_price_517, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2016 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,505 coefficients changed, in wind and solar output rows (109,323 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +17.8 points, coal −17.6 points, gas −9.2 points, nuclear +4.6 points, hydrogen +3.4 points, wind +3.3 points, hydro −2.4 points.

**C08 2017_price_517** (test C08/2017_price_517, test file 5a2834461c, model eebb04bd0a)

- Label: Weather year 2017 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
- Mix: generation share: solar +23.6 points, coal −17.6 points, gas −9.5 points, hydrogen +6.8 points, wind −1.7 points, hydro −1.5 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2019_price_300 | -17.58 | -4.68 | +0.00 | -1.94 | +22.20 | +2.00 | +0.00 |
| Which year's weather | 2021_nuc_price_300 | -17.58 | -2.75 | +0.00 | -2.04 | +15.33 | +1.98 | +5.05 |
| Which year's weather | 2017_price_400 | -17.58 | -6.57 | +3.71 | -1.51 | +23.49 | -1.55 | +0.00 |
| Which year's weather | 2014_nuc_price_400 | -17.58 | -6.99 | +2.02 | -1.26 | +15.42 | +3.96 | +4.43 |
| Which year's weather | 2012_price_517 | -17.58 | -9.42 | +5.51 | -1.56 | +15.56 | +7.48 | +0.00 |
| Which year's weather | 2012_nuc_price_517 | -17.58 | -9.40 | +5.04 | -1.37 | +12.82 | +5.40 | +5.09 |
| Which year's weather | 2013_price_517 | -17.58 | -9.60 | +5.80 | -2.68 | +17.43 | +6.63 | +0.00 |
| Which year's weather | 2013_nuc_price_517 | -17.58 | -9.61 | +5.40 | -2.49 | +14.96 | +4.78 | +4.54 |
| Which year's weather | 2014_price_517 | -17.58 | -9.51 | +5.48 | -1.41 | +17.08 | +5.94 | +0.00 |
| Which year's weather | 2014_nuc_price_517 | -17.58 | -9.51 | +4.70 | -1.22 | +15.08 | +4.08 | +4.46 |
| Which year's weather | 2015_price_517 | -17.58 | -9.30 | +5.12 | -2.45 | +20.57 | +3.65 | +0.00 |
| Which year's weather | 2015_nuc_price_517 | -17.58 | -9.32 | +4.49 | -2.30 | +17.94 | +2.02 | +4.75 |
| Which year's weather | 2016_price_517 | -17.58 | -9.21 | +3.96 | -2.53 | +20.10 | +5.26 | +0.00 |
| Which year's weather | 2016_nuc_price_517 | -17.58 | -9.21 | +3.36 | -2.35 | +17.83 | +3.33 | +4.61 |
| Which year's weather | 2017_price_517 | -17.58 | -9.50 | +6.76 | -1.51 | +23.55 | -1.74 | +0.00 |
