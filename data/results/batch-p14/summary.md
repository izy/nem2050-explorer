# Batch results: batch-p14.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3 | NUC | +486 | +1.50 | up | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_r3 | NUC | -9,157 | -28.22 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_r10 | NUC | +7,957 | +24.52 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_ren_low | NUC | -1,014 | -3.13 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_150 | NUC | +5,436 | +16.75 | either | pass | 1e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5 | NUC | +182 | +0.56 | up | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_r3 | NUC | -9,372 | -28.88 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_r10 | NUC | +7,580 | +23.36 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_ren_low | NUC | -1,106 | -3.41 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_150 | NUC | +4,852 | +14.95 | either | pass | 5e-06 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_tx_2 | NUC | +2,402 | +7.40 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_ren_high | NUC | +1,840 | +5.67 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_0 | NUC | +261 | +0.80 | either | pass | 1.7e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_gas_17_45 | NUC | +1,290 | +3.98 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_r5_tx_1_5 | NUC | -3,659 | -11.28 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_gas_15_5_ren_m0_5 | NUC | +25 | +0.08 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_price_75_life | NUC | +3,141 | +9.68 | either | pass | 2.9e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_price_50 | NUC | +2,509 | +7.73 | either | pass | 1.7e-05 | the answer is the NUC's | yes |
| Which year's weather | 2019_r5 | NUC | -6,389 | -19.69 | either | pass | 9e-06 | the answer is the NUC's | yes |
| Which year's weather | 2015_tx_1_5 | NUC | -46 | -0.14 | either | pass | 0.0 | the answer is the NUC's | yes |
| Which year's weather | 2017_price_100 | NUC | +2,836 | +8.74 | either | pass | 8.9e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 wind_1_5_r3 (-28.88%), C19 wind_1_3_r3 (-28.22%), C19 wind_1_3_r10 (+24.52%)

## Label and change record

**C19 wind_1_3** (test C19/wind_1_3, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050). Expected cost: up.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1
- Mix: generation share: solar +13.8 points, wind −13.2 points, coal −0.5 points, hydro −0.1 points, gas +0.03 points.

