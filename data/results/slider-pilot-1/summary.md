# Batch results: slider-pilot-1.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of borrowing (the discount rate) | low | NUC | -9,451 | -29.13 | down | pass | 0.0 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | high | NUC | +7,388 | +22.77 | up | pass | 4e-06 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | rate_5 | NUC | -4,904 | -15.11 | down | pass | 0.0 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | r3_gas_low | NUC | -10,111 | -31.16 | down | pass | 0.0 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | r3_gas_high | NUC | -9,042 | -27.87 | either | pass | 0.0 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | r10_gas_low | NUC | +4,152 | +12.80 | either | pass | 1.7e-05 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | r10_gas_high | NUC | +9,293 | +28.64 | up | pass | 9e-06 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | r4_gas_15_5 | NUC | -6,969 | -21.48 | either | pass | 0.0 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | r8_5_gas_11_5_life_5 | NUC | +1,493 | +4.60 | either | pass | 0.0 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | r6_life_low | NUC | -1,982 | -6.11 | either | pass | 7e-06 | the answer is the NUC's | yes |
| Gas price and supply | low | NUC | -2,370 | -7.31 | down | pass | 6e-06 | the answer is the NUC's | yes |
| Gas price and supply | high | NUC | +847 | +2.61 | up | pass | 0.0 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | low | NUC | +1,624 | +5.01 | either | pass | 0.000152 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | high | NUC | +7,645 | +23.56 | either | pass | 0.000295 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | high_lower | NUC | +6,572 | +20.26 | either | pass | 6.7e-05 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_150 | NUC | +4,170 | +12.85 | either | pass | 0.000228 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_150_r3 | NUC | -6,697 | -20.64 | either | pass | 0.00034 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_150_r10 | NUC | +12,802 | +39.46 | either | pass | 0.000245 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_150_gas_low | NUC | +2,851 | +8.79 | either | pass | 0.000162 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_150_gas_high | NUC | +5,272 | +16.25 | either | pass | 0.00016 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_80_r5 | NUC | -2,400 | -7.40 | either | pass | 0.000116 | the answer is the NUC's | yes |
| A fixed mix, or the cheapest mix | price_250_gas_11_5 | NUC | +5,262 | +16.22 | either | pass | 5.3e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_r3 | NUC | -7,672 | -23.64 | either | pass | 3e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_r10 | NUC | +13,469 | +41.51 | either | pass | 0.000152 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_no_target | NUC | +3,693 | +11.38 | either | pass | 0.000125 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_316 | NUC | +9,685 | +29.85 | either | pass | 6.6e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_r5_gas_15_5 | NUC | -2,047 | -6.31 | either | pass | 3.6e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_100 | NUC | +6,533 | +20.13 | either | pass | 0.000355 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | cost_15000 | NUC | +6,151 | +18.96 | either | pass | 3.4e-05 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C01 csiro_r10 (+41.51%), C20 price_150_r10 (+39.46%), C05 r3_gas_low (-31.16%)

## Label and change record

**C05 low** (test C05/low, test file 4b45cde042, model f3a0646c23)

- Label: Cheaper finance: every new power station, storage plant and transmission line is paid off at 3% a year instead of 7%. Expected cost: down.
- Record: annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: gas −5.5 points, coal +4.9 points, solar +1.2 points, wind −0.5 points, hydro −0.09 points.

**C05 high** (test C05/high, test file 4b45cde042, model f3a0646c23)

- Label: Dearer finance: everything new is paid off at 10% a year instead of 7%. Expected cost: up.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: gas +17.8 points, coal −17.6 points, solar −0.2 points, wind −0.04 points.

**C05 rate_5** (test C05/rate_5, test file 4b45cde042, model f3a0646c23)

- Label: Cheaper finance: everything new is paid off at 5% a year instead of 7%. Expected cost: down.
- Record: annual capital charge of 7 technologies × 0.777 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: gas −3.6 points, coal +3.2 points, solar +0.7 points, wind −0.2 points, hydro −0.05 points.

**C05 r3_gas_low** (test C05/r3_gas_low, test file 4b45cde042, model f3a0646c23)

- Label: Two changes together: everything new is paid off at 3% a year instead of 7%, and gas costs 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: down.
- Record: annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, hourly generation 262,800 down, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: wind +0.7 points, solar −0.4 points, gas −0.3 points, coal −0.04 points, hydro −0.04 points.

**C05 r3_gas_high** (test C05/r3_gas_high, test file 4b45cde042, model f3a0646c23)

- Label: Two changes together: everything new is paid off at 3% a year instead of 7%, and gas costs 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, hourly generation 262,800 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: gas −6.7 points, coal +6.0 points, solar +2.4 points, wind −1.6 points, hydro −0.09 points.

