### Ren70 C19 wind_1_5_w2017_r10

Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2017 instead of 2011; everything new is paid off at 10% a year instead of 7%.  
Expected cost: either

What changed:

- annual capital charge of 7 technologies × 1.32 to 1.39 [making something dearer]
- storage annual capital charge of 7 technologies × 1.28 to 1.61 [making something dearer]
- transmission annual capital charge × 1.47 [making something dearer]
- new onshore wind capped at 36 GW in total [adding or tightening a limit]
- weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [structural; swapping data]
- discount rate 7% → 10% [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210
- rows added: ConMaxNewBuild 1
- costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up
- right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down
- 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
