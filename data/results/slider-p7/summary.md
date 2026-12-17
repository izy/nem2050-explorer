# Batch results: slider-p7.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of transmission lines | tx_2_price_100 | NUC | +5,769 | +17.78 | either | pass | 0.00017 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_0_75_renewables_high_gas_high | NUC | +1,359 | +4.19 | either | pass | 5e-06 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_5_price_50 | NUC | +3,249 | +10.01 | either | pass | 2.3e-05 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_5_renewables_m0_5_r5_gas_15 | NUC | -4,295 | -13.24 | either | pass | 0.0 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_25_renewables_p0_5_by_record | NUC | +416 | +1.28 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_high_price_100 | NUC | +4,796 | +14.78 | either | pass | 0.000209 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_m0_5_price_150 | NUC | +3,333 | +10.27 | either | pass | 0.000125 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_75_gas_low | NUC | +836 | +2.58 | either | pass | 0.0001 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_35_gas_high | NUC | +2,637 | +8.13 | either | pass | 0.000168 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_100_gas_13_r5 | NUC | -2,180 | -6.72 | either | pass | 0.000111 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_40_gas_15_5 | NUC | +2,411 | +7.43 | either | pass | 0.000234 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_by_record_price_150 | NUC | +6,311 | +19.45 | either | pass | 0.000103 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_by_record_price_100 | NUC | +5,403 | +16.65 | either | pass | 8.9e-05 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | cost_15000_tx_1_5_renewables_m0_5_price_100 | NUC | +9,473 | +29.19 | either | pass | 3.4e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C02 cost_15000_tx_1_5_renewables_m0_5_price_100 (+29.19%), C01 csiro_by_record_price_150 (+19.45%), C11 tx_2_price_100 (+17.78%)

## Label and change record

**C11 tx_2_price_100** (test C11/tx_2_price_100, test file 66ece22c35, model c1ce2e6db1)

- Label: Interconnector and renewable zone transmission costs x2; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 2 [cost scaling]; interconnector cost in 32 places × 2 [cost scaling]; carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, solar +8.0 points, gas +6.0 points, wind +3.8 points, hydro −0.2 points.

**C11 tx_0_75_renewables_high_gas_high** (test C11/tx_0_75_renewables_high_gas_high, test file 66ece22c35, model c1ce2e6db1)

- Label: Interconnector and renewable zone transmission costs x0.75; solar, wind and batteries cost what GenCost's Current policies scenario has for 2050; gas costs 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 1.08 to 1.15 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.13 to 1.15 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; renewable zone transmission cost in 13 places × 0.75 [cost scaling]; interconnector cost in 32 places × 0.75 [cost scaling]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: generating capacity 60 up, hourly generation 262,800 up, storage capacity 45 up, transmission capacity 32 down
- Mix: generation share: gas −5.0 points, coal +4.7 points, wind +1.1 points, solar −0.7 points, hydro −0.06 points.

**C11 tx_1_5_price_50** (test C11/tx_1_5_price_50, test file 66ece22c35, model c1ce2e6db1)

- Label: Interconnector and renewable zone transmission costs x1.5; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]; carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
- Mix: generation share: coal −11.3 points, solar +5.0 points, gas +3.8 points, wind +2.6 points, hydro −0.09 points.

**C11 tx_1_5_renewables_m0_5_r5_gas_15** (test C11/tx_1_5_renewables_m0_5_r5_gas_15, test file 66ece22c35, model c1ce2e6db1)

- Label: Interconnector and renewable zone transmission costs x1.5; solar, wind and battery build costs halfway from CSIRO's to GenCost's Global NZE by 2050 values; everything new is paid off at 5% a year instead of 7%; gas costs 15.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.12 [cost scaling]; renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]; capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [cost scaling]; annual capital charge of 7 technologies × 0.777 to 0.811 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; discount rate 7% → 5% [input]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, hourly generation 262,800 up, storage capacity 90 down, transmission capacity 32 up
- Mix: generation share: solar +3.4 points, gas −3.2 points, wind −3.2 points, coal +3.0 points.

