-- Feedback Loop: precision by rule
-- A flag is confirmed when its CaseID and ReasonCode
-- appear together in the human-reviewed review_codes table.

SELECT
    f.RuleID,
    COUNT(*) AS TotalFlags,
    SUM(
        CASE
            WHEN rc.CaseID IS NOT NULL THEN 1
            ELSE 0
        END
    ) AS ConfirmedFlags,
    COUNT(*) - SUM(
        CASE
            WHEN rc.CaseID IS NOT NULL THEN 1
            ELSE 0
        END
    ) AS FalsePositiveFlags,
    ROUND(
        100.0 * SUM(
            CASE
                WHEN rc.CaseID IS NOT NULL THEN 1
                ELSE 0
            END
        ) / COUNT(*),
        2
    ) AS PrecisionPercent
FROM flags AS f
LEFT JOIN review_codes AS rc
    ON rc.CaseID = f.RecordID
    AND rc.ReasonCode = f.ReasonCode
GROUP BY f.RuleID
ORDER BY f.RuleID;
