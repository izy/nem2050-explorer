# Batch results: batch-c10-finer.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How many regions the model uses | network_record | NUC | +273 | +0.84 | up | held | 0.000114 | the answer is the NUC's | held |
| How many regions the model uses | network_by_state | NUC | +243 | +0.75 | up | held | 1.2e-05 | the answer is the NUC's | held |

## For review

- Held: C10 network_record: the record has changes it cannot name: wind and solar output changed without a weather year or time step in the case (check); the label says what the record doesn't do: changing a limit; the label expects cost up, but the record's changes make it either (not certain)
- Held: C10 network_by_state: the record has changes it cannot name: wind and solar output changed without a weather year or time step in the case (check); the label says what the record doesn't do: changing a limit; the label expects cost up, but the record's changes make it either (not certain)
- Biggest movers: C10 network_record (+0.84%), C10 network_by_state (+0.75%)

## Label and change record

**C10 network_record** (test C10/network_record, test file 6113b17103, model 4634655460)

- Label: Network limits inside regions, which CSIRO's 15-region model doesn't have, taken at the record: every onshore wind farm's output reduced by 1.1% and every large solar farm's by 4.5%, the shares AEMO reports were lost to network limits in 2024. Expected cost: up.
- Record: wind and solar output changed without a weather year or time step in the case (check) [unknown]
- Built model: 78,806 coefficients changed, in wind and solar output rows (78,806 rows)
- Mix: generation share: solar −0.9 points, wind +0.9 points, gas +0.2 points, coal −0.2 points.

**C10 network_by_state** (test C10/network_by_state, test file 6113b17103, model 4634655460)

- Label: As network_record, with AEMO's NEM-wide 2024 network curtailment shares (wind 1.1%, solar 4.5%) spread across the states in proportion to each state's recorded total curtailment in 2024 (the data site's record: AEMO's dispatch records, network limits and offers together), so Victoria and South Australia lose most. Expected cost: up.
- Record: wind and solar output changed without a weather year or time step in the case (check) [unknown]
- Built model: 76,603 coefficients changed, in wind and solar output rows (76,603 rows)
- Mix: generation share: solar −1.1 points, wind +1.1 points, gas +0.5 points, coal −0.4 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| How many regions the model uses | network_record | -0.17 | +0.20 | +0.00 | +0.01 | -0.93 | +0.89 | +0.00 |
| How many regions the model uses | network_by_state | -0.43 | +0.47 | +0.00 | +0.01 | -1.10 | +1.05 | +0.00 |
