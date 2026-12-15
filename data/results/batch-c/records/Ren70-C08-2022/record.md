### Ren70 C08 2022

Label: Weather year 2022 instead of 2011.  
Expected cost: either

What changed:

- weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [structural; swapping data]

Built model against the base:

- right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down
- 111,646 coefficients changed, in wind and solar output rows (109,162 rows)
