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