**C05 r10_gas_low** (test C05/r10_gas_low, test file 4b45cde042, model f3a0646c23)

- Label: Two changes together: everything new is paid off at 10% a year instead of 7%, and gas costs 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, hourly generation 262,800 down, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: gas +18.0 points, coal −17.6 points, wind −0.7 points, solar +0.3 points, hydro +0.05 points.

**C05 r10_gas_high** (test C05/r10_gas_high, test file 4b45cde042, model f3a0646c23)

- Label: Two changes together: everything new is paid off at 10% a year instead of 7%, and gas costs 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: up.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, hourly generation 262,800 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: coal +0.5 points, gas −0.5 points, wind −0.3 points, solar +0.3 points.

**C05 r4_gas_15_5** (test C05/r4_gas_15_5, test file 4b45cde042, model f3a0646c23)

- Label: Two changes together: everything new is paid off at 4% a year instead of 7%, and gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; annual capital charge of 7 technologies × 0.678 to 0.725 [cost scaling]; storage annual capital charge of 7 technologies × 0.568 to 0.758 [cost scaling]; transmission annual capital charge × 0.607 [cost scaling]; discount rate 7% → 4% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, hourly generation 262,800 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: gas −5.6 points, coal +5.0 points, solar +1.7 points, wind −1.0 points, hydro −0.09 points.

**C05 r8_5_gas_11_5_life_5** (test C05/r8_5_gas_11_5_life_5, test file 4b45cde042, model f3a0646c23)

- Label: Three changes together: everything new is paid off at 8.5% a year instead of 7%, gas costs 11.50 $/GJ instead of 13.39 $/GJ, and every technology's economic life is 5 years longer. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.1 to 1.15 [cost scaling]; storage annual capital charge of 7 technologies × 1.05 to 1.26 [cost scaling]; transmission annual capital charge × 1.23 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.859 [cost scaling]; discount rate 7% → 8.5% [input]; economic life changed for 13 technologies (combined-cycle gas 25 → 30 years; combined-cycle gas with CCS 25 → 30 years; large-scale nuclear 30 → 35 years; small modular nuclear 30 → 35 years; open-cycle gas 25 → 30 years; gas engines 25 → 30 years; …) [input]; storage economic life changed for 7 technologies (2-hour batteries 20 → 25 years; 4-hour batteries 20 → 25 years; 8-hour batteries 20 → 25 years; 10-hour pumped hydro 40 → 45 years; 159-hour pumped hydro 40 → 45 years; 24-hour pumped hydro 40 → 45 years; …) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, hourly generation 262,800 down, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: gas +17.8 points, coal −17.6 points, solar −0.5 points, wind +0.3 points, hydro +0.04 points.

**C05 r6_life_low** (test C05/r6_life_low, test file 4b45cde042, model f3a0646c23)

