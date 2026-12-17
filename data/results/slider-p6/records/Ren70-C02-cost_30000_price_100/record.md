### Ren70 C02 cost_30000_price_100

Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 30,000 $/kW before financing and its first-of-a-kind cost scaled to match; and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e.  
Expected cost: either

What changed:

- capital cost of large-scale nuclear × 3.12 [making something dearer]
- carbon price of 100 $/tCO2e on every tonne emitted [making something dearer]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- fossil share target removed [relaxing a limit]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 3.12 of the data's [forcing a build]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 15 up, hourly generation 525,600 up
- right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up
- 87,600 coefficients changed, in hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 15,467 $m a year
