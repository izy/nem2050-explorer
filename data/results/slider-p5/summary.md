# Batch results: slider-p5.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How long power plants are paid off over | by_record_r3 | NUC | -10,359 | -31.93 | down | pass | 0.0 | the answer is the NUC's | yes |
| How long power plants are paid off over | by_record_r10 | NUC | +6,981 | +21.51 | either | pass | 0.0 | the answer is the NUC's | yes |
| How long power plants are paid off over | by_record_r5_gas_15_5 | NUC | -5,409 | -16.67 | either | pass | 0.0 | the answer is the NUC's | yes |
| How long power plants are paid off over | by_record_price_100 | NUC | +2,708 | +8.35 | either | pass | 7.6e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_by_record | NUC | +2,413 | +7.44 | either | pass | 7.3e-05 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | cost_25000 | NUC | +10,692 | +32.95 | either | pass | 4.2e-05 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | cost_25000_price_150 | NUC | +14,406 | +44.40 | either | pass | 0.000274 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | cost_24500_r10 | NUC | +23,905 | +73.67 | either | pass | 4.7e-05 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | cost_24800_price_100 | NUC | +13,432 | +41.40 | either | pass | 0.000157 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C02 cost_24500_r10 (+73.67%), C02 cost_25000_price_150 (+44.40%), C02 cost_24800_price_100 (+41.40%)

## Label and change record

**C04 by_record_r3** (test C04/by_record_r3, test file 0e31d59a07, model 1a6355498f)

- Label: Coal, gas and gas or hydrogen engines paid off over 40 years, nuclear and pumped hydro over 60, as such plants have actually run; wind, solar and batteries keep CSIRO's lives; everything new is paid off at 3% a year instead of 7%. Expected cost: down.
- Record: annual capital charge of 7 technologies × 0.467 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.383 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; discount rate 7% → 3% [input]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: gas −5.4 points, coal +5.0 points, wind +0.4 points, solar +0.1 points, hydro −0.09 points.

**C04 by_record_r10** (test C04/by_record_r10, test file 0e31d59a07, model 1a6355498f)

- Label: Coal, gas and gas or hydrogen engines paid off over 40 years, nuclear and pumped hydro over 60, as such plants have actually run; wind, solar and batteries keep CSIRO's lives; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.23 to 1.34 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.58 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; discount rate 7% → 10% [input]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up
- Mix: generation share: gas +17.8 points, coal −17.6 points, solar −0.4 points, wind +0.2 points.

**C04 by_record_r5_gas_15_5** (test C04/by_record_r5_gas_15_5, test file 0e31d59a07, model 1a6355498f)

- Label: Coal, gas and gas or hydrogen engines paid off over 40 years, nuclear and pumped hydro over 60, as such plants have actually run; wind, solar and batteries keep CSIRO's lives; everything new is paid off at 5% a year instead of 7%, and gas costs 15.50 $/GJ instead of 13.39 $/GJ. Expected cost: either.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [cost scaling]; annual capital charge of 7 technologies × 0.654 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.629 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; discount rate 7% → 5% [input]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, hourly generation 262,800 up, storage capacity 90 down, transmission capacity 32 down
- Mix: generation share: gas −4.5 points, coal +4.3 points, solar +0.5 points, wind −0.1 points, hydro −0.06 points.

**C04 by_record_price_100** (test C04/by_record_price_100, test file 0e31d59a07, model 1a6355498f)

- Label: Coal, gas and gas or hydrogen engines paid off over 40 years, nuclear and pumped hydro over 60, as such plants have actually run; wind, solar and batteries keep CSIRO's lives; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; annual capital charge of 5 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; fossil share target removed [changing a limit]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 135 down, hourly generation 525,600 up, storage capacity 45 down
- Mix: generation share: coal −17.6 points, solar +10.2 points, wind +4.3 points, gas +3.5 points, hydro −0.4 points.

