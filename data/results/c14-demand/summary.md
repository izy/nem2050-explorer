# Batch results: c14-demand.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How much electricity we use | low | NUC | -5,814 | -17.92 | either | pass | 2.1e-05 | the answer is the NUC's | yes |
| How much electricity we use | high | NUC | +7,842 | +24.17 | either | pass | 1.4e-05 | the answer is the NUC's | yes |
| How much electricity we use | step_final | NUC | -608 | -1.87 | either | pass | 1.3e-05 | the answer is the NUC's | yes |

Measured from another case of the same test (the like-for-like comparison its test file names):

- C14 low against C14 step_final: total cost -5,205 $m a year (-16.35%).
- C14 high against C14 step_final: total cost +8,450 $m a year (+26.54%).

## For review

- Held: none.
- Biggest movers: C14 high (+24.17%), C14 low (-17.92%), C14 step_final (-1.87%)

## Label and change record

**C14 low** (test C14/low, test file 81ec8946be, model 4cb20db6fa)

- Label: AEMO's Slower Growth demand (formerly Progressive Change) instead of Step Change, both from AEMO's final 2026 ISP traces. Expected cost: either.
- Record: demand from AEMO's 2026 ISP Slower Growth (formerly Progressive Change) forecast (final traces, POE50, 2049-50, 219.2 TWh) in place of CSIRO's Step Change demand (Draft 2026 ISP): demand and peak demand swapped (structural: 65,715 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 36,948 up and 28,752 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 5 up
- Mix: generation share: wind −3.7 points, solar +2.5 points, hydro +1.0 points, coal +0.5 points, gas −0.4 points.

**C14 high** (test C14/high, test file 81ec8946be, model 4cb20db6fa)

- Label: AEMO's Accelerated Transition demand (formerly Green Energy) instead of Step Change, both from AEMO's final 2026 ISP traces. Expected cost: either.
- Record: demand from AEMO's 2026 ISP Accelerated Transition (formerly Green Energy) forecast (final traces, POE50, 2049-50, 311.2 TWh) in place of CSIRO's Step Change demand (Draft 2026 ISP): demand and peak demand swapped (structural: 65,715 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 14,190 up and 51,510 down, fossil share ceiling 1 up, fossil share floor 1 down, reserve margins 2 up and 3 down
- Mix: generation share: hydro −1.2 points, solar +1.1 points, gas +0.8 points, coal −0.8 points, wind +0.08 points.

**C14 step_final** (test C14/step_final, test file 81ec8946be, model 4cb20db6fa)

- Label: AEMO's Step Change demand from the final 2026 ISP traces instead of the draft's, which CSIRO used: the point C14's low and high are compared with. Expected cost: either.
- Record: demand from AEMO's 2026 ISP Step Change forecast (final traces, POE50, 2049-50, 252.0 TWh) in place of CSIRO's Step Change demand (Draft 2026 ISP): demand and peak demand swapped (structural: 65,715 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 32,223 up and 33,477 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 5 up
- Mix: generation share: gas +0.2 points, coal −0.1 points, solar −0.09 points, wind −0.05 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How much electricity we use | low | +0.51 | -0.39 | +0.00 | +1.04 | +2.52 | -3.67 | +0.00 |
| How much electricity we use | high | -0.77 | +0.85 | +0.00 | -1.20 | +1.05 | +0.08 | +0.00 |
| How much electricity we use | step_final | -0.10 | +0.20 | +0.00 | +0.03 | -0.09 | -0.05 | +0.00 |
