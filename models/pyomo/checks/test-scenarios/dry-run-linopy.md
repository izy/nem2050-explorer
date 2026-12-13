# Dry run of the test cases (Ren70, linopy, no solves)

```
{
 "scenario": "Ren70",
 "inputs": {
  "file": "DataUpLoad2050.gdx",
  "sha256": "b339b5232aae8d39b609bb3910a3e1947779d5d7d7f1a1e3ddd56ce6badb6d9d",
  "reader": "gdxdump from https://github.com/GAMS-dev/gdx at ed834e7e3829df7d38bf31394a0d70fc9463bb9f (MIT)"
 },
 "tests_file": {
  "path": "data/assumptions/test-scenarios.json",
  "sha256": "13654c372e7a8e7b527943016de389b645c5f0e15f7a733e89bfe752f4591b17"
 },
 "built": true,
 "builder": "linopy",
 "cases": 71,
 "run_ready": 61,
 "passed": 61
}
```

| Test | Case | Run-ready | Data check | Build | Build s | Variables vs base | Active constraints vs base | Allowed fuel-region pairs | Peak MB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | - | yes |  | pass | 1.4 | 3351210 | 4993628 | None | 1649 |
| C01 | low | yes | pass | pass | 1.4 | 1 | 0 |  | 1650 |
| C01 | high | yes | pass | pass | 1.7 | 1 | 0 |  | 1650 |
| C01 | csiro | yes | pass | pass | 1.4 | 1 | 0 |  | 1650 |
| C01 | allowed_no_foak | yes | pass | pass | 1.4 | 0 | 0 |  | 1650 |
| C02 | low | yes | pass | pass | 1.5 | 1 | 0 |  | 1650 |
| C02 | high | yes | pass | pass | 1.7 | 1 | 0 |  | 1661 |
| C03 | low | yes | pass | pass | 1.4 | 1 | 0 |  | 1650 |
| C03 | high | yes | pass | pass | 1.6 | 1 | 0 |  | 1650 |
| C03 | world_average | yes | pass | pass | 1.8 | 1 | 0 |  | 1650 |
| C04 | low | yes | pass | pass | 1.7 | 0 | 0 |  | 1650 |
| C04 | high | yes | pass | pass | 1.7 | 1 | 0 |  | 1650 |
| C04 | nuclear_60 | yes | pass | pass | 1.7 | 1 | 0 |  | 1650 |
| C04 | plus_10 | yes | pass | pass | 1.9 | 0 | 0 |  | 1650 |
| C05 | low | yes | pass | pass | 1.8 | 0 | 0 |  | 1649 |
| C05 | high | yes | pass | pass | 1.4 | 0 | 0 |  | 1649 |
| C05 | aemo_by_technology | yes | pass | pass | 1.4 | 0 | 0 |  | 1649 |
| C06 | low | needs: Traces at this step built from the half-hourly source data (DdAll.gdx, allvre_*.gdx), not in DataUpLoad2050.gdx; the period set h and dt follow |  |  |  |  |  |  |  |
| C06 | high | needs: Traces at this step built from the half-hourly source data (DdAll.gdx, allvre_*.gdx), not in DataUpLoad2050.gdx; the period set h and dt follow |  |  |  |  |  |  |  |
| C07 | low | yes | pass | pass | 1.4 | 0 | 0 |  | 1650 |
| C07 | high | yes | pass | pass | 1.8 | 0 | 0 |  | 1649 |
| C07 | half | yes | pass | pass | 1.7 | 0 | 0 |  | 1650 |
| C07 | constraint | needs: A new constraint and its regional minimums |  |  |  |  |  |  |  |
| C08 | 2011 | yes | pass | pass | 1.8 | 0 | 0 |  | 1650 |
| C08 | 2012 | yes | pass | pass | 1.6 | 0 | 0 |  | 1650 |
| C08 | 2013 | yes | pass | pass | 1.8 | 0 | 0 |  | 1650 |
| C08 | 2014 | yes | pass | pass | 1.5 | 0 | 0 |  | 1650 |
| C08 | 2015 | yes | pass | pass | 1.5 | 0 | 0 |  | 1650 |
| C08 | 2016 | yes | pass | pass | 1.4 | 0 | 0 |  | 1650 |
| C08 | 2017 | yes | pass | pass | 1.5 | 0 | 0 |  | 1650 |
| C08 | 2018 | yes | pass | pass | 1.8 | 0 | 0 |  | 1650 |
| C08 | 2019 | yes | pass | pass | 1.7 | 0 | 0 |  | 1650 |
| C08 | 2020 | yes | pass | pass | 2.1 | 0 | 0 |  | 1650 |
| C08 | 2021 | yes | pass | pass | 1.8 | 0 | 0 |  | 1650 |
| C08 | 2022 | yes | pass | pass | 1.5 | 0 | 0 |  | 1651 |
| C08 | 2023 | yes | pass | pass | 1.6 | 0 | 0 |  | 1650 |
| C08 | 2024 | yes | pass | pass | 1.6 | 0 | 0 |  | 1650 |
| C08 | 2025 | yes | pass | pass | 1.8 | 0 | 0 |  | 1650 |
| C08 | multi_year | needs: A multi-year model: periods and storage over several years |  |  |  |  |  |  |  |
| C09 | low | yes | pass | pass | 1.7 | 0 | 0 |  | 1650 |
| C09 | high | yes | pass | pass | 1.5 | 0 | 0 |  | 1650 |
| C09 | life_extension | needs: A life-extended coal technology (design drafted 12 Dec 2026, on hold) |  |  |  |  |  |  |  |
| C10 | low | needs: Regions, traces and transmission aggregated from 15 to 5 |  |  |  |  |  |  |  |
| C11 | low | yes | pass | pass | 1.9 | 0 | 0 |  | 1650 |
| C11 | high | yes | pass | pass | 1.6 | 0 | 0 |  | 1650 |
| C12 | low | yes | pass | pass | 1.7 | 0 | 0 |  | 1650 |
| C12 | high | yes | pass | pass | 1.8 | 0 | 0 |  | 1650 |
| C13 | low | yes | pass | pass | 1.8 | 0 | 0 |  | 1650 |
| C13 | high | yes | pass | pass | 1.9 | 0 | 0 |  | 1650 |
| C13 | supply_cap | yes | pass | pass | 1.8 | 0 | 1 |  | 1650 |
| C14 | low | needs: AEMO's demand traces for this scenario, loaded and checked |  |  |  |  |  |  |  |
| C14 | high | needs: AEMO's demand traces for this scenario, loaded and checked |  |  |  |  |  |  |  |
| C15 | low | yes | pass | pass | 1.6 | 0 | 0 |  | 1650 |
| C15 | high | yes | pass | pass | 1.8 | 0 | 0 |  | 1650 |
| C15 | v2g | yes | pass | pass | 1.4 | 0 | 0 |  | 1650 |
| C15 | rooftop_cost | needs: A reporting change only; no new solve |  |  |  |  |  |  |  |
| C16 | low | yes | pass | pass | 1.5 | 0 | 0 |  | 1650 |
| C16 | high | yes | pass | pass | 1.8 | 0 | 0 |  | 1650 |
| C17 | low | yes | pass | pass | 2.4 | 0 | 0 |  | 1650 |
| C17 | high | yes | pass | pass | 1.6 | 0 | 0 |  | 1650 |
| C17 | no_hydrogen | yes | pass | pass | 2.4 | 0 | 0 |  | 1650 |
| C17 | phes159 | yes | pass | pass | 1.9 | 0 | -1 |  | 1650 |
| C18 | low | yes | pass | pass | 1.6 | 0 | 0 |  | 1650 |
| C18 | high | yes | pass | pass | 1.8 | 0 | 0 |  | 1650 |
| C18 | unserved_energy | yes | pass | pass | 2.1 | 65700 | 5 |  | 1679 |
| C19 | high | needs: A multi-year pathway model |  |  |  |  |  |  |  |
| C20 | low | yes | pass | pass | 2.9 | 0 | -2 |  | 1650 |
| C20 | low_upper | yes | pass | pass | 1.6 | 0 | -2 |  | 1650 |
| C20 | high_lower | yes | pass | pass | 1.5 | 0 | -2 |  | 1650 |
| C20 | high | yes | pass | pass | 1.9 | 0 | -2 |  | 1650 |
| C20 | no_target | yes | pass | pass | 1.7 | 0 | -2 |  | 1650 |
| C20 | intensity | yes | pass | pass | 1.5 | 0 | -1 |  | 1650 |
