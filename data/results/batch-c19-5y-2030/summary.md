# Batch results: batch-c19-5y-2030.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway5_2030 | NUC | -26,335 | -81.16 | either | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 pathway5_2030 (-81.16%)

## Label and change record

**C19 pathway5_2030** (test C19/pathway5_2030, test file 1779cb953f, model 85f1d0f163)

- Label: The five-year pathway's 2030 step: CSIRO's model for 2030 with today's plants still open then, at 40.5% renewable, with new wind and solar capped at the 2021-25 build rate. Expected cost: either.
- Record: today's power stations still open in 2029-30 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: brown coal 3,370 MW, combined-cycle gas 2,735 MW, open-cycle gas 8,150 MW, gas engines 354 MW, solar 16,548 MW, black coal 13,555 MW, wind 17,297 MW; batteries 31,692 MWh [adding an option]; customer batteries (virtual power plants) scaled to 2029-30 by AEMO's forecast growth: 945 MWh in place of CSIRO's 2050 8,384 MWh [adding an option]; renewable zone limits less the wind and solar already standing (33,393 MW used in 24 places) [changing a limit]; new onshore wind, large-scale solar capped at 16.1 GW in total [changing a limit]; fossil share target set to 59.5% (a 40.5% renewable share) [changing a limit]; CSIRO's own 2030 demand, wind and solar traces in place of 2050's (weather year 2011, the same 2 h steps; structural: 91,800 values) [swapping data]; CSIRO's own 2030 costs in place of its 2050 ones: build costs of plant, storage and transmission, fuel prices and inverter remediation (63 values; brown coal's fuel price in its slot, below) [swapping data]; brown coal (3,370 MW, Loy Yang A Power Station, Loy Yang B) in the coal-with-carbon-capture slot, which Renewable 70% may not build: AEMO's fuel cost, heat rate (13.46 GJ/MWh), running cost and emissions, no capture or carbon storage, and black coal's yearly output cap [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 180 up and 15 down, hourly generation 197,100 up and 328,500 down, storage capacity 45 up and 45 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 49,837 up and 15,863 down, annual capacity factor limits 25 up, ConMaxElecCharPower 78,840 up and 13,140 down, ConMaxElecDischarPower 78,840 up and 13,140 down, ConMaxElecStateOfCharge 78,840 up and 13,140 down, fossil share ceiling 1 up, hourly output limits 109,500 up, resource limits 24 down, fossil share floor 1 down, hourly minimum output rows 52,560 down, reserve margins 5 up, wind and solar output rows 78,605 down; 26,359 coefficients changed, in wind and solar output rows (26,085 rows), annual capacity factor limits (15 rows)
- Mix: generation share: coal +25.4 points, wind −24.9 points, hydro +1.4 points, solar −1.0 points, gas −0.9 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway5_2030 | +25.43 | -0.89 | +0.00 | +1.39 | -1.01 | -24.93 | +0.00 |
