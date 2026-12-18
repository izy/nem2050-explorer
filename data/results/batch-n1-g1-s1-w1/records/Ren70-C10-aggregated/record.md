### Ren70 C10 aggregated

Label: 5 regions instead of 15: each state run as one region, with its demand, wind and solar traces and limits, hydro, storage and links between states pooled.  
Expected cost: either

What changed:

- each state run as one region in place of 15 sub-regions: demand, wind and solar traces and limits, hydro, storage and the links between states pooled by state (structural: 199,284 values in 17 inputs) [structural; swapping data]

Built model against the base:

- costs changed: generating capacity 51 up and 38 down, storage capacity 18 up and 63 down, transmission capacity 10 up and 32 down
- right-hand sides changed: hourly demand balances 41,712 up and 19,608 down, hydro starting level 3 up and 3 down, hydro storage balances 13,140 up and 13,140 down, ConMaxElecCharPower 30,660 up and 61,320 down, ConMaxElecDischarPower 30,660 up and 61,320 down, ConMaxElecStateOfCharge 30,660 up and 61,320 down, transmission flow limits 43,800 up and 140,160 down, hydro output limits 13,140 up and 13,140 down, resource limits 8 up and 18 down
- 1,392,059 coefficients changed, in ConMaxElecStateOfCharge (267,180 rows), ConMaxElecDischarPower (267,180 rows), ConMaxElecCharPower (267,180 rows), hourly output limits (197,100 rows), transmission flow limits (183,960 rows), wind and solar output rows (111,231 rows), reserve margins (4 rows)
