### Ren70 C02 low_start_2040

Label: Nuclear allowed at 6,700 $/kW (the C02 low case), but no new nuclear beyond CSIRO's first plants (2.6 GW) by 2050: GenCost 2023-24 found the earliest deployment would be from 2040, with 4 to 6 years of construction before full operation, and CSIRO builds its first projects one after the other, so only the first plants run by 2050.  
Expected cost: either

What changed:

- capital cost of large-scale nuclear × 0.697 [making something cheaper]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- new large-scale nuclear, small modular nuclear capped at 0 GW in total [adding or tightening a limit]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.697 of the data's [forcing a build]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210
- rows added: ConMaxNewBuild 1
- costs changed: generating capacity 15 down
- right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up
- 87,600 coefficients changed, in hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 4,887 $m a year
