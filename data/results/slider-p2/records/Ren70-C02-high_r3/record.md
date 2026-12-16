### Ren70 C02 high_r3

Label: Nuclear allowed, and the first three nuclear projects built, with large-scale nuclear at 24,000 $/kW and its first-of-a-kind cost scaled to match; everything new is paid off at 3% a year instead of 7%.  
Expected cost: either

What changed:

- capital cost of large-scale nuclear × 2.5 [making something dearer]
- annual capital charge of 9 technologies × 0.509 to 0.644 [making something cheaper]
- storage annual capital charge of 7 technologies × 0.459 to 0.685 [making something cheaper]
- transmission annual capital charge × 0.497 [making something cheaper]
- large-scale nuclear and small modular nuclear allowed in 20 places [adding an option]
- 3 first-of-a-kind large-scale nuclear and small modular nuclear projects forced to build (2,600 MW in CNSW, CSA, SEV); their first-of-a-kind cost × 2.5 of the data's [forcing a build]
- discount rate 7% → 3% [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]

Built model against the base:

- costs changed: generating capacity 15 up and 180 down, storage capacity 90 down, transmission capacity 32 down
- right-hand sides changed: annual capacity factor limits 3 up, hourly output limits 13,140 up, hourly minimum output rows 13,140 down, reserve margins 3 up
- 87,600 coefficients changed, in hourly output limits (87,600 rows)
- fixed cost in the objective 0 → 6,771 $m a year
