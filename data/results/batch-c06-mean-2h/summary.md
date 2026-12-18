# Batch results: batch-c06-mean-2h.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How finely the model looks at time | mean_2h | NUC | -365 | -1.12 | either | pass | 1.2e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C06 mean_2h (-1.12%)

## Label and change record

**C06 mean_2h** (test C06/mean_2h, test file 81ec8946be, model f186c79d0a)

- Label: The same 2-hour steps, but each step's demand, wind, solar and hydro inflow are the average of its four half-hours instead of the last half-hour alone. Expected cost: either.
- Record: traces at the same 2 h steps, made by mean of each step's half-hours (structural: 176,923 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 29,969 up and 35,731 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 5 up; 115,383 coefficients changed, in wind and solar output rows (111,208 rows)
- Mix: generation share: wind −0.7 points, solar +0.7 points, coal +0.09 points, gas −0.07 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How finely the model looks at time | mean_2h | +0.09 | -0.07 | +0.00 | -0.01 | +0.70 | -0.71 | +0.00 |
