# Batch results: batch-c19-5y-2050-uncapped.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway5_2050_uncapped | NUC | -20,462 | -63.06 | either | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 pathway5_2050_uncapped (-63.06%)

## Label and change record

**C19 pathway5_2050_uncapped** (test C19/pathway5_2050_uncapped, test file ad430f67bc, model 9714492caf)

- Label: The five-year pathway's 2050 step as in C19 high, but with no cap on new wind and solar in that step: the 2030 to 2045 steps never reached the cap, so only the last step changes, and the difference from C19 high is the cap's own effect. Expected cost: either.
- Record: what the earlier step (pathway5_2045) and those before it built, still within its life, stands as existing plant: 46,328 MW of plant, 38,040 MWh of storage and 5,635 MW of lines; their yearly charges at their own steps' prices ($16,245m) are added to the total [adding an option]; today's power stations still open in 2049-50 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: open-cycle gas 2,629 MW, gas engines 123 MW, solar 10,736 MW, black coal 1,696 MW, wind 7,256 MW; batteries 14,083 MWh [adding an option]; renewable zone limits less the wind and solar already standing (48,736 MW used in 24 places) [changing a limit]
- Built model: right-hand sides changed: annual capacity factor limits 67 up, ConMaxElecCharPower 394,200 up, ConMaxElecDischarPower 394,200 up, ConMaxElecStateOfCharge 394,200 up, transmission flow limits 140,160 up, hourly output limits 293,460 up, resource limits 24 down, hourly minimum output rows 100,740 down, reserve margins 5 up, wind and solar output rows 78,806 down
- Mix: generation share: solar +5.0 points, wind −4.0 points, coal −2.3 points, gas +1.4 points, hydro −0.2 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway5_2050_uncapped | -2.32 | +1.44 | +0.00 | -0.16 | +5.00 | -3.95 | +0.00 |
