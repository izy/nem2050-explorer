# Batch results: batch-r-2026-12-16.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of transmission lines | rez_record | NUC | +1,586 | +4.89 | up | pass | 0.0 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | tx_5 | NUC | -560 | -1.73 | down | pass | 1e-05 | the answer is the NUC's | yes |
| The cost of borrowing (the discount rate) | tx_4 | NUC | -880 | -2.71 | down | pass | 0.0 | the answer is the NUC's | yes |
| How long power plants are paid off over | by_record | NUC | -641 | -1.98 | down | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_cap_1_3 | NUC | +486 | +1.50 | up | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_cap_1_5 | NUC | +182 | +0.56 | up | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C11 rez_record (+4.89%), C05 tx_4 (-2.71%), C04 by_record (-1.98%)

## Label and change record

**C11 rez_record** (test C11/rez_record, test file 7b4392d3bc, model d27dbe5fd8)

- Label: Dearer transmission at the record: renewable zone lines cost twice as much, as the first contracted zone did like for like, and new interconnectors 12% more, as VNI West's latest estimate does. Expected cost: up.
- Record: renewable zone transmission cost in 13 places × 2 [cost scaling]; interconnector cost in 32 places × 1.12 [cost scaling]
- Built model: costs changed: generating capacity 52 up, transmission capacity 32 up
- Mix: generation share: solar −1.4 points, wind +1.3 points, gas +0.8 points, coal −0.7 points.

**C05 tx_5** (test C05/tx_5, test file 7b4392d3bc, model d27dbe5fd8)

- Label: Cheaper finance for transmission only: new interconnectors and renewable zone lines are paid off at 5% a year instead of 7%, as a regulated network is; power stations and storage stay at 7%. Expected cost: down.
- Record: renewable zone transmission cost in 13 places × 0.728 [cost scaling]; interconnector cost in 32 places × 0.728 [cost scaling]
- Built model: costs changed: generating capacity 52 down, transmission capacity 32 down
- Mix: generation share: gas −1.6 points, coal +1.3 points, wind +0.3 points, hydro −0.03 points, solar +0.01 points.

**C05 tx_4** (test C05/tx_4, test file 7b4392d3bc, model d27dbe5fd8)

- Label: Cheaper finance for transmission only: new interconnectors and renewable zone lines are paid off at 4% a year instead of 7%, as a regulated network is; power stations and storage stay at 7%. Expected cost: down.
- Record: renewable zone transmission cost in 13 places × 0.607 [cost scaling]; interconnector cost in 32 places × 0.607 [cost scaling]
- Built model: costs changed: generating capacity 52 down, transmission capacity 32 down
- Mix: generation share: gas −2.8 points, coal +2.4 points, wind +0.3 points, solar +0.08 points, hydro −0.06 points.

**C04 by_record** (test C04/by_record, test file 7b4392d3bc, model d27dbe5fd8)

- Label: Coal, gas and gas or hydrogen engines paid off over 40 years, nuclear and pumped hydro over 60, as such plants have actually run; wind, solar and batteries keep CSIRO's lives. Expected cost: down.
- Record: annual capital charge of 5 technologies × 0.874 to 0.931 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [cost scaling]; economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 135 down, storage capacity 45 down
- Mix: generation share: gas −0.4 points, coal +0.4 points, wind +0.3 points, solar −0.3 points.

**C19 wind_cap_1_3** (test C19/wind_cap_1_3, test file 7b4392d3bc, model d27dbe5fd8)

- Label: A build limit on wind alone: new onshore wind may total at most 31.2 GW, as if built at 1.3 GW a year from 2027 to 2050; solar is not limited. Expected cost: up.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1
- Mix: generation share: solar +13.8 points, wind −13.2 points, coal −0.5 points, hydro −0.1 points, gas +0.03 points.

**C19 wind_cap_1_5** (test C19/wind_cap_1_5, test file 7b4392d3bc, model d27dbe5fd8)

- Label: A build limit on wind alone: new onshore wind may total at most 36 GW, as if built at 1.5 GW a year from 2027 to 2050; solar is not limited. Expected cost: up.
- Record: new onshore wind capped at 36 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1
- Mix: generation share: solar +7.8 points, wind −7.6 points, gas −0.2 points, hydro −0.06 points, coal −0.01 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The cost of transmission lines | rez_record | -0.70 | +0.82 | +0.00 | +0.01 | -1.44 | +1.32 | +0.00 |
| The cost of borrowing (the discount rate) | tx_5 | +1.30 | -1.57 | +0.00 | -0.03 | +0.01 | +0.29 | +0.00 |
| The cost of borrowing (the discount rate) | tx_4 | +2.40 | -2.77 | +0.00 | -0.06 | +0.08 | +0.35 | +0.00 |
| How long power plants are paid off over | by_record | +0.40 | -0.42 | +0.00 | -0.00 | -0.31 | +0.34 | +0.00 |
| How fast we can build | wind_cap_1_3 | -0.47 | +0.03 | +0.00 | -0.12 | +13.82 | -13.25 | +0.00 |
| How fast we can build | wind_cap_1_5 | -0.01 | -0.20 | +0.00 | -0.06 | +7.83 | -7.56 | +0.00 |
