# Batch results: slider-p6.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of transmission lines | real_world_2015 | NUC | -847 | -2.61 | either | held | 0.0 | the answer is the NUC's | held |
| The cost of transmission lines | real_world_2019 | NUC | -1,838 | -5.67 | either | held | 0.0 | the answer is the NUC's | held |
| The cost of transmission lines | real_world_2011 | NUC | +237 | +0.73 | either | pass | 0.0 | the answer is the NUC's | yes |
| The cost of transmission lines | rez_record_2026 | NUC | +1,798 | +5.54 | up | pass | 0.0 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | cost_31000 | NUC | +13,416 | +41.35 | either | pass | 5.5e-05 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | cost_31000_price_150 | NUC | +17,130 | +52.79 | either | pass | 0.000243 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | cost_28000_r10 | NUC | +26,358 | +81.23 | either | pass | 1.3e-05 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | cost_30000_price_100 | NUC | +15,793 | +48.67 | either | pass | 0.000136 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | cost_9060 | NUC | +3,454 | +10.64 | either | pass | 5.1e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_tx_0_75 | NUC | +3,279 | +10.10 | either | pass | 4.9e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_renewables_high | NUC | +4,736 | +14.60 | either | pass | 0.000104 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_tx_2_price_150 | NUC | +9,876 | +30.44 | either | pass | 0.000127 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_renewables_low_price_150 | NUC | +5,793 | +17.85 | either | pass | 0.000251 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_tx_1_5 | NUC | +4,473 | +13.78 | either | pass | 5.2e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_renewables_p0_5 | NUC | +4,221 | +13.01 | either | pass | 5.2e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_tx_1_5_price_100 | NUC | +7,736 | +23.84 | either | pass | 0.000289 | the answer is the NUC's | yes |
| If the first nuclear plants are built | csiro_renewables_m0_5_price_100 | NUC | +5,798 | +17.87 | either | pass | 0.00033 | the answer is the NUC's | yes |

## For review

- Held: C11 real_world_2015: the record does what the label doesn't say: swapping data
- Held: C11 real_world_2019: the record does what the label doesn't say: swapping data
- Biggest movers: C02 cost_28000_r10 (+81.23%), C02 cost_31000_price_150 (+52.79%), C02 cost_30000_price_100 (+48.67%)

## Label and change record

**C11 real_world_2015** (test C11/real_world_2015, test file 3707b2546e, model 23df7c6cf4)

- Label: Every measured assumption that differs from what has actually happened, set to what has happened, all at once, no nuclear: renewable zone lines 2.126 times and new interconnectors 1.1867 times CSIRO's costs (the record in 2026 money against CSIRO's model), transmission financed at 4% a year as a regulated network is, coal and gas paid off over 40 years and pumped hydro over 60 as such plants have actually run, new wind held to 1.3 GW a year (31.2 GW by 2050), gas power held to its 2022 level, and pumped hydro at its record costs (24 hours 2.105 times, Borumba; 10 hours 1.184 times, Kidston). Weather: a middle weather year, 2015 (the main figure). Everything else stays at CSIRO's settings. Expected cost: either.
- Record: storage capital cost of 10-hour pumped hydro and 24-hour pumped hydro × 1.18 to 2.1 [cost scaling]; renewable zone transmission cost in 13 places × 1.29 [cost scaling]; annual capital charge of 5 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; interconnector cost in 32 places × 0.72 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; gas-fired generation capped at 13.2 TWh a year [changing a limit]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,630 and 3,351,210; rows added: ConMaxGasGeneration 1, ConMaxNewBuild 1; costs changed: generating capacity 52 up and 135 down, storage capacity 30 up and 15 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 3 up and 2 down; 111,996 coefficients changed, in wind and solar output rows (109,189 rows)
- Mix: generation share: solar +13.9 points, wind −11.3 points, gas −5.2 points, coal +4.4 points, hydro −1.8 points.

**C11 real_world_2019** (test C11/real_world_2019, test file 3707b2546e, model 23df7c6cf4)

