# Batch results: batch-a.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (solved before run_sem.py recorded the 1 MW check; its total cost agreed with trial batch 1's GPU base within 0.0014% (32,447.7 against 32,447.3 $m a year), and that GPU base passed the 1 MW check (worst hour 0.54 MW)).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | build_cap | NUC | +0 | +0.00 | up | pass | None | the answer is the NUC's | no: the 1 MW check failed or is missing |
| A fixed mix, or the cheapest mix | no_target | NUC | -10 | -0.03 | down | pass | None | the answer is the NUC's | no: the 1 MW check failed or is missing |
| How finely the model looks at time | mean_2h | NUC | -365 | -1.12 | either | held | None | the answer is the NUC's | no: the 1 MW check failed or is missing |

## For Isaac

- Held: C06 mean_2h: no change record
- Not passing: C19 build_cap: no: the 1 MW check failed or is missing
- Not passing: C20 no_target: no: the 1 MW check failed or is missing
- Not passing: C06 mean_2h: no: the 1 MW check failed or is missing
- Biggest movers: C06 mean_2h (-1.12%), C20 no_target (-0.03%), C19 build_cap (+0.00%)

## Label and change record

**C19 build_cap** (test C19/build_cap, test file 3c82a2d4e1, model 381aacc1f4)

- Label: A build limit: new large-scale solar and wind (onshore and offshore) together may total at most 144 GW, as if built at 6 GW a year from 2027 to 2050. Expected cost: up.
- Record: new large-scale solar, onshore wind, fixed offshore wind, floating offshore wind capped at 144 GW in total [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1
- Mix: the mix barely moves.

**C20 no_target** (test C20/no_target, test file 3c82a2d4e1, model 381aacc1f4)

- Label: No target and no carbon price: the 30% fossil share requirement is removed and the model builds whatever is cheapest. Expected cost: down.
- Record: fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1
- Mix: generation share: coal +1.7 points, solar −0.9 points, wind −0.8 points, gas −0.1 points.

**C06 mean_2h** (test C06/mean_2h, test file 3c82a2d4e1, model 381aacc1f4)

- Label: The same 2-hour steps, but each step's demand, wind, solar and hydro inflow are the average of its four half-hours instead of the last half-hour alone. Expected cost: either.
- Record: nothing changed
- Built model: not compared
- Mix: generation share: wind −0.7 points, solar +0.7 points, coal +0.1 points, gas −0.07 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | build_cap | +0.00 | +0.00 | +0.00 | -0.02 | +0.00 | +0.01 | +0.00 |
| A fixed mix, or the cheapest mix | no_target | +1.74 | -0.10 | +0.00 | +0.02 | -0.88 | -0.78 | +0.00 |
| How finely the model looks at time | mean_2h | +0.10 | -0.07 | +0.00 | -0.01 | +0.70 | -0.71 | +0.00 |
