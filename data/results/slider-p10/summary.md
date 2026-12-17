# Batch results: slider-p10.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A fixed mix, or the cheapest mix | price_150_gas_15_5 | NUC | +4,763 | +14.68 | either | pass | 7.9e-05 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_20_gas_16 | NUC | +1,672 | +5.15 | either | pass | 0.000101 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_200_gas_12 | NUC | +4,616 | +14.22 | either | pass | 9.1e-05 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_90_gas_14_r9 | NUC | +8,732 | +26.91 | either | pass | 0.000162 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_25_gas_12_5 | NUC | +860 | +2.65 | either | pass | 0.000227 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_110_gas_16 | NUC | +4,237 | +13.06 | either | pass | 8.2e-05 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_65_gas_13_5_r8 | NUC | +5,169 | +15.93 | either | pass | 0.000151 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_25_price_60_gas_15 | NUC | +3,541 | +10.91 | either | pass | 0.000152 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_0_75_renewables_m0_5_price_55_gas_14 | NUC | +902 | +2.78 | either | pass | 0.000151 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_p0_5_price_80_gas_14 | NUC | +3,812 | +11.75 | either | pass | 0.000206 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_renewables_m0_5_price_200 | NUC | +7,385 | +22.76 | either | pass | 0.000116 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_renewables_m0_75_price_75 | NUC | +4,947 | +15.24 | either | pass | 0.000203 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_85_gas_15_5 | NUC | +6,882 | +21.21 | either | pass | 0.000284 | the answer is the NUC's | yes |
| How long power plants are paid off over | by_record_price_45_gas_15_5 | NUC | +1,993 | +6.14 | either | pass | 0.000154 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C20 price_90_gas_14_r9 (+26.91%), C01 csiro_renewables_m0_5_price_200 (+22.76%), C01 csiro_price_85_gas_15_5 (+21.21%)

## Label and change record

**C20 price_150_gas_15_5** (test C20/price_150_gas_15_5, test file 8541d10d0c, model 0bb3c956db)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e; gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +13.9 points, wind +4.5 points, hydro −0.6 points, gas −0.2 points.

**C20 price_20_gas_16** (test C20/price_20_gas_16, test file 8541d10d0c, model 0bb3c956db)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 20 $ a tonne of CO2e; gas costs 16.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.19 [cost scaling]; carbon price of 20 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +2.8 points, gas −2.6 points, coal −0.5 points, wind +0.4 points, hydro −0.07 points.

