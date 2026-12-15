### Ren70 C10 low

Label: Each state run as one node: no limits or losses on links inside a state.  
Expected cost: down

What changed:

- links within each state unlimited and lossless [relaxing a limit]

Built model against the base:

- time periods 4,380 → 0 (structural)
- size 4,993,628 rows and 3,351,210 columns → 4,835,948 and 3,351,210
- rows added: ConElecDemandSupplyBalanceState 65,700
- rows removed: transmission flow limits 157,680, hourly demand balances 65,700
