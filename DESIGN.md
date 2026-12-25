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

**Limits:** the defects are old, and about 68% are rated "normal". BugRepo has no formal licence file, although it states that its reports are public for research. The full data is not stored in this repository.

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

**Main risk:** Render's free plan has 512 MB of memory. The language model is tested against this limit before it is adopted.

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
| **defects** | id, title, description, app_version, device, steps, severity, team, duplicate_of, status, meaning, created_at |
| **suggestions** | id, defect_id, type, value, score, unsure, reason, created_at |
| **decisions** | id, suggestion_id, action, final_value, reviewed, decided_at |

- **defects:** `severity`, `team` and `duplicate_of` stay empty on a new defect until a person confirms them. `meaning` holds the numbers from the language model.
- **suggestions:** `type` is duplicate, severity or team. For a duplicate, `value` is the other defect's id.
- **decisions:** `action` is accepted, corrected or rejected. `reviewed` marks corrections that have been checked and may improve the copilot.
- Missing details are found by checking for empty fields, so they need no table.
