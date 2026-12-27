# Defect Triage Copilot

A copilot that shortens defect triage while a person stays in control. It finds likely duplicates, suggests severity and owning team, asks for missing details, and explains each suggestion. A person confirms or corrects every suggestion.

**Status:** all main features work. Testing and hardening come next.

## Test performance

With the app running and past defects loaded, this checks that a week of 60 defects is ready within 5 minutes. It adds those defects to the app:

```
python -m scripts.performance_test
```

## Operate it

**Is it healthy?** `/health` shows that the app is running, and the version that is live.

**What is it doing?** `/metrics` shows requests, answer times, suggestions and decisions since the app started. The logs, on Render's Logs page or with `docker compose logs app`, have one line for each request. Neither contains what people typed.

**Deploy:** push to `main`. Render deploys the new version only if every check in the pipeline passes.

**Roll back a bad version:**

1. On Render, open the service, then its Deploys page.
2. Next to the last good deploy, choose Rollback and confirm.
3. Open `/health` and check that `version` matches that deploy's commit.
4. Render turns automatic deploys off after a rollback. When the problem is fixed, turn them on again in Settings, with "After CI Checks Pass".

The database is not rolled back. This is safe because each version so far has only added tables and columns, so older versions still work with it.

## Documents

- [Requirements](REQUIREMENTS.md)
- [Design](DESIGN.md)
- [Test strategy and results](TESTING.md)
- [Kanban board](KANBAN.md)
- [AI use log](AI_USAGE.md)
