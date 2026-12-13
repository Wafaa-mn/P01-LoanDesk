import csv
import sqlite3

import pandas as pd
import pytest

from scripts.feedback_loop.import_reviews import import_reviews
from src.database import (
    connect_database,
    create_database,
    insert_accepted_loans,
    insert_holidays,
    insert_master_data,
)


@pytest.fixture
def database(tmp_path):
    database_path = tmp_path / "project.sqlite"
    create_database(database_path)

    connection = connect_database(database_path)

    yield connection

    connection.close()

@pytest.fixture
def review_database(tmp_path):
    database_path = tmp_path / "review_test.sqlite"
    create_database(database_path)

    connection = connect_database(database_path)

    connection.execute(
        """
        INSERT INTO assets
        VALUES ('A01', 'Canon Camera', 'Camera', 320000)
        """
    )
    connection.execute(
        """
        INSERT INTO borrowers
        VALUES ('B01', 'Anna K.', 'Informatics', 'Student', 2)
        """
    )
    connection.execute(
        """
        INSERT INTO loans
        VALUES (
            'L-0001', 'A01', 'B01', 'Course',
            '2026-10-01', '2026-10-30', NULL,
            'Camera not returned yet.'
        )
        """
    )
    connection.execute(
        """
        INSERT INTO cases
        VALUES (
            'L-0001', 'High', 85, 'LATE_OR_OVERDUE',
            'New', 'Canon Camera', 'Anna K.',
            '2026-10-30', NULL, 'good'
        )
        """
    )
    connection.commit()
    connection.close()

    return database_path

def test_insert_master_data(database):
    assets = pd.DataFrame([
        {
            "AssetID": "A01",
            "AssetName": "Canon Camera",
            "Category": "Camera",
            "ReplacementValueHUF": "320000",
        }
    ])

    borrowers = pd.DataFrame([
        {
            "BorrowerID": "B01",
            "BorrowerAlias": "Anna K.",
            "Faculty": "Informatics",
            "BorrowerType": "Student",
            "MaxOpenLoans": "2",
        }
    ])

    insert_master_data(database, assets, borrowers)
    database.commit()

    asset = database.execute(
        "SELECT * FROM assets WHERE AssetID = 'A01'"
    ).fetchone()

    borrower = database.execute(
        "SELECT * FROM borrowers WHERE BorrowerID = 'B01'"
    ).fetchone()

    assert asset[1] == "Canon Camera"
    assert asset[3] == 320000
    assert borrower[1] == "Anna K."
    assert borrower[4] == 2


def test_insert_accepted_loans(database):
    assets = pd.DataFrame([
        {
            "AssetID": "A01",
            "AssetName": "Canon Camera",
            "Category": "Camera",
            "ReplacementValueHUF": "320000",
        }
    ])

    borrowers = pd.DataFrame([
        {
            "BorrowerID": "B01",
            "BorrowerAlias": "Anna K.",
            "Faculty": "Informatics",
            "BorrowerType": "Student",
            "MaxOpenLoans": "2",
        }
    ])

    insert_master_data(database, assets, borrowers)

    loans = pd.DataFrame([
        {
            "LoanID": "L-0001",
            "AssetID": "A01",
            "BorrowerID": "B01",
            "Purpose": "Course",
            "LoanDate": "2026-10-01",
            "DueDate": "2026-10-30",
            "ReturnedDate": "",
            "DeskNote": "Camera not returned yet.",
        }
    ])

    insert_accepted_loans(database, loans)
    database.commit()

    loan = database.execute(
        "SELECT * FROM loans WHERE LoanID = 'L-0001'"
    ).fetchone()

    assert loan[0] == "L-0001"
    assert loan[6] is None
    assert loan[7] == "Camera not returned yet."


