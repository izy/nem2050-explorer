# Batch results: slider-p2.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How finely the model looks at time | mean_2h | NUC | -365 | -1.12 | either | pass | 1.2e-05 | the answer is the NUC's | yes |
| The cost of transmission lines | low | NUC | -508 | -1.57 | down | pass | 1.2e-05 | the answer is the NUC's | yes |
| The cost of transmission lines | high | NUC | +1,782 | +5.49 | up | pass | 7e-06 | the answer is the NUC's | yes |
| How fast technology costs fall | low | NUC | -1,036 | -3.19 | either | pass | 1e-06 | the answer is the NUC's | yes |
| How fast technology costs fall | high | NUC | +1,127 | +3.47 | either | pass | 0.0 | the answer is the NUC's | yes |
| Battery and pumped hydro costs | low | NUC | -517 | -1.59 | down | pass | 8e-06 | the answer is the NUC's | yes |
| Battery and pumped hydro costs | high | NUC | +190 | +0.59 | up | pass | 2e-06 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | aemo_by_technology | NUC | +2,449 | +7.55 | up | pass | 0.0 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | r3_life_plus_10 | NUC | -12,000 | -36.98 | down | pass | 0.0 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | r10_life_low | NUC | +7,495 | +23.10 | up | pass | 0.0 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | rate_8_5 | NUC | +3,753 | +11.56 | up | pass | 4e-06 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | r5_gas_high | | | | | | | | not yet solved |
| A fixed mix, or the cheapest mix | price_75 | NUC | +2,700 | +8.32 | either | pass | 0.00023 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_250 | NUC | +5,727 | +17.65 | either | pass | 0.000134 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_400 | NUC | +7,371 | +22.72 | either | pass | 0.000233 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_316_r3 | NUC | -5,452 | -16.80 | either | pass | 0.000222 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_316_r10 | NUC | +16,068 | +49.52 | either | pass | 0.000116 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_316_gas_low | NUC | +5,686 | +17.52 | either | pass | 0.000161 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_316_gas_high | NUC | +7,281 | +22.44 | either | pass | 0.000338 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_35_r3 | NUC | -8,135 | -25.07 | either | pass | 9.5e-05 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_35_r10 | NUC | +8,950 | +27.58 | either | pass | 0.000356 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | low_r10 | NUC | +11,432 | +35.23 | either | pass | 6.2e-05 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | high_r3 | NUC | -4,348 | -13.40 | either | pass | 3e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_gas_low | NUC | +1,499 | +4.62 | either | pass | 4.1e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_gas_high | NUC | +4,430 | +13.65 | either | pass | 0.0001 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_150 | NUC | +7,416 | +22.85 | either | pass | 0.000131 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_517 | NUC | +10,780 | +33.22 | either | pass | 9.5e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C20 price_316_r10 (+49.52%), C05 r3_life_plus_10 (-36.98%), C02 low_r10 (+35.23%)

## Label and change record

**C06 mean_2h** (test C06/mean_2h, test file 7b4392d3bc, model bee8a3b2ac)

- Label: The same 2-hour steps, but each step's demand, wind, solar and hydro inflow are the average of its four half-hours instead of the last half-hour alone. Expected cost: either.
- Record: traces at the same 2 h steps, made by mean of each step's half-hours (structural: 176,923 values) [swapping data]
- Built model: right-hand sides changed: hourly demand balances 29,969 up and 35,731 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 5 up; 115,383 coefficients changed, in wind and solar output rows (111,208 rows)
- Mix: generation share: wind −0.7 points, solar +0.7 points, coal +0.09 points, gas −0.07 points.

