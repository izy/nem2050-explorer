### Ren70 C08 2019

Label: Weather year 2019 instead of 2011.  
Expected cost: either

What changed:

- weather year 2019 in place of 2011: demand, hydro inflows, peak demand, wind and solar output swapped (structural: 183,748 values) [structural; swapping data]

Built model against the base:

- right-hand sides changed: ConElecDemandSupplyBalance 28,234 up 37,466 down, ConHydroInitSoC 1 up 1 down, ConHydroStateOfChargeBalance 1,476 up 7,284 down, ConMaxFossil 0 up 1 down, ConMinFossil 1 up 0 down, ConReserveMargin 2 up 3 down
- coefficients changed: 111,894 in rows ConVREGenDefinition 109,273
