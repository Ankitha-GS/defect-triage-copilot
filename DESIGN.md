# Design: Defect Triage Copilot

## 1. Data

**Choice:** Eclipse Platform defects, 2001 to 2011. Two public datasets are joined by defect ID:

- [BugRepo](https://github.com/logpai/bughub): title, description, component and duplicate links.
- [Eclipse and Mozilla Defect Tracking Dataset](https://github.com/ansymo/msr2013-bug_dataset): severity.

| | Eclipse Platform | Thunderbird | Eclipse JDT |
|---|---|---|---|
| Defects with all fields | 79,353 | 31,601 | 42,555 |
| Duplicates with the original present | 12,536 | 4,327 | 6,207 |
| Critical or blocker | 4,171 | 2,987 | 1,414 |

**Why:** it has the most duplicates and critical defects to test against, and clear component names to use as teams. Thunderbird was rejected because 30% of its defects have the component "General". JDT was rejected because it has only 6 components and fewer critical defects.

**How it is used:** only defects from 2007 to 2011, to suit free hosting. Feature requests are left out because they are not defects. Defects before 2010 (14,888) are used for building; newer ones (3,432, including 412 duplicates and 257 critical or blocker) only for testing. Email addresses, and names in folder paths and author tags, are removed.

**On the live site:** older defects are loaded for comparison, except those with a possible person's name (560 left out). 30 made-up shop defects are added for the demo and labelled "Made up"; they are never used in accuracy results.

**Limits:** unusual names and nicknames typed inside ordinary sentences cannot all be found. The defects are old, and about 68% are rated "normal". BugRepo has no formal licence file, although it states that its reports are public for research. The full data is not stored in this repository.

## 2. Tech stack

| Part | Choice | Why | Rejected |
|---|---|---|---|
| App and API | Python, FastAPI | Text-matching tools are in Python | Django: more than needed |
| Pages | HTML served by FastAPI | One app to test and deploy | React: a second app to maintain |
| Database | PostgreSQL on Neon | Data survives app restarts | SQLite: file lost when the free host restarts |
| Baseline | TF-IDF keyword search | The simple method to beat | |
| Similar meaning | Small local language model | Finds the same problem in different words | Large model: too big for free hosting |
| Packaging | Docker | Runs the same everywhere | |
| Pipeline | GitHub Actions | Tests, then deploys, on each push | Jenkins: needs its own server |
| Hosting | Render | Free public address | Hugging Face: Docker needs a paid plan |
| Tests | pytest, Playwright | Unit, API and end-to-end | Selenium: more setup |

**Main risk:** Render's free plan has 512 MB of memory. With keyword search and the language model, the app used at most 362 MB when tested.

## 3. Architecture

```mermaid
flowchart LR
    U["Tester, triage lead,<br/>development lead"] --> P

    subgraph APP["One app in Docker, on Render"]
        P["Pages and API"] --> T["Triage<br/>saves human decisions"]
        P --> S["Suggestions<br/>duplicates, severity,<br/>team, missing details"]
        P --> R["Accuracy report"]
        M["Health check,<br/>logs, metrics"]
    end

    T --> D[("PostgreSQL<br/>on Neon")]
    S --> D
    R --> D

    X["Public dataset"] --> L["Prepare data<br/>remove names, split by date"] --> D
    G["GitHub Actions<br/>test, then deploy"] --> APP
```

- **Suggestions** only recommends. It cannot close, merge or route a defect.
- **Triage** is the only part that changes a defect, and only after a person confirms.
- **Prepare data** runs separately, before the app is used, so the live app stays small.

## 4. Data model

One defect has many suggestions. One suggestion has at most one decision.

| Table | Stores |
|---|---|
| **defects** | id, title, description, app_version, device, steps, severity, team, duplicate_of, status, source, meaning, created_at |
| **suggestions** | id, defect_id, type, value, score, unsure, reason, new_part, past_part, evidence, created_at |
| **decisions** | id, suggestion_id, action, final_value, reviewed, decided_at |

- **defects:** `severity`, `team` and `duplicate_of` stay empty on a new defect until a person confirms them. `meaning` holds the numbers from the language model.
- **suggestions:** `type` is duplicate, severity or team. For a duplicate, `value` is the other defect's id, and `new_part` and `past_part` are the matching parts.
- **decisions:** `action` is accepted, corrected or rejected. `reviewed` marks corrections that have been checked and may improve the copilot.
- Severity has four levels: critical (blocker, critical in the data), high (major), medium (normal) and low (minor, trivial).
- `evidence` lists the similar defects behind a severity or team suggestion.
- Missing details are found by checking for empty fields, so they need no table.

## 5. API outline

| Request | What it does | Story |
|---|---|---|
| `POST /defects/import` | Imports a file of defects and creates suggestions | US1 |
| `POST /defects` | Reports one defect; returns questions for missing details | US4 |
| `PATCH /defects/{id}` | Adds the missing details | US4 |
| `GET /defects` | Lists defects; can be filtered by team | US6 |
| `GET /defects/{id}` | Shows one defect with its suggestions and reasons | US2, US5, US6 |
| `POST /suggestions/{id}/decision` | Accepts, corrects or rejects a suggestion | US3, US5, US6 |
| `GET /report` | Shows acceptance by type, and mistakes on critical defects | US7 |
| `POST /decisions/{id}/review` | Marks a correction as checked, so the copilot may learn from it | US7 |
| `GET /health`, `GET /metrics` | Show whether the app is running, and its usage | |

Only the decision request can set a defect's severity, team or duplicate. No request closes, merges or routes a defect automatically.

## 6. Three design decisions

| Decision | Why | Rejected | Cost accepted |
|---|---|---|---|
| **One app, not many services** | One person builds it for 60 defects a week; simpler to test, deploy and fix | Separate services for each part | Parts cannot be scaled separately |
| **Suggest from similar past defects** | The similar defects are the reason, so a person can check it | A trained classifier: gives an answer that is harder to explain | Weak when no similar defect exists, so it says "unsure" |
| **Small local language model** | Free, private, and fits a small server | A large online model: costs money and sends data outside | Understands less. Kept because, mixed with keywords, it found 51.0% of duplicates against 39.8% for keywords alone |