**C11 low** (test C11/low, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Cheaper transmission: new interconnectors and renewable zone connections cost a quarter less. Expected cost: down.
- Record: renewable zone transmission cost in 13 places × 0.75 [cost scaling]; interconnector cost in 32 places × 0.75 [cost scaling]
- Built model: costs changed: generating capacity 52 down, transmission capacity 32 down
- Mix: generation share: gas −1.4 points, coal +1.1 points, wind +0.3 points.

**C11 high** (test C11/high, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Dearer transmission: new interconnectors and renewable zone connections cost twice as much. Expected cost: up.
- Record: renewable zone transmission cost in 13 places × 2 [cost scaling]; interconnector cost in 32 places × 2 [cost scaling]
- Built model: costs changed: generating capacity 52 up, transmission capacity 32 up
- Mix: generation share: gas +1.8 points, coal −1.7 points, solar −0.9 points, wind +0.8 points.

**C12 low** (test C12/low, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Build costs from GenCost's fastest-falling path (Global NZE by 2050): solar, wind, batteries and both CCS plants cheaper; coal, gas, hydrogen engines and nuclear slightly dearer; pumped hydro unchanged. Expected cost: either.
- Record: storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]; capital cost of 7 technologies × 0.85 to 1.01 [cost scaling]; capital cost of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 105 up and 90 down, storage capacity 45 down
- Mix: generation share: solar +6.7 points, wind −6.4 points, gas −0.9 points, coal +0.6 points.

**C12 high** (test C12/high, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Build costs from GenCost's slowest-falling path (Current policies): solar, wind, batteries, both CCS plants and small nuclear dearer; coal, gas, hydrogen engines and large nuclear slightly cheaper; pumped hydro unchanged. Expected cost: either.
- Record: storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.13 to 1.15 [cost scaling]; capital cost of 7 technologies × 0.99 to 1.15 [cost scaling]; capital cost of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 105 up and 90 down, storage capacity 45 up
- Mix: generation share: solar −1.3 points, wind +1.3 points, gas +0.3 points, coal −0.3 points.

**C16 low** (test C16/low, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Cheaper batteries: battery build costs 30% to 34% lower (GenCost's fastest-falling path); pumped hydro unchanged. Expected cost: down.
- Record: storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]
- Built model: costs changed: storage capacity 45 down
- Mix: generation share: solar +3.9 points, wind −3.7 points, gas −0.8 points, coal +0.7 points.

**C16 high** (test C16/high, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Dearer storage: batteries 13% to 15% dearer (GenCost's slowest-falling path) and pumped hydro 75% dearer. Expected cost: up.
- Record: storage capital cost of 6 technologies × 1.13 to 1.75 [cost scaling]
- Built model: costs changed: storage capacity 90 up
- Mix: generation share: solar −0.9 points, wind +0.9 points, gas +0.3 points, coal −0.3 points.

**C05 aemo_by_technology** (test C05/aemo_by_technology, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Finance cost by technology, as AEMO sets it: 7% to 10.5% a year depending on the technology (coal and gas dearest) instead of 7% for all; transmission stays at 7%. Expected cost: up.
- Record: annual capital charge of 6 technologies × 1.05 to 1.46 [cost scaling]; storage annual capital charge of 7 technologies × 1.09 to 1.28 [cost scaling]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 150 up, storage capacity 90 up
- Mix: generation share: gas +17.6 points, coal −17.6 points, wind −1.3 points, solar +1.2 points.

**C05 r3_life_plus_10** (test C05/r3_life_plus_10, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Two changes together: everything new is paid off at 3% a year instead of 7%, and every technology's economic life is 10 years longer. Expected cost: down.
- Record: annual capital charge of 7 technologies × 0.497 to 0.527 [cost scaling]; storage annual capital charge of 7 technologies × 0.412 to 0.52 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; discount rate 7% → 3% [input]; economic life changed for 13 technologies (combined-cycle gas 25 → 35 years; combined-cycle gas with CCS 25 → 35 years; large-scale nuclear 30 → 40 years; small modular nuclear 30 → 40 years; open-cycle gas 25 → 35 years; gas engines 25 → 35 years; …) [input]; storage economic life changed for 7 technologies (2-hour batteries 20 → 30 years; 4-hour batteries 20 → 30 years; 8-hour batteries 20 → 30 years; 10-hour pumped hydro 40 → 50 years; 159-hour pumped hydro 40 → 50 years; 24-hour pumped hydro 40 → 50 years; …) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: gas −5.5 points, coal +5.0 points, solar +1.0 points, wind −0.4 points, hydro −0.07 points.

**C05 r10_life_low** (test C05/r10_life_low, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Two changes together: everything new is paid off at 10% a year instead of 7%, and every technology with an economic life over 25 years is paid off over 25 years. Expected cost: up.
- Record: annual capital charge of 7 technologies × 1.32 to 1.44 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.73 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; discount rate 7% → 10% [input]; economic life changed for 7 technologies (large-scale nuclear 30 → 25 years; small modular nuclear 30 → 25 years; large-scale solar 30 → 25 years; black coal 30 → 25 years; black coal with CCS 30 → 25 years; fixed offshore wind 30 → 25 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 25 years; 159-hour pumped hydro 40 → 25 years; 24-hour pumped hydro 40 → 25 years; 48-hour pumped hydro 40 → 25 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: gas +17.9 points, coal −17.6 points, solar −1.0 points, wind +0.6 points, hydro +0.04 points.

**C05 rate_8_5** (test C05/rate_8_5, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Dearer finance: everything new is paid off at 8.5% a year instead of 7%. Expected cost: up.
- Record: annual capital charge of 7 technologies × 1.15 to 1.19 [cost scaling]; storage annual capital charge of 7 technologies × 1.14 to 1.28 [cost scaling]; transmission annual capital charge × 1.23 [cost scaling]; discount rate 7% → 8.5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: gas +6.7 points, coal −6.5 points, solar −0.5 points, wind +0.3 points.

**C20 price_75** (test C20/price_75, test file 7b4392d3bc, model bee8a3b2ac)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 75 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 75 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +10.3 points, gas +3.8 points, wind +3.8 points, hydro −0.3 points.

**C20 price_250** (test C20/price_250, test file 7b4392d3bc, model bee8a3b2ac)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 250 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 250 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +15.2 points, wind +4.6 points, gas −1.5 points, hydro −0.7 points.

**C20 price_400** (test C20/price_400, test file 7b4392d3bc, model bee8a3b2ac)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 400 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +17.2 points, gas −6.5 points, wind +4.8 points, hydrogen +3.0 points, hydro −0.9 points.

**C20 price_316_r3** (test C20/price_316_r3, test file 7b4392d3bc, model bee8a3b2ac)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e; everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: coal −17.6 points, solar +15.4 points, wind +9.6 points, gas −6.3 points, hydro −1.1 points.

**C20 price_316_r10** (test C20/price_316_r10, test file 7b4392d3bc, model bee8a3b2ac)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, solar +14.2 points, wind +3.8 points, hydro −0.6 points, gas +0.3 points.

**C20 price_316_gas_low** (test C20/price_316_gas_low, test file 7b4392d3bc, model bee8a3b2ac)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e; gas costs 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: either.
- Record: carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 459,900 up and 65,700 down
- Mix: generation share: coal −17.6 points, solar +15.2 points, wind +4.6 points, gas −1.5 points, hydro −0.7 points.

**C20 price_316_gas_high** (test C20/price_316_gas_high, test file 7b4392d3bc, model bee8a3b2ac)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e; gas costs 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +17.0 points, gas −5.2 points, wind +4.9 points, hydrogen +1.8 points, hydro −0.9 points.

**C20 price_35_r3** (test C20/price_35_r3, test file 7b4392d3bc, model bee8a3b2ac)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 35 $ a tonne of CO2e; everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: carbon price of 35 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: coal −12.0 points, solar +10.8 points, wind +5.0 points, gas −3.3 points, hydro −0.5 points.

**C20 price_35_r10** (test C20/price_35_r10, test file 7b4392d3bc, model bee8a3b2ac)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 35 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; carbon price of 35 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: gas +17.8 points, coal −17.6 points, solar −0.3 points, wind +0.06 points.

**C02 low_r10** (test C02/low_r10, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 6,700 $/kW and its first-of-a-kind cost scaled to match; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 1.32 to 1.54 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; capital cost of large-scale nuclear × 0.697 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.697 of the data's [forcing a build]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 7,185 $m a year
- Mix: generation share: gas +18.1 points, coal −17.6 points, nuclear +7.5 points, wind −5.9 points, solar −2.2 points, hydro +0.07 points.

**C02 high_r3** (test C02/high_r3, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 24,000 $/kW and its first-of-a-kind cost scaled to match; everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: capital cost of large-scale nuclear × 2.5 [cost scaling]; annual capital charge of 9 technologies × 0.509 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 2.5 of the data's [forcing a build]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 15 up and 180 down, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,771 $m a year
- Mix: generation share: nuclear +7.4 points, gas −6.2 points, coal +6.0 points, wind −5.9 points, solar −1.2 points.

**C01 csiro_gas_low** (test C01/csiro_gas_low, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); gas costs 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: hourly generation 262,800 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: gas +18.1 points, coal −17.6 points, nuclear +7.5 points, wind −6.1 points, solar −2.0 points, hydro +0.08 points.

**C01 csiro_gas_high** (test C01/csiro_gas_high, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); gas costs 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: hourly generation 262,800 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.4 points, wind −5.9 points, coal +4.5 points, gas −4.5 points, solar −1.5 points, hydro +0.05 points.

**C01 csiro_price_150** (test C01/csiro_price_150, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +10.3 points, nuclear +6.3 points, wind +1.4 points, hydro −0.3 points, gas −0.1 points.

**C01 csiro_price_517** (test C01/csiro_price_517, test file 7b4392d3bc, model bee8a3b2ac)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +15.2 points, gas −9.0 points, nuclear +5.3 points, hydrogen +4.8 points, wind +2.0 points, hydro −0.7 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How finely the model looks at time | mean_2h | +0.09 | -0.07 | +0.00 | -0.01 | +0.70 | -0.71 | +0.00 |
| The cost of transmission lines | low | +1.10 | -1.35 | +0.00 | -0.03 | +0.00 | +0.28 | +0.00 |
| The cost of transmission lines | high | -1.73 | +1.81 | +0.00 | +0.00 | -0.91 | +0.82 | +0.00 |
| How fast technology costs fall | low | +0.62 | -0.87 | +0.00 | -0.03 | +6.71 | -6.43 | +0.00 |
| How fast technology costs fall | high | -0.26 | +0.29 | +0.00 | +0.00 | -1.32 | +1.28 | +0.00 |
| Battery and pumped hydro costs | low | +0.66 | -0.81 | +0.00 | +0.01 | +3.87 | -3.74 | +0.00 |
| Battery and pumped hydro costs | high | -0.31 | +0.32 | +0.00 | +0.00 | -0.94 | +0.93 | +0.00 |
| The cost of borrowing (the discount rate) | aemo_by_technology | -17.58 | +17.64 | +0.00 | +0.03 | +1.23 | -1.31 | +0.00 |
| The cost of borrowing (the discount rate) | r3_life_plus_10 | +4.98 | -5.53 | +0.00 | -0.07 | +1.01 | -0.40 | +0.00 |
| The cost of borrowing (the discount rate) | r10_life_low | -17.58 | +17.87 | +0.00 | +0.04 | -0.98 | +0.64 | +0.00 |
| The cost of borrowing (the discount rate) | rate_8_5 | -6.45 | +6.69 | +0.00 | +0.02 | -0.52 | +0.26 | +0.00 |
| A fixed mix, or the cheapest mix | price_75 | -17.58 | +3.81 | +0.00 | -0.35 | +10.31 | +3.81 | +0.00 |
| A fixed mix, or the cheapest mix | price_250 | -17.58 | -1.52 | +0.00 | -0.71 | +15.21 | +4.60 | +0.00 |
| A fixed mix, or the cheapest mix | price_400 | -17.58 | -6.52 | +3.00 | -0.91 | +17.16 | +4.84 | +0.00 |
| A fixed mix, or the cheapest mix | price_316_r3 | -17.58 | -6.31 | +0.00 | -1.13 | +15.43 | +9.59 | +0.00 |
| A fixed mix, or the cheapest mix | price_316_r10 | -17.58 | +0.30 | +0.00 | -0.62 | +14.15 | +3.75 | +0.00 |
| A fixed mix, or the cheapest mix | price_316_gas_low | -17.58 | -1.49 | +0.00 | -0.73 | +15.16 | +4.64 | +0.00 |
| A fixed mix, or the cheapest mix | price_316_gas_high | -17.58 | -5.24 | +1.76 | -0.91 | +17.02 | +4.93 | +0.00 |
| A fixed mix, or the cheapest mix | price_35_r3 | -11.97 | -3.34 | +0.00 | -0.49 | +10.77 | +5.03 | +0.00 |
| A fixed mix, or the cheapest mix | price_35_r10 | -17.58 | +17.79 | +0.00 | +0.01 | -0.29 | +0.06 | +0.00 |
| What a nuclear plant costs to build | low_r10 | -17.58 | +18.08 | +0.00 | +0.07 | -2.20 | -5.90 | +7.52 |
| What a nuclear plant costs to build | high_r3 | +5.99 | -6.23 | +0.00 | +0.01 | -1.25 | -5.88 | +7.37 |
| If the first nuclear plants are built | csiro_gas_low | -17.58 | +18.10 | +0.00 | +0.08 | -2.05 | -6.09 | +7.53 |
| If the first nuclear plants are built | csiro_gas_high | +4.54 | -4.54 | +0.00 | +0.05 | -1.54 | -5.94 | +7.43 |
| If the first nuclear plants are built | csiro_price_150 | -17.58 | -0.12 | +0.00 | -0.29 | +10.35 | +1.37 | +6.28 |
| If the first nuclear plants are built | csiro_price_517 | -17.58 | -8.98 | +4.75 | -0.65 | +15.15 | +2.03 | +5.28 |
