# Match targets

`gencost-2026-27-draft-slcoe.csv` holds CSIRO's published 2050 results for the thirteen GenCost 2026-27 scenarios: 1,027 numbers in five tables.

| Table | Unit | Items |
| --- | --- | --- |
| `annual_cost` | 2026 $m | 12 cost components and Total |
| `average_cost` | 2026 $/MWh | the same components and Total (the SLCOE) |
| `capacity` | GW | Hydro, 13 generation technologies, Storage, 7 storage durations, Total |
| `generation` | GWh | Hydro, 13 generation technologies, Total |
| `emissions` | MtCO2e | Hydro, 13 generation technologies, Total |

Scenarios are named as the SEM model names them: `Fossil97`, `Fossil95`, `Fossil90`, `Fossil80`, `Fossil70`, `Fossil60`, `Even`, `Ren60`, `Ren70`, `Ren80`, `Ren90`, `Ren95`, `Ren97`.

## Source

Sheet "SLCOE Summary Results" of `GenCost2026-27ConsultationDraftApxTables_20261124.xlsx` (SHA-256 `55826c41abe3ffd661baaec8b915e0b2f6681436f8c75ca20660199020164794`), retrieved 12 December 2026 from the GenCost project data collection, version published 7 December 2026.

Rebuild the CSV with:

```
python3 scripts/extract_gencost_targets.py GenCost2026-27ConsultationDraftApxTables_20261124.xlsx data/targets/gencost-2026-27-draft-slcoe.csv
```

Graham, Paul; Hayward, Jenny; Foster, James; & Havas, Lisa (2020): GenCost project data. v20. CSIRO. Data Collection. https://doi.org/10.25919/hzm1-sj46. © CSIRO, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The numbers are unchanged; only the layout is changed (one row per number).

## How a run is matched

1. `scripts/sem_results.py` turns a run's reported symbols into rows in the same tables.
2. `scripts/compare_results.py` compares them with the targets under the rules in [`config/match-tolerances.json`](../../config/match-tolerances.json).
3. A solution that comes from another solver (for example GPU PDLP) must also balance supply and demand. `scripts/check_feasibility.py` reads the solution's residuals in the LP's own units, which come from the ops repository's `residuals.py`. It fails the solution if any hourly balance row misses by more than the `feasibility` threshold in the same config file, set at 1 MW. Storage, annual limits, other rows and variable bounds are reported but don't decide. If no residual row matches the hourly balance group, for example because equation names changed or the solution has none, the gate fails and says so, because it checked nothing. Passing the 46 checks alone is not enough: on 12 December 2026, GPU solutions of Renewable 70% at 1e-4 passed all 46 checks while missing hourly balances by up to 242 MW.

The published tables do not split emissions by technology in the model's report, so only total emissions are compared. Storage by duration is compared but does not decide the match, because the model can meet the same need with different storage durations at almost the same cost.

## What we assumed

These come from reading CSIRO's published files and model code. We have not asked CSIRO about them.

- **Coal price in the cost report.** `SEModel2050GenCost.gms` solves the ten scenarios from `Fossil97` to `Ren80` with black coal at 4.4 $/GJ (line 261), but works out its cost report after the scenario loop, when the fuel price is the one the last scenario (`Ren97`) used: the default 3.69 $/GJ in `DataUpLoad2050.gdx`. The published fuel cost for Fossil 97% (13,486 $m) matches 3.69 $/GJ exactly. We match against the published numbers (`view: csiro_reporting`) and also keep the costs as solved (`view: solved`). As solved, average costs are higher by 0.35% (Renewable 80%) to 2.6% (Fossil 97%, 154.4 rather than 150.5 $/MWh). CSIRO's 2026-27 user guide gives the black coal price as $4/GJ.

  Checked for all ten scenarios in `SF` (12 December 2026). We rebuilt each scenario's published fuel cost from its published generation and capacity by technology, using the fuel prices, efficiencies and fuel connection costs in `DataUpLoad2050.gdx`. Pricing black coal at 3.69 $/GJ reproduces every published figure within 0.01%. Pricing it at 4.4 $/GJ would give fuel costs 1.9% (Renewable 80%) to 7.9% (Fossil 80%) higher. The three scenarios outside `SF` burn no coal, and they match either way.

  | Scenario | Published fuel cost ($m) | At 3.69 $/GJ | At 4.4 $/GJ |
  | --- | --- | --- | --- |
  | Fossil 97% | 13,486 | 13,486 | 14,479 |
  | Fossil 95% | 13,084 | 13,084 | 14,068 |
  | Fossil 90% | 12,302 | 12,302 | 13,242 |
  | Fossil 80% | 10,792 | 10,791 | 11,639 |
  | Fossil 70% | 9,737 | 9,737 | 10,457 |
  | Fossil 60% | 8,636 | 8,636 | 9,236 |
  | Even mix | 7,757 | 7,757 | 8,263 |
  | Renewable 60% | 6,981 | 6,981 | 7,386 |
  | Renewable 70% | 6,148 | 6,148 | 6,446 |
  | Renewable 80% | 6,014 | 6,014 | 6,127 |
- **Weather year.** The model sets weather year 2011 in code, although its data hold fifteen weather years (2011 to 2025). We use 2011.
