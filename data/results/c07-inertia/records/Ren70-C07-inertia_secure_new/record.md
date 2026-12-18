### Ren70 C07 inertia_secure_new

Label: Each state must have AEMO's secure level of inertia every period (as if it could be cut off from the rest of the grid), from the synchronous plant running there or from new synchronous condensers with flywheels at $7,600 per MWs a year.  
Expected cost: up

What changed:

- a minimum of inertia in each state every period (NSW 12,500, QLD 13,700, SA 5,600, TAS 3,800, VIC 15,400 MWs), met by synchronous plant or by inertia bought at 7,600 $ per MWs a year [adding or tightening a limit]

Built model against the base:

- size 4,993,628 rows and 3,351,210 columns → 5,015,533 and 3,351,220
- columns added: InertiaBuyCost 5, InertiaBought 5
- rows added: ConMinInertia 21,900, ConInertiaBuyCost 5
