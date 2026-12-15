### Ren70 C08 2017

Label: Weather year 2017 instead of 2011.  
Expected cost: either

What changed:

- weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [structural; swapping data]

Built model against the base:

- right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down
- 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
