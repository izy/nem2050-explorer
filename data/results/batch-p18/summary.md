# Batch results: batch-p18.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2012_price_100 | | | | | | | | not yet solved |
| Which year's weather | 2013_price_100 | NUC | +1,872 | +5.77 | either | pass | 6.8e-05 | the answer is the NUC's | yes |
| Which year's weather | 2014_price_100 | NUC | +912 | +2.81 | either | pass | 6.2e-05 | the answer is the NUC's | yes |
| Which year's weather | 2015_price_100 | NUC | +1,477 | +4.55 | either | pass | 8.7e-05 | the answer is the NUC's | yes |
| Which year's weather | 2016_price_100 | NUC | +2,165 | +6.67 | either | pass | 9e-05 | the answer is the NUC's | yes |
| Which year's weather | 2018_price_100 | NUC | +435 | +1.34 | either | pass | 5.2e-05 | the answer is the NUC's | yes |
| Which year's weather | 2019_price_100 | NUC | +141 | +0.44 | either | pass | 3.4e-05 | the answer is the NUC's | yes |
| Which year's weather | 2020_price_100 | NUC | +1,195 | +3.68 | either | pass | 0.000115 | the answer is the NUC's | yes |
| Which year's weather | 2021_price_100 | NUC | +1,920 | +5.92 | either | pass | 0.000105 | the answer is the NUC's | yes |
| Which year's weather | 2022_price_100 | NUC | +1,720 | +5.30 | either | pass | 2.8e-05 | the answer is the NUC's | yes |
| Which year's weather | 2023_price_100 | NUC | +2,242 | +6.91 | either | pass | 0.000142 | the answer is the NUC's | yes |
| Which year's weather | 2024_price_100 | NUC | +2,547 | +7.85 | either | pass | 1.9e-05 | the answer is the NUC's | yes |
| Which year's weather | 2025_price_100 | NUC | +2,119 | +6.53 | either | pass | 8.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2019_price_50 | NUC | -706 | -2.18 | either | pass | 9.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2022_price_75 | NUC | +1,215 | +3.74 | either | pass | 1.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2013_price_150 | NUC | +2,832 | +8.73 | either | pass | 9.7e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C08 2013_price_150 (+8.73%), C08 2024_price_100 (+7.85%), C08 2023_price_100 (+6.91%)

## Label and change record

