### Ren70 C08 2019_price_100

Label: Weather year 2019 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e.  
Expected cost: either

What changed:

- carbon price of 100 $/tCO2e on every tonne emitted [making something dearer]
- fossil share target removed [relaxing a limit]
- weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [structural; swapping data]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: hourly generation 525,600 up
- right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down
- 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
