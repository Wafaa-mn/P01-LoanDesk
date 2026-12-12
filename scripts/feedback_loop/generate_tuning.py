import csv
from pathlib import Path
from datetime import date

AS_OF_DATE = date(2026, 10, 30)
GRACE_DAYS = 2

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

loans = read_csv("output/accepted_loans.csv")
original_flags = read_csv("output/flags.csv")
reviews = read_csv("output/reviews.csv")

review_lookup = {r["CaseID"]: r for r in reviews}

original_r3_ids = {
    f["RecordID"]
    for f in original_flags
    if f["RuleID"] == "R3"
}

tuned_r3_ids = set()
comparison = []

for loan in loans:
    loan_id = loan["LoanID"]
    due = date.fromisoformat(loan["DueDate"])
    returned_text = loan["ReturnedDate"].strip()

    if not returned_text:
        is_overdue = due < AS_OF_DATE
        days_late = ""
        tuned_flag = is_overdue
        status = "Still open"
    else:
        returned = date.fromisoformat(returned_text)
        difference = (returned - due).days
        days_late = difference
        tuned_flag = difference > GRACE_DAYS
        status = "Returned"

    original_flag = loan_id in original_r3_ids

    if tuned_flag:
        tuned_r3_ids.add(loan_id)

    review = review_lookup.get(loan_id, {})
    confirmed_codes = set(
        filter(None, review.get("ConfirmedCodes", "").split(";"))
    )

    comparison.append({
        "LoanID": loan_id,
        "DueDate": loan["DueDate"],
        "ReturnedDate": returned_text,
        "LoanStatus": status,
        "DaysLate": days_late,
        "OriginalR3Flag": original_flag,
        "TunedR3Flag": tuned_flag,
        "ReviewDecision": review.get("ReviewDecision", ""),
        "R3Confirmed": "LATE_OR_OVERDUE" in confirmed_codes,
        "TuningAction": (
            "Removed by 2-day grace period"
            if original_flag and not tuned_flag
            else "Retained"
            if tuned_flag
            else "No original R3 flag"
        ),
    })

# Preserve all non-R3 flags and replace R3 with tuned decisions.
tuned_flags = [
    f for f in original_flags if f["RuleID"] != "R3"
]

for loan_id in sorted(tuned_r3_ids):
    tuned_flags.append({
        "RecordID": loan_id,
        "RuleID": "R3",
        "ReasonCode": "LATE_OR_OVERDUE",
        "Severity": "High",
        "RiskScore": "0.9",
    })

tuned_flags.sort(key=lambda f: (f["RecordID"], f["RuleID"]))

output_dir = Path("output/tuned")
output_dir.mkdir(parents=True, exist_ok=True)

with open(output_dir / "tuned_flags.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["RecordID", "RuleID", "ReasonCode", "Severity", "RiskScore"]
    )
    writer.writeheader()
    writer.writerows(tuned_flags)

with open("output/tuning_before_after.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(comparison[0].keys()))
    writer.writeheader()
    writer.writerows(comparison)

print("TUNING OUTPUT CREATED")
print("Accepted loans:", len(loans))
print("Original R3 flags:", len(original_r3_ids))
print("Tuned R3 flags:", len(tuned_r3_ids))
print("Removed R3 flags:", len(original_r3_ids - tuned_r3_ids))
print("Original total flags:", len(original_flags))
print("Tuned total flags:", len(tuned_flags))
print("Before/after rows:", len(comparison))
print("Files:")
print(" - output/tuned/tuned_flags.csv")
print(" - output/tuning_before_after.csv")
