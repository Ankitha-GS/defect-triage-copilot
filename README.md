# Defect Triage Copilot

A copilot that shortens defect triage while a person stays in control. It finds likely duplicates, suggests severity and owning team, asks for missing details, and explains each suggestion. A person confirms or corrects every suggestion.

**Status:** being built. Importing defects works; suggestions come next.

## Run it

You need [Docker](https://www.docker.com/). From the project folder:

```
docker compose up --build
```

Open http://localhost:8000 and import `samples/defects.csv`. Press Ctrl+C to stop.

## Test it

You need Python 3.12 or newer. The tests use the local database:

```
docker compose up --detach db
pip install -r requirements-dev.txt
python -m pytest
```

## Measure accuracy

```
python -m scripts.prepare_data
python -m scripts.evaluate
```

## Documents

- [Requirements](REQUIREMENTS.md)
- [Design](DESIGN.md)
- [Test strategy and results](TESTING.md)
- [Hand check of duplicates](LABEL_CHECK.md)
- [Kanban board](KANBAN.md)
- [AI use log](AI_USAGE.md)

## Credits

- **Libraries:** FastAPI, Uvicorn, Jinja, psycopg, python-multipart, scikit-learn, fastembed, pytest, httpx2
- **Database:** PostgreSQL
- **Data:** [BugRepo](https://github.com/logpai/bughub) and the [Eclipse and Mozilla Defect Tracking Dataset](https://github.com/ansymo/msr2013-bug_dataset) by Lamkanfi, Perez and Demeyer (MSR 2013)
