# Batch results: batch-c.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (solved before run_sem.py recorded the 1 MW check; its total cost agreed with trial batch 1's GPU base within 0.0014% (32,447.7 against 32,447.3 $m a year), and that GPU base passed the 1 MW check (worst hour 0.54 MW); it also matches all 46 of CSIRO's published Renewable 70% figures).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2012 | NUC | -935 | -2.88 | either | pass | 0.0 | the answer is the NUC's | yes |
| Which year's weather | 2013 | NUC | -933 | -2.88 | either | pass | 0.0 | the answer is the NUC's | yes |
| Which year's weather | 2014 | NUC | -1,736 | -5.35 | either | pass | 1e-05 | the answer is the NUC's | yes |
| Which year's weather | 2015 | NUC | -927 | -2.86 | either | pass | 0.0 | the answer is the NUC's | yes |
| Which year's weather | 2016 | NUC | -415 | -1.28 | either | pass | 1e-06 | the answer is the NUC's | yes |
| Which year's weather | 2017 | NUC | -285 | -0.88 | either | pass | 0.0 | the answer is the NUC's | yes |
| Which year's weather | 2018 | NUC | -1,675 | -5.16 | either | pass | 0.0 | the answer is the NUC's | yes |
| Which year's weather | 2020 | NUC | -1,284 | -3.96 | either | pass | 5e-06 | the answer is the NUC's | yes |
| Which year's weather | 2021 | NUC | -941 | -2.90 | either | pass | 3.4e-05 | the answer is the NUC's | yes |
| Which year's weather | 2022 | NUC | -1,057 | -3.26 | either | pass | 1.8e-05 | the answer is the NUC's | yes |
| Which year's weather | 2023 | NUC | -336 | -1.04 | either | pass | 0.0 | the answer is the NUC's | yes |
| Which year's weather | 2024 | NUC | -501 | -1.54 | either | pass | 0.0 | the answer is the NUC's | yes |
| Which year's weather | 2025 | NUC | -842 | -2.60 | either | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C08 2014 (-5.35%), C08 2018 (-5.16%), C08 2020 (-3.96%)

## Label and change record

