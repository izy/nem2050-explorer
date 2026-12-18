# Batch results: c07-inertia.json, from Ren70

Base (NUC): total cost 32,447.7 $m a year; 127.47 $/MWh in the SEM reporting view; Optimal; 1 MW: pass (run_sem.py's check on this answer).

| Assumption | Case | Answer | Total cost change, $m/yr | % | Expected | Gate | Worst hour, MW | NUC check | Publish |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| System strength and inertia | inertia_allocation_flywheel | NUC | +3 | +0.01 | up | pass | 0.0 | the answer is the NUC's | yes |
| System strength and inertia | inertia_secure_new | NUC | +185 | +0.57 | up | pass | 0.0 | the answer is the NUC's | yes |

## For review

- Held: none.
- Biggest movers: C07 inertia_secure_new (+0.57%), C07 inertia_allocation_flywheel (+0.01%)

## Label and change record

**C07 inertia_allocation_flywheel** (test C07/inertia_allocation_flywheel, test file 7cb8174d7c, model bc990813b3)

- Label: Each state must have its share of AEMO's inertia level for the connected grid every period (Tasmania its satisfactory level), from the synchronous plant running there or from flywheels added to synchronous condensers built for system strength, at $170 per MWs a year. Expected cost: up.
- Record: a minimum of inertia in each state every period (NSW 9,600, QLD 10,500, SA 4,300, TAS 3,200, VIC 11,800 MWs), met by synchronous plant or by inertia bought at 170 $ per MWs a year [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 5,015,533 and 3,351,220; columns added: InertiaBuyCost 5, InertiaBought 5; rows added: ConMinInertia 21,900, ConInertiaBuyCost 5
- Mix: the mix barely moves.

**C07 inertia_secure_new** (test C07/inertia_secure_new, test file 7cb8174d7c, model bc990813b3)

- Label: Each state must have AEMO's secure level of inertia every period (as if it could be cut off from the rest of the grid), from the synchronous plant running there or from new synchronous condensers with flywheels at $7,600 per MWs a year. Expected cost: up.
- Record: a minimum of inertia in each state every period (NSW 12,500, QLD 13,700, SA 5,600, TAS 3,800, VIC 15,400 MWs), met by synchronous plant or by inertia bought at 7,600 $ per MWs a year [changing a limit]
- Built model: size 4,993,628 rows and 3,351,210 columns → 5,015,533 and 3,351,220; columns added: InertiaBuyCost 5, InertiaBought 5; rows added: ConMinInertia 21,900, ConInertiaBuyCost 5
- Mix: generation share: coal −0.3 points, solar +0.3 points, gas +0.3 points, wind −0.2 points, hydro −0.07 points.

Mix thresholds (fixed at trial batch 1's values, points): Coal 0.007, Gas 0.008, Hydro 0.03, Hydrogen 0.0, Nuclear 0.001, Solar 0.008, Wind 0.021.

Generation share change against the base, percentage points:

| Assumption | Case | Coal | Gas | Hydrogen | Hydro | Solar | Wind | Nuclear |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| System strength and inertia | inertia_allocation_flywheel | +0.01 | +0.00 | +0.00 | -0.03 | +0.01 | +0.02 | +0.00 |
| System strength and inertia | inertia_secure_new | -0.35 | +0.27 | +0.00 | -0.07 | +0.35 | -0.21 | +0.00 |
