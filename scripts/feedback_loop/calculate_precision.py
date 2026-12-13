import sqlite3

import pandas as pd

from src.config import DATABASE_FILE, OUTPUT_DIR, PROJECT_ROOT


def calculate_precision():
    sql_file = PROJECT_ROOT / "sql" / "queries.sql"

    sql_content = sql_file.read_text(encoding="utf-8")
    precision_query = sql_content.split("-- PRECISION", 1)[1].strip()

    conn = sqlite3.connect(DATABASE_FILE)

    try:
        results = pd.read_sql_query(precision_query, conn)
    finally:
        conn.close()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = OUTPUT_DIR / "rule_precision.csv"
    results.to_csv(output_file, index=False)

    print("PRECISION BY RULE")
    print(results.to_string(index=False))
    print(f"\nSaved to: {output_file}")


if __name__ == "__main__":
    calculate_precision()