
import argparse
import csv
from datetime import date
from pathlib import Path

AS_OF_DATE = date(2026, 10, 30)
GRACE_DAYS = 2


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def generate_tuning(
    grace_days=GRACE_DAYS,
    as_of_date=AS_OF_DATE,
    project_root=Path("."),
):
    if grace_days < 0:
        raise ValueError("Grace days cannot be negative.")

    output_dir = project_root / "output"
    loans = read_csv(output_dir / "accepted_loans.csv")
    original_flags = read_csv(output_dir / "flags.csv")
    reviews = read_csv(output_dir / "reviews.csv")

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
            tuned_flag = due < as_of_date
            days_late = ""
            status = "Still open"
        else:
            returned = date.fromisoformat(returned_text)
            difference = (returned - due).days
            days_late = difference
            tuned_flag = difference > grace_days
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
                f"Removed by {grace_days}-day grace period"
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

    tuned_output_dir = output_dir / "tuned"
    tuned_output_dir.mkdir(parents=True, exist_ok=True)

    with open(
        tuned_output_dir / "tuned_flags.csv",
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "RecordID",
                "RuleID",
                "ReasonCode",
                "Severity",
                "RiskScore",
            ],
        )
        writer.writeheader()
        writer.writerows(tuned_flags)

    with open(
        output_dir / "tuning_before_after.csv",
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(comparison[0].keys()),
        )
        writer.writeheader()
        writer.writerows(comparison)

    return {
        "accepted_loans": len(loans),
        "original_r3_flags": len(original_r3_ids),
        "tuned_r3_flags": len(tuned_r3_ids),
        "removed_r3_flags": len(original_r3_ids - tuned_r3_ids),
        "original_total_flags": len(original_flags),
        "tuned_total_flags": len(tuned_flags),
        "comparison_rows": len(comparison),
        "grace_days": grace_days,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate tuned R3 flags using a configurable grace period."
    )
    parser.add_argument(
        "--grace-days",
        type=int,
        default=GRACE_DAYS,
        help="Number of grace days for returned loans (default: 2).",
    )
    args = parser.parse_args()

    result = generate_tuning(grace_days=args.grace_days)

    print("TUNING OUTPUT CREATED")
    for key, value in result.items():
        print(f"{key.replace('_', ' ').title()}: {value}")

    print("Files:")
    print(" - output/tuned/tuned_flags.csv")
    print(" - output/tuning_before_after.csv")
