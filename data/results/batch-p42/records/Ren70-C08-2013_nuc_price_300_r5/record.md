### Ren70 C08 2013_nuc_price_300_r5

Label: Weather year 2013 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e; everything new is paid off at 5% a year instead of 7%.  
Expected cost: either

What changed:

- carbon price of 300 $/tCO2e on every tonne emitted [making something dearer]
- annual capital charge of 9 technologies × 0.724 to 0.811 [making something cheaper]
- storage annual capital charge of 7 technologies × 0.694 to 0.834 [making something cheaper]
- transmission annual capital charge × 0.728 [making something cheaper]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- fossil share target removed [relaxing a limit]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [structural; swapping data]
- discount rate 7% → 5% [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down
- right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up and 2 down
- 199,531 coefficients changed, in wind and solar output rows (109,259 rows), hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 4,663 $m a year
