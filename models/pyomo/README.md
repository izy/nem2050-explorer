# SEM 2050 model for GenCost 2026-27, in Pyomo

This folder holds a Pyomo version of CSIRO's Simple Electricity Model (SEM) as it ran for the GenCost 2026-27 consultation draft. CSIRO published the 2026-27 model in GAMS only. We started from CSIRO's July 2026 Pyomo code for the 2025-26 model and applied the 2026-27 changes. Where CSIRO's 2026-27 user guide and its GAMS code differ, we follow the GAMS code, because our GAMS reference runs used it. Each such difference is in the [assumptions register](../../docs/assumptions-register.md).

The first commit of this folder is CSIRO's four Pyomo files, unchanged, so `git log -p models/pyomo` shows every change we made.

## Check against the GAMS model

For Renewable 70%, the linear program this code builds is the same as the one CSIRO's GAMS code gives HiGHS in the reference runs. `scripts/compare_lp.py` compared it with the MPS file from ops run 48958336756 (GAMS 55.1.0, objective scaled by 1/1e3), row by row and column by column, by name. Results, 12 December 2026:

| | GAMS | Pyomo |
| --- | --- | --- |
| Rows | 4,993,628 | 4,993,628 |
| Columns | 3,351,210 | 3,351,210 |
| Non-zero coefficients | 14,199,494 | 14,199,494 |
| Rows, columns, coefficients, costs, bounds that differ (rtol 1e-9) | | 0 |

The GAMS count of 4,993,629 rows and 3,351,211 columns includes the objective row and the objective variable `TotalCost`, which HiGHS receives as costs.

The only naming difference is `ConStoNetSOC`. CSIRO's Pyomo code indexes it by storage and region. GAMS indexes it by storage, region and period, with only period 4380 generated. The comparison adds `,4380` to our names.

## Run one scenario

```
scripts/build_gdx.sh /opt/gdx                 # gdxdump, from GAMS-dev/gdx (MIT), pinned commit
PATH=/opt/gdx:$PATH LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libjemalloc.so.2 \
  python3 models/pyomo/run_sem.py \
    --gdx data/sem/raw/v5/GenCost2026-27_Model/2050Model_GenCost20261208/Data/DataUpLoad2050.gdx \
    --scenario Ren70 --out runs/output/pyomo-Ren70
```

Scenarios: `Fossil97`, `Fossil95`, `Fossil90`, `Fossil80`, `Fossil70`, `Fossil60`, `Even`, `Ren60`, `Ren70`, `Ren80`, `Ren90`, `Ren95`, `Ren97`.

The run writes `run-record.json`, which records the model commit, the input file's SHA-256, package versions, HiGHS options, each stage's time and peak memory, `solve_seconds` and `peak_mem_mb`. It also writes the GAMS-style report dumps, `results.csv` from `scripts/sem_results.py`, and `comparison*.csv` and `comparison*.md` from `scripts/compare_results.py` with `config/match-tolerances.json`. Add `--keep-lp` to keep the LP file for `scripts/compare_lp.py`, or `--build-only` to stop after writing it.

HiGHS defaults are the settings that passed in the GAMS reference runs: HiPO, no crossover, `ipm_optimality_tolerance` 1e-4, `presolve_rule_off` 4096, one thread, `hipo_block_size` 128. Change them with `--highs name=value`. HiPO is not in the plain `highspy` wheel. It needs `highspy-extras` (Apache-2.0 and BSD-3-Clause), which `requirements.txt` pins.

Input files are read only with `gdxdump` from GAMS's open-source GDX library ([GAMS-dev/gdx](https://github.com/GAMS-dev/gdx), MIT licence), at commit `ed834e7e3829df7d38bf31394a0d70fc9463bb9f` (5 December 2026). No GAMS installation or licence is needed.

## Changes from CSIRO's July 2026 Pyomo code

Each change is marked `nem2050 change <id>` in the code where it is made. Line numbers refer to `SEModel2050GenCost.gms` in SEM version 5.

