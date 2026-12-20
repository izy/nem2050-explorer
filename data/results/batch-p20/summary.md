# Batch results: batch-p20.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2012_price_50 | NUC | +964 | +2.97 | either | pass | 0.0 | the answer is the NUC's | yes |
| Which year's weather | 2013_price_50 | NUC | +787 | +2.43 | either | pass | 9.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2014_price_50 | NUC | -87 | -0.27 | either | pass | 0.000194 | the answer is the NUC's | yes |
| Which year's weather | 2015_price_50 | NUC | +492 | +1.52 | either | pass | 9.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2016_price_50 | NUC | +1,166 | +3.59 | either | pass | 8e-05 | the answer is the NUC's | yes |
| Which year's weather | 2017_price_50 | NUC | +1,668 | +5.14 | either | pass | 0.000131 | the answer is the NUC's | yes |
| Which year's weather | 2018_price_50 | NUC | -496 | -1.53 | either | pass | 8.2e-05 | the answer is the NUC's | yes |
| Which year's weather | 2020_price_50 | NUC | +216 | +0.67 | either | pass | 0.000187 | the answer is the NUC's | yes |
| Which year's weather | 2021_price_50 | NUC | +819 | +2.52 | either | pass | 0.000128 | the answer is the NUC's | yes |
| Which year's weather | 2022_price_50 | NUC | +670 | +2.07 | either | pass | 2e-06 | the answer is the NUC's | yes |
| Which year's weather | 2023_price_50 | NUC | +1,324 | +4.08 | either | pass | 8.6e-05 | the answer is the NUC's | yes |
| Which year's weather | 2024_price_50 | NUC | +1,413 | +4.36 | either | pass | 0.000169 | the answer is the NUC's | yes |
| Which year's weather | 2025_price_50 | NUC | +1,005 | +3.10 | either | pass | 0.000135 | the answer is the NUC's | yes |
| Which year's weather | 2016_price_25 | NUC | +461 | +1.42 | either | pass | 0.000251 | the answer is the NUC's | yes |
| Which year's weather | 2021_price_60 | NUC | +1,052 | +3.24 | either | pass | 0.0001 | the answer is the NUC's | yes |
| Which year's weather | 2012_price_100 | NUC | +2,021 | +6.23 | either | pass | 6e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C08 2012_price_100 (+6.23%), C08 2017_price_50 (+5.14%), C08 2024_price_50 (+4.36%)

## Label and change record

