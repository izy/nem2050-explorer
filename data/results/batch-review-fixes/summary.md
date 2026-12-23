# Batch results: batch-review-fixes.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| What a nuclear plant costs to build | high | NUC | +4,531 | +13.96 | either | pass | 2.2e-05 | the answer is the NUC's | yes |
| If the first nuclear plants are built | low | NUC | +1,108 | +3.41 | either | pass | 7.2e-05 | the answer is the NUC's | yes |
| The cost of transmission lines | real_world_2012 | NUC | -296 | -0.91 | either | pass | 0.0 | the answer is the NUC's | yes |
| The cost of transmission lines | real_world_2019 | NUC | -1,520 | -4.68 | either | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C02 high (+13.96%), C11 real_world_2019 (-4.68%), C01 low (+3.41%)

## Label and change record

**C02 high** (test C02/high, test file 9c739863e8, model 4b67380e49)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 24,000 $/kW: the first two large plants at that cost plus connection, and the first small reactor at CSIRO's own cost with no first-of-a-kind premium. Expected cost: either.
- Record: capital cost of large-scale nuclear × 2.5 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.594 to 1.56 of the data's [forcing a build]
- Built model: costs changed: generating capacity 15 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 7,036 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.06 points.

**C01 low** (test C01/low, test file 9c739863e8, model 4b67380e49)

- Label: Nuclear allowed, and the first three nuclear projects built with no first-of-a-kind premium: each at its own technology's cost plus connection. Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.457 to 0.627 of the data's [forcing a build]
- Built model: right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 3,613 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.05 points.

**C11 real_world_2012** (test C11/real_world_2012, test file 9c739863e8, model 4b67380e49)

- Label: Every measured assumption that differs from what has actually happened, set to what has happened, all at once, no nuclear: renewable zone lines 2.126 times and new interconnectors 1.1867 times CSIRO's costs (the record in 2026 money against CSIRO's model), transmission financed at 4% a year as a regulated network is, coal and gas paid off over 40 years and pumped hydro over 60 as such plants have actually run, new wind held to 1.3 GW a year (31.2 GW by 2050), gas power held to its 2022 level, and pumped hydro at its record costs (24 hours 2.105 times, Borumba; 10 hours 1.184 times, Kidston). Weather year 2012 instead of 2011: the middle of the 15 years on record. Everything else stays at CSIRO's settings, including wind and solar output lost to network limits inside regions as recorded in 2024 (C10 network_record). Expected cost: either.
- Record: storage capital cost of 10-hour pumped hydro and 24-hour pumped hydro × 1.18 to 2.1 [cost scaling]; renewable zone transmission cost in 13 places × 1.29 [cost scaling]; annual capital charge of 5 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; interconnector cost in 32 places × 0.72 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; gas-fired generation capped at 13.2 TWh a year [changing a limit]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 184,183 values) [swapping data]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,630 and 3,351,210; rows added: ConMaxGasGeneration 1, ConMaxNewBuild 1; costs changed: generating capacity 52 up and 135 down, storage capacity 30 up and 15 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 4 up and 1 down; 112,103 coefficients changed, in wind and solar output rows (109,708 rows)
- Mix: generation share: solar +13.4 points, wind −11.8 points, gas −5.1 points, coal +4.5 points, hydro −0.9 points.

**C11 real_world_2019** (test C11/real_world_2019, test file 9c739863e8, model 4b67380e49)

- Label: Every measured assumption that differs from what has actually happened, set to what has happened, all at once, no nuclear: renewable zone lines 2.126 times and new interconnectors 1.1867 times CSIRO's costs (the record in 2026 money against CSIRO's model), transmission financed at 4% a year as a regulated network is, coal and gas paid off over 40 years and pumped hydro over 60 as such plants have actually run, new wind held to 1.3 GW a year (31.2 GW by 2050), gas power held to its 2022 level, and pumped hydro at its record costs (24 hours 2.105 times, Borumba; 10 hours 1.184 times, Kidston). Weather year 2019 instead of 2011: the cheapest weather year on record. Everything else stays at CSIRO's settings, including wind and solar output lost to network limits inside regions as recorded in 2024 (C10 network_record). Expected cost: either.
- Record: storage capital cost of 10-hour pumped hydro and 24-hour pumped hydro × 1.18 to 2.1 [cost scaling]; renewable zone transmission cost in 13 places × 1.29 [cost scaling]; annual capital charge of 5 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; interconnector cost in 32 places × 0.72 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; gas-fired generation capped at 13.2 TWh a year [changing a limit]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 184,197 values) [swapping data]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,630 and 3,351,210; rows added: ConMaxGasGeneration 1, ConMaxNewBuild 1; costs changed: generating capacity 52 up and 135 down, storage capacity 30 up and 15 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down; 112,343 coefficients changed, in wind and solar output rows (109,722 rows)
- Mix: generation share: solar +11.3 points, wind −9.3 points, gas −5.1 points, coal +4.5 points, hydro −1.4 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| What a nuclear plant costs to build | high | +1.60 | -1.46 | +0.00 | +0.06 | -2.59 | -5.07 | +7.46 |
| If the first nuclear plants are built | low | +1.60 | -1.46 | +0.00 | +0.05 | -2.59 | -5.06 | +7.46 |
| The cost of transmission lines | real_world_2012 | +4.48 | -5.14 | +0.00 | -0.88 | +13.38 | -11.85 | +0.00 |
| The cost of transmission lines | real_world_2019 | +4.45 | -5.11 | +0.00 | -1.35 | +11.35 | -9.34 | +0.00 |
