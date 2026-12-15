### Ren70 C08 2023

Label: Weather year 2023 instead of 2011.  
Expected cost: either

What changed:

- weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [structural; swapping data]

Built model against the base:

- right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 5 down
- 111,688 coefficients changed, in wind and solar output rows (109,224 rows)
