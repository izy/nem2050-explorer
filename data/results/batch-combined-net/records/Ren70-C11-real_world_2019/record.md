### Ren70 C11 real_world_2019

Label: Every measured assumption that differs from what has actually happened, set to what has happened, all at once, no nuclear: renewable zone lines 2.126 times and new interconnectors 1.1867 times CSIRO's costs (the record in 2026 money against CSIRO's model), transmission financed at 4% a year as a regulated network is, coal and gas paid off over 40 years and pumped hydro over 60 as such plants have actually run, new wind held to 1.3 GW a year (31.2 GW by 2050), gas power held to its 2022 level, and pumped hydro at its record costs (24 hours 2.105 times, Borumba; 10 hours 1.184 times, Kidston). Weather: the cheapest weather year on record, 2019 (the range's low end). Everything else stays at CSIRO's settings, including wind and solar output lost to network limits inside regions as recorded in 2024 (C10 network_record).  
Expected cost: either

What changed:

- storage capital cost of 10-hour pumped hydro and 24-hour pumped hydro × 1.18 to 2.1 [making something dearer]
- renewable zone transmission cost in 13 places × 1.29 [making something dearer]
- annual capital charge of 5 technologies × 0.874 to 0.931 [making something cheaper]
- storage annual capital charge of 10-hour pumped hydro, 159-hour pumped hydro, 24-hour pumped hydro and 48-hour pumped hydro × 0.95 [making something cheaper]
- interconnector cost in 32 places × 0.72 [making something cheaper]
- new onshore wind capped at 31.2 GW in total [adding or tightening a limit]
- gas-fired generation capped at 13.2 TWh a year [adding or tightening a limit]
- weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 184,197 values) [structural; swapping data]
- economic life changed for 9 technologies (combined-cycle gas 25 → 40 years; combined-cycle gas with CCS 25 → 40 years; large-scale nuclear 30 → 60 years; small modular nuclear 30 → 60 years; open-cycle gas 25 → 40 years; gas engines 25 → 40 years; …) [input]
- storage economic life changed for 4 technologies (10-hour pumped hydro 40 → 60 years; 159-hour pumped hydro 40 → 60 years; 24-hour pumped hydro 40 → 60 years; 48-hour pumped hydro 40 → 60 years) [input]
- annual capital charge of black coal with CCS, combined-cycle gas with CCS, large-scale nuclear and small modular nuclear changed, but they are not allowed (no effect) [input]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 4,993,630 and 3,351,210
- rows added: ConMaxGasGeneration 1, ConMaxNewBuild 1
- costs changed: generating capacity 52 up and 135 down, storage capacity 30 up and 15 down, transmission capacity 32 down
- right-hand sides changed: hourly demand balances 28,234 up and 37,466 down, hydro starting level 1 up and 1 down, hydro storage balances 1,476 up and 7,284 down, fossil share ceiling 1 down, fossil share floor 1 up, reserve margins 2 up and 3 down
- 112,343 coefficients changed, in wind and solar output rows (109,722 rows)
