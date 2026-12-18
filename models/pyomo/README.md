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

### Solve, Renewable 70%

We solved the Pyomo LP with HiGHS 1.16.1 (`highspy` with `highspy-extras`) and compared it with GAMS reference run 20 (ops run 20: GAMS 55.1.0 with its own HiGHS, HiPO, `ipm_optimality_tolerance` 1e-4, objective scaled by 1/1e3, `presolve_rule_off` 4096). Records are in [`checks/Ren70/`](checks/Ren70/).

| | GAMS run 20 | Pyomo |
| --- | --- | --- |
| Machine | Home NUC container, 6 threads | Cloud container, 4 cores (Xeon 2.3 GHz), 4 threads |
| Status | Optimal | Optimal |
| Objective (scaled) | 32,447,766.166 | 32,447,802.908 (+1.1 parts per million) |
| HiPO iterations | 163 | 160 |
| Solve time | 1,355 s | 2,551 s |
| CSIRO match, `csiro_reporting` view | 46 of 46 pass | 46 of 46 pass |
| CSIRO match, `solved` view | 43 of 46 pass | 43 of 46 pass |
| Average cost, as CSIRO reports it | 127.47 $/MWh | 127.47 $/MWh |

The `solved` view prices coal at the 4.4 $/GJ used in the solve (assumptions register A1), which puts annual cost 0.9% above CSIRO's published figure; both runs fail the same three cost rows there.

`scripts/compare_runs.py` compares the two runs' `results.csv` row by row ([`compare-with-run20.md`](checks/Ren70/compare-with-run20.md)). 120 of 130 rows agree within 1e-4 relative. The ten that differ are five rows, each in both views: generation from CCGT (1.66 against 1.97 GWh a year), reciprocating gas (1.01 against 1.10 GWh) and reciprocating hydrogen (0.081 against 0.085 GWh), all near zero; hydro generation (17,504.6 against 17,500.7 GWh, 0.02%); and 4-hour battery capacity (1.9266 against 1.9281 GW, 0.08%). Total cost, capacity, generation and emissions agree within 1e-4. Both solves stop at an interior point with no crossover, so small splits between near-equal options can differ.

Peak memory: building the instance 4.1 GB, writing the LP 5.5 GB (155 s, 988 MB file), solving 7.5 GB.

A one-thread solve of the same LP (the default below) followed run 20's iterates closely for 54 iterations (gap 0.151 against run 20's 0.129), then HiPO stopped and HiGHS restarted with IPX, whose one-thread basis factorisations took two to three minutes each. We stopped it after 38 minutes ([`highs-1thread-stopped.log`](checks/Ren70/highs-1thread-stopped.log)). The log does not say why HiPO stopped; the four-thread run, with `log_dev_level` 1, did not stop. Until that is understood, solve with `--highs threads=4` or more.

## Run one scenario

```
scripts/build_gdx.sh /opt/gdx                 # gdxdump, from GAMS-dev/gdx (MIT), pinned commit
PATH=/opt/gdx:$PATH LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libjemalloc.so.2 \
  python3 models/pyomo/run_sem.py \
    --gdx data/sem/raw/v5/GenCost2026-27_Model/2050Model_GenCost20261208/Data/DataUpLoad2050.gdx \
    --scenario Ren70 --out runs/output/pyomo-Ren70
```

Scenarios: `Fossil97`, `Fossil95`, `Fossil90`, `Fossil80`, `Fossil70`, `Fossil60`, `Even`, `Ren60`, `Ren70`, `Ren80`, `Ren90`, `Ren95`, `Ren97`.

The run writes `run-record.json`, which records the model commit, the input file's SHA-256, package versions, HiGHS options, each stage's time and peak memory, `solve_seconds` and `peak_mem_mb`. It also writes the GAMS-style report dumps, `results.csv` from `scripts/sem_results.py`, `quantities.csv` beside it (capacity, storage power and energy, and annual generation by technology and region, and transmission by link, existing plus built and built alone; units in the column names, no costs; `report.quantities`), and `comparison*.csv` and `comparison*.md` from `scripts/compare_results.py` with `config/match-tolerances.json`. Add `--keep-lp` to keep the LP file for `scripts/compare_lp.py`, or `--build-only` to stop after writing it.

