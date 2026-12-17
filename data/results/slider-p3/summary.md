# Batch results: slider-p3.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of transmission lines | tx_1_5 | NUC | +910 | +2.81 | up | pass | 0.0 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_2_r3 | NUC | -8,254 | -25.44 | either | pass | 0.0 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_0_75_r10 | NUC | +6,752 | +20.81 | either | pass | 1.3e-05 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_5_price_150 | NUC | +5,669 | +17.47 | either | pass | 0.000167 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_25_gas_15_5 | NUC | +1,013 | +3.12 | up | pass | 0.0 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_75_r5 | NUC | -3,803 | -11.72 | either | pass | 0.0 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_5_price_100 | NUC | +4,578 | +14.11 | either | pass | 0.000112 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_tx_2 | NUC | +5,218 | +16.08 | either | pass | 1.9e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_renewables_low | NUC | +2,745 | +8.46 | either | pass | 7.9e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_renewables_m0_5 | NUC | +3,254 | +10.03 | either | pass | 2.7e-05 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_low | NUC | -1,109 | -3.42 | down | pass | 1e-05 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_high | NUC | +1,179 | +3.63 | up | pass | 1e-06 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_low_r10 | NUC | +6,016 | +18.54 | either | pass | 9e-06 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_high_r3 | NUC | -8,695 | -26.80 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_low_tx_2 | NUC | +706 | +2.18 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_low_price_150 | NUC | +2,418 | +7.45 | either | pass | 0.000114 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_high_price_150 | NUC | +5,812 | +17.91 | either | pass | 0.000226 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_m0_5_r5 | NUC | -5,339 | -16.45 | down | pass | 0.0 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_p0_5_tx_1_5 | NUC | +1,501 | +4.63 | up | pass | 0.0 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_low_price_316 | NUC | +4,636 | +14.29 | either | pass | 9.9e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C12 renewables_high_r3 (-26.80%), C11 tx_2_r3 (-25.44%), C11 tx_0_75_r10 (+20.81%)

## Label and change record

**C11 tx_1_5** (test C11/tx_1_5, test file dd24423d09, model 76d76361c9)

- Label: Dearer transmission: new interconnectors and renewable zone connections cost half as much again. Expected cost: up.
- Record: renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]
- Built model: costs changed: generating capacity 52 up, transmission capacity 32 up
- Mix: generation share: gas +1.1 points, coal −1.1 points, solar −0.5 points, wind +0.5 points.

**C11 tx_2_r3** (test C11/tx_2_r3, test file dd24423d09, model 76d76361c9)

- Label: Two changes together: interconnector and renewable zone transmission costs x2, and everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 2 [cost scaling]; interconnector cost in 32 places × 2 [cost scaling]; annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: gas −2.9 points, coal +2.7 points, solar +1.1 points, wind −0.8 points, hydro −0.03 points.

**C11 tx_0_75_r10** (test C11/tx_0_75_r10, test file dd24423d09, model 76d76361c9)

- Label: Two changes together: interconnector and renewable zone transmission costs x0.75, and everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; renewable zone transmission cost in 13 places × 0.75 [cost scaling]; interconnector cost in 32 places × 0.75 [cost scaling]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: gas +17.8 points, coal −17.6 points, wind −0.4 points, solar +0.09 points.

**C11 tx_1_5_price_150** (test C11/tx_1_5_price_150, test file dd24423d09, model 76d76361c9)

- Label: Transmission costs half as much again, and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]; carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, solar +11.6 points, wind +3.4 points, gas +3.0 points, hydro −0.4 points.

**C11 tx_1_25_gas_15_5** (test C11/tx_1_25_gas_15_5, test file dd24423d09, model 76d76361c9)

- Label: Two changes together: interconnector and renewable zone transmission costs x1.25, and gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: up.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; renewable zone transmission cost in 13 places × 1.25 [cost scaling]; interconnector cost in 32 places × 1.25 [cost scaling]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: generating capacity 52 up, hourly generation 262,800 up, transmission capacity 32 up
- Mix: generation share: gas −2.1 points, coal +2.0 points, solar +0.6 points, wind −0.5 points.

**C11 tx_1_75_r5** (test C11/tx_1_75_r5, test file dd24423d09, model 76d76361c9)

- Label: Two changes together: interconnector and renewable zone transmission costs x1.75, and everything new is paid off at 5% a year instead of 7%. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.75 [cost scaling]; interconnector cost in 32 places × 1.75 [cost scaling]; annual capital charge of 7 technologies × 0.777 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 up
- Mix: generation share: gas −1.8 points, coal +1.7 points, solar +0.2 points, wind −0.08 points.

**C11 tx_1_5_price_100** (test C11/tx_1_5_price_100, test file dd24423d09, model 76d76361c9)

- Label: Transmission costs half as much again, and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]; carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, solar +9.3 points, gas +4.8 points, wind +3.6 points, hydro −0.3 points.

