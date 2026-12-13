
import json
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd


def generate_run_report(output_dir="output"):
    output_path = Path(output_dir)

    accepted = pd.read_csv(output_path / "accepted_loans.csv")
    rejected = pd.read_csv(output_path / "rejected_rows.csv")
    cases = pd.read_csv(output_path / "cases.csv")

    accepted_count = len(accepted)
    rejected_count = len(rejected)
    case_count = len(cases)

    high_case_count = (
        cases["Severity"]
        .astype(str)
        .str.strip()
        .str.lower()
        .eq("high")
        .sum()
    )

    record_count = accepted_count + rejected_count

    generated_at = datetime.now(
        ZoneInfo("Europe/Budapest")
    ).isoformat(timespec="seconds")

    report = {
        "run_id": str(uuid.uuid4()),
        "project_id": "P01",
        "scope": "team",
        "generated_at": generated_at,
        "record_count": record_count,
        "accepted_count": accepted_count,
        "rejected_count": rejected_count,
        "case_count": case_count,
        "high_case_count": int(high_case_count),
    }

    report_file = output_path / "run_report.json"

    with open(report_file, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    return report
