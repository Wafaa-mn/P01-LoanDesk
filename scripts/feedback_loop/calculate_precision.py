import sqlite3

conn = sqlite3.connect("output/loandesk.db")

query = """
SELECT
    f.RuleID,
    COUNT(*) AS TotalFlags,
    SUM(
        CASE WHEN rc.CaseID IS NOT NULL THEN 1 ELSE 0 END
    ) AS ConfirmedFlags,
    COUNT(*) - SUM(
        CASE WHEN rc.CaseID IS NOT NULL THEN 1 ELSE 0 END
    ) AS FalsePositiveFlags,
    ROUND(
        100.0 * SUM(
            CASE WHEN rc.CaseID IS NOT NULL THEN 1 ELSE 0 END
        ) / COUNT(*),
        2
    ) AS PrecisionPercent
FROM flags f
LEFT JOIN review_codes rc
    ON rc.CaseID = f.RecordID
    AND rc.ReasonCode = f.ReasonCode
GROUP BY f.RuleID
ORDER BY f.RuleID;
"""

print("PRECISION BY RULE")
print("-" * 75)
print(f"{'Rule':<8}{'Total':>10}{'Confirmed':>13}{'False Pos.':>13}{'Precision':>14}")

for row in conn.execute(query):
    print(f"{row[0]:<8}{row[1]:>10}{row[2]:>13}{row[3]:>13}{row[4]:>13.2f}%")

conn.close()
