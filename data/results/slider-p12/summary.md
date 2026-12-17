# Batch results: slider-p12.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of transmission lines | tx_1_5_price_75 | NUC | +3,981 | +12.27 | either | pass | 0.000127 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_75_price_40_gas_14 | NUC | +3,590 | +11.06 | either | pass | 0.000108 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_25_price_35 | NUC | +2,172 | +6.70 | either | pass | 0.000165 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_4_price_45 | NUC | +2,861 | +8.82 | either | pass | 0.000177 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_6_price_65_gas_15_5 | NUC | +4,651 | +14.33 | either | pass | 9.2e-05 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_m0_5_price_60_gas_15 | NUC | +2,138 | +6.59 | either | pass | 0.000192 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_p0_25_price_45_gas_15_5 | NUC | +2,945 | +9.07 | either | pass | 0.000208 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_55_gas_14 | NUC | +2,456 | +7.57 | either | pass | 0.000218 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_50_gas_15 | NUC | +2,605 | +8.03 | either | pass | 0.000194 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C11 tx_1_6_price_65_gas_15_5 (+14.33%), C11 tx_1_5_price_75 (+12.27%), C11 tx_1_75_price_40_gas_14 (+11.06%)

## Label and change record

**C11 tx_1_5_price_75** (test C11/tx_1_5_price_75, test file 0920e23933, model 1ae570bc3d)

- Label: Interconnector and renewable zone transmission costs x1.5; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]; carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, solar +8.4 points, gas +5.9 points, wind +3.5 points, hydro −0.2 points.

**C11 tx_1_75_price_40_gas_14** (test C11/tx_1_75_price_40_gas_14, test file 0920e23933, model 1ae570bc3d)

- Label: Interconnector and renewable zone transmission costs x1.75; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 40 $ a tonne of CO2e; gas costs 14.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.05 [cost scaling]; renewable zone transmission cost in 13 places × 1.75 [cost scaling]; interconnector cost in 32 places × 1.75 [cost scaling]; carbon price of 40 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
- Mix: generation share: coal −8.2 points, gas +3.2 points, solar +2.9 points, wind +2.3 points, hydro −0.06 points.

**C11 tx_1_25_price_35** (test C11/tx_1_25_price_35, test file 0920e23933, model 1ae570bc3d)

- Label: Interconnector and renewable zone transmission costs x1.25; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 35 $ a tonne of CO2e. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.25 [cost scaling]; interconnector cost in 32 places × 1.25 [cost scaling]; carbon price of 35 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
- Mix: generation share: coal −9.8 points, solar +4.1 points, gas +3.3 points, wind +2.4 points, hydro −0.08 points.

**C11 tx_1_4_price_45** (test C11/tx_1_4_price_45, test file 0920e23933, model 1ae570bc3d)

- Label: Interconnector and renewable zone transmission costs x1.4; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 45 $ a tonne of CO2e. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.4 [cost scaling]; interconnector cost in 32 places × 1.4 [cost scaling]; carbon price of 45 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
- Mix: generation share: coal −10.8 points, solar +4.8 points, gas +3.6 points, wind +2.5 points, hydro −0.1 points.

**C11 tx_1_6_price_65_gas_15_5** (test C11/tx_1_6_price_65_gas_15_5, test file 0920e23933, model 1ae570bc3d)

- Label: Interconnector and renewable zone transmission costs x1.6; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 65 $ a tonne of CO2e; gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; renewable zone transmission cost in 13 places × 1.6 [cost scaling]; interconnector cost in 32 places × 1.6 [cost scaling]; carbon price of 65 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
- Mix: generation share: coal −10.5 points, solar +7.2 points, wind +2.4 points, gas +1.1 points, hydro −0.2 points.

**C12 renewables_m0_5_price_60_gas_15** (test C12/renewables_m0_5_price_60_gas_15, test file 0920e23933, model 1ae570bc3d)

- Label: Solar, wind and battery build costs 50% of the way from CSIRO's to GenCost's Global NZE by 2050 values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 60 $ a tonne of CO2e; gas costs 15.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.12 [cost scaling]; carbon price of 60 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [cost scaling]; fossil share target removed [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down
- Mix: generation share: coal −14.2 points, solar +13.4 points, gas +0.6 points, wind +0.5 points, hydro −0.4 points.

**C12 renewables_p0_25_price_45_gas_15_5** (test C12/renewables_p0_25_price_45_gas_15_5, test file 0920e23933, model 1ae570bc3d)

- Label: Solar, wind and battery build costs 25% of the way from CSIRO's to GenCost's Current policies values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 45 $ a tonne of CO2e; gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 1.02 to 1.04 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.03 to 1.04 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; carbon price of 45 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 up, hourly generation 525,600 up, storage capacity 45 up
- Mix: generation share: coal −9.4 points, solar +6.9 points, wind +2.6 points, hydro −0.2 points, gas +0.05 points.

**C20 price_55_gas_14** (test C20/price_55_gas_14, test file 0920e23933, model 1ae570bc3d)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 55 $ a tonne of CO2e; gas costs 14.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.05 [cost scaling]; carbon price of 55 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −14.0 points, solar +8.9 points, wind +3.1 points, gas +2.3 points, hydro −0.3 points.

**C20 price_50_gas_15** (test C20/price_50_gas_15, test file 0920e23933, model 1ae570bc3d)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e; gas costs 15.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.12 [cost scaling]; carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −11.0 points, solar +8.1 points, wind +2.8 points, gas +0.3 points, hydro −0.3 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of transmission lines | tx_1_5_price_75 | -17.58 | +5.90 | +0.00 | -0.25 | +8.40 | +3.53 | +0.00 |
| The cost of transmission lines | tx_1_75_price_40_gas_14 | -8.23 | +3.16 | +0.00 | -0.06 | +2.85 | +2.28 | +0.00 |
| The cost of transmission lines | tx_1_25_price_35 | -9.78 | +3.33 | +0.00 | -0.08 | +4.11 | +2.43 | +0.00 |
| The cost of transmission lines | tx_1_4_price_45 | -10.77 | +3.57 | +0.00 | -0.10 | +4.78 | +2.51 | +0.00 |
| The cost of transmission lines | tx_1_6_price_65_gas_15_5 | -10.52 | +1.08 | +0.00 | -0.21 | +7.25 | +2.39 | +0.00 |
| How fast technology costs fall | renewables_m0_5_price_60_gas_15 | -14.16 | +0.59 | +0.00 | -0.39 | +13.43 | +0.52 | +0.00 |
| How fast technology costs fall | renewables_p0_25_price_45_gas_15_5 | -9.36 | +0.05 | +0.00 | -0.20 | +6.87 | +2.64 | +0.00 |
| A fixed mix, or the cheapest mix | price_55_gas_14 | -13.99 | +2.28 | +0.00 | -0.26 | +8.86 | +3.10 | +0.00 |
| A fixed mix, or the cheapest mix | price_50_gas_15 | -10.96 | +0.33 | +0.00 | -0.27 | +8.07 | +2.83 | +0.00 |
