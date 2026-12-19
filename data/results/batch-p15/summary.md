# Batch results: batch-p15.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_price_25 | NUC | +1,834 | +5.65 | either | pass | 4e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_75 | NUC | +3,704 | +11.41 | either | pass | 4.9e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_100 | NUC | +4,315 | +13.30 | either | pass | 8e-06 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_250 | NUC | +7,355 | +22.67 | either | pass | 3.6e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_0 | NUC | +79 | +0.24 | either | pass | 5.8e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_25 | NUC | +1,522 | +4.69 | either | pass | 4.6e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_100 | NUC | +3,801 | +11.71 | either | pass | 2.8e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_250 | NUC | +6,629 | +20.43 | either | pass | 0.000111 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_40 | NUC | +2,540 | +7.83 | either | pass | 5.5e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_120_gas_15_5 | NUC | +4,958 | +15.28 | either | pass | 3.9e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 wind_1_3_price_250 (+22.67%), C19 wind_1_5_price_250 (+20.43%), C19 wind_1_5_price_120_gas_15_5 (+15.28%)

## Label and change record

**C19 wind_1_3_price_25** (test C19/wind_1_3_price_25, test file 100b6ebeac, model 9470a9feb3)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 25 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 25 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: wind −13.2 points, solar +13.1 points, gas +4.4 points, coal −4.2 points, hydro −0.1 points.

**C19 wind_1_3_price_75** (test C19/wind_1_3_price_75, test file 100b6ebeac, model 9470a9feb3)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +25.5 points, coal −17.6 points, wind −14.3 points, gas +6.8 points, hydro −0.4 points.

**C19 wind_1_3_price_100** (test C19/wind_1_3_price_100, test file 100b6ebeac, model 9470a9feb3)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +27.7 points, coal −17.6 points, wind −14.6 points, gas +5.0 points, hydro −0.5 points.

**C19 wind_1_3_price_250** (test C19/wind_1_3_price_250, test file 100b6ebeac, model 9470a9feb3)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 250 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 250 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +33.4 points, coal −17.6 points, wind −15.7 points, hydro −0.7 points, gas +0.6 points.

**C19 wind_1_5_price_0** (test C19/wind_1_5_price_0, test file 100b6ebeac, model 9470a9feb3)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 0 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 0 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1
- Mix: generation share: wind −6.8 points, coal +5.3 points, solar +1.0 points, gas +0.4 points, hydro +0.03 points.

**C19 wind_1_5_price_25** (test C19/wind_1_5_price_25, test file 100b6ebeac, model 9470a9feb3)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 25 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 25 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +11.4 points, wind −7.9 points, coal −5.5 points, gas +2.2 points, hydro −0.1 points.

**C19 wind_1_5_price_100** (test C19/wind_1_5_price_100, test file 100b6ebeac, model 9470a9feb3)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +23.1 points, coal −17.6 points, wind −9.3 points, gas +4.2 points, hydro −0.5 points.

**C19 wind_1_5_price_250** (test C19/wind_1_5_price_250, test file 100b6ebeac, model 9470a9feb3)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 250 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 250 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +28.9 points, coal −17.6 points, wind −10.5 points, hydro −0.7 points, gas −0.1 points.

**C19 wind_1_3_price_40** (test C19/wind_1_3_price_40, test file 100b6ebeac, model 9470a9feb3)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 40 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 40 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +18.1 points, wind −13.7 points, coal −9.0 points, gas +4.8 points, hydro −0.2 points.

**C19 wind_1_5_price_120_gas_15_5** (test C19/wind_1_5_price_120_gas_15_5, test file 100b6ebeac, model 9470a9feb3)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 120 $ a tonne of CO2e; gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; carbon price of 120 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +26.1 points, coal −17.6 points, wind −10.0 points, gas +2.1 points, hydro −0.6 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_price_25 | -4.21 | +4.42 | +0.00 | -0.15 | +13.14 | -13.21 | +0.00 |
| How fast we can build | wind_1_3_price_75 | -17.58 | +6.79 | +0.00 | -0.40 | +25.53 | -14.35 | +0.00 |
| How fast we can build | wind_1_3_price_100 | -17.58 | +4.98 | +0.00 | -0.49 | +27.70 | -14.61 | +0.00 |
| How fast we can build | wind_1_3_price_250 | -17.58 | +0.60 | +0.00 | -0.69 | +33.37 | -15.70 | +0.00 |
| How fast we can build | wind_1_5_price_0 | +5.29 | +0.44 | +0.00 | +0.03 | +1.04 | -6.80 | +0.00 |
| How fast we can build | wind_1_5_price_25 | -5.50 | +2.17 | +0.00 | -0.13 | +11.38 | -7.92 | +0.00 |
| How fast we can build | wind_1_5_price_100 | -17.58 | +4.21 | +0.00 | -0.46 | +23.11 | -9.29 | +0.00 |
| How fast we can build | wind_1_5_price_250 | -17.58 | -0.11 | +0.00 | -0.73 | +28.90 | -10.48 | +0.00 |
| How fast we can build | wind_1_3_price_40 | -8.99 | +4.78 | +0.00 | -0.21 | +18.09 | -13.66 | +0.00 |
| How fast we can build | wind_1_5_price_120_gas_15_5 | -17.58 | +2.07 | +0.00 | -0.58 | +26.11 | -10.02 | +0.00 |
