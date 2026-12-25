### Ren70 C08 2024_price_400_renewables_m0_5

Label: Weather year 2024 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e; solar, wind and battery build costs 50% of the way from CSIRO's to GenCost's Global NZE by 2050 values.  
Expected cost: either

What changed:

- carbon price of 400 $/tCO2e on every tonne emitted [making something dearer]
- capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [making something cheaper]
- storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [making something cheaper]
- fossil share target removed [relaxing a limit]
- weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [structural; swapping data]
- capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down
- right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, reserve margins 1 up and 4 down
- 112,067 coefficients changed, in wind and solar output rows (109,302 rows)
