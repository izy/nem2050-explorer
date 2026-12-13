# SEM 2026-27 in linopy

`sem_linopy.py` builds the same linear program as the Pyomo port (`models/pyomo/`), with
[linopy](https://github.com/PyPSA/linopy) (MIT). It is the production builder: `run_sem.py` builds
with it by default (with `--solver highs`), after the side-by-side comparison on the real model and
Isaac's decision of 13 December 2026. The Pyomo port is kept as a check on it: the `builders`
workflow builds Renewable 70% with both on every model change and fails if the LPs differ
(`scripts/check_builders.py`). The in-memory paths (`--solver cuopt` or `highs-mem`) and `--from-lp`
still build with Pyomo.

- **Same equations.** Each constraint follows CSIRO's 2026-27 GAMS model, with the GAMS line
  quoted above it, as the Pyomo port does.
- **Same data.** The scenario's parameters come from the Pyomo port's `scenario_param_data()`. That
  function holds every 2026-27 data change (M- and D-items in `models/pyomo/README.md`), so the two
  builds can't drift apart on data. Only those lists and that function are imported, not a Pyomo
  model.
- **Same LP.** On Renewable 70% the two LP files match row by row and column by column:
  4,993,628 rows, 3,351,210 columns and 14,199,494 non-zeros. Every coefficient, bound and cost
  agrees to within 1e-9 (`scripts/compare_lp.py` with `--names`). The same holds for a both-ways
  test case: C01 "low" on Renewable 70% has 3,351,211 columns, including the fixed column that
  carries the FOAK cost constant, and 14,287,094 non-zeros in both files.
- **Test cases.** `--test`/`--case` (change T1, `models/pyomo/overrides.py`) apply to the linopy
  build too, through the same `scenario_param_data()`.
- **Same solve and checks.** `run_sem.py --builder linopy` writes the LP with linopy and then solves,
  reports and runs the 46 checks exactly as for Pyomo. Only the build changes.

## Names

linopy names columns `x<label>` and rows `c<label>` in the LP file. Its
`explicit_coordinate_names` option writes names like `ElecEnergyProd(USCBlack,NQ,1)`, but it looks
up each name in Python and took over 10 minutes on this model. Instead, `label_names()` gives each
label's GAMS name. `run_sem.py` uses it for the columns the report reads, and `write_names()`
writes every name for `compare_lp.py --names`.

## First local build (Renewable 70%, 4-core cloud container)

| | linopy | Pyomo |
|---|---|---|
| build the model | 1.8 s | 51 s |
| write the LP file | 3.7 s | 172 s |
| peak memory, build and write | 2.4 GB | 6.3 GB |
| LP file size | 440 MB | 988 MB |

Reading the inputs takes about 7 s for either. The NUC runs (`pyomo-sem` with `builder: linopy`)
give the timings to compare.

```
python3 models/pyomo/run_sem.py --gdx DataUpLoad2050.gdx --scenario Ren70 --out out/Ren70 --builder linopy
python3 models/pyomo/run_sem.py ... --builder linopy --build-only   # LP and names file only
python3 scripts/compare_lp.py pyomo/Ren70.lp linopy/Ren70.lp --names linopy/Ren70.names --append-index None=0
```

## Test-case model options (change T2)

A test case in `data/assumptions/test-scenarios.json` may ask for model changes as well as data changes. `apply_model_options()` makes them after the base model is built, with the rows, columns and objective terms named as the Pyomo port's `models/pyomo/extensions.py` names them: no fossil share target, a carbon price, the 2025-26 emissions intensity limit, an annual gas generation cap, unserved energy with a cost and a cap per NEM region, named constraints off, links inside each state without flow limits or losses (C10), and a cap on total new capacity of chosen technologies (C19). With no case nothing is added, and `scripts/check_default_lp.py --builder linopy` found the default LP for Ren70, Fossil97 and Ren97 byte for byte the one this builder wrote at commit 39514a8. `scripts/compare_builders.py` compares the linopy and Pyomo LPs for the cases that use these options ([`../pyomo/checks/test-scenarios/builders.md`](../pyomo/checks/test-scenarios/builders.md)).

## Time step (change T3, test C06)

The period set `h` is 1 .. 8760/dt, from the scenario's scalar data (`sem.periods`), and the last period is the set's last rather than 4380. A C06 case sets dt to 1 or 0.5 hours, or keeps 2 with period means, and takes its demand, wind, solar and hydro traces from the file `scripts/build_traces.py` builds (see `models/pyomo/traces.py`). With no case the default LPs are unchanged (`scripts/check_default_lp.py --builder linopy`, Ren70, Fossil97 and Ren97). For Renewable 70% the hourly model has 6.7 million columns and 10.0 million rows and builds in 3.3 s (peak 2.3 GB); the half-hourly one has 13.4 million and 20.0 million and builds in 5.0 s (peak 3.5 GB).

## Several weather years (change T4, test C08)

A case's `weather_years` lays the years' periods end to end (`models/pyomo/multiyear.py`): the state-of-charge balances skip each year's last period, `ConStoNetSOCYear`, `ConHydroInitSoCYear` and `ConMaxAnnFuelElecProdYear` replace their single-year rows, indexed by each year's first period, and the operating cost coefficients are divided by the number of years. With one year none of this runs. The Pyomo port builds the same LP (`scripts/compare_builders.py`, two years of 2011 at 4-hour steps).

## Speed variants (`speed_variants.py`)

`speed_variants.py` writes the scenario's LP in another shape, for the speed tests (the ops
repository's `speed-lab` workflow). `split` is exact: each capacity column that appears in every
period's rows gets a copy per block of 60 periods, tied back to it by an equality row, and each
annual-sum row is built from per-block partial sums (one per coefficient sign, each at least 0).
The optimum and every original column's value are the same as the base LP's; HiGHS's interior
point solver (HiPO) factorises it about ten times more cheaply, because no single front holds all
4,380 periods. On the NUC it solved Renewable 80% in 849 s (speed-lab #1, +2.6 ppm against the
GAMS reference) and Fossil 97% in 1,166 s against 3,741 s (speed-lab #7, −1.7 ppm).

`coarseN` (N two-hour periods merged, data averaged) and `fixN` (capacities from a coarseN solve,
fixed, peaking plant free) are approximations and their records say so (`"exact": false`).
`tests/test_speed_variants.py` checks on a small model that the split gives the same optimum.

With `--gams-names` the LP's original columns and rows carry GAMS's names, as in gams-reference's exported
LPs, and the split's added ones are `SplitCopy`, `SplitPart`, `SplitPartDef` and `SplitLink`. `--unsplit`
turns a HiGHS raw solution of the split LP into one of the original LP: it drops the added names and keeps
every original column's value and every original row's dual. The ops `gams-loadpoint` workflow can then
load it into GAMS for the 46 checks. The test checks this against a solve of the unsplit LP.

```
python3 models/linopy/speed_variants.py --gdx DataUpLoad2050.gdx --scenario Ren80 --variant split --out-dir out/lp/0
```
