# AI Usage Log

The following are three examples of AI-assisted suggestions that were reviewed and validated by the team.

### 1. Gemini extraction and structured output

- **AI assistance:** Suggestions for structuring Gemini responses using a JSON schema and validating the extracted fields.
- **Team verification:** The implementation was checked against the required extraction fields and tested using the development dataset.
- **Result:** The evaluation achieved 100% accuracy for all three fields on the 10-example development set.

### 2. SQL reports and database integration

- **AI assistance:** Suggestions for separating the rule-precision SQL query from the Q1–Q5 report queries.
- **Team correction:** The initial query-loading implementation incorrectly included the precision query in Q4. The parser was corrected to recognize the `-- PRECISION` marker.
- **Verification:** All 6 SQL report tests passed.

### 3. R3 rule tuning and feedback loop

- **AI assistance:** Suggestions for making the R3 grace period configurable and testing different threshold values.
- **Team verification:** The implementation was tested with the default two-day grace period, an alternative one-day period and invalid negative values.
- **Result:** All 5 tuning tests passed, and all confirmed R3 flags were preserved.