**C08 2012** (test C08/2012, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2012 instead of 2011. Expected cost: either.
- Record: weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 4 up and 1 down; 111,661 coefficients changed, in wind and solar output rows (109,266 rows)
- Mix: generation share: solar +1.4 points, gas −0.9 points, hydro −0.8 points, coal +0.6 points, wind −0.2 points.

**C08 2013** (test C08/2013, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2013 instead of 2011. Expected cost: either.
- Record: weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,931 coefficients changed, in wind and solar output rows (109,259 rows)
- Mix: generation share: solar +5.2 points, wind −2.9 points, hydro −1.8 points, coal −0.6 points, gas +0.1 points.

**C08 2014** (test C08/2014, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2014 instead of 2011. Expected cost: either.
- Record: weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 3 up and 2 down; 111,746 coefficients changed, in wind and solar output rows (109,168 rows)
- Mix: generation share: solar +0.8 points, coal −0.4 points, hydro −0.3 points, wind −0.3 points, gas +0.2 points.

**C08 2015** (test C08/2015, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2015 instead of 2011. Expected cost: either.
- Record: weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 3 up and 2 down; 111,996 coefficients changed, in wind and solar output rows (109,189 rows)
- Mix: generation share: solar +5.9 points, wind −3.7 points, hydro −1.8 points, gas −0.3 points, coal −0.1 points.

**C08 2016** (test C08/2016, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2016 instead of 2011. Expected cost: either.
- Record: weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,905 coefficients changed, in wind and solar output rows (109,323 rows)
- Mix: generation share: solar +5.2 points, wind −2.9 points, hydro −1.8 points, gas −0.3 points, coal −0.2 points.

**C08 2017** (test C08/2017, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2017 instead of 2011. Expected cost: either.
- Record: weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down; 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
- Mix: generation share: solar +5.7 points, wind −4.7 points, coal −1.8 points, gas +1.4 points, hydro −0.5 points.

**C08 2018** (test C08/2018, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2018 instead of 2011. Expected cost: either.
- Record: weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,897 coefficients changed, in wind and solar output rows (109,242 rows)
- Mix: generation share: solar +5.3 points, wind −4.1 points, hydro −0.9 points, gas −0.6 points, coal +0.2 points.

**C08 2020** (test C08/2020, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2020 instead of 2011. Expected cost: either.
- Record: weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,859 coefficients changed, in wind and solar output rows (109,246 rows)
- Mix: generation share: solar +7.2 points, wind −6.0 points, hydro −0.7 points, coal −0.3 points, gas −0.2 points.

**C08 2021** (test C08/2021, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2021 instead of 2011. Expected cost: either.
- Record: weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,877 coefficients changed, in wind and solar output rows (109,216 rows)
- Mix: generation share: solar +5.2 points, wind −3.4 points, hydro −1.4 points, coal −0.7 points, gas +0.3 points.

**C08 2022** (test C08/2022, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2022 instead of 2011. Expected cost: either.
- Record: weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,646 coefficients changed, in wind and solar output rows (109,162 rows)
- Mix: generation share: gas −1.1 points, coal +0.9 points, solar +0.8 points, hydro −0.4 points, wind −0.1 points.

**C08 2023** (test C08/2023, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2023 instead of 2011. Expected cost: either.
- Record: weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 5 down; 111,688 coefficients changed, in wind and solar output rows (109,224 rows)
- Mix: generation share: solar +2.3 points, hydro −2.0 points, gas −0.9 points, coal +0.6 points, wind +0.09 points.

**C08 2024** (test C08/2024, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2024 instead of 2011. Expected cost: either.
- Record: weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 112,067 coefficients changed, in wind and solar output rows (109,302 rows)
- Mix: generation share: solar +9.5 points, wind −7.4 points, hydro −1.4 points, coal −1.1 points, gas +0.4 points.

**C08 2025** (test C08/2025, test file 3c82a2d4e1, model 6348b0bd18)

- Label: Weather year 2025 instead of 2011. Expected cost: either.
- Record: weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,837 coefficients changed, in wind and solar output rows (109,114 rows)
- Mix: generation share: solar +5.5 points, wind −3.2 points, hydro −1.8 points, gas −0.5 points, coal +0.03 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2012 | +0.55 | -0.87 | +0.00 | -0.83 | +1.41 | -0.25 | +0.00 |
| Which year's weather | 2013 | -0.60 | +0.14 | +0.00 | -1.84 | +5.21 | -2.90 | +0.00 |
| Which year's weather | 2014 | -0.44 | +0.24 | +0.00 | -0.31 | +0.78 | -0.26 | +0.00 |
| Which year's weather | 2015 | -0.10 | -0.28 | +0.00 | -1.82 | +5.93 | -3.73 | +0.00 |
| Which year's weather | 2016 | -0.17 | -0.30 | +0.00 | -1.76 | +5.17 | -2.94 | +0.00 |
| Which year's weather | 2017 | -1.79 | +1.36 | +0.00 | -0.47 | +5.65 | -4.74 | +0.00 |
| Which year's weather | 2018 | +0.23 | -0.55 | +0.00 | -0.89 | +5.29 | -4.08 | +0.00 |
| Which year's weather | 2020 | -0.28 | -0.19 | +0.00 | -0.70 | +7.22 | -6.05 | +0.00 |
| Which year's weather | 2021 | -0.74 | +0.33 | +0.00 | -1.41 | +5.21 | -3.40 | +0.00 |
| Which year's weather | 2022 | +0.89 | -1.15 | +0.00 | -0.43 | +0.82 | -0.13 | +0.00 |
| Which year's weather | 2023 | +0.59 | -0.95 | +0.00 | -2.01 | +2.27 | +0.09 | +0.00 |
| Which year's weather | 2024 | -1.11 | +0.37 | +0.00 | -1.40 | +9.54 | -7.41 | +0.00 |
| Which year's weather | 2025 | +0.03 | -0.48 | +0.00 | -1.84 | +5.51 | -3.21 | +0.00 |
