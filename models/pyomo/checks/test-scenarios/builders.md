# linopy and Pyomo LPs compared (Ren70)

`scripts/compare_lp.py` row by row and column by column, by name (rtol 1e-9).

| Test | Case | Same LP | Rows | Columns | Non-zeros |
| --- | --- | --- | --- | --- | --- |
| C20 | high | yes | 4993626 | 3351210 | 13411094 |
| C20 | intensity | yes | 4993627 | 3351210 | 13936694 |
| C18 | unserved_energy | yes | 4993633 | 3416910 | 14330894 |
| C13 | supply_cap | yes | 4993629 | 3351210 | 14462294 |
| C17 | phes159 | yes | 4993627 | 3351210 | 14199493 |
| C15 | v2g | yes | 4993628 | 3351210 | 14199494 |
| C06 | mean_2h | yes | 4993628 | 3351210 | 14203669 |
| C10 | low | yes | 4835948 | 3351210 | 13954214 |
| C19 | build_cap | yes | 4993629 | 3351210 | 14199554 |
| T4 check: weather years 2011 and 2011, 4-hour steps | - | yes | 4993778 | 3351210 | 14199305 |

C06 low (hourly) was not compared this way: the two LP files (2.0 GB and 0.9 GB) need more memory than the 15 GB machine had. Its Pyomo build was checked instead with `scripts/check_test_scenarios.py --builder pyomo` (see dry-run-pyomo-c06.md).
