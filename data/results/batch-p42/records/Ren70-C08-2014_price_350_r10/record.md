### Ren70 C08 2014_price_350_r10

Label: Weather year 2014 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e; everything new is paid off at 10% a year instead of 7%.  
Expected cost: either

What changed:

- annual capital charge of 7 technologies × 1.32 to 1.39 [making something dearer]
- storage annual capital charge of 7 technologies × 1.28 to 1.61 [making something dearer]
- transmission annual capital charge × 1.47 [making something dearer]
- carbon price of 350 $/tCO2e on every tonne emitted [making something dearer]
- fossil share target removed [relaxing a limit]
- weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [structural; swapping data]
- discount rate 7% → 10% [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up
- right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, reserve margins 3 up and 2 down
- 111,746 coefficients changed, in wind and solar output rows (109,168 rows)
