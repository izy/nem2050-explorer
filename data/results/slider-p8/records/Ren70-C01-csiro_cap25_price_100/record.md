### Ren70 C01 csiro_cap25_price_100

Label: Nuclear allowed, and the first three nuclear projects built at CSIRO's first-of-a-kind premiums (120%, 60%, small modular 92%); nothing is paid off over more than 25 years; a carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 100 $ a tonne of CO2e.  
Expected cost: either

What changed:

- annual capital charge of black coal, large-scale nuclear, large-scale solar and small modular nuclear × 1.06 [making something dearer]
- storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 1.14 [making something dearer]
- carbon price of 100 $/tCO2e on every tonne emitted [making something dearer]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- fossil share target removed [relaxing a limit]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV) [forcing a build]
- economic life changed for 7 technologies (large-scale nuclear 30 → 25 years; small modular nuclear 30 → 25 years; large-scale solar 30 → 25 years; black coal 30 → 25 years; black coal with CCS 30 → 25 years; fixed offshore wind 30 → 25 years; …) [input]
- storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 25 years; 159-hour pumped hydro 40 → 25 years; 24-hour pumped hydro 40 → 25 years; 48-hour pumped hydro 40 → 25 years) [input]
- annual capital charge of black coal with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210
- rows removed: fossil share ceiling 1, fossil share floor 1
- costs changed: generating capacity 105 up, hourly generation 525,600 up, storage capacity 45 up
- right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up
- 87,600 coefficients changed, in hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 6,575 $m a year