- Label: Every measured assumption that differs from what has actually happened, set to what has happened, all at once, no nuclear: renewable zone lines 2.126 times and new interconnectors 1.1867 times CSIRO's costs (the record in 2026 money against CSIRO's model), transmission financed at 4% a year as a regulated network is, coal and gas paid off over 40 years and pumped hydro over 60 as such plants have actually run, new wind held to 1.3 GW a year (31.2 GW by 2050), gas power held to its 2022 level, and pumped hydro at its record costs (24 hours 2.105 times, Borumba; 10 hours 1.184 times, Kidston). Weather: the cheapest weather year on record, 2019 (the range's low end). Everything else stays at CSIRO's settings. Expected cost: either.
- Record: storage capital cost of 10-hour pumped hydro and 24-hour pumped hydro × 1.18 to 2.1 [cost scaling]; renewable zone transmission cost in 13 places × 1.29 [cost scaling]; annual capital charge of 5 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; interconnector cost in 32 places × 0.72 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; gas-fired generation capped at 13.2 TWh a year [changing a limit]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,630 and 3,351,210; rows added: ConMaxGasGeneration 1, ConMaxNewBuild 1; costs changed: generating capacity 52 up and 135 down, storage capacity 30 up and 15 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down; 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
- Mix: generation share: solar +11.0 points, wind −9.0 points, gas −5.1 points, coal +4.4 points, hydro −1.3 points.

**C11 real_world_2011** (test C11/real_world_2011, test file 3707b2546e, model 23df7c6cf4)

- Label: Every measured assumption that differs from what has actually happened, set to what has happened, all at once, no nuclear: renewable zone lines 2.126 times and new interconnectors 1.1867 times CSIRO's costs (the record in 2026 money against CSIRO's model), transmission financed at 4% a year as a regulated network is, coal and gas paid off over 40 years and pumped hydro over 60 as such plants have actually run, new wind held to 1.3 GW a year (31.2 GW by 2050), gas power held to its 2022 level, and pumped hydro at its record costs (24 hours 2.105 times, Borumba; 10 hours 1.184 times, Kidston). Weather: CSIRO's weather year, 2011, the dearest on record (the range's high end). Everything else stays at CSIRO's settings. Expected cost: either.
- Record: storage capital cost of 10-hour pumped hydro and 24-hour pumped hydro × 1.18 to 2.1 [cost scaling]; renewable zone transmission cost in 13 places × 1.29 [cost scaling]; annual capital charge of 5 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; interconnector cost in 32 places × 0.72 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; gas-fired generation capped at 13.2 TWh a year [changing a limit]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,630 and 3,351,210; rows added: ConMaxGasGeneration 1, ConMaxNewBuild 1; costs changed: generating capacity 52 up and 135 down, storage capacity 30 up and 15 down, transmission capacity 32 down
- Mix: generation share: solar +12.8 points, wind −11.8 points, gas −5.2 points, coal +4.4 points, hydro −0.2 points.

**C11 rez_record_2026** (test C11/rez_record_2026, test file 3707b2546e, model 23df7c6cf4)

- Label: Dearer transmission at the record in 2026 money: renewable zone lines cost 2.126 times CSIRO's figure, as the first contracted zone did like for like, and new interconnectors 1.1867 times, as VNI West's latest estimate does; CSIRO's model uses AEMO's 2024-25 costs unchanged. Expected cost: up.
- Record: renewable zone transmission cost in 13 places × 2.13 [cost scaling]; interconnector cost in 32 places × 1.19 [cost scaling]
- Built model: costs changed: generating capacity 52 up, transmission capacity 32 up
- Mix: generation share: solar −1.6 points, wind +1.4 points, gas +1.0 points, coal −0.9 points.

