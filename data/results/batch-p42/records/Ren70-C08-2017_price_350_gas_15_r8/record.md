### Ren70 C08 2017_price_350_gas_15_r8

Label: Weather year 2017 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 350 $ a tonne of CO2e; gas costs 15.00 $/GJ instead of 13.39 $/GJ; everything new is paid off at 8% a year instead of 7%.  
Expected cost: either

What changed:

- annual capital charge of 7 technologies × 1.1 to 1.12 [making something dearer]
- storage annual capital charge of 7 technologies × 1.09 to 1.18 [making something dearer]
- fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.12 [making something dearer]
- transmission annual capital charge × 1.15 [making something dearer]
- carbon price of 350 $/tCO2e on every tonne emitted [making something dearer]
- fossil share target removed [relaxing a limit]
- weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [structural; swapping data]
- discount rate 7% → 8% [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 195 up, hourly generation 525,600 up, storage capacity 90 up, transmission capacity 32 up
- right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, reserve margins 2 up and 3 down
- 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