**C01 csiro_tx_2** (test C01/csiro_tx_2, test file dd24423d09, model 76d76361c9)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); interconnector and renewable zone transmission costs x2. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 2 [cost scaling]; interconnector cost in 32 places × 2 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: costs changed: generating capacity 52 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.5 points, wind −4.0 points, solar −3.9 points, coal +0.7 points, gas −0.3 points, hydro +0.07 points.

**C01 csiro_renewables_low** (test C01/csiro_renewables_low, test file dd24423d09, model 76d76361c9)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); solar, wind and batteries cost what GenCost's Global NZE by 2050 scenario has for 2050. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 0.85 to 0.97 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 60 down, storage capacity 45 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: wind −11.0 points, nuclear +7.4 points, solar +3.5 points, coal +2.4 points, gas −2.4 points, hydro +0.03 points.

**C01 csiro_renewables_m0_5** (test C01/csiro_renewables_m0_5, test file dd24423d09, model 76d76361c9)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); solar, wind and battery build costs halfway from CSIRO's to GenCost's Global NZE by 2050 values. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 60 down, storage capacity 45 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.5 points, wind −7.1 points, coal +1.9 points, gas −1.8 points, solar −0.5 points, hydro +0.04 points.

**C12 renewables_low** (test C12/renewables_low, test file dd24423d09, model 76d76361c9)

- Label: Cheaper solar, wind and batteries: solar, wind and batteries cost what GenCost's Global NZE by 2050 scenario has for 2050; every other technology as CSIRO has it. Expected cost: down.
- Record: capital cost of large-scale solar and onshore wind × 0.85 to 0.97 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 60 down, storage capacity 45 down
- Mix: generation share: solar +6.7 points, wind −6.4 points, gas −1.1 points, coal +0.8 points, hydro −0.04 points.

**C12 renewables_high** (test C12/renewables_high, test file dd24423d09, model 76d76361c9)

- Label: Dearer solar, wind and batteries: solar, wind and batteries cost what GenCost's Current policies scenario has for 2050; every other technology as CSIRO has it. Expected cost: up.
- Record: capital cost of large-scale solar and onshore wind × 1.08 to 1.15 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.13 to 1.15 [cost scaling]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 60 up, storage capacity 45 up
- Mix: generation share: solar −1.3 points, wind +1.3 points, gas +0.4 points, coal −0.4 points.

**C12 renewables_low_r10** (test C12/renewables_low_r10, test file dd24423d09, model 76d76361c9)

- Label: Two changes together: solar, wind and batteries cost what GenCost's Global NZE by 2050 scenario has for 2050, and everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; capital cost of large-scale solar and onshore wind × 0.85 to 0.97 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]; discount rate 7% → 10% [input]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, storage capacity 45 up and 45 down, transmission capacity 32 up
- Mix: generation share: gas +17.7 points, coal −17.6 points, wind −6.7 points, solar +6.6 points.

**C12 renewables_high_r3** (test C12/renewables_high_r3, test file dd24423d09, model 76d76361c9)

- Label: Two changes together: solar, wind and batteries cost what GenCost's Current policies scenario has for 2050, and everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 1.08 to 1.15 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.13 to 1.15 [cost scaling]; annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; discount rate 7% → 3% [input]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: gas −5.4 points, coal +5.0 points, wind +1.1 points, solar −0.7 points, hydro −0.08 points.

**C12 renewables_low_tx_2** (test C12/renewables_low_tx_2, test file dd24423d09, model 76d76361c9)

- Label: Two changes together: solar, wind and batteries cost what GenCost's Global NZE by 2050 scenario has for 2050, and interconnector and renewable zone transmission costs x2. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 2 [cost scaling]; interconnector cost in 32 places × 2 [cost scaling]; capital cost of large-scale solar and onshore wind × 0.85 to 0.97 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 39 up and 21 down, storage capacity 45 down, transmission capacity 32 up
- Mix: generation share: wind −4.2 points, solar +4.2 points, gas +1.0 points, coal −0.9 points.

**C12 renewables_low_price_150** (test C12/renewables_low_price_150, test file dd24423d09, model 76d76361c9)

- Label: Solar, wind and batteries cost what GenCost's Global NZE by 2050 scenario has for 2050; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.85 to 0.97 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]; fossil share target removed [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down
- Mix: generation share: solar +18.9 points, coal −17.6 points, hydro −0.7 points, wind −0.4 points, gas −0.2 points.

**C12 renewables_high_price_150** (test C12/renewables_high_price_150, test file dd24423d09, model 76d76361c9)

- Label: Solar, wind and batteries cost what GenCost's Current policies scenario has for 2050; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 1.08 to 1.15 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.13 to 1.15 [cost scaling]; carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 up, hourly generation 525,600 up, storage capacity 45 up
- Mix: generation share: coal −17.6 points, solar +9.9 points, wind +6.3 points, gas +1.9 points, hydro −0.5 points.

