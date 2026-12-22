# Batch results: batch-p32.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| If the first nuclear plants are built | csiro_price_340 | NUC | +9,943 | +30.64 | either | pass | 0.000179 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_360 | NUC | +10,135 | +31.23 | either | pass | 0.000192 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_430 | NUC | +10,564 | +32.56 | either | pass | 8.8e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_380 | NUC | +10,305 | +31.76 | either | pass | 0.0 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_460 | NUC | +10,645 | +32.81 | either | pass | 8.1e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_200 | NUC | +8,193 | +25.25 | either | pass | 7.6e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_280 | NUC | +9,268 | +28.56 | either | pass | 0.000254 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_370 | NUC | +10,222 | +31.50 | either | pass | 4.4e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_390_r10 | NUC | +22,304 | +68.74 | either | pass | 6.8e-05 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_360 | NUC | +7,051 | +21.73 | either | pass | 0.000239 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_340 | NUC | +6,850 | +21.11 | either | pass | 0.00016 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_380 | NUC | +7,226 | +22.27 | either | pass | 0.000205 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_410 | NUC | +7,419 | +22.86 | either | pass | 0.000257 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_200 | NUC | +4,990 | +15.38 | either | pass | 8.2e-05 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_280 | NUC | +6,128 | +18.89 | either | pass | 0.000242 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_350 | NUC | +6,956 | +21.44 | either | pass | 0.0001 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C01 csiro_price_390_r10 (+68.74%), C01 csiro_price_460 (+32.81%), C01 csiro_price_430 (+32.56%)

## Label and change record

**C01 csiro_price_340** (test C01/csiro_price_340, test file 51739b537e, model d3df0549fe)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 340 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 340 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.6 points, nuclear +5.5 points, gas −3.9 points, wind +2.1 points, hydro −0.7 points.

**C01 csiro_price_360** (test C01/csiro_price_360, test file 51739b537e, model d3df0549fe)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 360 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 360 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.9 points, nuclear +5.4 points, gas −4.8 points, wind +2.0 points, hydrogen +0.7 points, hydro −0.7 points.

**C01 csiro_price_430** (test C01/csiro_price_430, test file 51739b537e, model d3df0549fe)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 430 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 430 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.2 points, gas −8.6 points, nuclear +5.3 points, hydrogen +4.4 points, wind +1.9 points, hydro −0.6 points.

**C01 csiro_price_380** (test C01/csiro_price_380, test file 51739b537e, model d3df0549fe)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 380 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 380 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.0 points, gas −5.5 points, nuclear +5.4 points, wind +2.0 points, hydrogen +1.3 points, hydro −0.7 points.

**C01 csiro_price_460** (test C01/csiro_price_460, test file 51739b537e, model d3df0549fe)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 460 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 460 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.2 points, gas −8.8 points, nuclear +5.3 points, hydrogen +4.5 points, wind +1.9 points, hydro −0.7 points.

**C01 csiro_price_200** (test C01/csiro_price_200, test file 51739b537e, model d3df0549fe)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 200 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 200 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +11.6 points, nuclear +6.1 points, wind +1.4 points, gas −1.2 points, hydro −0.3 points.

**C01 csiro_price_280** (test C01/csiro_price_280, test file 51739b537e, model d3df0549fe)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 280 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 280 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +13.3 points, nuclear +5.8 points, gas −2.8 points, wind +1.8 points, hydro −0.5 points.

**C01 csiro_price_370** (test C01/csiro_price_370, test file 51739b537e, model d3df0549fe)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 370 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 370 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.0 points, nuclear +5.4 points, gas −5.0 points, wind +2.0 points, hydrogen +0.9 points, hydro −0.6 points.

**C01 csiro_price_390_r10** (test C01/csiro_price_390_r10, test file 51739b537e, model d3df0549fe)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 390 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 1.32 to 1.54 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; carbon price of 390 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 9,222 $m a year
- Mix: generation share: coal −17.6 points, solar +12.7 points, nuclear +6.1 points, gas −4.9 points, hydrogen +3.5 points, wind +0.6 points, hydro −0.3 points.

