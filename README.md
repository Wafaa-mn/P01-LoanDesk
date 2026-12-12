# P01 — LoanDesk

## Project Overview

LoanDesk is a data-driven application for reviewing campus equipment loans. It processes loan records, validates them against master data, retrieves public holiday information, extracts information from desk notes, and applies review rules to identify cases that may require attention.

The project is developed as part of the Data-driven Application Development course at the University of Debrecen.

## Project Objectives

- Validate incoming loan records and quarantine invalid records.
- Enrich loan data with Hungarian public holiday information.
- Extract relevant information from free-text desk notes.
- Apply rule-based checks to identify potentially problematic loans.
- Store processed data and review cases in SQLite.
- Generate SQL reports and run reports.
- Provide a review interface for users.

## Repository Structure

```text
P01-LoanDesk/
├── data/                  # Input CSV files and master data
├── src/                   # Python application modules
├── tests/                 # Automated tests
├── sql/                   # SQL reporting queries
├── output/                # Generated results and reports
├── powerplatform/         # Power Platform components
├── main.py                # Main pipeline entry point
├── requirements.txt       # Python dependencies
├── README.md
├── AI_USAGE_LOG.md
├── CONTRIBUTIONS.md
└── .gitignore
```

## Input Data

The project uses the following input files:

- `loans_team.csv` — team loan records, including intentionally invalid records.
- `assets.csv` — equipment master data.
- `borrowers.csv` — borrower master data.
- `llm_dev_set.csv` — development dataset used to evaluate text extraction.

The current implementation uses team scope.

## Processing Pipeline

The processing pipeline consists of:

1. Load input CSV files.
2. Validate loan records and separate rejected records.
3. Retrieve Hungarian public holiday data.
4. Extract structured information from desk notes.
5. Apply review rules and generate flags.
6. Create review cases.
7. Store processed data in SQLite.
8. Generate SQL reports and output files.

## Data Validation

Loan records are checked in the required order:

1. `MISSING_ID`
2. `DUPLICATE_ID`
3. `UNKNOWN_REFERENCE`
4. `INVALID_DATE`
5. `INVALID_VALUE`

Each rejected record receives one reason code: the first failed validation check. Structural problems, such as missing required CSV columns, stop processing with an error.

## F1 — Run Reporting and Logging

The F1 functionality is implemented locally in Python because the required Power Automate Premium HTTP-trigger functionality is not available in the project environment.

The Python implementation:

- Generates a JSON run report containing the run ID, project ID, scope, timestamp, and processing counts.
- Validates the report before recording it.
- Stores run information in a local Excel workbook (`output/project_runs.xlsx`).
- Prevents duplicate runs using the unique run ID.
- Calculates a high-severity alert when at least one high-severity case exists.
- Generates a JSON receipt (`output/flow_receipt.json`) containing the run ID, processing status, and alert indicator.

**Implementation limitation:** This is a Python-based substitute for the intended Power Automate flow. It does not update a cloud-hosted OneDrive workbook, send email alerts, or provide an HTTP response. These differences are documented as a deviation from the original flow requirement.

## Testing

The project uses pytest for automated testing.

Tests cover data validation, extraction, processing rules, reporting, run logging, duplicate detection, error handling, and other application functionality.

Run the test suite with:

```powershell
py -m pytest -q
```

## Installation and Execution

Install the required dependencies:

```powershell
py -m pip install -r requirements.txt
```

Run the complete team pipeline:

```powershell
py main.py
```

Run the pipeline and record the F1 run report:

```powershell
py main.py --log-run
```

## Reports and Outputs

Generated files are stored in the `output/` directory.

Important outputs include:

- `accepted_loans.csv` — validated loan records.
- `rejected.csv` — rejected loan records and validation reasons.
- `flags.csv` — generated review flags.
- `cases.csv` — generated review cases.
- `loandesk.db` — SQLite database containing processed data.
- `run_report.json` — report generated for a pipeline execution.
- `project_runs.xlsx` — local Excel run history.
- `flow_receipt.json` — local receipt for the F1 logging operation.
- `sql/` — generated SQL report outputs.

## Team Contributions

See [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md).

## AI Usage

See [`AI_USAGE_LOG.md`](AI_USAGE_LOG.md) for documentation of AI-assisted work and verification.