### Model (from the 2026-27 GAMS code)

| Id | Change | GAMS lines |
| --- | --- | --- |
| M1 | Thirteen scenarios, `Fossil97` to `Ren97`, with fossil shares 0.97 to 0.03, in place of the four technology scenarios. `SF` holds the ten from `Fossil97` to `Ren80`. | 38-39, 246-258 |
| M2 | Two transmission loss factors in the demand balance: `HomeElecTxLossFactor` on demand, `ImportElecTxLossFactor` on imports, in place of `ElecTxLossFactor`. | 319 |
| M3 | `ConMaxEmisIntensity` leaves the model. `ConMaxFossil` and `ConMinFossil` hold fossil generation within the scenario's share ± 0.001 of demand plus exports less imports. Both use `HomeElecTxLossFactor`, as the code does. | 363-368, 391-393, 422-423 |
| M4 | In every scenario, CCS and nuclear are not allowed (`FuelAllowed_int` 0, so they leave `AllowFuelMap`), offshore wind has no capacity limit above 0, and no first-of-a-kind projects are placed. | 232-238 |
| M5 | `ConHydroStateOfChargeBalance` keeps its last-period row, with the next period's state of charge dropped, as GAMS generates it. CSIRO's July 2026 Pyomo code skipped that row; its GAMS code also has it. | 345 |
| M6 | `ConTxSymmetry` has no row for a region paired with itself. That row is empty, and GAMS leaves it out. | 353 |
| M7 | Customer batteries (`CustBattElecStoTech`) are the 2-hour and 4-hour batteries, in place of 2-hour and 8-hour. | 22 |

### Data

| Id | Change | Source |
| --- | --- | --- |
| D1 | Annual fleet capacity factor caps: `MaxAvailability` 0.64 for `USCBlack` and 0.47 for `CCGTgas`. | GAMS lines 218-219 |
| D2 | Black coal at 4.4 $/GJ in the ten `SF` scenarios. The user guide says $4/GJ (register A1). | GAMS line 261 |
| D3 | Inputs come from the 2026-27 `DataUpLoad2050.gdx`, the file the GAMS model loads, in place of the July 2026 pickle (2025-26 inputs). | SEM v5 |

### Solver

| Id | Change | Why |
| --- | --- | --- |
| S1 | The objective is divided by 1,000 (`--obj-scale`), as patch P6 does in the GAMS reference runs. Equations are unchanged, and reported costs are in dollars. | Keeps the costs HiPO sees small; on Ren70 it saved about 10 iterations, and 1e6 overshot |
| S2 | HiGHS (HiPO) in place of Gurobi's barrier, with the options above. | Free solver; no licence for anyone re-running results |

### Engineering (no effect on the linear program)

| Id | Change |
| --- | --- |
| E1 | No GAMS or Gurobi imports, no Windows paths. |
| E2 | Only the chosen weather year's traces go to the DataPortal, not all fifteen. |
| E3 | `TxAllowedSet` and `StoAllowedSet` are passed as data rather than deleted and redeclared. |
| E4 | The report is a port of the 2026-27 GAMS report (`report.py`), in place of CSIRO's Pyomo reporting loop and Excel export. It writes the symbols `scripts/sem_results.py` reads. |
| E5 | `run_sem.py` writes the instance as an LP file and frees Pyomo before HiGHS reads it, so peak memory is the larger of the two, not their sum. |
| E6 | The script is split into functions with a command line, one scenario per run. Variables are no longer set to 0 before the solve; the interior point method does not use a starting point. |

## Attribution

Graham, Paul; Foster, James; Mediwaththe, Chathurika; Green, David; & Brinsmead, Thomas (2025): Simple Electricity Model. v5. CSIRO. Data Collection. https://doi.org/10.25919/kqv8-7m04. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changed as listed above. This project is not affiliated with or endorsed by CSIRO.
