# Dry run of the test cases (Ren70, no solves)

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
  "sha256": "ee19d7c0054ab9c787cb827708f57281d1e883da4ac32249c1fd277e9560214d"
 },
 "built": true,
 "cases": 68,
 "run_ready": 51,
 "passed": 51
}
```

| Test | Case | Run-ready | Data check | Build | Build s | Variables vs base | Constraints vs base | Allowed fuel-region pairs | Peak MB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | - | yes |  | pass | 42.4 | 3351225 | 4993628 | 62 | 4076 |
| C01 | low | yes | pass | pass | 44.7 | 0 | 0 | 82 | 4090 |
| C01 | high | yes | pass | pass | 43.3 | 0 | 0 | 82 | 4091 |
| C01 | csiro | yes | pass | pass | 44.0 | 0 | 0 | 82 | 4085 |
| C01 | allowed_no_foak | yes | pass | pass | 43.5 | 0 | 0 | 82 | 4092 |
| C02 | low | yes | pass | pass | 45.4 | 0 | 0 | 82 | 4081 |
| C02 | high | yes | pass | pass | 43.3 | 0 | 0 | 82 | 4085 |
| C03 | low | yes | pass | pass | 44.0 | 0 | 0 | 82 | 4090 |
| C03 | high | yes | pass | pass | 46.1 | 0 | 0 | 82 | 4084 |
| C03 | world_average | yes | pass | pass | 44.1 | 0 | 0 | 82 | 4082 |
| C04 | low | yes | pass | pass | 44.0 | 0 | 0 | 62 | 4075 |
| C04 | high | yes | pass | pass | 44.3 | 0 | 0 | 82 | 4087 |
| C04 | nuclear_60 | yes | pass | pass | 44.7 | 0 | 0 | 82 | 4085 |
| C04 | plus_10 | yes | pass | pass | 43.7 | 0 | 0 | 62 | 4069 |
| C05 | low | yes | pass | pass | 43.0 | 0 | 0 | 62 | 4076 |
| C05 | high | yes | pass | pass | 44.5 | 0 | 0 | 62 | 4078 |
| C05 | aemo_by_technology | yes | pass | pass | 45.2 | 0 | 0 | 62 | 4072 |
| C06 | low | needs: Traces at this step built from the half-hourly source data (DdAll.gdx, allvre_*.gdx), not in DataUpLoad2050.gdx; the period set h and dt follow |  |  |  |  |  |  |  |
| C06 | high | needs: Traces at this step built from the half-hourly source data (DdAll.gdx, allvre_*.gdx), not in DataUpLoad2050.gdx; the period set h and dt follow |  |  |  |  |  |  |  |
| C07 | low | yes | pass | pass | 44.1 | 0 | 0 | 62 | 4076 |
| C07 | high | yes | pass | pass | 45.1 | 0 | 0 | 62 | 4075 |
| C07 | half | yes | pass | pass | 45.1 | 0 | 0 | 62 | 4074 |
| C07 | constraint | needs: A new constraint and its regional minimums |  |  |  |  |  |  |  |
| C08 | 2011 | yes | pass | pass | 44.9 | 0 | 0 | 62 | 4076 |
| C08 | 2012 | yes | pass | pass | 43.8 | 0 | 0 | 62 | 4079 |
| C08 | 2013 | yes | pass | pass | 43.2 | 0 | 0 | 62 | 4074 |
| C08 | 2014 | yes | pass | pass | 43.7 | 0 | 0 | 62 | 4070 |
| C08 | 2015 | yes | pass | pass | 44.6 | 0 | 0 | 62 | 4074 |
| C08 | 2016 | yes | pass | pass | 44.3 | 0 | 0 | 62 | 4079 |
| C08 | 2017 | yes | pass | pass | 44.5 | 0 | 0 | 62 | 4076 |
| C08 | 2018 | yes | pass | pass | 44.9 | 0 | 0 | 62 | 4082 |
| C08 | 2019 | yes | pass | pass | 44.3 | 0 | 0 | 62 | 4074 |
| C08 | 2020 | yes | pass | pass | 45.7 | 0 | 0 | 62 | 4076 |
| C08 | 2021 | yes | pass | pass | 48.7 | 0 | 0 | 62 | 4076 |
| C08 | 2022 | yes | pass | pass | 48.6 | 0 | 0 | 62 | 4077 |
| C08 | 2023 | yes | pass | pass | 48.1 | 0 | 0 | 62 | 4076 |
| C08 | 2024 | yes | pass | pass | 45.7 | 0 | 0 | 62 | 4073 |
| C08 | 2025 | yes | pass | pass | 44.9 | 0 | 0 | 62 | 4079 |
| C08 | multi_year | needs: A multi-year model: periods and storage over several years |  |  |  |  |  |  |  |
| C09 | low | yes | pass | pass | 43.9 | 0 | 0 | 62 | 4081 |
| C09 | high | yes | pass | pass | 46.0 | 0 | 0 | 62 | 4068 |
| C09 | life_extension | needs: A life-extended coal technology (design drafted 12 Dec 2026, on hold) |  |  |  |  |  |  |  |
| C10 | low | needs: Regions, traces and transmission aggregated from 15 to 5 |  |  |  |  |  |  |  |
| C11 | low | yes | pass | pass | 46.0 | 0 | 0 | 62 | 4070 |
| C11 | high | yes | pass | pass | 47.8 | 0 | 0 | 62 | 4076 |
| C12 | low | yes | pass | pass | 46.3 | 0 | 0 | 62 | 4072 |
| C12 | high | yes | pass | pass | 46.8 | 0 | 0 | 62 | 4080 |
| C13 | low | yes | pass | pass | 45.6 | 0 | 0 | 62 | 4074 |
| C13 | high | yes | pass | pass | 44.5 | 0 | 0 | 62 | 4073 |
| C13 | supply_cap | needs: A new constraint on annual generation from CCGTgas, OCGTgas and RecipGas |  |  |  |  |  |  |  |
| C14 | low | needs: AEMO's demand traces for this scenario, loaded and checked |  |  |  |  |  |  |  |
| C14 | high | needs: AEMO's demand traces for this scenario, loaded and checked |  |  |  |  |  |  |  |
| C15 | low | yes | pass | pass | 45.1 | 0 | 0 | 62 | 4075 |
| C15 | high | yes | pass | pass | 45.9 | 0 | 0 | 62 | 4078 |
| C15 | v2g | needs: 8-hour customer batteries in the customer battery set (model change M7 undone) |  |  |  |  |  |  |  |
| C15 | rooftop_cost | needs: A reporting change only; no new solve |  |  |  |  |  |  |  |
| C16 | low | yes | pass | pass | 46.6 | 0 | 0 | 62 | 4069 |
| C16 | high | yes | pass | pass | 45.9 | 0 | 0 | 62 | 4080 |
| C17 | low | yes | pass | pass | 46.0 | 0 | 0 | 62 | 4070 |
| C17 | high | yes | pass | pass | 45.1 | 0 | 0 | 62 | 4074 |
| C17 | no_hydrogen | yes | pass | pass | 46.1 | 0 | 0 | 47 | 4070 |
| C17 | phes159 | needs: A capital cost for new 159-hour pumped hydro (none in the data), then ConMaxPHES159 off |  |  |  |  |  |  |  |
| C18 | low | yes | pass | pass | 46.4 | 0 | 0 | 62 | 4070 |
| C18 | high | yes | pass | pass | 45.7 | 0 | 0 | 62 | 4069 |
| C18 | unserved_energy | needs: An unserved-energy variable with a cost and a cap per region |  |  |  |  |  |  |  |
| C19 | high | needs: A multi-year pathway model |  |  |  |  |  |  |  |
| C20 | low | needs: An emissions cost term in the objective, with the fossil share band opened to 0 to 1 |  |  |  |  |  |  |  |
| C20 | high | needs: An emissions cost term in the objective, with the fossil share band opened to 0 to 1 |  |  |  |  |  |  |  |
| C20 | intensity | needs: ConMaxEmisIntensity back in the model (2025-26 form) |  |  |  |  |  |  |  |
