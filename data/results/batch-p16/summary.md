# Batch results: batch-p16.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_nuc | NUC | +3,899 | +12.02 | either | held | 1e-06 | the answer is the NUC's | held |
| How fast we can build | wind_1_3_nuc_r3 | NUC | -7,585 | -23.38 | either | held | 0.0 | the answer is the NUC's | held |
| How fast we can build | wind_1_5_nuc | NUC | +3,719 | +11.46 | either | held | 0.0 | the answer is the NUC's | held |
| How fast we can build | wind_1_5_nuc_r3 | NUC | -7,672 | -23.64 | either | held | 0.0 | the answer is the NUC's | held |
| How fast we can build | wind_1_3_nuc_r10 | NUC | +13,674 | +42.14 | either | held | 0.0 | the answer is the NUC's | held |
| How fast we can build | wind_1_3_nuc_cost_6700 | NUC | +2,343 | +7.22 | either | held | 0.0 | the answer is the NUC's | held |
| How fast we can build | wind_1_5_nuc_cost_24000 | NUC | +10,255 | +31.61 | either | held | 0.0 | the answer is the NUC's | held |
| How fast we can build | wind_1_3_nuc_r5 | NUC | -2,174 | -6.70 | either | held | 0.0 | the answer is the NUC's | held |
| How fast we can build | wind_1_5_nuc_cost_15000 | NUC | +6,168 | +19.01 | either | held | 0.0 | the answer is the NUC's | held |

## For review

- Held: C19 wind_1_3_nuc: the record does what the label doesn't say: forcing a build
- Held: C19 wind_1_3_nuc_r3: the record does what the label doesn't say: forcing a build
- Held: C19 wind_1_5_nuc: the record does what the label doesn't say: forcing a build
- Held: C19 wind_1_5_nuc_r3: the record does what the label doesn't say: forcing a build
- Held: C19 wind_1_3_nuc_r10: the record does what the label doesn't say: forcing a build
- Held: C19 wind_1_3_nuc_cost_6700: the record does what the label doesn't say: forcing a build
- Held: C19 wind_1_5_nuc_cost_24000: the record does what the label doesn't say: forcing a build
- Held: C19 wind_1_3_nuc_r5: the record does what the label doesn't say: forcing a build
- Held: C19 wind_1_5_nuc_cost_15000: the record does what the label doesn't say: forcing a build
- Biggest movers: C19 wind_1_3_nuc_r10 (+42.14%), C19 wind_1_5_nuc_cost_24000 (+31.61%), C19 wind_1_5_nuc_r3 (-23.64%)

## Label and change record

**C19 wind_1_3_nuc** (test C19/wind_1_3_nuc, test file a8d3bd4e70, model 3e36a6390c)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, with the first plants placed at CSIRO's premiums. Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: wind −12.7 points, nuclear +7.4 points, solar +5.3 points, coal +1.6 points, gas −1.5 points.

**C19 wind_1_3_nuc_r3** (test C19/wind_1_3_nuc_r3, test file a8d3bd4e70, model 3e36a6390c)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, with the first plants placed at CSIRO's premiums; everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 0.509 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 3,447 $m a year
- Mix: generation share: wind −11.9 points, nuclear +7.3 points, gas −6.6 points, coal +6.0 points, solar +5.3 points, hydro −0.06 points.

