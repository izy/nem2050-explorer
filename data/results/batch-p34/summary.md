# Batch results: batch-p34.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| If the first nuclear plants are built | csiro_price_250_r3 | NUC | -4,533 | -13.97 | either | pass | 4.3e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_400_r3 | NUC | -3,774 | -11.63 | either | pass | 3.3e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_316_r10 | NUC | +21,339 | +65.76 | either | pass | 3.6e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_460_r10 | NUC | +22,669 | +69.86 | either | pass | 0.000237 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_316_gas_low | NUC | +8,898 | +27.42 | either | pass | 5.9e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_430_gas_low | NUC | +10,178 | +31.37 | either | pass | 0.000143 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_316_gas_high | NUC | +10,309 | +31.77 | either | pass | 0.000105 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_380_gas_high | NUC | +10,574 | +32.59 | either | pass | 5.5e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_300_r8 | NUC | +13,230 | +40.77 | either | pass | 0.00012 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_350_gas_15 | NUC | +10,271 | +31.65 | either | pass | 0.000257 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_430_r3 | NUC | -4,970 | -15.32 | either | pass | 3.5e-05 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_430_r10 | NUC | +17,320 | +53.38 | either | pass | 0.000323 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_380_r10 | NUC | +16,973 | +52.31 | either | pass | 0.000172 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_400_gas_low | NUC | +6,743 | +20.78 | either | pass | 0.000299 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_460_gas_low | NUC | +7,293 | +22.48 | either | pass | 0.000192 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_380_gas_high | NUC | +7,521 | +23.18 | either | pass | 0.000275 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_250_gas_high | NUC | +6,609 | +20.37 | either | pass | 0.000285 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_350_r5 | NUC | +775 | +2.39 | either | pass | 0.000196 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_430_gas_11 | NUC | +7,288 | +22.46 | either | pass | 0.000291 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C01 csiro_price_460_r10 (+69.86%), C01 csiro_price_316_r10 (+65.76%), C20 price_430_r10 (+53.38%)

## Label and change record

**C01 csiro_price_250_r3** (test C01/csiro_price_250_r3, test file d500df82da, model b6258f1b52)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 250 $ a tonne of CO2e; everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: carbon price of 250 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 9 technologies × 0.509 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 3,447 $m a year
- Mix: generation share: coal −17.6 points, solar +12.2 points, nuclear +8.5 points, gas −6.7 points, wind +4.1 points, hydro −0.6 points.

**C01 csiro_price_400_r3** (test C01/csiro_price_400_r3, test file d500df82da, model b6258f1b52)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e; everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 9 technologies × 0.509 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 3,447 $m a year
- Mix: generation share: coal −17.6 points, solar +14.0 points, gas −8.4 points, nuclear +7.9 points, wind +4.0 points, hydrogen +0.8 points, hydro −0.7 points.

**C01 csiro_price_316_r10** (test C01/csiro_price_316_r10, test file d500df82da, model b6258f1b52)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 1.32 to 1.54 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 9,222 $m a year
- Mix: generation share: coal −17.6 points, solar +11.5 points, nuclear +6.2 points, wind +0.8 points, gas −0.6 points, hydro −0.3 points.

**C01 csiro_price_460_r10** (test C01/csiro_price_460_r10, test file d500df82da, model b6258f1b52)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 460 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 1.32 to 1.54 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; carbon price of 460 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 9,222 $m a year
- Mix: generation share: coal −17.6 points, solar +12.9 points, gas −8.5 points, hydrogen +7.1 points, nuclear +6.1 points, hydro −0.3 points, wind +0.2 points.

**C01 csiro_price_316_gas_low** (test C01/csiro_price_316_gas_low, test file d500df82da, model b6258f1b52)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e; gas costs 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: either.
- Record: carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 459,900 up and 65,700 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +12.6 points, nuclear +5.9 points, gas −2.2 points, wind +1.7 points, hydro −0.4 points.

