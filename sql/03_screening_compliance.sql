-- ===========================================================================
-- 03_screening_compliance.sql
-- Quality question: screening compliance among the ELIGIBLE population, by
-- measure -- the HEDIS-style denominator discipline that makes rates honest.
-- ===========================================================================
SELECT 'Mammogram (F 50-74)' AS measure,
       SUM(mammo_eligible)                                    AS eligible,
       SUM(CASE WHEN mammo_done = 1 THEN 1 ELSE 0 END)        AS compliant,
       ROUND(100.0 * SUM(CASE WHEN mammo_done = 1 THEN 1 ELSE 0 END)
           / NULLIF(SUM(mammo_eligible), 0), 1)               AS compliance_pct
FROM patient_indicators
UNION ALL
SELECT 'Colonoscopy (45-75)',
       SUM(colo_eligible),
       SUM(CASE WHEN colo_done = 1 THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN colo_done = 1 THEN 1 ELSE 0 END)
           / NULLIF(SUM(colo_eligible), 0), 1)
FROM patient_indicators
UNION ALL
SELECT 'Flu vaccine (2025 season)',
       COUNT(*),
       SUM(flu_vaccine_current),
       ROUND(100.0 * SUM(flu_vaccine_current) / COUNT(*), 1)
FROM patient_indicators
UNION ALL
SELECT 'Annual wellness visit',
       COUNT(*),
       SUM(wellness_visit_done),
       ROUND(100.0 * SUM(wellness_visit_done) / COUNT(*), 1)
FROM patient_indicators
UNION ALL
SELECT 'A1c test in 12mo (diabetics)',
       SUM(has_diabetes),
       SUM(a1c_tested_12m),
       ROUND(100.0 * SUM(a1c_tested_12m) / NULLIF(SUM(has_diabetes), 0), 1)
FROM patient_indicators
ORDER BY compliance_pct;