**C20 price_200_gas_12** (test C20/price_200_gas_12, test file 8541d10d0c, model 0bb3c956db)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 200 $ a tonne of CO2e; gas costs 12.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: carbon price of 200 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.896 [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 459,900 up and 65,700 down
- Mix: generation share: coal −17.6 points, solar +13.7 points, wind +4.4 points, hydro −0.6 points, gas +0.06 points.

**C20 price_90_gas_14_r9** (test C20/price_90_gas_14_r9, test file 8541d10d0c, model 0bb3c956db)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 90 $ a tonne of CO2e; gas costs 14.00 $/GJ instead of 13.39 $/GJ; everything new is paid off at 9% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.21 to 1.25 [cost scaling]; storage annual capital charge of 7 technologies × 1.18 to 1.38 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.05 [cost scaling]; transmission annual capital charge × 1.31 [cost scaling]; carbon price of 90 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 9% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, solar +8.7 points, gas +5.9 points, wind +3.2 points, hydro −0.2 points.

**C20 price_25_gas_12_5** (test C20/price_25_gas_12_5, test file 8541d10d0c, model 0bb3c956db)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 25 $ a tonne of CO2e; gas costs 12.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: carbon price of 25 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.933 [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 459,900 up and 65,700 down
- Mix: generation share: coal −10.8 points, gas +5.0 points, solar +3.2 points, wind +2.7 points, hydro −0.06 points.

**C20 price_110_gas_16** (test C20/price_110_gas_16, test file 8541d10d0c, model 0bb3c956db)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 110 $ a tonne of CO2e; gas costs 16.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.19 [cost scaling]; carbon price of 110 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +13.1 points, wind +4.4 points, gas +0.6 points, hydro −0.6 points.

**C20 price_65_gas_13_5_r8** (test C20/price_65_gas_13_5_r8, test file 8541d10d0c, model 0bb3c956db)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 65 $ a tonne of CO2e; gas costs 13.50 $/GJ instead of 13.39 $/GJ; everything new is paid off at 8% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.1 to 1.12 [cost scaling]; storage annual capital charge of 7 technologies × 1.09 to 1.18 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.01 [cost scaling]; transmission annual capital charge × 1.15 [cost scaling]; carbon price of 65 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 8% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, solar +8.3 points, gas +6.1 points, wind +3.3 points, hydro −0.2 points.

**C11 tx_1_25_price_60_gas_15** (test C11/tx_1_25_price_60_gas_15, test file 8541d10d0c, model 0bb3c956db)

- Label: Interconnector and renewable zone transmission costs x1.25; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 60 $ a tonne of CO2e; gas costs 15.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.12 [cost scaling]; renewable zone transmission cost in 13 places × 1.25 [cost scaling]; interconnector cost in 32 places × 1.25 [cost scaling]; carbon price of 60 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
- Mix: generation share: coal −11.6 points, solar +8.0 points, wind +2.5 points, gas +1.3 points, hydro −0.2 points.

**C11 tx_0_75_renewables_m0_5_price_55_gas_14** (test C11/tx_0_75_renewables_m0_5_price_55_gas_14, test file 8541d10d0c, model 0bb3c956db)

- Label: Interconnector and renewable zone transmission costs x0.75; solar, wind and battery build costs 50% of the way from CSIRO's to GenCost's Global NZE by 2050 values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 55 $ a tonne of CO2e; gas costs 14.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.05 [cost scaling]; carbon price of 55 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [cost scaling]; renewable zone transmission cost in 13 places × 0.75 [cost scaling]; interconnector cost in 32 places × 0.75 [cost scaling]; fossil share target removed [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down, transmission capacity 32 down
- Mix: generation share: coal −17.6 points, solar +14.2 points, wind +2.3 points, gas +1.5 points, hydro −0.4 points.

**C12 renewables_p0_5_price_80_gas_14** (test C12/renewables_p0_5_price_80_gas_14, test file 8541d10d0c, model 0bb3c956db)

- Label: Solar, wind and battery build costs 50% of the way from CSIRO's to GenCost's Current policies values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 80 $ a tonne of CO2e; gas costs 14.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 1.04 to 1.08 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.06 to 1.08 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.05 [cost scaling]; carbon price of 80 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 up, hourly generation 525,600 up, storage capacity 45 up
- Mix: generation share: coal −17.6 points, solar +9.3 points, wind +4.8 points, gas +3.8 points, hydro −0.4 points.

**C01 csiro_renewables_m0_5_price_200** (test C01/csiro_renewables_m0_5_price_200, test file 8541d10d0c, model 0bb3c956db)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); solar, wind and battery build costs 50% of the way from CSIRO's to GenCost's Global NZE by 2050 values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 200 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 200 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.4 points, nuclear +6.0 points, gas −1.7 points, wind −0.8 points, hydro −0.4 points.

**C01 csiro_renewables_m0_75_price_75** (test C01/csiro_renewables_m0_75_price_75, test file 8541d10d0c, model 0bb3c956db)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); solar, wind and battery build costs 75% of the way from CSIRO's to GenCost's Global NZE by 2050 values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.888 to 0.978 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.747 to 0.771 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +12.9 points, nuclear +6.5 points, wind −2.9 points, gas +1.2 points, hydro −0.2 points.

**C01 csiro_price_85_gas_15_5** (test C01/csiro_price_85_gas_15_5, test file 8541d10d0c, model 0bb3c956db)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 85 $ a tonne of CO2e; gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; carbon price of 85 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +9.3 points, nuclear +6.4 points, wind +1.2 points, gas +0.8 points, hydro −0.2 points.

**C04 by_record_price_45_gas_15_5** (test C04/by_record_price_45_gas_15_5, test file 8541d10d0c, model 0bb3c956db)

- Label: Coal, gas and gas or hydrogen engines paid off over 40 years, nuclear and pumped hydro over 60, as such plants have actually run (wind, solar and batteries keep CSIRO's lives); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 45 $ a tonne of CO2e; gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; carbon price of 45 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 5 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; fossil share target removed [changing a limit]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 135 down, hourly generation 525,600 up, storage capacity 45 down
- Mix: generation share: coal −8.7 points, solar +6.2 points, wind +2.4 points, gas +0.2 points, hydro −0.2 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A fixed mix, or the cheapest mix | price_150_gas_15_5 | -17.58 | -0.16 | +0.00 | -0.61 | +13.86 | +4.50 | +0.00 |
| A fixed mix, or the cheapest mix | price_20_gas_16 | -0.51 | -2.65 | +0.00 | -0.07 | +2.82 | +0.41 | +0.00 |
| A fixed mix, or the cheapest mix | price_200_gas_12 | -17.58 | +0.06 | +0.00 | -0.61 | +13.71 | +4.42 | +0.00 |
| A fixed mix, or the cheapest mix | price_90_gas_14_r9 | -17.58 | +5.91 | +0.00 | -0.23 | +8.69 | +3.21 | +0.00 |
| A fixed mix, or the cheapest mix | price_25_gas_12_5 | -10.81 | +5.00 | +0.00 | -0.06 | +3.18 | +2.69 | +0.00 |
| A fixed mix, or the cheapest mix | price_110_gas_16 | -17.58 | +0.58 | +0.00 | -0.56 | +13.14 | +4.42 | +0.00 |
| A fixed mix, or the cheapest mix | price_65_gas_13_5_r8 | -17.58 | +6.12 | +0.00 | -0.21 | +8.35 | +3.32 | +0.00 |
| The cost of transmission lines | tx_1_25_price_60_gas_15 | -11.60 | +1.33 | +0.00 | -0.24 | +7.96 | +2.55 | +0.00 |
| The cost of transmission lines | tx_0_75_renewables_m0_5_price_55_gas_14 | -17.58 | +1.52 | +0.00 | -0.44 | +14.16 | +2.33 | +0.00 |
| How fast technology costs fall | renewables_p0_5_price_80_gas_14 | -17.58 | +3.78 | +0.00 | -0.36 | +9.31 | +4.85 | +0.00 |
| If the first nuclear plants are built | csiro_renewables_m0_5_price_200 | -17.58 | -1.66 | +0.00 | -0.41 | +14.45 | -0.82 | +6.02 |
| If the first nuclear plants are built | csiro_renewables_m0_75_price_75 | -17.58 | +1.22 | +0.00 | -0.21 | +12.94 | -2.87 | +6.50 |
| If the first nuclear plants are built | csiro_price_85_gas_15_5 | -17.58 | +0.82 | +0.00 | -0.24 | +9.35 | +1.25 | +6.39 |
| How long power plants are paid off over | by_record_price_45_gas_15_5 | -8.66 | +0.23 | +0.00 | -0.18 | +6.22 | +2.39 | +0.00 |
