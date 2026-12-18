# Batch results: batch-c19-5y-2035.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway5_2035 | NUC | -19,539 | -60.22 | either | pass | 2.1e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 pathway5_2035 (-60.22%)

## Label and change record

**C19 pathway5_2035** (test C19/pathway5_2035, test file 7cb8174d7c, model 39b0b1c275)

- Label: The five-year pathway's 2035 step: CSIRO's model for 2035 with today's plants still open then and what the earlier steps built, at 47.9% renewable, with new wind and solar capped at the 2021-25 build rate. Expected cost: either.
- Record: what the earlier step (pathway5_2030) and those before it built, still within its life, stands as existing plant: 1,630 MW of plant, 766 MWh of storage and 781 MW of lines; their yearly charges at their own steps' prices ($534m) are added to the total [adding an option]; today's power stations still open in 2034-35 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: brown coal 1,160 MW, combined-cycle gas 2,735 MW, open-cycle gas 7,490 MW, gas engines 354 MW, solar 16,542 MW, black coal 7,140 MW, wind 16,583 MW; batteries 31,540 MWh [adding an option]; customer batteries (virtual power plants) scaled to 2034-35 by AEMO's forecast growth: 1,932 MWh in place of CSIRO's 2050 8,384 MWh [adding an option]; renewable zone limits less the wind and solar already standing (32,673 MW used in 24 places) [changing a limit]; new onshore wind, large-scale solar capped at 16.1 GW in total [changing a limit]; fossil share target set to 52.13% (a 47.87% renewable share) [changing a limit]; CSIRO's own 2035 demand, wind and solar traces in place of 2050's (weather year 2011, the same 2 h steps; structural: 91,698 values) [swapping data]; CSIRO's own 2035 costs in place of its 2050 ones: build costs of plant, storage and transmission, fuel prices and inverter remediation (63 values; brown coal's fuel price in its slot, below) [swapping data]; brown coal (1,160 MW, Loy Yang B) in the coal-with-carbon-capture slot, which Renewable 70% may not build: AEMO's fuel cost, heat rate (13.63 GJ/MWh), running cost and emissions, no capture or carbon storage, and black coal's yearly output cap [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 120 up and 75 down, hourly generation 197,100 up and 328,500 down, storage capacity 45 up and 45 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 43,701 up and 21,999 down, annual capacity factor limits 65 up, ConMaxElecCharPower 372,300 up and 13,140 down, ConMaxElecDischarPower 372,300 up and 13,140 down, ConMaxElecStateOfCharge 372,300 up and 13,140 down, transmission flow limits 70,080 up, fossil share ceiling 1 up, hourly output limits 284,700 up, resource limits 24 down, fossil share floor 1 down, hourly minimum output rows 96,360 down, reserve margins 5 up, wind and solar output rows 78,799 down; 26,201 coefficients changed, in wind and solar output rows (25,983 rows), annual capacity factor limits (15 rows)
- Mix: generation share: wind −21.2 points, coal +12.9 points, gas +8.8 points, solar −1.7 points, hydro +1.2 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway5_2035 | +12.92 | +8.81 | +0.00 | +1.17 | -1.72 | -21.18 | +0.00 |
