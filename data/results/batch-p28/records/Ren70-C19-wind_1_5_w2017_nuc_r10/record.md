### Ren70 C19 wind_1_5_w2017_nuc_r10

Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2017 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); everything new is paid off at 10% a year instead of 7%.  
Expected cost: either

What changed:

- annual capital charge of 9 technologies × 1.32 to 1.54 [making something dearer]
- storage annual capital charge of 7 technologies × 1.28 to 1.61 [making something dearer]
- transmission annual capital charge × 1.47 [making something dearer]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- new onshore wind capped at 36 GW in total [adding or tightening a limit]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [structural; swapping data]
- discount rate 7% → 10% [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210
- rows added: ConMaxNewBuild 1
- costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up
- right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down
- 199,277 coefficients changed, in wind and solar output rows (109,125 rows), hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 9,222 $m a year
