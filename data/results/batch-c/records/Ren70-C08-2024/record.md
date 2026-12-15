### Ren70 C08 2024

Label: Weather year 2024 instead of 2011.  
Expected cost: either

What changed:

- weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [structural; swapping data]

Built model against the base:

- right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down
- 112,067 coefficients changed, in wind and solar output rows (109,302 rows)
