
import csv
from collections import Counter
from pathlib import Path


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def verify_tuning(project_root=Path(".")):
    output_dir = project_root / "output"

    original = read_csv(output_dir / "flags.csv")
    tuned = read_csv(output_dir / "tuned" / "tuned_flags.csv")
    comparison = read_csv(output_dir / "tuning_before_after.csv")
    reviews = read_csv(output_dir / "reviews.csv")

    original_non_r3 = Counter(
        (r["RecordID"], r["RuleID"], r["ReasonCode"])
        for r in original if r["RuleID"] != "R3"
    )
    tuned_non_r3 = Counter(
        (r["RecordID"], r["RuleID"], r["ReasonCode"])
        for r in tuned if r["RuleID"] != "R3"
    )

    original_r3 = {
        r["RecordID"] for r in original if r["RuleID"] == "R3"
    }
    tuned_r3 = {
        r["RecordID"] for r in tuned if r["RuleID"] == "R3"
    }

    confirmed_r3 = {
        r["CaseID"] for r in reviews
        if "LATE_OR_OVERDUE" in r["ConfirmedCodes"].split(";")
    }

    assert len(comparison) == len(read_csv(output_dir / "accepted_loans.csv"))
    assert original_non_r3 == tuned_non_r3, "Non-R3 flags changed."
    assert confirmed_r3.issubset(tuned_r3), (
        "At least one confirmed R3 flag was lost."
    )
    assert tuned_r3.issubset(original_r3), (
        "Tuning introduced an R3 flag absent from the original flags."
    )

    removed_r3 = original_r3 - tuned_r3
    precision = (
        100 * len(tuned_r3 & confirmed_r3) / len(tuned_r3)
        if tuned_r3 else 0
    )

    return {
        "comparison_rows": len(comparison),
        "original_r3": len(original_r3),
        "tuned_r3": len(tuned_r3),
        "removed_r3": len(removed_r3),
        "confirmed_r3": len(confirmed_r3),
        "tuned_precision": precision,
    }


if __name__ == "__main__":
    result = verify_tuning()
    print("VERIFICATION PASSED")
    for key, value in result.items():
        print(f"{key.replace('_', ' ').title()}: {value}")
