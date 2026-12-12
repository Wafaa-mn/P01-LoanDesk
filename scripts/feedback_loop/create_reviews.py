import csv
from collections import defaultdict

confirmed_codes = {
    "L-0002": ["DUE_ON_HOLIDAY", "TOO_MANY_OPEN_LOANS"],
    "L-0003": ["DAMAGED_OR_INCOMPLETE"],
    "L-0004": ["LATE_OR_OVERDUE"],
    "L-0005": [],
    "L-0006": ["TOO_MANY_OPEN_LOANS"],
    "L-0007": ["DAMAGED_OR_INCOMPLETE"],
    "L-0009": ["TOO_MANY_OPEN_LOANS"],
    "L-0011": ["DUE_ON_HOLIDAY", "LATE_OR_OVERDUE", "TOO_MANY_OPEN_LOANS"],
    "L-0013": ["DAMAGED_OR_INCOMPLETE"],
    "L-0016": ["DUE_ON_HOLIDAY"],
    "L-0018": ["LATE_OR_OVERDUE", "EXTENSION_ON_OVERDUE"],
    "L-0020": ["TOO_MANY_OPEN_LOANS"],
    "L-0023": ["DAMAGED_OR_INCOMPLETE"],
    "L-0026": ["TOO_MANY_OPEN_LOANS"],
    "L-0027": ["TOO_MANY_OPEN_LOANS"],
    "L-0029": ["DAMAGED_OR_INCOMPLETE"],
    "L-0035": ["DUE_ON_HOLIDAY"],
    "L-0037": ["LATE_OR_OVERDUE"],
    "L-0038": ["DAMAGED_OR_INCOMPLETE"],
    "L-0040": ["DAMAGED_OR_INCOMPLETE"],
    "L-0041": ["DUE_ON_HOLIDAY"],
    "L-0043": ["DAMAGED_OR_INCOMPLETE"],
    "L-0045": ["TOO_MANY_OPEN_LOANS"],
    "L-0046": ["TOO_MANY_OPEN_LOANS"],
    "L-0047": ["LATE_OR_OVERDUE", "EXTENSION_ON_OVERDUE"],
    "L-0049": ["TOO_MANY_OPEN_LOANS"],
    "L-0050": ["LATE_OR_OVERDUE"],
    "L-0051": ["DAMAGED_OR_INCOMPLETE"],
    "L-0052": [],
    "L-0055": ["DUE_ON_HOLIDAY"],
    "L-0056": ["LATE_OR_OVERDUE"],
    "L-0058": ["LATE_OR_OVERDUE"],
    "L-0059": [],
}

notes = {
    "L-0005": "False positive: returned 2 days late; within the project's 2-day tolerance.",
    "L-0052": "False positive: returned 2 days late; within the project's 2-day tolerance.",
    "L-0059": "False positive: returned 2 days late; within the project's 2-day tolerance.",
}

rule_notes = {
    "DUE_ON_HOLIDAY": "The loan was still open and its due date was a Hungarian public holiday.",
    "TOO_MANY_OPEN_LOANS": "The borrower's number of open loans exceeded the permitted limit.",
    "DAMAGED_OR_INCOMPLETE": "The original desk note reported damage or missing accessories.",
    "LATE_OR_OVERDUE": "The loan was overdue while still open or was returned more than 2 days late.",
    "EXTENSION_ON_OVERDUE": "An extension was requested while the loan was still overdue.",
}

with open("output/review_evidence.csv", newline="", encoding="utf-8-sig") as f:
    evidence = list(csv.DictReader(f))

case_ids = sorted({row["CaseID"] for row in evidence})

if set(case_ids) != set(confirmed_codes):
    raise ValueError("The reviewed CaseIDs do not match the evidence file.")

output_rows = []

for case_id in case_ids:
    codes = confirmed_codes[case_id]
    decision = "Confirmed" if codes else "FalsePositive"

    if codes:
        reviewer_notes = " ".join(rule_notes[code] for code in codes)
    else:
        reviewer_notes = notes[case_id]

    output_rows.append({
        "CaseID": case_id,
        "ReviewDecision": decision,
        "ConfirmedCodes": ";".join(codes),
        "ReviewerNotes": reviewer_notes,
    })

with open("output/reviews.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["CaseID", "ReviewDecision", "ConfirmedCodes", "ReviewerNotes"]
    )
    writer.writeheader()
    writer.writerows(output_rows)

print("Created output/reviews.csv")
print("Total cases:", len(output_rows))
print("Confirmed:", sum(r["ReviewDecision"] == "Confirmed" for r in output_rows))
print("FalsePositive:", sum(r["ReviewDecision"] == "FalsePositive" for r in output_rows))
print("NeedsMoreInfo:", sum(r["ReviewDecision"] == "NeedsMoreInfo" for r in output_rows))
