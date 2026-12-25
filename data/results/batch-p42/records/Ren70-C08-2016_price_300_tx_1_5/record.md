### Ren70 C08 2016_price_300_tx_1_5

Label: Weather year 2016 instead of 2011; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 300 $ a tonne of CO2e; interconnector and renewable zone transmission costs x1.5.  
Expected cost: either

What changed:

- renewable zone transmission cost in 13 places × 1.5 [making something dearer]
- interconnector cost in 32 places × 1.5 [making something dearer]
- carbon price of 300 $/tCO2e on every tonne emitted [making something dearer]
- fossil share target removed [relaxing a limit]
- weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [structural; swapping data]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
- right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, reserve margins 1 up and 4 down
- 111,905 coefficients changed, in wind and solar output rows (109,323 rows)
