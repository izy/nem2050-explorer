### Ren70 C08 2020_nuc_price_200_renewables_m0_5

Label: Weather year 2020 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 200 $ a tonne of CO2e; solar, wind and battery build costs 50% of the way from CSIRO's to GenCost's Global NZE by 2050 values.  
Expected cost: either

What changed:

- carbon price of 200 $/tCO2e on every tonne emitted [making something dearer]
- capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [making something cheaper]
- storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [making something cheaper]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- fossil share target removed [relaxing a limit]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [structural; swapping data]
- capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down
- right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 2 up and 3 down
- 199,459 coefficients changed, in wind and solar output rows (109,246 rows), hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 6,207 $m a year
