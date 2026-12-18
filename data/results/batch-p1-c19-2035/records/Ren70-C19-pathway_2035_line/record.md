### Ren70 C19 pathway_2035_line

Label: The pathway's 2035 step at a straight line from 2025's large-scale renewable share (33.1%, AEMO's metered output for 2024-25) to Renewable 70%'s 70% in 2050: 47.9% in 2035 (fossil share 52.1%).  
Expected cost: either

What changed:

- today's power stations still open in 2034-35 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: brown coal 1,160 MW, combined-cycle gas 2,735 MW, open-cycle gas 7,490 MW, gas engines 354 MW, solar 16,542 MW, black coal 7,140 MW, wind 16,583 MW; batteries 31,540 MWh [adding an option]
- customer batteries (virtual power plants) scaled to 2034-35 by AEMO's forecast growth: 1,932 MWh in place of CSIRO's 2050 8,384 MWh [removing an option]
- renewable zone limits less the wind and solar already standing (32,673 MW used in 24 places) [adding or tightening a limit]
- fossil share target set to 52.13% (a 47.87% renewable share) [changing limits both ways]
- CSIRO's own 2035 demand, wind and solar traces in place of 2050's (weather year 2011, the same 2 h steps; structural: 91,698 values) [structural; swapping data]
- CSIRO's own 2035 costs in place of its 2050 ones: build costs of plant, storage and transmission, fuel prices and inverter remediation (63 values; brown coal's fuel price in its slot, below) [structural; swapping data]
- brown coal (1,160 MW, Loy Yang B) in the coal-with-carbon-capture slot, which Renewable 70% may not build: AEMO's fuel cost, heat rate (13.63 GJ/MWh), running cost and emissions, no capture or carbon storage, and black coal's yearly output cap [structural; swapping data]

Built model against the base:

- costs changed: generating capacity 120 up and 75 down, hourly generation 197,100 up and 328,500 down, storage capacity 45 up and 45 down, transmission capacity 32 down
- right-hand sides changed: hourly demand balances 43,701 up and 21,999 down, annual capacity factor limits 21 up, ConMaxElecCharPower 78,840 up and 13,140 down, ConMaxElecDischarPower 78,840 up and 13,140 down, ConMaxElecStateOfCharge 78,840 up and 13,140 down, fossil share ceiling 1 up, hourly output limits 91,980 up, resource limits 24 down, fossil share floor 1 down, hourly minimum output rows 43,800 down, reserve margins 5 up, wind and solar output rows 78,799 down
- 26,201 coefficients changed, in wind and solar output rows (25,983 rows), annual capacity factor limits (15 rows)
