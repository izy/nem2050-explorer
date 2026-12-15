### Ren70 C08 2014

Label: Weather year 2014 instead of 2011.  
Expected cost: either

What changed:

- weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [structural; swapping data]

Built model against the base:

- right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 3 up and 2 down
- 111,746 coefficients changed, in wind and solar output rows (109,168 rows)
