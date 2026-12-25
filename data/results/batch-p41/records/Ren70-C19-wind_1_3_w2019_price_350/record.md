### Ren70 C19 wind_1_3_w2019_price_350

Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2019 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e.  
Expected cost: either

What changed:

- carbon price of 350 $/tCO2e on every tonne emitted [making something dearer]
- fossil share target removed [relaxing a limit]
- new onshore wind capped at 31.2 GW in total [adding or tightening a limit]
- weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [structural; swapping data]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210
- rows added: ConMaxNewBuild 1
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: hourly generation 525,600 up
- right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down
- 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
