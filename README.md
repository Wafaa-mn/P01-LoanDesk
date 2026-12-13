# P01 — LoanDesk

## Project Overview

LoanDesk is a data-driven application for reviewing campus equipment loans. It processes loan records, validates them against master data, retrieves public holiday information, extracts information from desk notes, and applies review rules to identify cases that may require attention.

The project was developed as part of the Data-driven Application Development course at the University of Debrecen.

## Project Objectives

- Validate incoming loan records and quarantine invalid records.
- Enrich loan data with Hungarian public holiday information.
- Extract relevant information from free-text desk notes.
- Apply rule-based checks to identify potentially problematic loans.
- Store processed data and review cases in SQLite.
- Generate SQL reports and run reports.
- Provide a review interface for users through Power Apps.
- Support human review, rule precision analysis, and rule tuning.

## Repository Structure

```text
P01-LoanDesk/
├── data/                       # Input datasets
├── General rules/              # Project rules and guidelines
├── scripts/
│   ├── feedback_loop/          # Review and R3 tuning scripts
│   └── data_quality.py         # X4 data-quality report
├── src/                        # Python application modules
├── tests/                      # Automated tests
├── sql/                        # SQL reporting and feedback queries
├── output/
│   ├── cache/                  # Cached API and Gemini responses
│   ├── sql/                    # Generated SQL reports
│   ├── tuned/                  # Tuned flags and analysis chart
│   ├── reviews.csv             # Human review decisions
│   ├── review_evidence.csv     # Evidence for case reviews
│   ├── tuning_before_after.csv # R3 tuning comparison
│   └── project.sqlite          # SQLite database
├── Power_Platform/             # Power Automate flow exports
├── evidence/                   # Extension verification evidence
├── .github/
│   └── workflows/              # GitHub Actions CI configuration
├── main.py
├── requirements.txt
├── README.md
├── BRIEF.md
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

## Processing Architecture

The application follows this general processing sequence:

1. Load input CSV files.
2. Validate loan records and separate rejected records.
3. Retrieve Hungarian public holiday information through the Nager.Date API.
4. Extract structured information from desk notes using Gemini.
5. Apply review rules and generate flags.
6. Create review cases.
7. Store processed data in SQLite.
8. Generate SQL reports and output files.
9. Make cases available for review through the Power Apps application.
10. Import human review results and analyse rule precision.

## Gemini Extraction

The project uses the Gemini API to extract structured information from loan desk notes.

The extraction returns three fields:

- `item_condition`: `good`, `worn`, `damaged`, or `not_inspected`.
- `missing_accessories`: a list of missing accessories.
- `extension_requested`: a Boolean value.

Structured JSON output is requested using a JSON schema and validated in Python using Pydantic.

Invalid responses are retried once, while API errors are retried up to the configured maximum number of attempts. Successful responses are cached to avoid unnecessary API calls.

If extraction fails, the record receives a failed extraction status and the dependent rules are not evaluated.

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

## Data Validation

Loan records are checked in the required order:

1. `MISSING_ID`
2. `DUPLICATE_ID`
3. `UNKNOWN_REFERENCE`
4. `INVALID_DATE`
5. `INVALID_VALUE`

Each rejected record receives one reason code: the first failed validation check.

Structural problems, such as missing required CSV columns, stop processing with an error.

Accepted and rejected records are exported separately. Rejected records are saved in `output/rejected_rows.csv`.

## Power Apps Application

The LoanDesk application provides an interface for browsing, reviewing, and monitoring loan cases.

The application includes three main screens:

### Browse Screen

- Displays the available review cases.
- Provides CaseID search.
- Provides status and severity filters.
- Displays relevant case information, including borrower, asset, due date, condition, reason codes, and risk score.

### Review Screen

- Displays the selected case information.
- Allows the reviewer to select a review decision.
- Allows confirmation of reason codes associated with the case.
- Requires reviewer notes when saving a review.
- Supports starting and completing the review process.

### Dashboard

The dashboard provides an overview of the review workload through KPIs and charts, including case totals, severity, status, reason codes, and review decisions.

## Power Automate Flows

The project includes three workflow components.

### F1 — Run Reporting and Logging

The F1 functionality is implemented locally in Python because the required Power Automate Premium HTTP-trigger functionality was not available in the project environment. This adaptation was approved by the professor.

The Python implementation:

- Generates a JSON run report containing the run ID, project ID, scope, timestamp, and processing counts.
- Validates the report before recording it.
- Stores run information in a local Excel workbook (`output/project_runs.xlsx`).
- Prevents duplicate runs using the unique run ID.
- Calculates a high-severity alert when at least one high-severity case exists.
- Generates a JSON receipt (`output/flow_receipt.json`) containing the run ID, processing status, and alert indicator.

**Implementation limitation:** This is a Python-based substitute for the intended Power Automate flow. It does not update a cloud-hosted OneDrive workbook, send email alerts, or provide an HTTP response.

### F2 — Review Approval Workflow

The F2 flow is triggered from the Power Apps review process.

It retrieves the relevant SharePoint case and applies the approval logic:

- Medium-severity cases do not require the additional approval.
- High-severity cases enter a pending approval state.
- The approver can approve or reject the request.
- The approval result and associated information are reflected in the SharePoint case.

### F3 — Calendar Reminder Workflow

The independent F3 flow uses SharePoint review information to create an Outlook calendar reminder.

It checks the review conditions and prevents duplicate reminders by recording whether a reminder has already been created and storing the associated event information.

The team verified the three workflow components.

## SQLite Database

Processed data is stored in `output/project.sqlite`.

The database contains the following main tables:

- `assets`
- `borrowers`
- `loans`
- `api_holidays`
- `extractions`
- `flags`
- `cases`
- `reviews`
- `review_codes`

The review tables support the human feedback loop:

- `reviews` stores case-level decisions and reviewer notes.
- `review_codes` stores individually confirmed reason codes.

Primary-key and foreign-key relationships maintain consistency between the loan records, cases, and reviews.

## SQL Reports

The SQL queries are stored in `sql/queries.sql`.

The project includes five reporting queries, Q1–Q5, with generated results saved in `output/sql/`.

An additional precision query calculates rule-level precision using the imported human review data.

## Feedback Loop and Data Analysis

### Human Review Process

All 33 generated review cases were manually reviewed using the original desk notes and supporting loan, borrower, holiday, and extraction data.

Each case received one review decision:

- `Confirmed`: At least one generated reason code was verified.
- `FalsePositive`: None of the generated reason codes was verified.
- `NeedsMoreInfo`: Used only when a case could not genuinely be determined.

Confirmed reason codes were stored separately from case-level review decisions.

The review results are stored in:

- `output/reviews.csv` — one review record per case.
- SQLite `reviews` — review decisions and reviewer notes.
- SQLite `review_codes` — individually confirmed reason codes.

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
| R1 | 6 | 6 | 0 | 100% |
| R2 | 9 | 9 | 0 | 100% |
| R3 | 11 | 8 | 3 | 72.73% |
| R4 | 10 | 10 | 0 | 100% |
| R5 | 2 | 2 | 0 | 100% |

### R3 Rule Tuning

The feedback loop was used to analyse and improve the R3 rule by introducing a configurable grace period.

The default grace period is two days.

| Metric | Original | Tuned |
|---|---:|---:|
| R3 flags | 11 | 8 |
| Total flags | 38 | 35 |
| Confirmed R3 flags retained | - | 8 |

The tuning removed three R3 false positives while preserving all eight confirmed R3 flags.

The grace period can be changed when running the tuning script:

```powershell
py -m scripts.feedback_loop.generate_tuning --grace-days 2
```

The script generates:
- `output/tuned/tuned_flags.csv`
- `output/tuning_before_after.csv`

The comparison chart is saved as `output/tuned/r3_precision_comparison.png`.

Tuning verification can be run with:

```powershell
py scripts/feedback_loop/verify_tuning.py
```

### Architecture Diagram

The following diagram summarises the main processing and feedback stages.

```mermaid
flowchart TD
    A[Input CSV files] --> B[Python ingestion]
    B --> C[Data validation]
    C --> D[Accepted records]
    C --> E[Rejected records]
    D --> F[Nager.Date API]
    F --> G[Gemini extraction]
    G --> H[Rule evaluation R1-R5]
    H --> I[Flags and review cases]
    I --> J[SQLite database]
    I --> K[Power Apps]
    K --> L[Human review]
    L --> M[Review CSV import]
    M --> N[Precision analysis]
    N --> O[R3 tuning]
