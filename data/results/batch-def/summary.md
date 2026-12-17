# Batch results: batch-def.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| If the first nuclear plants are built | csiro | NUC | +3,702 | +11.41 | either | pass | 7.2e-05 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | low | NUC | +2,332 | +7.19 | either | pass | 0.000103 | the answer is the NUC's | yes |
| What a nuclear plant costs to build | high | NUC | +10,238 | +31.55 | either | pass | 2.2e-05 | the answer is the NUC's | yes |
| How much of the time nuclear plants run | low | NUC | +4,306 | +13.27 | either | pass | 2.9e-05 | the answer is the NUC's | yes |
| How much of the time nuclear plants run | high | NUC | +3,673 | +11.32 | either | pass | 3.4e-05 | the answer is the NUC's | yes |
| How much of the time nuclear plants run | world_average | NUC | +3,801 | +11.71 | either | pass | 6e-05 | the answer is the NUC's | yes |
| How long power plants are paid off over | low | NUC | +426 | +1.31 | up | pass | 6e-06 | the answer is the NUC's | yes |
| How long power plants are paid off over | high | NUC | +2,977 | +9.17 | either | pass | 0.000156 | the answer is the NUC's | yes |
| How long power plants are paid off over | nuclear_60 | NUC | +3,041 | +9.37 | either | pass | 7.4e-05 | the answer is the NUC's | yes |
| How long power plants are paid off over | plus_10 | NUC | -2,016 | -6.21 | down | pass | 8e-06 | the answer is the NUC's | yes |
| Keeping the grid stable | low | NUC | -343 | -1.06 | down | pass | 1.8e-05 | the answer is the NUC's | yes |
| Keeping the grid stable | high | NUC | +341 | +1.05 | up | pass | 4e-06 | the answer is the NUC's | yes |
| Keeping the grid stable | half | NUC | -171 | -0.53 | down | pass | 7e-06 | the answer is the NUC's | yes |
| Limits on coal and gas plants, and the coal price | low | NUC | +225 | +0.69 | either | pass | 5e-06 | the answer is the NUC's | yes |
| Limits on coal and gas plants, and the coal price | high | NUC | -577 | -1.78 | down | pass | 1.1e-05 | the answer is the NUC's | yes |
| How many regions the model uses | low | | | | | | | | not yet solved |
| Rooftop solar and home batteries | low | NUC | +365 | +1.13 | up | pass | 8e-06 | the answer is the NUC's | yes |
| Rooftop solar and home batteries | high | NUC | -486 | -1.50 | down | pass | 0.0 | the answer is the NUC's | yes |
| Rooftop solar and home batteries | v2g | NUC | -770 | -2.37 | down | pass | 0.0 | the answer is the NUC's | yes |
| Backup for the last few per cent | low | NUC | +0 | +0.00 | down | pass | 0.0 | the answer is the NUC's | yes |
| Backup for the last few per cent | high | NUC | -0 | -0.00 | up | pass | 1.1e-05 | the answer is the NUC's | yes |
| Backup for the last few per cent | no_hydrogen | NUC | +0 | +0.00 | up | pass | 5e-05 | the answer is the NUC's | yes |
| Backup for the last few per cent | phes159 | NUC | +0 | +0.00 | either | pass | 1e-06 | the answer is the NUC's | yes |
| How reliable the grid must be | low | NUC | -65 | -0.20 | down | pass | 1.2e-05 | the answer is the NUC's | yes |
| How reliable the grid must be | high | NUC | +129 | +0.40 | up | pass | 1e-06 | the answer is the NUC's | yes |
| How reliable the grid must be | unserved_energy | NUC | +0 | +0.00 | down | pass | None | the answer is the NUC's | no: the 1 MW check failed or is missing |

## For review

- Held: none.
- Not passing: C18 unserved_energy: no: the 1 MW check failed or is missing
- Biggest movers: C02 high (+31.55%), C03 low (+13.27%), C03 world_average (+11.71%)

## Label and change record

**C01 csiro** (test C01/csiro, test file 3c82a2d4e1, model b3abf6d366)

- Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%). Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.05 points.

