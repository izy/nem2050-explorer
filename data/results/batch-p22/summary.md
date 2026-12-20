# Batch results: batch-p22.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_w2012 | NUC | -564 | -1.74 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2013 | NUC | -682 | -2.10 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2014 | NUC | -1,508 | -4.65 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2015 | NUC | -765 | -2.36 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2016 | NUC | -205 | -0.63 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2017 | NUC | -136 | -0.42 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2018 | NUC | -1,581 | -4.87 | either | pass | 1.1e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2020 | NUC | -1,229 | -3.79 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2021 | NUC | -764 | -2.35 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2022 | NUC | -760 | -2.34 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2023 | NUC | -23 | -0.07 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2024 | NUC | -398 | -1.23 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2025 | NUC | -664 | -2.05 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2012 | NUC | -852 | -2.63 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2013 | NUC | -907 | -2.79 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2014 | NUC | -1,705 | -5.25 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2016 | NUC | -385 | -1.19 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2017 | NUC | -265 | -0.82 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2018 | NUC | -1,675 | -5.16 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2019 | NUC | -1,770 | -5.46 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2020 | NUC | -1,285 | -3.96 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2021 | NUC | -934 | -2.88 | either | pass | 1.3e-05 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2022 | NUC | -1,001 | -3.09 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2023 | NUC | -268 | -0.83 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2024 | NUC | -501 | -1.54 | either | pass | 4e-06 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2025 | NUC | -830 | -2.56 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_3_w2023_r5 | NUC | -4,929 | -15.19 | either | pass | 0.0 | the answer is the NUC's | yes |
| How fast we can build | wind_1_5_w2017_r10 | NUC | +7,184 | +22.14 | either | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C19 wind_1_5_w2017_r10 (+22.14%), C19 wind_1_3_w2023_r5 (-15.19%), C19 wind_1_5_w2019 (-5.46%)

## Label and change record

