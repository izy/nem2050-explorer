# Trial batch results: trial-1.json, from Ren70

Base (GPU): total cost 32,447.3 $m a year (the solve's objective); 32,149.9 $m and 127.47 $/MWh in the SEM reporting view; hourly balance worst 0.541 MW.

| Assumption | Case | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC re-check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Discount rate | low | -9,451 | -29.13 | down | pass | 0.097 | agrees (-0.0012%) | yes |
| Discount rate | high | +7,388 | +22.77 | up | pass | 0.979 | agrees (-0.0014%) | yes |
| Nuclear: the first plants are built (first-of-a-kind premium) | low | +1,001 | +3.08 | either | pass | 0.011 | agrees (-0.0015%) | yes |
| Nuclear: the first plants are built (first-of-a-kind premium) | high | +4,602 | +14.18 | either | pass | 0.011 | agrees (-0.0014%) | yes |
| Nuclear: the first plants are built (first-of-a-kind premium) | allowed_no_foak | -0 | -0.00 | down | pass | 0.102 | covered by the batch | yes |
| Coal limits and price | coal_easier | -1,107 | -3.41 | down | pass | 0.029 | agrees (-0.0007%) | yes |
| Coal limits and price | coal_harder | +608 | +1.87 | up | pass | 0.019 | covered by the batch | yes |
| Storage costs | low | -517 | -1.59 | down | pass | 0.101 | agrees (-0.0014%) | yes |
| Storage costs | high | +190 | +0.59 | up | pass | 0.281 | agrees (-0.0014%) | yes |
| Technology build costs | low | -1,036 | -3.19 | either | pass | 0.127 | agrees (-0.0005%) | yes |
| Technology build costs | high | +1,127 | +3.47 | either | pass | 0.456 | agrees (-0.0015%) | yes |
| Weather year | 2019 | -1,778 | -5.48 | either | pass | 0.001 | agrees (+0.0000%) | yes |
| Weather year | 2011 | -0 | -0.00 | either | pass | 0.049 | agrees (-0.0015%) | yes |

## For review

- Held: none.
- Biggest movers: C05 low (-29.13%), C05 high (+22.77%), C01 high (+14.18%)

## Label and change record

**C05 low** (test C05/low, test file 3c82a2d4e1, model c06f9981f1)

- Label: Cheaper finance: every new power station, storage plant and transmission line is paid off at 3% a year instead of 7%. Expected cost: down.
- Record: annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: gas −5.5 points, coal +4.9 points, solar +1.2 points, wind −0.5 points, hydro −0.09 points.

**C05 high** (test C05/high, test file 3c82a2d4e1, model c06f9981f1)

- Label: Dearer finance: everything new is paid off at 10% a year instead of 7%. Expected cost: up.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: gas +17.8 points, coal −17.6 points, solar −0.2 points, hydro +0.06 points, wind −0.06 points.

**C01 low** (test C01/low, test file 3c82a2d4e1, model c06f9981f1)

- Label: Nuclear allowed, and the first three nuclear projects built with no first-of-a-kind premium. Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.455 to 0.625 of the data's [forcing a build]
- Built model: right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 3,506 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.07 points.

**C01 high** (test C01/high, test file 3c82a2d4e1, model c06f9981f1)

- Label: Nuclear allowed, and the first three nuclear projects built with a higher first-of-a-kind premium than CSIRO's (160% on the first large plant, 80% on the second, 123% on the first small modular reactor). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 1.12 to 1.18 of the data's [forcing a build]
- Built model: right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 7,107 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.07 points.

**C01 allowed_no_foak** (test C01/allowed_no_foak, test file 3c82a2d4e1, model c06f9981f1)

- Label: Nuclear allowed, with no plants forced to build. Expected cost: down.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- Built model: 87,600 coefficients changed, in hourly output limits (87,600 rows)
- Mix: the mix barely moves.

**C09 coal_easier** (test C09/coal_easier, test file 3c82a2d4e1, model c06f9981f1)

- Label: Coal and combined-cycle gas plants allowed up to an 89% capacity factor, and coal at GenCost's low price. Expected cost: down.
- Record: fuel price of black coal × 0.681 [cost scaling]; annual capacity factor cap: combined-cycle gas 0.47 → 0.89; black coal 0.64 → 0.89 [changing a limit]; fuel price of black coal with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: hourly generation 131,400 down; 30 coefficients changed, in annual capacity factor limits (30 rows)
- Mix: generation share: solar +1.4 points, wind −1.4 points, coal +0.09 points, gas −0.09 points.

**C09 coal_harder** (test C09/coal_harder, test file 3c82a2d4e1, model c06f9981f1)

- Label: Coal plants limited to a 53% capacity factor instead of 64%. Expected cost: up.
- Record: annual capacity factor cap: black coal 0.64 → 0.53 [changing a limit]
- Built model: 15 coefficients changed, in annual capacity factor limits (15 rows)
- Mix: generation share: coal −14.0 points, gas +13.8 points, solar +0.1 points, wind −0.03 points.

**C16 low** (test C16/low, test file 3c82a2d4e1, model c06f9981f1)

- Label: Cheaper batteries: battery build costs 30% to 34% lower (GenCost's fastest-falling path); pumped hydro unchanged. Expected cost: down.
- Record: storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]
- Built model: costs changed: storage capacity 45 down
- Mix: generation share: solar +3.9 points, wind −3.7 points, gas −0.8 points, coal +0.7 points.

**C16 high** (test C16/high, test file 3c82a2d4e1, model c06f9981f1)

- Label: Dearer storage: batteries 13% to 15% dearer (GenCost's slowest-falling path) and pumped hydro 75% dearer. Expected cost: up.
- Record: storage capital cost of 6 technologies × 1.13 to 1.75 [cost scaling]
- Built model: costs changed: storage capacity 90 up
- Mix: generation share: solar −0.9 points, wind +0.9 points, gas +0.3 points, coal −0.3 points.

**C12 low** (test C12/low, test file 3c82a2d4e1, model c06f9981f1)

- Label: Build costs from GenCost's fastest-falling path (Global NZE by 2050): solar, wind, batteries and both CCS plants cheaper; coal, gas, hydrogen engines and nuclear slightly dearer; pumped hydro unchanged. Expected cost: either.
- Record: storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]; capital cost of 7 technologies × 0.85 to 1.01 [cost scaling]; capital cost of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 105 up and 90 down, storage capacity 45 down
- Mix: generation share: solar +6.7 points, wind −6.4 points, gas −0.9 points, coal +0.6 points.

**C12 high** (test C12/high, test file 3c82a2d4e1, model c06f9981f1)

- Label: Build costs from GenCost's slowest-falling path (Current policies): solar, wind, batteries, both CCS plants and small nuclear dearer; coal, gas, hydrogen engines and large nuclear slightly cheaper; pumped hydro unchanged. Expected cost: either.
- Record: storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.13 to 1.15 [cost scaling]; capital cost of 7 technologies × 0.99 to 1.15 [cost scaling]; capital cost of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 105 up and 90 down, storage capacity 45 up
- Mix: generation share: solar −1.3 points, wind +1.3 points, gas +0.3 points, coal −0.3 points.

**C08 2019** (test C08/2019, test file 3c82a2d4e1, model c06f9981f1)

- Label: Weather year 2019 instead of 2011. Expected cost: either.
- Record: weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down; 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
- Mix: generation share: solar +3.5 points, wind −1.9 points, hydro −1.2 points, gas −0.5 points, coal +0.2 points.

**C08 2011** (test C08/2011, test file 3c82a2d4e1, model c06f9981f1)

- Label: Weather year 2011, the base's own year, set explicitly as a control: nothing should change. Expected cost: either.
- Record: nothing changed
- Built model: no difference: the built model is the base's
- Mix: the mix barely moves.

Mix thresholds (largest GPU and NUC generation share gap, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points (GPU):

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Discount rate | low | +4.86 | -5.48 | +0.00 | -0.09 | +1.17 | -0.47 | +0.00 |
| Discount rate | high | -17.58 | +17.82 | +0.00 | +0.06 | -0.23 | -0.06 | +0.00 |
| Nuclear: the first plants are built (first-of-a-kind premium) | low | +1.59 | -1.46 | +0.00 | +0.07 | -2.60 | -5.07 | +7.46 |
| Nuclear: the first plants are built (first-of-a-kind premium) | high | +1.59 | -1.46 | +0.00 | +0.07 | -2.60 | -5.07 | +7.46 |
| Nuclear: the first plants are built (first-of-a-kind premium) | allowed_no_foak | -0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Coal limits and price | coal_easier | +0.09 | -0.09 | +0.00 | +0.01 | +1.40 | -1.40 | +0.00 |
| Coal limits and price | coal_harder | -13.96 | +13.84 | +0.00 | +0.01 | +0.13 | -0.03 | +0.00 |
| Storage costs | low | +0.66 | -0.81 | +0.00 | +0.01 | +3.88 | -3.74 | +0.00 |
| Storage costs | high | -0.32 | +0.33 | +0.00 | +0.00 | -0.95 | +0.94 | +0.00 |
| Technology build costs | low | +0.62 | -0.87 | +0.00 | -0.02 | +6.70 | -6.43 | +0.00 |
| Technology build costs | high | -0.26 | +0.29 | +0.00 | +0.01 | -1.32 | +1.28 | +0.00 |
| Weather year | 2019 | +0.21 | -0.48 | +0.00 | -1.24 | +3.45 | -1.93 | +0.00 |
| Weather year | 2011 | -0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |

NUC re-checks against the GPU answers:

| Case | Total cost GPU vs NUC | Reporting-view cost | Rows within allowance | NUC ended | Agrees |
| --- | --- | --- | --- | --- | --- |
| base | -0.0014% | -0.0017% | 46/46 | Optimal | yes |
| C05 low | -0.0012% | -0.0012% | 46/46 | Optimal | yes |
| C05 high | -0.0014% | -0.0014% | 46/46 | Optimal | yes |
| C01 low | -0.0015% | -0.0016% | 46/46 | Optimal | yes |
| C01 high | -0.0014% | -0.0015% | 46/46 | Optimal | yes |
| C09 coal_easier | -0.0007% | -0.0005% | 46/46 | Optimal | yes |
| C16 low | -0.0014% | -0.0017% | 46/46 | Optimal | yes |
| C16 high | -0.0014% | -0.0013% | 46/46 | Optimal | yes |
| C12 low | -0.0005% | -0.0006% | 46/46 | Optimal | yes |
| C12 high | -0.0015% | -0.0016% | 46/46 | Optimal | yes |
| C08 2019 | +0.0000% | -0.0000% | 46/46 | Time limit reached, accepted at gap 3.3e-09 | yes |
| C08 2011 | -0.0015% | -0.0016% | 46/46 | Optimal | yes |
