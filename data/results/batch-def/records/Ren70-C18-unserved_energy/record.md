### Ren70 C18 unserved_energy

Label: A little unserved energy allowed (up to 0.002% of demand) at 20,000 $/MWh.  
Expected cost: down

What changed:

- unserved energy allowed (up to 0.002% of each region's demand, at 20,000 $/MWh) [adding an option]

Built model against the base:

- time periods 4,380 → 0 (structural)
- size 4,993,628 rows and 3,351,210 columns → 4,993,633 and 3,416,910
- columns added: UnservedEnergy 65,700
- rows added: ConElecDemandSupplyBalanceUSE 65,700, ConMaxUnservedEnergy 5
- rows removed: hourly demand balances 65,700
