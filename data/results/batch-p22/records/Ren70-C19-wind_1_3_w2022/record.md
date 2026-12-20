### Ren70 C19 wind_1_3_w2022

Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2022 instead of 2011.  
Expected cost: either

What changed:

- new onshore wind capped at 31.2 GW in total [adding or tightening a limit]
- weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [structural; swapping data]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210
- rows added: ConMaxNewBuild 1
- right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down
- 111,646 coefficients changed, in wind and solar output rows (109,162 rows)
