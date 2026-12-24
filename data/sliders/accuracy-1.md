# Slider estimator: checks

Stored systems priced at their own settings: worst difference 1.67e-10, in total cost (against the solve), in cost as CSIRO reports it (against results.csv's csiro_reporting view), and the page's sums against row-by-row pricing.

Held back: total cost is what the model minimises (carbon payments included), so the estimate can be above it, never below (to the solver's 1e-4); the reported cost (no carbon payments, coal at CSIRO's report price) is what the page and the cards show. The check takes the larger of the two errors.

| held back | total, $m a year | estimate | error | reported, $m a year | estimate | error | estimated from |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C05:r4_gas_15_5 | 25,478.8 | 25,482.9 | +0.016% | 25,091.7 | 25,091.9 | +0.001% | C05:r5_gas_high |
| C05:r8_5_gas_11_5_life_5 | 33,940.7 | 33,941.5 | +0.002% | 33,940.7 | 33,941.5 | +0.002% | C04:by_record_r10 |
| C05:r6_life_low | 30,465.8 | 30,474.7 | +0.029% | 30,154.2 | 30,170.4 | +0.054% | C04:by_record |
| C20:price_80_r5 | 30,048.0 | 30,074.4 | +0.088% | 28,707.7 | 28,684.5 | -0.081% | C20:price_150 |
| C20:price_250_gas_11_5 | 37,710.2 | 37,714.2 | +0.011% | 33,957.0 | 33,960.5 | +0.010% | C20:price_150_gas_high |
| C01:csiro_r5_gas_15_5 | 30,401.1 | 30,428.7 | +0.091% | 30,015.1 | 30,057.2 | +0.140% | C01:csiro_gas_high |
| C02:cost_15000 | 38,586.6 | 38,586.5 | -0.000% | 38,266.0 | 38,265.9 | -0.000% | C02:cost_25000 |
| C01:csiro_price_100 | 38,980.7 | 38,989.6 | +0.023% | 37,094.2 | 37,025.8 | -0.184% | C01:csiro_price_150_gas_low |
| C11:tx_1_25_gas_15_5 | 33,460.9 | 33,485.8 | +0.074% | 33,129.0 | 33,170.7 | +0.126% | C04:plus_10 |
| C11:tx_1_75_r5 | 28,644.5 | 28,676.0 | +0.110% | 28,317.3 | 28,330.1 | +0.045% | C11:tx_2_r3 |
| C11:tx_1_5_price_100 | 37,025.5 | 37,044.1 | +0.050% | 34,703.9 | 34,580.6 | -0.355% | C11:tx_1_5_price_75 |
| C12:renewables_m0_5_r5 | 27,108.7 | 27,125.2 | +0.061% | 26,751.0 | 26,763.5 | +0.047% | C13:high |
| C12:renewables_p0_5_tx_1_5 | 33,948.8 | 33,951.5 | +0.008% | 33,674.7 | 33,672.2 | -0.007% | C11:tx_1_5 |
| C12:renewables_low_price_316 | 37,083.3 | 37,200.5 | +0.316% | 33,590.0 | 33,636.5 | +0.139% | C20:price_340 |
| C01:csiro_renewables_m0_5 | 35,701.2 | 35,708.9 | +0.022% | 35,375.8 | 35,384.4 | +0.024% | C19:wind_1_5_nuc |
| C01:csiro_price_75_r5 | 32,224.5 | 32,248.4 | +0.074% | 31,010.2 | 31,014.7 | +0.014% | C02:cost_25000_price_150 |
| C01:csiro_price_200_gas_15_5 | 41,119.2 | 41,122.9 | +0.009% | 38,403.8 | 38,498.2 | +0.246% | C01:csiro_price_250 |
| C20:price_55_gas_15_5 | 35,340.3 | 35,366.4 | +0.074% | 33,591.5 | 33,373.9 | -0.648% | C20:price_45_gas_16 |
| C04:by_record_r5_gas_15_5 | 27,038.8 | 27,067.8 | +0.107% | 26,665.6 | 26,714.2 | +0.182% | C05:rate_5 |
| C04:by_record_price_100 | 35,155.6 | 35,164.9 | +0.026% | 33,043.6 | 32,988.7 | -0.166% | C12:renewables_p0_5_price_80_gas_14 |
| C01:csiro_by_record | 34,860.4 | 34,863.8 | +0.010% | 34,527.9 | 34,543.2 | +0.044% | C02:cost_25000 |
| C02:cost_24500_r10 | 56,301.9 | 56,302.0 | +0.000% | 56,301.9 | 56,302.0 | +0.000% | C01:csiro_r10 |
| C02:cost_24800_price_100 | 45,846.2 | 45,855.2 | +0.020% | 43,959.7 | 43,891.4 | -0.155% | C01:csiro_price_150_gas_low |
| C02:cost_28000_r10 | 58,742.3 | 58,742.6 | +0.001% | 58,742.3 | 58,742.6 | +0.001% | C01:csiro_r10 |
| C02:cost_30000_price_100 | 48,195.9 | 48,204.9 | +0.019% | 46,309.5 | 46,241.1 | -0.148% | C01:csiro_price_150_gas_low |
| C01:csiro_tx_1_5 | 36,920.6 | 36,929.0 | +0.023% | 36,607.9 | 36,624.5 | +0.045% | C01:csiro_tx_2 |
| C01:csiro_renewables_p0_5 | 36,668.4 | 36,669.6 | +0.003% | 36,349.3 | 36,348.3 | -0.003% | C01:csiro_renewables_high |
| C01:csiro_tx_1_5_price_100 | 40,184.2 | 40,205.0 | +0.052% | 38,120.4 | 38,221.4 | +0.265% | C01:csiro_tx_2_price_150 |
| C01:csiro_renewables_m0_5_price_100 | 38,245.3 | 38,275.8 | +0.080% | 36,436.1 | 36,441.9 | +0.016% | C01:csiro_renewables_low_price_75 |
| C11:tx_1_5_price_50 | 35,696.8 | 35,750.2 | +0.150% | 33,833.5 | 33,572.0 | -0.773% | C11:tx_1_75_price_40_gas_14 |
| C12:renewables_m0_5_price_150 | 35,780.2 | 35,800.4 | +0.056% | 33,276.9 | 33,314.9 | +0.114% | C20:price_316_r10 |
| C20:price_100_gas_13_r5 | 30,267.3 | 30,289.2 | +0.072% | 28,664.8 | 28,685.4 | +0.072% | C20:price_150_gas_15_5 |
| C20:price_40_gas_15_5 | 34,858.9 | 34,863.0 | +0.012% | 33,306.3 | 33,373.9 | +0.203% | C20:price_45_gas_16 |
| C01:csiro_by_record_price_100 | 37,850.3 | 37,858.9 | +0.023% | 35,908.6 | 35,895.1 | -0.038% | C01:csiro_price_150_gas_low |
| C11:tx_1_5_renewables_m0_5_r5_gas_15 | 28,152.6 | 28,177.3 | +0.088% | 27,801.6 | 27,831.4 | +0.107% | C11:tx_2_r3 |
| C11:tx_1_25_renewables_p0_5_by_record | 32,864.0 | 32,871.6 | +0.023% | 32,571.8 | 32,579.7 | +0.024% | C16:high |
| C02:cost_15000_tx_1_5_renewables_m0_5_price_100 | 41,908.3 | 41,940.4 | +0.077% | 39,935.3 | 39,956.9 | +0.054% | C01:csiro_tx_2_price_150 |
| C04:plus_10_r5 | 25,177.0 | 25,184.4 | +0.029% | 24,824.5 | 24,822.7 | -0.007% | C13:high |
| C04:plus_5_price_50 | 33,220.9 | 33,227.0 | +0.018% | 31,839.7 | 31,788.4 | -0.161% | C20:price_55_gas_14 |
| C01:csiro_plus_5 | 34,796.8 | 34,800.2 | +0.010% | 34,467.5 | 34,479.7 | +0.035% | C02:cost_25000 |
| C01:csiro_cap25_price_100 | 39,569.8 | 39,583.2 | +0.034% | 37,646.0 | 37,619.4 | -0.071% | C01:csiro_price_150_gas_low |
| C01:low_price_100 | 36,387.0 | 36,395.8 | +0.024% | 34,500.5 | 34,432.0 | -0.198% | C01:csiro_price_150_gas_low |
| C01:high_price_150 | 40,967.0 | 40,966.9 | -0.000% | 38,499.7 | 38,499.5 | -0.001% | C02:cost_25000_price_150 |
| C01:csiro_gas_15_5_r10 | 47,067.0 | 47,112.4 | +0.097% | 46,822.4 | 46,808.6 | -0.029% | C01:csiro_cap25 |
| C01:csiro_price_100_gas_13 | 38,860.2 | 38,864.6 | +0.011% | 36,949.3 | 36,900.9 | -0.131% | C01:csiro_price_150_gas_low |
| C20:price_50_gas_16_5_r6 | 32,773.7 | 32,832.9 | +0.181% | 31,114.9 | 31,008.2 | -0.343% | C20:price_45_gas_16 |
| C20:price_70_gas_14 | 35,260.5 | 35,261.1 | +0.002% | 33,749.6 | 33,728.9 | -0.061% | C20:price_75 |
| C20:price_35_gas_14_5_r8 | 37,043.1 | 37,049.4 | +0.017% | 35,514.7 | 35,497.7 | -0.048% | C11:tx_1_25_price_35 |
| C01:csiro_renewables_m0_25_price_50 | 37,642.9 | 37,654.2 | +0.030% | 36,598.3 | 36,588.5 | -0.027% | C01:csiro_price_150_r10 |
| C20:price_25_gas_12_5 | 33,308.1 | 33,333.8 | +0.077% | 32,165.7 | 32,187.3 | +0.067% | C11:tx_1_25_price_35 |
| C20:price_110_gas_16 | 36,685.1 | 36,685.7 | +0.002% | 34,791.4 | 34,774.6 | -0.048% | C20:price_150 |
| C20:price_65_gas_13_5_r8 | 37,617.0 | 37,619.4 | +0.006% | 35,996.2 | 36,014.0 | +0.049% | C20:price_90_gas_14_r9 |
| C04:by_record_price_45_gas_15_5 | 34,441.0 | 34,459.0 | +0.052% | 32,691.3 | 32,802.1 | +0.339% | C20:price_45_gas_16 |
| C11:tx_0_75_renewables_m0_5_price_55_gas_14 | 33,349.7 | 33,430.1 | +0.241% | 32,304.8 | 32,355.0 | +0.155% | C20:price_80_gas_15_5 |
| C01:csiro_renewables_m0_75_price_75 | 37,394.2 | 37,402.6 | +0.022% | 35,993.1 | 36,027.2 | +0.095% | C01:csiro_renewables_low_price_75 |
| C01:csiro_price_85_gas_15_5 | 39,330.1 | 39,347.6 | +0.044% | 37,803.9 | 37,908.6 | +0.277% | C01:csiro_by_record_price_150 |
| C11:near_dear | 41,848.8 | 41,859.9 | +0.026% | 41,577.9 | 41,592.6 | +0.035% | C11:high |
| C11:near_cheap | 22,544.9 | 22,558.1 | +0.058% | 22,203.5 | 22,211.6 | +0.036% | C11:corner_cheap |
| C20:near_dear_price_200 | 48,558.7 | 48,637.1 | +0.161% | 44,067.4 | 43,699.9 | -0.834% | C11:tx_2_price_100 |
| C20:near_cheap_price_75 | 23,873.1 | 23,903.7 | +0.128% | 22,776.9 | 22,897.1 | +0.528% | C20:corner_cheap_price_50 |
| C02:near_dear_25000 | 56,148.6 | 56,152.3 | +0.007% | 55,850.6 | 55,856.6 | +0.011% | C02:corner_dear_31000 |
| C02:near_cheap_8000_price_100 | 26,024.7 | 26,130.5 | +0.406% | 24,827.0 | 24,818.2 | -0.036% | C01:csiro_price_250 |
| C11:tx_1_4_price_45 | 35,308.6 | 35,340.6 | +0.091% | 33,578.7 | 33,383.6 | -0.581% | C11:tx_1_25_price_35 |
| C11:tx_1_6_price_65_gas_15_5 | 37,099.0 | 37,124.2 | +0.068% | 34,843.8 | 35,001.3 | +0.452% | C11:tx_1_25_price_60_gas_15 |
| C12:renewables_p0_25_price_45_gas_15_5 | 35,392.4 | 35,398.7 | +0.018% | 33,725.3 | 33,741.8 | +0.049% | C20:price_45_gas_16 |
| C20:price_50_gas_15 | 35,052.9 | 35,073.6 | +0.059% | 33,386.6 | 33,248.9 | -0.412% | C20:price_45_gas_16 |
| C20:price_60_r4 | 27,218.5 | 27,275.0 | +0.208% | 26,274.6 | 26,312.7 | +0.145% | C20:price_150_gas_15_5 |
| C20:price_130_gas_12_r8 | 38,545.8 | 38,549.3 | +0.009% | 35,699.9 | 35,703.9 | +0.011% | C20:price_75 |
| C12:renewables_p0_75_price_90 | 36,640.2 | 36,642.1 | +0.005% | 34,627.1 | 34,657.3 | +0.087% | C12:renewables_high_price_100 |
| C11:tx_1_75_price_120_gas_16 | 39,051.6 | 39,063.5 | +0.030% | 36,555.6 | 36,596.9 | +0.113% | C11:tx_1_5_price_150 |
| C04:plus_5_price_70_gas_14_5 | 34,069.2 | 34,080.7 | +0.034% | 32,638.9 | 32,712.4 | +0.225% | C20:price_80_gas_15_5 |
| C20:price_300_gas_15 | 39,154.5 | 39,155.6 | +0.003% | 35,674.0 | 35,600.2 | -0.207% | C20:price_250_gas_high |
| C19:wind_1_3_r5_tx_1_5 | 28,789.2 | 28,890.9 | +0.353% | 28,453.7 | 28,590.4 | +0.480% | C19:wind_1_3_ren_low |
| C19:wind_1_5_gas_15_5_ren_m0_5 | 32,472.6 | 32,556.7 | +0.259% | 32,120.1 | 32,244.8 | +0.388% | C19:wind_1_5_ren_low |
| C19:wind_1_3_price_75_life | 35,588.3 | 35,606.4 | +0.051% | 33,521.3 | 33,669.0 | +0.441% | C19:wind_1_3_price_75 |
| C19:wind_1_5_price_50 | 34,957.1 | 34,975.3 | +0.052% | 33,178.4 | 32,986.0 | -0.580% | C19:wind_1_5_price_40 |
| C08:2019_r5 | 26,058.6 | 26,016.9 | -0.160% | 25,731.1 | 25,720.9 | -0.040% | C05:rate_5 |
| C08:2015_tx_1_5 | 32,401.5 | 32,395.8 | -0.018% | 32,131.8 | 32,133.2 | +0.004% | C11:tx_1_5 |
| C19:wind_1_3_price_40 | 34,987.8 | 35,005.7 | +0.051% | 33,214.5 | 33,413.3 | +0.599% | C19:wind_1_3_price_50 |
| C19:wind_1_5_price_120_gas_15_5 | 37,405.9 | 37,406.5 | +0.002% | 35,067.0 | 35,044.0 | -0.066% | C19:wind_1_5_price_150 |
| C19:wind_1_3_nuc_r5 | 30,273.8 | 30,361.5 | +0.290% | 29,893.6 | 29,956.7 | +0.211% | C19:wind_1_3_nuc_r3 |
| C19:wind_1_5_nuc_cost_15000 | 38,604.2 | 38,604.2 | -0.000% | 38,279.6 | 38,279.6 | -0.000% | C19:wind_1_5_nuc_cost_24000 |
| C19:wind_1_3_price_175 | 38,401.4 | 38,413.6 | +0.032% | 34,879.1 | 35,076.6 | +0.566% | C19:wind_1_3_price_200 |
| C19:wind_1_5_price_85 | 35,904.7 | 35,909.4 | +0.013% | 33,916.7 | 33,848.6 | -0.201% | C19:wind_1_5_price_75 |
| C08:2022_price_75 | 33,662.3 | 33,669.7 | +0.022% | 32,161.9 | 32,207.4 | +0.141% | C20:price_75 |
| C08:2013_price_150 | 35,279.9 | 35,275.7 | -0.012% | 32,593.4 | 32,569.0 | -0.075% | C20:price_150 |
| C08:2015_nuc_r5 | 29,593.4 | 29,574.0 | -0.066% | 29,232.4 | 29,228.1 | -0.015% | C01:csiro_gas_high |
| C19:wind_1_3_nuc_price_100 | 39,730.2 | 39,740.5 | +0.026% | 37,651.8 | 37,546.9 | -0.279% | C19:wind_1_3_nuc_price_80 |
| C08:2016_price_25 | 32,908.7 | 33,009.4 | +0.306% | 31,987.5 | 32,023.7 | +0.113% | C20:price_20 |
| C08:2021_price_60 | 33,499.9 | 33,522.4 | +0.067% | 32,192.9 | 32,493.8 | +0.935% | C20:price_75 |
| C08:2023_nuc_r5 | 29,963.4 | 30,028.9 | +0.218% | 29,617.3 | 29,679.1 | +0.209% | C01:csiro_gas_high |
| C08:2014_nuc_r10 | 44,327.5 | 44,067.3 | -0.587% | 44,201.4 | 44,083.3 | -0.267% | C01:csiro_r10 |
| C19:wind_1_3_w2023_r5 | 27,518.6 | 27,511.9 | -0.025% | 27,186.0 | 27,166.4 | -0.072% | C19:wind_1_3_gas_17_45 |
| C19:wind_1_5_w2017_r10 | 39,632.0 | 39,479.6 | -0.385% | 39,561.4 | 39,549.1 | -0.031% | C19:wind_1_5_r10 |
| C08:2016_nuc_price_150 | 38,914.6 | 38,878.9 | -0.092% | 36,853.5 | 36,868.9 | +0.042% | C02:cost_25000_price_150 |
| C19:wind_1_5_w2016_price_150 | 36,008.8 | 35,996.5 | -0.034% | 33,322.0 | 33,327.4 | +0.016% | C19:wind_1_5_price_150 |
| C08:2021_nuc_price_25 | 36,209.1 | 36,370.8 | +0.447% | 35,327.7 | 35,497.2 | +0.480% | C01:csiro_price_25 |
| C08:2014_nuc_price_75 | 36,444.1 | 36,447.5 | +0.009% | 35,049.7 | 35,154.8 | +0.300% | C01:csiro_price_150_gas_low |
| C19:wind_1_3_w2022_price_25 | 32,906.3 | 32,910.0 | +0.011% | 31,719.6 | 31,493.2 | -0.714% | C19:wind_1_3_price_25 |
| C19:wind_1_5_w2014_price_75 | 33,301.5 | 33,327.6 | +0.078% | 31,689.9 | 31,863.3 | +0.547% | C19:wind_1_5_price_75 |
| C01:csiro_price_38 | 37,664.4 | 37,691.5 | +0.072% | 36,477.5 | 36,246.5 | -0.633% | C01:csiro_price_25 |
| C19:wind_1_3_w2023_nuc_r5 | 30,056.0 | 30,152.7 | +0.322% | 29,714.5 | 29,776.9 | +0.210% | C19:wind_1_3_nuc_r3 |
| C19:wind_1_5_w2017_nuc_r10 | 45,736.4 | 45,835.0 | +0.216% | 45,663.8 | 45,907.6 | +0.534% | C19:wind_1_3_nuc_r10 |
| C19:wind_1_3_w2016_nuc_price_25 | 36,888.1 | 37,037.6 | +0.405% | 35,911.0 | 36,063.3 | +0.424% | C19:wind_1_3_nuc_price_25 |
| C19:wind_1_5_w2021_nuc_price_100 | 38,032.9 | 38,000.1 | -0.086% | 36,085.2 | 36,098.9 | +0.038% | C19:wind_1_5_nuc_price_100 |
| C20:price_350 | 39,403.2 | 39,405.2 | +0.005% | 35,985.1 | 36,142.7 | +0.438% | C20:price_360 |
| C01:csiro_price_370 | 42,669.9 | 42,671.2 | +0.003% | 39,522.7 | 39,398.1 | -0.315% | C01:csiro_price_430_gas_low |
| C20:price_350_r5 | 33,222.9 | 33,414.9 | +0.578% | 30,537.1 | 30,612.3 | +0.246% | C20:price_380 |
| C01:csiro_price_300_r8 | 45,678.0 | 45,684.2 | +0.013% | 41,690.4 | 41,747.1 | +0.136% | C01:csiro_price_250 |
| C01:csiro_price_350_gas_15 | 42,718.3 | 42,718.9 | +0.001% | 39,864.2 | 40,001.2 | +0.343% | C01:csiro_price_380 |
| C19:wind_1_5_price_330 | 40,271.8 | 40,274.0 | +0.006% | 35,732.6 | 35,639.9 | -0.259% | C19:wind_1_5_price_316 |
| C19:wind_1_3_nuc_price_375 | 43,745.4 | 43,757.7 | +0.028% | 40,719.9 | 40,347.9 | -0.914% | C19:wind_1_3_nuc_price_350 |
| C08:2017_price_400 | 39,807.2 | 39,724.5 | -0.208% | 37,591.6 | 37,400.3 | -0.509% | C20:price_400 |
| C08:2014_nuc_price_400 | 40,501.1 | 40,492.7 | -0.021% | 38,354.3 | 38,392.1 | +0.099% | C01:csiro_price_400 |
| C20:price_430_gas_11 | 39,734.8 | 39,735.5 | +0.002% | 36,652.8 | 36,687.8 | +0.096% | C20:price_460_gas_low |
| C08:2018_price_350 | 36,001.7 | 36,055.4 | +0.149% | 33,058.4 | 33,346.6 | +0.872% | C20:price_360 |
| C08:2022_nuc_price_350 | 41,129.7 | 41,076.4 | -0.130% | 38,053.7 | 38,011.5 | -0.111% | C01:csiro_price_360 |
| C08:2023_price_200 | 36,144.4 | 36,157.4 | +0.036% | 33,674.5 | 33,530.6 | -0.427% | C20:price_200 |
| C08:2025_nuc_price_200 | 39,817.5 | 39,790.0 | -0.069% | 36,851.4 | 36,789.2 | -0.169% | C01:csiro_price_200 |
| C19:wind_1_5_w2020_price_200 | 35,501.9 | 35,509.6 | +0.022% | 32,521.2 | 32,470.4 | -0.156% | C19:wind_1_5_price_200 |
| C19:wind_1_5_w2016_price_400 | 39,261.8 | 39,305.8 | +0.112% | 37,340.6 | 37,978.3 | +1.708% | C19:wind_1_5_price_400 |
| C20:low_upper (published card, another solve) | | | | 32,822.4 | 32,765.7 | -0.173% | C20:price_38 |
| C01:low (published card, another solve) | | | | 33,234.8 | 33,234.8 | -0.000% | C02:cost_25000 |
| C01:high (published card, another solve) | | | | 36,932.5 | 36,932.2 | -0.001% | C02:cost_25000 |

Held back: 121 runs, mean error 0.245%, worst 1.708%: NOT under 1% of total cost. Lowest signed error: total -0.587%, reported -0.914%.

By combination of limits (S0 CSIRO's fixed share; S1 no share target, a carbon price; S2 the first nuclear plants; S3 both): S0 13 held back, worst 0.182%, shown; S1 35 held back, worst 0.834%, shown; S2 13 held back, worst 0.140%, shown; S3 21 held back, worst 0.633%, shown. The page shows the combinations that pass: 82 runs held back, worst 0.834%.

The newest sliders, judged on their own by combination (their held-back runs aren't counted above): Wind build pace: S0 2 held back, worst 0.480%, shown; S1 7 held back, worst 0.599%, shown; S2 2 held back, worst 0.290%, shown; S3 2 held back, worst 0.914%, shown. Weather year: S0 2 held back, worst 0.160%, shown; S1 7 held back, worst 0.935%, shown; S2 3 held back, worst 0.587%, shown; S3 6 held back, worst 0.480%, shown. Both together: S0 2 held back, worst 0.385%, shown; S1 5 held back, worst 1.708%, NOT shown; S2 2 held back, worst 0.534%, shown; S3 2 held back, worst 0.424%, shown.

How close the page says it is: the wider of the gap above and the step in shown cost beside the setting. It covers 133 of the 133 runs kept aside that can be worked out again, counting those stored since (each batch left out in turn, with the other runs solved by now):

| kept aside first, stored since | error recorded while aside | worked out again without it | step beside it | the page would say, within |
| --- | --- | --- | --- | --- |
| C01:csiro_price_400 | +4.059% | -1.364% | 5.498% | 5.498% |
| C19:wind_1_3_nuc_price_80 | +1.149% | -0.510% | 1.667% | 1.667% |
| C19:wind_1_5_nuc_price_70 | +0.385% | +0.385% | 1.375% | 1.375% |
| C19:wind_1_5_price_200 | +1.129% | +1.129% | 2.006% | 2.006% |
| C19:wind_1_5_w2021_nuc_price_70 | +1.195% | +1.195% | 1.375% | 1.375% |
| C20:price_430 | +0.858% | +0.208% | 3.723% | 3.723% |
| C01:csiro_price_390_r10 | -3.773% | +4.497% | 9.565% | 9.565% |
| C19:wind_1_3_price_350 | -3.799% | +1.377% | 6.244% | 6.244% |
| C19:wind_1_5_nuc_price_316 | -1.259% | +2.237% | 3.419% | 3.419% |

Weather runs stored since that can't be worked out again (without them the page would not offer those years), with the error recorded while they were aside: C08:2017_price_100 +1.138%; C08:2019_price_50 +0.042%; C08:2019_nuc -1.511%; C08:2019_nuc_price_50 +1.094%; C19:wind_1_3_w2019 +1.246%; C19:wind_1_5_w2015 +0.554%; C19:wind_1_3_w2019_price_50 -0.999%; C08:2019_price_300 -0.183%; C08:2021_nuc_price_300 +1.508%.

In all, 129 of 142 full runs kept aside to test the estimate were within 1% of it, and the widest gap was 4.1%.