**C11 tx_1_25_renewables_p0_5_by_record** (test C11/tx_1_25_renewables_p0_5_by_record, test file 66ece22c35, model c1ce2e6db1)

- Label: Interconnector and renewable zone transmission costs x1.25; solar, wind and battery build costs halfway from CSIRO's to GenCost's Current policies values; coal, gas and gas or hydrogen engines paid off over 40 years, nuclear and pumped hydro over 60, as such plants have actually run (wind, solar and batteries keep CSIRO's lives). Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 1.04 to 1.08 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.06 to 1.08 [cost scaling]; renewable zone transmission cost in 13 places × 1.25 [cost scaling]; interconnector cost in 32 places × 1.25 [cost scaling]; annual capital charge of 5 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 60 up and 135 down, storage capacity 45 up and 45 down, transmission capacity 32 up
- Mix: generation share: solar −1.1 points, wind +1.1 points, coal −0.3 points, gas +0.3 points.

**C12 renewables_high_price_100** (test C12/renewables_high_price_100, test file 66ece22c35, model c1ce2e6db1)

- Label: Solar, wind and batteries cost what GenCost's Current policies scenario has for 2050; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 1.08 to 1.15 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.13 to 1.15 [cost scaling]; carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 up, hourly generation 525,600 up, storage capacity 45 up
- Mix: generation share: coal −17.6 points, solar +7.9 points, wind +5.9 points, gas +4.1 points, hydro −0.3 points.

**C12 renewables_m0_5_price_150** (test C12/renewables_m0_5_price_150, test file 66ece22c35, model c1ce2e6db1)

- Label: Solar, wind and battery build costs halfway from CSIRO's to GenCost's Global NZE by 2050 values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [cost scaling]; fossil share target removed [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down
- Mix: generation share: coal −17.6 points, solar +16.1 points, wind +1.9 points, hydro −0.6 points, gas +0.2 points.

**C20 price_75_gas_low** (test C20/price_75_gas_low, test file 66ece22c35, model c1ce2e6db1)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e; gas costs 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: either.
- Record: carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 459,900 up and 65,700 down
- Mix: generation share: coal −17.6 points, gas +11.4 points, solar +3.6 points, wind +2.6 points, hydro −0.07 points.

**C20 price_35_gas_high** (test C20/price_35_gas_high, test file 66ece22c35, model c1ce2e6db1)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 35 $ a tonne of CO2e; gas costs 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; carbon price of 35 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: solar +5.4 points, coal −3.1 points, gas −3.0 points, wind +0.9 points, hydro −0.1 points.

**C20 price_100_gas_13_r5** (test C20/price_100_gas_13_r5, test file 66ece22c35, model c1ce2e6db1)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e; gas costs 13.00 $/GJ instead of 13.39 $/GJ; everything new is paid off at 5% a year instead of 7%. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.777 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.971 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: coal −17.6 points, solar +13.1 points, wind +5.3 points, hydro −0.6 points, gas −0.2 points.

**C20 price_40_gas_15_5** (test C20/price_40_gas_15_5, test file 66ece22c35, model c1ce2e6db1)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 40 $ a tonne of CO2e; gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; carbon price of 40 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −8.6 points, solar +7.1 points, wind +2.1 points, gas −0.4 points, hydro −0.2 points.

**C01 csiro_by_record_price_150** (test C01/csiro_by_record_price_150, test file 66ece22c35, model c1ce2e6db1)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); coal, gas and gas or hydrogen engines paid off over 40 years, nuclear and pumped hydro over 60, as such plants have actually run (wind, solar and batteries keep CSIRO's lives); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS and combined-cycle gas with CCS changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 135 down, hourly generation 525,600 up, storage capacity 45 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 5,546 $m a year
- Mix: generation share: coal −17.6 points, solar +9.5 points, nuclear +6.3 points, wind +1.6 points, gas +0.4 points, hydro −0.3 points.

**C01 csiro_by_record_price_100** (test C01/csiro_by_record_price_100, test file 66ece22c35, model c1ce2e6db1)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); coal, gas and gas or hydrogen engines paid off over 40 years, nuclear and pumped hydro over 60, as such plants have actually run (wind, solar and batteries keep CSIRO's lives); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS and combined-cycle gas with CCS changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 135 down, hourly generation 525,600 up, storage capacity 45 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 5,546 $m a year
- Mix: generation share: coal −17.6 points, solar +7.8 points, nuclear +6.5 points, gas +2.1 points, wind +1.4 points, hydro −0.2 points.

**C02 cost_15000_tx_1_5_renewables_m0_5_price_100** (test C02/cost_15000_tx_1_5_renewables_m0_5_price_100, test file 66ece22c35, model c1ce2e6db1)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 15,000 $/kW before financing and its first-of-a-kind cost scaled to match; interconnector and renewable zone transmission costs x1.5; solar, wind and battery build costs halfway from CSIRO's to GenCost's Global NZE by 2050 values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]; carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [cost scaling]; capital cost of large-scale nuclear, large-scale solar and onshore wind × 0.925 to 1.56 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 1.56 of the data's [forcing a build]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 54 up and 21 down, hourly generation 525,600 up, storage capacity 45 down, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 8,656 $m a year
- Mix: generation share: coal −17.6 points, solar +10.4 points, nuclear +6.5 points, gas +2.1 points, wind −1.4 points, hydro −0.2 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of transmission lines | tx_2_price_100 | -17.58 | +6.02 | +0.00 | -0.24 | +8.00 | +3.81 | +0.00 |
| The cost of transmission lines | tx_0_75_renewables_high_gas_high | +4.70 | -4.99 | +0.00 | -0.06 | -0.71 | +1.07 | +0.00 |
| The cost of transmission lines | tx_1_5_price_50 | -11.34 | +3.84 | +0.00 | -0.09 | +4.99 | +2.60 | +0.00 |
| The cost of transmission lines | tx_1_5_renewables_m0_5_r5_gas_15 | +3.03 | -3.22 | +0.00 | -0.03 | +3.42 | -3.20 | +0.00 |
| The cost of transmission lines | tx_1_25_renewables_p0_5_by_record | -0.30 | +0.30 | +0.00 | +0.00 | -1.13 | +1.13 | +0.00 |
| How fast technology costs fall | renewables_high_price_100 | -17.58 | +4.08 | +0.00 | -0.31 | +7.88 | +5.93 | +0.00 |
| How fast technology costs fall | renewables_m0_5_price_150 | -17.58 | +0.19 | +0.00 | -0.61 | +16.05 | +1.95 | +0.00 |
| A fixed mix, or the cheapest mix | price_75_gas_low | -17.58 | +11.37 | +0.00 | -0.07 | +3.64 | +2.65 | +0.00 |
| A fixed mix, or the cheapest mix | price_35_gas_high | -3.09 | -3.01 | +0.00 | -0.15 | +5.37 | +0.87 | +0.00 |
| A fixed mix, or the cheapest mix | price_100_gas_13_r5 | -17.58 | -0.20 | +0.00 | -0.62 | +13.12 | +5.28 | +0.00 |
| A fixed mix, or the cheapest mix | price_40_gas_15_5 | -8.63 | -0.37 | +0.00 | -0.20 | +7.12 | +2.08 | +0.00 |
| If the first nuclear plants are built | csiro_by_record_price_150 | -17.58 | +0.37 | +0.00 | -0.26 | +9.52 | +1.64 | +6.31 |
| If the first nuclear plants are built | csiro_by_record_price_100 | -17.58 | +2.06 | +0.00 | -0.17 | +7.77 | +1.38 | +6.55 |
| What a nuclear plant costs to build | cost_15000_tx_1_5_renewables_m0_5_price_100 | -17.58 | +2.15 | +0.00 | -0.17 | +10.41 | -1.36 | +6.55 |
