# Batch results: batch-p21.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2012_nuc | NUC | +2,881 | +8.88 | either | pass | 5.7e-05 | the answer is the NUC's | yes |
| Which year's weather | 2013_nuc | NUC | +2,973 | +9.16 | either | pass | 2.6e-05 | the answer is the NUC's | yes |
| Which year's weather | 2014_nuc | NUC | +2,246 | +6.92 | either | pass | 6.1e-05 | the answer is the NUC's | yes |
| Which year's weather | 2015_nuc | NUC | +3,021 | +9.31 | either | pass | 7.2e-05 | the answer is the NUC's | yes |
| Which year's weather | 2016_nuc | NUC | +3,499 | +10.78 | either | pass | 5.6e-05 | the answer is the NUC's | yes |
| Which year's weather | 2017_nuc | NUC | +3,494 | +10.77 | either | pass | 4.7e-05 | the answer is the NUC's | yes |
| Which year's weather | 2018_nuc | NUC | +2,372 | +7.31 | either | pass | 6.1e-05 | the answer is the NUC's | yes |
| Which year's weather | 2020_nuc | NUC | +2,663 | +8.21 | either | pass | 4.7e-05 | the answer is the NUC's | yes |
| Which year's weather | 2021_nuc | NUC | +3,061 | +9.43 | either | pass | 3.5e-05 | the answer is the NUC's | yes |
| Which year's weather | 2022_nuc | NUC | +2,945 | +9.08 | either | pass | 6.5e-05 | the answer is the NUC's | yes |
| Which year's weather | 2023_nuc | NUC | +3,566 | +10.99 | either | pass | 7.4e-05 | the answer is the NUC's | yes |
| Which year's weather | 2024_nuc | NUC | +3,405 | +10.49 | either | pass | 4.7e-05 | the answer is the NUC's | yes |
| Which year's weather | 2025_nuc | NUC | +3,060 | +9.43 | either | pass | 5.9e-05 | the answer is the NUC's | yes |
| Which year's weather | 2023_nuc_r5 | NUC | -2,484 | -7.66 | either | pass | 7.3e-05 | the answer is the NUC's | yes |
| Which year's weather | 2014_nuc_r10 | NUC | +11,880 | +36.61 | either | pass | 0.000103 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_nuc_price_150 | NUC | +8,267 | +25.48 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_nuc_price_150 | NUC | +7,790 | +24.01 | either | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C08 2014_nuc_r10 (+36.61%), C19 wind_1_3_nuc_price_150 (+25.48%), C19 wind_1_5_nuc_price_150 (+24.01%)

## Label and change record

