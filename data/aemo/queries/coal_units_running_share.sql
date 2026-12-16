-- How often each coal unit ran: the share of 5-minute intervals with output above 1 MW, and the
-- average output when running, by calendar year. Fuel comes from the latest registration snapshot
-- (GENUNITS' CO2E_ENERGY_SOURCE through DUALLOC); station and region from DUDETAILSUMMARY. One of the plan's two example questions.
WITH fuel AS (
  SELECT DISTINCT d.DUID, g.CO2E_ENERGY_SOURCE AS fuel
  FROM dualloc d JOIN genunits g USING (GENSETID)
  WHERE g.CO2E_ENERGY_SOURCE IN ('Black coal', 'Brown coal')
),
unit AS (
  SELECT DUID, arg_max(STATIONID, END_DATE) AS STATIONID, arg_max(REGIONID, END_DATE) AS region
  FROM dudetailsummary GROUP BY DUID
)
SELECT year(SETTLEMENTDATE - INTERVAL 1 MINUTE) AS year, s.STATIONNAME AS station, region, DUID, fuel,
       round(avg((SCADAVALUE > 1)::INT), 4) AS share_running,
       round(avg(SCADAVALUE) FILTER (WHERE SCADAVALUE > 1), 1) AS avg_mw_when_running,
       count(*) AS intervals
FROM dispatch_unit_scada JOIN fuel USING (DUID) LEFT JOIN unit USING (DUID) LEFT JOIN station s USING (STATIONID)
GROUP BY ALL
ORDER BY year, station, DUID;
