# Batch results: slider-p13.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A fixed mix, or the cheapest mix | price_60_r4 | NUC | -5,229 | -16.12 | either | pass | 0.000152 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_130_gas_12_r8 | NUC | +6,098 | +18.79 | either | pass | 0.000109 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_300_gas_15 | NUC | +6,707 | +20.67 | either | pass | 0.000106 | the answer is the NUC's | yes |
| How fast technology costs fall | renewables_p0_75_price_90 | NUC | +4,192 | +12.92 | either | pass | 0.00016 | the answer is the NUC's | yes |
| The cost of transmission lines | tx_1_75_price_120_gas_16 | NUC | +6,604 | +20.35 | either | pass | 0.000128 | the answer is the NUC's | yes |
| How long power plants are paid off over | plus_5_price_70_gas_14_5 | NUC | +1,621 | +5.00 | either | pass | 7.3e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C20 price_300_gas_15 (+20.67%), C11 tx_1_75_price_120_gas_16 (+20.35%), C20 price_130_gas_12_r8 (+18.79%)

## Label and change record

**C20 price_60_r4** (test C20/price_60_r4, test file 81ec8946be, model eadfce596f)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 60 $ a tonne of CO2e; everything new is paid off at 4% a year instead of 7%. Expected cost: either.
- Record: carbon price of 60 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.678 to 0.725 [cost scaling]; storage annual capital charge of 7 technologies × 0.568 to 0.758 [cost scaling]; transmission annual capital charge × 0.607 [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 4% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: coal −17.6 points, solar +12.6 points, wind +6.0 points, hydro −0.6 points, gas −0.4 points.

**C20 price_130_gas_12_r8** (test C20/price_130_gas_12_r8, test file 81ec8946be, model eadfce596f)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 130 $ a tonne of CO2e; gas costs 12.00 $/GJ instead of 13.39 $/GJ; everything new is paid off at 8% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.1 to 1.12 [cost scaling]; storage annual capital charge of 7 technologies × 1.09 to 1.18 [cost scaling]; transmission annual capital charge × 1.15 [cost scaling]; carbon price of 130 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.896 [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 8% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 459,900 up and 65,700 down, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, solar +10.5 points, gas +3.8 points, wind +3.6 points, hydro −0.4 points.

**C20 price_300_gas_15** (test C20/price_300_gas_15, test file 81ec8946be, model eadfce596f)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e; gas costs 15.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.12 [cost scaling]; carbon price of 300 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +16.1 points, wind +5.2 points, gas −3.0 points, hydro −0.8 points.

**C12 renewables_p0_75_price_90** (test C12/renewables_p0_75_price_90, test file 81ec8946be, model eadfce596f)

- Label: Solar, wind and battery build costs 75% of the way from CSIRO's to GenCost's Current policies values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 90 $ a tonne of CO2e. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 1.06 to 1.11 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.09 to 1.11 [cost scaling]; carbon price of 90 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 up, hourly generation 525,600 up, storage capacity 45 up
- Mix: generation share: coal −17.6 points, solar +8.2 points, wind +5.3 points, gas +4.3 points, hydro −0.3 points.

**C11 tx_1_75_price_120_gas_16** (test C11/tx_1_75_price_120_gas_16, test file 81ec8946be, model eadfce596f)

- Label: Interconnector and renewable zone transmission costs x1.75; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 120 $ a tonne of CO2e; gas costs 16.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.19 [cost scaling]; renewable zone transmission cost in 13 places × 1.75 [cost scaling]; interconnector cost in 32 places × 1.75 [cost scaling]; carbon price of 120 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, solar +11.5 points, wind +3.4 points, gas +3.1 points, hydro −0.4 points.

**C04 plus_5_price_70_gas_14_5** (test C04/plus_5_price_70_gas_14_5, test file 81ec8946be, model eadfce596f)

- Label: Every plant is paid off over 5 years longer than CSIRO's lives; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 70 $ a tonne of CO2e; gas costs 14.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.08 [cost scaling]; carbon price of 70 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.939 to 0.958 [cost scaling]; storage annual capital charge of 7 technologies × 0.909 to 0.98 [cost scaling]; fossil share target removed [changing a limit]; economic life changed for 13 technologies (combined-cycle gas 25 → 30 years; combined-cycle gas with CCS 25 → 30 years; large-scale nuclear 30 → 35 years; small modular nuclear 30 → 35 years; open-cycle gas 25 → 30 years; gas engines 25 → 30 years; …) [input]; storage economic life changed for 7 technologies (2-hour batteries 20 → 25 years; 4-hour batteries 20 → 25 years; 8-hour batteries 20 → 25 years; 10-hour pumped hydro 40 → 45 years; 159-hour pumped hydro 40 → 45 years; 24-hour pumped hydro 40 → 45 years; …) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down
- Mix: generation share: coal −17.6 points, solar +11.0 points, wind +4.2 points, gas +2.8 points, hydro −0.4 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A fixed mix, or the cheapest mix | price_60_r4 | -17.58 | -0.44 | +0.00 | -0.64 | +12.62 | +6.03 | +0.00 |
| A fixed mix, or the cheapest mix | price_130_gas_12_r8 | -17.58 | +3.84 | +0.00 | -0.36 | +10.46 | +3.63 | +0.00 |
| A fixed mix, or the cheapest mix | price_300_gas_15 | -17.58 | -2.96 | +0.00 | -0.83 | +16.15 | +5.21 | +0.00 |
| How fast technology costs fall | renewables_p0_75_price_90 | -17.58 | +4.28 | +0.00 | -0.29 | +8.24 | +5.35 | +0.00 |
| The cost of transmission lines | tx_1_75_price_120_gas_16 | -17.58 | +3.15 | +0.00 | -0.44 | +11.49 | +3.37 | +0.00 |
| How long power plants are paid off over | plus_5_price_70_gas_14_5 | -17.58 | +2.78 | +0.00 | -0.42 | +10.99 | +4.23 | +0.00 |
