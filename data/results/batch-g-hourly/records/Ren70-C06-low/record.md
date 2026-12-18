### Ren70 C06 low

Label: Hourly time steps instead of 2-hour steps.  
Expected cost: either

What changed:

- time steps of 1 h (8,760 a year) in place of 2 h (4,380), traces by sample (structural) [structural; changing time steps]

Built model against the base:

- time periods 4,380 → 8,760 (structural)
- size 4,993,628 rows and 3,351,210 columns → 9,986,828 and 6,701,910
- columns added: hourly flows between regions 985,500, hourly generation 854,100, storage discharge 459,900, storage charging 459,900, storage levels 459,900, hydro output 65,700, hydro storage levels 65,700
- rows added: transmission flow limits 985,500, hourly output limits 591,300, hourly minimum output rows 591,300, storage balances 459,900, ConMaxElecStateOfCharge 459,900, ConMaxElecDischarSoC 459,900, ConMaxElecDischarPower 459,900, ConMaxElecCharPower 459,900, wind and solar output rows 262,800, hourly demand balances 65,700, hydro storage balances 65,700, ConMaxHydroDischarSoC 65,700, hydro output limits 65,700
- costs changed: hourly generation 591,300 down
- right-hand sides changed: hourly demand balances 32,293 up and 33,407 down, hydro starting level 4 down, hydro storage balances 2,568 up and 14,952 down, fossil share ceiling 1 up, fossil share floor 1 down, reserve margins 4 down
- 3,633,068 coefficients changed, in ConMaxElecDischarSoC (459,900 rows), storage balances (459,795 rows), wind and solar output rows (122,660 rows), hydro storage balances (65,700 rows), ConMaxHydroDischarSoC (65,700 rows), annual capacity factor limits (135 rows), ConStoNetSOC (105 rows), fossil share ceiling (1 rows), fossil share floor (1 rows)
