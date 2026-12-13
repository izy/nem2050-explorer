# Dry run of the test cases (Ren70, pyomo, no solves)

```
{
 "scenario": "Ren70",
 "inputs": {
  "file": "DataUpLoad2050.gdx",
  "sha256": "b339b5232aae8d39b609bb3910a3e1947779d5d7d7f1a1e3ddd56ce6badb6d9d",
  "reader": "gdxdump from https://github.com/GAMS-dev/gdx at ed834e7e3829df7d38bf31394a0d70fc9463bb9f (MIT)"
 },
 "tests_file": {
  "path": "C06 low and mean_2h from data/assumptions/test-scenarios.json (half-hourly left out: about 18 GB with Pyomo)",
  "sha256": "070482da57a50b3a6936ed72e29e430934b82bbd8078e155f2be402bfc077559"
 },
 "built": true,
 "builder": "pyomo",
 "cases": 2,
 "run_ready": 2,
 "passed": 2
}
```

| Test | Case | Run-ready | Data check | Build | Build s | Variables vs base | Active constraints vs base | Allowed fuel-region pairs | Peak MB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | - | yes |  | pass | 45.7 | 3351225 | 4993628 | 62 | 4057 |
| C06 | low | yes | pass | pass | 89.5 | 3350700 | 4993200 | 62 | 6822 |
| C06 | mean_2h | yes | pass | pass | 47.8 | 0 | 0 | 62 | 4078 |
