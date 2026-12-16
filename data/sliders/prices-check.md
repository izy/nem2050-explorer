# Slider price book checks

Book: out/prices.json (DataUpLoad2050.gdx sha256 b339b5232aae)

| case | setting | largest relative difference | where |
| --- | --- | --- | --- |
| base | CSIRO | 0.00e+00 |  |
| C05:low | {"rate": 0.03} | 0.00e+00 |  |
| C05:high | {"rate": 0.1} | 0.00e+00 |  |
| C13:low | {"gas": 9.3386865119637} | 0.00e+00 |  |
| C13:high | {"gas": 17.44741429983381} | 0.00e+00 |  |
| C05:rate_5 | {"rate": 0.05} | 0.00e+00 |  |
| C05:r3_gas_low | {"gas": 9.3386865119637, "rate": 0.03} | 0.00e+00 |  |
| C05:r3_gas_high | {"gas": 17.44741429983381, "rate": 0.03} | 0.00e+00 |  |
| C05:r10_gas_low | {"gas": 9.3386865119637, "rate": 0.1} | 0.00e+00 |  |
| C05:r10_gas_high | {"gas": 17.44741429983381, "rate": 0.1} | 0.00e+00 |  |
| C04:low | {"life": "cap25"} | 3.76e-15 | sto BattStor02|SESA: 46464.45173879013 vs 46464.451738789954 |
| C04:plus_10 | {"life": {"plus": 10}} | 0.00e+00 |  |
| C05:r4_gas_15_5 | {"gas": 15.5, "rate": 0.04} | 1.98e-16 | gen CCGTgasCCS|CQ: 143.67353564341684 vs 143.67353564341687 |
| C05:r8_5_gas_11_5_life_5 | {"gas": 11.5, "life": {"plus": 5}, "rate": 0.085} | 0.00e+00 |  |
| C05:r6_life_low | {"life": "cap25", "rate": 0.06} | 0.00e+00 |  |
| C20:no_target | {"carbon": 0.0} | 0.00e+00 |  |
| C20:low | {"carbon": 35.0} | 0.00e+00 |  |
| C20:high_lower | {"carbon": 316.0} | 0.00e+00 |  |
| C20:high | {"carbon": 517.0} | 0.00e+00 |  |
| C20:price_150 | {"carbon": 150.0} | 0.00e+00 |  |
| C20:price_150_r3 | {"carbon": 150.0, "rate": 0.03} | 0.00e+00 |  |
| C20:price_150_r10 | {"carbon": 150.0, "rate": 0.1} | 0.00e+00 |  |
| C20:price_150_gas_low | {"carbon": 150.0, "gas": 9.3386865119637} | 0.00e+00 |  |
| C20:price_150_gas_high | {"carbon": 150.0, "gas": 17.44741429983381} | 0.00e+00 |  |
| C20:price_80_r5 | {"carbon": 80.0, "rate": 0.05} | 0.00e+00 |  |
| C20:price_250_gas_11_5 | {"carbon": 250.0, "gas": 11.5} | 0.00e+00 |  |
| C20:low_upper | {"carbon": 40.0} | 0.00e+00 |  |
| C01:csiro | {"nuclear": "csiro"} | 0.00e+00 |  |
| C02:low | {"nuclear": "csiro", "nuclear_cost": 6700000.0} | 0.00e+00 |  |
| C02:high | {"nuclear": "csiro", "nuclear_cost": 24000000.0} | 0.00e+00 |  |
| C01:csiro_r3 | {"nuclear": "csiro", "rate": 0.03} | 0.00e+00 |  |
| C01:csiro_r10 | {"nuclear": "csiro", "rate": 0.1} | 0.00e+00 |  |
| C01:csiro_r5_gas_15_5 | {"gas": 15.5, "nuclear": "csiro", "rate": 0.05} | 1.98e-16 | gen CCGTgasCCS|CQ: 143.67353564341684 vs 143.67353564341687 |
| C02:cost_15000 | {"nuclear": "csiro", "nuclear_cost": 15000000.0} | 0.00e+00 |  |
| C01:low | {"nuclear": "low"} | 0.00e+00 |  |
| C01:high | {"nuclear": "high"} | 0.00e+00 |  |
| C01:csiro_no_target | {"carbon": 0.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C01:csiro_price_316 | {"carbon": 316.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C01:csiro_price_100 | {"carbon": 100.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_75 | {"carbon": 75.0} | 0.00e+00 |  |
| C20:price_250 | {"carbon": 250.0} | 0.00e+00 |  |
| C20:price_400 | {"carbon": 400.0} | 0.00e+00 |  |
| C20:price_316_r3 | {"carbon": 316.0, "rate": 0.03} | 0.00e+00 |  |
| C20:price_316_r10 | {"carbon": 316.0, "rate": 0.1} | 0.00e+00 |  |
| C20:price_316_gas_low | {"carbon": 316.0, "gas": 9.3386865119637} | 0.00e+00 |  |
| C20:price_316_gas_high | {"carbon": 316.0, "gas": 17.44741429983381} | 0.00e+00 |  |
| C20:price_35_r3 | {"carbon": 35.0, "rate": 0.03} | 0.00e+00 |  |
| C20:price_35_r10 | {"carbon": 35.0, "rate": 0.1} | 0.00e+00 |  |
| C05:r3_life_plus_10 | {"life": {"plus": 10}, "rate": 0.03} | 0.00e+00 |  |
| C05:r10_life_low | {"life": "cap25", "rate": 0.1} | 0.00e+00 |  |
| C05:rate_8_5 | {"rate": 0.085} | 0.00e+00 |  |
| C05:r5_gas_high | {"gas": 17.44741429983381, "rate": 0.05} | 0.00e+00 |  |
| C02:low_r10 | {"nuclear": "csiro", "nuclear_cost": 6700000.0, "rate": 0.1} | 0.00e+00 |  |
| C02:high_r3 | {"nuclear": "csiro", "nuclear_cost": 24000000.0, "rate": 0.03} | 0.00e+00 |  |
| C01:csiro_gas_low | {"gas": 9.3386865119637, "nuclear": "csiro"} | 0.00e+00 |  |
| C01:csiro_gas_high | {"gas": 17.44741429983381, "nuclear": "csiro"} | 0.00e+00 |  |
| C01:csiro_price_150 | {"carbon": 150.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C01:csiro_price_517 | {"carbon": 517.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C11:low | {"tx": 0.75} | 0.00e+00 |  |
| C11:high | {"tx": 2.0} | 0.00e+00 |  |
| C11:tx_1_5 | {"tx": 1.5} | 0.00e+00 |  |
| C11:tx_2_r3 | {"rate": 0.03, "tx": 2.0} | 0.00e+00 |  |
| C11:tx_0_75_r10 | {"rate": 0.1, "tx": 0.75} | 0.00e+00 |  |
| C11:tx_1_5_price_150 | {"carbon": 150.0, "tx": 1.5} | 0.00e+00 |  |
| C01:csiro_tx_2 | {"nuclear": "csiro", "tx": 2.0} | 0.00e+00 |  |
| C11:tx_1_25_gas_15_5 | {"gas": 15.5, "tx": 1.25} | 1.98e-16 | gen CCGTgasCCS|CQ: 143.67353564341684 vs 143.67353564341687 |
| C11:tx_1_75_r5 | {"rate": 0.05, "tx": 1.75} | 0.00e+00 |  |
| C11:tx_1_5_price_100 | {"carbon": 100.0, "tx": 1.5} | 0.00e+00 |  |
| C12:renewables_low | {"renewables": -1.0} | 0.00e+00 |  |
| C12:renewables_high | {"renewables": 1.0} | 0.00e+00 |  |
| C12:renewables_low_r10 | {"rate": 0.1, "renewables": -1.0} | 0.00e+00 |  |
| C12:renewables_high_r3 | {"rate": 0.03, "renewables": 1.0} | 0.00e+00 |  |
| C12:renewables_low_tx_2 | {"renewables": -1.0, "tx": 2.0} | 0.00e+00 |  |
| C12:renewables_low_price_150 | {"carbon": 150.0, "renewables": -1.0} | 0.00e+00 |  |
| C12:renewables_high_price_150 | {"carbon": 150.0, "renewables": 1.0} | 0.00e+00 |  |
| C01:csiro_renewables_low | {"nuclear": "csiro", "renewables": -1.0} | 0.00e+00 |  |
| C12:renewables_m0_5_r5 | {"rate": 0.05, "renewables": -0.5} | 0.00e+00 |  |
| C12:renewables_p0_5_tx_1_5 | {"renewables": 0.5, "tx": 1.5} | 0.00e+00 |  |
| C12:renewables_low_price_316 | {"carbon": 316.0, "renewables": -1.0} | 0.00e+00 |  |
| C01:csiro_renewables_m0_5 | {"nuclear": "csiro", "renewables": -0.5} | 0.00e+00 |  |

## Against the built linopy model's objective

| case | largest relative difference | where |
| --- | --- | --- |
| base | 2.19e-16 | sto HydPump10|WNV: 33165.39088393876 vs 33165.390883938766 |
| C12:renewables_low_tx_2 | 2.20e-16 | sto BattStor02|SNW: 33103.06011204935 vs 33103.06011204936 |
| C11:tx_1_5_price_150 | 2.19e-16 | sto HydPump10|WNV: 33165.39088393876 vs 33165.390883938766 |

All within 1e-9.
