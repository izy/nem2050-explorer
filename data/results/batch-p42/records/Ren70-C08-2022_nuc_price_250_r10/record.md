### Ren70 C08 2022_nuc_price_250_r10

Label: Weather year 2022 instead of 2011; nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 250 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%.  
Expected cost: either

What changed:

- annual capital charge of 9 technologies × 1.32 to 1.54 [making something dearer]
- storage annual capital charge of 7 technologies × 1.28 to 1.61 [making something dearer]
- transmission annual capital charge × 1.47 [making something dearer]
- carbon price of 250 $/tCO2e on every tonne emitted [making something dearer]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- fossil share target removed [relaxing a limit]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [structural; swapping data]
- discount rate 7% → 10% [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up
- right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 1 up and 4 down
- 199,246 coefficients changed, in wind and solar output rows (109,162 rows), hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 9,222 $m a year