**C19 wind_1_3_w2012** (test C19/wind_1_3_w2012, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2012 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 4 up and 1 down; 111,661 coefficients changed, in wind and solar output rows (109,266 rows)
- Mix: generation share: solar +13.4 points, wind −11.9 points, hydro −0.9 points, gas −0.5 points, coal −0.09 points.

**C19 wind_1_3_w2013** (test C19/wind_1_3_w2013, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2013 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,931 coefficients changed, in wind and solar output rows (109,259 rows)
- Mix: generation share: solar +14.3 points, wind −11.6 points, hydro −1.9 points, coal −0.5 points, gas −0.2 points.

**C19 wind_1_3_w2014** (test C19/wind_1_3_w2014, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2014 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 3 up and 2 down; 111,746 coefficients changed, in wind and solar output rows (109,168 rows)
- Mix: generation share: solar +10.8 points, wind −9.7 points, coal −0.9 points, hydro −0.4 points, gas +0.2 points.

**C19 wind_1_3_w2015** (test C19/wind_1_3_w2015, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2015 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2015 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,664 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,229 up and 37,471 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 3 up and 2 down; 111,996 coefficients changed, in wind and solar output rows (109,189 rows)
- Mix: generation share: solar +14.2 points, wind −11.5 points, hydro −1.9 points, coal −0.6 points, gas −0.2 points.

**C19 wind_1_3_w2016** (test C19/wind_1_3_w2016, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2016 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,905 coefficients changed, in wind and solar output rows (109,323 rows)
- Mix: generation share: solar +15.1 points, wind −12.5 points, hydro −1.9 points, coal −1.6 points, gas +0.8 points.

**C19 wind_1_3_w2017** (test C19/wind_1_3_w2017, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2017 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down; 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
- Mix: generation share: solar +14.9 points, wind −13.7 points, coal −1.5 points, gas +0.8 points, hydro −0.6 points.

**C19 wind_1_3_w2018** (test C19/wind_1_3_w2018, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2018 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,897 coefficients changed, in wind and solar output rows (109,242 rows)
- Mix: generation share: solar +11.5 points, wind −10.0 points, hydro −1.0 points, gas −0.4 points, coal −0.2 points.

**C19 wind_1_3_w2020** (test C19/wind_1_3_w2020, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2020 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,859 coefficients changed, in wind and solar output rows (109,246 rows)
- Mix: generation share: solar +12.2 points, wind −10.8 points, hydro −0.7 points, gas −0.4 points, coal −0.2 points.

**C19 wind_1_3_w2021** (test C19/wind_1_3_w2021, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2021 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,877 coefficients changed, in wind and solar output rows (109,216 rows)
- Mix: generation share: solar +13.4 points, wind −11.1 points, hydro −1.5 points, coal −1.1 points, gas +0.3 points.

**C19 wind_1_3_w2022** (test C19/wind_1_3_w2022, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2022 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,646 coefficients changed, in wind and solar output rows (109,162 rows)
- Mix: generation share: solar +12.8 points, wind −11.7 points, gas −0.7 points, hydro −0.5 points, coal +0.1 points.

**C19 wind_1_3_w2023** (test C19/wind_1_3_w2023, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2023 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 5 down; 111,688 coefficients changed, in wind and solar output rows (109,224 rows)
- Mix: generation share: solar +14.6 points, wind −11.8 points, hydro −2.1 points, gas −0.8 points, coal +0.04 points.

**C19 wind_1_3_w2024** (test C19/wind_1_3_w2024, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2024 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 112,067 coefficients changed, in wind and solar output rows (109,302 rows)
- Mix: generation share: solar +15.8 points, wind −13.4 points, hydro −1.4 points, coal −1.1 points, gas +0.04 points.

**C19 wind_1_3_w2025** (test C19/wind_1_3_w2025, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2025 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,837 coefficients changed, in wind and solar output rows (109,114 rows)
- Mix: generation share: solar +14.5 points, wind −11.7 points, hydro −1.9 points, gas −0.9 points, coal +0.06 points.

**C19 wind_1_5_w2012** (test C19/wind_1_5_w2012, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2012 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2012 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,741 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 29,993 up and 35,707 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 4 up and 1 down; 111,661 coefficients changed, in wind and solar output rows (109,266 rows)
- Mix: generation share: solar +6.8 points, wind −5.7 points, hydro −0.9 points, gas −0.4 points, coal +0.09 points.

**C19 wind_1_5_w2013** (test C19/wind_1_5_w2013, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2013 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2013 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,734 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 29,232 up and 36,468 down, hydro starting level 2 down, hydro storage balances 372 up and 8,388 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,931 coefficients changed, in wind and solar output rows (109,259 rows)
- Mix: generation share: solar +7.9 points, wind −5.5 points, hydro −1.9 points, coal −0.5 points, gas −0.05 points.

**C19 wind_1_5_w2014** (test C19/wind_1_5_w2014, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2014 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2014 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,643 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,247 up and 37,453 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 3 up and 2 down; 111,746 coefficients changed, in wind and solar output rows (109,168 rows)
- Mix: generation share: solar +4.4 points, wind −3.7 points, coal −0.7 points, gas +0.3 points, hydro −0.3 points.

**C19 wind_1_5_w2016** (test C19/wind_1_5_w2016, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2016 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2016 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,798 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,935 up and 36,765 down, hydro starting level 1 up and 1 down, hydro storage balances 1,092 up and 7,668 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,905 coefficients changed, in wind and solar output rows (109,323 rows)
- Mix: generation share: solar +8.9 points, wind −6.5 points, hydro −1.8 points, coal −0.6 points.

**C19 wind_1_5_w2017** (test C19/wind_1_5_w2017, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2017 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down; 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
- Mix: generation share: solar +9.1 points, wind −8.0 points, coal −1.8 points, gas +1.2 points, hydro −0.5 points.

**C19 wind_1_5_w2018** (test C19/wind_1_5_w2018, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2018 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2018 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,717 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,631 up and 37,069 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,897 coefficients changed, in wind and solar output rows (109,242 rows)
- Mix: generation share: solar +5.3 points, wind −4.1 points, hydro −0.9 points, gas −0.6 points, coal +0.2 points.

**C19 wind_1_5_w2019** (test C19/wind_1_5_w2019, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2019 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down; 111,894 coefficients changed, in wind and solar output rows (109,273 rows)
- Mix: generation share: solar +5.4 points, wind −3.7 points, hydro −1.3 points, gas −0.3 points, coal −0.07 points.

**C19 wind_1_5_w2020** (test C19/wind_1_5_w2020, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2020 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2020 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,721 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,249 up and 37,451 down, hydro starting level 1 up and 1 down, hydro storage balances 1,464 up and 7,296 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,859 coefficients changed, in wind and solar output rows (109,246 rows)
- Mix: generation share: solar +7.2 points, wind −6.0 points, hydro −0.7 points, coal −0.3 points, gas −0.2 points.

**C19 wind_1_5_w2021** (test C19/wind_1_5_w2021, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2021 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2021 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,691 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,716 up and 36,984 down, hydro starting level 2 down, hydro storage balances 1,452 up and 7,308 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,877 coefficients changed, in wind and solar output rows (109,216 rows)
- Mix: generation share: solar +6.9 points, wind −5.0 points, hydro −1.4 points, coal −1.0 points, gas +0.5 points.

**C19 wind_1_5_w2022** (test C19/wind_1_5_w2022, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2022 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2022 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,637 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 29,151 up and 36,549 down, hydro starting level 1 up and 1 down, hydro storage balances 1,488 up and 7,272 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,646 coefficients changed, in wind and solar output rows (109,162 rows)
- Mix: generation share: solar +6.2 points, wind −5.3 points, gas −0.8 points, hydro −0.5 points, coal +0.4 points.

**C19 wind_1_5_w2023** (test C19/wind_1_5_w2023, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2023 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 5 down; 111,688 coefficients changed, in wind and solar output rows (109,224 rows)
- Mix: generation share: solar +8.1 points, wind −5.6 points, hydro −2.1 points, gas −1.0 points, coal +0.6 points.

**C19 wind_1_5_w2024** (test C19/wind_1_5_w2024, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2024 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2024 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 179,397 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 28,910 up and 36,790 down, hydro starting level 1 up, hydro storage balances 372 up and 4,008 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 112,067 coefficients changed, in wind and solar output rows (109,302 rows)
- Mix: generation share: solar +9.8 points, wind −7.7 points, hydro −1.4 points, coal −1.1 points, gas +0.3 points.

**C19 wind_1_5_w2025** (test C19/wind_1_5_w2025, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2025 instead of 2011. Expected cost: either.
- Record: new onshore wind capped at 36 GW in total [changing a limit]; weather year 2025 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,589 values) [swapping data]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; right-hand sides changed: hourly demand balances 29,021 up and 36,679 down, hydro starting level 1 up and 1 down, hydro storage balances 744 up and 8,016 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 1 up and 4 down; 111,837 coefficients changed, in wind and solar output rows (109,114 rows)
- Mix: generation share: solar +7.9 points, wind −5.5 points, hydro −1.9 points, gas −0.7 points, coal +0.1 points.

**C19 wind_1_3_w2023_r5** (test C19/wind_1_3_w2023_r5, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.3 GW a year (31.2 GW by 2050); weather year 2023 instead of 2011; everything new is paid off at 5% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 0.777 to 0.811 [cost scaling]; storage annual capital charge of 7 technologies × 0.694 to 0.834 [cost scaling]; transmission annual capital charge × 0.728 [cost scaling]; new onshore wind capped at 31.2 GW in total [changing a limit]; weather year 2023 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,699 values) [swapping data]; discount rate 7% → 5% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 195 down, storage capacity 90 down, transmission capacity 32 down; right-hand sides changed: hourly demand balances 28,385 up and 37,315 down, hydro starting level 2 down, hydro storage balances 1,824 up and 6,936 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 5 down; 111,688 coefficients changed, in wind and solar output rows (109,224 rows)
- Mix: generation share: solar +15.1 points, wind −11.9 points, gas −4.4 points, coal +3.3 points, hydro −2.1 points.

**C19 wind_1_5_w2017_r10** (test C19/wind_1_5_w2017_r10, test file ecee1bd579, model b22ac75d71)

- Label: New onshore wind held to 1.5 GW a year (36 GW by 2050); weather year 2017 instead of 2011; everything new is paid off at 10% a year instead of 7%. Expected cost: either.
- Record: annual capital charge of 7 technologies × 1.32 to 1.39 [cost scaling]; storage annual capital charge of 7 technologies × 1.28 to 1.61 [cost scaling]; transmission annual capital charge × 1.47 [cost scaling]; new onshore wind capped at 36 GW in total [changing a limit]; weather year 2017 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,600 values) [swapping data]; discount rate 7% → 10% [input]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind, floating offshore wind, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxNewBuild 1; costs changed: generating capacity 195 up, storage capacity 90 up, transmission capacity 32 up; right-hand sides changed: hourly demand balances 29,305 up and 36,395 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down; 111,677 coefficients changed, in wind and solar output rows (109,125 rows)
- Mix: generation share: coal −11.2 points, gas +10.9 points, solar +8.3 points, wind −7.6 points, hydro −0.5 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How fast we can build | wind_1_3_w2012 | -0.09 | -0.47 | +0.00 | -0.93 | +13.37 | -11.88 | +0.00 |
| How fast we can build | wind_1_3_w2013 | -0.54 | -0.21 | +0.00 | -1.92 | +14.29 | -11.62 | +0.00 |
| How fast we can build | wind_1_3_w2014 | -0.86 | +0.22 | +0.00 | -0.41 | +10.75 | -9.70 | +0.00 |
| How fast we can build | wind_1_3_w2015 | -0.59 | -0.19 | +0.00 | -1.90 | +14.20 | -11.52 | +0.00 |
| How fast we can build | wind_1_3_w2016 | -1.57 | +0.77 | +0.00 | -1.85 | +15.11 | -12.46 | +0.00 |
| How fast we can build | wind_1_3_w2017 | -1.50 | +0.81 | +0.00 | -0.55 | +14.92 | -13.68 | +0.00 |
| How fast we can build | wind_1_3_w2018 | -0.20 | -0.36 | +0.00 | -0.96 | +11.50 | -9.99 | +0.00 |
| How fast we can build | wind_1_3_w2020 | -0.21 | -0.44 | +0.00 | -0.74 | +12.20 | -10.80 | +0.00 |
| How fast we can build | wind_1_3_w2021 | -1.14 | +0.31 | +0.00 | -1.49 | +13.37 | -11.05 | +0.00 |
| How fast we can build | wind_1_3_w2022 | +0.13 | -0.67 | +0.00 | -0.53 | +12.77 | -11.70 | +0.00 |
| How fast we can build | wind_1_3_w2023 | +0.04 | -0.77 | +0.00 | -2.10 | +14.58 | -11.76 | +0.00 |
| How fast we can build | wind_1_3_w2024 | -1.05 | +0.04 | +0.00 | -1.45 | +15.84 | -13.37 | +0.00 |
| How fast we can build | wind_1_3_w2025 | +0.06 | -0.93 | +0.00 | -1.91 | +14.49 | -11.71 | +0.00 |
| How fast we can build | wind_1_5_w2012 | +0.09 | -0.36 | +0.00 | -0.86 | +6.80 | -5.67 | +0.00 |
| How fast we can build | wind_1_5_w2013 | -0.54 | -0.05 | +0.00 | -1.86 | +7.92 | -5.46 | +0.00 |
| How fast we can build | wind_1_5_w2014 | -0.70 | +0.35 | +0.00 | -0.35 | +4.36 | -3.66 | +0.00 |
| How fast we can build | wind_1_5_w2016 | -0.58 | -0.00 | +0.00 | -1.78 | +8.87 | -6.51 | +0.00 |
| How fast we can build | wind_1_5_w2017 | -1.80 | +1.24 | +0.00 | -0.50 | +9.07 | -8.02 | +0.00 |
| How fast we can build | wind_1_5_w2018 | +0.23 | -0.55 | +0.00 | -0.90 | +5.30 | -4.07 | +0.00 |
| How fast we can build | wind_1_5_w2019 | -0.07 | -0.28 | +0.00 | -1.31 | +5.36 | -3.71 | +0.00 |
| How fast we can build | wind_1_5_w2020 | -0.28 | -0.19 | +0.00 | -0.70 | +7.21 | -6.04 | +0.00 |
| How fast we can build | wind_1_5_w2021 | -0.97 | +0.46 | +0.00 | -1.43 | +6.92 | -4.98 | +0.00 |
| How fast we can build | wind_1_5_w2022 | +0.39 | -0.83 | +0.00 | -0.47 | +6.19 | -5.29 | +0.00 |
| How fast we can build | wind_1_5_w2023 | +0.57 | -0.97 | +0.00 | -2.07 | +8.12 | -5.64 | +0.00 |
| How fast we can build | wind_1_5_w2024 | -1.10 | +0.35 | +0.00 | -1.40 | +9.83 | -7.68 | +0.00 |
| How fast we can build | wind_1_5_w2025 | +0.12 | -0.67 | +0.00 | -1.86 | +7.89 | -5.47 | +0.00 |
| How fast we can build | wind_1_3_w2023_r5 | +3.30 | -4.38 | +0.00 | -2.13 | +15.07 | -11.86 | +0.00 |
| How fast we can build | wind_1_5_w2017_r10 | -11.17 | +10.94 | +0.00 | -0.47 | +8.28 | -7.58 | +0.00 |
