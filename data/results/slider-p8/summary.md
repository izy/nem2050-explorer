# Batch results: slider-p8.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How long power plants are paid off over | low_price_100 | NUC | +3,476 | +10.71 | either | pass | 0.00015 | the answer is the NUC's | yes |
| How long power plants are paid off over | plus_10_price_100 | NUC | +965 | +2.97 | either | pass | 0.000161 | the answer is the NUC's | yes |
| How long power plants are paid off over | plus_10_r5 | NUC | -7,271 | -22.41 | down | pass | 0.0 | the answer is the NUC's | yes |
| How long power plants are paid off over | plus_5_price_50 | NUC | +773 | +2.38 | either | pass | 6.6e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_cap25 | NUC | +4,506 | +13.89 | either | pass | 5.1e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_plus_10_price_150 | NUC | +4,896 | +15.09 | either | pass | 0.000106 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_plus_5 | NUC | +2,349 | +7.24 | either | pass | 3.3e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_cap25_price_100 | NUC | +7,122 | +21.95 | either | pass | 0.000192 | the answer is the NUC's | yes |
| If the first nuclear plants are built | low_price_100 | NUC | +3,832 | +11.81 | either | pass | 0.000355 | the answer is the NUC's | yes |
| If the first nuclear plants are built | high_price_150 | NUC | +8,316 | +25.63 | either | pass | 0.000131 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_gas_15_5_r10 | NUC | +14,619 | +45.05 | either | pass | 0.000113 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_price_100_gas_13 | NUC | +6,412 | +19.76 | either | pass | 0.000119 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C01 csiro_gas_15_5_r10 (+45.05%), C01 high_price_150 (+25.63%), C04 plus_10_r5 (-22.41%)

## Label and change record

**C04 low_price_100** (test C04/low_price_100, test file 579e406d50, model ff690f8972)

- Label: Nothing is paid off over more than 25 years; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: annual capital charge of black coal and large-scale solar × 1.06 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 1.14 [cost scaling]; carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]; economic life changed for 7 technologies (large-scale nuclear 30 → 25 years; small modular nuclear 30 → 25 years; large-scale solar 30 → 25 years; black coal 30 → 25 years; black coal with CCS 30 → 25 years; fixed offshore wind 30 → 25 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 25 years; 159-hour pumped hydro 40 → 25 years; 24-hour pumped hydro 40 → 25 years; 48-hour pumped hydro 40 → 25 years) [input]; annual capital charge of black coal with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 105 up, hourly generation 525,600 up, storage capacity 45 up
- Mix: generation share: coal −17.6 points, solar +9.1 points, wind +5.8 points, gas +3.1 points, hydro −0.4 points.

**C04 plus_10_price_100** (test C04/plus_10_price_100, test file 579e406d50, model ff690f8972)

- Label: Every plant is paid off over 10 years longer than CSIRO's lives; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.9 to 0.931 [cost scaling]; storage annual capital charge of 7 technologies × 0.854 to 0.966 [cost scaling]; fossil share target removed [changing a limit]; economic life changed for 13 technologies (combined-cycle gas 25 → 35 years; combined-cycle gas with CCS 25 → 35 years; large-scale nuclear 30 → 40 years; small modular nuclear 30 → 40 years; open-cycle gas 25 → 35 years; gas engines 25 → 35 years; …) [input]; storage economic life changed for 7 technologies (2-hour batteries 20 → 30 years; 4-hour batteries 20 → 30 years; 8-hour batteries 20 → 30 years; 10-hour pumped hydro 40 → 50 years; 159-hour pumped hydro 40 → 50 years; 24-hour pumped hydro 40 → 50 years; …) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down
- Mix: generation share: coal −17.6 points, solar +11.6 points, wind +4.4 points, gas +2.1 points, hydro −0.5 points.

**C04 plus_10_r5** (test C04/plus_10_r5, test file 579e406d50, model ff690f8972)

- Label: Every plant is paid off over 10 years longer than CSIRO's lives; everything new is paid off at 5% a year instead of 7%. Expected cost: down.
- Record: annual capital charge of 7 technologies × 0.685 to 0.716 [cost scaling]; storage annual capital charge of 7 technologies × 0.652 to 0.684 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; discount rate 7% → 5% [input]; economic life changed for 13 technologies (combined-cycle gas 25 → 35 years; combined-cycle gas with CCS 25 → 35 years; large-scale nuclear 30 → 40 years; small modular nuclear 30 → 40 years; open-cycle gas 25 → 35 years; gas engines 25 → 35 years; …) [input]; storage economic life changed for 7 technologies (2-hour batteries 20 → 30 years; 4-hour batteries 20 → 30 years; 8-hour batteries 20 → 30 years; 10-hour pumped hydro 40 → 50 years; 159-hour pumped hydro 40 → 50 years; 24-hour pumped hydro 40 → 50 years; …) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: gas −3.5 points, coal +3.1 points, solar +0.5 points, wind −0.08 points.

