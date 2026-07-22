-- ===========================================================================
-- 05_utilization_trends.sql
-- Demand question: monthly encounter volume by type with a 3-month moving
-- average -- the trend view care managers watch for demand shifts.
-- ===========================================================================
SELECT
    month,
    encounter_type,
    encounters,
    patients_seen,
    ROUND(AVG(encounters) OVER (
        PARTITION BY encounter_type ORDER BY month
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 1) AS encounters_3mo_avg
FROM v_encounters_monthly
ORDER BY encounter_type, month;
