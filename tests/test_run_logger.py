
import json

import pytest
from openpyxl import load_workbook

from src.run_logger import (
    RunLoggerError,
    process_run_report,
    TABLE_NAME,
)


@pytest.fixture
def sample_report():
    return {
        "run_id": "test-run-123",
        "project_id": "P01",
        "scope": "team",
        "generated_at": "2026-12-12T15:00:00+01:00",
        "record_count": 66,
        "accepted_count": 60,
        "rejected_count": 6,
        "case_count": 33,
        "high_case_count": 20,
    }


def test_record_new_run(tmp_path, sample_report):
    receipt = process_run_report(
        sample_report,
        output_dir=tmp_path,
    )

    assert receipt == {
        "run_id": "test-run-123",
        "status": "recorded",
        "alert": True,
    }

    workbook_path = tmp_path / "project_runs.xlsx"
    assert workbook_path.exists()

    workbook = load_workbook(workbook_path)
    worksheet = workbook["ProjectRuns"]

    assert worksheet.max_row == 2
    assert worksheet["A2"].value == "test-run-123"
    assert worksheet["J2"].value == "Yes"

    assert TABLE_NAME in worksheet.tables

    receipt_path = tmp_path / "flow_receipt.json"
    assert receipt_path.exists()

    with open(receipt_path, encoding="utf-8") as file:
        saved_receipt = json.load(file)

    assert saved_receipt == receipt


def test_duplicate_run_is_not_recorded_again(
    tmp_path, sample_report
):
    first_receipt = process_run_report(
        sample_report,
        output_dir=tmp_path,
    )

    second_receipt = process_run_report(
        sample_report,
        output_dir=tmp_path,
    )

    assert first_receipt["status"] == "recorded"
    assert second_receipt["status"] == "duplicate"

    workbook = load_workbook(
        tmp_path / "project_runs.xlsx"
    )
    worksheet = workbook["ProjectRuns"]

    assert worksheet.max_row == 2


def test_no_alert_when_there_are_no_high_cases(
    tmp_path, sample_report
):
    sample_report["high_case_count"] = 0

    receipt = process_run_report(
        sample_report,
        output_dir=tmp_path,
    )

    assert receipt["alert"] is False

    workbook = load_workbook(
        tmp_path / "project_runs.xlsx"
    )
    worksheet = workbook["ProjectRuns"]

    assert worksheet["J2"].value == "No"


def test_invalid_project_id(tmp_path, sample_report):
    sample_report["project_id"] = "P02"

    with pytest.raises(RunLoggerError, match="P01"):
        process_run_report(
            sample_report,
            output_dir=tmp_path,
        )


def test_invalid_record_count(tmp_path, sample_report):
    sample_report["record_count"] = 100

    with pytest.raises(RunLoggerError, match="record_count"):
        process_run_report(
            sample_report,
            output_dir=tmp_path,
        )


def test_invalid_count_type(tmp_path, sample_report):
    sample_report["high_case_count"] = True

    with pytest.raises(RunLoggerError, match="high_case_count"):
        process_run_report(
            sample_report,
            output_dir=tmp_path,
        )


def test_missing_required_field(tmp_path, sample_report):
    del sample_report["scope"]

    with pytest.raises(RunLoggerError, match="exactly"):
        process_run_report(
            sample_report,
            output_dir=tmp_path,
        )



def test_rejects_solo_scope(sample_report, tmp_path):
    sample_report["scope"] = "solo"

    with pytest.raises(RunLoggerError, match="scope must be 'team'"):
        process_run_report(sample_report, tmp_path)


def test_rejects_high_case_count_greater_than_case_count(
    sample_report, tmp_path
):
    sample_report["high_case_count"] = sample_report["case_count"] + 1

    with pytest.raises(RunLoggerError, match="cannot exceed"):
        process_run_report(sample_report, tmp_path)


def test_rejects_invalid_report_type(tmp_path):
    with pytest.raises(RunLoggerError, match="dictionary"):
        process_run_report(None, tmp_path)


def test_rejects_corrupted_excel_workbook(tmp_path):
    workbook_path = tmp_path / "project_runs.xlsx"
    workbook_path.write_text("not a valid Excel workbook", encoding="utf-8")

    report = {
        "run_id": "test-run",
        "project_id": "P01",
        "scope": "team",
        "generated_at": "2026-12-12T10:00:00+01:00",
        "record_count": 10,
        "accepted_count": 8,
        "rejected_count": 2,
        "case_count": 3,
        "high_case_count": 1,
    }

    with pytest.raises(RunLoggerError, match="Could not open"):
        process_run_report(report, tmp_path)
