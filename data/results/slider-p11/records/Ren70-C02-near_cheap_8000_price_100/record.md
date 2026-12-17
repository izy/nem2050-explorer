### Ren70 C02 near_cheap_8000_price_100

Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 8,000 $/kW before financing and its first-of-a-kind cost scaled to match; everything new is paid off at 4% a year instead of 7%; gas costs 11.00 $/GJ instead of 13.39 $/GJ; interconnector and renewable zone transmission costs x0.85; solar, wind and battery build costs 50% of the way from CSIRO's to GenCost's Global NZE by 2050 values; every plant is paid off over 5 years longer than CSIRO's lives; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e.  
Expected cost: either

What changed:

- carbon price of 100 $/tCO2e on every tonne emitted [making something dearer]
- capital cost of large-scale nuclear, large-scale solar and onshore wind × 0.833 to 0.985 [making something cheaper]
- annual capital charge of 9 technologies × 0.565 to 0.655 [making something cheaper]
- storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.831 to 0.847 [making something cheaper]
- storage annual capital charge of 7 technologies × 0.542 to 0.659 [making something cheaper]
- fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.821 [making something cheaper]
- renewable zone transmission cost in 13 places × 0.85 [making something cheaper]
- interconnector cost in 32 places × 0.85 [making something cheaper]
- transmission annual capital charge × 0.607 [making something cheaper]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- fossil share target removed [relaxing a limit]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.833 of the data's [forcing a build]
- discount rate 7% → 4% [input]
- economic life changed for 13 technologies (combined-cycle gas 25 → 30 years; combined-cycle gas with CCS 25 → 30 years; large-scale nuclear 30 → 35 years; small modular nuclear 30 → 35 years; open-cycle gas 25 → 30 years; gas engines 25 → 30 years; …) [input]
- storage economic life changed for 7 technologies (2-hour batteries 20 → 25 years; 4-hour batteries 20 → 25 years; 8-hour batteries 20 → 25 years; 10-hour pumped hydro 40 → 45 years; 159-hour pumped hydro 40 → 45 years; 24-hour pumped hydro 40 → 45 years; …) [input]
- capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 195 down, hourly generation 459,900 up and 65,700 down, storage capacity 90 down, transmission capacity 32 down
- right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up
- 87,600 coefficients changed, in hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 3,348 $m a year
