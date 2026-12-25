### Ren70 C08 2012_price_400_r5

Label: Weather year 2012 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 400 $ a tonne of CO2e; everything new is paid off at 5% a year instead of 7%.  
Expected cost: either

What changed:

- carbon price of 400 $/tCO2e on every tonne emitted [making something dearer]
- annual capital charge of 7 technologies × 0.777 to 0.811 [making something cheaper]
- storage annual capital charge of 7 technologies × 0.694 to 0.834 [making something cheaper]
- transmission annual capital charge × 0.728 [making something cheaper]
- fossil share target removed [relaxing a limit]
- weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [structural; swapping data]
- discount rate 7% → 5% [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 195 down, hourly generation 525,600 up, storage capacity 90 down, transmission capacity 32 down
- right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 4 up and 1 down
- 111,661 coefficients changed, in wind and solar output rows (109,266 rows)
