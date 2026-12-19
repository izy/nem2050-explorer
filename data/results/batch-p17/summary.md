# Batch results: batch-p17.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_price_50 | NUC | +2,925 | +9.02 | either | pass | 6.3e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_60 | NUC | +3,273 | +10.09 | either | pass | 4.1e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_125 | NUC | +4,889 | +15.07 | either | pass | 6e-06 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_40 | NUC | +2,157 | +6.65 | either | pass | 2.4e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_60 | NUC | +2,827 | +8.71 | either | pass | 3.4e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_75 | NUC | +3,219 | +9.92 | either | pass | 3.5e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_175 | NUC | +5,954 | +18.35 | either | pass | 3.8e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_85 | NUC | +3,457 | +10.65 | either | pass | 2.7e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 wind_1_3_price_175 (+18.35%), C19 wind_1_3_price_125 (+15.07%), C19 wind_1_5_price_85 (+10.65%)

## Label and change record

**C19 wind_1_3_price_50** (test C19/wind_1_3_price_50, test file 83954a32a3, model 0a38480672)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +20.8 points, wind −13.8 points, coal −10.6 points, gas +3.9 points, hydro −0.3 points.

**C19 wind_1_3_price_60** (test C19/wind_1_3_price_60, test file 83954a32a3, model 0a38480672)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 60 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 60 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +23.0 points, wind −14.1 points, coal −13.4 points, gas +4.8 points, hydro −0.3 points.

**C19 wind_1_3_price_125** (test C19/wind_1_3_price_125, test file 83954a32a3, model 0a38480672)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 125 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 125 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +28.9 points, coal −17.6 points, wind −14.9 points, gas +4.0 points, hydro −0.6 points.

**C19 wind_1_5_price_40** (test C19/wind_1_5_price_40, test file 83954a32a3, model 0a38480672)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 40 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 40 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +15.3 points, coal −9.7 points, wind −8.3 points, gas +2.9 points, hydro −0.2 points.

**C19 wind_1_5_price_60** (test C19/wind_1_5_price_60, test file 83954a32a3, model 0a38480672)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 60 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 60 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +19.2 points, coal −14.2 points, wind −8.8 points, gas +4.1 points, hydro −0.3 points.

**C19 wind_1_5_price_75** (test C19/wind_1_5_price_75, test file 83954a32a3, model 0a38480672)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +21.4 points, coal −17.6 points, wind −8.9 points, gas +5.5 points, hydro −0.3 points.

**C19 wind_1_3_price_175** (test C19/wind_1_3_price_175, test file 83954a32a3, model 0a38480672)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 175 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 175 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +31.0 points, coal −17.6 points, wind −15.3 points, gas +2.5 points, hydro −0.7 points.

**C19 wind_1_5_price_85** (test C19/wind_1_5_price_85, test file 83954a32a3, model 0a38480672)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 85 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 85 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +22.2 points, coal −17.6 points, wind −9.1 points, gas +4.9 points, hydro −0.4 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_price_50 | -10.59 | +3.90 | +0.00 | -0.26 | +20.77 | -13.82 | +0.00 |
| How fast we can build | wind_1_3_price_60 | -13.39 | +4.82 | +0.00 | -0.30 | +22.96 | -14.08 | +0.00 |
| How fast we can build | wind_1_3_price_125 | -17.58 | +4.05 | +0.00 | -0.55 | +28.95 | -14.87 | +0.00 |
| How fast we can build | wind_1_5_price_40 | -9.71 | +2.90 | +0.00 | -0.18 | +15.33 | -8.34 | +0.00 |
| How fast we can build | wind_1_5_price_60 | -14.24 | +4.07 | +0.00 | -0.30 | +19.23 | -8.76 | +0.00 |
| How fast we can build | wind_1_5_price_75 | -17.58 | +5.51 | +0.00 | -0.34 | +21.35 | -8.94 | +0.00 |
| How fast we can build | wind_1_3_price_175 | -17.58 | +2.50 | +0.00 | -0.67 | +31.01 | -15.27 | +0.00 |
| How fast we can build | wind_1_5_price_85 | -17.58 | +4.91 | +0.00 | -0.41 | +22.20 | -9.11 | +0.00 |