**C20 price_360** (test C20/price_360, test file 51739b537e, model d3df0549fe)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 360 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 360 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +16.7 points, wind +5.0 points, gas −4.3 points, hydrogen +1.0 points, hydro −0.9 points.

**C20 price_340** (test C20/price_340, test file 51739b537e, model d3df0549fe)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 340 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 340 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +16.4 points, wind +5.2 points, gas −3.1 points, hydro −0.9 points.

**C20 price_380** (test C20/price_380, test file 51739b537e, model d3df0549fe)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 380 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 380 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +17.0 points, gas −5.0 points, wind +4.9 points, hydrogen +1.6 points, hydro −0.9 points.

**C20 price_410** (test C20/price_410, test file 51739b537e, model d3df0549fe)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 410 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 410 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +17.1 points, gas −7.6 points, wind +4.9 points, hydrogen +4.1 points, hydro −0.9 points.

**C20 price_200** (test C20/price_200, test file 51739b537e, model d3df0549fe)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 200 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 200 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +14.4 points, wind +4.3 points, hydro −0.6 points, gas −0.5 points.

**C20 price_280** (test C20/price_280, test file 51739b537e, model d3df0549fe)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 280 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 280 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +15.5 points, wind +5.0 points, gas −2.2 points, hydro −0.8 points.

**C20 price_350** (test C20/price_350, test file 51739b537e, model d3df0549fe)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +16.6 points, wind +5.1 points, gas −4.0 points, hydro −0.9 points, hydrogen +0.8 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| If the first nuclear plants are built | csiro_price_340 | -17.58 | -3.94 | +0.00 | -0.66 | +14.57 | +2.15 | +5.45 |
| If the first nuclear plants are built | csiro_price_360 | -17.58 | -4.80 | +0.71 | -0.68 | +14.94 | +2.00 | +5.41 |
| If the first nuclear plants are built | csiro_price_430 | -17.58 | -8.61 | +4.37 | -0.64 | +15.25 | +1.89 | +5.32 |
| If the first nuclear plants are built | csiro_price_380 | -17.58 | -5.49 | +1.29 | -0.67 | +15.04 | +2.04 | +5.36 |
| If the first nuclear plants are built | csiro_price_460 | -17.58 | -8.77 | +4.55 | -0.65 | +15.22 | +1.90 | +5.32 |
| If the first nuclear plants are built | csiro_price_200 | -17.58 | -1.22 | +0.00 | -0.34 | +11.62 | +1.39 | +6.12 |
| If the first nuclear plants are built | csiro_price_280 | -17.58 | -2.83 | +0.00 | -0.51 | +13.35 | +1.79 | +5.78 |
| If the first nuclear plants are built | csiro_price_370 | -17.58 | -5.04 | +0.90 | -0.63 | +15.00 | +1.98 | +5.38 |
| If the first nuclear plants are built | csiro_price_390_r10 | -17.58 | -4.86 | +3.46 | -0.32 | +12.68 | +0.56 | +6.06 |
| A fixed mix, or the cheapest mix | price_360 | -17.58 | -4.26 | +0.99 | -0.89 | +16.71 | +5.03 | +0.00 |
| A fixed mix, or the cheapest mix | price_340 | -17.58 | -3.15 | +0.00 | -0.86 | +16.41 | +5.18 | +0.00 |
| A fixed mix, or the cheapest mix | price_380 | -17.58 | -5.03 | +1.60 | -0.91 | +16.99 | +4.93 | +0.00 |
| A fixed mix, or the cheapest mix | price_410 | -17.58 | -7.59 | +4.11 | -0.91 | +17.09 | +4.87 | +0.00 |
| A fixed mix, or the cheapest mix | price_200 | -17.58 | -0.50 | +0.00 | -0.64 | +14.43 | +4.28 | +0.00 |
| A fixed mix, or the cheapest mix | price_280 | -17.58 | -2.20 | +0.00 | -0.76 | +15.49 | +5.05 | +0.00 |
| A fixed mix, or the cheapest mix | price_350 | -17.58 | -4.01 | +0.81 | -0.86 | +16.59 | +5.06 | +0.00 |
