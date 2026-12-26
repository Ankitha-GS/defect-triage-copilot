# Defect Triage Copilot

A copilot that shortens defect triage while a person stays in control. It finds likely duplicates, suggests severity and owning team, asks for missing details, and explains each suggestion. A person confirms or corrects every suggestion.

**Status:** all main features work. Testing and hardening come next.

## Test performance

With the app running and past defects loaded, this checks that a week of 60 defects is ready within 5 minutes. It adds those defects to the app:

```
python -m scripts.performance_test
```

## Documents

- [Requirements](REQUIREMENTS.md)
- [Design](DESIGN.md)
- [Test strategy and results](TESTING.md)
- [Kanban board](KANBAN.md)
- [AI use log](AI_USAGE.md)