**C12 renewables_m0_5_r5** (test C12/renewables_m0_5_r5, test file dd24423d09, model 76d76361c9)

- Label: Two changes together: solar, wind and battery build costs halfway from CSIRO's to GenCost's Global NZE by 2050 values, and everything new is paid off at 5% a year instead of 7%. Expected cost: down.
- Record: capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [cost scaling]; annual capital charge of 7 technologies × 0.777 to 0.811 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; discount rate 7% → 5% [input]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: gas −3.8 points, solar +3.5 points, coal +3.4 points, wind −3.0 points, hydro −0.05 points.

**C12 renewables_p0_5_tx_1_5** (test C12/renewables_p0_5_tx_1_5, test file dd24423d09, model 76d76361c9)

- Label: Two changes together: solar, wind and battery build costs halfway from CSIRO's to GenCost's Current policies values, and interconnector and renewable zone transmission costs x1.5. Expected cost: up.
- Record: capital cost of large-scale solar and onshore wind × 1.04 to 1.08 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.06 to 1.08 [cost scaling]; renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 60 up, storage capacity 45 up, transmission capacity 32 up
- Mix: generation share: gas +1.4 points, coal −1.4 points, solar −1.1 points, wind +1.1 points.

**C12 renewables_low_price_316** (test C12/renewables_low_price_316, test file dd24423d09, model 76d76361c9)

- Label: Solar, wind and batteries cost what GenCost's Global NZE by 2050 scenario has for 2050; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.85 to 0.97 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]; fossil share target removed [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down
- Mix: generation share: solar +21.2 points, coal −17.6 points, gas −3.4 points, hydro −0.9 points, wind +0.7 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of transmission lines | tx_1_5 | -1.05 | +1.08 | +0.00 | -0.01 | -0.49 | +0.47 | +0.00 |
| The cost of transmission lines | tx_2_r3 | +2.73 | -2.92 | +0.00 | -0.03 | +1.06 | -0.84 | +0.00 |
| The cost of transmission lines | tx_0_75_r10 | -17.58 | +17.82 | +0.00 | +0.03 | +0.09 | -0.36 | +0.00 |
| The cost of transmission lines | tx_1_5_price_150 | -17.58 | +2.97 | +0.00 | -0.42 | +11.59 | +3.43 | +0.00 |
| The cost of transmission lines | tx_1_25_gas_15_5 | +1.98 | -2.07 | +0.00 | -0.01 | +0.55 | -0.45 | +0.00 |
| The cost of transmission lines | tx_1_75_r5 | +1.70 | -1.80 | +0.00 | -0.02 | +0.21 | -0.08 | +0.00 |
| The cost of transmission lines | tx_1_5_price_100 | -17.58 | +4.85 | +0.00 | -0.27 | +9.35 | +3.65 | +0.00 |
| If the first nuclear plants are built | csiro_tx_2 | +0.70 | -0.29 | +0.00 | +0.07 | -3.91 | -4.03 | +7.46 |
| If the first nuclear plants are built | csiro_renewables_low | +2.39 | -2.36 | +0.00 | +0.03 | +3.50 | -10.99 | +7.42 |
| If the first nuclear plants are built | csiro_renewables_m0_5 | +1.85 | -1.77 | +0.00 | +0.04 | -0.45 | -7.12 | +7.45 |
| How fast technology costs fall | renewables_low | +0.84 | -1.11 | +0.00 | -0.04 | +6.71 | -6.41 | +0.00 |
| How fast technology costs fall | renewables_high | -0.41 | +0.44 | +0.00 | +0.01 | -1.33 | +1.28 | +0.00 |
| How fast technology costs fall | renewables_low_r10 | -17.58 | +17.68 | +0.00 | -0.01 | +6.64 | -6.73 | +0.00 |
| How fast technology costs fall | renewables_high_r3 | +5.03 | -5.38 | +0.00 | -0.08 | -0.68 | +1.11 | +0.00 |
| How fast technology costs fall | renewables_low_tx_2 | -0.90 | +0.96 | +0.00 | -0.01 | +4.20 | -4.25 | +0.00 |
| How fast technology costs fall | renewables_low_price_150 | -17.58 | -0.20 | +0.00 | -0.65 | +18.85 | -0.42 | +0.00 |
| How fast technology costs fall | renewables_high_price_150 | -17.58 | +1.86 | +0.00 | -0.51 | +9.89 | +6.34 | +0.00 |
| How fast technology costs fall | renewables_m0_5_r5 | +3.38 | -3.81 | +0.00 | -0.05 | +3.53 | -3.04 | +0.00 |
| How fast technology costs fall | renewables_p0_5_tx_1_5 | -1.35 | +1.39 | +0.00 | +0.00 | -1.14 | +1.09 | +0.00 |
| How fast technology costs fall | renewables_low_price_316 | -17.58 | -3.41 | +0.00 | -0.95 | +21.25 | +0.68 | +0.00 |
