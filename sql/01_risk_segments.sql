-- ===========================================================================
-- 01_risk_segments.sql
-- Care-management question: how does the population stratify into risk tiers,
-- and what does each tier look like clinically and operationally?
-- ===========================================================================
SELECT
    risk_tier,
    COUNT(*)                                               AS patients,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)     AS pct_of_population,
    ROUND(AVG(age), 1)                                     AS avg_age,
    ROUND(AVG(chronic_count), 2)                           AS avg_chronic_conditions,
    ROUND(AVG(open_care_gaps), 2)                          AS avg_open_gaps,
    ROUND(AVG(ed_visits), 2)                               AS avg_ed_visits,
    ROUND(100.0 * AVG(CASE WHEN pcp_assigned = 1 THEN 1.0 ELSE 0 END), 1) AS pct_with_pcp,
    ROUND(AVG(risk_score), 2)                              AS avg_risk_score
FROM patient_indicators
GROUP BY risk_tier
ORDER BY avg_risk_score DESC;
