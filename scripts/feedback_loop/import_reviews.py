
import csv
import sqlite3

from src.config import DATABASE_FILE, OUTPUT_DIR


def import_reviews(
    csv_path=OUTPUT_DIR / "reviews.csv",
    database_file=DATABASE_FILE,
):
    with open(csv_path, newline="", encoding="utf-8-sig") as file:
        reviews = list(csv.DictReader(file))

    required_columns = {
        "CaseID",
        "ReviewDecision",
        "ConfirmedCodes",
        "ReviewerNotes",
    }

    if not reviews:
        raise ValueError("The reviews CSV contains no review records.")

    if not required_columns.issubset(reviews[0].keys()):
        raise ValueError("The reviews CSV is missing required columns.")

    conn = sqlite3.connect(database_file)

    try:
        conn.execute("PRAGMA foreign_keys = ON")

        existing = conn.execute(
            "SELECT COUNT(*) FROM reviews"
        ).fetchone()[0]

        if existing > 0:
            raise ValueError(
                f"Database already contains {existing} reviews. "
                "Import cancelled."
            )

        with conn:
            for review in reviews:
                conn.execute(
                    """
                    INSERT INTO reviews
                    (CaseID, ReviewDecision, ReviewerNotes)
                    VALUES (?, ?, ?)
                    """,
                    (
                        review["CaseID"],
                        review["ReviewDecision"],
                        review["ReviewerNotes"],
                    ),
                )

                codes = [
                    code.strip()
                    for code in review["ConfirmedCodes"].split(";")
                    if code.strip()
                ]

                for code in codes:
                    conn.execute(
                        """
                        INSERT INTO review_codes (CaseID, ReasonCode)
                        VALUES (?, ?)
                        """,
                        (review["CaseID"], code),
                    )

        review_count = conn.execute(
            "SELECT COUNT(*) FROM reviews"
        ).fetchone()[0]

        code_count = conn.execute(
            "SELECT COUNT(*) FROM review_codes"
        ).fetchone()[0]

        return {
            "reviews": review_count,
            "review_codes": code_count,
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    result = import_reviews()
    print("IMPORT SUCCESSFUL")
    print("Reviews:", result["reviews"])
    print("Review codes:", result["review_codes"])