**C08 2013_price_100** (test C08/2013_price_100, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2013 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, reserve margins 1 up and 4 down; 111,931 coefficients changed, in wind and solar output rows (109,259 rows)
- Mix: generation share: coal −17.6 points, solar +13.6 points, wind +3.3 points, gas +2.8 points, hydro −2.1 points.

**C08 2014_price_100** (test C08/2014_price_100, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2014 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 3 up and 2 down; 111,746 coefficients changed, in wind and solar output rows (109,168 rows)
- Mix: generation share: coal −17.6 points, solar +9.8 points, wind +7.0 points, gas +1.5 points, hydro −0.8 points.

**C08 2015_price_100** (test C08/2015_price_100, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2015 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, reserve margins 3 up and 2 down; 111,996 coefficients changed, in wind and solar output rows (109,189 rows)
- Mix: generation share: coal −17.6 points, solar +14.9 points, wind +3.4 points, hydro −2.0 points, gas +1.4 points.

**C08 2016_price_100** (test C08/2016_price_100, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2016 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, reserve margins 1 up and 4 down; 111,905 coefficients changed, in wind and solar output rows (109,323 rows)
- Mix: generation share: coal −17.6 points, solar +14.4 points, wind +4.2 points, hydro −2.1 points, gas +1.1 points.

**C08 2018_price_100** (test C08/2018_price_100, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2018 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, reserve margins 1 up and 4 down; 111,897 coefficients changed, in wind and solar output rows (109,242 rows)
- Mix: generation share: coal −17.6 points, solar +16.9 points, wind +1.2 points, hydro −1.2 points, gas +0.7 points.

**C08 2019_price_100** (test C08/2019_price_100, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2019 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
- Mix: generation share: coal −17.6 points, solar +16.1 points, wind +3.6 points, hydro −1.6 points, gas −0.5 points.

**C08 2020_price_100** (test C08/2020_price_100, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2020 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, reserve margins 1 up and 4 down; 111,859 coefficients changed, in wind and solar output rows (109,246 rows)
- Mix: generation share: solar +18.9 points, coal −17.6 points, hydro −1.1 points, wind −1.1 points, gas +0.9 points.

**C08 2021_price_100** (test C08/2021_price_100, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2021 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, reserve margins 1 up and 4 down; 111,877 coefficients changed, in wind and solar output rows (109,216 rows)
- Mix: generation share: coal −17.6 points, solar +12.2 points, wind +4.9 points, gas +2.4 points, hydro −1.8 points.

**C08 2022_price_100** (test C08/2022_price_100, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2022 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 1 up and 4 down; 111,646 coefficients changed, in wind and solar output rows (109,162 rows)
- Mix: generation share: coal −17.6 points, solar +12.0 points, wind +4.6 points, gas +1.8 points, hydro −0.8 points.

**C08 2023_price_100** (test C08/2023_price_100, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2023 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, reserve margins 5 down; 111,688 coefficients changed, in wind and solar output rows (109,224 rows)
- Mix: generation share: coal −17.6 points, solar +12.6 points, wind +7.4 points, hydro −2.3 points, gas −0.09 points.

**C08 2024_price_100** (test C08/2024_price_100, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2024 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, reserve margins 1 up and 4 down; 112,067 coefficients changed, in wind and solar output rows (109,302 rows)
- Mix: generation share: solar +19.0 points, coal −17.6 points, gas +3.0 points, wind −2.5 points, hydro −1.9 points.

**C08 2025_price_100** (test C08/2025_price_100, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2025 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, reserve margins 1 up and 4 down; 111,837 coefficients changed, in wind and solar output rows (109,114 rows)
- Mix: generation share: coal −17.6 points, solar +16.0 points, gas +2.9 points, hydro −2.2 points, wind +0.8 points.

**C08 2019_price_50** (test C08/2019_price_50, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2019 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
- Mix: generation share: coal −17.6 points, solar +14.3 points, wind +3.8 points, hydro −1.5 points, gas +1.0 points.

**C08 2022_price_75** (test C08/2022_price_75, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2022 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 1 up and 4 down; 111,646 coefficients changed, in wind and solar output rows (109,162 rows)
- Mix: generation share: coal −17.6 points, solar +11.0 points, wind +4.4 points, gas +2.9 points, hydro −0.8 points.

**C08 2013_price_150** (test C08/2013_price_150, test file ed08943878, model 469e0f7f60)

- Label: Weather year 2013 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, reserve margins 1 up and 4 down; 111,931 coefficients changed, in wind and solar output rows (109,259 rows)
- Mix: generation share: coal −17.6 points, solar +13.8 points, wind +5.1 points, hydro −2.3 points, gas +0.9 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2013_price_100 | -17.58 | +2.81 | +0.00 | -2.11 | +13.58 | +3.30 | +0.00 |
| Which year's weather | 2014_price_100 | -17.58 | +1.46 | +0.00 | -0.75 | +9.82 | +7.04 | +0.00 |
| Which year's weather | 2015_price_100 | -17.58 | +1.39 | +0.00 | -2.04 | +14.88 | +3.35 | +0.00 |
| Which year's weather | 2016_price_100 | -17.58 | +1.15 | +0.00 | -2.11 | +14.36 | +4.18 | +0.00 |
| Which year's weather | 2018_price_100 | -17.58 | +0.66 | +0.00 | -1.21 | +16.91 | +1.23 | +0.00 |
| Which year's weather | 2019_price_100 | -17.58 | -0.53 | +0.00 | -1.62 | +16.11 | +3.61 | +0.00 |
| Which year's weather | 2020_price_100 | -17.58 | +0.93 | +0.00 | -1.13 | +18.89 | -1.11 | +0.00 |
| Which year's weather | 2021_price_100 | -17.58 | +2.35 | +0.00 | -1.81 | +12.15 | +4.89 | +0.00 |
| Which year's weather | 2022_price_100 | -17.58 | +1.80 | +0.00 | -0.84 | +11.99 | +4.63 | +0.00 |
| Which year's weather | 2023_price_100 | -17.58 | -0.09 | +0.00 | -2.33 | +12.62 | +7.37 | +0.00 |
| Which year's weather | 2024_price_100 | -17.58 | +2.96 | +0.00 | -1.87 | +18.98 | -2.50 | +0.00 |
| Which year's weather | 2025_price_100 | -17.58 | +2.89 | +0.00 | -2.18 | +16.01 | +0.85 | +0.00 |
| Which year's weather | 2019_price_50 | -17.58 | +1.04 | +0.00 | -1.54 | +14.29 | +3.78 | +0.00 |
| Which year's weather | 2022_price_75 | -17.58 | +2.93 | +0.00 | -0.76 | +11.02 | +4.38 | +0.00 |
| Which year's weather | 2013_price_150 | -17.58 | +0.91 | +0.00 | -2.27 | +13.81 | +5.13 | +0.00 |
