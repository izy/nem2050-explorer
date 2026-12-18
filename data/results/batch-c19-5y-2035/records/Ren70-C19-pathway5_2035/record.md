### Ren70 C19 pathway5_2035

Label: The five-year pathway's 2035 step: CSIRO's model for 2035 with today's plants still open then and what the earlier steps built, at 47.9% renewable, with new wind and solar capped at the 2021-25 build rate.  
Expected cost: either

What changed:

- what the earlier step (pathway5_2030) and those before it built, still within its life, stands as existing plant: 1,630 MW of plant, 766 MWh of storage and 781 MW of lines; their yearly charges at their own steps' prices ($534m) are added to the total [adding an option]
- today's power stations still open in 2034-35 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: brown coal 1,160 MW, combined-cycle gas 2,735 MW, open-cycle gas 7,490 MW, gas engines 354 MW, solar 16,542 MW, black coal 7,140 MW, wind 16,583 MW; batteries 31,540 MWh [adding an option]
- customer batteries (virtual power plants) scaled to 2034-35 by AEMO's forecast growth: 1,932 MWh in place of CSIRO's 2050 8,384 MWh [removing an option]
- renewable zone limits less the wind and solar already standing (32,673 MW used in 24 places) [adding or tightening a limit]
- new onshore wind, large-scale solar capped at 16.1 GW in total [adding or tightening a limit]
- fossil share target set to 52.13% (a 47.87% renewable share) [changing limits both ways]
- CSIRO's own 2035 demand, wind and solar traces in place of 2050's (weather year 2011, the same 2 h steps; structural: 91,698 values) [structural; swapping data]
- CSIRO's own 2035 costs in place of its 2050 ones: build costs of plant, storage and transmission, fuel prices and inverter remediation (63 values; brown coal's fuel price in its slot, below) [structural; swapping data]
- brown coal (1,160 MW, Loy Yang B) in the coal-with-carbon-capture slot, which Renewable 70% may not build: AEMO's fuel cost, heat rate (13.63 GJ/MWh), running cost and emissions, no capture or carbon storage, and black coal's yearly output cap [structural; swapping data]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,629 and 3,351,210
- rows added: ConMaxNewBuild 1
- costs changed: generating capacity 120 up and 75 down, hourly generation 197,100 up and 328,500 down, storage capacity 45 up and 45 down, transmission capacity 32 down
- right-hand sides changed: hourly demand balances 43,701 up and 21,999 down, annual capacity factor limits 65 up, ConMaxElecCharPower 372,300 up and 13,140 down, ConMaxElecDischarPower 372,300 up and 13,140 down, ConMaxElecStateOfCharge 372,300 up and 13,140 down, transmission flow limits 70,080 up, fossil share ceiling 1 up, hourly output limits 284,700 up, resource limits 24 down, fossil share floor 1 down, hourly minimum output rows 96,360 down, reserve margins 5 up, wind and solar output rows 78,799 down
- 26,201 coefficients changed, in wind and solar output rows (25,983 rows), annual capacity factor limits (15 rows)
