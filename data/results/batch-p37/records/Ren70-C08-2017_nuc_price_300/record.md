### Ren70 C08 2017_nuc_price_300

Label: Weather year 2017 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e.  
Expected cost: either

What changed:

- carbon price of 300 $/tCO2e on every tonne emitted [making something dearer]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- fossil share target removed [relaxing a limit]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [structural; swapping data]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: hourly generation 525,600 up
- right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down
- 199,277 coefficients changed, in wind and solar output rows (109,125 rows), hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 6,207 $m a year
