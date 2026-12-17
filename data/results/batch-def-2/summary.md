# Batch results: batch-def-2.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How many regions the model uses | low | NUC | -2,142 | -6.60 | down | pass | 0.0 | the answer is the NUC's | yes |
| How reliable the grid must be | unserved_energy | NUC | +0 | +0.00 | down | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C10 low (-6.60%), C18 unserved_energy (+0.00%)

## Label and change record

**C10 low** (test C10/low, test file 3c82a2d4e1, model 7fbedaac81)

- Label: Each state run as one node: no limits or losses on links inside a state. Expected cost: down.
- Record: links within each state unlimited and lossless [changing a limit]
- Built model: time periods 4,380 → 0 (structural); size 4,993,628 rows and 3,351,210 columns → 4,835,948 and 3,351,210; rows added: ConElecDemandSupplyBalanceState 65,700; rows removed: transmission flow limits 157,680, hourly demand balances 65,700
- Mix: generation share: gas +6.1 points, coal −5.3 points, solar −1.0 points, hydro +0.2 points, wind −0.07 points.

**C18 unserved_energy** (test C18/unserved_energy, test file 3c82a2d4e1, model 7fbedaac81)

- Label: A little unserved energy allowed (up to 0.002% of demand) at 20,000 $/MWh. Expected cost: down.
- Record: unserved energy allowed (up to 0.002% of each region's demand, at 20,000 $/MWh) [adding an option]
- Built model: time periods 4,380 → 0 (structural); size 4,993,628 rows and 3,351,210 columns → 4,993,633 and 3,416,910; columns added: UnservedEnergy 65,700; rows added: ConElecDemandSupplyBalanceUSE 65,700, ConMaxUnservedEnergy 5; rows removed: hourly demand balances 65,700
- Mix: the mix barely moves.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How many regions the model uses | low | -5.30 | +6.13 | +0.00 | +0.23 | -0.99 | -0.07 | +0.00 |
| How reliable the grid must be | unserved_energy | -0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.00 | +0.00 |
