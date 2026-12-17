### Ren70 C02 corner_cheap_6700

Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 6,700 $/kW before financing and its first-of-a-kind cost scaled to match; everything new is paid off at 3% a year instead of 7%; gas costs 9.34 $/GJ instead of 13.39 $/GJ; interconnector and renewable zone transmission costs x0.75; solar, wind and battery build costs 100% of the way from CSIRO's to GenCost's Global NZE by 2050 values; every plant is paid off over 10 years longer than CSIRO's lives.  
Expected cost: either

What changed:

- capital cost of large-scale nuclear, large-scale solar and onshore wind × 0.697 to 0.97 [making something cheaper]
- annual capital charge of 9 technologies × 0.431 to 0.527 [making something cheaper]
- storage capital cost of 2-hour batteries, 4-hour batteries and 8-hour batteries × 0.662 to 0.695 [making something cheaper]
- storage annual capital charge of 7 technologies × 0.412 to 0.52 [making something cheaper]
- fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [making something cheaper]
- renewable zone transmission cost in 13 places × 0.75 [making something cheaper]
- interconnector cost in 32 places × 0.75 [making something cheaper]
- transmission annual capital charge × 0.497 [making something cheaper]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 0.697 of the data's [forcing a build]
- discount rate 7% → 3% [input]
- economic life changed for 13 technologies (combined-cycle gas 25 → 35 years; combined-cycle gas with CCS 25 → 35 years; large-scale nuclear 30 → 40 years; small modular nuclear 30 → 40 years; open-cycle gas 25 → 35 years; gas engines 25 → 35 years; …) [input]
- storage economic life changed for 7 technologies (2-hour batteries 20 → 30 years; 4-hour batteries 20 → 30 years; 8-hour batteries 20 → 30 years; 10-hour pumped hydro 40 → 50 years; 159-hour pumped hydro 40 → 50 years; 24-hour pumped hydro 40 → 50 years; …) [input]
- capital cost of fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]

Built model against the base:

- costs changed: generating capacity 195 down, hourly generation 262,800 down, storage capacity 90 down, transmission capacity 32 down
- right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up
- 87,600 coefficients changed, in hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 2,433 $m a year
