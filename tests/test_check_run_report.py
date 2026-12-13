
import json
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

from src.run_report import generate_run_report


def create_output_files(output_dir):
    """Create small sample CSV files for testing."""
    pd.DataFrame({
        "LoanID": ["L1", "L2"],
    }).to_csv(output_dir / "accepted_loans.csv", index=False)

    pd.DataFrame({
        "LoanID": ["L3"],
    }).to_csv(output_dir / "rejected_rows.csv", index=False)

    pd.DataFrame({
        "Severity": ["High", "Medium", " high ", "Low"],
    }).to_csv(output_dir / "cases.csv", index=False)


def test_generate_run_report(tmp_path):
    create_output_files(tmp_path)

    report = generate_run_report(output_dir=tmp_path)

    expected_keys = {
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

    assert set(report.keys()) == expected_keys

    assert report["project_id"] == "P01"
    assert report["scope"] == "team"

    assert report["record_count"] == 3
    assert report["accepted_count"] == 2
    assert report["rejected_count"] == 1
    assert report["case_count"] == 4
    assert report["high_case_count"] == 2

    UUID(report["run_id"])

    timestamp = datetime.fromisoformat(report["generated_at"])
    assert timestamp.tzinfo is not None
    assert timestamp.utcoffset() == datetime.now(
        ZoneInfo("Europe/Budapest")
    ).utcoffset()

    report_file = tmp_path / "run_report.json"
    assert report_file.exists()

    with open(report_file, encoding="utf-8") as file:
        saved_report = json.load(file)

    assert saved_report == report


def test_run_id_is_unique(tmp_path):
    create_output_files(tmp_path)

    first_report = generate_run_report(output_dir=tmp_path)
    second_report = generate_run_report(output_dir=tmp_path)

    assert first_report["run_id"] != second_report["run_id"]


def test_missing_input_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        generate_run_report(output_dir=tmp_path)
