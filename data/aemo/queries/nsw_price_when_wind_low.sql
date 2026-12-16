-- Average NSW dispatch price in intervals when NSW wind output was under 10% of NSW wind capacity
-- (the sum of each wind unit's highest output in the period), and separately under 10% of NSW demand.
-- One of the plan's two example questions. Interventions are left out.
WITH wind_units AS (
  SELECT DISTINCT d.DUID FROM dualloc d JOIN genunits g USING (GENSETID)
  JOIN dudetailsummary s ON s.DUID = d.DUID
  WHERE g.CO2E_ENERGY_SOURCE = 'Wind' AND s.REGIONID = 'NSW1'
),
wind AS (
  SELECT SETTLEMENTDATE, sum(greatest(SCADAVALUE, 0)) AS mw
  FROM dispatch_unit_scada JOIN wind_units USING (DUID) GROUP BY 1
),
cap AS (SELECT sum(mx) AS mw FROM (SELECT DUID, max(SCADAVALUE) AS mx FROM dispatch_unit_scada JOIN wind_units USING (DUID) GROUP BY 1)),
nsw AS (
  SELECT p.SETTLEMENTDATE, p.RRP, r.TOTALDEMAND
  FROM dispatchprice p JOIN dispatchregionsum r USING (SETTLEMENTDATE, REGIONID, INTERVENTION)
  WHERE p.REGIONID = 'NSW1' AND p.INTERVENTION = 0
)
SELECT 'wind under 10% of capacity' AS test, count(*) AS intervals, round(avg(n.RRP), 2) AS avg_price,
       (SELECT round(avg(RRP), 2) FROM nsw) AS avg_price_all_intervals
FROM nsw n JOIN wind w USING (SETTLEMENTDATE), cap WHERE w.mw < 0.10 * cap.mw
UNION ALL
SELECT 'wind under 10% of demand', count(*), round(avg(n.RRP), 2), (SELECT round(avg(RRP), 2) FROM nsw)
FROM nsw n JOIN wind w USING (SETTLEMENTDATE) WHERE w.mw < 0.10 * n.TOTALDEMAND;
