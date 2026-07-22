-- ===========================================================================
-- 02_care_gap_prevalence.sql
-- Care-management question: which care gaps are most common, and how much of
-- each gap sits in high-risk tiers where outreach matters most?
-- ===========================================================================
SELECT
    g.care_gap,
    COUNT(*)                                               AS patients_with_gap,
    ROUND(100.0 * COUNT(*) /
        (SELECT COUNT(*) FROM patient_indicators), 1)      AS pct_of_population,
    SUM(CASE WHEN p.risk_tier IN ('High','Critical') THEN 1 ELSE 0 END)
                                                           AS in_high_or_critical,
    ROUND(100.0 * SUM(CASE WHEN p.risk_tier IN ('High','Critical') THEN 1 ELSE 0 END)
        / COUNT(*), 1)                                     AS pct_gap_in_high_risk
FROM v_open_gaps g
JOIN patient_indicators p USING (patient_id)
GROUP BY g.care_gap
ORDER BY patients_with_gap DESC;
