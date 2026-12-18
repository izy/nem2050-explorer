### Ren70 C08 multi_year

Label: One system that must get through the weather of 2011, 2017 and 2019.  
Expected cost: either

What changed:

- one system run through weather years 2011, 2017, 2019 instead of 2011 (structural: 382,929 weather values) [structural; swapping data]

Built model against the base:

- time periods 4,380 → 13,140 (structural)
- size 4,993,628 rows and 3,351,210 columns → 14,980,328 and 10,052,610
- columns added: hourly flows between regions 1,971,000, hourly generation 1,708,200, storage discharge 919,800, storage charging 919,800, storage levels 919,800, hydro output 131,400, hydro storage levels 131,400
- rows added: transmission flow limits 1,971,000, hourly output limits 1,182,600, hourly minimum output rows 1,182,600, ConMaxElecStateOfCharge 919,800, ConMaxElecDischarSoC 919,800, ConMaxElecDischarPower 919,800, ConMaxElecCharPower 919,800, storage balances 919,590, wind and solar output rows 525,600, hourly demand balances 131,400, hydro storage balances 131,400, ConMaxHydroDischarSoC 131,400, hydro output limits 131,400, ConMaxAnnFuelElecProdYear 405, ConStoNetSOCYear 315, ConHydroInitSoCYear 45
- rows removed: annual capacity factor limits 135, ConStoNetSOC 105, hydro starting level 15
- costs changed: hourly generation 591,300 down
- right-hand sides changed: fossil share ceiling 1 up, fossil share floor 1 down, reserve margins 4 down
- 1,576,800 coefficients changed, in fossil share ceiling (1 rows), fossil share floor (1 rows)
