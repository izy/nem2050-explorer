# Batch results: batch-c19-5y-2045-r2.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway5_2045 | NUC | -21,156 | -65.20 | either | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 pathway5_2045 (-65.20%)

## Label and change record

**C19 pathway5_2045** (test C19/pathway5_2045, test file d0e9416316, model 53211e630a)

- Label: The five-year pathway's 2045 step: CSIRO's model for 2045 with today's plants still open then and what the earlier steps built, at 62.6% renewable, with new wind and solar capped at the 2021-25 build rate. Expected cost: either.
- Record: what the earlier step (pathway5_2040) and those before it built, still within its life, stands as existing plant: 28,805 MW of plant, 11,830 MWh of storage and 4,372 MW of lines; their yearly charges at their own steps' prices ($11,361m) are added to the total [adding an option]; today's power stations still open in 2044-45 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: brown coal 1,160 MW, combined-cycle gas 632 MW, open-cycle gas 4,891 MW, gas engines 123 MW, solar 14,956 MW, black coal 2,061 MW, wind 10,683 MW; batteries 25,539 MWh [adding an option]; customer batteries (virtual power plants) scaled to 2044-45 by AEMO's forecast growth: 5,680 MWh in place of CSIRO's 2050 8,384 MWh [adding an option]; renewable zone limits less the wind and solar already standing (40,769 MW used in 23 places) [changing a limit]; new onshore wind, large-scale solar capped at 13.6 GW in total [changing a limit]; fossil share target set to 37.38% (a 62.62% renewable share) [changing a limit]; CSIRO's own 2045 demand, wind and solar traces in place of 2050's (weather year 2011, the same 2 h steps; structural: 91,532 values) [swapping data]; CSIRO's own 2045 costs in place of its 2050 ones: build costs of plant, storage and transmission, fuel prices and inverter remediation (58 values; brown coal's fuel price in its slot, below) [swapping data]; brown coal (1,160 MW, Loy Yang B) in the coal-with-carbon-capture slot, which Renewable 70% may not build: AEMO's fuel cost, heat rate (13.63 GJ/MWh), running cost and emissions, no capture or carbon storage, and black coal's yearly output cap [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 60 up and 135 down, hourly generation 65,700 up and 328,500 down, storage capacity 45 up, transmission capacity 32 down; right-hand sides changed: hourly demand balances 36,852 up and 28,848 down, annual capacity factor limits 66 up, ConMaxElecCharPower 389,820 up and 4,380 down, ConMaxElecDischarPower 389,820 up and 4,380 down, ConMaxElecStateOfCharge 389,820 up and 4,380 down, transmission flow limits 140,160 up, fossil share ceiling 1 up, hourly output limits 289,080 up, resource limits 23 down, fossil share floor 1 down, hourly minimum output rows 96,360 down, reserve margins 5 up, wind and solar output rows 74,437 down; 25,948 coefficients changed, in wind and solar output rows (25,817 rows), annual capacity factor limits (15 rows)
- Mix: generation share: wind −4.8 points, gas +3.8 points, coal +3.2 points, solar −2.4 points, hydro +0.2 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway5_2045 | +3.21 | +3.80 | +0.00 | +0.18 | -2.43 | -4.77 | +0.00 |