**C02 cost_31000** (test C02/cost_31000, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 31,000 $/kW before financing and its first-of-a-kind cost scaled to match (Hinkley Point C, UK, the owner's estimate during construction, in 2026 money). Expected cost: either.
- Record: capital cost of large-scale nuclear × 3.23 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 3.23 of the data's [forcing a build]
- Built model: costs changed: generating capacity 15 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 15,921 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.06 points.

**C02 cost_31000_price_150** (test C02/cost_31000_price_150, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 31,000 $/kW before financing and its first-of-a-kind cost scaled to match; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: capital cost of large-scale nuclear × 3.23 [cost scaling]; carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 3.23 of the data's [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 15 up, hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 15,921 $m a year
- Mix: generation share: coal −17.6 points, solar +10.3 points, nuclear +6.3 points, wind +1.4 points, hydro −0.3 points, gas −0.1 points.

**C02 cost_28000_r10** (test C02/cost_28000_r10, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 28,000 $/kW before financing and its first-of-a-kind cost scaled to match; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: capital cost of large-scale nuclear × 2.91 [cost scaling]; annual capital charge of 9 technologies × 1.32 to 1.54 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 2.91 of the data's [forcing a build]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 22,111 $m a year
- Mix: generation share: gas +18.1 points, coal −17.6 points, nuclear +7.5 points, wind −5.9 points, solar −2.2 points, hydro +0.1 points.

**C02 cost_30000_price_100** (test C02/cost_30000_price_100, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 30,000 $/kW before financing and its first-of-a-kind cost scaled to match; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: capital cost of large-scale nuclear × 3.12 [cost scaling]; carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 3.12 of the data's [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 15 up, hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 15,467 $m a year
- Mix: generation share: coal −17.6 points, solar +8.8 points, nuclear +6.5 points, gas +1.5 points, wind +1.0 points, hydro −0.2 points.

**C02 cost_9060** (test C02/cost_9060, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 9,060 $/kW before financing and its first-of-a-kind cost scaled to match (Barakah in the UAE, overnight, in 2026 money). Expected cost: either.
- Record: capital cost of large-scale nuclear × 0.943 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.943 of the data's [forcing a build]
- Built model: costs changed: generating capacity 15 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 5,959 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.05 points.

**C01 csiro_tx_0_75** (test C01/csiro_tx_0_75, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); interconnector and renewable zone transmission costs x0.75. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 0.75 [cost scaling]; interconnector cost in 32 places × 0.75 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: costs changed: generating capacity 52 down, transmission capacity 32 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.3 points, coal +2.6 points, gas −2.5 points, solar −2.3 points, hydro +0.04 points.

**C01 csiro_renewables_high** (test C01/csiro_renewables_high, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); solar, wind and batteries cost what GenCost's Current policies scenario has for 2050. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 1.08 to 1.15 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.13 to 1.15 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 60 up, storage capacity 45 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.5 points, wind −4.5 points, solar −3.5 points, coal +1.7 points, gas −1.3 points, hydro +0.07 points.

**C01 csiro_tx_2_price_150** (test C01/csiro_tx_2_price_150, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); interconnector and renewable zone transmission costs x2; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 2 [cost scaling]; interconnector cost in 32 places × 2 [cost scaling]; carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +7.6 points, nuclear +6.5 points, gas +2.4 points, wind +1.3 points, hydro −0.2 points.

**C01 csiro_renewables_low_price_150** (test C01/csiro_renewables_low_price_150, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); solar, wind and batteries cost what GenCost's Global NZE by 2050 scenario has for 2050; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 150 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 150 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.85 to 0.97 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +16.4 points, nuclear +6.1 points, wind −3.5 points, gas −1.1 points, hydro −0.4 points.

**C01 csiro_tx_1_5** (test C01/csiro_tx_1_5, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); interconnector and renewable zone transmission costs x1.5. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: costs changed: generating capacity 52 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.5 points, wind −4.6 points, solar −3.3 points, coal +1.2 points, gas −0.8 points, hydro +0.06 points.

**C01 csiro_renewables_p0_5** (test C01/csiro_renewables_p0_5, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); solar, wind and battery build costs halfway from CSIRO's to GenCost's Current policies values. Expected cost: either.
- Record: capital cost of large-scale solar and onshore wind × 1.04 to 1.08 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.06 to 1.08 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 60 up, storage capacity 45 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.5 points, wind −4.6 points, solar −3.0 points, coal +1.5 points, gas −1.4 points, hydro +0.06 points.

**C01 csiro_tx_1_5_price_100** (test C01/csiro_tx_1_5_price_100, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); interconnector and renewable zone transmission costs x1.5; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: renewable zone transmission cost in 13 places × 1.5 [cost scaling]; interconnector cost in 32 places × 1.5 [cost scaling]; carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +7.2 points, nuclear +6.6 points, gas +2.9 points, wind +1.0 points, hydro −0.1 points.

**C01 csiro_renewables_m0_5_price_100** (test C01/csiro_renewables_m0_5_price_100, test file 3707b2546e, model 23df7c6cf4)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); solar, wind and battery build costs halfway from CSIRO's to GenCost's Global NZE by 2050 values; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [cost scaling]; storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: coal −17.6 points, solar +11.9 points, nuclear +6.4 points, wind −1.4 points, gas +0.8 points, hydro −0.2 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of transmission lines | real_world_2015 | +4.39 | -5.16 | +0.00 | -1.81 | +13.94 | -11.35 | +0.00 |
| The cost of transmission lines | real_world_2019 | +4.44 | -5.11 | +0.00 | -1.34 | +11.04 | -9.04 | +0.00 |
| The cost of transmission lines | real_world_2011 | +4.39 | -5.16 | +0.00 | -0.17 | +12.78 | -11.85 | +0.00 |
| The cost of transmission lines | rez_record_2026 | -0.90 | +1.01 | +0.00 | +0.01 | -1.56 | +1.43 | +0.00 |
| What a nuclear plant costs to build | cost_31000 | +1.60 | -1.46 | +0.00 | +0.06 | -2.59 | -5.07 | +7.46 |
| What a nuclear plant costs to build | cost_31000_price_150 | -17.58 | -0.12 | +0.00 | -0.30 | +10.35 | +1.37 | +6.28 |
| What a nuclear plant costs to build | cost_28000_r10 | -17.58 | +18.07 | +0.00 | +0.10 | -2.20 | -5.91 | +7.52 |
| What a nuclear plant costs to build | cost_30000_price_100 | -17.58 | +1.46 | +0.00 | -0.19 | +8.81 | +1.01 | +6.48 |
| What a nuclear plant costs to build | cost_9060 | +1.60 | -1.46 | +0.00 | +0.05 | -2.59 | -5.06 | +7.46 |
| If the first nuclear plants are built | csiro_tx_0_75 | +2.61 | -2.53 | +0.00 | +0.04 | -2.30 | -5.28 | +7.46 |
| If the first nuclear plants are built | csiro_renewables_high | +1.68 | -1.31 | +0.00 | +0.07 | -3.46 | -4.45 | +7.47 |
| If the first nuclear plants are built | csiro_tx_2_price_150 | -17.58 | +2.35 | +0.00 | -0.18 | +7.63 | +1.27 | +6.50 |
| If the first nuclear plants are built | csiro_renewables_low_price_150 | -17.58 | -1.09 | +0.00 | -0.37 | +16.45 | -3.47 | +6.06 |
| If the first nuclear plants are built | csiro_tx_1_5 | +1.16 | -0.79 | +0.00 | +0.06 | -3.28 | -4.61 | +7.45 |
| If the first nuclear plants are built | csiro_renewables_p0_5 | +1.53 | -1.37 | +0.00 | +0.06 | -3.05 | -4.63 | +7.46 |
| If the first nuclear plants are built | csiro_tx_1_5_price_100 | -17.58 | +2.85 | +0.00 | -0.15 | +7.24 | +1.04 | +6.59 |
| If the first nuclear plants are built | csiro_renewables_m0_5_price_100 | -17.58 | +0.84 | +0.00 | -0.23 | +11.93 | -1.39 | +6.43 |
