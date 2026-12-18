### Ren70 C19 pathway_2050_after_target

Label: The pathway's 2050 step after the 2035 step at the 82% national target: CSIRO's 2050 model with what that step built, and today's plants still open in 2050, standing as existing plant, and the 2035 builds' yearly charges added to the total.  
Expected cost: either

What changed:

- what the 2035 step (pathway_2035_target) built stands as existing plant: 34,273 MW of plant, 29,304 MWh of storage and 26,202 MW of lines; their yearly charges at 2035 prices ($12,123m) are added to the total [adding an option]
- today's power stations still open in 2049-50 (AEMO 2025 IASR, closure years applied) as existing plant with no build cost: open-cycle gas 2,629 MW, gas engines 123 MW, solar 10,736 MW, black coal 1,696 MW, wind 7,256 MW; batteries 14,083 MWh [adding an option]
- renewable zone limits less the wind and solar already standing (48,250 MW used in 24 places) [adding or tightening a limit]

Built model against the base:

- right-hand sides changed: annual capacity factor limits 64 up, ConMaxElecCharPower 394,200 up, ConMaxElecDischarPower 394,200 up, ConMaxElecStateOfCharge 394,200 up, transmission flow limits 122,640 up, hourly output limits 280,320 up, resource limits 24 down, hourly minimum output rows 91,980 down, reserve margins 5 up, wind and solar output rows 78,806 down
