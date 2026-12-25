# Batch results: batch-p42.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2019_price_300_gas_15 | NUC | +2,765 | +8.52 | either | pass | 0.000198 | the answer is the NUC's | yes |
| Which year's weather | 2012_price_400_r5 | | | | | | | | not yet solved |
| Which year's weather | 2023_price_100_gas_15 | NUC | +2,678 | +8.25 | either | pass | 5.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2013_nuc_price_300_r5 | NUC | +1,648 | +5.08 | either | pass | 0.000152 | the answer is the NUC's | yes |
| Which year's weather | 2021_price_517_gas_11 | NUC | +6,371 | +19.64 | either | pass | 3.6e-05 | the answer is the NUC's | yes |
| Which year's weather | 2015_nuc_price_100_r5 | NUC | -1,144 | -3.53 | either | pass | 7.6e-05 | the answer is the NUC's | yes |
| Which year's weather | 2024_price_400_renewables_m0_5 | NUC | +5,791 | +17.85 | either | pass | 0.000185 | the answer is the NUC's | yes |
| Which year's weather | 2022_nuc_price_250_r10 | NUC | +18,613 | +57.36 | either | pass | 0.000215 | the answer is the NUC's | yes |
| Which year's weather | 2016_price_300_tx_1_5 | NUC | +6,689 | +20.62 | either | pass | 0.000202 | the answer is the NUC's | yes |
| Which year's weather | 2018_nuc_price_450_gas_15 | NUC | +7,609 | +23.45 | either | pass | 0.00011 | the answer is the NUC's | yes |
| Which year's weather | 2014_price_350_r10 | NUC | +13,513 | +41.65 | either | pass | 0.000298 | the answer is the NUC's | yes |
| Which year's weather | 2017_price_350_gas_15_r8 | NUC | +10,260 | +31.62 | either | pass | 0.000293 | the answer is the NUC's | yes |
| Which year's weather | 2025_price_250_gas_16 | NUC | +5,326 | +16.41 | either | pass | 0.000263 | the answer is the NUC's | yes |
| Which year's weather | 2020_nuc_price_200_renewables_m0_5 | NUC | +5,303 | +16.34 | either | pass | 0.000247 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C08 2022_nuc_price_250_r10 (+57.36%), C08 2014_price_350_r10 (+41.65%), C08 2017_price_350_gas_15_r8 (+31.62%)

## Label and change record

