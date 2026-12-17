### Ren70 C02 cost_15000_tx_1_5_renewables_m0_5_price_100

Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 15,000 $/kW before financing and its first-of-a-kind cost scaled to match; interconnector and renewable zone transmission costs x1.5; solar, wind and battery build costs halfway from CSIRO's to GenCost's Global NZE by 2050 values; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e.  
Expected cost: either

What changed:

- renewable zone transmission cost in 13 places × 1.5 [making something dearer]
- interconnector cost in 32 places × 1.5 [making something dearer]
- carbon price of 100 $/tCO2e on every tonne emitted [making something dearer]
- storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [making something cheaper]
- capital cost of large-scale nuclear, large-scale solar and onshore wind × 0.925 to 1.56 [mixed cost changes]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- fossil share target removed [relaxing a limit]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 1.56 of the data's [forcing a build]
- capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 54 up and 21 down, hourly generation 525,600 up, storage capacity 45 down, transmission capacity 32 up
- right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up
- 87,600 coefficients changed, in hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 8,656 $m a year
