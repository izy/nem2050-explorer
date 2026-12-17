### Ren70 C11 tx_0_75_renewables_m0_5_price_55_gas_14

Label: Interconnector and renewable zone transmission costs x0.75; solar, wind and battery build costs 50% of the way from CSIRO's to GenCost's Global NZE by 2050 values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 55 $ a tonne of CO2e; gas costs 14.00 $/GJ instead of 13.39 $/GJ.  
Expected cost: either

What changed:

- fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.05 [making something dearer]
- carbon price of 55 $/tCO2e on every tonne emitted [making something dearer]
- capital cost of large-scale solar and onshore wind × 0.925 to 0.985 [making something cheaper]
- storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [making something cheaper]
- renewable zone transmission cost in 13 places × 0.75 [making something cheaper]
- interconnector cost in 32 places × 0.75 [making something cheaper]
- fossil share target removed [relaxing a limit]
- capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 60 down, hourly generation 525,600 up, storage capacity 45 down, transmission capacity 32 down
