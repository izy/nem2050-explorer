# Batch results: batch-c19-5y-2040.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway5_2040 | NUC | -19,649 | -60.56 | either | pass | 1e-06 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 pathway5_2040 (-60.56%)

## Label and change record

**C19 pathway5_2040** (test C19/pathway5_2040, test file 561c5d66ba, model 7ff9d9fc8b)

- Label: The five-year pathway's 2040 step: CSIRO's model for 2040 with today's plants still open then and what the earlier steps built, at 55.2% renewable, with new wind and solar capped at the 2021-25 build rate. Expected cost: either.
- Record: what the earlier step (pathway5_2035) and those before it built, still within its life, stands as existing plant: 12,941 MW of plant, 5,614 MWh of storage and 2,687 MW of lines; their yearly charges at their own steps' prices ($5,600m) are added to the total [adding an option]; today's power stations still open in 2039-40 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: brown coal 1,160 MW, combined-cycle gas 1,676 MW, open-cycle gas 6,191 MW, gas engines 333 MW, solar 16,371 MW, black coal 3,900 MW, wind 14,516 MW; batteries 31,125 MWh [adding an option]; customer batteries (virtual power plants) scaled to 2039-40 by AEMO's forecast growth: 3,352 MWh in place of CSIRO's 2050 8,384 MWh [adding an option]; renewable zone limits less the wind and solar already standing (34,500 MW used in 23 places) [changing a limit]; new onshore wind, large-scale solar capped at 16.1 GW in total [changing a limit]; fossil share target set to 44.75% (a 55.25% renewable share) [changing a limit]; CSIRO's own 2040 demand, wind and solar traces in place of 2050's (weather year 2011, the same 2 h steps; structural: 119,449 values) [swapping data]; CSIRO's own 2040 costs in place of its 2050 ones: build costs of plant, storage and transmission, fuel prices and inverter remediation (61 values; brown coal's fuel price in its slot, below) [swapping data]; brown coal (1,160 MW, Loy Yang B) in the coal-with-carbon-capture slot, which Renewable 70% may not build: AEMO's fuel cost, heat rate (13.63 GJ/MWh), running cost and emissions, no capture or carbon storage, and black coal's yearly output cap [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 90 up and 105 down, hourly generation 65,700 up and 328,500 down, storage capacity 45 up and 45 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 36,910 up and 28,790 down, annual capacity factor limits 67 up, ConMaxElecCharPower 385,440 up and 4,380 down, ConMaxElecDischarPower 385,440 up and 4,380 down, ConMaxElecStateOfCharge 385,440 up and 4,380 down, transmission flow limits 131,400 up, fossil share ceiling 1 up, hourly output limits 293,460 up, resource limits 23 down, fossil share floor 1 down, hourly minimum output rows 100,740 down, reserve margins 5 up, wind and solar output rows 74,461 down; 54,825 coefficients changed, in wind and solar output rows (53,734 rows), annual capacity factor limits (15 rows)
- Mix: generation share: wind −12.2 points, coal +8.2 points, gas +6.0 points, solar −2.4 points, hydro +0.5 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway5_2040 | +8.17 | +6.01 | +0.00 | +0.47 | -2.40 | -12.24 | +0.00 |
