# P01 â€” LoanDesk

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
â”œâ”€â”€ data/                       # Input datasets
â”œâ”€â”€ General rules/              # Project rules and guidelines
â”œâ”€â”€ scripts/
â”‚   â””â”€â”€ feedback_loop/          # Human review and R3 tuning scripts
â”œâ”€â”€ src/                        # Python application modules
â”œâ”€â”€ tests/                      # Automated tests
â”œâ”€â”€ sql/                        # SQL reporting and feedback queries
â”œâ”€â”€ output/
â”‚   â”œâ”€â”€ cache/                  # Cached API and Gemini responses
â”‚   â”œâ”€â”€ sql/                    # Generated SQL reports
â”‚   â”œâ”€â”€ tuned/                  # Tuned flags and analysis chart
â”‚   â”œâ”€â”€ reviews.csv             # Human review decisions
â”‚   â”œâ”€â”€ review_evidence.csv     # Evidence for case reviews
â”‚   â”œâ”€â”€ tuning_before_after.csv # R3 tuning comparison
â”‚   â””â”€â”€ project.sqlite             # SQLite database
â”œâ”€â”€ main.py
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ README.md
â”œâ”€â”€ BRIEF.md
â”œâ”€â”€ AI_USAGE_LOG.md
â”œâ”€â”€ CONTRIBUTIONS.md
â””â”€â”€ .gitignore
```

## Input Data

The project uses the following input files:

- `loans_team.csv` â€” team loan records, including intentionally invalid records.
- `assets.csv` â€” equipment master data.
- `borrowers.csv` â€” borrower master data.
- `llm_dev_set.csv` â€” development dataset used to evaluate text extraction.

The current implementation uses team scope.

## Gemini Extraction

The project uses the Gemini API to extract structured information from loan desk notes.

The extraction returns three fields:

- `item_condition`: `good`, `worn`, `damaged`, or `not_inspected`.
- `missing_accessories`: a list of missing accessories.
- `extension_requested`: a Boolean value.

Structured JSON output is requested using a JSON schema and validated in Python using Pydantic. Invalid responses are retried once, while API errors are retried up to the configured maximum number of attempts. Successful responses are cached to avoid unnecessary API calls.

### API Key Configuration

The Gemini API key must be configured through the `GEMINI_API_KEY` environment variable. Never commit the key to the repository or include it in screenshots or documentation.

For Windows PowerShell, configure it as a user environment variable:

```powershell
[Environment]::SetEnvironmentVariable("GEMINI_API_KEY", "YOUR_API_KEY", "User")
```

For the current PowerShell session, load the saved variable:

```powershell
$env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable("GEMINI_API_KEY", "User")
```

### Development Evaluation

Gemini extraction is evaluated against the 10 labelled examples in `data/llm_dev_set.csv`.

The evaluation output is saved to `output/llm_dev_eval.csv`, with one row per development example and extracted field. It contains `DevID`, `Field`, `Gold`, `Predicted`, and `Correct`.

**Latest development evaluation results:**

| Field | Accuracy |
|---|---:|
| Item condition | 100% |
| Missing accessories | 100% |
| Extension requested | 100% |

All three fields achieved 100% accuracy on the 10-example development set (30 field-level comparisons). These results describe the development dataset and do not guarantee equivalent accuracy on unseen records.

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

## F1 â€” Run Reporting and Logging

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

- `accepted_loans.csv` â€” validated loan records.
- `rejected_rows.csv` â€” rejected loan records and validation reasons.
- `flags.csv` â€” generated review flags.
- `cases.csv` â€” generated review cases.
- `project.sqlite` â€” SQLite database containing processed data.
- `run_report.json` â€” report generated for a pipeline execution.
- `project_runs.xlsx` â€” local Excel run history.
- `flow_receipt.json` â€” local receipt for the F1 logging operation.
- `sql/` â€” generated SQL report outputs.

## Team Contributions

See [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md).

## AI Usage

See [`AI_USAGE_LOG.md`](AI_USAGE_LOG.md) for documentation of AI-assisted work and verification.
## Feedback Loop and Data Analysis

### Human Review Process

All 33 generated review cases were manually reviewed using the original desk notes and supporting loan, borrower, holiday, and extraction data.

Each case received one review decision:

- `Confirmed`: At least one generated reason code was verified.
- `FalsePositive`: None of the generated reason codes was verified.
- `NeedsMoreInfo`: Used only when a case could not genuinely be determined.

Confirmed reason codes were stored separately from case-level review decisions.

The review results are stored in:

- `output/reviews.csv` â€” one review record per case.
- SQLite `reviews` â€” review decisions and reviewer notes.
- SQLite `review_codes` â€” individually confirmed reason codes.

Review summary:

| Review result | Cases |
|---|---:|
| Confirmed | 30 |
| FalsePositive | 3 |
| NeedsMoreInfo | 0 |
| Total reviewed | 33 |

### Precision by Rule

Precision was calculated by comparing the original generated flags with the human-confirmed reason codes stored in SQLite.

Precision formula:

`Precision = Confirmed Flags / Total Flags * 100`

Results:

| Rule | Total Flags | Confirmed | False Positives | Precision |
|---|---:|---:|---:|---:|
| R1 | 6 | 6 | 0 | 100.00% |
| R2 | 9 | 9 | 0 | 100.00% |
| R3 | 11 | 8 | 3 | 72.73% |
| R4 | 10 | 10 | 0 | 100.00% |
| R5 | 2 | 2 | 0 | 100.00% |

R3 had the lowest measured precision. Its three false positives were loans returned exactly two days after their due dates.

### R3 Threshold Tuning

The original R3 rule flags:

- Loans that are still open and overdue as of 2026-10-30.
- Loans returned after their due date, regardless of how many days late they were.

The human review identified that returned loans up to two days late should be tolerated.

Therefore, the tuned R3 rule uses a two-day grace period:

- Still-open overdue loans remain flagged.
- Returned loans one or two days late are not flagged.
- Returned loans more than two days late remain flagged.
- Loans returned on time or early are not flagged.

The original implementation in `src/rules.py` remains unchanged. The tuned results are generated separately.

### Before-and-After Results

The tuned implementation was applied to all 60 accepted team loan records.

| Metric | Original | Tuned |
|---|---:|---:|
| Total flags | 38 | 35 |
| R3 flags | 11 | 8 |
| Confirmed R3 flags retained | 8 | 8 |
| R3 false positives | 3 | 0 |
| R3 precision on reviewed flags | 72.73% | 100.00% |

The removed false-positive records were:

- `L-0005`
- `L-0052`
- `L-0059`

All three were returned exactly two days late.

All eight confirmed R3 flags were retained, including all still-open overdue loans. No non-R3 flags were changed.

The tuned precision is measured against the same 11 manually reviewed original R3 flags. The 100% result should therefore be interpreted in the context of this reviewed dataset, rather than as a guarantee of future performance.

### Running Feedback Loop Scripts

Run all commands from the repository root directory.

Validate reviews and calculate rule precision:

```powershell
python scripts/feedback_loop/validate_reviews.py
python -m scripts.feedback_loop.calculate_precision
```

Generate tuned R3 flags using the default two-day grace period:

```powershell
python -m scripts.feedback_loop.generate_tuning
```

The grace period can be changed through the `--grace-days` argument. For example, to test a one-day grace period:

```powershell
python -m scripts.feedback_loop.generate_tuning --grace-days 1
```

The default remains two days. The tuning script preserves all non-R3 flags and writes the tuned results separately from the original pipeline outputs.

Verify the tuning results:

```powershell
python scripts/feedback_loop/verify_tuning.py
```

Regenerate the R3 precision comparison chart:

```powershell
python scripts/feedback_loop/create_r3_chart.py
```

Run the automated tuning tests:

```powershell
python -m pytest tests/test_tuning.py -q
```


### Generated Feedback Loop Outputs

| File | Description |
|---|---|
| `output/review_evidence.csv` | Evidence used for manual case review |
| `output/reviews.csv` | Human review decisions and confirmed codes |
| `output/tuning_before_after.csv` | Comparison for all 60 accepted loans |
| `output/tuned/tuned_flags.csv` | Complete tuned flag output |
| `output/tuned/r3_precision_comparison.png` | Original versus tuned R3 precision chart |

### Validation

The feedback loop was validated through the following checks:

1. All 33 cases were reviewed exactly once.
2. All confirmed reason codes matched the original generated flags.
3. All 33 review records were successfully imported into SQLite.
4. SQLite contains 35 confirmed reason-code records.
5. Precision was calculated separately for R1â€“R5.
6. All eight confirmed R3 flags were retained after tuning.
7. Exactly three false-positive R3 flags were removed.
8. All non-R3 flags remained unchanged.
9. The before-and-after comparison contains all 60 accepted loans.

### Limitations

The analysis uses a limited dataset of 60 accepted loans and 11 originally flagged R3 records. R5 also has only two reviewed flags. Precision values from these small samples should not be assumed to represent future performance.

The tuned R3 output is kept separate from the original pipeline output to preserve the original rule implementation and allow comparison.





## Team extensions — X4 and X6

### X4 — Data-quality report

Run `python scripts/data_quality.py` from the repository root. Open the generated report at `output/data_quality.html` in a browser. It profiles every column of each input CSV, counts empty and distinct nonempty values, shows numeric/date ranges or frequent values, charts numeric and date distributions, summarizes the saved quarantine by reason code and provides three data-driven observations. Dates are grouped by month; numeric charts show exact value frequencies. The quarantine is read from the existing output, not regenerated by this command.

Verification: `python -m pytest -q tests/test_data_quality.py` — three tests passed locally; the full suite of 100 tests also passed. [Test evidence](evidence/x4-tests.txt).

### X6 — Continuous integration

The [workflow](.github/workflows/ci.yml) installs requirements on Python 3.10 and runs Ruff (syntax and undefined-name checks) and pytest on every push and pull request. No API secret is configured. GitHub Actions runs automatically when the workflow is pushed to the repository.

CI status badge:

![LoanDesk CI](https://github.com/Wafaa-mn/P01-LoanDesk/actions/workflows/ci.yml/badge.svg)

[Verification status and failing/fixed run procedure](evidence/X6.md). Hosted CI verification completed successfully, including an intentional failing run and a successful fix.

