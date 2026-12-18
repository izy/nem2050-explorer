# Batch results: batch-p1-c19-2035.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway_2035_target | NUC | -17,279 | -53.25 | either | pass | 2.3e-05 | the answer is the NUC's | yes |
| How fast we can build | pathway_2035_line | NUC | -19,124 | -58.94 | either | pass | 8e-06 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 pathway_2035_line (-58.94%), C19 pathway_2035_target (-53.25%)

## Label and change record

**C19 pathway_2035_target** (test C19/pathway_2035_target, test file e63def1088, model 66a7bd5a69)

- Label: The pathway's 2035 step at the national target: 82% renewable with rooftop solar counted, which is 78.0% from large-scale plants (fossil share 22%). Expected cost: either.
- Record: today's power stations still open in 2034-35 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: brown coal 1,160 MW, combined-cycle gas 2,735 MW, open-cycle gas 7,490 MW, gas engines 354 MW, solar 16,542 MW, black coal 7,140 MW, wind 16,583 MW; batteries 31,540 MWh [adding an option]; customer batteries (virtual power plants) scaled to 2034-35 by AEMO's forecast growth: 1,932 MWh in place of CSIRO's 2050 8,384 MWh [adding an option]; renewable zone limits less the wind and solar already standing (32,673 MW used in 24 places) [changing a limit]; fossil share target set to 22% (a 78% renewable share) [changing a limit]; CSIRO's own 2035 demand, wind and solar traces in place of 2050's (weather year 2011, the same 2 h steps; structural: 91,698 values) [swapping data]; CSIRO's own 2035 costs in place of its 2050 ones: build costs of plant, storage and transmission, fuel prices and inverter remediation (63 values; brown coal's fuel price in its slot, below) [swapping data]; brown coal (1,160 MW, Loy Yang B) in the coal-with-carbon-capture slot, which Renewable 70% may not build: AEMO's fuel cost, heat rate (13.63 GJ/MWh), running cost and emissions, no capture or carbon storage, and black coal's yearly output cap [swapping data]
- Built model: costs changed: generating capacity 120 up and 75 down, hourly generation 197,100 up and 328,500 down, storage capacity 45 up and 45 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 43,701 up and 21,999 down, annual capacity factor limits 21 up, ConMaxElecCharPower 78,840 up and 13,140 down, ConMaxElecDischarPower 78,840 up and 13,140 down, ConMaxElecStateOfCharge 78,840 up and 13,140 down, fossil share ceiling 1 down, hourly output limits 91,980 up, resource limits 24 down, fossil share floor 1 up, hourly minimum output rows 43,800 down, reserve margins 5 up, wind and solar output rows 78,799 down; 26,201 coefficients changed, in wind and solar output rows (25,983 rows), annual capacity factor limits (15 rows)
- Mix: generation share: wind +5.3 points, coal −4.4 points, gas −3.8 points, solar +2.2 points, hydro +0.6 points.

**C19 pathway_2035_line** (test C19/pathway_2035_line, test file e63def1088, model 66a7bd5a69)

- Label: The pathway's 2035 step at a straight line from 2025's large-scale renewable share (33.1%, AEMO's metered output for 2024-25) to Renewable 70%'s 70% in 2050: 47.9% in 2035 (fossil share 52.1%). Expected cost: either.
- Record: today's power stations still open in 2034-35 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: brown coal 1,160 MW, combined-cycle gas 2,735 MW, open-cycle gas 7,490 MW, gas engines 354 MW, solar 16,542 MW, black coal 7,140 MW, wind 16,583 MW; batteries 31,540 MWh [adding an option]; customer batteries (virtual power plants) scaled to 2034-35 by AEMO's forecast growth: 1,932 MWh in place of CSIRO's 2050 8,384 MWh [adding an option]; renewable zone limits less the wind and solar already standing (32,673 MW used in 24 places) [changing a limit]; fossil share target set to 52.13% (a 47.87% renewable share) [changing a limit]; CSIRO's own 2035 demand, wind and solar traces in place of 2050's (weather year 2011, the same 2 h steps; structural: 91,698 values) [swapping data]; CSIRO's own 2035 costs in place of its 2050 ones: build costs of plant, storage and transmission, fuel prices and inverter remediation (63 values; brown coal's fuel price in its slot, below) [swapping data]; brown coal (1,160 MW, Loy Yang B) in the coal-with-carbon-capture slot, which Renewable 70% may not build: AEMO's fuel cost, heat rate (13.63 GJ/MWh), running cost and emissions, no capture or carbon storage, and black coal's yearly output cap [swapping data]
- Built model: costs changed: generating capacity 120 up and 75 down, hourly generation 197,100 up and 328,500 down, storage capacity 45 up and 45 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 43,701 up and 21,999 down, annual capacity factor limits 21 up, ConMaxElecCharPower 78,840 up and 13,140 down, ConMaxElecDischarPower 78,840 up and 13,140 down, ConMaxElecStateOfCharge 78,840 up and 13,140 down, fossil share ceiling 1 up, hourly output limits 91,980 up, resource limits 24 down, fossil share floor 1 down, hourly minimum output rows 43,800 down, reserve margins 5 up, wind and solar output rows 78,799 down; 26,201 coefficients changed, in wind and solar output rows (25,983 rows), annual capacity factor limits (15 rows)
- Mix: generation share: wind −21.4 points, coal +14.7 points, gas +7.2 points, solar −1.7 points, hydro +1.2 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | pathway_2035_target | -4.38 | -3.76 | +0.00 | +0.58 | +2.21 | +5.35 | +0.00 |
| How fast we can build | pathway_2035_line | +14.72 | +7.16 | +0.00 | +1.19 | -1.68 | -21.38 | +0.00 |
