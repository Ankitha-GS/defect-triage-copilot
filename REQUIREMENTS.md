# Requirements: Defect Triage Copilot

## 1. Problem

Triage meetings spend hours on duplicate, incomplete and misrouted defects. A product team receives 60 new defects every week, and eight people read each one aloud. Several describe the same crash in different words, some say only "not working", and others go to the wrong team and come back three days later. The copilot prepares the work before the meeting, and people make the decision.

## 2. Users

- **Tester:** reports a defect and is asked for missing details straight away.
- **Triage lead:** reviews suggestions, then accepts or corrects them.
- **Development lead:** receives defects that are complete and correctly routed.

## 3. User stories, in priority order

### Priority 1: build first

**US1. Import.** As a triage lead, I want to import defects, so that they are prepared before the meeting.

- Imported defects appear in the copilot.
- People's names and email addresses are removed.

**US2. Suggest duplicates.** As a triage lead, I want likely duplicates suggested with reasons, so that we do not spend time on the same defect twice.

- It finds an open defect that describes the same problem in different words.
- The matching parts of both defects are shown side by side.
- At most 3 possible duplicates are shown.
- It says it is unsure when evidence is weak, instead of forcing a suggestion.

**US3. Accept or reject.** As a triage lead, I want to accept or reject each suggested duplicate, so that a person stays in control.

- No defect is closed or merged without a person's confirmation.
- The decision is saved for evaluation.

### Priority 2: then add

**US4. Missing details.** As a tester, I want to be asked for missing details straight away, so that my defect is complete.

- For "App closes when I press pay", it asks for the app version, device and steps to repeat it.

**US5. Suggest severity.** As a triage lead, I want a suggested severity with a reason, so that I can confirm or correct it.

- The reason can be checked by a person, or the copilot says it is unsure.
- The lead can change it, for example from high to critical, and the correction is saved.

**US6. Suggest owning team.** As a triage lead, I want a suggested team with a reason, so that the development lead receives correctly routed defects.

- The reason shows similar defects that went to that team, or the copilot says it is unsure.
- No defect is sent to a team without a person's confirmation, and corrections are saved.

**US7. Accuracy report.** As a triage lead, I want a weekly report, so that I can see how good the suggestions are.

- It shows how often each type of suggestion was accepted.
- Mistakes on critical defects are listed separately, not averaged away.

### Stretch: only if everything above is finished

**US8. Root cause.** Identify groups of defects that share a root cause.

## 4. Quality proof

- Use a public defect dataset, split by date: build with older defects and test on newer ones.
- Compare results with a simple keyword method on the same test data, using precision and recall.
- Report errors on high-severity defects separately.
- Missing a duplicate is treated as worse than suggesting a wrong one.

## 5. Non-functional targets

- **Performance:** suggestions for a weekly batch of 60 defects are ready within 5 minutes, checked by a performance test.
- **Deployment:** runs in containers, with an automated build and deploy pipeline and a tested rollback.
- **Monitoring:** logs, metrics and a health check are available.
- **Setup:** a reviewer can run it from a clean copy within 15 minutes using the README.
- **Security and privacy:** one security scan is completed; no secrets in the repository; no real personal data.
- **Cost:** no spending; open-source tools only, all credited.

## 6. Assumptions

- The dataset's terms allow this use, and it marks duplicates, severity and component.
- "Component" in the dataset represents the owning team.
- The recorded answers may be wrong, so a sample is checked by hand.
- Corrections improve the copilot only after review, so it does not learn one person's bad habits.

## 7. Left out

- Closing or merging defects automatically.
- Fixing code.
- Replacing the defect tracker.
