# Test strategy

The riskiest parts are tested first and most. Results are added here as tests are run.

## Risks, most serious first

| # | Risk | How we test it |
|---|---|---|
| 1 | A critical defect is suggested as minor | Test on newer defects; list every such mistake separately |
| 2 | A defect is closed, merged or sent to a team without a person | API tests: nothing changes until a decision is made |
| 3 | A real duplicate is missed | Precision and recall, compared with the keyword baseline |
| 4 | The copilot sounds sure when evidence is weak | Unit tests: weak evidence must give "unsure" |
| 5 | A person's correction is lost | API test: save a correction, then read it back |
| 6 | Real names or emails are stored | Unit tests on the cleaning step, plus a check of the loaded data |

## Types of test

| Type | What it checks | Tool |
|---|---|---|
| Unit | One small piece of code | pytest |
| API | Each request, including wrong input | pytest |
| End-to-end | Import, suggest, accept or reject, in a real browser | Playwright |
| Accuracy | Suggestions on newer defects, against the baseline | Python script |
| Performance | Suggestions for 60 defects ready within 5 minutes | Python script |
| Security scan | Known weaknesses in the libraries we use | pip-audit |

## Rules

- Unit, API and end-to-end tests run on every push. If one fails, nothing is deployed.
- We break the code on purpose to confirm that a test fails.
- Newer defects used for testing are never used for building.

## Results

Not run yet.

## Known defects

None recorded yet.
