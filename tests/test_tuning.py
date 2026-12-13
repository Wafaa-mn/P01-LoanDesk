
import csv
from datetime import date

import pytest

from scripts.feedback_loop.generate_tuning import generate_tuning
from scripts.feedback_loop.verify_tuning import verify_tuning


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def tuning_project(tmp_path):
    output = tmp_path / "output"
    output.mkdir()

    loans = [
        {
            "LoanID": "L-0001",
            "DueDate": "2026-10-01",
            "ReturnedDate": "2026-10-03",
        },
        {
            "LoanID": "L-0002",
            "DueDate": "2026-10-01",
            "ReturnedDate": "2026-10-04",
        },
    ]

    flags = [
        {
            "RecordID": "L-0001",
            "RuleID": "R3",
            "ReasonCode": "LATE_OR_OVERDUE",
            "Severity": "High",
            "RiskScore": "0.9",
        },
        {
            "RecordID": "L-0002",
            "RuleID": "R3",
            "ReasonCode": "LATE_OR_OVERDUE",
            "Severity": "High",
            "RiskScore": "0.9",
        },
        {
            "RecordID": "L-0001",
            "RuleID": "R1",
            "ReasonCode": "TEST_RULE",
            "Severity": "Medium",
            "RiskScore": "0.5",
        },
    ]

    reviews = [
        {
            "CaseID": "L-0002",
            "ReviewDecision": "Confirmed",
            "ConfirmedCodes": "LATE_OR_OVERDUE",
            "ReviewerNotes": "Confirmed late return",
        },
    ]

    write_csv(
        output / "accepted_loans.csv",
        loans,
        ["LoanID", "DueDate", "ReturnedDate"],
    )
    write_csv(
        output / "flags.csv",
        flags,
        ["RecordID", "RuleID", "ReasonCode", "Severity", "RiskScore"],
    )
    write_csv(
        output / "reviews.csv",
        reviews,
        ["CaseID", "ReviewDecision", "ConfirmedCodes", "ReviewerNotes"],
    )

    return tmp_path


def test_default_grace_period_is_two_days(tuning_project):
    result = generate_tuning(
        project_root=tuning_project,
        as_of_date=date(2026, 10, 30),
    )

    assert result["grace_days"] == 2
    assert result["tuned_r3_flags"] == 1
    assert result["removed_r3_flags"] == 1


def test_alternative_grace_period(tuning_project):
    result = generate_tuning(
        grace_days=1,
        project_root=tuning_project,
        as_of_date=date(2026, 10, 30),
    )

    assert result["grace_days"] == 1
    assert result["tuned_r3_flags"] == 2
    assert result["removed_r3_flags"] == 0


def test_negative_grace_period_is_rejected(tuning_project):
    with pytest.raises(ValueError, match="cannot be negative"):
        generate_tuning(
            grace_days=-1,
            project_root=tuning_project,
        )


def test_confirmed_and_non_r3_flags_are_preserved(tuning_project):
    generate_tuning(
        grace_days=2,
        project_root=tuning_project,
        as_of_date=date(2026, 10, 30),
    )

    result = verify_tuning(tuning_project)

    assert result["tuned_r3"] == 1
    assert result["confirmed_r3"] == 1
    assert result["tuned_precision"] == 100.0



def test_verification_rejects_lost_confirmed_flag(tuning_project):
    generate_tuning(
        grace_days=2,
        project_root=tuning_project,
        as_of_date=date(2026, 10, 30),
    )

    tuned_file = (
        tuning_project / "output" / "tuned" / "tuned_flags.csv"
    )

    tuned_rows = list(csv.DictReader(
        open(tuned_file, newline="", encoding="utf-8-sig")
    ))

                                        
    tuned_rows = [
        row for row in tuned_rows
        if not (
            row["RecordID"] == "L-0002"
            and row["RuleID"] == "R3"
        )
    ]

    write_csv(
        tuned_file,
        tuned_rows,
        ["RecordID", "RuleID", "ReasonCode", "Severity", "RiskScore"],
    )

    with pytest.raises(AssertionError, match="confirmed R3 flag was lost"):
        verify_tuning(tuning_project)
