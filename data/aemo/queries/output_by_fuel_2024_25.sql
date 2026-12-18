-- NEM generation by fuel, July 2024 to June 2025 (SEM's year 2025): each unit's 5-minute output
-- (DISPATCH_UNIT_SCADA), positive part, in TWh; fuel from the latest registration snapshot
-- (GENUNITS' CO2E_ENERGY_SOURCE through DUALLOC). Test C19 takes 2025's large-scale renewable share
-- from it for the straight line to Renewable 70% (data/pathway/README.md). Months: 2024-07..2025-06.
WITH fuel AS (SELECT d.DUID, min(g.CO2E_ENERGY_SOURCE) AS fuel, count(DISTINCT g.CO2E_ENERGY_SOURCE) AS sources FROM dualloc d JOIN genunits g USING (GENSETID) GROUP BY d.DUID)
SELECT coalesce(fuel, 'unmapped') AS fuel, round(sum(greatest(SCADAVALUE, 0)) / 12 / 1e6, 4) AS twh, round(sum(least(SCADAVALUE, 0)) / 12 / 1e6, 4) AS negative_twh, count(DISTINCT DUID) AS units, max(sources) AS max_sources, min(SETTLEMENTDATE) AS first, max(SETTLEMENTDATE) AS last, count(DISTINCT SETTLEMENTDATE) AS intervals
FROM dispatch_unit_scada LEFT JOIN fuel USING (DUID) WHERE SETTLEMENTDATE > TIMESTAMP '2024-07-01 00:00:00' AND SETTLEMENTDATE <= TIMESTAMP '2025-07-01 00:00:00' GROUP BY ALL ORDER BY twh DESC;
