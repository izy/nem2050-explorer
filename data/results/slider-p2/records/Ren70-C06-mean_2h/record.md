### Ren70 C06 mean_2h

Label: The same 2-hour steps, but each step's demand, wind, solar and hydro inflow are the average of its four half-hours instead of the last half-hour alone.  
Expected cost: either

What changed:

- traces at the same 2 h steps, made by mean of each step's half-hours (structural: 176,923 values) [structural; swapping data]

Built model against the base:

- right-hand sides changed: hourly demand balances 29,969 up and 35,731 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 5 up
- 115,383 coefficients changed, in wind and solar output rows (111,208 rows)