- Label: Two changes together: everything new is paid off at 6% a year instead of 7%, and every technology with an economic life over 25 years is paid off over 25 years. Expected cost: either.
- Record: annual capital charge of 7 technologies × 0.895 to 0.966 [cost scaling]; transmission annual capital charge × 0.859 [cost scaling]; storage annual capital charge of 7 technologies × 0.912 to 1.01 [cost scaling]; discount rate 7% → 6% [input]; economic life changed for 7 technologies (large-scale nuclear 30 → 25 years; small modular nuclear 30 → 25 years; large-scale solar 30 → 25 years; black coal 30 → 25 years; black coal with CCS 30 → 25 years; fixed offshore wind 30 → 25 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 25 years; 159-hour pumped hydro 40 → 25 years; 24-hour pumped hydro 40 → 25 years; 48-hour pumped hydro 40 → 25 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 30 up and 60 down, transmission capacity 32 down
- Mix: generation share: wind +1.4 points, solar −1.1 points, gas −1.0 points, coal +0.8 points.

**C13 low** (test C13/low, test file 4b45cde042, model f3a0646c23)

- Label: Cheaper gas: 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: down.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: hourly generation 262,800 down
- Mix: generation share: gas +17.8 points, coal −17.6 points, wind −0.3 points, hydro +0.04 points.

**C13 high** (test C13/high, test file 4b45cde042, model f3a0646c23)

- Label: Dearer gas: 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: up.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: hourly generation 262,800 up
- Mix: generation share: gas −3.9 points, coal +3.7 points, solar +1.3 points, wind −1.1 points.

**C20 low** (test C20/low, test file 4b45cde042, model f3a0646c23)

- Label: A carbon price instead of the target: the requirement that fossil fuels supply 30% of energy (what makes this Renewable 70%) is removed, and fossil generation pays 35 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 35 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −10.9 points, solar +5.7 points, gas +2.7 points, wind +2.6 points, hydro −0.1 points.

**C20 high** (test C20/high, test file 4b45cde042, model f3a0646c23)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +16.8 points, gas −9.0 points, hydrogen +5.5 points, wind +5.1 points, hydro −0.9 points.

**C20 high_lower** (test C20/high_lower, test file 4b45cde042, model f3a0646c23)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +15.8 points, wind +5.3 points, gas −2.8 points, hydro −0.8 points.

**C20 price_150** (test C20/price_150, test file 4b45cde042, model f3a0646c23)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +12.9 points, wind +4.5 points, gas +0.7 points, hydro −0.6 points.

**C20 price_150_r3** (test C20/price_150_r3, test file 4b45cde042, model f3a0646c23)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e; everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.587 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: coal −17.6 points, solar +14.7 points, wind +8.0 points, gas −4.3 points, hydro −0.8 points.

**C20 price_150_r10** (test C20/price_150_r10, test file 4b45cde042, model f3a0646c23)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: coal −17.6 points, solar +9.7 points, gas +5.0 points, wind +3.2 points, hydro −0.3 points.

**C20 price_150_gas_low** (test C20/price_150_gas_low, test file 4b45cde042, model f3a0646c23)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e; gas costs 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 459,900 up and 65,700 down
- Mix: generation share: coal −17.6 points, solar +10.6 points, wind +3.8 points, gas +3.5 points, hydro −0.4 points.

**C20 price_150_gas_high** (test C20/price_150_gas_high, test file 4b45cde042, model f3a0646c23)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e; gas costs 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +14.7 points, wind +4.4 points, gas −0.8 points, hydro −0.7 points.

**C20 price_80_r5** (test C20/price_80_r5, test file 4b45cde042, model f3a0646c23)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 80 $ a tonne of CO2e; everything new is paid off at 5% a year instead of 7%. Expected cost: either.
- Record: carbon price of 80 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.777 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; fossil share target removed [changing a limit]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: coal −17.6 points, solar +12.5 points, wind +5.4 points, hydro −0.6 points, gas +0.2 points.

**C20 price_250_gas_11_5** (test C20/price_250_gas_11_5, test file 4b45cde042, model f3a0646c23)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 250 $ a tonne of CO2e; gas costs 11.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: carbon price of 250 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.859 [cost scaling]; fossil share target removed [changing a limit]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 459,900 up and 65,700 down
- Mix: generation share: coal −17.6 points, solar +14.6 points, wind +4.4 points, gas −0.8 points, hydro −0.6 points.

**C01 csiro_r3** (test C01/csiro_r3, test file 4b45cde042, model f3a0646c23)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 0.509 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 3,447 $m a year
- Mix: generation share: nuclear +7.4 points, gas −6.2 points, coal +6.0 points, wind −5.9 points, solar −1.2 points.

**C01 csiro_r10** (test C01/csiro_r10, test file 4b45cde042, model f3a0646c23)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 1.32 to 1.54 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 9,222 $m a year
- Mix: generation share: gas +18.1 points, coal −17.6 points, nuclear +7.5 points, wind −5.9 points, solar −2.2 points, hydro +0.09 points.

**C01 csiro_no_target** (test C01/csiro_no_target, test file 4b45cde042, model f3a0646c23)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and the 30% fossil share requirement is removed, with no carbon price. Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.4 points, wind −4.0 points, solar −1.8 points, gas −1.4 points, coal −0.3 points, hydro +0.05 points.

**C01 csiro_price_316** (test C01/csiro_price_316, test file 4b45cde042, model f3a0646c23)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +14.0 points, nuclear +5.6 points, gas −3.5 points, wind +2.1 points, hydro −0.6 points.

**C01 csiro_r5_gas_15_5** (test C01/csiro_r5_gas_15_5, test file 4b45cde042, model f3a0646c23)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); everything new is paid off at 5% a year instead of 7%, and gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; annual capital charge of 9 technologies × 0.724 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, hourly generation 262,800 up, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,663 $m a year
- Mix: generation share: nuclear +7.4 points, wind −6.0 points, gas −5.4 points, coal +5.3 points, solar −1.3 points.

**C01 csiro_price_100** (test C01/csiro_price_100, test file 4b45cde042, model f3a0646c23)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +8.8 points, nuclear +6.5 points, gas +1.5 points, wind +1.0 points, hydro −0.2 points.

