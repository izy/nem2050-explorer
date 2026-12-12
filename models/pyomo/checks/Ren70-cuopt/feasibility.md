## Feasibility (residuals in the LP's own units)

**cuopt-pdlp** (Optimal): balances within the gated thresholds.

| group | gate | rows | largest miss | at | rows over threshold | threshold | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hourly balance | yes | 65,700 | 0.05 MW | ConElecDemandSupplyBalance(SEV,917) | 0 | 1 | pass |
| storage | no | 2,496,616 | 0.0137 MW or MWh | ConMaxElecStateOfCharge(BattStor08,NNSW,2901) | 0 | 1 | within |
| annual limits | no | 137 | 0.0305 MWh | ConMaxAnnFuelElecProd(USCBlack,SQ) | 0 | 1 | within |
| other rows | no | 2,431,175 | 0.00255 MW | ConMaxElecTx(NNSW,CNSW,1102) | 0 | 1 | within |
| variable bounds | no | 3,351,210 | 0 MW or MWh |  | 0 | 1 | within |

