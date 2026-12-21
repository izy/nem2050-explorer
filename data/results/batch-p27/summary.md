# Batch results: batch-p27.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A fixed mix, or the cheapest mix | price_38 | NUC | +1,731 | +5.33 | either | pass | 0.000105 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_139 | NUC | +3,976 | +12.25 | either | pass | 0.000157 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_25 | NUC | +4,785 | +14.75 | either | pass | 5.7e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_38 | NUC | +5,217 | +16.08 | either | pass | 0.000183 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C01 csiro_price_38 (+16.08%), C01 csiro_price_25 (+14.75%), C20 price_139 (+12.25%)

## Label and change record

**C20 price_38** (test C20/price_38, test file 0fa49d0fed, model de138ef193)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 38 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 38 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −11.3 points, solar +6.2 points, gas +2.7 points, wind +2.6 points, hydro −0.1 points.

**C20 price_139** (test C20/price_139, test file 0fa49d0fed, model de138ef193)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 139 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 139 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +12.5 points, wind +4.5 points, gas +1.1 points, hydro −0.6 points.

**C01 csiro_price_25** (test C01/csiro_price_25, test file 0fa49d0fed, model de138ef193)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 25 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 25 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −11.5 points, nuclear +7.3 points, solar +2.5 points, gas +2.2 points, wind −0.5 points, hydro −0.04 points.

**C01 csiro_price_38** (test C01/csiro_price_38, test file 0fa49d0fed, model de138ef193)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 38 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 38 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −13.4 points, nuclear +7.1 points, solar +4.1 points, gas +2.1 points, wind +0.2 points, hydro −0.06 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A fixed mix, or the cheapest mix | price_38 | -11.32 | +2.69 | +0.00 | -0.15 | +6.16 | +2.61 | +0.00 |
| A fixed mix, or the cheapest mix | price_139 | -17.58 | +1.13 | +0.00 | -0.56 | +12.50 | +4.51 | +0.00 |
| If the first nuclear plants are built | csiro_price_25 | -11.53 | +2.23 | +0.00 | -0.04 | +2.53 | -0.47 | +7.29 |
| If the first nuclear plants are built | csiro_price_38 | -13.45 | +2.06 | +0.00 | -0.06 | +4.11 | +0.21 | +7.13 |
