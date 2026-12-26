# Kanban board

Move a task from To do, to Doing, to Done. Keep only one or two tasks in Doing.

## Doing

- [ ] Smarter duplicate finder: test the small language model against the baseline

## To do

**Build first**

- [ ] Check for people's names before the data goes online
- [ ] US1 Import defects
- [ ] US2 Suggest duplicates with reasons, or say unsure
- [ ] US3 Accept or reject

**Then add**

- [ ] US4 Ask for missing details
- [ ] US5 Suggest severity
- [ ] US6 Suggest owning team
- [ ] US7 Accuracy report

**Prove**

- [ ] Unit, API and end-to-end tests
- [ ] Comparison with the baseline; critical defects listed separately
- [ ] Performance test
- [ ] Security scan
- [ ] Known defects list

**Release and present**

- [ ] Logs, metrics, health check and tested rollback
- [ ] README, checked from a clean copy
- [ ] Assess and handle the new requirement when it arrives
- [ ] Slides and live demo

**Stretch**

- [ ] US8 Root-cause groups

## Done

- [x] Requirements note
- [x] Task breakdown
- [x] GitHub repository with planning documents
- [x] Public defect dataset chosen
- [x] Tech stack chosen
- [x] Architecture diagram, data model and API outline
- [x] Three design decisions, with the alternatives rejected
- [x] Test strategy
- [x] Containers and infrastructure as code
- [x] Automated build and deploy pipeline, with "hello world" live
- [x] Prepare data: remove names and emails, split by date
- [x] Prepare data: check a sample by hand
- [x] Simple keyword baseline
