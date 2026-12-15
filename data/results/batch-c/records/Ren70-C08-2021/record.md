### Ren70 C08 2021

Label: Weather year 2021 instead of 2011.  
Expected cost: either

What changed:

- weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [structural; swapping data]

Built model against the base:

- right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down
- 111,877 coefficients changed, in wind and solar output rows (109,216 rows)
