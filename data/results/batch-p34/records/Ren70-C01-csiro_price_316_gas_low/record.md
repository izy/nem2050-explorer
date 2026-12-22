### Ren70 C01 csiro_price_316_gas_low

Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); and a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e; gas costs 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price).  
Expected cost: either

What changed:

- carbon price of 316 $/tCO2e on every tonne emitted [making something dearer]
- fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [making something cheaper]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- fossil share target removed [relaxing a limit]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: hourly generation 459,900 up and 65,700 down
- right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up
- 87,600 coefficients changed, in hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 6,207 $m a year