**C01 csiro_by_record** (test C01/csiro_by_record, test file 0e31d59a07, model 1a6355498f)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); coal, gas and gas or hydrogen engines paid off over 40 years, nuclear and pumped hydro over 60, as such plants have actually run; wind, solar and batteries keep CSIRO's lives. Expected cost: either.
- Record: annual capital charge of 7 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS and combined-cycle gas with CCS changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 135 down, storage capacity 45 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 5,546 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.0 points, solar −2.8 points, coal +2.3 points, gas −2.0 points, hydro +0.05 points.

**C02 cost_25000** (test C02/cost_25000, test file 0e31d59a07, model 1a6355498f)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 25,000 $/kW before financing and its first-of-a-kind cost scaled to match (Vogtle in the US, overnight, in 2026 money). Expected cost: either.
- Record: capital cost of large-scale nuclear × 2.6 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 2.6 of the data's [forcing a build]
- Built model: costs changed: generating capacity 15 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 13,197 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.05 points.

**C02 cost_25000_price_150** (test C02/cost_25000_price_150, test file 0e31d59a07, model 1a6355498f)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 25,000 $/kW before financing and its first-of-a-kind cost scaled to match; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: capital cost of large-scale nuclear × 2.6 [cost scaling]; carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 2.6 of the data's [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 15 up, hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 13,197 $m a year
- Mix: generation share: coal −17.6 points, solar +10.3 points, nuclear +6.3 points, wind +1.4 points, hydro −0.3 points, gas −0.1 points.

**C02 cost_24500_r10** (test C02/cost_24500_r10, test file 0e31d59a07, model 1a6355498f)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 24,500 $/kW before financing and its first-of-a-kind cost scaled to match; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: capital cost of large-scale nuclear × 2.55 [cost scaling]; annual capital charge of 9 technologies × 1.32 to 1.54 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 2.55 of the data's [forcing a build]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 19,658 $m a year
- Mix: generation share: gas +18.1 points, coal −17.6 points, nuclear +7.5 points, wind −5.9 points, solar −2.2 points, hydro +0.09 points.

**C02 cost_24800_price_100** (test C02/cost_24800_price_100, test file 0e31d59a07, model 1a6355498f)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 24,800 $/kW before financing and its first-of-a-kind cost scaled to match; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: capital cost of large-scale nuclear × 2.58 [cost scaling]; carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 2.58 of the data's [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 15 up, hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 13,106 $m a year
- Mix: generation share: coal −17.6 points, solar +8.8 points, nuclear +6.5 points, gas +1.5 points, wind +1.0 points, hydro −0.2 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How long power plants are paid off over | by_record_r3 | +5.04 | -5.43 | +0.00 | -0.09 | +0.10 | +0.38 | +0.00 |
| How long power plants are paid off over | by_record_r10 | -17.58 | +17.82 | +0.00 | +0.03 | -0.44 | +0.17 | +0.00 |
| How long power plants are paid off over | by_record_r5_gas_15_5 | +4.26 | -4.54 | +0.00 | -0.06 | +0.49 | -0.15 | +0.00 |
| How long power plants are paid off over | by_record_price_100 | -17.58 | +3.46 | +0.00 | -0.38 | +10.18 | +4.32 | +0.00 |
| If the first nuclear plants are built | csiro_by_record | +2.30 | -1.99 | +0.00 | +0.05 | -2.81 | -5.00 | +7.45 |
| What a nuclear plant costs to build | cost_25000 | +1.60 | -1.46 | +0.00 | +0.05 | -2.59 | -5.06 | +7.46 |
| What a nuclear plant costs to build | cost_25000_price_150 | -17.58 | -0.12 | +0.00 | -0.30 | +10.35 | +1.37 | +6.28 |
| What a nuclear plant costs to build | cost_24500_r10 | -17.58 | +18.08 | +0.00 | +0.09 | -2.20 | -5.90 | +7.52 |
| What a nuclear plant costs to build | cost_24800_price_100 | -17.58 | +1.47 | +0.00 | -0.20 | +8.81 | +1.02 | +6.48 |