**C08 2012_price_50** (test C08/2012_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2012 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 4 up and 1 down; 111,661 coefficients changed, in wind and solar output rows (109,266 rows)
- Mix: generation share: coal −17.6 points, solar +8.7 points, wind +5.2 points, gas +4.5 points, hydro −1.0 points.

**C08 2013_price_50** (test C08/2013_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2013 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, reserve margins 1 up and 4 down; 111,931 coefficients changed, in wind and solar output rows (109,259 rows)
- Mix: generation share: coal −17.6 points, solar +12.5 points, gas +4.3 points, wind +2.8 points, hydro −2.0 points.

**C08 2014_price_50** (test C08/2014_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2014 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 3 up and 2 down; 111,746 coefficients changed, in wind and solar output rows (109,168 rows)
- Mix: generation share: coal −17.6 points, solar +8.0 points, wind +7.0 points, gas +3.1 points, hydro −0.6 points.

**C08 2015_price_50** (test C08/2015_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2015 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, reserve margins 3 up and 2 down; 111,996 coefficients changed, in wind and solar output rows (109,189 rows)
- Mix: generation share: coal −17.6 points, solar +13.4 points, wind +3.4 points, gas +2.8 points, hydro −2.0 points.

**C08 2016_price_50** (test C08/2016_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2016 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, reserve margins 1 up and 4 down; 111,905 coefficients changed, in wind and solar output rows (109,323 rows)
- Mix: generation share: coal −17.6 points, solar +13.5 points, gas +3.4 points, wind +2.6 points, hydro −2.0 points.

**C08 2017_price_50** (test C08/2017_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2017 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
- Mix: generation share: coal −16.9 points, solar +13.9 points, gas +5.0 points, wind −1.3 points, hydro −0.7 points.

**C08 2018_price_50** (test C08/2018_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2018 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, reserve margins 1 up and 4 down; 111,897 coefficients changed, in wind and solar output rows (109,242 rows)
- Mix: generation share: coal −17.6 points, solar +15.7 points, gas +2.0 points, hydro −1.1 points, wind +1.0 points.

**C08 2020_price_50** (test C08/2020_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2020 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, reserve margins 1 up and 4 down; 111,859 coefficients changed, in wind and solar output rows (109,246 rows)
- Mix: generation share: coal −17.6 points, solar +17.3 points, gas +2.5 points, wind −1.2 points, hydro −1.0 points.

**C08 2021_price_50** (test C08/2021_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2021 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, reserve margins 1 up and 4 down; 111,877 coefficients changed, in wind and solar output rows (109,216 rows)
- Mix: generation share: coal −17.6 points, solar +10.7 points, gas +5.0 points, wind +3.5 points, hydro −1.6 points.

**C08 2022_price_50** (test C08/2022_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2022 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 1 up and 4 down; 111,646 coefficients changed, in wind and solar output rows (109,162 rows)
- Mix: generation share: coal −15.8 points, solar +9.6 points, wind +3.9 points, gas +2.9 points, hydro −0.7 points.

**C08 2023_price_50** (test C08/2023_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2023 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, reserve margins 5 down; 111,688 coefficients changed, in wind and solar output rows (109,224 rows)
- Mix: generation share: coal −17.6 points, solar +10.7 points, wind +6.8 points, gas +2.3 points, hydro −2.2 points.

**C08 2024_price_50** (test C08/2024_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2024 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, reserve margins 1 up and 4 down; 112,067 coefficients changed, in wind and solar output rows (109,302 rows)
- Mix: generation share: solar +17.8 points, coal −17.6 points, gas +5.1 points, wind −3.6 points, hydro −1.8 points.

**C08 2025_price_50** (test C08/2025_price_50, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2025 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, reserve margins 1 up and 4 down; 111,837 coefficients changed, in wind and solar output rows (109,114 rows)
- Mix: generation share: coal −17.6 points, solar +13.8 points, gas +5.2 points, hydro −2.0 points, wind +0.5 points.

**C08 2016_price_25** (test C08/2016_price_25, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2016 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 25 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 25 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, reserve margins 1 up and 4 down; 111,905 coefficients changed, in wind and solar output rows (109,323 rows)
- Mix: generation share: coal −10.7 points, solar +10.7 points, hydro −1.9 points, wind +1.1 points, gas +0.9 points.

**C08 2021_price_60** (test C08/2021_price_60, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2021 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 60 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 60 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, reserve margins 1 up and 4 down; 111,877 coefficients changed, in wind and solar output rows (109,216 rows)
- Mix: generation share: coal −17.6 points, solar +10.9 points, gas +4.4 points, wind +3.9 points, hydro −1.6 points.

**C08 2012_price_100** (test C08/2012_price_100, test file 0f1f95ca1b, model d91d284d8e)

- Label: Weather year 2012 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 4 up and 1 down; 111,661 coefficients changed, in wind and solar output rows (109,266 rows)
- Mix: generation share: coal −17.6 points, solar +10.4 points, wind +6.2 points, gas +2.1 points, hydro −1.1 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2012_price_50 | -17.57 | +4.55 | +0.00 | -0.97 | +8.74 | +5.24 | +0.00 |
| Which year's weather | 2013_price_50 | -17.58 | +4.27 | +0.00 | -2.04 | +12.54 | +2.81 | +0.00 |
| Which year's weather | 2014_price_50 | -17.58 | +3.13 | +0.00 | -0.63 | +8.03 | +7.05 | +0.00 |
| Which year's weather | 2015_price_50 | -17.58 | +2.76 | +0.00 | -2.01 | +13.42 | +3.41 | +0.00 |
| Which year's weather | 2016_price_50 | -17.58 | +3.43 | +0.00 | -2.01 | +13.53 | +2.63 | +0.00 |
| Which year's weather | 2017_price_50 | -16.85 | +4.98 | +0.00 | -0.70 | +13.91 | -1.34 | +0.00 |
| Which year's weather | 2018_price_50 | -17.58 | +2.04 | +0.00 | -1.12 | +15.67 | +1.00 | +0.00 |
| Which year's weather | 2020_price_50 | -17.58 | +2.47 | +0.00 | -1.04 | +17.34 | -1.19 | +0.00 |
| Which year's weather | 2021_price_50 | -17.58 | +5.01 | +0.00 | -1.61 | +10.71 | +3.46 | +0.00 |
| Which year's weather | 2022_price_50 | -15.77 | +2.92 | +0.00 | -0.66 | +9.62 | +3.90 | +0.00 |
| Which year's weather | 2023_price_50 | -17.58 | +2.29 | +0.00 | -2.23 | +10.68 | +6.84 | +0.00 |
| Which year's weather | 2024_price_50 | -17.58 | +5.12 | +0.00 | -1.75 | +17.84 | -3.63 | +0.00 |
| Which year's weather | 2025_price_50 | -17.58 | +5.22 | +0.00 | -1.98 | +13.80 | +0.54 | +0.00 |
| Which year's weather | 2016_price_25 | -10.71 | +0.86 | +0.00 | -1.88 | +10.66 | +1.07 | +0.00 |
| Which year's weather | 2021_price_60 | -17.58 | +4.40 | +0.00 | -1.64 | +10.91 | +3.91 | +0.00 |
| Which year's weather | 2012_price_100 | -17.58 | +2.07 | +0.00 | -1.09 | +10.37 | +6.23 | +0.00 |