**C08 2012_nuc** (test C08/2012_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2012 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 5 up; 199,261 coefficients changed, in wind and solar output rows (109,266 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.4 points, wind −5.1 points, coal +2.7 points, gas −2.7 points, solar −1.6 points, hydro −0.8 points.

**C08 2013_nuc** (test C08/2013_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2013 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,531 coefficients changed, in wind and solar output rows (109,259 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.4 points, wind −7.2 points, hydro −1.8 points, solar +1.7 points, gas −1.7 points, coal +1.6 points.

**C08 2014_nuc** (test C08/2014_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2014 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,346 coefficients changed, in wind and solar output rows (109,168 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.4 points, wind −6.0 points, solar −1.1 points, hydro −0.3 points, gas −0.2 points, coal +0.2 points.

**C08 2015_nuc** (test C08/2015_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2015 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 5 up; 199,596 coefficients changed, in wind and solar output rows (109,189 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: wind −8.9 points, nuclear +7.4 points, solar +3.5 points, hydro −1.8 points, gas −0.4 points, coal +0.3 points.

**C08 2016_nuc** (test C08/2016_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2016 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,505 coefficients changed, in wind and solar output rows (109,323 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.4 points, wind −7.0 points, hydro −1.7 points, solar +1.5 points, gas −1.4 points, coal +1.3 points.

**C08 2017_nuc** (test C08/2017_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2017 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,277 coefficients changed, in wind and solar output rows (109,125 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: wind −8.9 points, nuclear +7.4 points, solar +2.1 points, gas −0.4 points, hydro −0.4 points, coal +0.3 points.

**C08 2018_nuc** (test C08/2018_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2018 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down; 199,497 coefficients changed, in wind and solar output rows (109,242 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: wind −9.8 points, nuclear +7.4 points, solar +3.3 points, gas −1.1 points, coal +1.0 points, hydro −0.8 points.

**C08 2020_nuc** (test C08/2020_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2020 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,459 coefficients changed, in wind and solar output rows (109,246 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: wind −10.5 points, nuclear +7.4 points, solar +4.0 points, gas −1.0 points, coal +0.8 points, hydro −0.7 points.

**C08 2021_nuc** (test C08/2021_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2021 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,477 coefficients changed, in wind and solar output rows (109,216 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: wind −8.1 points, nuclear +7.4 points, solar +2.0 points, hydro −1.3 points, gas −0.6 points, coal +0.5 points.

**C08 2022_nuc** (test C08/2022_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2022 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,246 coefficients changed, in wind and solar output rows (109,162 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.4 points, wind −6.2 points, coal +2.7 points, gas −2.6 points, solar −0.9 points, hydro −0.3 points.

**C08 2023_nuc** (test C08/2023_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2023 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,288 coefficients changed, in wind and solar output rows (109,224 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.4 points, wind −4.9 points, gas −2.7 points, coal +2.7 points, hydro −2.0 points, solar −0.5 points.

**C08 2024_nuc** (test C08/2024_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2024 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down; 199,667 coefficients changed, in wind and solar output rows (109,302 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: wind −11.2 points, nuclear +7.3 points, solar +5.6 points, gas −1.4 points, hydro −1.3 points, coal +1.1 points.

**C08 2025_nuc** (test C08/2025_nuc, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2025 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,437 coefficients changed, in wind and solar output rows (109,114 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.3 points, wind −7.2 points, gas −2.1 points, coal +1.9 points, hydro −1.8 points, solar +1.8 points.

**C08 2023_nuc_r5** (test C08/2023_nuc_r5, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2023 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); everything new is paid off at 5% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 0.724 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down; 199,288 coefficients changed, in wind and solar output rows (109,224 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,663 $m a year
- Mix: generation share: nuclear +7.3 points, gas −5.3 points, coal +5.2 points, wind −4.0 points, hydro −1.9 points, solar −1.2 points.

**C08 2014_nuc_r10** (test C08/2014_nuc_r10, test file b58c925c75, model d8dbe23f27)

- Label: Weather year 2014 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 1.32 to 1.54 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 4 up and 1 down; 199,346 coefficients changed, in wind and solar output rows (109,168 rows), hourly output limits (87,600 rows); fixed cost in the objective 0 → 9,222 $m a year
- Mix: generation share: gas +9.9 points, coal −9.7 points, nuclear +7.5 points, wind −4.9 points, solar −2.6 points, hydro −0.2 points.

**C19 wind_1_3_nuc_price_150** (test C19/wind_1_3_nuc_price_150, test file b58c925c75, model d8dbe23f27)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +23.6 points, coal −17.6 points, wind −14.5 points, nuclear +8.0 points, gas +0.9 points, hydro −0.3 points.

**C19 wind_1_5_nuc_price_150** (test C19/wind_1_5_nuc_price_150, test file b58c925c75, model d8dbe23f27)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +20.0 points, coal −17.6 points, wind −9.3 points, nuclear +6.4 points, gas +0.7 points, hydro −0.3 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | 2012_nuc | +2.66 | -2.66 | +0.00 | -0.77 | -1.61 | -5.06 | +7.44 |
| Which year's weather | 2013_nuc | +1.58 | -1.71 | +0.00 | -1.78 | +1.74 | -7.22 | +7.38 |
| Which year's weather | 2014_nuc | +0.21 | -0.24 | +0.00 | -0.27 | -1.10 | -5.99 | +7.39 |
| Which year's weather | 2015_nuc | +0.28 | -0.42 | +0.00 | -1.78 | +3.46 | -8.92 | +7.38 |
| Which year's weather | 2016_nuc | +1.28 | -1.41 | +0.00 | -1.68 | +1.48 | -7.04 | +7.38 |
| Which year's weather | 2017_nuc | +0.28 | -0.40 | +0.00 | -0.40 | +2.06 | -8.92 | +7.38 |
| Which year's weather | 2018_nuc | +1.01 | -1.06 | +0.00 | -0.84 | +3.26 | -9.77 | +7.40 |
| Which year's weather | 2020_nuc | +0.78 | -1.01 | +0.00 | -0.65 | +3.99 | -10.48 | +7.37 |
| Which year's weather | 2021_nuc | +0.52 | -0.55 | +0.00 | -1.34 | +2.04 | -8.09 | +7.42 |
| Which year's weather | 2022_nuc | +2.69 | -2.61 | +0.00 | -0.35 | -0.95 | -6.20 | +7.42 |
| Which year's weather | 2023_nuc | +2.68 | -2.71 | +0.00 | -1.97 | -0.51 | -4.89 | +7.39 |
| Which year's weather | 2024_nuc | +1.05 | -1.42 | +0.00 | -1.33 | +5.59 | -11.19 | +7.30 |
| Which year's weather | 2025_nuc | +1.95 | -2.12 | +0.00 | -1.79 | +1.75 | -7.15 | +7.35 |
| Which year's weather | 2023_nuc_r5 | +5.16 | -5.32 | +0.00 | -1.95 | -1.22 | -3.95 | +7.28 |
| Which year's weather | 2014_nuc_r10 | -9.70 | +9.94 | +0.00 | -0.22 | -2.62 | -4.87 | +7.48 |
| How fast we can build | wind_1_3_nuc_price_150 | -17.58 | +0.90 | +0.00 | -0.35 | +23.57 | -14.50 | +7.96 |
| How fast we can build | wind_1_5_nuc_price_150 | -17.58 | +0.72 | +0.00 | -0.31 | +20.04 | -9.31 | +6.44 |
