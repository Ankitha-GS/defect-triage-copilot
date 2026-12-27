# Defect Triage Copilot

A copilot that shortens defect triage while a person stays in control. It finds likely duplicates, suggests severity and owning team, asks for missing details, and explains each suggestion. A person confirms or corrects every suggestion.

**Status:** all main features work and are live at https://defect-triage-copilot.onrender.com. The free server sleeps when unused, so the first page can take about a minute.

## Run it

You need [Docker](https://www.docker.com/). From the project folder:

```
docker compose up --build --detach --wait
```

The first build downloads the language model, so it takes a few minutes. Then open http://localhost:8000. To stop the app, run `docker compose down`, which also deletes the local defects.

**Load past defects.** Severity and team suggestions come from similar past defects. This loads 30 made-up ones in seconds. You need Python 3.12 or newer, and an empty database, so do it before you report anything:

```
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql://triage:local-only@localhost:5432/triage
python -m scripts.load_past --made-up-only
```

**Try it.** Choose "Report a defect" and send "App closes when I press pay". Or import `samples/defects.csv`.

## Test it

With the app running:

```
python -m pytest
```

To test the whole journey in a browser, with the made-up past defects loaded:

```
python -m playwright install --with-deps chromium
python -m pytest e2e
```

To check that a week of 60 defects is ready within 5 minutes (this adds them to the app):

```
python -m scripts.performance_test
```

## Measure accuracy with the real data

This downloads the public dataset and compares the copilot with a simple keyword method. The first run reads 18,320 defects and can take 20 minutes:

```
python -m scripts.prepare_data
python -m scripts.evaluate
```

To load the real past defects into the app too, run this. It deletes every defect in that database first:

```
python -m scripts.load_past --start-fresh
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
- [Hand check of duplicates](LABEL_CHECK.md)
- [Kanban board](KANBAN.md)
- [AI use log](AI_USAGE.md)

## Credits

- **Libraries:** FastAPI, Uvicorn, Jinja, psycopg, python-multipart, prometheus-client, NumPy, scikit-learn, fastembed, pytest, httpx2, Playwright, pip-audit, names
- **Language model:** [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) by Sentence Transformers, Apache 2.0
- **Font:** [Space Grotesk](https://github.com/floriankarsten/space-grotesk) by Florian Karsten, SIL Open Font License 1.1
- **Database:** PostgreSQL
- **Data:** [BugRepo](https://github.com/logpai/bughub), and the [Eclipse and Mozilla Defect Tracking Dataset](https://github.com/ansymo/msr2013-bug_dataset) by Lamkanfi, Perez and Demeyer (MSR 2013)
