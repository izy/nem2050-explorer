### Ren70 C08 2019_r5

Label: Weather year 2019 instead of 2011; everything new is paid off at 5% a year instead of 7%.  
Expected cost: either

What changed:

- annual capital charge of 7 technologies × 0.777 to 0.811 [making something cheaper]
- storage annual capital charge of 7 technologies × 0.694 to 0.834 [making something cheaper]
- transmission annual capital charge × 0.728 [making something cheaper]
- weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [structural; swapping data]
- discount rate 7% → 5% [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]

Built model against the base:

- costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down
- right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down
- 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
