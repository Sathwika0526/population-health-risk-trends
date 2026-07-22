-- ===========================================================================
-- 00_schema.sql -- base tables loaded by build_database.py:
--   patients, conditions, encounters, labs, screenings,
--   patient_indicators (Python-prepared spine), monthly_trends
-- This script adds convenience views used by the analyses.
-- ===========================================================================

-- Long-form care-gap view: one row per open gap per patient.
CREATE OR REPLACE VIEW v_open_gaps AS
SELECT patient_id, 'A1c overdue'        AS care_gap FROM patient_indicators WHERE gap_a1c_overdue = 1
UNION ALL SELECT patient_id, 'A1c uncontrolled'  FROM patient_indicators WHERE gap_a1c_uncontrolled = 1
UNION ALL SELECT patient_id, 'BP uncontrolled'   FROM patient_indicators WHERE gap_bp_uncontrolled = 1
UNION ALL SELECT patient_id, 'Mammogram due'     FROM patient_indicators WHERE gap_mammo = 1
UNION ALL SELECT patient_id, 'Colonoscopy due'   FROM patient_indicators WHERE gap_colo = 1
UNION ALL SELECT patient_id, 'No PCP assigned'   FROM patient_indicators WHERE gap_no_pcp = 1
UNION ALL SELECT patient_id, 'No visit in 12mo'  FROM patient_indicators WHERE gap_no_recent_visit = 1;

-- Encounters with a monthly calendar grain.
CREATE OR REPLACE VIEW v_encounters_monthly AS
SELECT
    DATE_TRUNC('month', encounter_date) AS month,
    encounter_type,
    COUNT(*)                            AS encounters,
    COUNT(DISTINCT patient_id)          AS patients_seen
FROM encounters
GROUP BY 1, 2;