**C19 wind_1_5_nuc** (test C19/wind_1_5_nuc, test file a8d3bd4e70, model 3e36a6390c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, with the first plants placed at CSIRO's premiums. Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.5 points, wind −7.0 points, coal +1.8 points, gas −1.5 points, solar −0.7 points.

**C19 wind_1_5_nuc_r3** (test C19/wind_1_5_nuc_r3, test file a8d3bd4e70, model 3e36a6390c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, with the first plants placed at CSIRO's premiums; everything new is paid off at 3% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 0.509 to 0.644 [cost scaling]; storage annual capital charge of 7 technologies × 0.459 to 0.685 [cost scaling]; transmission annual capital charge × 0.497 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 3% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 3,447 $m a year
- Mix: generation share: nuclear +7.4 points, gas −6.2 points, coal +6.0 points, wind −5.9 points, solar −1.2 points.

**C19 wind_1_3_nuc_r10** (test C19/wind_1_3_nuc_r10, test file a8d3bd4e70, model 3e36a6390c)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, with the first plants placed at CSIRO's premiums; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 1.32 to 1.54 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 9,222 $m a year
- Mix: generation share: gas +17.9 points, coal −17.6 points, wind −12.1 points, nuclear +7.5 points, solar +4.3 points.

**C19 wind_1_3_nuc_cost_6700** (test C19/wind_1_3_nuc_cost_6700, test file a8d3bd4e70, model 3e36a6390c)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, with the first plants placed at CSIRO's premiums; large nuclear at $6,700 per kW. Expected cost: either.
- Record: capital cost of large-scale nuclear × 0.697 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.697 of the data's [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 15 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,887 $m a year
- Mix: generation share: nuclear +14.4 points, wind −12.0 points, coal +4.8 points, gas −4.5 points, solar −2.8 points, hydro +0.1 points.

**C19 wind_1_5_nuc_cost_24000** (test C19/wind_1_5_nuc_cost_24000, test file a8d3bd4e70, model 3e36a6390c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, with the first plants placed at CSIRO's premiums; large nuclear at $24,000 per kW. Expected cost: either.
- Record: capital cost of large-scale nuclear × 2.5 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 2.5 of the data's [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 15 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 12,743 $m a year
- Mix: generation share: nuclear +7.5 points, wind −7.0 points, coal +1.8 points, gas −1.5 points, solar −0.7 points.

**C19 wind_1_3_nuc_r5** (test C19/wind_1_3_nuc_r5, test file a8d3bd4e70, model 3e36a6390c)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, with the first plants placed at CSIRO's premiums; everything new is paid off at 5% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 9 technologies × 0.724 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; new onshore wind capped at 31.2 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,663 $m a year
- Mix: generation share: wind −12.6 points, nuclear +7.3 points, solar +5.4 points, gas −4.9 points, coal +4.8 points.

**C19 wind_1_5_nuc_cost_15000** (test C19/wind_1_5_nuc_cost_15000, test file a8d3bd4e70, model 3e36a6390c)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); nuclear allowed, with the first plants placed at CSIRO's premiums; large nuclear at $15,000 per kW. Expected cost: either.
- Record: capital cost of large-scale nuclear × 1.56 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; new onshore wind capped at 36 GW in total [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 1.56 of the data's [forcing a build]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 15 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 8,656 $m a year
- Mix: generation share: nuclear +7.5 points, wind −7.0 points, coal +1.8 points, gas −1.5 points, solar −0.7 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_nuc | +1.55 | -1.47 | +0.00 | -0.02 | +5.28 | -12.74 | +7.39 |
| How fast we can build | wind_1_3_nuc_r3 | +6.01 | -6.59 | +0.00 | -0.06 | +5.27 | -11.90 | +7.27 |
| How fast we can build | wind_1_5_nuc | +1.80 | -1.53 | +0.00 | +0.02 | -0.74 | -7.00 | +7.45 |
| How fast we can build | wind_1_5_nuc_r3 | +5.99 | -6.23 | +0.00 | +0.00 | -1.25 | -5.88 | +7.37 |
| How fast we can build | wind_1_3_nuc_r10 | -17.57 | +17.86 | +0.00 | +0.01 | +4.30 | -12.05 | +7.46 |
| How fast we can build | wind_1_3_nuc_cost_6700 | +4.79 | -4.50 | +0.00 | +0.12 | -2.79 | -11.96 | +14.36 |
| How fast we can build | wind_1_5_nuc_cost_24000 | +1.80 | -1.53 | +0.00 | +0.01 | -0.74 | -7.00 | +7.45 |
| How fast we can build | wind_1_3_nuc_r5 | +4.77 | -4.92 | +0.00 | -0.03 | +5.41 | -12.55 | +7.33 |
| How fast we can build | wind_1_5_nuc_cost_15000 | +1.80 | -1.53 | +0.00 | +0.02 | -0.74 | -7.00 | +7.45 |
