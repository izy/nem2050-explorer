### Ren70 C08 2018

Label: Weather year 2018 instead of 2011.  
Expected cost: either

What changed:

- weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [structural; swapping data]

Built model against the base:

- right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down
- 111,897 coefficients changed, in wind and solar output rows (109,242 rows)
