
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.table import Table, TableStyleInfo


TABLE_NAME = "tblProjectRuns"

COLUMNS = [
    "RunID",
    "ProjectID",
    "Scope",
    "ReceivedAt",
    "RecordCount",
    "AcceptedCount",
    "RejectedCount",
    "CaseCount",
    "HighCaseCount",
    "Alert",
]

REQUIRED_FIELDS = {
    "run_id",
    "project_id",
    "scope",
    "generated_at",
    "record_count",
    "accepted_count",
    "rejected_count",
    "case_count",
    "high_case_count",
}


class RunLoggerError(Exception):
    """Raised when a run report cannot be processed."""


def validate_report(report):
    """Validate the structure and values of a run report."""

    if not isinstance(report, dict):
        raise RunLoggerError("Report must be a dictionary.")

    if set(report.keys()) != REQUIRED_FIELDS:
        raise RunLoggerError(
            "Report must contain exactly the nine required fields."
        )

    if not isinstance(report["run_id"], str) or not report["run_id"].strip():
        raise RunLoggerError("run_id must be a non-empty string.")

    if report["project_id"] != "P01":
        raise RunLoggerError("project_id must be P01.")

    if report["scope"] != "team":
        raise RunLoggerError("scope must be 'team'.")

    if not isinstance(report["generated_at"], str):
        raise RunLoggerError("generated_at must be a string.")

    try:
        datetime.fromisoformat(report["generated_at"])
    except ValueError as error:
        raise RunLoggerError(
            "generated_at must be a valid ISO 8601 timestamp."
        ) from error

    count_fields = [
        "record_count",
        "accepted_count",
        "rejected_count",
        "case_count",
        "high_case_count",
    ]

    for field in count_fields:
        value = report[field]

        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise RunLoggerError(
                f"{field} must be a non-negative integer."
            )

    if report["record_count"] != (
        report["accepted_count"] + report["rejected_count"]
    ):
        raise RunLoggerError(
            "record_count must equal accepted_count + rejected_count."
        )

    if report["high_case_count"] > report["case_count"]:
        raise RunLoggerError(
            "high_case_count cannot exceed case_count."
        )


def open_run_workbook(workbook_path):
    """Open an existing workbook or create a new run log workbook."""

    try:
        if workbook_path.exists():
            workbook = load_workbook(workbook_path)

            if "ProjectRuns" in workbook.sheetnames:
                worksheet = workbook["ProjectRuns"]
            else:
                worksheet = workbook.create_sheet("ProjectRuns")

        else:
            workbook = Workbook()
            worksheet = workbook.active
            worksheet.title = "ProjectRuns"

        if worksheet["A1"].value is None:
            for column, header in enumerate(COLUMNS, start=1):
                worksheet.cell(row=1, column=column, value=header)

        existing_headers = [
            worksheet.cell(row=1, column=column).value
            for column in range(1, len(COLUMNS) + 1)
        ]

        if existing_headers != COLUMNS:
            raise RunLoggerError(
                f"The Excel workbook has unexpected column headers. "
                f"Found: {existing_headers}"
            )

        return workbook, worksheet

    except RunLoggerError:
        raise
    except Exception as error:
        raise RunLoggerError(
            f"Could not open the Excel run log: {error}"
        ) from error


def update_excel_table(worksheet):
    """Create or resize the Excel table to include all recorded runs."""

    table_reference = f"A1:J{worksheet.max_row}"

    if TABLE_NAME in worksheet.tables:
        worksheet.tables[TABLE_NAME].ref = table_reference

    else:
        table = Table(
            displayName=TABLE_NAME,
            ref=table_reference,
        )

        style = TableStyleInfo(
            name="TableStyleMedium2",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False,
        )

        table.tableStyleInfo = style
        worksheet.add_table(table)


def process_run_report(report, output_dir="output"):
    """
    Validate a report, record it in Excel, and save a receipt.

    Duplicate run IDs do not create additional Excel rows.
    """

    validate_report(report)

    output_path = Path(output_dir)

    try:
        output_path.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise RunLoggerError(
            f"Could not create the output directory: {error}"
        ) from error

    workbook_path = output_path / "project_runs.xlsx"
    receipt_path = output_path / "flow_receipt.json"

    workbook, worksheet = open_run_workbook(workbook_path)

    existing_run_ids = {
        worksheet.cell(row=row, column=1).value
        for row in range(2, worksheet.max_row + 1)
    }

    alert = report["high_case_count"] > 0

    if report["run_id"] in existing_run_ids:
        status = "duplicate"

    else:
        received_at = datetime.now(
            ZoneInfo("Europe/Budapest")
        ).strftime("%Y-%m-%d %H:%M:%S")

        worksheet.append([
            report["run_id"],
            report["project_id"],
            report["scope"],
            received_at,
            report["record_count"],
            report["accepted_count"],
            report["rejected_count"],
            report["case_count"],
            report["high_case_count"],
            "Yes" if alert else "No",
        ])

        status = "recorded"

    try:
        update_excel_table(worksheet)
        workbook.save(workbook_path)
    except Exception as error:
        raise RunLoggerError(
            f"Could not save the Excel run log: {error}"
        ) from error
    finally:
        workbook.close()

    receipt = {
        "run_id": report["run_id"],
        "status": status,
        "alert": alert,
    }

    try:
        with open(receipt_path, "w", encoding="utf-8") as file:
            json.dump(receipt, file, indent=4)
    except OSError as error:
        raise RunLoggerError(
            f"Could not save the run receipt: {error}"
        ) from error

    return receipt