def test_insert_holidays(database):
    holidays = pd.DataFrame([
        {
            "HolidayDate": "2026-01-01",
            "LocalName": "Újév",
            "Name": "New Year's Day",
        }
    ])

    insert_holidays(database, holidays)
    database.commit()

    holiday = database.execute(
        """
        SELECT * FROM api_holidays
        WHERE HolidayDate = '2026-01-01'
        """
    ).fetchone()

    assert holiday == (
        "2026-01-01",
        "Újév",
        "New Year's Day",
    )


def test_foreign_keys_are_enforced(database):
    result = database.execute(
        "PRAGMA foreign_keys"
    ).fetchone()[0]

    assert result == 1


def test_loan_with_unknown_asset_is_rejected(database):
    loans = pd.DataFrame([
        {
            "LoanID": "L-0001",
            "AssetID": "UNKNOWN",
            "BorrowerID": "B01",
            "Purpose": "Course",
            "LoanDate": "2026-10-01",
            "DueDate": "2026-10-30",
            "ReturnedDate": "",
            "DeskNote": "Test loan.",
        }
    ])

    with pytest.raises(sqlite3.IntegrityError):
        insert_accepted_loans(database, loans)

def test_import_reviews_success(review_database, tmp_path):
    csv_path = tmp_path / "reviews.csv"

    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "CaseID",
                "ReviewDecision",
                "ConfirmedCodes",
                "ReviewerNotes",
            ],
        )
        writer.writeheader()
        writer.writerow({
            "CaseID": "L-0001",
            "ReviewDecision": "Confirmed",
            "ConfirmedCodes": "LATE_OR_OVERDUE",
            "ReviewerNotes": "The loan was overdue.",
        })

    result = import_reviews(csv_path, review_database)

    assert result == {"reviews": 1, "review_codes": 1}

    connection = sqlite3.connect(review_database)
    try:
        assert connection.execute(
            "SELECT ReviewDecision FROM reviews WHERE CaseID = 'L-0001'"
        ).fetchone()[0] == "Confirmed"

        assert connection.execute(
            "SELECT ReasonCode FROM review_codes WHERE CaseID = 'L-0001'"
        ).fetchone()[0] == "LATE_OR_OVERDUE"
    finally:
        connection.close()


def test_import_reviews_rejects_duplicate_import(
    review_database, tmp_path
):
    csv_path = tmp_path / "reviews.csv"

    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "CaseID",
                "ReviewDecision",
                "ConfirmedCodes",
                "ReviewerNotes",
            ],
        )
        writer.writeheader()
        writer.writerow({
            "CaseID": "L-0001",
            "ReviewDecision": "Confirmed",
            "ConfirmedCodes": "LATE_OR_OVERDUE",
            "ReviewerNotes": "The loan was overdue.",
        })

    import_reviews(csv_path, review_database)

    with pytest.raises(ValueError, match="already contains 1 reviews"):
        import_reviews(csv_path, review_database)

def test_import_reviews_rolls_back_on_invalid_case(
    review_database, tmp_path
):
    csv_path = tmp_path / "reviews.csv"

    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "CaseID",
                "ReviewDecision",
                "ConfirmedCodes",
                "ReviewerNotes",
            ],
        )
        writer.writeheader()

        writer.writerows([
            {
                "CaseID": "L-0001",
                "ReviewDecision": "Confirmed",
                "ConfirmedCodes": "LATE_OR_OVERDUE",
                "ReviewerNotes": "Valid case.",
            },
            {
                "CaseID": "L-9999",
                "ReviewDecision": "Confirmed",
                "ConfirmedCodes": "LATE_OR_OVERDUE",
                "ReviewerNotes": "Case does not exist.",
            },
        ])

    with pytest.raises(sqlite3.IntegrityError):
        import_reviews(csv_path, review_database)

    connection = sqlite3.connect(review_database)
    try:
        assert connection.execute(
            "SELECT COUNT(*) FROM reviews"
        ).fetchone()[0] == 0

        assert connection.execute(
            "SELECT COUNT(*) FROM review_codes"
        ).fetchone()[0] == 0
    finally:
        connection.close()
