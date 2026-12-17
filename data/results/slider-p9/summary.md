# Batch results: slider-p9.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of borrowing (the discount rate) | r5_gas_high | | | | | | | | not yet solved |
| A fixed mix, or the cheapest mix | price_45_gas_16 | NUC | +2,708 | +8.35 | either | pass | 0.000136 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_60_gas_14_5 | NUC | +2,750 | +8.48 | either | pass | 0.000316 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_30_gas_15 | NUC | +1,914 | +5.90 | either | pass | 0.000147 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_80_gas_15_5 | NUC | +3,535 | +10.89 | either | pass | 0.000247 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_120_gas_14 | NUC | +3,816 | +11.76 | either | pass | 0.000195 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_50_gas_16_5_r6 | NUC | +326 | +1.00 | either | pass | 0.000129 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_70_gas_14 | NUC | +2,813 | +8.67 | either | pass | 0.000234 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_35_gas_14_5_r8 | NUC | +4,595 | +14.16 | either | pass | 0.000234 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_renewables_low_price_75 | NUC | +4,540 | +13.99 | either | pass | 0.000104 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_renewables_m0_25_price_50 | NUC | +5,195 | +16.01 | either | pass | 0.000263 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C01 csiro_renewables_m0_25_price_50 (+16.01%), C20 price_35_gas_14_5_r8 (+14.16%), C01 csiro_renewables_low_price_75 (+13.99%)

## Label and change record

**C20 price_45_gas_16** (test C20/price_45_gas_16, test file 193ea2221a, model 61e147fbb7)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 45 $ a tonne of CO2e; gas costs 16.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.19 [cost scaling]; carbon price of 45 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −9.2 points, solar +7.9 points, wind +2.1 points, gas −0.6 points, hydro −0.2 points.

**C20 price_60_gas_14_5** (test C20/price_60_gas_14_5, test file 193ea2221a, model 61e147fbb7)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 60 $ a tonne of CO2e; gas costs 14.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.08 [cost scaling]; carbon price of 60 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −13.8 points, solar +9.6 points, wind +3.0 points, gas +1.6 points, hydro −0.3 points.

**C20 price_30_gas_15** (test C20/price_30_gas_15, test file 193ea2221a, model 61e147fbb7)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 30 $ a tonne of CO2e; gas costs 15.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.12 [cost scaling]; carbon price of 30 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −6.1 points, solar +5.2 points, wind +1.6 points, gas −0.6 points, hydro −0.1 points.

**C20 price_80_gas_15_5** (test C20/price_80_gas_15_5, test file 193ea2221a, model 61e147fbb7)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 80 $ a tonne of CO2e; gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; carbon price of 80 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +11.6 points, wind +4.4 points, gas +2.1 points, hydro −0.5 points.

**C20 price_120_gas_14** (test C20/price_120_gas_14, test file 193ea2221a, model 61e147fbb7)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 120 $ a tonne of CO2e; gas costs 14.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.05 [cost scaling]; carbon price of 120 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +12.2 points, wind +4.5 points, gas +1.4 points, hydro −0.6 points.

**C20 price_50_gas_16_5_r6** (test C20/price_50_gas_16_5_r6, test file 193ea2221a, model 61e147fbb7)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e; gas costs 16.50 $/GJ instead of 13.39 $/GJ; everything new is paid off at 6% a year instead of 7%. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.23 [cost scaling]; carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.885 to 0.903 [cost scaling]; storage annual capital charge of 7 technologies × 0.838 to 0.915 [cost scaling]; transmission annual capital charge × 0.859 [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 6% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: coal −9.9 points, solar +9.6 points, wind +2.6 points, gas −2.0 points, hydro −0.4 points.

**C20 price_70_gas_14** (test C20/price_70_gas_14, test file 193ea2221a, model 61e147fbb7)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 70 $ a tonne of CO2e; gas costs 14.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.05 [cost scaling]; carbon price of 70 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +10.6 points, wind +3.8 points, gas +3.6 points, hydro −0.3 points.

**C20 price_35_gas_14_5_r8** (test C20/price_35_gas_14_5_r8, test file 193ea2221a, model 61e147fbb7)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 35 $ a tonne of CO2e; gas costs 14.50 $/GJ instead of 13.39 $/GJ; everything new is paid off at 8% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.1 to 1.12 [cost scaling]; storage annual capital charge of 7 technologies × 1.09 to 1.18 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.08 [cost scaling]; transmission annual capital charge × 1.15 [cost scaling]; carbon price of 35 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 8% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: coal −9.8 points, solar +4.7 points, gas +3.0 points, wind +2.2 points, hydro −0.1 points.

**C01 csiro_renewables_low_price_75** (test C01/csiro_renewables_low_price_75, test file 193ea2221a, model 61e147fbb7)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); solar, wind and batteries cost what GenCost's Global NZE by 2050 scenario has for 2050; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.85 to 0.97 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.6 points, nuclear +6.5 points, wind −4.1 points, gas +0.9 points, hydro −0.2 points.

**C01 csiro_renewables_m0_25_price_50** (test C01/csiro_renewables_m0_25_price_50, test file 193ea2221a, model 61e147fbb7)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); solar, wind and battery build costs 25% of the way from CSIRO's to GenCost's Global NZE by 2050 values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.963 to 0.993 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.916 to 0.924 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +8.4 points, nuclear +6.8 points, gas +2.8 points, wind −0.3 points, hydro −0.1 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A fixed mix, or the cheapest mix | price_45_gas_16 | -9.19 | -0.55 | +0.00 | -0.20 | +7.86 | +2.08 | +0.00 |
| A fixed mix, or the cheapest mix | price_60_gas_14_5 | -13.82 | +1.58 | +0.00 | -0.33 | +9.61 | +2.96 | +0.00 |
| A fixed mix, or the cheapest mix | price_30_gas_15 | -6.12 | -0.55 | +0.00 | -0.13 | +5.22 | +1.58 | +0.00 |
| A fixed mix, or the cheapest mix | price_80_gas_15_5 | -17.58 | +2.09 | +0.00 | -0.50 | +11.58 | +4.40 | +0.00 |
| A fixed mix, or the cheapest mix | price_120_gas_14 | -17.58 | +1.42 | +0.00 | -0.55 | +12.24 | +4.46 | +0.00 |
| A fixed mix, or the cheapest mix | price_50_gas_16_5_r6 | -9.89 | -1.96 | +0.00 | -0.36 | +9.62 | +2.59 | +0.00 |
| A fixed mix, or the cheapest mix | price_70_gas_14 | -17.58 | +3.58 | +0.00 | -0.35 | +10.56 | +3.79 | +0.00 |
| A fixed mix, or the cheapest mix | price_35_gas_14_5_r8 | -9.83 | +2.99 | +0.00 | -0.10 | +4.74 | +2.20 | +0.00 |
| If the first nuclear plants are built | csiro_renewables_low_price_75 | -17.58 | +0.93 | +0.00 | -0.23 | +14.56 | -4.14 | +6.45 |
| If the first nuclear plants are built | csiro_renewables_m0_25_price_50 | -17.56 | +2.83 | +0.00 | -0.14 | +8.43 | -0.33 | +6.76 |
