# Batch results: batch-p30.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_5_nuc_price_100 | NUC | +6,852 | +21.12 | either | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 wind_1_5_nuc_price_100 (+21.12%)

## Label and change record

**C19 wind_1_5_nuc_price_100** (test C19/wind_1_5_nuc_price_100, test file abda2d965f, model 45c2064596)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 100 $/tCO2e on every tonne emitted [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; fossil share target removed [changing a limit]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxNewBuild 1; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: solar +17.9 points, coal −17.6 points, wind −8.9 points, nuclear +6.7 points, gas +2.1 points, hydro −0.3 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_5_nuc_price_100 | -17.58 | +2.14 | +0.00 | -0.26 | +17.91 | -8.88 | +6.67 |
