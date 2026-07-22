-- ===========================================================================
-- 06_outreach_worklist.sql
-- The operational deliverable: a prioritized outreach worklist -- High &
-- Critical tier patients ranked by risk score, with their open gaps rolled up
-- into one actionable line each. This is what a care manager works from.
-- ===========================================================================
SELECT
    p.patient_id,
    p.age,
    p.sex,
    p.risk_tier,
    p.risk_score,
    p.chronic_count,
    p.open_care_gaps,
    p.ed_visits,
    CASE WHEN p.pcp_assigned = 1 THEN 'Yes' ELSE 'No' END AS has_pcp,
    STRING_AGG(g.care_gap, '; ' ORDER BY g.care_gap)      AS open_gap_list
FROM patient_indicators p
LEFT JOIN v_open_gaps g USING (patient_id)
WHERE p.risk_tier IN ('High', 'Critical')
GROUP BY ALL
ORDER BY p.risk_score DESC, p.open_care_gaps DESC
LIMIT 200;