**C08 2019_price_300_gas_15** (test C08/2019_price_300_gas_15, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2019 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e; gas costs 15.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.12 [cost scaling]; carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
- Mix: generation share: solar +22.8 points, coal −17.6 points, gas −5.0 points, hydro −2.0 points, wind +1.8 points.

**C08 2023_price_100_gas_15** (test C08/2023_price_100_gas_15, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2023 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e; gas costs 15.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.12 [cost scaling]; carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, reserve margins 5 down; 111,688 coefficients changed, in wind and solar output rows (109,224 rows)
- Mix: generation share: coal −17.6 points, solar +13.7 points, wind +7.2 points, hydro −2.4 points, gas −0.9 points.

**C08 2013_nuc_price_300_r5** (test C08/2013_nuc_price_300_r5, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2013 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e; everything new is paid off at 5% a year instead of 7%. Expected cost: either.
- Record: carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 9 technologies × 0.724 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,531 coefficients changed, in wind and solar output rows (109,259 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,663 $m a year
- Mix: generation share: coal −17.6 points, solar +15.5 points, wind +5.4 points, gas −5.1 points, nuclear +4.4 points, hydro −2.6 points.

**C08 2021_price_517_gas_11** (test C08/2021_price_517_gas_11, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2021 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e; gas costs 11.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.821 [cost scaling]; fossil share target removed [changing a limit]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, reserve margins 1 up and 4 down; 111,877 coefficients changed, in wind and solar output rows (109,216 rows)
- Mix: generation share: solar +19.3 points, coal −17.6 points, gas −9.2 points, hydrogen +6.2 points, wind +3.6 points, hydro −2.3 points.

**C08 2015_nuc_price_100_r5** (test C08/2015_nuc_price_100_r5, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2015 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e; everything new is paid off at 5% a year instead of 7%. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 9 technologies × 0.724 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 5 up; 199,596 coefficients changed, in wind and solar output rows (109,189 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,663 $m a year
- Mix: generation share: coal −17.6 points, solar +14.2 points, nuclear +5.4 points, gas −2.0 points, wind +2.0 points, hydro −2.0 points.

**C08 2024_price_400_renewables_m0_5** (test C08/2024_price_400_renewables_m0_5, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2024 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e; solar, wind and battery build costs 50% of the way from CSIRO's to GenCost's Global NZE by 2050 values. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [cost scaling]; fossil share target removed [changing a limit]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, reserve margins 1 up and 4 down; 112,067 coefficients changed, in wind and solar output rows (109,302 rows)
- Mix: generation share: solar +28.7 points, coal −17.6 points, gas −6.2 points, wind −4.4 points, hydro −2.6 points, hydrogen +2.1 points.

**C08 2022_nuc_price_250_r10** (test C08/2022_nuc_price_250_r10, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2022 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 250 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 1.32 to 1.54 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; carbon price of 250 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,246 coefficients changed, in wind and solar output rows (109,162 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 9,222 $m a year
- Mix: generation share: coal −17.6 points, solar +11.0 points, nuclear +5.8 points, wind +1.6 points, hydro −0.7 points, gas −0.08 points.

**C08 2016_price_300_tx_1_5** (test C08/2016_price_300_tx_1_5, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2016 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e; interconnector and renewable zone transmission costs x1.5. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]; carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, reserve margins 1 up and 4 down; 111,905 coefficients changed, in wind and solar output rows (109,323 rows)
- Mix: generation share: solar +18.1 points, coal −17.6 points, wind +4.9 points, gas −3.0 points, hydro −2.5 points.

**C08 2018_nuc_price_450_gas_15** (test C08/2018_nuc_price_450_gas_15, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2018 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 450 $ a tonne of CO2e; gas costs 15.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.12 [cost scaling]; carbon price of 450 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,497 coefficients changed, in wind and solar output rows (109,242 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +18.2 points, coal −17.6 points, gas −9.0 points, nuclear +4.9 points, hydrogen +3.7 points, hydro −1.5 points, wind +1.3 points.

**C08 2014_price_350_r10** (test C08/2014_price_350_r10, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2014 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 3 up and 2 down; 111,746 coefficients changed, in wind and solar output rows (109,168 rows)
- Mix: generation share: coal −17.6 points, solar +13.2 points, wind +6.2 points, gas −3.2 points, hydrogen +2.4 points, hydro −1.0 points.

**C08 2017_price_350_gas_15_r8** (test C08/2017_price_350_gas_15_r8, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2017 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e; gas costs 15.00 $/GJ instead of 13.39 $/GJ; everything new is paid off at 8% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.1 to 1.12 [cost scaling]; storage annual capital charge of 7 technologies × 1.09 to 1.18 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.12 [cost scaling]; transmission annual capital charge × 1.15 [cost scaling]; carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]; discount rate 7% → 8% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
- Mix: generation share: solar +22.3 points, coal −17.6 points, gas −4.5 points, hydrogen +2.7 points, wind −1.6 points, hydro −1.4 points.

**C08 2025_price_250_gas_16** (test C08/2025_price_250_gas_16, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2025 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 250 $ a tonne of CO2e; gas costs 16.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.19 [cost scaling]; carbon price of 250 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, reserve margins 1 up and 4 down; 111,837 coefficients changed, in wind and solar output rows (109,114 rows)
- Mix: generation share: solar +20.2 points, coal −17.6 points, hydro −2.6 points, wind +2.6 points, gas −2.5 points.

**C08 2020_nuc_price_200_renewables_m0_5** (test C08/2020_nuc_price_200_renewables_m0_5, test file eca35dc6ae, model a8b5c1e497)

- Label: Weather year 2020 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 200 $ a tonne of CO2e; solar, wind and battery build costs 50% of the way from CSIRO's to GenCost's Global NZE by 2050 values. Expected cost: either.
- Record: carbon price of 200 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down; right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,459 coefficients changed, in wind and solar output rows (109,246 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +23.1 points, coal −17.6 points, wind −6.8 points, nuclear +5.3 points, gas −2.9 points, hydro −1.2 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2019_price_300_gas_15 | -17.58 | -4.99 | +0.00 | -1.97 | +22.76 | +1.79 | +0.00 |
| Which year's weather | 2023_price_100_gas_15 | -17.58 | -0.95 | +0.00 | -2.36 | +13.71 | +7.18 | +0.00 |
| Which year's weather | 2013_nuc_price_300_r5 | -17.58 | -5.08 | +0.00 | -2.59 | +15.48 | +5.36 | +4.41 |
| Which year's weather | 2021_price_517_gas_11 | -17.58 | -9.16 | +6.16 | -2.31 | +19.28 | +3.61 | +0.00 |
| Which year's weather | 2015_nuc_price_100_r5 | -17.58 | -2.03 | +0.00 | -1.96 | +14.18 | +1.99 | +5.40 |
| Which year's weather | 2024_price_400_renewables_m0_5 | -17.58 | -6.22 | +2.07 | -2.60 | +28.73 | -4.40 | +0.00 |
| Which year's weather | 2022_nuc_price_250_r10 | -17.58 | -0.08 | +0.00 | -0.74 | +10.97 | +1.60 | +5.82 |
| Which year's weather | 2016_price_300_tx_1_5 | -17.58 | -2.95 | +0.00 | -2.46 | +18.12 | +4.86 | +0.00 |
| Which year's weather | 2018_nuc_price_450_gas_15 | -17.58 | -9.01 | +3.74 | -1.53 | +18.16 | +1.31 | +4.91 |
| Which year's weather | 2014_price_350_r10 | -17.58 | -3.16 | +2.39 | -0.99 | +13.17 | +6.17 | +0.00 |
| Which year's weather | 2017_price_350_gas_15_r8 | -17.58 | -4.46 | +2.69 | -1.38 | +22.31 | -1.59 | +0.00 |
| Which year's weather | 2025_price_250_gas_16 | -17.58 | -2.53 | +0.00 | -2.65 | +20.17 | +2.59 | +0.00 |
| Which year's weather | 2020_nuc_price_200_renewables_m0_5 | -17.58 | -2.86 | +0.00 | -1.25 | +23.11 | -6.77 | +5.35 |
