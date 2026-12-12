import csv
import sqlite3

db_path = "output/loandesk.db"
csv_path = "output/reviews.csv"

with open(csv_path, newline="", encoding="utf-8-sig") as f:
    reviews = list(csv.DictReader(f))

conn = sqlite3.connect(db_path)

try:
    conn.execute("PRAGMA foreign_keys = ON")

    existing = conn.execute(
        "SELECT COUNT(*) FROM reviews"
    ).fetchone()[0]

    if existing > 0:
        raise ValueError(
            f"Database already contains {existing} reviews. Import cancelled."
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

    print("IMPORT SUCCESSFUL")

    print(
        "Reviews:",
        conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
    )
    print(
        "Review codes:",
        conn.execute("SELECT COUNT(*) FROM review_codes").fetchone()[0]
    )

except Exception:
    conn.rollback()
    raise

finally:
    conn.close()