**C04 plus_5_price_50** (test C04/plus_5_price_50, test file 579e406d50, model ff690f8972)

- Label: Every plant is paid off over 5 years longer than CSIRO's lives; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 50 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 50 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 7 technologies × 0.939 to 0.958 [cost scaling]; storage annual capital charge of 7 technologies × 0.909 to 0.98 [cost scaling]; fossil share target removed [changing a limit]; economic life changed for 13 technologies (combined-cycle gas 25 → 30 years; combined-cycle gas with CCS 25 → 30 years; large-scale nuclear 30 → 35 years; small modular nuclear 30 → 35 years; open-cycle gas 25 → 30 years; gas engines 25 → 30 years; …) [input]; storage economic life changed for 7 technologies (2-hour batteries 20 → 25 years; 4-hour batteries 20 → 25 years; 8-hour batteries 20 → 25 years; 10-hour pumped hydro 40 → 45 years; 159-hour pumped hydro 40 → 45 years; 24-hour pumped hydro 40 → 45 years; …) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down
- Mix: generation share: coal −14.9 points, solar +8.5 points, wind +3.5 points, gas +3.2 points, hydro −0.2 points.

**C01 csiro_cap25** (test C01/csiro_cap25, test file 579e406d50, model ff690f8972)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); nothing is paid off over more than 25 years. Expected cost: either.
- Record: annual capital charge of black coal, large-scale nuclear, large-scale solar and small modular nuclear × 1.06 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 1.14 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; economic life changed for 7 technologies (large-scale nuclear 30 → 25 years; small modular nuclear 30 → 25 years; large-scale solar 30 → 25 years; black coal 30 → 25 years; black coal with CCS 30 → 25 years; fixed offshore wind 30 → 25 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 25 years; 159-hour pumped hydro 40 → 25 years; 24-hour pumped hydro 40 → 25 years; 48-hour pumped hydro 40 → 25 years) [input]; annual capital charge of black coal with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 105 up, storage capacity 45 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,575 $m a year
- Mix: generation share: nuclear +7.5 points, wind −4.2 points, solar −3.6 points, coal +0.6 points, gas −0.4 points, hydro +0.08 points.

**C01 csiro_plus_10_price_150** (test C01/csiro_plus_10_price_150, test file 579e406d50, model ff690f8972)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); every plant is paid off over 10 years longer than CSIRO's lives; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 9 technologies × 0.9 to 0.931 [cost scaling]; storage annual capital charge of 7 technologies × 0.854 to 0.966 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; economic life changed for 13 technologies (combined-cycle gas 25 → 35 years; combined-cycle gas with CCS 25 → 35 years; large-scale nuclear 30 → 40 years; small modular nuclear 30 → 40 years; open-cycle gas 25 → 35 years; gas engines 25 → 35 years; …) [input]; storage economic life changed for 7 technologies (2-hour batteries 20 → 30 years; 4-hour batteries 20 → 30 years; 8-hour batteries 20 → 30 years; 10-hour pumped hydro 40 → 50 years; 159-hour pumped hydro 40 → 50 years; 24-hour pumped hydro 40 → 50 years; …) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 5,813 $m a year
- Mix: generation share: coal −17.6 points, solar +10.6 points, nuclear +6.2 points, wind +1.6 points, gas −0.5 points, hydro −0.3 points.

**C01 csiro_plus_5** (test C01/csiro_plus_5, test file 579e406d50, model ff690f8972)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); every plant is paid off over 5 years longer than CSIRO's lives. Expected cost: either.
- Record: annual capital charge of 9 technologies × 0.939 to 0.958 [cost scaling]; storage annual capital charge of 7 technologies × 0.909 to 0.98 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; economic life changed for 13 technologies (combined-cycle gas 25 → 30 years; combined-cycle gas with CCS 25 → 30 years; large-scale nuclear 30 → 35 years; small modular nuclear 30 → 35 years; open-cycle gas 25 → 30 years; gas engines 25 → 30 years; …) [input]; storage economic life changed for 7 technologies (2-hour batteries 20 → 25 years; 4-hour batteries 20 → 25 years; 8-hour batteries 20 → 25 years; 10-hour pumped hydro 40 → 45 years; 159-hour pumped hydro 40 → 45 years; 24-hour pumped hydro 40 → 45 years; …) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 5,970 $m a year
- Mix: generation share: nuclear +7.5 points, wind −4.7 points, solar −2.9 points, coal +2.1 points, gas −2.0 points, hydro +0.06 points.

