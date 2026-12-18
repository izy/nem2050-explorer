# Batch results: batch-g-multi-year.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | multi_year | NUC | -90 | -0.28 | either | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C08 multi_year (-0.28%)

## Label and change record

**C08 multi_year** (test C08/multi_year, test file 41eb1472ec, model 66a7bd5a69)

- Label: One system that must get through the weather of 2011, 2017 and 2019. Expected cost: either.
- Record: one system run through weather years 2011, 2017, 2019 instead of 2011 (structural: 382,929 weather values) [swapping data]
- Built model: time periods 4,380 → 13,140 (structural); size 4,993,628 rows and 3,351,210 columns → 14,980,328 and 10,052,610; columns added: hourly flows between regions 1,971,000, hourly generation 1,708,200, storage discharge 919,800, storage charging 919,800, storage levels 919,800, hydro output 131,400, hydro storage levels 131,400; rows added: transmission flow limits 1,971,000, hourly output limits 1,182,600, hourly minimum output rows 1,182,600, ConMaxElecStateOfCharge 919,800, ConMaxElecDischarSoC 919,800, ConMaxElecDischarPower 919,800, ConMaxElecCharPower 919,800, storage balances 919,590, wind and solar output rows 525,600, hourly demand balances 131,400, hydro storage balances 131,400, ConMaxHydroDischarSoC 131,400, hydro output limits 131,400, ConMaxAnnFuelElecProdYear 405, ConStoNetSOCYear 315, ConHydroInitSoCYear 45; rows removed: annual capacity factor limits 135, ConStoNetSOC 105, hydro starting level 15; costs changed: hourly generation 591,300 down; right-hand sides changed: fossil share ceiling 1 up, fossil share floor 1 down, reserve margins 4 down; 1,576,800 coefficients changed, in fossil share ceiling (1 rows), fossil share floor (1 rows)
- Mix: generation share: solar +3.4 points, wind −2.5 points, coal −1.3 points, gas +1.1 points, hydro −0.6 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Which year's weather | multi_year | -1.30 | +1.06 | +0.00 | -0.57 | +3.35 | -2.54 | +0.00 |
