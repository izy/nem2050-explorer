# Slider estimator: checks

Stored systems priced at their own settings: worst difference 1.27e-10, in total cost (against the solve), in cost as CSIRO reports it (against results.csv's csiro_reporting view), and the page's sums against row-by-row pricing.

Held back: total cost is what the model minimises (carbon payments included), so the estimate can be above it, never below (to the solver's 1e-4); the reported cost (no carbon payments, coal at CSIRO's report price) is what the page and the cards show. The check takes the larger of the two errors.

| held back | total, $m a year | estimate | error | reported, $m a year | estimate | error | estimated from |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C05:r4_gas_15_5 | 25,478.8 | 25,484.2 | +0.021% | 25,091.7 | 25,097.4 | +0.023% | C05:r3_life_plus_10 |
| C05:r8_5_gas_11_5_life_5 | 33,940.7 | 33,943.5 | +0.008% | 33,940.7 | 33,943.5 | +0.008% | C05:high |
| C05:r6_life_low | 30,465.8 | 30,474.7 | +0.029% | 30,154.2 | 30,170.4 | +0.054% | C04:by_record |
| C20:price_80_r5 | 30,048.0 | 30,074.4 | +0.088% | 28,707.7 | 28,684.5 | -0.081% | C20:price_150 |
| C20:price_250_gas_11_5 | 37,710.2 | 37,714.2 | +0.011% | 33,957.0 | 33,960.5 | +0.010% | C20:price_150_gas_high |
| C01:csiro_r5_gas_15_5 | 30,401.1 | 30,428.7 | +0.091% | 30,015.1 | 30,057.2 | +0.140% | C01:csiro_gas_high |
| C02:cost_15000 | 38,598.6 | 38,598.6 | -0.000% | 38,278.0 | 38,278.0 | -0.000% | C02:high |
| C01:csiro_price_100 | 38,980.7 | 39,041.0 | +0.155% | 37,094.2 | 37,396.2 | +0.814% | C01:csiro_price_150 |
| C20:low_upper (published card, another solve) | | | | 32,822.4 | 32,653.4 | -0.515% | C20:low |
| C01:low (published card, another solve) | | | | 33,127.8 | 33,127.7 | -0.000% | C04:nuclear_60 |
| C01:high (published card, another solve) | | | | 36,728.9 | 36,729.0 | +0.000% | C04:nuclear_60 |

Held back: 8 runs, mean error 0.142%, worst 0.814%: under 1% of total cost. Lowest signed error: total -0.000%, reported -0.081%.

By combination of limits (S0 CSIRO's fixed share; S1 no share target, a carbon price; S2 the first nuclear plants; S3 both): S0 3 held back, worst 0.054%, shown; S1 3 held back, worst 0.515%, shown; S2 4 held back, worst 0.140%, shown; S3 1 held back, worst 0.814%, shown. The page shows the combinations that pass: 11 runs held back, worst 0.814%.
