# Surrogate leave-one-out test (speed list item 14)

Library: the thirteen published 2050 scenarios in `data/targets/gencost-2026-27-draft-slcoe.csv`, one input (renewable share target). Each scenario is left out in turn and predicted from the other twelve. Fossil97 and Ren97 are the ends of the range, so leaving them out means extrapolating; they are scored separately.

Prediction time: 65 microseconds a number (fit included).

| Method | Total cost, interior: mean / max % | Total cost, ends: max % | Average cost, interior: mean / max % | Generation mix, interior: mean / max pp | Generation mix, ends: max pp |
| --- | --- | --- | --- | --- | --- |
| linear | 0.75 / 2.87 (Ren90) | 0.55 (Ren97) | 0.75 / 2.81 (Ren90) | 0.28 / 2.33 (CCGT in Fossil60) | 1.22 (Onshore wind in Ren97) |
| pchip | 0.26 / 1.46 (Ren90) | 0.14 (Ren97) | 0.27 / 1.4 (Ren90) | 0.22 / 2.1 (Black coal USC in Ren70) | 1.21 (Onshore wind in Ren97) |
| poly2 | 1.82 / 3.84 (Ren80) | 5.02 (Ren97) | 1.81 / 3.87 (Ren80) | 0.73 / 5.34 (CCGT in Fossil60) | 5.57 (OCGT in Ren97) |
| poly3 | 0.97 / 2.82 (Ren90) | 2.79 (Ren97) | 0.97 / 2.76 (Ren90) | 0.44 / 3.62 (CCGT in Fossil60) | 3.31 (Solar PV in Ren97) |

pp: percentage points of total generation.

Limits: this covers the renewable share only. The library has no runs that vary other inputs, so a surrogate for those can't be trained or tested until sweep results exist. Leaving one scenario out doubles the gap between neighbours, so a share between two library runs is likely predicted better than this, though that is not tested here.

Source: GenCost 2026-27 consultation draft, © CSIRO, CC BY 4.0.
