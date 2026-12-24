# Batch results: batch-real-world-2015.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of transmission lines | real_world_2015 | NUC | -487 | -1.50 | either | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C11 real_world_2015 (-1.50%)

## Label and change record

**C11 real_world_2015** (test C11/real_world_2015, test file 4108279ac7, model 26eef5704d)

- Label: Every measured assumption that differs from what has actually happened, set to what has happened, all at once, no nuclear: renewable zone lines 2.126 times and new interconnectors 1.1867 times CSIRO's costs (the record in 2026 money against CSIRO's model), transmission financed at 4% a year as a regulated network is, coal and gas paid off over 40 years and pumped hydro over 60 as such plants have actually run, new wind held to 1.3 GW a year (31.2 GW by 2050), gas power held to its 2022 level, and pumped hydro at its record costs (24 hours 2.105 times, Borumba; 10 hours 1.184 times, Kidston). Weather year 2015 instead of 2011. Everything else stays at CSIRO's settings, including wind and solar output lost to network limits inside regions as recorded in 2024 (C10 network_record). Expected cost: either.
- Record: storage capital cost of 10-hour pumped hydro and 24-hour pumped hydro × 1.18 to 2.1 [cost scaling]; renewable zone transmission cost in 13 places × 1.29 [cost scaling]; annual capital charge of 5 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; interconnector cost in 32 places × 0.72 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; gas-fired generation capped at 13.2 TWh a year [changing a limit]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 184,173 values) [swapping data]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,630 and 3,351,210; rows added: ConMaxGasGeneration 1, ConMaxNewBuild 1; costs changed: generating capacity 52 up and 135 down, storage capacity 30 up and 15 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 3 up and 2 down; 112,505 coefficients changed, in wind and solar output rows (109,698 rows)
- Mix: generation share: solar +14.2 points, wind −11.7 points, gas −5.2 points, coal +4.4 points, hydro −1.8 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of transmission lines | real_world_2015 | +4.39 | -5.16 | +0.00 | -1.81 | +14.25 | -11.66 | +0.00 |
