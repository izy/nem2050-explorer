# Batch results: slider-p4.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| If the first nuclear plants are built | csiro_price_50 | NUC | +5,527 | +17.03 | either | pass | 0.000232 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_250 | NUC | +8,887 | +27.39 | either | pass | 0.00022 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_150_r3 | NUC | -5,262 | -16.22 | either | pass | 0.000553 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_150_r10 | NUC | +18,312 | +56.43 | either | pass | 0.000222 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_150_gas_low | NUC | +6,235 | +19.21 | either | pass | 0.000152 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_150_gas_high | NUC | +8,410 | +25.92 | either | pass | 6e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_75_r5 | NUC | -223 | -0.69 | either | pass | 0.000191 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_200_gas_15_5 | NUC | +8,671 | +26.72 | either | pass | 9.6e-05 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_20 | NUC | +1,021 | +3.15 | either | pass | 0.000167 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_50 | NUC | +2,110 | +6.50 | either | pass | 0.000151 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_75_r3 | NUC | -7,494 | -23.09 | either | pass | 6.1e-05 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_75_r10 | NUC | +10,587 | +32.63 | either | pass | 0.000284 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_55_gas_15_5 | NUC | +2,893 | +8.91 | either | pass | 0.000129 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | r5_gas_high | | | | | | | | not yet solved |

## For review

- Held: none.
- Biggest movers: C01 csiro_price_150_r10 (+56.43%), C20 price_75_r10 (+32.63%), C01 csiro_price_250 (+27.39%)

## Label and change record

**C01 csiro_price_50** (test C01/csiro_price_50, test file 0e31d59a07, model 6b5f473cfc)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −16.9 points, nuclear +6.9 points, solar +6.2 points, gas +3.1 points, wind +0.8 points, hydro −0.1 points.

**C01 csiro_price_250** (test C01/csiro_price_250, test file 0e31d59a07, model 6b5f473cfc)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 250 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 250 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +12.7 points, nuclear +5.9 points, gas −2.2 points, wind +1.7 points, hydro −0.5 points.

**C01 csiro_price_150_r3** (test C01/csiro_price_150_r3, test file 0e31d59a07, model 6b5f473cfc)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e; everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 9 technologies × 0.509 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 3,447 $m a year
- Mix: generation share: coal −17.6 points, solar +11.8 points, nuclear +8.6 points, gas −5.4 points, wind +3.0 points, hydro −0.5 points.

**C01 csiro_price_150_r10** (test C01/csiro_price_150_r10, test file 0e31d59a07, model 6b5f473cfc)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 1.32 to 1.54 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 9,222 $m a year
- Mix: generation share: coal −17.6 points, solar +7.3 points, nuclear +6.8 points, gas +3.3 points, wind +0.3 points, hydro −0.1 points.

**C01 csiro_price_150_gas_low** (test C01/csiro_price_150_gas_low, test file 0e31d59a07, model 6b5f473cfc)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e; gas costs 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 459,900 up and 65,700 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +8.2 points, nuclear +6.6 points, gas +2.1 points, wind +0.9 points, hydro −0.2 points.

**C01 csiro_price_150_gas_high** (test C01/csiro_price_150_gas_high, test file 0e31d59a07, model 6b5f473cfc)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e; gas costs 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +12.0 points, nuclear +6.1 points, gas −1.6 points, wind +1.4 points, hydro −0.3 points.

**C01 csiro_price_75_r5** (test C01/csiro_price_75_r5, test file 0e31d59a07, model 6b5f473cfc)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e; everything new is paid off at 5% a year instead of 7%. Expected cost: either.
- Record: carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 9 technologies × 0.724 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,663 $m a year
- Mix: generation share: coal −17.6 points, solar +9.5 points, nuclear +6.3 points, wind +2.5 points, gas −0.3 points, hydro −0.3 points.

**C01 csiro_price_200_gas_15_5** (test C01/csiro_price_200_gas_15_5, test file 0e31d59a07, model 6b5f473cfc)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 200 $ a tonne of CO2e; gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; carbon price of 200 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +12.3 points, nuclear +6.0 points, gas −2.0 points, wind +1.6 points, hydro −0.4 points.

**C20 price_20** (test C20/price_20, test file 0e31d59a07, model 6b5f473cfc)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 20 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 20 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −7.8 points, solar +3.1 points, gas +2.6 points, wind +2.1 points, hydro −0.06 points.

**C20 price_50** (test C20/price_50, test file 0e31d59a07, model 6b5f473cfc)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −14.1 points, solar +8.2 points, gas +3.2 points, wind +3.0 points, hydro −0.2 points.

**C20 price_75_r3** (test C20/price_75_r3, test file 0e31d59a07, model 6b5f473cfc)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e; everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: coal −17.6 points, solar +13.5 points, wind +7.4 points, gas −2.7 points, hydro −0.7 points.

**C20 price_75_r10** (test C20/price_75_r10, test file 0e31d59a07, model 6b5f473cfc)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, gas +12.3 points, solar +3.2 points, wind +2.1 points, hydro −0.05 points.

**C20 price_55_gas_15_5** (test C20/price_55_gas_15_5, test file 0e31d59a07, model 6b5f473cfc)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 55 $ a tonne of CO2e; gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; carbon price of 55 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −11.4 points, solar +8.8 points, wind +2.8 points, hydro −0.3 points, gas +0.04 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| If the first nuclear plants are built | csiro_price_50 | -16.93 | +3.11 | +0.00 | -0.11 | +6.20 | +0.85 | +6.88 |
| If the first nuclear plants are built | csiro_price_250 | -17.58 | -2.23 | +0.00 | -0.45 | +12.65 | +1.67 | +5.94 |
| If the first nuclear plants are built | csiro_price_150_r3 | -17.58 | -5.36 | +0.00 | -0.48 | +11.85 | +2.97 | +8.60 |
| If the first nuclear plants are built | csiro_price_150_r10 | -17.58 | +3.27 | +0.00 | -0.13 | +7.33 | +0.34 | +6.77 |
| If the first nuclear plants are built | csiro_price_150_gas_low | -17.58 | +2.07 | +0.00 | -0.18 | +8.19 | +0.93 | +6.56 |
| If the first nuclear plants are built | csiro_price_150_gas_high | -17.58 | -1.61 | +0.00 | -0.34 | +12.02 | +1.43 | +6.08 |
| If the first nuclear plants are built | csiro_price_75_r5 | -17.58 | -0.33 | +0.00 | -0.30 | +9.48 | +2.45 | +6.27 |
| If the first nuclear plants are built | csiro_price_200_gas_15_5 | -17.58 | -1.97 | +0.00 | -0.40 | +12.35 | +1.58 | +6.01 |
| A fixed mix, or the cheapest mix | price_20 | -7.79 | +2.64 | +0.00 | -0.06 | +3.12 | +2.08 | +0.00 |
| A fixed mix, or the cheapest mix | price_50 | -14.14 | +3.18 | +0.00 | -0.23 | +8.19 | +3.00 | +0.00 |
| A fixed mix, or the cheapest mix | price_75_r3 | -17.58 | -2.68 | +0.00 | -0.67 | +13.54 | +7.38 | +0.00 |
| A fixed mix, or the cheapest mix | price_75_r10 | -17.58 | +12.30 | +0.00 | -0.05 | +3.21 | +2.12 | +0.00 |
| A fixed mix, or the cheapest mix | price_55_gas_15_5 | -11.36 | +0.04 | +0.00 | -0.33 | +8.83 | +2.83 | +0.00 |
