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
| End-to-end | Report, answer questions, confirm, and see the weekly report, in a real browser | Playwright |
| Accuracy | Suggestions on newer defects, against the baseline | Python script |
| Performance | Suggestions for 60 defects ready within 5 minutes | Python script |
| Security scan | Known weaknesses in the libraries we use | pip-audit |

## Rules

- Unit, API and end-to-end tests run on every push. If one fails, nothing is deployed.
- We break the code on purpose to confirm that a test fails.
- Newer defects used for testing are never used for building.

## Results

**Hand check of recorded duplicates:** 8 of 10 pairs looked right and 2 were unsure. See [LABEL_CHECK.md](LABEL_CHECK.md).

**Accuracy on 3,432 newer defects, 412 of them duplicates, showing the top 3:**

| Method | Duplicates found (recall) | Suggestions that were right (precision) | Critical duplicates missed |
|---|---|---|---|
| Keyword baseline | 39.8% | 1.9% | 52 of 73 |
| Meaning only (language model) | 50.0% | 2.3% | 56 of 73 |
| Both together, always showing 3 | 51.0% | 2.5% | 51 of 73 |
| **The copilot: both together, unsure below 0.5** | **49.5%** | **3.0%** | **52 of 73** |

The copilot says unsure for 11.8% of these defects and shows 2.38 suggestions per defect.

The chosen method counts meaning as 75% and keywords as 25%. This mix was picked using 2009 defects, not the test defects.

**When it says unsure:** a match must score at least 0.5. This was chosen from the 2009 practice defects, because missing a duplicate is worse than suggesting a wrong one:

| Cutoff | Recall | Precision | Says unsure |
|---|---|---|---|
| None | 56.2% | 3.6% | 0% |
| **0.5: chosen** | **51.5%** | **4.7%** | **17.0%** |
| 0.55 | 48.1% | 6.1% | 35.3% |
| 0.6 | 38.5% | 8.0% | 55.9% |

**Known weaknesses:**

- It misses 52 of 73 critical duplicates, the same number as the keyword baseline. The gain is on less serious defects.
- About 97% of suggestions shown are wrong, partly because 88% of defects have no recorded duplicate. A person must check each one.
- It says unsure less often on the newer defects (11.8%) than on the practice defects (17.0%). The cutoff was not changed after seeing this, to keep the test fair.

**Severity and team, on the same 3,432 newer defects.** "Right" counts only the answers given, not the unsure ones:

| Method | Team: right | Team: unsure | Severity: right | Severity: unsure |
|---|---|---|---|---|
| Always the most common answer | 17.0% | 0% | 73.1% | 0% |
| Keyword baseline | 65.4% | 57.8% | 61.6% | 51.9% |
| **The copilot** | **81.6%** | **33.5%** | **64.2%** | **10.4%** |

**What was suggested for the 257 critical defects:**

| Method | Critical | High | Medium | Low | Unsure |
|---|---|---|---|---|---|
| Always medium | 0 | 0 | 257 | 0 | 0 |
| Keyword baseline | 37 | 16 | 65 | 3 | 136 |
| **The copilot** | **119** | **23** | **77** | **3** | **35** |

Always answering "medium" is right more often overall, but it misses every critical defect. We accept a lower overall score to find more of them. The copilot called 347 defects critical, and 119 of them were. It called 80 critical defects medium or low; `python -m scripts.evaluate` lists each one. A person confirms every severity.

**Memory:** the app with keyword search and the language model used at most 344 to 362 MB of the 512 MB limit, checked with `python -m scripts.check_memory`.

Run `python -m scripts.evaluate` to repeat this and list each critical defect missed.

**Performance:** a week of 60 defects must be ready within 300 seconds.

| Where | One report, once ready | 60 defects | Result |
|---|---|---|---|
| Codespace | 0.2 seconds | 21 seconds | Passed |
| Live site, free hosting | 2 seconds | 177 seconds | Passed |

One report first took about 40 seconds on the live site, because every report relearned all past defects. They are now prepared once, at start-up.

**Breaking the code on purpose:** 24 bugs were planted, one at a time, in a copy of the code. The tests caught 21. The 3 they missed were about severity: never saying unsure, critical defects not counting extra, and "blocker" becoming low. Tests were added, and all 24 are now caught.

**Security scan:** `pip-audit` found one known weakness, CVE-2026-137940 in Pillow 13.0.0. It has no fix yet. It needs a harmful image to be opened, and our app never opens images; Pillow is only installed because the language model library asks for it. The pipeline ignores this one and stops for any other.

**Clean copy:** the first try, on 27 December 2026, found a real defect. The home page gave an error, because file permissions in the new copy stopped the app's user from opening the page files. All automatic tests had passed, because their copy had normal permissions. The Docker build now sets the permissions itself.

**Rollback:** practised on the live site on 27 December 2026. Rolling back to the previous version took about 20 seconds. `/health` confirmed it: the version number, which only the newer release shows, disappeared, and came back after rolling forward.

## Known defects

- Critical duplicates and critical severities are often missed. See the results above.
- The first report after the live site has been asleep is slow: 30 seconds when measured.
- Unusual names and nicknames typed in sentences may not be removed.
- Anyone with the live address can report, import and decide, because there are no accounts.
- Importing the same file twice adds the defects twice.
- Only text in English was tested.
