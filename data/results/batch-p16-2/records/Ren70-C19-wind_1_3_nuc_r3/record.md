### Ren70 C19 wind_1_3_nuc_r3

Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); everything new is paid off at 3% a year instead of 7%.  
Expected cost: either

What changed:

- annual capital charge of 9 technologies × 0.509 to 0.644 [making something cheaper]
- storage annual capital charge of 7 technologies × 0.459 to 0.685 [making something cheaper]
- transmission annual capital charge × 0.497 [making something cheaper]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- new onshore wind capped at 31.2 GW in total [adding or tightening a limit]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- discount rate 7% → 3% [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210
- rows added: ConMaxNewBuild 1
- costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up
- 87,600 coefficients changed, in hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 3,447 $m a year