**C01 csiro_cap25_price_100** (test C01/csiro_cap25_price_100, test file 579e406d50, model ff690f8972)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); nothing is paid off over more than 25 years; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: annual capital charge of black coal, large-scale nuclear, large-scale solar and small modular nuclear × 1.06 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 1.14 [cost scaling]; carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; economic life changed for 7 technologies (large-scale nuclear 30 → 25 years; small modular nuclear 30 → 25 years; large-scale solar 30 → 25 years; black coal 30 → 25 years; black coal with CCS 30 → 25 years; fixed offshore wind 30 → 25 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 25 years; 159-hour pumped hydro 40 → 25 years; 24-hour pumped hydro 40 → 25 years; 48-hour pumped hydro 40 → 25 years) [input]; annual capital charge of black coal with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 105 up, hourly generation 525,600 up, storage capacity 45 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,575 $m a year
- Mix: generation share: coal −17.6 points, solar +6.7 points, nuclear +6.5 points, wind +2.8 points, gas +1.8 points, hydro −0.2 points.

**C01 low_price_100** (test C01/low_price_100, test file 579e406d50, model ff690f8972)

- Label: Nuclear allowed, and the first three nuclear projects built with no extra cost for being first; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.455 to 0.625 of the data's [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 3,506 $m a year
- Mix: generation share: coal −17.6 points, solar +8.8 points, nuclear +6.5 points, gas +1.5 points, wind +1.0 points, hydro −0.2 points.

**C01 high_price_150** (test C01/high_price_150, test file 579e406d50, model ff690f8972)

- Label: Nuclear allowed, and the first three nuclear projects built at a higher first-of-a-kind cost than CSIRO's; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 1.12 to 1.18 of the data's [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 7,107 $m a year
- Mix: generation share: coal −17.6 points, solar +10.3 points, nuclear +6.3 points, wind +1.4 points, hydro −0.3 points, gas −0.1 points.

**C01 csiro_gas_15_5_r10** (test C01/csiro_gas_15_5_r10, test file 579e406d50, model ff690f8972)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); gas costs 15.50 $/GJ instead of 13.39 $/GJ; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 1.32 to 1.54 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, hourly generation 262,800 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 9,222 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.6 points, gas +3.2 points, coal −2.9 points, solar −2.3 points, hydro +0.08 points.

**C01 csiro_price_100_gas_13** (test C01/csiro_price_100_gas_13, test file 579e406d50, model ff690f8972)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e; gas costs 13.00 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.971 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +8.6 points, nuclear +6.5 points, gas +1.7 points, wind +1.0 points, hydro −0.2 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How long power plants are paid off over | low_price_100 | -17.58 | +3.08 | +0.00 | -0.40 | +9.05 | +5.85 | +0.00 |
| How long power plants are paid off over | plus_10_price_100 | -17.58 | +2.08 | +0.00 | -0.48 | +11.56 | +4.41 | +0.00 |
| How long power plants are paid off over | plus_10_r5 | +3.13 | -3.48 | +0.00 | -0.03 | +0.45 | -0.08 | +0.00 |
| How long power plants are paid off over | plus_5_price_50 | -14.90 | +3.16 | +0.00 | -0.25 | +8.49 | +3.50 | +0.00 |
| If the first nuclear plants are built | csiro_cap25 | +0.63 | -0.43 | +0.00 | +0.08 | -3.60 | -4.15 | +7.47 |
| If the first nuclear plants are built | csiro_plus_10_price_150 | -17.58 | -0.52 | +0.00 | -0.32 | +10.63 | +1.58 | +6.20 |
| If the first nuclear plants are built | csiro_plus_5 | +2.11 | -1.99 | +0.00 | +0.06 | -2.89 | -4.74 | +7.45 |
| If the first nuclear plants are built | csiro_cap25_price_100 | -17.58 | +1.80 | +0.00 | -0.19 | +6.68 | +2.75 | +6.53 |
| If the first nuclear plants are built | low_price_100 | -17.58 | +1.47 | +0.00 | -0.21 | +8.81 | +1.02 | +6.48 |
| If the first nuclear plants are built | high_price_150 | -17.58 | -0.12 | +0.00 | -0.29 | +10.35 | +1.37 | +6.28 |
| If the first nuclear plants are built | csiro_gas_15_5_r10 | -2.85 | +3.17 | +0.00 | +0.08 | -2.31 | -5.60 | +7.51 |
| If the first nuclear plants are built | csiro_price_100_gas_13 | -17.58 | +1.66 | +0.00 | -0.19 | +8.64 | +0.96 | +6.52 |
