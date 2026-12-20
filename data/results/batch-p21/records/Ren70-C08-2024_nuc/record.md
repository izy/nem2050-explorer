### Ren70 C08 2024_nuc

Label: Weather year 2024 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%).  
Expected cost: either

What changed:

- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [structural; swapping data]

Built model against the base:

- right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, annual capacity factor limits 3 up, fossil share ceiling 1 down, hourly output limits 13,140 up, fossil share floor 1 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down
- 199,667 coefficients changed, in wind and solar output rows (109,302 rows), hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 6,207 $m a year
