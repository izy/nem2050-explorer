# Trial batch results: trial-1.json, from Ren70

Base (GPU): 32,149.9 $m a year, 127.47 $/MWh (SEM reporting view); hourly balance worst 0.541 MW.

| Assumption | End | Case | Cost change, $m/yr | % | $/MWh | Optimal | Worst hour, MW | NUC sample agrees | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Discount rate | low | low | -9,539 | -29.67 | -37.82 | True | 0.097 | yes (low, cost -0.001%, 46/46 rows) | yes |
| Discount rate | high | high | +7,686 | +23.91 | +30.47 | True | 0.979 | yes (low, cost -0.001%, 46/46 rows) | yes |
| Nuclear: the first plants are built (first-of-a-kind premium) | low | low | +977 | +3.04 | +3.88 | True | 0.011 | yes (high, cost -0.001%, 46/46 rows) | yes |
| Nuclear: the first plants are built (first-of-a-kind premium) | high | high | +4,579 | +14.24 | +18.15 | True | 0.011 | yes (high, cost -0.001%, 46/46 rows) | yes |
| Nuclear: the first plants are built (first-of-a-kind premium) | extra | allowed_no_foak | +0 | +0.00 | +0.00 | True | 0.102 | yes (high, cost -0.001%, 46/46 rows) | yes |
| Coal limits and price | low | coal_easier | -1,109 | -3.45 | -4.40 | True | 0.029 | yes (coal_easier, cost -0.000%, 46/46 rows) | yes |
| Coal limits and price | high | coal_harder | +845 | +2.63 | +3.35 | True | 0.019 | yes (coal_easier, cost -0.000%, 46/46 rows) | yes |
| Storage costs | low | low | -528 | -1.64 | -2.09 | True | 0.101 | yes (high, cost -0.001%, 46/46 rows) | yes |
| Storage costs | high | high | +196 | +0.61 | +0.78 | True | 0.281 | yes (high, cost -0.001%, 46/46 rows) | yes |
| Technology build costs | low | low | -1,047 | -3.26 | -4.15 | True | 0.127 | yes (low, cost -0.001%, 46/46 rows) | yes |
| Technology build costs | high | high | +1,132 | +3.52 | +4.49 | True | 0.456 | yes (low, cost -0.001%, 46/46 rows) | yes |
| Weather year | low | 2019 | -1,782 | -5.54 | -6.89 | True | 0.001 | not yet | waiting for the NUC sample |
| Weather year | extra | 2011 | +0 | +0.00 | +0.00 | True | 0.049 | not yet | waiting for the NUC sample |

Generation share change against the base, percentage points (GPU):

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Discount rate | low | +4.86 | -5.48 | +0.00 | -0.09 | +1.17 | -0.47 | +0.00 |
| Discount rate | high | -17.58 | +17.82 | +0.00 | +0.06 | -0.23 | -0.06 | +0.00 |
| Nuclear: the first plants are built (first-of-a-kind premium) | low | +1.59 | -1.46 | +0.00 | +0.07 | -2.60 | -5.07 | +7.46 |
| Nuclear: the first plants are built (first-of-a-kind premium) | high | +1.59 | -1.46 | +0.00 | +0.07 | -2.60 | -5.07 | +7.46 |
| Nuclear: the first plants are built (first-of-a-kind premium) | allowed_no_foak | -0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Coal limits and price | coal_easier | +0.09 | -0.09 | +0.00 | +0.01 | +1.40 | -1.40 | +0.00 |
| Coal limits and price | coal_harder | -13.96 | +13.84 | +0.00 | +0.01 | +0.13 | -0.03 | +0.00 |
| Storage costs | low | +0.66 | -0.81 | +0.00 | +0.01 | +3.88 | -3.74 | +0.00 |
| Storage costs | high | -0.32 | +0.33 | +0.00 | +0.00 | -0.95 | +0.94 | +0.00 |
| Technology build costs | low | +0.62 | -0.87 | +0.00 | -0.02 | +6.70 | -6.43 | +0.00 |
| Technology build costs | high | -0.26 | +0.29 | +0.00 | +0.01 | -1.32 | +1.28 | +0.00 |
| Weather year | 2019 | +0.21 | -0.48 | +0.00 | -1.24 | +3.45 | -1.93 | +0.00 |
| Weather year | 2011 | -0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |

Sample against the NUC, with the two candidate checks on the GPU answer:

| Case | Cost GPU vs NUC | Rows within allowance | Agrees | Worst hour, MW | Worst row of any kind | Duality gap |
| --- | --- | --- | --- | --- | --- | --- |
| base | -0.0017% | 46/46 | yes | 0.541 | 4.512 (ConMaxAnnFuelElecProd(USCBlack,SNW)) | 1.9e-06 |
| C05 low | -0.0012% | 46/46 | yes | 0.097 | 0.097 (ConElecDemandSupplyBalance(SNSW,2380)) | 1.9e-07 |
| C01 high | -0.0015% | 46/46 | yes | 0.011 | 1.002 (ConMaxAnnFuelElecProd(NucLarge,SEV)) | 1.5e-07 |
| C09 coal_easier | -0.0005% | 46/46 | yes | 0.029 | 0.043 (ConMaxFossil) | 9.1e-08 |
| C16 high | -0.0013% | 46/46 | yes | 0.281 | 1.312 (ConMaxFossil) | 3.1e-08 |
| C12 low | -0.0006% | 46/46 | yes | 0.127 | 1.937 (ConMaxAnnFuelElecProd(USCBlack,SNW)) | 1.1e-06 |
| C08 2019 | not yet | | | | | |
