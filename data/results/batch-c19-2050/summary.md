# Batch results: batch-c19-2050.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway_2050_after_target | NUC | -16,448 | -50.69 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | pathway_2050_after_line | NUC | -11,105 | -34.22 | either | pass | 6e-06 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 pathway_2050_after_target (-50.69%), C19 pathway_2050_after_line (-34.22%)

## Label and change record

**C19 pathway_2050_after_target** (test C19/pathway_2050_after_target, test file 41eb1472ec, model 56986ec49d)

- Label: The pathway's 2050 step after the 2035 step at the 82% national target: CSIRO's 2050 model with what that step built, and today's plants still open in 2050, standing as existing plant, and the 2035 builds' yearly charges added to the total. Expected cost: either.
- Record: what the 2035 step (pathway_2035_target) built stands as existing plant: 34,273 MW of plant, 29,304 MWh of storage and 26,202 MW of lines; their yearly charges at 2035 prices ($12,123m) are added to the total [adding an option]; today's power stations still open in 2049-50 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: open-cycle gas 2,629 MW, gas engines 123 MW, solar 10,736 MW, black coal 1,696 MW, wind 7,256 MW; batteries 14,083 MWh [adding an option]; renewable zone limits less the wind and solar already standing (48,250 MW used in 24 places) [changing a limit]
- Built model: right-hand sides changed: annual capacity factor limits 64 up, ConMaxElecCharPower 394,200 up, ConMaxElecDischarPower 394,200 up, ConMaxElecStateOfCharge 394,200 up, transmission flow limits 122,640 up, hourly output limits 280,320 up, resource limits 24 down, hourly minimum output rows 91,980 down, reserve margins 5 up, wind and solar output rows 78,806 down
- Mix: generation share: gas −2.5 points, coal +2.2 points, solar +0.8 points, wind −0.6 points, hydro −0.04 points.

**C19 pathway_2050_after_line** (test C19/pathway_2050_after_line, test file 41eb1472ec, model 56986ec49d)

- Label: The pathway's 2050 step after the 2035 step at a straight line from 2025 to Renewable 70% (47.9%): CSIRO's 2050 model with what that step built, and today's plants still open in 2050, standing as existing plant, and the 2035 builds' yearly charges added to the total. Expected cost: either.
- Record: what the 2035 step (pathway_2035_line) built stands as existing plant: 12,295 MW of plant, 7,328 MWh of storage and 1,896 MW of lines; their yearly charges at 2035 prices ($5,664m) are added to the total [adding an option]; today's power stations still open in 2049-50 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: open-cycle gas 2,629 MW, gas engines 123 MW, solar 10,736 MW, black coal 1,696 MW, wind 7,256 MW; batteries 14,083 MWh [adding an option]; renewable zone limits less the wind and solar already standing (21,389 MW used in 23 places) [changing a limit]
- Built model: right-hand sides changed: annual capacity factor limits 64 up, ConMaxElecCharPower 389,820 up, ConMaxElecDischarPower 389,820 up, ConMaxElecStateOfCharge 389,820 up, transmission flow limits 131,400 up, hourly output limits 280,320 up, resource limits 23 down, hourly minimum output rows 96,360 down, reserve margins 5 up, wind and solar output rows 76,568 down
- Mix: generation share: coal −3.3 points, gas +3.0 points, solar +2.2 points, wind −1.9 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway_2050_after_target | +2.23 | -2.46 | +0.00 | -0.04 | +0.83 | -0.56 | +0.00 |
| How fast we can build | pathway_2050_after_line | -3.26 | +3.02 | +0.00 | -0.03 | +2.19 | -1.92 | +0.00 |
