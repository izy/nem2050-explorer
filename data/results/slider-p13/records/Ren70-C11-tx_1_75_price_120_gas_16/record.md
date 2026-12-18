### Ren70 C11 tx_1_75_price_120_gas_16

Label: Interconnector and renewable zone transmission costs x1.75; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 120 $ a tonne of CO2e; gas costs 16.00 $/GJ instead of 13.39 $/GJ.  
Expected cost: either

What changed:

- fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.19 [making something dearer]
- renewable zone transmission cost in 13 places × 1.75 [making something dearer]
- interconnector cost in 32 places × 1.75 [making something dearer]
- carbon price of 120 $/tCO2e on every tonne emitted [making something dearer]
- fossil share target removed [relaxing a limit]
- fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 52 up, hourly generation 525,600 up, transmission capacity 32 up