**C02 low** (test C02/low, test file 3c82a2d4e1, model b3abf6d366)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 6,700 $/kW and its first-of-a-kind cost scaled to match. Expected cost: either.
- Record: capital cost of large-scale nuclear × 0.697 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.697 of the data's [forcing a build]
- Built model: costs changed: generating capacity 15 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 4,887 $m a year
- Mix: generation share: nuclear +12.0 points, wind −9.0 points, coal +3.8 points, gas −3.5 points, solar −3.4 points, hydro +0.09 points.

**C02 high** (test C02/high, test file 3c82a2d4e1, model b3abf6d366)

- Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 24,000 $/kW and its first-of-a-kind cost scaled to match. Expected cost: either.
- Record: capital cost of large-scale nuclear × 2.5 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 2.5 of the data's [forcing a build]
- Built model: costs changed: generating capacity 15 up; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 12,743 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.06 points.

**C03 low** (test C03/low, test file 3c82a2d4e1, model b3abf6d366)

- Label: Nuclear allowed, and the first three nuclear projects built, with nuclear limited to a 60% capacity factor. Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; annual capacity factor cap: large-scale nuclear 0.9 → 0.6; small modular nuclear 0.9 → 0.6 [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,630 coefficients changed, in hourly output limits (87,600 rows), annual capacity factor limits (30 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +5.0 points, wind −2.9 points, solar −2.1 points, coal +1.6 points, gas −1.6 points.

**C03 high** (test C03/high, test file 3c82a2d4e1, model b3abf6d366)

- Label: Nuclear allowed, and the first three nuclear projects built, with nuclear allowed up to a 93% capacity factor. Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; annual capacity factor cap: large-scale nuclear 0.9 → 0.93; small modular nuclear 0.9 → 0.93 [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,630 coefficients changed, in hourly output limits (87,600 rows), annual capacity factor limits (30 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +7.7 points, wind −5.2 points, solar −2.7 points, coal +1.5 points, gas −1.3 points, hydro +0.06 points.

**C03 world_average** (test C03/world_average, test file 3c82a2d4e1, model b3abf6d366)

- Label: Nuclear allowed, and the first three nuclear projects built, with nuclear limited to the world average 83% capacity factor. Expected cost: either.
- Record: large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; annual capacity factor cap: large-scale nuclear 0.9 → 0.83; small modular nuclear 0.9 → 0.83 [changing a limit]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- Built model: right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,630 coefficients changed, in hourly output limits (87,600 rows), annual capacity factor limits (30 rows); fixed cost in the objective 0 → 6,207 $m a year
- Mix: generation share: nuclear +6.9 points, wind −4.4 points, solar −2.6 points, coal +1.8 points, gas −1.7 points, hydro +0.03 points.

**C04 low** (test C04/low, test file 3c82a2d4e1, model b3abf6d366)

- Label: Economic life cut to 25 years for every technology with a longer one. Expected cost: up.
- Record: annual capital charge of black coal and large-scale solar × 1.06 [cost scaling]; storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 1.14 [cost scaling]; economic life changed for 7 technologies (large-scale nuclear 30 → 25 years; small modular nuclear 30 → 25 years; large-scale solar 30 → 25 years; black coal 30 → 25 years; black coal with CCS 30 → 25 years; fixed offshore wind 30 → 25 years; …) [input]; storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 25 years; 159-hour pumped hydro 40 → 25 years; 24-hour pumped hydro 40 → 25 years; 48-hour pumped hydro 40 → 25 years) [input]; annual capital charge of black coal with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 105 up, storage capacity 45 up
- Mix: generation share: coal −2.5 points, gas +2.5 points, wind +1.4 points, solar −1.4 points.

**C04 high** (test C04/high, test file 3c82a2d4e1, model b3abf6d366)

- Label: Nuclear allowed, and the first three nuclear projects built, with an 80-year life for nuclear. Expected cost: either.
- Record: annual capital charge of large-scale nuclear and small modular nuclear × 0.873 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; economic life changed for 2 technologies (large-scale nuclear 30 → 80 years; small modular nuclear 30 → 80 years) [input]
- Built model: costs changed: generating capacity 30 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 5,482 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.06 points.

**C04 nuclear_60** (test C04/nuclear_60, test file 3c82a2d4e1, model b3abf6d366)

- Label: Nuclear allowed, and the first three nuclear projects built, with a 60-year life for nuclear. Expected cost: either.
- Record: annual capital charge of large-scale nuclear and small modular nuclear × 0.884 [cost scaling]; large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]; 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]; economic life changed for 2 technologies (large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years) [input]
- Built model: costs changed: generating capacity 30 down; right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up; 87,600 coefficients changed, in hourly output limits (87,600 rows); fixed cost in the objective 0 → 5,546 $m a year
- Mix: generation share: nuclear +7.5 points, wind −5.1 points, solar −2.6 points, coal +1.6 points, gas −1.5 points, hydro +0.06 points.

**C04 plus_10** (test C04/plus_10, test file 3c82a2d4e1, model b3abf6d366)

- Label: Every technology's economic life 10 years longer. Expected cost: down.
- Record: annual capital charge of 7 technologies × 0.9 to 0.931 [cost scaling]; storage annual capital charge of 7 technologies × 0.854 to 0.966 [cost scaling]; economic life changed for 13 technologies (combined-cycle gas 25 → 35 years; combined-cycle gas with CCS 25 → 35 years; large-scale nuclear 30 → 40 years; small modular nuclear 30 → 40 years; open-cycle gas 25 → 35 years; gas engines 25 → 35 years; …) [input]; storage economic life changed for 7 technologies (2-hour batteries 20 → 30 years; 4-hour batteries 20 → 30 years; 8-hour batteries 20 → 30 years; 10-hour pumped hydro 40 → 50 years; 159-hour pumped hydro 40 → 50 years; 24-hour pumped hydro 40 → 50 years; …) [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 195 down, storage capacity 90 down
- Mix: generation share: gas −1.1 points, coal +1.0 points, wind +0.2 points, solar −0.1 points.

**C07 low** (test C07/low, test file 3c82a2d4e1, model b3abf6d366)

- Label: No system strength cost. Expected cost: down.
- Record: system strength cost of large-scale solar and onshore wind × 0 [cost scaling]; system strength cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 60 down
- Mix: generation share: solar +0.5 points, wind −0.4 points, gas −0.1 points, coal +0.09 points.

**C07 high** (test C07/high, test file 3c82a2d4e1, model b3abf6d366)

- Label: System strength cost doubled. Expected cost: up.
- Record: system strength cost of large-scale solar and onshore wind × 2 [cost scaling]; system strength cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 60 up
- Mix: generation share: solar −0.4 points, wind +0.3 points, gas +0.2 points, coal −0.1 points.

**C07 half** (test C07/half, test file 3c82a2d4e1, model b3abf6d366)

- Label: System strength cost halved. Expected cost: down.
- Record: system strength cost of large-scale solar and onshore wind × 0.5 [cost scaling]; system strength cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 60 down
- Mix: generation share: solar +0.2 points, wind −0.2 points, gas −0.07 points, coal +0.06 points.

**C09 low** (test C09/low, test file 3c82a2d4e1, model b3abf6d366)

- Label: Coal at GenCost's low price, with coal plants limited to a 53% capacity factor. Expected cost: either.
- Record: fuel price of black coal × 0.681 [cost scaling]; annual capacity factor cap: black coal 0.64 → 0.53 [changing a limit]; fuel price of black coal with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: hourly generation 131,400 down; 15 coefficients changed, in annual capacity factor limits (15 rows)
- Mix: generation share: coal −2.3 points, gas +2.2 points, wind +0.3 points, solar −0.1 points.

**C09 high** (test C09/high, test file 3c82a2d4e1, model b3abf6d366)

- Label: Coal and combined-cycle gas plants allowed up to an 89% capacity factor; coal stays at 4.4 $/GJ. Expected cost: down.
- Record: annual capacity factor cap: combined-cycle gas 0.47 → 0.89; black coal 0.64 → 0.89 [changing a limit]; fuel price of black coal with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: hourly generation 65,700 up; 30 coefficients changed, in annual capacity factor limits (30 rows)
- Mix: generation share: coal −3.7 points, gas +3.7 points, solar +1.3 points, wind −1.2 points.

**C15 low** (test C15/low, test file 3c82a2d4e1, model b3abf6d366)

- Label: No home (VPP) batteries. Expected cost: up.
- Record: existing 2-hour batteries removed in 15 places (−8,384 MWh) [adding an option]
- Built model: right-hand sides changed: ConMaxElecCharPower 65,700 down, ConMaxElecDischarPower 65,700 down, ConMaxElecStateOfCharge 65,700 down, reserve margins 5 down
- Mix: generation share: coal +0.01 points, gas −0.01 points, solar −0.01 points.

**C15 high** (test C15/high, test file 3c82a2d4e1, model b3abf6d366)

- Label: Home (VPP) batteries available 70% of the time instead of 30%. Expected cost: down.
- Record: free existing 2-hour batteries added in 15 places (+11,178 MWh, no capital cost) [adding an option]
- Built model: right-hand sides changed: ConMaxElecCharPower 65,700 up, ConMaxElecDischarPower 65,700 up, ConMaxElecStateOfCharge 65,700 up, reserve margins 5 up
- Mix: generation share: solar +0.1 points, wind −0.09 points, gas +0.01 points.

**C15 v2g** (test C15/v2g, test file 3c82a2d4e1, model b3abf6d366)

- Label: Electric vehicle batteries counted as free 8-hour storage. Expected cost: down.
- Record: free existing 8-hour batteries added in 15 places (+34,515 MWh, no capital cost) [adding an option]
- Built model: right-hand sides changed: ConMaxElecCharPower 65,700 up, ConMaxElecDischarPower 65,700 up, ConMaxElecStateOfCharge 65,700 up, reserve margins 5 up
- Mix: generation share: wind −1.3 points, solar +1.3 points, coal +0.4 points, gas −0.4 points.

**C17 low** (test C17/low, test file 3c82a2d4e1, model b3abf6d366)

- Label: Hydrogen at GenCost's low price. Expected cost: down.
- Record: fuel price of hydrogen engines × 0.914 [cost scaling]
- Built model: costs changed: hourly generation 65,700 down
- Mix: the mix barely moves.

**C17 high** (test C17/high, test file 3c82a2d4e1, model b3abf6d366)

- Label: Hydrogen at GenCost's high price. Expected cost: up.
- Record: fuel price of hydrogen engines × 1.09 [cost scaling]
- Built model: costs changed: hourly generation 65,700 up
- Mix: the mix barely moves.

**C17 no_hydrogen** (test C17/no_hydrogen, test file 3c82a2d4e1, model b3abf6d366)

- Label: No hydrogen engines can be built anywhere. Expected cost: up.
- Record: hydrogen engines no longer allowed in 15 places [adding an option]
- Built model: 65,700 coefficients changed, in hourly output limits (65,700 rows)
- Mix: the mix barely moves.

**C17 phes159** (test C17/phes159, test file 3c82a2d4e1, model b3abf6d366)

- Label: New 159-hour pumped hydro allowed in southern NSW, priced at Snowy 2.0's cost. Expected cost: either.
- Record: storage capital cost of 159-hour pumped hydro set to 34,285.7 where the data had none (1 value) [cost scaling]; constraint removed: ConMaxPHES159 [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows removed: 159-hour pumped hydro limit 1; costs changed: storage capacity 1 up
- Mix: the mix barely moves.

**C18 low** (test C18/low, test file 3c82a2d4e1, model b3abf6d366)

- Label: Operating reserve halved. Expected cost: down.
- Record: operating reserve: NSW 705 → 352.5; QLD 890 → 445; SA 251 → 125.5; TAS 168 → 84; VIC 600 → 300 [changing a limit]
- Built model: right-hand sides changed: reserve margins 5 up
- Mix: generation share: coal −0.01 points, gas +0.01 points.

**C18 high** (test C18/high, test file 3c82a2d4e1, model b3abf6d366)

- Label: Operating reserve doubled. Expected cost: up.
- Record: operating reserve: NSW 705 → 1410; QLD 890 → 1780; SA 251 → 502; TAS 168 → 336; VIC 600 → 1200 [changing a limit]
- Built model: right-hand sides changed: reserve margins 5 down
- Mix: generation share: solar +0.06 points, wind −0.05 points.

**C18 unserved_energy** (test C18/unserved_energy, test file 3c82a2d4e1, model b3abf6d366)

- Label: A little unserved energy allowed (up to 0.002% of demand) at 20,000 $/MWh. Expected cost: down.
- Record: unserved energy allowed (up to 0.002% of each region's demand, at 20,000 $/MWh) [adding an option]
- Built model: time periods 4,380 → 0 (structural); size 4,993,628 rows and 3,351,210 columns → 4,993,633 and 3,416,910; columns added: UnservedEnergy 65,700; rows added: ConElecDemandSupplyBalanceUSE 65,700, ConMaxUnservedEnergy 5; rows removed: hourly demand balances 65,700
- Mix: the mix barely moves.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| If the first nuclear plants are built | csiro | +1.60 | -1.46 | +0.00 | +0.05 | -2.59 | -5.06 | +7.46 |
| What a nuclear plant costs to build | low | +3.80 | -3.54 | +0.00 | +0.09 | -3.35 | -8.99 | +12.00 |
| What a nuclear plant costs to build | high | +1.60 | -1.46 | +0.00 | +0.06 | -2.59 | -5.07 | +7.46 |
| How much of the time nuclear plants run | low | +1.65 | -1.63 | +0.00 | +0.02 | -2.13 | -2.87 | +4.96 |
| How much of the time nuclear plants run | high | +1.48 | -1.33 | +0.00 | +0.06 | -2.69 | -5.16 | +7.66 |
| How much of the time nuclear plants run | world_average | +1.83 | -1.72 | +0.00 | +0.03 | -2.59 | -4.44 | +6.89 |
| How long power plants are paid off over | low | -2.51 | +2.47 | +0.00 | +0.02 | -1.36 | +1.38 | +0.00 |
| How long power plants are paid off over | high | +1.60 | -1.46 | +0.00 | +0.06 | -2.59 | -5.07 | +7.46 |
| How long power plants are paid off over | nuclear_60 | +1.60 | -1.46 | +0.00 | +0.06 | -2.59 | -5.06 | +7.46 |
| How long power plants are paid off over | plus_10 | +1.04 | -1.06 | +0.00 | -0.01 | -0.13 | +0.17 | +0.00 |
| Keeping the grid stable | low | +0.09 | -0.11 | +0.00 | -0.01 | +0.45 | -0.42 | +0.00 |
| Keeping the grid stable | high | -0.13 | +0.16 | +0.00 | +0.00 | -0.36 | +0.33 | +0.00 |
| Keeping the grid stable | half | +0.06 | -0.07 | +0.00 | -0.01 | +0.22 | -0.20 | +0.00 |
| Limits on coal and gas plants, and the coal price | low | -2.34 | +2.24 | +0.00 | -0.01 | -0.15 | +0.26 | +0.00 |
| Limits on coal and gas plants, and the coal price | high | -3.73 | +3.67 | +0.00 | -0.01 | +1.29 | -1.22 | +0.00 |
| Rooftop solar and home batteries | low | +0.01 | -0.01 | +0.00 | -0.00 | -0.01 | +0.02 | +0.00 |
| Rooftop solar and home batteries | high | -0.01 | +0.01 | +0.00 | -0.01 | +0.10 | -0.09 | +0.00 |
| Rooftop solar and home batteries | v2g | +0.40 | -0.38 | +0.00 | +0.01 | +1.26 | -1.29 | +0.00 |
| Backup for the last few per cent | low | +0.00 | +0.00 | +0.00 | -0.01 | +0.00 | +0.00 | +0.00 |
| Backup for the last few per cent | high | +0.00 | +0.00 | +0.00 | -0.02 | +0.00 | +0.01 | +0.00 |
| Backup for the last few per cent | no_hydrogen | -0.00 | +0.00 | +0.00 | -0.00 | +0.00 | +0.00 | +0.00 |
| Backup for the last few per cent | phes159 | +0.00 | +0.00 | +0.00 | -0.01 | +0.00 | +0.01 | +0.00 |
| How reliable the grid must be | low | -0.01 | +0.01 | +0.00 | +0.00 | -0.00 | +0.00 | +0.00 |
| How reliable the grid must be | high | +0.00 | -0.01 | +0.00 | -0.00 | +0.06 | -0.05 | +0.00 |
| How reliable the grid must be | unserved_energy | -0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.00 | +0.00 |
