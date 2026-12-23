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
| C02:low | {"nuclear": "low", "nuclear_cost": 6700000.0} | 1.11e-14 | const: 2921854166.777314 vs 2921854166.7773466 |
| C02:high | {"nuclear": "low", "nuclear_cost": 24000000.0} | 4.61e-15 | const: 7036141271.991828 vs 7036141271.99186 |
| C01:csiro_r3 | {"nuclear": "csiro", "rate": 0.03} | 0.00e+00 |  |
| C01:csiro_r10 | {"nuclear": "csiro", "rate": 0.1} | 0.00e+00 |  |
| C01:csiro_r5_gas_15_5 | {"gas": 15.5, "nuclear": "csiro", "rate": 0.05} | 1.98e-16 | gen CCGTgasCCS|CQ: 143.67353564341684 vs 143.67353564341687 |
| C02:cost_15000 | {"nuclear": "csiro", "nuclear_cost": 15000000.0} | 0.00e+00 |  |
| C01:low | {"nuclear": "low"} | 9.11e-15 | const: 3612959272.4277983 vs 3612959272.427831 |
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
| C01:csiro_price_50 | {"carbon": 50.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C01:csiro_price_250 | {"carbon": 250.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C01:csiro_price_150_r3 | {"carbon": 150.0, "nuclear": "csiro", "rate": 0.03} | 0.00e+00 |  |
| C01:csiro_price_150_r10 | {"carbon": 150.0, "nuclear": "csiro", "rate": 0.1} | 0.00e+00 |  |
| C01:csiro_price_150_gas_low | {"carbon": 150.0, "gas": 9.3386865119637, "nuclear": "csiro"} | 0.00e+00 |  |
| C01:csiro_price_150_gas_high | {"carbon": 150.0, "gas": 17.44741429983381, "nuclear": "csiro"} | 0.00e+00 |  |
| C01:csiro_price_75_r5 | {"carbon": 75.0, "nuclear": "csiro", "rate": 0.05} | 0.00e+00 |  |
| C01:csiro_price_200_gas_15_5 | {"carbon": 200.0, "gas": 15.5, "nuclear": "csiro"} | 1.88e-16 | gen CCGTgasCCS|WNV: 151.54119130371316 vs 151.5411913037132 |
| C20:price_20 | {"carbon": 20.0} | 0.00e+00 |  |
| C20:price_50 | {"carbon": 50.0} | 0.00e+00 |  |
| C20:price_75_r3 | {"carbon": 75.0, "rate": 0.03} | 0.00e+00 |  |
| C20:price_75_r10 | {"carbon": 75.0, "rate": 0.1} | 0.00e+00 |  |
| C20:price_55_gas_15_5 | {"carbon": 55.0, "gas": 15.5} | 1.95e-16 | gen CCGTgasCCS|WNV: 145.83714094999831 vs 145.83714094999834 |
| C02:cost_5800 | {"nuclear": "csiro", "nuclear_cost": 5800000.0} | 0.00e+00 |  |
| C02:cost_5800_price_150 | {"carbon": 150.0, "nuclear": "csiro", "nuclear_cost": 5800000.0} | 0.00e+00 |  |
| C02:cost_6200_r10 | {"nuclear": "csiro", "nuclear_cost": 6200000.0, "rate": 0.1} | 0.00e+00 |  |
| C02:cost_6000_price_100 | {"carbon": 100.0, "nuclear": "csiro", "nuclear_cost": 6000000.0} | 0.00e+00 |  |
| C04:by_record_r3 | {"life": "by_record", "rate": 0.03} | 0.00e+00 |  |
| C04:by_record_r10 | {"life": "by_record", "rate": 0.1} | 0.00e+00 |  |
| C04:by_record_r5_gas_15_5 | {"gas": 15.5, "life": "by_record", "rate": 0.05} | 1.98e-16 | gen CCGTgasCCS|CQ: 143.67353564341684 vs 143.67353564341687 |
| C04:by_record_price_100 | {"carbon": 100.0, "life": "by_record"} | 3.76e-15 | sto BattStor02|SESA: 46464.45173879013 vs 46464.451738789954 |
| C01:csiro_by_record | {"life": "by_record", "nuclear": "csiro"} | 3.76e-15 | sto BattStor02|SESA: 46464.45173879013 vs 46464.451738789954 |
| C04:by_record | {"life": "by_record"} | 3.76e-15 | sto BattStor02|SESA: 46464.45173879013 vs 46464.451738789954 |
| C05:tx_4 | {"tx": 0.606909} | 0.00e+00 |  |
| C05:tx_5 | {"tx": 0.727964} | 0.00e+00 |  |
| C02:cost_25000 | {"nuclear": "csiro", "nuclear_cost": 25000000.0} | 0.00e+00 |  |
| C02:cost_25000_price_150 | {"carbon": 150.0, "nuclear": "csiro", "nuclear_cost": 25000000.0} | 0.00e+00 |  |
| C02:cost_24500_r10 | {"nuclear": "csiro", "nuclear_cost": 24500000.0, "rate": 0.1} | 0.00e+00 |  |
| C02:cost_24800_price_100 | {"carbon": 100.0, "nuclear": "csiro", "nuclear_cost": 24800000.0} | 0.00e+00 |  |
| C02:cost_31000 | {"nuclear": "low", "nuclear_cost": 31000000.0} | 3.73e-15 | const: 8700881719.188452 vs 8700881719.188484 |
| C02:cost_31000_price_150 | {"carbon": 150.0, "nuclear": "csiro", "nuclear_cost": 31000000.0} | 0.00e+00 |  |
| C02:cost_28000_r10 | {"nuclear": "csiro", "nuclear_cost": 28000000.0, "rate": 0.1} | 0.00e+00 |  |
| C02:cost_30000_price_100 | {"carbon": 100.0, "nuclear": "csiro", "nuclear_cost": 30000000.0} | 0.00e+00 |  |
| C01:csiro_tx_0_75 | {"nuclear": "csiro", "tx": 0.75} | 0.00e+00 |  |
| C01:csiro_renewables_high | {"nuclear": "csiro", "renewables": 1.0} | 0.00e+00 |  |
| C01:csiro_tx_2_price_150 | {"carbon": 150.0, "nuclear": "csiro", "tx": 2.0} | 0.00e+00 |  |
| C01:csiro_renewables_low_price_150 | {"carbon": 150.0, "nuclear": "csiro", "renewables": -1.0} | 0.00e+00 |  |
| C01:csiro_tx_1_5 | {"nuclear": "csiro", "tx": 1.5} | 0.00e+00 |  |
| C01:csiro_renewables_p0_5 | {"nuclear": "csiro", "renewables": 0.5} | 0.00e+00 |  |
| C01:csiro_tx_1_5_price_100 | {"carbon": 100.0, "nuclear": "csiro", "tx": 1.5} | 0.00e+00 |  |
| C01:csiro_renewables_m0_5_price_100 | {"carbon": 100.0, "nuclear": "csiro", "renewables": -0.5} | 0.00e+00 |  |
| C11:tx_2_price_100 | {"carbon": 100.0, "tx": 2.0} | 0.00e+00 |  |
| C12:renewables_high_price_100 | {"carbon": 100.0, "renewables": 1.0} | 0.00e+00 |  |
| C20:price_75_gas_low | {"carbon": 75.0, "gas": 9.3386865119637} | 0.00e+00 |  |
| C20:price_35_gas_high | {"carbon": 35.0, "gas": 17.44741429983381} | 0.00e+00 |  |
| C01:csiro_by_record_price_150 | {"carbon": 150.0, "life": "by_record", "nuclear": "csiro"} | 3.76e-15 | sto BattStor02|SESA: 46464.45173879013 vs 46464.451738789954 |
| C11:tx_0_75_renewables_high_gas_high | {"gas": 17.44741429983381, "renewables": 1.0, "tx": 0.75} | 0.00e+00 |  |
| C11:tx_1_5_price_50 | {"carbon": 50.0, "tx": 1.5} | 0.00e+00 |  |
| C12:renewables_m0_5_price_150 | {"carbon": 150.0, "renewables": -0.5} | 0.00e+00 |  |
| C20:price_100_gas_13_r5 | {"carbon": 100.0, "gas": 13.0, "rate": 0.05} | 0.00e+00 |  |
| C20:price_40_gas_15_5 | {"carbon": 40.0, "gas": 15.5} | 1.96e-16 | gen CCGTgasCCS|WNV: 145.2470667754761 vs 145.24706677547613 |
| C01:csiro_by_record_price_100 | {"carbon": 100.0, "life": "by_record", "nuclear": "csiro"} | 3.76e-15 | sto BattStor02|SESA: 46464.45173879013 vs 46464.451738789954 |
| C11:tx_1_5_renewables_m0_5_r5_gas_15 | {"gas": 15.0, "rate": 0.05, "renewables": -0.5, "tx": 1.5} | 0.00e+00 |  |
| C11:tx_1_25_renewables_p0_5_by_record | {"life": "by_record", "renewables": 0.5, "tx": 1.25} | 3.72e-15 | sto BattStor02|TAS: 46935.390964286256 vs 46935.39096428608 |
| C02:cost_15000_tx_1_5_renewables_m0_5_price_100 | {"carbon": 100.0, "nuclear": "csiro", "nuclear_cost": 15000000.0, "renewables": -0.5, "tx": 1.5} | 0.00e+00 |  |
| C04:low_price_100 | {"carbon": 100.0, "life": "cap25"} | 3.76e-15 | sto BattStor02|SESA: 46464.45173879013 vs 46464.451738789954 |
| C04:plus_10_price_100 | {"carbon": 100.0, "life": {"plus": 10}} | 0.00e+00 |  |
| C01:csiro_cap25 | {"life": "cap25", "nuclear": "csiro"} | 3.76e-15 | sto BattStor02|SESA: 46464.45173879013 vs 46464.451738789954 |
| C01:csiro_plus_10_price_150 | {"carbon": 150.0, "life": {"plus": 10}, "nuclear": "csiro"} | 0.00e+00 |  |
| C04:plus_10_r5 | {"life": {"plus": 10}, "rate": 0.05} | 0.00e+00 |  |
| C04:plus_5_price_50 | {"carbon": 50.0, "life": {"plus": 5}} | 0.00e+00 |  |
| C01:csiro_plus_5 | {"life": {"plus": 5}, "nuclear": "csiro"} | 0.00e+00 |  |
| C01:csiro_cap25_price_100 | {"carbon": 100.0, "life": "cap25", "nuclear": "csiro"} | 3.76e-15 | sto BattStor02|SESA: 46464.45173879013 vs 46464.451738789954 |
| C01:low_price_100 | {"carbon": 100.0, "nuclear": "low"} | 0.00e+00 |  |
| C01:high_price_150 | {"carbon": 150.0, "nuclear": "high"} | 0.00e+00 |  |
| C01:csiro_gas_15_5_r10 | {"gas": 15.5, "nuclear": "csiro", "rate": 0.1} | 1.98e-16 | gen CCGTgasCCS|CQ: 143.67353564341684 vs 143.67353564341687 |
| C01:csiro_price_100_gas_13 | {"carbon": 100.0, "gas": 13.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_45_gas_16 | {"carbon": 45.0, "gas": 16.0} | 0.00e+00 |  |
| C20:price_60_gas_14_5 | {"carbon": 60.0, "gas": 14.5} | 0.00e+00 |  |
| C20:price_30_gas_15 | {"carbon": 30.0, "gas": 15.0} | 0.00e+00 |  |
| C20:price_80_gas_15_5 | {"carbon": 80.0, "gas": 15.5} | 3.87e-16 | gen CCGTgasCCS|CQ: 147.0416233501801 vs 147.04162335018015 |
| C20:price_120_gas_14 | {"carbon": 120.0, "gas": 14.0} | 0.00e+00 |  |
| C20:price_50_gas_16_5_r6 | {"carbon": 50.0, "gas": 16.5, "rate": 0.06} | 0.00e+00 |  |
| C20:price_70_gas_14 | {"carbon": 70.0, "gas": 14.0} | 0.00e+00 |  |
| C20:price_35_gas_14_5_r8 | {"carbon": 35.0, "gas": 14.5, "rate": 0.08} | 0.00e+00 |  |
| C01:csiro_renewables_low_price_75 | {"carbon": 75.0, "nuclear": "csiro", "renewables": -1.0} | 0.00e+00 |  |
| C01:csiro_renewables_m0_25_price_50 | {"carbon": 50.0, "nuclear": "csiro", "renewables": -0.25} | 0.00e+00 |  |
| C20:price_150_gas_15_5 | {"carbon": 150.0, "gas": 15.5} | 1.90e-16 | gen CCGTgasCCS|WNV: 149.57427738863908 vs 149.5742773886391 |
| C20:price_20_gas_16 | {"carbon": 20.0, "gas": 16.0} | 0.00e+00 |  |
| C20:price_200_gas_12 | {"carbon": 200.0, "gas": 12.0} | 0.00e+00 |  |
| C20:price_90_gas_14_r9 | {"carbon": 90.0, "gas": 14.0, "rate": 0.09} | 0.00e+00 |  |
| C11:tx_1_25_price_60_gas_15 | {"carbon": 60.0, "gas": 15.0, "tx": 1.25} | 0.00e+00 |  |
| C12:renewables_p0_5_price_80_gas_14 | {"carbon": 80.0, "gas": 14.0, "renewables": 0.5} | 0.00e+00 |  |
| C01:csiro_renewables_m0_5_price_200 | {"carbon": 200.0, "nuclear": "csiro", "renewables": -0.5} | 0.00e+00 |  |
| C20:price_25_gas_12_5 | {"carbon": 25.0, "gas": 12.5} | 0.00e+00 |  |
| C20:price_110_gas_16 | {"carbon": 110.0, "gas": 16.0} | 0.00e+00 |  |
| C20:price_65_gas_13_5_r8 | {"carbon": 65.0, "gas": 13.5, "rate": 0.08} | 0.00e+00 |  |
| C04:by_record_price_45_gas_15_5 | {"carbon": 45.0, "gas": 15.5, "life": "by_record"} | 3.76e-15 | sto BattStor02|SESA: 46464.45173879013 vs 46464.451738789954 |
| C11:tx_0_75_renewables_m0_5_price_55_gas_14 | {"carbon": 55.0, "gas": 14.0, "renewables": -0.5, "tx": 0.75} | 0.00e+00 |  |
| C01:csiro_renewables_m0_75_price_75 | {"carbon": 75.0, "nuclear": "csiro", "renewables": -0.75} | 0.00e+00 |  |
| C01:csiro_price_85_gas_15_5 | {"carbon": 85.0, "gas": 15.5, "nuclear": "csiro"} | 1.93e-16 | gen CCGTgasCCS|WNV: 147.01728929904277 vs 147.0172892990428 |
| C11:corner_dear | {"gas": 17.44741429983381, "life": "cap25", "rate": 0.1, "renewables": 1.0, "tx": 2.0} | 0.00e+00 |  |
| C11:corner_cheap | {"gas": 9.3386865119637, "life": {"plus": 10}, "rate": 0.03, "renewables": -1.0, "tx": 0.75} | 0.00e+00 |  |
| C20:corner_dear_price_400 | {"carbon": 400.0, "gas": 17.44741429983381, "life": "cap25", "rate": 0.1, "renewables": 1.0, "tx": 2.0} | 0.00e+00 |  |
| C20:corner_cheap_price_50 | {"carbon": 50.0, "gas": 9.3386865119637, "life": {"plus": 10}, "rate": 0.03, "renewables": -1.0, "tx": 0.75} | 0.00e+00 |  |
| C02:corner_dear_31000 | {"gas": 17.44741429983381, "life": "cap25", "nuclear": "csiro", "nuclear_cost": 31000000.0, "rate": 0.1, "renewables": 1.0, "tx": 2.0} | 0.00e+00 |  |
| C02:corner_cheap_6700 | {"gas": 9.3386865119637, "life": {"plus": 10}, "nuclear": "csiro", "nuclear_cost": 6700000.0, "rate": 0.03, "renewables": -1.0, "tx": 0.75} | 0.00e+00 |  |
| C11:near_dear | {"gas": 16.5, "life": "cap25", "rate": 0.09, "renewables": 0.75, "tx": 1.75} | 0.00e+00 |  |
| C11:near_cheap | {"gas": 10.5, "life": {"plus": 5}, "rate": 0.04, "renewables": -0.75, "tx": 0.85} | 0.00e+00 |  |
| C20:near_dear_price_200 | {"carbon": 200.0, "gas": 16.0, "life": "cap25", "rate": 0.09, "renewables": 0.75, "tx": 1.75} | 0.00e+00 |  |
| C20:near_cheap_price_75 | {"carbon": 75.0, "gas": 10.5, "life": {"plus": 5}, "rate": 0.04, "renewables": -0.75, "tx": 0.85} | 0.00e+00 |  |
| C02:near_dear_25000 | {"gas": 16.0, "life": "cap25", "nuclear": "csiro", "nuclear_cost": 25000000.0, "rate": 0.09, "renewables": 0.5, "tx": 1.75} | 0.00e+00 |  |
| C02:near_cheap_8000_price_100 | {"carbon": 100.0, "gas": 11.0, "life": {"plus": 5}, "nuclear": "csiro", "nuclear_cost": 8000000.0, "rate": 0.04, "renewables": -0.5, "tx": 0.85} | 0.00e+00 |  |
| C11:tx_1_5_price_75 | {"carbon": 75.0, "tx": 1.5} | 0.00e+00 |  |
| C11:tx_1_75_price_40_gas_14 | {"carbon": 40.0, "gas": 14.0, "tx": 1.75} | 0.00e+00 |  |
| C11:tx_1_25_price_35 | {"carbon": 35.0, "tx": 1.25} | 0.00e+00 |  |
| C12:renewables_m0_5_price_60_gas_15 | {"carbon": 60.0, "gas": 15.0, "renewables": -0.5} | 0.00e+00 |  |
| C20:price_55_gas_14 | {"carbon": 55.0, "gas": 14.0} | 0.00e+00 |  |
| C11:tx_1_4_price_45 | {"carbon": 45.0, "tx": 1.4} | 0.00e+00 |  |
| C11:tx_1_6_price_65_gas_15_5 | {"carbon": 65.0, "gas": 15.5, "tx": 1.6} | 1.94e-16 | gen CCGTgasCCS|WNV: 146.23052373301314 vs 146.23052373301317 |
| C12:renewables_p0_25_price_45_gas_15_5 | {"carbon": 45.0, "gas": 15.5, "renewables": 0.25} | 1.95e-16 | gen CCGTgasCCS|WNV: 145.4437581669835 vs 145.44375816698354 |
| C20:price_50_gas_15 | {"carbon": 50.0, "gas": 15.0} | 0.00e+00 |  |
| C20:price_60_r4 | {"carbon": 60.0, "rate": 0.04} | 0.00e+00 |  |
| C20:price_130_gas_12_r8 | {"carbon": 130.0, "gas": 12.0, "rate": 0.08} | 0.00e+00 |  |
| C12:renewables_p0_75_price_90 | {"carbon": 90.0, "renewables": 0.75} | 0.00e+00 |  |
| C11:tx_1_75_price_120_gas_16 | {"carbon": 120.0, "gas": 16.0, "tx": 1.75} | 0.00e+00 |  |
| C04:plus_5_price_70_gas_14_5 | {"carbon": 70.0, "gas": 14.5, "life": {"plus": 5}} | 0.00e+00 |  |
| C20:price_300_gas_15 | {"carbon": 300.0, "gas": 15.0} | 0.00e+00 |  |
| C19:wind_1_3 | {"wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_r3 | {"rate": 0.03, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_r10 | {"rate": 0.1, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_ren_low | {"renewables": -1.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_price_150 | {"carbon": 150.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5 | {"wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_r3 | {"rate": 0.03, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_r10 | {"rate": 0.1, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_ren_low | {"renewables": -1.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_price_150 | {"carbon": 150.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_tx_2 | {"tx": 2.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_ren_high | {"renewables": 1.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_price_0 | {"carbon": 0.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_gas_17_45 | {"gas": 17.45, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_r5_tx_1_5 | {"rate": 0.05, "tx": 1.5, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_gas_15_5_ren_m0_5 | {"gas": 15.5, "renewables": -0.5, "wind_cap": 36000.0} | 1.98e-16 | gen CCGTgasCCS|CQ: 143.67353564341684 vs 143.67353564341687 |
| C19:wind_1_3_price_75_life | {"carbon": 75.0, "life": "by_record", "wind_cap": 31200.0} | 3.76e-15 | sto BattStor02|SESA: 46464.45173879013 vs 46464.451738789954 |
| C19:wind_1_5_price_50 | {"carbon": 50.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C08:2019_r5 | {"rate": 0.05, "weather": "2019"} | 0.00e+00 |  |
| C08:2015_tx_1_5 | {"tx": 1.5, "weather": "2015"} | 0.00e+00 |  |
| C08:2017_price_100 | {"carbon": 100.0, "weather": "2017"} | 0.00e+00 |  |
| C19:wind_1_3_price_25 | {"carbon": 25.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_price_75 | {"carbon": 75.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_price_100 | {"carbon": 100.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_price_250 | {"carbon": 250.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_price_0 | {"carbon": 0.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_price_25 | {"carbon": 25.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_price_100 | {"carbon": 100.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_price_250 | {"carbon": 250.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_price_40 | {"carbon": 40.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_price_120_gas_15_5 | {"carbon": 120.0, "gas": 15.5, "wind_cap": 36000.0} | 1.92e-16 | gen CCGTgasCCS|WNV: 148.39412903959462 vs 148.39412903959465 |
| C19:wind_1_3_nuc | {"nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_r3 | {"nuclear": "csiro", "rate": 0.03, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc | {"nuclear": "csiro", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_r3 | {"nuclear": "csiro", "rate": 0.03, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_r10 | {"nuclear": "csiro", "rate": 0.1, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_cost_6700 | {"nuclear": "csiro", "nuclear_cost": 6700000.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_cost_24000 | {"nuclear": "csiro", "nuclear_cost": 24000000.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_r5 | {"nuclear": "csiro", "rate": 0.05, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_cost_15000 | {"nuclear": "csiro", "nuclear_cost": 15000000.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_price_50 | {"carbon": 50.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_price_60 | {"carbon": 60.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_price_125 | {"carbon": 125.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_price_40 | {"carbon": 40.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_price_60 | {"carbon": 60.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_price_75 | {"carbon": 75.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_price_175 | {"carbon": 175.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_price_85 | {"carbon": 85.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C08:2012_price_100 | {"carbon": 100.0, "weather": "2012"} | 0.00e+00 |  |
| C08:2013_price_100 | {"carbon": 100.0, "weather": "2013"} | 0.00e+00 |  |
| C08:2014_price_100 | {"carbon": 100.0, "weather": "2014"} | 0.00e+00 |  |
| C08:2015_price_100 | {"carbon": 100.0, "weather": "2015"} | 0.00e+00 |  |
| C08:2016_price_100 | {"carbon": 100.0, "weather": "2016"} | 0.00e+00 |  |
| C08:2018_price_100 | {"carbon": 100.0, "weather": "2018"} | 0.00e+00 |  |
| C08:2019_price_100 | {"carbon": 100.0, "weather": "2019"} | 0.00e+00 |  |
| C08:2020_price_100 | {"carbon": 100.0, "weather": "2020"} | 0.00e+00 |  |
| C08:2021_price_100 | {"carbon": 100.0, "weather": "2021"} | 0.00e+00 |  |
| C08:2022_price_100 | {"carbon": 100.0, "weather": "2022"} | 0.00e+00 |  |
| C08:2023_price_100 | {"carbon": 100.0, "weather": "2023"} | 0.00e+00 |  |
| C08:2024_price_100 | {"carbon": 100.0, "weather": "2024"} | 0.00e+00 |  |
| C08:2025_price_100 | {"carbon": 100.0, "weather": "2025"} | 0.00e+00 |  |
| C08:2019_price_50 | {"carbon": 50.0, "weather": "2019"} | 0.00e+00 |  |
| C08:2022_price_75 | {"carbon": 75.0, "weather": "2022"} | 0.00e+00 |  |
| C08:2013_price_150 | {"carbon": 150.0, "weather": "2013"} | 0.00e+00 |  |
| C19:wind_1_3_w2019 | {"weather": "2019", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_w2015 | {"weather": "2015", "wind_cap": 36000.0} | 0.00e+00 |  |
| C08:2019_nuc | {"nuclear": "csiro", "weather": "2019"} | 0.00e+00 |  |
| C08:2015_nuc_r5 | {"nuclear": "csiro", "rate": 0.05, "weather": "2015"} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_150 | {"carbon": 150.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_price_150 | {"carbon": 150.0, "nuclear": "csiro", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C08:2012_price_50 | {"carbon": 50.0, "weather": "2012"} | 0.00e+00 |  |
| C08:2013_price_50 | {"carbon": 50.0, "weather": "2013"} | 0.00e+00 |  |
| C08:2014_price_50 | {"carbon": 50.0, "weather": "2014"} | 0.00e+00 |  |
| C08:2015_price_50 | {"carbon": 50.0, "weather": "2015"} | 0.00e+00 |  |
| C08:2016_price_50 | {"carbon": 50.0, "weather": "2016"} | 0.00e+00 |  |
| C08:2017_price_50 | {"carbon": 50.0, "weather": "2017"} | 0.00e+00 |  |
| C08:2018_price_50 | {"carbon": 50.0, "weather": "2018"} | 0.00e+00 |  |
| C08:2020_price_50 | {"carbon": 50.0, "weather": "2020"} | 0.00e+00 |  |
| C08:2021_price_50 | {"carbon": 50.0, "weather": "2021"} | 0.00e+00 |  |
| C08:2022_price_50 | {"carbon": 50.0, "weather": "2022"} | 0.00e+00 |  |
| C08:2023_price_50 | {"carbon": 50.0, "weather": "2023"} | 0.00e+00 |  |
| C08:2024_price_50 | {"carbon": 50.0, "weather": "2024"} | 0.00e+00 |  |
| C08:2025_price_50 | {"carbon": 50.0, "weather": "2025"} | 0.00e+00 |  |
| C08:2016_price_25 | {"carbon": 25.0, "weather": "2016"} | 0.00e+00 |  |
| C08:2021_price_60 | {"carbon": 60.0, "weather": "2021"} | 0.00e+00 |  |
| C08:2012_nuc | {"nuclear": "csiro", "weather": "2012"} | 0.00e+00 |  |
| C08:2013_nuc | {"nuclear": "csiro", "weather": "2013"} | 0.00e+00 |  |
| C08:2014_nuc | {"nuclear": "csiro", "weather": "2014"} | 0.00e+00 |  |
| C08:2015_nuc | {"nuclear": "csiro", "weather": "2015"} | 0.00e+00 |  |
| C08:2016_nuc | {"nuclear": "csiro", "weather": "2016"} | 0.00e+00 |  |
| C08:2017_nuc | {"nuclear": "csiro", "weather": "2017"} | 0.00e+00 |  |
| C08:2018_nuc | {"nuclear": "csiro", "weather": "2018"} | 0.00e+00 |  |
| C08:2020_nuc | {"nuclear": "csiro", "weather": "2020"} | 0.00e+00 |  |
| C08:2021_nuc | {"nuclear": "csiro", "weather": "2021"} | 0.00e+00 |  |
| C08:2022_nuc | {"nuclear": "csiro", "weather": "2022"} | 0.00e+00 |  |
| C08:2023_nuc | {"nuclear": "csiro", "weather": "2023"} | 0.00e+00 |  |
| C08:2024_nuc | {"nuclear": "csiro", "weather": "2024"} | 0.00e+00 |  |
| C08:2025_nuc | {"nuclear": "csiro", "weather": "2025"} | 0.00e+00 |  |
| C08:2023_nuc_r5 | {"nuclear": "csiro", "rate": 0.05, "weather": "2023"} | 0.00e+00 |  |
| C08:2014_nuc_r10 | {"nuclear": "csiro", "rate": 0.1, "weather": "2014"} | 0.00e+00 |  |
| C19:wind_1_3_w2012 | {"weather": "2012", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2013 | {"weather": "2013", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2014 | {"weather": "2014", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2015 | {"weather": "2015", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2016 | {"weather": "2016", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2017 | {"weather": "2017", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2018 | {"weather": "2018", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2020 | {"weather": "2020", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2021 | {"weather": "2021", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2022 | {"weather": "2022", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2023 | {"weather": "2023", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2024 | {"weather": "2024", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2025 | {"weather": "2025", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_w2012 | {"weather": "2012", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2013 | {"weather": "2013", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2014 | {"weather": "2014", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2016 | {"weather": "2016", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2017 | {"weather": "2017", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2018 | {"weather": "2018", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2019 | {"weather": "2019", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2020 | {"weather": "2020", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2021 | {"weather": "2021", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2022 | {"weather": "2022", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2023 | {"weather": "2023", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2024 | {"weather": "2024", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2025 | {"weather": "2025", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_w2023_r5 | {"rate": 0.05, "weather": "2023", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_w2017_r10 | {"rate": 0.1, "weather": "2017", "wind_cap": 36000.0} | 0.00e+00 |  |
| C08:2012_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2012"} | 0.00e+00 |  |
| C08:2013_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2013"} | 0.00e+00 |  |
| C08:2014_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2014"} | 0.00e+00 |  |
| C08:2015_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2015"} | 0.00e+00 |  |
| C08:2016_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2016"} | 0.00e+00 |  |
| C08:2017_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2017"} | 0.00e+00 |  |
| C08:2018_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2018"} | 0.00e+00 |  |
| C08:2019_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2019"} | 0.00e+00 |  |
| C08:2020_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2020"} | 0.00e+00 |  |
| C08:2021_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2021"} | 0.00e+00 |  |
| C08:2022_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2022"} | 0.00e+00 |  |
| C08:2023_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2023"} | 0.00e+00 |  |
| C08:2024_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2024"} | 0.00e+00 |  |
| C08:2025_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2025"} | 0.00e+00 |  |
| C08:2019_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2019"} | 0.00e+00 |  |
| C08:2016_nuc_price_150 | {"carbon": 150.0, "nuclear": "csiro", "weather": "2016"} | 0.00e+00 |  |
| C19:wind_1_3_w2012_price_100 | {"carbon": 100.0, "weather": "2012", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2013_price_100 | {"carbon": 100.0, "weather": "2013", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2014_price_100 | {"carbon": 100.0, "weather": "2014", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2015_price_100 | {"carbon": 100.0, "weather": "2015", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2016_price_100 | {"carbon": 100.0, "weather": "2016", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2017_price_100 | {"carbon": 100.0, "weather": "2017", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2018_price_100 | {"carbon": 100.0, "weather": "2018", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2019_price_100 | {"carbon": 100.0, "weather": "2019", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2020_price_100 | {"carbon": 100.0, "weather": "2020", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2021_price_100 | {"carbon": 100.0, "weather": "2021", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2022_price_100 | {"carbon": 100.0, "weather": "2022", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2023_price_100 | {"carbon": 100.0, "weather": "2023", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2024_price_100 | {"carbon": 100.0, "weather": "2024", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2025_price_100 | {"carbon": 100.0, "weather": "2025", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_w2012_price_100 | {"carbon": 100.0, "weather": "2012", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2013_price_100 | {"carbon": 100.0, "weather": "2013", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2014_price_100 | {"carbon": 100.0, "weather": "2014", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2015_price_100 | {"carbon": 100.0, "weather": "2015", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2016_price_100 | {"carbon": 100.0, "weather": "2016", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2017_price_100 | {"carbon": 100.0, "weather": "2017", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2018_price_100 | {"carbon": 100.0, "weather": "2018", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2019_price_100 | {"carbon": 100.0, "weather": "2019", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2020_price_100 | {"carbon": 100.0, "weather": "2020", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2021_price_100 | {"carbon": 100.0, "weather": "2021", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2022_price_100 | {"carbon": 100.0, "weather": "2022", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2023_price_100 | {"carbon": 100.0, "weather": "2023", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2024_price_100 | {"carbon": 100.0, "weather": "2024", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2025_price_100 | {"carbon": 100.0, "weather": "2025", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_w2019_price_50 | {"carbon": 50.0, "weather": "2019", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_w2016_price_150 | {"carbon": 150.0, "weather": "2016", "wind_cap": 36000.0} | 0.00e+00 |  |
| C08:2012_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2012"} | 0.00e+00 |  |
| C08:2013_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2013"} | 0.00e+00 |  |
| C08:2014_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2014"} | 0.00e+00 |  |
| C08:2015_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2015"} | 0.00e+00 |  |
| C08:2016_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2016"} | 0.00e+00 |  |
| C08:2017_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2017"} | 0.00e+00 |  |
| C08:2018_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2018"} | 0.00e+00 |  |
| C08:2020_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2020"} | 0.00e+00 |  |
| C08:2021_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2021"} | 0.00e+00 |  |
| C08:2022_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2022"} | 0.00e+00 |  |
| C08:2023_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2023"} | 0.00e+00 |  |
| C08:2024_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2024"} | 0.00e+00 |  |
| C08:2025_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2025"} | 0.00e+00 |  |
| C08:2021_nuc_price_25 | {"carbon": 25.0, "nuclear": "csiro", "weather": "2021"} | 0.00e+00 |  |
| C08:2014_nuc_price_75 | {"carbon": 75.0, "nuclear": "csiro", "weather": "2014"} | 0.00e+00 |  |
| C19:wind_1_3_w2012_price_50 | {"carbon": 50.0, "weather": "2012", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2013_price_50 | {"carbon": 50.0, "weather": "2013", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2014_price_50 | {"carbon": 50.0, "weather": "2014", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2015_price_50 | {"carbon": 50.0, "weather": "2015", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2016_price_50 | {"carbon": 50.0, "weather": "2016", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2017_price_50 | {"carbon": 50.0, "weather": "2017", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2018_price_50 | {"carbon": 50.0, "weather": "2018", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2020_price_50 | {"carbon": 50.0, "weather": "2020", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2021_price_50 | {"carbon": 50.0, "weather": "2021", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2022_price_50 | {"carbon": 50.0, "weather": "2022", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2023_price_50 | {"carbon": 50.0, "weather": "2023", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2024_price_50 | {"carbon": 50.0, "weather": "2024", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2025_price_50 | {"carbon": 50.0, "weather": "2025", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_w2012_price_50 | {"carbon": 50.0, "weather": "2012", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2013_price_50 | {"carbon": 50.0, "weather": "2013", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2014_price_50 | {"carbon": 50.0, "weather": "2014", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2015_price_50 | {"carbon": 50.0, "weather": "2015", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2016_price_50 | {"carbon": 50.0, "weather": "2016", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2017_price_50 | {"carbon": 50.0, "weather": "2017", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2018_price_50 | {"carbon": 50.0, "weather": "2018", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2019_price_50 | {"carbon": 50.0, "weather": "2019", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2020_price_50 | {"carbon": 50.0, "weather": "2020", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2021_price_50 | {"carbon": 50.0, "weather": "2021", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2022_price_50 | {"carbon": 50.0, "weather": "2022", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2023_price_50 | {"carbon": 50.0, "weather": "2023", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2024_price_50 | {"carbon": 50.0, "weather": "2024", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2025_price_50 | {"carbon": 50.0, "weather": "2025", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_w2022_price_25 | {"carbon": 25.0, "weather": "2022", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_w2014_price_75 | {"carbon": 75.0, "weather": "2014", "wind_cap": 36000.0} | 0.00e+00 |  |
| C20:price_38 | {"carbon": 38.0} | 0.00e+00 |  |
| C20:price_139 | {"carbon": 139.0} | 0.00e+00 |  |
| C01:csiro_price_25 | {"carbon": 25.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C01:csiro_price_38 | {"carbon": 38.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C19:wind_1_3_w2012_nuc | {"nuclear": "csiro", "weather": "2012", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2013_nuc | {"nuclear": "csiro", "weather": "2013", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2014_nuc | {"nuclear": "csiro", "weather": "2014", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2015_nuc | {"nuclear": "csiro", "weather": "2015", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2016_nuc | {"nuclear": "csiro", "weather": "2016", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2017_nuc | {"nuclear": "csiro", "weather": "2017", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2018_nuc | {"nuclear": "csiro", "weather": "2018", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2019_nuc | {"nuclear": "csiro", "weather": "2019", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2020_nuc | {"nuclear": "csiro", "weather": "2020", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2021_nuc | {"nuclear": "csiro", "weather": "2021", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2022_nuc | {"nuclear": "csiro", "weather": "2022", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2023_nuc | {"nuclear": "csiro", "weather": "2023", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2024_nuc | {"nuclear": "csiro", "weather": "2024", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2025_nuc | {"nuclear": "csiro", "weather": "2025", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_w2012_nuc | {"nuclear": "csiro", "weather": "2012", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2013_nuc | {"nuclear": "csiro", "weather": "2013", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2014_nuc | {"nuclear": "csiro", "weather": "2014", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2015_nuc | {"nuclear": "csiro", "weather": "2015", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2016_nuc | {"nuclear": "csiro", "weather": "2016", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2017_nuc | {"nuclear": "csiro", "weather": "2017", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2018_nuc | {"nuclear": "csiro", "weather": "2018", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2019_nuc | {"nuclear": "csiro", "weather": "2019", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2020_nuc | {"nuclear": "csiro", "weather": "2020", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2021_nuc | {"nuclear": "csiro", "weather": "2021", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2022_nuc | {"nuclear": "csiro", "weather": "2022", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2023_nuc | {"nuclear": "csiro", "weather": "2023", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2024_nuc | {"nuclear": "csiro", "weather": "2024", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2025_nuc | {"nuclear": "csiro", "weather": "2025", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_w2023_nuc_r5 | {"nuclear": "csiro", "rate": 0.05, "weather": "2023", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_w2017_nuc_r10 | {"nuclear": "csiro", "rate": 0.1, "weather": "2017", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_w2012_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2012", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2013_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2013", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2014_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2014", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2015_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2015", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2016_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2016", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2017_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2017", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2018_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2018", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2019_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2019", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2020_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2020", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2021_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2021", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2022_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2022", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2023_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2023", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2024_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2024", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_w2025_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2025", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_w2012_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2012", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2013_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2013", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2014_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2014", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2015_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2015", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2016_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2016", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2017_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2017", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2018_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2018", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2019_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2019", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2020_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2020", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2021_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2021", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2022_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2022", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2023_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2023", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2024_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2024", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_w2025_nuc_price_50 | {"carbon": 50.0, "nuclear": "csiro", "weather": "2025", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_w2016_nuc_price_25 | {"carbon": 25.0, "nuclear": "csiro", "weather": "2016", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_w2021_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "weather": "2021", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_price_100 | {"carbon": 100.0, "nuclear": "csiro", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_80 | {"carbon": 80.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_price_70 | {"carbon": 70.0, "nuclear": "csiro", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_price_200 | {"carbon": 200.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C20:price_430 | {"carbon": 430.0} | 0.00e+00 |  |
| C01:csiro_price_400 | {"carbon": 400.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C19:wind_1_5_w2021_nuc_price_70 | {"carbon": 70.0, "nuclear": "csiro", "weather": "2021", "wind_cap": 36000.0} | 0.00e+00 |  |
| C01:csiro_price_340 | {"carbon": 340.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_360 | {"carbon": 360.0} | 0.00e+00 |  |
| C01:csiro_price_360 | {"carbon": 360.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_340 | {"carbon": 340.0} | 0.00e+00 |  |
| C01:csiro_price_430 | {"carbon": 430.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_380 | {"carbon": 380.0} | 0.00e+00 |  |
| C01:csiro_price_380 | {"carbon": 380.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_410 | {"carbon": 410.0} | 0.00e+00 |  |
| C01:csiro_price_460 | {"carbon": 460.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_200 | {"carbon": 200.0} | 0.00e+00 |  |
| C01:csiro_price_200 | {"carbon": 200.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_280 | {"carbon": 280.0} | 0.00e+00 |  |
| C01:csiro_price_280 | {"carbon": 280.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_350 | {"carbon": 350.0} | 0.00e+00 |  |
| C01:csiro_price_370 | {"carbon": 370.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C01:csiro_price_390_r10 | {"carbon": 390.0, "nuclear": "csiro", "rate": 0.1} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_25 | {"carbon": 25.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_price_25 | {"carbon": 25.0, "nuclear": "csiro", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_price_400 | {"carbon": 400.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_price_400 | {"carbon": 400.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_400 | {"carbon": 400.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_price_400 | {"carbon": 400.0, "nuclear": "csiro", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_price_517 | {"carbon": 517.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_price_517 | {"carbon": 517.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_price_316 | {"carbon": 316.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_price_316 | {"carbon": 316.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_250 | {"carbon": 250.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_price_250 | {"carbon": 250.0, "nuclear": "csiro", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_price_200 | {"carbon": 200.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_60 | {"carbon": 60.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_price_316 | {"carbon": 316.0, "nuclear": "csiro", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_price_350 | {"carbon": 350.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C01:csiro_price_250_r3 | {"carbon": 250.0, "nuclear": "csiro", "rate": 0.03} | 0.00e+00 |  |
| C20:price_430_r3 | {"carbon": 430.0, "rate": 0.03} | 0.00e+00 |  |
| C01:csiro_price_400_r3 | {"carbon": 400.0, "nuclear": "csiro", "rate": 0.03} | 0.00e+00 |  |
| C20:price_430_r10 | {"carbon": 430.0, "rate": 0.1} | 0.00e+00 |  |
| C01:csiro_price_316_r10 | {"carbon": 316.0, "nuclear": "csiro", "rate": 0.1} | 0.00e+00 |  |
| C20:price_380_r10 | {"carbon": 380.0, "rate": 0.1} | 0.00e+00 |  |
| C01:csiro_price_460_r10 | {"carbon": 460.0, "nuclear": "csiro", "rate": 0.1} | 0.00e+00 |  |
| C20:price_400_gas_low | {"carbon": 400.0, "gas": 9.3386865119637} | 0.00e+00 |  |
| C01:csiro_price_316_gas_low | {"carbon": 316.0, "gas": 9.3386865119637, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_460_gas_low | {"carbon": 460.0, "gas": 9.3386865119637} | 0.00e+00 |  |
| C01:csiro_price_430_gas_low | {"carbon": 430.0, "gas": 9.3386865119637, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_380_gas_high | {"carbon": 380.0, "gas": 17.44741429983381} | 0.00e+00 |  |
| C01:csiro_price_316_gas_high | {"carbon": 316.0, "gas": 17.44741429983381, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_250_gas_high | {"carbon": 250.0, "gas": 17.44741429983381} | 0.00e+00 |  |
| C01:csiro_price_380_gas_high | {"carbon": 380.0, "gas": 17.44741429983381, "nuclear": "csiro"} | 0.00e+00 |  |
| C20:price_350_r5 | {"carbon": 350.0, "rate": 0.05} | 0.00e+00 |  |
| C01:csiro_price_300_r8 | {"carbon": 300.0, "nuclear": "csiro", "rate": 0.08} | 0.00e+00 |  |
| C20:price_430_gas_11 | {"carbon": 430.0, "gas": 11.0} | 0.00e+00 |  |
| C01:csiro_price_350_gas_15 | {"carbon": 350.0, "gas": 15.0, "nuclear": "csiro"} | 0.00e+00 |  |
| C19:wind_1_5_price_350 | {"carbon": 350.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_price_350 | {"carbon": 350.0, "nuclear": "csiro", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_price_375 | {"carbon": 375.0, "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_350 | {"carbon": 350.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_price_375 | {"carbon": 375.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_200 | {"carbon": 200.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_316 | {"carbon": 316.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C19:wind_1_5_nuc_price_375 | {"carbon": 375.0, "nuclear": "csiro", "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_5_price_330 | {"carbon": 330.0, "wind_cap": 36000.0} | 0.00e+00 |  |
| C19:wind_1_3_nuc_price_375 | {"carbon": 375.0, "nuclear": "csiro", "wind_cap": 31200.0} | 0.00e+00 |  |
| C08:2012_price_517 | {"carbon": 517.0, "weather": "2012"} | 0.00e+00 |  |
| C08:2012_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2012"} | 0.00e+00 |  |
| C08:2013_price_517 | {"carbon": 517.0, "weather": "2013"} | 0.00e+00 |  |
| C08:2013_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2013"} | 0.00e+00 |  |
| C08:2014_price_517 | {"carbon": 517.0, "weather": "2014"} | 0.00e+00 |  |
| C08:2014_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2014"} | 0.00e+00 |  |
| C08:2015_price_517 | {"carbon": 517.0, "weather": "2015"} | 0.00e+00 |  |
| C08:2015_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2015"} | 0.00e+00 |  |
| C08:2016_price_517 | {"carbon": 517.0, "weather": "2016"} | 0.00e+00 |  |
| C08:2016_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2016"} | 0.00e+00 |  |
| C08:2017_price_517 | {"carbon": 517.0, "weather": "2017"} | 0.00e+00 |  |
| C08:2017_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2017"} | 0.00e+00 |  |
| C08:2018_price_517 | {"carbon": 517.0, "weather": "2018"} | 0.00e+00 |  |
| C08:2018_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2018"} | 0.00e+00 |  |
| C08:2019_price_517 | {"carbon": 517.0, "weather": "2019"} | 0.00e+00 |  |
| C08:2019_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2019"} | 0.00e+00 |  |
| C08:2020_price_517 | {"carbon": 517.0, "weather": "2020"} | 0.00e+00 |  |
| C08:2020_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2020"} | 0.00e+00 |  |
| C08:2021_price_517 | {"carbon": 517.0, "weather": "2021"} | 0.00e+00 |  |
| C08:2021_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2021"} | 0.00e+00 |  |
| C08:2022_price_517 | {"carbon": 517.0, "weather": "2022"} | 0.00e+00 |  |
| C08:2022_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2022"} | 0.00e+00 |  |
| C08:2023_price_517 | {"carbon": 517.0, "weather": "2023"} | 0.00e+00 |  |
| C08:2023_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2023"} | 0.00e+00 |  |
| C08:2024_price_517 | {"carbon": 517.0, "weather": "2024"} | 0.00e+00 |  |
| C08:2024_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2024"} | 0.00e+00 |  |
| C08:2025_price_517 | {"carbon": 517.0, "weather": "2025"} | 0.00e+00 |  |
| C08:2025_nuc_price_517 | {"carbon": 517.0, "nuclear": "csiro", "weather": "2025"} | 0.00e+00 |  |
| C08:2019_price_300 | {"carbon": 300.0, "weather": "2019"} | 0.00e+00 |  |
| C08:2021_nuc_price_300 | {"carbon": 300.0, "nuclear": "csiro", "weather": "2021"} | 0.00e+00 |  |
| C08:2017_price_400 | {"carbon": 400.0, "weather": "2017"} | 0.00e+00 |  |
| C08:2014_nuc_price_400 | {"carbon": 400.0, "nuclear": "csiro", "weather": "2014"} | 0.00e+00 |  |

## Against the built linopy model's objective

| case | largest relative difference | where |
| --- | --- | --- |
| base | 2.19e-16 | sto HydPump10|WNV: 33165.39088393876 vs 33165.390883938766 |

All within 1e-9.
