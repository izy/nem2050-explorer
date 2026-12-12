# CSIRO Simple Electricity Model (SEM) files

The SEM files are not stored in this repository (version 5 is 6.9 GB). Download them with:

```
python scripts/fetch_sem.py --list                          # see what is in the latest version
python scripts/fetch_sem.py --dest data/sem/raw/v5          # everything, about 6.9 GB
python scripts/fetch_sem.py --dest data/sem/raw/v5 --include "GenCost2026-27_Model/*"
```

The collection is public on the [CSIRO Data Access Portal](https://data.csiro.au/collection/csiro:71289). No account or licence click-through is needed. Each download writes `manifest.json` with the version, DOI and a SHA-256 checksum for every file, and every model run records that manifest.

## Versions

| Version | Published | DOI | What it holds |
| --- | --- | --- | --- |
| 5 | 7 December 2026 | [10.25919/kqv8-7m04](https://doi.org/10.25919/kqv8-7m04) | Everything in version 4, plus `GenCost2026-27_Model/`: the model behind the GenCost 2026-27 consultation draft, in GAMS only, with its own user guide (55 files) |
| 4 | 15 July 2026 | [10.25919/6zbv-bk18](https://doi.org/10.25919/6zbv-bk18) | The model behind the GenCost 2025-26 final report, in GAMS and Pyomo, plus a mixed-integer GAMS variant (32 files, 3.5 GB) |

Versions 1 to 3 (November 2025 to January 2026) are superseded.

## What changed for GenCost 2026-27

From CSIRO's user guide for the 2026-27 model (`SEMUserGuide_GenCost20261208.pdf`):

- Thirteen scenarios target fixed shares of large-scale generation, from 97% fossil to 97% renewable, within ±0.1%. They replace the four emission-intensity scenarios.
- The emission-intensity constraint is dropped and two fossil-share constraints are added.
- First-of-a-kind technologies (nuclear, CCS) and offshore wind are excluded.
- Black coal costs $4/GJ, the highest price in AEMO's Inputs and Assumptions Workbook.
- Annual fleet capacity factors are capped at 0.64 for black coal and 0.47 for combined-cycle gas (previously up to 0.93).
- Transmission has two loss rates: a lower one for electricity used in its own region, and another for imported electricity.
- CSIRO reports about 12 minutes per scenario with Gurobi, and about 2.5 hours for all thirteen.

The 2026-27 model is published in GAMS only. GAMS's free Personal Licence (June 2026) has no model size limit and includes HiGHS, but is for non-commercial, non-production use, so GAMS runs serve only as a reference and stay out of this repository's pipeline. The model code selects Gurobi in one line (`Option lp=gurobi;`, with `gurobi.opt`: barrier, no crossover, 8 threads), so a HiGHS reference run changes that line and records the change. Version 4's Pyomo code runs with free solvers such as HiGHS.

## Reference run

To check that we read CSIRO's model the way CSIRO ran it, we run `SEModel2050GenCost.gms` from version 5 under the GAMS Personal Licence with HiGHS, one scenario per job, and compare the results with CSIRO's published tables ([`data/targets`](../targets/README.md)). GAMS is used only for this check, never in the public pipeline. The run changes four things in a copy of the file, and nothing in the equations or data (a fifth, P5, only in a diagnostic mix check):

| | Change | Why |
| --- | --- | --- |
| P1 | `Option lp=gurobi;` becomes `Option lp=highs;`, with HiGHS's interior point solver, no crossover and an optimality tolerance of 1e-8 in place of `gurobi.opt` | We have no Gurobi licence; the settings follow CSIRO's barrier settings |
| P2 | `Loop(S,` becomes `Loop(S$sameas(S,'%scen%'),`, with the scenario named on the command line | One scenario per job, so a stopped job loses one scenario, not all thirteen |
| P3 | `Data\` and `Output\` paths use forward slashes | The model was written on Windows |
| P4 | The `gdxxrw.exe` Excel export lines are commented out | That tool runs only on Windows; the results stay in `Output/ReportA.gdx` |
| P5 | Only in a mix check: four extra equations hold national capacity by technology and storage by duration to CSIRO's published figures | When our costs match but our mix does not, this tests whether CSIRO's mix is equally cheap in our run. Never part of a reference result |

Running one scenario per job changes one thing in the report: CSIRO's cost report prices black coal at the price the last scenario left behind. [`data/targets/README.md`](../targets/README.md#what-we-assumed) explains how the comparison allows for this.

## Model size

Both models step through 2050 in two-hour periods (`dt = 2`, 4,380 periods, from `ParameterData2050.xlsx`) across 15 regions, with a 7% discount rate. Counting the variable and constraint blocks in `SEModel2050GenCost.gms` gives roughly 2.5 million variables and 3 to 4.5 million constraints per scenario before CSIRO's technology-by-region maps trim them. That is a rough count from the code, not a measurement: Phase 1 measures peak memory at two or three sizes before the first full-size run.

## Attribution

Graham, Paul; Foster, James; Mediwaththe, Chathurika; Green, David; & Brinsmead, Thomas (2025): Simple Electricity Model. v5. CSIRO. Data Collection. https://doi.org/10.25919/kqv8-7m04. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
