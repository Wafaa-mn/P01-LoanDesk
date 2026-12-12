
import argparse

from src.config import (
    ASSETS_FILE,
    BORROWERS_FILE,
    DATABASE_FILE,
    HOLIDAY_CACHE_FILE,
    LOANS_FILE,
    OUTPUT_DIR,
)
from src.ingestion import run_ingestion
from src.f1_runner import run_f1_reporting


def main():
    parser = argparse.ArgumentParser(
        description="Run the LoanDesk team pipeline."
    )

    parser.add_argument(
        "--log-run",
        action="store_true",
        help="Record this run in the local Excel run log.",
    )

    args = parser.parse_args()

    print("\n===================================")
    print("       LOANDESK TEAM PIPELINE")
    print("===================================\n")

    results = run_ingestion(
        loans_path=LOANS_FILE,
        assets_path=ASSETS_FILE,
        borrowers_path=BORROWERS_FILE,
        output_dir=OUTPUT_DIR,
        database_path=DATABASE_FILE,
        holiday_cache_path=HOLIDAY_CACHE_FILE,
        scope="team",
    )

    print("\n===== PIPELINE SUMMARY =====")

    for name, count in results.items():
        print(f"{name.replace('_', ' ').title()}: {count}")

    run_f1_reporting(
        log_run=args.log_run,
        output_dir=OUTPUT_DIR,
    )

    print("\n===================================")
    print("       PIPELINE COMPLETED")
    print("===================================\n")


if __name__ == "__main__":
    main()
