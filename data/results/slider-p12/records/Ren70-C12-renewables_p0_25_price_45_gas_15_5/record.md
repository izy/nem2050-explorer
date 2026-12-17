### Ren70 C12 renewables_p0_25_price_45_gas_15_5

Label: Solar, wind and battery build costs 25% of the way from CSIRO's to GenCost's Current policies values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 45 $ a tonne of CO2e; gas costs 15.50 $/GJ instead of 13.39 $/GJ.  
Expected cost: either

What changed:

- capital cost of large-scale solar and onshore wind × 1.02 to 1.04 [making something dearer]
- storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 1.03 to 1.04 [making something dearer]
- fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.16 [making something dearer]
- carbon price of 45 $/tCO2e on every tonne emitted [making something dearer]
- fossil share target removed [relaxing a limit]
- capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 60 up, hourly generation 525,600 up, storage capacity 45 up
