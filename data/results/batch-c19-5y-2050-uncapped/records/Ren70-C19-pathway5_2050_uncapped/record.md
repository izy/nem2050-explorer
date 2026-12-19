### Ren70 C19 pathway5_2050_uncapped

Label: The five-year pathway's 2050 step as in C19 high, but with no cap on new wind and solar in that step: the 2030 to 2045 steps never reached the cap, so only the last step changes, and the difference from C19 high is the cap's own effect.  
Expected cost: either

What changed:

- what the earlier step (pathway5_2045) and those before it built, still within its life, stands as existing plant: 46,328 MW of plant, 38,040 MWh of storage and 5,635 MW of lines; their yearly charges at their own steps' prices ($16,245m) are added to the total [adding an option]
- today's power stations still open in 2049-50 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: open-cycle gas 2,629 MW, gas engines 123 MW, solar 10,736 MW, black coal 1,696 MW, wind 7,256 MW; batteries 14,083 MWh [adding an option]
- renewable zone limits less the wind and solar already standing (48,736 MW used in 24 places) [adding or tightening a limit]

Built model against the base:

- right-hand sides changed: annual capacity factor limits 67 up, ConMaxElecCharPower 394,200 up, ConMaxElecDischarPower 394,200 up, ConMaxElecStateOfCharge 394,200 up, transmission flow limits 140,160 up, hourly output limits 293,460 up, resource limits 24 down, hourly minimum output rows 100,740 down, reserve margins 5 up, wind and solar output rows 78,806 down