**C02 cost_15000** (test C02/cost_15000, test file 4b45cde042, model f3a0646c23)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 15,000 $/kW and its first-of-a-kind cost scaled to match. Expected cost: either.
- Record: capital cost of large-scale nuclear × 1.56 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 1.56 of the data's [forcing a build]
- Built model: costs changed: generating capacity 15 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 8,656 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.05 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of borrowing (the discount rate) | low | +4.87 | -5.48 | +0.00 | -0.09 | +1.18 | -0.47 | +0.00 |
| The cost of borrowing (the discount rate) | high | -17.58 | +17.82 | +0.00 | +0.03 | -0.24 | -0.04 | +0.00 |
| The cost of borrowing (the discount rate) | rate_5 | +3.17 | -3.56 | +0.00 | -0.05 | +0.69 | -0.25 | +0.00 |
| The cost of borrowing (the discount rate) | r3_gas_low | -0.04 | -0.27 | +0.00 | -0.04 | -0.36 | +0.71 | +0.00 |
| The cost of borrowing (the discount rate) | r3_gas_high | +6.04 | -6.65 | +0.00 | -0.09 | +2.35 | -1.64 | +0.00 |
| The cost of borrowing (the discount rate) | r10_gas_low | -17.58 | +17.96 | +0.00 | +0.05 | +0.26 | -0.69 | +0.00 |
| The cost of borrowing (the discount rate) | r10_gas_high | +0.49 | -0.47 | +0.00 | -0.01 | +0.33 | -0.34 | +0.00 |
| The cost of borrowing (the discount rate) | r4_gas_15_5 | +4.97 | -5.56 | +0.00 | -0.09 | +1.68 | -1.00 | +0.00 |
| The cost of borrowing (the discount rate) | r8_5_gas_11_5_life_5 | -17.58 | +17.81 | +0.00 | +0.04 | -0.54 | +0.26 | +0.00 |
| The cost of borrowing (the discount rate) | r6_life_low | +0.83 | -1.03 | +0.00 | -0.01 | -1.15 | +1.36 | +0.00 |
| Gas price and supply | low | -17.58 | +17.84 | +0.00 | +0.04 | +0.01 | -0.30 | +0.00 |
| Gas price and supply | high | +3.66 | -3.85 | +0.00 | -0.02 | +1.28 | -1.08 | +0.00 |
| A fixed mix, or the cheapest mix | low | -10.89 | +2.71 | +0.00 | -0.14 | +5.74 | +2.58 | +0.00 |
| A fixed mix, or the cheapest mix | high | -17.58 | -8.96 | +5.54 | -0.90 | +16.83 | +5.06 | +0.00 |
| A fixed mix, or the cheapest mix | high_lower | -17.58 | -2.76 | +0.00 | -0.77 | +15.84 | +5.28 | +0.00 |
| A fixed mix, or the cheapest mix | price_150 | -17.58 | +0.73 | +0.00 | -0.58 | +12.92 | +4.50 | +0.00 |
| A fixed mix, or the cheapest mix | price_150_r3 | -17.58 | -4.35 | +0.00 | -0.78 | +14.70 | +8.01 | +0.00 |
| A fixed mix, or the cheapest mix | price_150_r10 | -17.58 | +4.96 | +0.00 | -0.28 | +9.70 | +3.20 | +0.00 |
| A fixed mix, or the cheapest mix | price_150_gas_low | -17.58 | +3.50 | +0.00 | -0.37 | +10.62 | +3.82 | +0.00 |
| A fixed mix, or the cheapest mix | price_150_gas_high | -17.58 | -0.83 | +0.00 | -0.65 | +14.69 | +4.37 | +0.00 |
| A fixed mix, or the cheapest mix | price_80_r5 | -17.58 | +0.24 | +0.00 | -0.61 | +12.52 | +5.42 | +0.00 |
| A fixed mix, or the cheapest mix | price_250_gas_11_5 | -17.58 | -0.79 | +0.00 | -0.64 | +14.63 | +4.37 | +0.00 |
| If the first nuclear plants are built | csiro_r3 | +5.99 | -6.23 | +0.00 | +0.01 | -1.25 | -5.89 | +7.37 |
| If the first nuclear plants are built | csiro_r10 | -17.58 | +18.07 | +0.00 | +0.09 | -2.20 | -5.91 | +7.52 |
| If the first nuclear plants are built | csiro_no_target | -0.28 | -1.37 | +0.00 | +0.05 | -1.81 | -4.02 | +7.42 |
| If the first nuclear plants are built | csiro_price_316 | -17.58 | -3.51 | +0.00 | -0.58 | +14.02 | +2.07 | +5.58 |
| If the first nuclear plants are built | csiro_r5_gas_15_5 | +5.30 | -5.41 | +0.00 | +0.02 | -1.31 | -6.01 | +7.41 |
| If the first nuclear plants are built | csiro_price_100 | -17.58 | +1.47 | +0.00 | -0.21 | +8.81 | +1.02 | +6.48 |
| What a nuclear plant costs to build | cost_15000 | +1.60 | -1.46 | +0.00 | +0.05 | -2.59 | -5.06 | +7.46 |