**C01 csiro_price_430_gas_low** (test C01/csiro_price_430_gas_low, test file d500df82da, model b6258f1b52)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 430 $ a tonne of CO2e; gas costs 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: either.
- Record: carbon price of 430 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 459,900 up and 65,700 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.9 points, nuclear +5.4 points, gas −4.8 points, wind +2.0 points, hydrogen +0.8 points, hydro −0.6 points.

**C01 csiro_price_316_gas_high** (test C01/csiro_price_316_gas_high, test file d500df82da, model b6258f1b52)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e; gas costs 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.1 points, gas −5.7 points, nuclear +5.4 points, wind +1.9 points, hydrogen +1.5 points, hydro −0.6 points.

**C01 csiro_price_380_gas_high** (test C01/csiro_price_380_gas_high, test file d500df82da, model b6258f1b52)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 380 $ a tonne of CO2e; gas costs 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; carbon price of 380 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.2 points, gas −8.7 points, nuclear +5.3 points, hydrogen +4.5 points, wind +1.9 points, hydro −0.6 points.

**C01 csiro_price_300_r8** (test C01/csiro_price_300_r8, test file d500df82da, model b6258f1b52)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e; everything new is paid off at 8% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 1.1 to 1.16 [cost scaling]; storage annual capital charge of 7 technologies × 1.09 to 1.18 [cost scaling]; transmission annual capital charge × 1.15 [cost scaling]; carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 8% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 7,114 $m a year
- Mix: generation share: coal −17.6 points, solar +12.7 points, nuclear +5.9 points, gas −2.1 points, wind +1.5 points, hydro −0.4 points.

**C01 csiro_price_350_gas_15** (test C01/csiro_price_350_gas_15, test file d500df82da, model b6258f1b52)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e; gas costs 15 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.12 [cost scaling]; carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.0 points, nuclear +5.4 points, gas −5.2 points, wind +2.0 points, hydrogen +1.1 points, hydro −0.7 points.

**C20 price_430_r3** (test C20/price_430_r3, test file d500df82da, model b6258f1b52)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 430 $ a tonne of CO2e; everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: carbon price of 430 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: coal −17.6 points, solar +15.9 points, wind +9.5 points, gas −9.0 points, hydrogen +2.3 points, hydro −1.2 points.

**C20 price_430_r10** (test C20/price_430_r10, test file d500df82da, model b6258f1b52)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 430 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; carbon price of 430 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, solar +15.6 points, gas −7.8 points, hydrogen +7.2 points, wind +3.2 points, hydro −0.7 points.

**C20 price_380_r10** (test C20/price_380_r10, test file d500df82da, model b6258f1b52)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 380 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; carbon price of 380 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, solar +15.1 points, wind +3.7 points, gas −3.6 points, hydrogen +3.0 points, hydro −0.6 points.

**C20 price_400_gas_low** (test C20/price_400_gas_low, test file d500df82da, model b6258f1b52)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e; gas costs 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 459,900 up and 65,700 down
- Mix: generation share: coal −17.6 points, solar +16.3 points, wind +5.2 points, gas −3.1 points, hydro −0.9 points.

**C20 price_460_gas_low** (test C20/price_460_gas_low, test file d500df82da, model b6258f1b52)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 460 $ a tonne of CO2e; gas costs 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: either.
- Record: carbon price of 460 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 459,900 up and 65,700 down
- Mix: generation share: coal −17.6 points, solar +17.0 points, gas −5.6 points, wind +5.0 points, hydrogen +2.1 points, hydro −0.9 points.

**C20 price_380_gas_high** (test C20/price_380_gas_high, test file d500df82da, model b6258f1b52)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 380 $ a tonne of CO2e; gas costs 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; carbon price of 380 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +17.1 points, gas −8.7 points, hydrogen +5.3 points, wind +4.8 points, hydro −0.9 points.

**C20 price_250_gas_high** (test C20/price_250_gas_high, test file d500df82da, model b6258f1b52)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 250 $ a tonne of CO2e; gas costs 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; carbon price of 250 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +16.0 points, wind +5.2 points, gas −2.8 points, hydro −0.8 points.

