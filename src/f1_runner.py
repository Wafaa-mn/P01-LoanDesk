
from pathlib import Path

from src.run_report import generate_run_report
from src.run_logger import process_run_report


def run_f1_reporting(log_run=False, output_dir="output"):
    """
    Generate the team F1 run report.

    Optionally record the report in the local Excel run log.
    """

    report = generate_run_report(output_dir=output_dir)

    print("\n===== F1 RUN REPORT =====")
    print(f"Run ID: {report['run_id']}")
    print(f"Project: {report['project_id']}")
    print(f"Scope: {report['scope']}")
    print(f"Total records: {report['record_count']}")
    print(f"Accepted: {report['accepted_count']}")
    print(f"Rejected: {report['rejected_count']}")
    print(f"Cases: {report['case_count']}")
    print(f"High severity cases: {report['high_case_count']}")

    print("\nRun report saved to:")
    print(Path(output_dir) / "run_report.json")

    if log_run:
        receipt = process_run_report(
            report,
            output_dir=output_dir,
        )

        print("\n===== F1 RUN LOG =====")
        print(f"Status: {receipt['status']}")
        print(f"Alert: {receipt['alert']}")
        print("Excel run log updated.")
        print("Receipt saved to:")
        print(Path(output_dir) / "flow_receipt.json")

    return report