```

### Database Relationship Diagram

The SQLite database contains the following relationships:

```mermaid
erDiagram
    ASSETS ||--o{ LOANS : contains
    BORROWERS ||--o{ LOANS : borrows
    LOANS ||--o| EXTRACTIONS : has
    LOANS ||--o{ FLAGS : generates
    LOANS ||--o| CASES : creates
    CASES ||--o| REVIEWS : receives
    REVIEWS ||--o{ REVIEW_CODES : confirms

    ASSETS {
        TEXT AssetID PK
        TEXT AssetName
        TEXT Category
        INTEGER ReplacementValueHUF
    }

    BORROWERS {
        TEXT BorrowerID PK
        TEXT BorrowerAlias
        TEXT Faculty
        TEXT BorrowerType
    }

    LOANS {
        TEXT LoanID PK
        TEXT AssetID FK
        TEXT BorrowerID FK
        TEXT DueDate
        TEXT ReturnedDate
    }

    EXTRACTIONS {
        TEXT RecordID PK,FK
        TEXT item_condition
        TEXT missing_accessories
        TEXT extension_requested
        TEXT ExtractionStatus
    }

    FLAGS {
        TEXT RecordID PK,FK
        TEXT RuleID PK
        TEXT ReasonCode
        TEXT Severity
        REAL RiskScore
    }

    CASES {
        TEXT CaseID PK,FK
        TEXT Severity
        REAL RiskScore
        TEXT ReasonCodes
        TEXT Status
    }

    REVIEWS {
        TEXT CaseID PK,FK
        TEXT ReviewDecision
        TEXT ReviewerNotes
    }

    REVIEW_CODES {
        TEXT CaseID PK,FK
        TEXT ReasonCode PK
    }

    API_HOLIDAYS {
        TEXT HolidayDate PK
        TEXT LocalName
        TEXT Name
    }
```

`api_holidays` is an independent lookup table and is not directly linked to the loan tables through a foreign key.

## Installation and Execution

### Requirements

- Python 3.10 or later.
- Git.
- A Gemini API key for text extraction.
- Internet access for the public holiday API and Gemini API.

### Install dependencies

From the repository root:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

### Configure the Gemini API key

Set the `GEMINI_API_KEY` environment variable as described in the API Key Configuration section above.

### Run the pipeline

```powershell
py main.py --log-run
```

This runs the local Python pipeline and F1 reporting functionality.

**Important:** The pipeline rebuilds `output/project.sqlite`. Existing imported review data in the database may be cleared. Preserve or re-import review data before running a fresh pipeline.

### Run SQL precision analysis

```powershell
py -m scripts.feedback_loop.calculate_precision
```

### Generate the data-quality report

```powershell
py scripts/data_quality.py
```

Open `output/data_quality.html` in a browser.

## Main Output Files

| File | Description |
|---|---|
| `output/accepted_loans.csv` | Accepted loan records |
| `output/rejected_rows.csv` | Rejected records and reason codes |
| `output/extractions.csv` | Gemini extraction results |
| `output/llm_dev_eval.csv` | Development-set evaluation |
| `output/flags.csv` | Generated rule flags |
| `output/cases.csv` | Generated review cases |
| `output/reviews.csv` | Human review decisions |
| `output/rule_precision.csv` | Rule-level precision results |
| `output/project.sqlite` | Main SQLite database |
| `output/tuning_before_after.csv` | R3 tuning comparison |
| `output/data_quality.html` | X4 data-quality report |

Additional files are stored in `output/cache/`, `output/sql/`, and `output/tuned/`.

## Testing

Run the complete test suite:

```powershell
py -m pytest -q
```

Latest local verification:

**109 tests passed.**

Run Ruff checks:

```powershell
py -m ruff check --select E9,F63,F7,F82 src scripts tests main.py
```

All checks passed in the latest local verification.

## Team Extensions — X4 and X6

### X4 — Data Quality Report

The X4 extension generates an HTML data-quality report using the input datasets and saved rejection records.

It includes:
- Column-level profiling.
- Empty and distinct value counts.
- Numeric and date distributions.
- Frequent values.
- Rejection summaries by reason code.
- Three data-driven observations.

Run:

```powershell
py scripts/data_quality.py
```

Output: `output/data_quality.html`.

Verification: three X4-specific tests passed. See `evidence/x4-tests.txt`.

### X6 — Continuous Integration

The X6 extension uses GitHub Actions to automate code-quality and testing checks.

The workflow is located at `.github/workflows/ci.yml`.

It runs:
- Ruff checks.
- Pytest.
- On pushes and pull requests.
- Using Ubuntu and Python 3.10.

Hosted CI verification included successful runs, an intentional failure demonstration, and successful checks after removing the temporary failing test.

See `evidence/X6.md` for the verification history.

GitHub Actions history: https://github.com/Wafaa-mn/P01-LoanDesk/actions

## Team Contributions

See [CONTRIBUTIONS.md](CONTRIBUTIONS.md) for individual and collaborative responsibilities.

## AI Usage Disclosure

See [AI_USAGE_LOG.md](AI_USAGE_LOG.md) for three examples of AI-assisted suggestions, team corrections, and verification.