`--highs-binary <path>` solves the LP with a separate HiGHS executable instead of highspy: for example, a build of the same HiGHS release with one documented change, such as HiPO's `kMaxBadIter`. The options go in through an options file and the solution comes back through HiGHS's raw solution file, matched to the model by column name. The run record keeps the binary's path, SHA-256 and version, and with `--highs-build <json>` the build's description too (tag, commit, patch). If run_sem.py is killed, the solver dies with it.

`--warm-start <warm.npz>` (with `--stage solve --solver cuopt`) starts PDLP from an earlier solve's primal and dual values of the same arrays. Every cuOpt `--stage solve` now writes `warm.npz` (primal `x` and dual `y`) next to `solution.npy` for this. The file's sizes must match the arrays' columns and rows, or the run stops. cuOpt's PSLP presolve maps the values into the presolved problem. The run record keeps the file's name, SHA-256 and sizes under `solver.warm_start`.

HiGHS defaults are the settings that passed in the GAMS reference runs (HiPO, no crossover, `ipm_optimality_tolerance` 1e-4, `presolve_rule_off` 4096, `hipo_block_size` 128), with one thread, as planned for running many scenarios side by side. Run 20 used six threads, and a one-thread solve of Ren70 has not yet finished with HiPO (see above), so add `--highs threads=4` for now. Change them with `--highs name=value`. HiPO is not in the plain `highspy` wheel. It needs `highspy-extras` (Apache-2.0 and BSD-3-Clause), which `requirements.txt` pins.

### A both-ways test case

```
python3 models/pyomo/run_sem.py --gdx <DataUpLoad2050.gdx> --scenario Ren70 --test C05 --case low --out runs/output/pyomo-Ren70-C05-low
```

`--test` and `--case` pick a case from [`data/assumptions/test-scenarios.json`](../../data/assumptions/test-scenarios.json) (`--tests-file` for another file). `overrides.py` applies it to the scenario's inputs after the scenario's own assignments; the run refuses a case that still needs a model change. A C06 case (`traces`) needs its trace file, built once with `python3 scripts/build_traces.py --data <SEM v5 data-preparation Data folder> --weather-year 2011 --step 1 0.5 --check <DataUpLoad2050.gdx>`; it is looked for in `NEM_TRACES`, else `build/traces`, and the run record keeps its name and SHA-256 under `test.traces_log`. The run record keeps the case, the file's SHA-256 and how many values each change set, under `test`. For a case that changes fuel prices, read the `solved` view of `results.csv`: the `csiro_reporting` view re-prices coal from the unchanged data. The cases are listed in the [assumptions register](../../docs/assumptions-register.md#run-ready-test-cases), and `scripts/check_test_scenarios.py` dry-runs them without solving ([`checks/test-scenarios/`](checks/test-scenarios/)).

### The split formulation, for the sweeps

```
python3 models/pyomo/run_sem.py --gdx <DataUpLoad2050.gdx> --scenario Ren70 --test C19 --case build_cap \
    --split-dense 60 --highs-binary <highs> --out runs/output/linopy-Ren70-C19-build_cap
```

`--split-dense 60` writes the split formulation of the linopy LP ([`speed_variants.py`](../linopy/speed_variants.py), the speed thread's exact reformulation): each of the 287 dense columns gets a copy per 60-period block, tied to it by a row, and each of the 137 dense rows a partial sum per block and sign. On Renewable 70% that is 5,024,580 rows and 3,382,162 columns against 4,993,628 and 3,351,210, and the largest row goes from 394,200 entries to 5,401. The file is MPS, the original columns keep their `x<label>` names, and the results read back as usual; the run record gives the split's sizes under `formulation`. `--split-threshold` (default 1000) sets how many entries make a row or column dense. With a test case it splits the case's own LP.

[`scripts/check_split.py`](../../scripts/check_split.py) builds a case's linopy LP, splits it, undoes the split and checks the result is the linopy LP entry for entry, with the same costs, bounds and offset, and that every added column and row is a block copy with its link row or a partial sum with its defining row ([`checks/split/`](checks/split/)). [`data/sweeps/sweep-1.json`](../../data/sweeps/sweep-1.json) sets the order in which the run-ready cases are solved, and `scripts/sweep.py` lists a batch's cases.

### In memory: no LP file (cuOpt on a GPU, or HiGHS)

`--solver cuopt` and `--solver highs-mem` skip the LP file. `standard_form.py` compiles the Pyomo instance to sparse arrays with Pyomo's `LinearStandardFormCompiler` (constraint matrix, objective, row and column bounds, and each row's and column's name in GAMS's form), and the solver takes the arrays through its own API: cuOpt's `DataModel` (`cuopt_solve.py`) or HiGHS's `passModel`. For Renewable 70% the arrays are identical to the GAMS LP: written out once only for the check, `scripts/compare_lp.py` found every coefficient, cost, bound and right-hand side equal at rtol 1e-9 (4,993,628 rows, 3,351,210 columns, 14,199,494 non-zeros). Compiling took 75 s on a 2.3 GHz Xeon, against 155 s to write the LP file, and peak memory with the instance and arrays together was 9.6 GB.

