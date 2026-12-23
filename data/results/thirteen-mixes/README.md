# Our copy of the model against CSIRO's thirteen 2050 mixes

Our copy of CSIRO's model, run for each of the thirteen 2050 mixes in the GenCost 2026-27 consultation draft with CSIRO's own inputs, against the figures CSIRO published. `comparison.csv` has all 598 comparisons, 46 for each mix: the cost per MWh and its parts, the total yearly cost, capacity and generation by technology, and emissions.

| Mix | CSIRO, $ per MWh | Ours | Difference | CSIRO, $ million a year | Ours | Within the limits |
| --- | --- | --- | --- | --- | --- | --- |
| Fossil97 | 150.5 | 150.54 | +0.02% | 37,966 | 37,967 | 46 of 46 |
| Fossil95 | 149.0 | 148.99 | -0.01% | 37,575 | 37,576 | 46 of 46 |
| Fossil90 | 145.5 | 145.62 | +0.08% | 36,725 | 36,727 | 46 of 46 |
| Fossil80 | 140.1 | 140.17 | +0.05% | 35,355 | 35,353 | 46 of 46 |
| Fossil70 | 135.5 | 135.55 | +0.04% | 34,186 | 34,188 | 46 of 46 |
| Fossil60 | 131.4 | 131.48 | +0.06% | 33,161 | 33,162 | 46 of 46 |
| Even | 128.7 | 128.75 | +0.04% | 32,472 | 32,473 | 46 of 46 |
| Ren60 | 127.6 | 127.56 | -0.03% | 32,170 | 32,171 | 46 of 46 |
| Ren70 | 127.4 | 127.47 | +0.06% | 32,149 | 32,150 | 46 of 46 |
| Ren80 | 129.8 | 129.86 | +0.04% | 32,752 | 32,752 | 46 of 46 |
| Ren90 | 136.5 | 136.46 | -0.03% | 34,416 | 34,416 | 46 of 46 |
| Ren95 | 145.6 | 145.65 | +0.03% | 36,731 | 36,734 | 46 of 46 |
| Ren97 | 150.1 | 150.14 | +0.03% | 37,867 | 37,867 | 46 of 46 |

2026 dollars. `Ren70` is 70% renewables, `Fossil60` is 60% fossil fuels, and `Even` is half and half.

**What counts as within the limits** was fixed before the first run (`config/match-tolerances.json`): total costs within 0.5%; the parts of the cost, capacity, generation and emissions within 2%, or within a small fixed amount where the figure itself is small. The `allowed` column gives the limit for each row. CSIRO's figures are the rounded ones in its appendix tables.

**It isn't exact on every figure.** The cost per MWh is within 0.1% on all thirteen. Three of the 598 figures are more than 2% out: hydro in the 95% and 97% renewables mixes (3.0% and 2.6% lower than CSIRO's) and a very small amount of peaking gas in the 80% fossil mix. Several mixes cost almost the same, so two solvers can pick slightly different ones.

The runs were made on 13 and 14 December 2026, each solved to a tolerance of 1e-4. To make the table again from results in the same format: `python3 scripts/compare_results.py --results <results.csv>`. CSIRO's figures are in `data/targets/`.
