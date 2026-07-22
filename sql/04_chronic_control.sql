-- ===========================================================================
-- 04_chronic_control.sql
-- Clinical question: among patients with each chronic condition, what share is
-- monitored and controlled? Control rates are the core chronic-care KPI.
-- ===========================================================================
SELECT 'Diabetes: A1c < 8.0' AS control_measure,
       SUM(has_diabetes)                                     AS condition_patients,
       SUM(CASE WHEN a1c_controlled = 1 THEN 1 ELSE 0 END)   AS controlled,
       SUM(CASE WHEN a1c_controlled = 0 THEN 1 ELSE 0 END)   AS uncontrolled,
       SUM(CASE WHEN has_diabetes = 1 AND a1c_controlled IS NULL
                THEN 1 ELSE 0 END)                           AS never_tested,
       ROUND(100.0 * SUM(CASE WHEN a1c_controlled = 1 THEN 1 ELSE 0 END)
           / NULLIF(SUM(has_diabetes), 0), 1)                AS control_rate_pct
FROM patient_indicators
UNION ALL
SELECT 'Hypertension: SBP < 140',
       SUM(has_hypertension),
       SUM(CASE WHEN bp_controlled = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN bp_controlled = 0 THEN 1 ELSE 0 END),
       SUM(CASE WHEN has_hypertension = 1 AND bp_controlled IS NULL
                THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN bp_controlled = 1 THEN 1 ELSE 0 END)
           / NULLIF(SUM(has_hypertension), 0), 1)
FROM patient_indicators;