**C20 price_350_r5** (test C20/price_350_r5, test file d500df82da, model b6258f1b52)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e; everything new is paid off at 5% a year instead of 7%. Expected cost: either.
- Record: carbon price of 350 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.777 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: coal −17.6 points, solar +17.3 points, wind +6.3 points, gas −5.3 points, hydro −1.0 points, hydrogen +0.4 points.

**C20 price_430_gas_11** (test C20/price_430_gas_11, test file d500df82da, model b6258f1b52)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 430 $ a tonne of CO2e; gas costs 11 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: carbon price of 430 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.821 [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 477,420 up and 48,180 down
- Mix: generation share: coal −17.6 points, solar +17.0 points, gas −5.5 points, wind +5.0 points, hydrogen +2.1 points, hydro −0.9 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| If the first nuclear plants are built | csiro_price_250_r3 | -17.58 | -6.69 | +0.00 | -0.56 | +12.25 | +4.08 | +8.50 |
| If the first nuclear plants are built | csiro_price_400_r3 | -17.58 | -8.37 | +0.81 | -0.68 | +13.99 | +3.95 | +7.89 |
| If the first nuclear plants are built | csiro_price_316_r10 | -17.58 | -0.58 | +0.00 | -0.32 | +11.51 | +0.79 | +6.19 |
| If the first nuclear plants are built | csiro_price_460_r10 | -17.58 | -8.46 | +7.13 | -0.34 | +12.94 | +0.23 | +6.07 |
| If the first nuclear plants are built | csiro_price_316_gas_low | -17.58 | -2.22 | +0.00 | -0.42 | +12.56 | +1.73 | +5.94 |
| If the first nuclear plants are built | csiro_price_430_gas_low | -17.58 | -4.84 | +0.76 | -0.64 | +14.88 | +2.04 | +5.39 |
| If the first nuclear plants are built | csiro_price_316_gas_high | -17.58 | -5.70 | +1.49 | -0.63 | +15.11 | +1.93 | +5.37 |
| If the first nuclear plants are built | csiro_price_380_gas_high | -17.58 | -8.72 | +4.52 | -0.64 | +15.22 | +1.85 | +5.35 |
| If the first nuclear plants are built | csiro_price_300_r8 | -17.58 | -2.10 | +0.00 | -0.44 | +12.70 | +1.49 | +5.93 |
| If the first nuclear plants are built | csiro_price_350_gas_15 | -17.58 | -5.25 | +1.07 | -0.67 | +15.04 | +2.00 | +5.38 |
| A fixed mix, or the cheapest mix | price_430_r3 | -17.58 | -8.98 | +2.32 | -1.20 | +15.94 | +9.51 | +0.00 |
| A fixed mix, or the cheapest mix | price_430_r10 | -17.58 | -7.85 | +7.24 | -0.65 | +15.59 | +3.25 | +0.00 |
| A fixed mix, or the cheapest mix | price_380_r10 | -17.58 | -3.62 | +3.03 | -0.64 | +15.14 | +3.68 | +0.00 |
| A fixed mix, or the cheapest mix | price_400_gas_low | -17.58 | -3.07 | +0.00 | -0.88 | +16.28 | +5.25 | +0.00 |
| A fixed mix, or the cheapest mix | price_460_gas_low | -17.58 | -5.58 | +2.12 | -0.91 | +17.00 | +4.95 | +0.00 |
| A fixed mix, or the cheapest mix | price_380_gas_high | -17.58 | -8.70 | +5.28 | -0.90 | +17.11 | +4.78 | +0.00 |
| A fixed mix, or the cheapest mix | price_250_gas_high | -17.58 | -2.79 | +0.00 | -0.82 | +15.96 | +5.24 | +0.00 |
| A fixed mix, or the cheapest mix | price_350_r5 | -17.58 | -5.35 | +0.42 | -1.04 | +17.29 | +6.26 | +0.00 |
| A fixed mix, or the cheapest mix | price_430_gas_11 | -17.58 | -5.54 | +2.08 | -0.90 | +16.98 | +4.95 | +0.00 |
