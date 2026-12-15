### Ren70 C08 2015

Label: Weather year 2015 instead of 2011.  
Expected cost: either

What changed:

- weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [structural; swapping data]

Built model against the base:

- right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 3 up and 2 down
- 111,996 coefficients changed, in wind and solar output rows (109,189 rows)
