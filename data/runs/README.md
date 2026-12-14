# Stored runs

Results of our own model runs that the public website shows. Each folder is one case of one workflow run in the ops repository, named `<workflow>-<run number>/<case>`, and holds the files that run uploaded:

- `results.csv`: the run's 2050 results in the same tables as CSIRO's published ones (`scripts/sem_results.py`), in two views: `csiro_reporting` (how SEM reports costs, the view CSIRO publishes) and `solved` (costs at the prices the solve used); `both` where they agree.
- `run-record.json`: model version, inputs, test case, solver and its settings, solve time and peak memory.

| Folder | What it is |
| --- | --- |
| `pyomo-sem-12/Ren70` | Renewable 70% base, sweep 1 batch A, linopy builder, HiGHS HiPO at 1e-4 |
| `pyomo-sem-12/Ren70-C19-build_cap` | C19: new wind and solar capped at 144 GW, against `pyomo-sem-12/Ren70` |
| `pyomo-sem-12/Ren70-C20-no_target` | C20: no fossil share target and no carbon price, against `pyomo-sem-12/Ren70` |
| `pyomo-sem-13/Ren70` | Renewable 70% base, the same way, for C06 |
| `pyomo-sem-14/Ren70-C06-mean_2h` | C06: 2-hour steps as the mean of each block's four half-hours, against `pyomo-sem-13/Ren70` |

To add a run: copy its `results.csv` and `run-record.json` here, add the case to `data/site/content.json` with its base run, and run `python3 scripts/build_site.py`.
