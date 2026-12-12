## Match against CSIRO's published results (solved)

Gated rows: 46, passed 43, failed or missing 3.

| Scenario | Verdict |
| --- | --- |
| Ren70 | cost mismatch |

| Scenario | Table | Target | Result | Difference | Status |
| --- | --- | --- | --- | --- | --- |
| Ren70 | annual_cost (2026 $m) | 32149 | 32447.802908 | +0.93% | fail |
| Ren70 | average_cost (2026 $/MWh) | 127.4 | 128.653301 | +0.98% | fail |

Gated rows that did not pass:

| Scenario | Table | Item | Target | Result | Allowed | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Ren70 | annual_cost | Total | 32149 | 32447.802908 | 160.745 | fail |
| Ren70 | average_cost | FuelCost | 24.4 | 25.560893 | 0.5 | fail |
| Ren70 | average_cost | Total | 127.4 | 128.653301 | 0.637 | fail |

