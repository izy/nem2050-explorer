# Trial batch results: batch-b.json, from Ren70

Base (GPU): total cost 32,447.3 $m a year (the solve's objective); 32,149.9 $m and 127.47 $/MWh in the SEM reporting view; hourly balance worst 0.541 MW.

| Assumption | Case | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC re-check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Discount rate | aemo_by_technology | +2,449 | +7.55 | up | pass | 0.348 | agrees (-0.0015%) | yes |
| Emissions framing | low | +1,624 | +5.01 | either | pass | 0.126 | agrees (-0.0015%) | yes |
| Emissions framing | high | +7,645 | +23.56 | either | pass | 0.073 | agrees (-0.0015%) | yes |
| Emissions framing | low_upper | +1,799 | +5.54 | either | pass | 0.078 | agrees (-0.0010%) | yes |
| Emissions framing | high_lower | +6,572 | +20.26 | either | pass | 0.013 | agrees (-0.0014%) | yes |
| Emissions framing | intensity | +2,597 | +8.00 | either | pass | 0.017 | agrees (-0.0014%) | yes |
| Gas price and supply | low | -2,370 | -7.31 | down | pass | 0.033 | covered by the batch | yes |
| Gas price and supply | high | +847 | +2.61 | up | pass | 0.273 | covered by the batch | yes |
| Gas price and supply | supply_cap | +330 | +1.02 | up | pass | 0.012 | covered by the batch | yes |
| Transmission and renewable zone costs | low | -508 | -1.57 | down | pass | 0.054 | covered by the batch | yes |
| Transmission and renewable zone costs | high | +1,782 | +5.49 | up | pass | 0.268 | covered by the batch | yes |

## For review

- Held: none.
- Biggest movers: C20 high (+23.56%), C20 high_lower (+20.26%), C20 intensity (+8.00%)

## Label and change record

**C05 aemo_by_technology** (test C05/aemo_by_technology, test file 3c82a2d4e1, model c06f9981f1)

- Label: Finance cost by technology, as AEMO sets it: 7% to 10.5% a year depending on the technology (coal and gas dearest) instead of 7% for all; transmission stays at 7%. Expected cost: up.
- Record: annual capital charge of 6 technologies × 1.05 to 1.46 [cost scaling]; storage annual capital charge of 7 technologies × 1.09 to 1.28 [cost scaling]; annual capital charge of black coal with CCS, combined-cycle gas with CCS, fixed offshore wind and floating offshore wind changed, but they are not allowed (no effect) [input]
- Built model: costs changed: generating capacity 150 up, storage capacity 90 up
- Mix: generation share: gas +17.6 points, coal −17.6 points, wind −1.3 points, solar +1.2 points, hydro +0.08 points.

**C20 low** (test C20/low, test file 3c82a2d4e1, model c06f9981f1)

- Label: A carbon price instead of the target: the requirement that fossil fuels supply 30% of energy (what makes this Renewable 70%) is removed, and fossil generation pays 35 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 35 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −10.9 points, solar +5.7 points, gas +2.7 points, wind +2.6 points, hydro −0.1 points.

**C20 high** (test C20/high, test file 3c82a2d4e1, model c06f9981f1)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 517 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 517 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +16.8 points, gas −9.0 points, hydrogen +5.5 points, wind +5.0 points, hydro −0.8 points.

**C20 low_upper** (test C20/low_upper, test file 3c82a2d4e1, model c06f9981f1)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 40 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 40 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −11.5 points, solar +6.3 points, wind +2.7 points, gas +2.6 points, hydro −0.1 points.

**C20 high_lower** (test C20/high_lower, test file 3c82a2d4e1, model c06f9981f1)

- Label: A carbon price instead of the target: the 30% fossil share requirement is removed, and fossil generation pays 316 $ a tonne of CO2e. Expected cost: either.
- Record: carbon price of 316 $/tCO2e on every tonne emitted [cost scaling]; fossil share target removed [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,626 and 3,351,210; rows removed: fossil share ceiling 1, fossil share floor 1; costs changed: hourly generation 525,600 up
- Mix: generation share: coal −17.6 points, solar +15.8 points, wind +5.3 points, gas −2.8 points, hydro −0.8 points.

**C20 intensity** (test C20/intensity, test file 3c82a2d4e1, model c06f9981f1)

- Label: An emissions limit instead of the target: the 30% fossil share requirement is removed, and emissions are held to at most 0.05 tonnes of CO2e per MWh on average. Expected cost: either.
- Record: fossil share target removed [changing a limit]; emissions intensity limit added (the data's 2025-26 limit) [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,627 and 3,351,210; rows added: ConMaxEmisIntensity 1; rows removed: fossil share ceiling 1, fossil share floor 1
- Mix: generation share: coal −17.6 points, solar +15.5 points, wind +5.1 points, gas −2.3 points, hydro −0.7 points.

**C13 low** (test C13/low, test file 3c82a2d4e1, model c06f9981f1)

- Label: Cheaper gas: 9.34 $/GJ instead of 13.39 $/GJ (GenCost's low 2050 price). Expected cost: down.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 0.697 [cost scaling]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: hourly generation 262,800 down
- Mix: generation share: gas +17.8 points, coal −17.6 points, wind −0.3 points, hydro +0.08 points.

**C13 high** (test C13/high, test file 3c82a2d4e1, model c06f9981f1)

- Label: Dearer gas: 17.45 $/GJ instead of 13.39 $/GJ (GenCost's high 2050 price). Expected cost: up.
- Record: fuel price of combined-cycle gas, gas engines and open-cycle gas × 1.3 [cost scaling]; fuel price of combined-cycle gas with CCS changed, but it is not allowed (no effect) [input]
- Built model: costs changed: hourly generation 262,800 up
- Mix: generation share: gas −3.8 points, coal +3.7 points, solar +1.3 points, wind −1.1 points.

**C13 supply_cap** (test C13/supply_cap, test file 3c82a2d4e1, model c06f9981f1)

- Label: Limited gas: all gas-fired power stations together may generate at most 13.2 TWh a year, the NEM's 2022 level. Expected cost: up.
- Record: gas-fired generation capped at 13.2 TWh a year [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210; rows added: ConMaxGasGeneration 1
- Mix: generation share: gas −5.1 points, coal +4.8 points, solar +1.9 points, wind −1.6 points.

**C11 low** (test C11/low, test file 3c82a2d4e1, model c06f9981f1)

- Label: Cheaper transmission: new interconnectors and renewable zone connections cost a quarter less. Expected cost: down.
- Record: renewable zone transmission cost in 13 places × 0.75 [cost scaling]; interconnector cost in 32 places × 0.75 [cost scaling]
- Built model: costs changed: generating capacity 52 down, transmission capacity 32 down
- Mix: generation share: gas −1.4 points, coal +1.1 points, wind +0.3 points.

**C11 high** (test C11/high, test file 3c82a2d4e1, model c06f9981f1)

- Label: Dearer transmission: new interconnectors and renewable zone connections cost twice as much. Expected cost: up.
- Record: renewable zone transmission cost in 13 places × 2 [cost scaling]; interconnector cost in 32 places × 2 [cost scaling]
- Built model: costs changed: generating capacity 52 up, transmission capacity 32 up
- Mix: generation share: gas +1.8 points, coal −1.7 points, solar −0.9 points, wind +0.8 points.

Mix thresholds (largest GPU and NUC generation share gap, points): Coal 0.006, Gas 0.012, Hydro 0.072, Hydrogen 0.004, Nuclear 0.0, Solar 0.026, Wind 0.041.

Generation share change against the base, percentage points (GPU):

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Discount rate | aemo_by_technology | -17.58 | +17.63 | +0.00 | +0.08 | +1.21 | -1.33 | +0.00 |
| Emissions framing | low | -10.90 | +2.71 | +0.00 | -0.10 | +5.72 | +2.56 | +0.00 |
| Emissions framing | high | -17.58 | -8.96 | +5.54 | -0.81 | +16.80 | +5.02 | +0.00 |
| Emissions framing | low_upper | -11.54 | +2.64 | +0.00 | -0.12 | +6.35 | +2.66 | +0.00 |
| Emissions framing | high_lower | -17.58 | -2.76 | +0.00 | -0.76 | +15.82 | +5.28 | +0.00 |
| Emissions framing | intensity | -17.58 | -2.32 | +0.00 | -0.68 | +15.52 | +5.06 | +0.00 |
| Gas price and supply | low | -17.58 | +17.83 | +0.00 | +0.08 | -0.01 | -0.32 | +0.00 |
| Gas price and supply | high | +3.66 | -3.84 | +0.00 | -0.02 | +1.28 | -1.07 | +0.00 |
| Gas price and supply | supply_cap | +4.81 | -5.07 | +0.00 | -0.02 | +1.86 | -1.58 | +0.00 |
| Transmission and renewable zone costs | low | +1.09 | -1.35 | +0.00 | +0.00 | -0.01 | +0.26 | +0.00 |
| Transmission and renewable zone costs | high | -1.74 | +1.81 | +0.00 | +0.04 | -0.91 | +0.80 | +0.00 |

NUC re-checks against the GPU answers:

| Case | Total cost GPU vs NUC | Reporting-view cost | Rows within allowance | NUC ended | Agrees |
| --- | --- | --- | --- | --- | --- |
| base | -0.0014% | -0.0017% | 46/46 | Optimal | yes |
| C05 aemo_by_technology | -0.0015% | -0.0015% | 46/46 | Optimal | yes |
| C20 low | -0.0015% | -0.0026% | 46/46 | Optimal | yes |
| C20 high | -0.0015% | +0.0010% | 46/46 | Optimal | yes |
| C20 low_upper | -0.0010% | -0.0008% | 46/46 | Optimal | yes |
| C20 high_lower | -0.0014% | -0.0006% | 46/46 | Optimal | yes |
| C20 intensity | -0.0014% | -0.0014% | 46/46 | Optimal | yes |
