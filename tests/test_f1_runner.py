
from unittest.mock import patch

from src.f1_runner import run_f1_reporting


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


@patch("src.f1_runner.process_run_report")
@patch("src.f1_runner.generate_run_report")
def test_report_generated_without_logging(
    mock_generate, mock_log, tmp_path
):
    mock_generate.return_value = sample_report()

    report = run_f1_reporting(
        log_run=False,
        output_dir=tmp_path,
    )

    mock_generate.assert_called_once_with(output_dir=tmp_path)
    mock_log.assert_not_called()
    assert report["run_id"] == "test-run-123"


@patch("src.f1_runner.process_run_report")
@patch("src.f1_runner.generate_run_report")
def test_report_generated_and_logged(
    mock_generate, mock_log, tmp_path
):
    mock_generate.return_value = sample_report()
    mock_log.return_value = {
        "run_id": "test-run-123",
        "status": "recorded",
        "alert": True,
    }

    report = run_f1_reporting(
        log_run=True,
        output_dir=tmp_path,
    )

    mock_generate.assert_called_once_with(output_dir=tmp_path)
    mock_log.assert_called_once_with(
        report,
        output_dir=tmp_path,
    )