**C19 wind_1_3_r3** (test C19/wind_1_3_r3, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: solar +13.9 points, wind −12.6 points, gas −5.9 points, coal +4.9 points, hydro −0.2 points.

**C19 wind_1_3_r10** (test C19/wind_1_3_r10, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, gas +17.4 points, solar +12.7 points, wind −12.4 points, hydro −0.08 points.

**C19 wind_1_3_ren_low** (test C19/wind_1_3_ren_low, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); solar, wind and battery build costs 100% of the way from CSIRO's to GenCost's Global NZE by 2050 values. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 0.85 to 0.97 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 60 down, storage capacity 45 down
- Mix: generation share: solar +14.0 points, wind −13.4 points, gas −0.5 points, hydro −0.1 points, coal −0.06 points.

**C19 wind_1_3_price_150** (test C19/wind_1_3_price_150, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +30.0 points, coal −17.6 points, wind −15.1 points, gas +3.3 points, hydro −0.6 points.

**C19 wind_1_5** (test C19/wind_1_5, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050). Expected cost: up.
- Record: new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1
- Mix: generation share: solar +7.8 points, wind −7.6 points, gas −0.2 points, hydro −0.06 points, coal −0.01 points.

**C19 wind_1_5_r3** (test C19/wind_1_5_r3, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; new onshore wind capped at 36 GW in total [changing a limit]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: solar +7.6 points, wind −6.7 points, gas −5.9 points, coal +5.2 points, hydro −0.1 points.

**C19 wind_1_5_r10** (test C19/wind_1_5_r10, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; new onshore wind capped at 36 GW in total [changing a limit]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: gas +17.6 points, coal −17.6 points, wind −6.6 points, solar +6.6 points.

**C19 wind_1_5_ren_low** (test C19/wind_1_5_ren_low, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); solar, wind and battery build costs 100% of the way from CSIRO's to GenCost's Global NZE by 2050 values. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 0.85 to 0.97 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]; new onshore wind capped at 36 GW in total [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 60 down, storage capacity 45 down
- Mix: generation share: solar +8.0 points, wind −7.6 points, gas −1.1 points, coal +0.8 points, hydro −0.04 points.

**C19 wind_1_5_price_150** (test C19/wind_1_5_price_150, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +25.9 points, coal −17.6 points, wind −10.0 points, gas +2.2 points, hydro −0.6 points.

**C19 wind_1_3_tx_2** (test C19/wind_1_3_tx_2, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); interconnector and renewable zone transmission costs x2. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 2 [cost scaling]; interconnector cost in 32 places × 2 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 52 up, transmission capacity 32 up
- Mix: generation share: solar +13.5 points, wind −13.1 points, coal −2.5 points, gas +2.2 points, hydro −0.1 points.

**C19 wind_1_3_ren_high** (test C19/wind_1_3_ren_high, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); solar, wind and battery build costs 100% of the way from CSIRO's to GenCost's Current policies values. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 1.08 to 1.15 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.13 to 1.15 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 60 up, storage capacity 45 up
- Mix: generation share: solar +13.6 points, wind −13.0 points, coal −1.2 points, gas +0.8 points, hydro −0.1 points.

**C19 wind_1_3_price_0** (test C19/wind_1_3_price_0, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 0 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 0 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1
- Mix: generation share: wind −12.3 points, coal +8.0 points, solar +2.6 points, gas +1.7 points, hydro +0.06 points.

**C19 wind_1_3_gas_17_45** (test C19/wind_1_3_gas_17_45, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); gas costs 17.45 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: hourly generation 262,800 up
- Mix: generation share: solar +14.3 points, wind −13.4 points, gas −4.6 points, coal +3.8 points, hydro −0.2 points.

**C19 wind_1_3_r5_tx_1_5** (test C19/wind_1_3_r5_tx_1_5, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); everything new is paid off at 5% a year instead of 7%; interconnector and renewable zone transmission costs x1.5. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]; annual capital charge of 7 technologies × 0.777 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 up
- Mix: generation share: solar +14.7 points, wind −13.9 points, gas −2.4 points, coal +1.8 points, hydro −0.1 points.

**C19 wind_1_5_gas_15_5_ren_m0_5** (test C19/wind_1_5_gas_15_5_ren_m0_5, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); gas costs 15.50 $/GJ instead of 13.39 $/GJ; solar, wind and battery build costs 50% of the way from CSIRO's to GenCost's Global NZE by 2050 values. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [cost scaling]; new onshore wind capped at 36 GW in total [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 60 down, hourly generation 262,800 up, storage capacity 45 down
- Mix: generation share: solar +8.2 points, wind −7.8 points, gas −3.3 points, coal +3.0 points, hydro −0.06 points.

**C19 wind_1_3_price_75_life** (test C19/wind_1_3_price_75_life, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e; coal, gas and gas or hydrogen engines paid off over 40 years, nuclear and pumped hydro over 60, as such plants have actually run (wind, solar and batteries keep CSIRO's lives). Expected cost: either.
- Record: carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 5 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 31.2 GW in total [changing a limit]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 135 down, hourly generation 525,600 up, storage capacity 45 down
- Mix: generation share: solar +23.5 points, coal −17.6 points, wind −14.1 points, gas +8.5 points, hydro −0.3 points.

**C19 wind_1_5_price_50** (test C19/wind_1_5_price_50, test file f762b0aa24, model f4f1ee77f0)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +17.3 points, coal −11.8 points, wind −8.5 points, gas +3.2 points, hydro −0.2 points.

**C08 2019_r5** (test C08/2019_r5, test file f762b0aa24, model f4f1ee77f0)

- Label: Weather year 2019 instead of 2011; everything new is paid off at 5% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 0.777 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down; 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
- Mix: generation share: gas −4.3 points, coal +4.0 points, solar +2.9 points, wind −1.3 points, hydro −1.3 points.

**C08 2015_tx_1_5** (test C08/2015_tx_1_5, test file f762b0aa24, model f4f1ee77f0)

- Label: Weather year 2015 instead of 2011; interconnector and renewable zone transmission costs x1.5. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: costs changed: generating capacity 52 up, transmission capacity 32 up; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 3 up and 2 down; 111,996 coefficients changed, in wind and solar output rows (109,189 rows)
- Mix: generation share: solar +5.8 points, wind −3.6 points, hydro −1.8 points, coal −1.2 points, gas +0.9 points.

**C08 2017_price_100** (test C08/2017_price_100, test file f762b0aa24, model f4f1ee77f0)

- Label: Weather year 2017 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down; 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
- Mix: generation share: coal −17.6 points, solar +16.0 points, gas +3.4 points, wind −0.9 points, hydro −0.8 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3 | -0.47 | +0.03 | +0.00 | -0.12 | +13.82 | -13.25 | +0.00 |
| How fast we can build | wind_1_3_r3 | +4.86 | -5.88 | +0.00 | -0.21 | +13.86 | -12.62 | +0.00 |
| How fast we can build | wind_1_3_r10 | -17.57 | +17.36 | +0.00 | -0.08 | +12.68 | -12.39 | +0.00 |
| How fast we can build | wind_1_3_ren_low | -0.06 | -0.50 | +0.00 | -0.10 | +14.03 | -13.38 | +0.00 |
| How fast we can build | wind_1_3_price_150 | -17.58 | +3.30 | +0.00 | -0.63 | +29.98 | -15.08 | +0.00 |
| How fast we can build | wind_1_5 | -0.01 | -0.20 | +0.00 | -0.06 | +7.83 | -7.56 | +0.00 |
| How fast we can build | wind_1_5_r3 | +5.16 | -5.86 | +0.00 | -0.15 | +7.59 | -6.74 | +0.00 |
| How fast we can build | wind_1_5_r10 | -17.58 | +17.62 | +0.00 | -0.02 | +6.58 | -6.60 | +0.00 |
| How fast we can build | wind_1_5_ren_low | +0.78 | -1.08 | +0.00 | -0.04 | +7.95 | -7.61 | +0.00 |
| How fast we can build | wind_1_5_price_150 | -17.58 | +2.21 | +0.00 | -0.57 | +25.93 | -9.99 | +0.00 |
| How fast we can build | wind_1_3_tx_2 | -2.49 | +2.17 | +0.00 | -0.11 | +13.52 | -13.08 | +0.00 |
| How fast we can build | wind_1_3_ren_high | -1.21 | +0.79 | +0.00 | -0.11 | +13.55 | -13.01 | +0.00 |
| How fast we can build | wind_1_3_price_0 | +8.01 | +1.66 | +0.00 | +0.06 | +2.60 | -12.33 | +0.00 |
| How fast we can build | wind_1_3_gas_17_45 | +3.80 | -4.57 | +0.00 | -0.17 | +14.30 | -13.37 | +0.00 |
| How fast we can build | wind_1_3_r5_tx_1_5 | +1.81 | -2.43 | +0.00 | -0.14 | +14.65 | -13.89 | +0.00 |
| How fast we can build | wind_1_5_gas_15_5_ren_m0_5 | +3.03 | -3.34 | +0.00 | -0.06 | +8.15 | -7.78 | +0.00 |
| How fast we can build | wind_1_3_price_75_life | -17.58 | +8.47 | +0.00 | -0.31 | +23.47 | -14.05 | +0.00 |
| How fast we can build | wind_1_5_price_50 | -11.75 | +3.23 | +0.00 | -0.24 | +17.29 | -8.52 | +0.00 |
| Which year's weather | 2019_r5 | +3.99 | -4.28 | +0.00 | -1.26 | +2.88 | -1.32 | +0.00 |
| Which year's weather | 2015_tx_1_5 | -1.22 | +0.87 | +0.00 | -1.82 | +5.82 | -3.65 | +0.00 |
| Which year's weather | 2017_price_100 | -17.58 | +3.35 | +0.00 | -0.85 | +16.02 | -0.94 | +0.00 |