On the same arrays, the run then computes every row's and column's violation of its bounds (`standard_form.residuals`, the layout of the ops repository's `gpu/residuals.py`) and runs the feasibility gate (`scripts/check_feasibility.py`), before the report and the 46 checks. The record adds `build_seconds` (instance plus arrays), `total_seconds` and the gate's verdict.

```
pip install -r requirements-gpu.txt          # Pyomo, SciPy and cuOpt 26.10 with its RAPIDS family; CUDA 12 GPU
python3 models/pyomo/run_sem.py --gdx <DataUpLoad2050.gdx> --scenario Ren70 --out runs/output/cuopt-Ren70 \
    --solver cuopt --tol 1e-6 [--cuopt-method pdlp|barrier|concurrent|dual-simplex] [--cuopt name=value]
```

**Ren70 on an H100, 12 December 2026** (ops `gpu-pyomo-cuopt` run 49027579192, commit `f94d4a4`, cuOpt 26.10.1 PDLP, relative tolerances 1e-6; records in [`checks/Ren70-cuopt/`](checks/Ren70-cuopt/)):

| | |
| --- | --- |
| Build (instance 55 s, arrays 79 s) | 134 s |
| Solve (PDLP, 615,800 iterations) | 161 s |
| Total in the container, inputs to the last check | 321 s |
| Peak memory (host) | 12.1 GB |
| Cost at Modal list prices (2 cores, 16 GiB, H100) | US$0.40 |
| Objective (scaled) | 32,447,231.762, 1.6e-5 below GAMS run 20 (HiPO at 1e-4, gap 1.9e-5) |
| Feasibility gate | passes: largest hourly balance miss 0.05 MW (limit 1 MW) |
| 46 checks, `csiro_reporting` view | 46 pass; average cost 127.47 $/MWh as in run 20 |

Against run 20 row by row, total cost, capacity and emissions agree within 1e-4; total generation is 0.02% lower (hydro 0.3% lower), battery capacity by duration differs by up to 2.7%, and near-zero gas generation is lower. Both are solutions within their tolerances of an LP with many near-equal options.

`--tol` sets cuOpt's relative primal, dual and gap tolerances; the absolute ones keep cuOpt's defaults unless set with `--cuopt`. `requirements-gpu.txt` is separate from `requirements.txt` because cuOpt's RAPIDS packages need pandas below 3.1, and nothing on this path uses pandas. The ops repository's `gpu-pyomo-cuopt` workflow runs this on a rented GPU.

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

### Tests (off unless asked for)

| Id | Change |
| --- | --- |
| T1 | `scenario_param_data` and `create_scenario_instance` take an optional test case (`overrides.py`), applied after the scenario's own data; `run_sem.py --test --case` passes it. With no case the model is unchanged. |
| T2 | `create_scenario_instance` applies a case's `model` options (`extensions.py`): fossil share target off, carbon price, the 2025-26 emissions intensity limit, an annual gas generation cap, unserved energy, named constraints off, links inside each state unlimited and lossless (C10), a cap on total new capacity of chosen technologies (C19). The linopy builder, now the production builder, has the same options (`sem_linopy.apply_model_options`) and writes the same LP for each (`scripts/compare_builders.py`). None run without a case: `scripts/check_default_lp.py` found each builder's default LP byte for byte unchanged for Ren70, Fossil97 and Ren97. |
| T3 | The period set `h` is 1 .. 8760/dt, built from the scalar data, and the rules use the set's last period where they had 4380, so with SEM's dt of 2 nothing changes. A case's `traces` entry (`traces.py`) sets dt to 1 or 0.5 hours, or keeps 2 with period means, and reads demand, wind, solar and hydro traces from a file that `scripts/build_traces.py` builds from CSIRO's half-hourly source data; the 2-hour build reproduces `DataUpLoad2050.gdx`. The linopy builder takes the period set the same way. `scripts/check_default_lp.py` found both builders' default LPs byte for byte unchanged for Ren70, Fossil97 and Ren97. |
| T4 | A case's `weather_years` (`multiyear.py`) builds one system operated through several weather years: their periods laid end to end, storage and hydro not carried between years, the storage end-of-year rule, hydro start and annual fleet cap per year (new `...Year` rows), and operating costs as the mean over the years. The rules test each year's last period (`hYearEnd`, which is {4380} for one year), so with one year the LP is unchanged; `scripts/check_default_lp.py` found both builders' default LPs byte for byte unchanged. `report.py` reports annual figures as the mean over the years. |
| T6 | A case's `demand` entry (`demand.py`) replaces the weather year's `DdProf2050` and `PeakDemandW` with AEMO's 2026 ISP demand for the named scenario, read from a file `scripts/build_demand.py` writes from AEMO's sub-regional traces (operational demand, POE50, 2049-50, each 2-hour period's last half-hour as SEM samples), its SHA-256 checked against its manifest. 2-hour steps only. For test C14. |
| T7 | A case's `pathway` entry (`pathway.py`, test C19's 2035 step) puts CSIRO's own 2035 costs in place of 2050's, adds today's power stations still open in 2034-35 (AEMO's 2025 IASR) as existing capacity, puts brown coal in the coal-with-carbon-capture slot (not buildable in any Renewable 70% run) with its own figures and no capture, scales customer batteries to 2035 by AEMO's forecast growth and nets the existing wind and solar off the zone limits, from `data/pathway/pathway-2035.json.gz` (`scripts/build_pathway.py`), its SHA-256 checked against its manifest. A `traces` entry with `"year": 2035` gives CSIRO's 2035 traces, and the `model` option `fossil_share` now also takes a share from 0 to 1 for the band's centre (CSIRO's ±0.001 kept). With no case nothing changes. The 2050 step, `{"year": 2050, "after": <2035 case>}`, keeps CSIRO's 2050 data and adds today's plants still open in 2049-50 and everything the 2035 case built (`data/pathway/carry-<case>.json`, `scripts/build_carry.py`) as existing capacity and lines; `run_sem.py` adds those builds' yearly charges at the 2035 step's prices to the report as its own line, CarriedCost, counted in the total and the average cost. |

### Engineering (no effect on the linear program)

| Id | Change |
| --- | --- |
| E1 | No GAMS or Gurobi imports, no Windows paths. |
| E2 | Only the chosen weather year's traces go to the DataPortal, not all fifteen. |
| E3 | `TxAllowedSet` and `StoAllowedSet` are passed as data rather than deleted and redeclared. |
| E4 | The report is a port of the 2026-27 GAMS report (`report.py`), in place of CSIRO's Pyomo reporting loop and Excel export. It writes the symbols `scripts/sem_results.py` reads. |
| E5 | `run_sem.py` writes the instance as an LP file and frees Pyomo before HiGHS reads it, so peak memory is the larger of the two, not their sum. The in-memory paths (`--solver cuopt`, `highs-mem`) keep both instead, to skip the file. |
| E6 | The script is split into functions with a command line, one scenario per run. Variables are no longer set to 0 before the solve; the interior point method does not use a starting point. |

## Attribution

Graham, Paul; Foster, James; Mediwaththe, Chathurika; Green, David; & Brinsmead, Thomas (2025): Simple Electricity Model. v5. CSIRO. Data Collection. https://doi.org/10.25919/kqv8-7m04. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changed as listed above. This project is not affiliated with or endorsed by CSIRO.
