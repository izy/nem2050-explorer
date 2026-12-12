# Assumptions register

Every input or model behaviour where we had to choose, with its source and what we use. Changes to this file go through a pull request. The plan's fuller register of contested assumptions (nuclear costs, weather years and so on) will join it in Phase 2.

## Where CSIRO's 2026-27 documentation and code differ

Our reference runs use CSIRO's GAMS code as published, so where CSIRO's 2026-27 user guide (`SEMUserGuide_GenCost20261208.pdf`) and its code or data differ, we follow the code and data as they ran. We have not asked CSIRO about any of these. "Code" means `SEModel2050GenCost.gms` and `LoadData2050.gms` in SEM version 5 (`GenCost2026-27_Model/`); "data" means the `DataUpLoad2050.gdx` the model loads, and the workbook `ParameterData2050.xlsx` it is built from.

| Id | Input | User guide | Code and data as run | We use | Effect on cost |
| --- | --- | --- | --- | --- | --- |
| A1 | Black coal price | $4/GJ, "the highest fuel price available in the AEMO Inputs and Assumptions Workbook" (section 2.2) | 4.4 $/GJ in the solve for the ten scenarios from Fossil 97% to Renewable 80% (line 261). The cost report is computed after the loop at the data's 3.687 $/GJ, and CSIRO's published fuel costs match 3.687 | 4.4 $/GJ in the solve. We report both, as solved and as CSIRO reports ([data/targets/README.md](../data/targets/README.md#what-we-assumed)) | As solved, SLCOE 0.35% (Renewable 80%) to 2.6% (Fossil 97%) above CSIRO's reporting |
| A2 | In-region transmission loss | Two loss rates; the in-region rate "is lower" than the import rate (section 2.3) | Workbook: import 0.07 (`scal4`), in-region 0.05 (`scal8`). `LoadData2050.gms` reads `Scalarlist!B6:E12` (line 293), which ends one row above `scal8`, so `HomeElecTxLossFactor` is 0 in `DataUpLoad2050.gdx` and the model ran with no in-region loss. This may be an unintended omission of the row or a deliberate choice; the files don't say which, and we have not asked CSIRO. | 0 for in-region, 0.07 for imports | Not yet measured. With 0.05 demand would be grossed up by 1/0.95, about 5% more energy to supply |
| A3 | Fleet capacity factor caps | 0.64 for coal and 0.47 for combined-cycle gas (section 2.2) | 0.64 for `USCBlack` and 0.47 for `CCGTgas` (lines 218-219). Other fuels keep the data's values: CCS variants 0.9 (not built in 2026-27), OCGT and reciprocating engines 0.35 | As the code | None between the two readings, since CCS is excluded |
| A4 | Existing customer batteries | Not mentioned | The customer battery set changed from 2-hour and 8-hour (July 2026) to 2-hour and 4-hour (line 22). The data hold 2-hour (4,192 MW) and 8-hour (4,314 MW) customer batteries, none at 4 hours. So the 8-hour customer batteries (4,314 MW, 34.5 GWh) are not counted in 2026-27. In the July 2026 data the 2-hour figure was 9,781 MW; the workbook note on VPP availability changed from 70% to 30%. The files don't say whether this was intended; we have not asked CSIRO. | As the code: 4,192 MW of 2-hour customer batteries, no 8-hour | Not yet measured; less existing storage means more new storage |
| A5 | Minimum stable generation, CCGT | Not mentioned | 0.40 for `CCGTgas` and `CCGTgasCCS`, from 0.46 in July 2026 (workbook `GenTechParams`) | 0.40 | Small; lets CCGT run lower |
| A6 | Demand traces | Not mentioned | `DdAll.gdx` changed between July 2026 and 2026-27 (same size, different SHA-256). Weather year 2011: 252.21 TWh against 252.18, and the summed regional peaks 63.9 GW against 62.7 | As the data | Small |
| A7 | Weather year | The GenCost 2026-27 draft (page 56) says all SEM modelling assumes "the worst capacity factor of 15 historical weather years" for solar PV and wind | The code sets weather year 2011 (lines 402-405); the data hold 2011 to 2025. We have not checked that 2011 is the worst of the fifteen | 2011 | None for replication |

Capital costs and storage costs were updated to GenCost 2026-27 values in the workbook and the `.gdx`, which the user guide does not list but the GenCost draft reports. We use the data as it is.

## How we read CSIRO's files

| Id | Choice | Why |
| --- | --- | --- |
| R1 | Inputs come from `DataUpLoad2050.gdx` (SHA-256 `b339b523...6d9d`), read with `gdxdump` from GAMS's open-source GDX library ([GAMS-dev/gdx](https://github.com/GAMS-dev/gdx), MIT) at commit `ed834e7e3829df7d38bf31394a0d70fc9463bb9f` | It is the file the GAMS reference run loads, so both models see the same numbers. No GAMS installation or licence is needed |
| R2 | The model's equations follow `SEModel2050GenCost.gms`; changes from CSIRO's July 2026 Pyomo code are listed in [models/pyomo/README.md](../models/pyomo/README.md) | The 2026-27 model was published in GAMS only |
