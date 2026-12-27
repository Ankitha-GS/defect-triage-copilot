"""Defect Triage Copilot: the web app starts here."""

import logging
import os
import threading
from contextlib import asynccontextmanager
from datetime import date, timedelta
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, Field

from app import database
from app.cleaning import clean_text
from app.details import missing_questions
from app.importing import ImportProblem, read_defects
from app.meaning_search import get_meaning_search
from app.monitoring import DECISIONS, SUGGESTIONS, watch_request, write_log
from app.report import make_report, mark_reviewed, start_of_week
from app.similar import SEVERITIES
from app.suggestions import suggest_all
from app.triage import DecisionProblem, decide

LARGEST_FILE = 5 * 1024 * 1024  # 5 MB
log = logging.getLogger("uvicorn.error")

# Only one check runs at a time, so that memory use stays within the free server's limit.
one_at_a_time = threading.Lock()

pages = Jinja2Templates(Path(__file__).with_name("templates"))


def highlight(text, part):
    """Mark the matching part of a text. Everything else is shown as plain text."""
    if not part or part not in text:
        return text
    before, after = text.split(part, 1)
    return Markup("{}<mark>{}</mark>{}").format(before, part, after)


pages.env.filters["highlight"] = highlight


class Details(BaseModel):
    """The details a tester can add to a defect."""

    app_version: str = Field("", max_length=200)
    device: str = Field("", max_length=200)
    steps: str = Field("", max_length=5000)

    def cleaned(self):
        """Every answer, with personal details removed."""
        return {name: clean_text(value.replace("\x00", "")) for name, value in self.model_dump().items()}


class Report(Details):
    """A new defect from a tester."""

    title: str = Field(max_length=300)
    description: str = Field("", max_length=20000)


class Decision(BaseModel):
    """What a person decided. A correction needs the right value."""

    action: Literal["accepted", "corrected", "rejected"]
    value: str | None = Field(None, max_length=200)


def save_and_check(defects):
    """Save new defects, then make suggestions for all that are unchecked."""
    with one_at_a_time, database.connect() as db:
        ids = database.add_defects(db, defects)
        others = database.defects_to_compare(db)
        unchecked = [d for d in others if d["numbers"] is None]
        meaning = get_meaning_search()
        for defect, numbers in zip(unchecked, meaning.numbers(unchecked)):
            defect["numbers"] = numbers
        suggestions = suggest_all(unchecked, others, database.get_past(db), meaning)
        database.save_suggestions(db, unchecked, suggestions)
    for s in suggestions:
        SUGGESTIONS.labels(s["type"], s["unsure"]).inc()
    write_log("checked", defects=len(unchecked), unsure=sum(s["unsure"] for s in suggestions))
    return ids


def get_ready():
    """Load the model and the past defects early, so the first report is not slow."""
    try:
        with one_at_a_time, database.connect() as db:
            get_meaning_search()
            database.get_past(db)
        log.info("Ready to make suggestions.")
    except Exception:  # the app still works: the first report loads them instead
        log.exception("Could not get ready early.")


@asynccontextmanager
async def start(app):
    """Runs once when the app starts. Getting ready happens beside it."""
    database.create_tables()
    threading.Thread(target=get_ready, daemon=True).start()
    yield


app = FastAPI(title="Defect Triage Copilot", lifespan=start)
app.middleware("http")(watch_request)
app.mount("/static", StaticFiles(directory=Path(__file__).with_name("static")), name="static")


@app.get("/", response_class=HTMLResponse)
def home(request: Request, team: str | None = None):
    """Show the import form and the list of defects, for one team or for all."""
    with database.connect() as db:
        teams = database.list_teams(db)
    content = {"defects": list_defects(team or None), "teams": teams, "team": team}
    return pages.TemplateResponse(request, "home.html", content)


@app.get("/review/{defect_id}", response_class=HTMLResponse)
def review(request: Request, defect_id: int):
    """Show one defect with every suggestion and its reason."""
    with database.connect() as db:
        teams = database.list_teams(db)
    content = {"defect": get_defect(defect_id), "choices": {"severity": SEVERITIES, "team": teams}}
    return pages.TemplateResponse(request, "review.html", content)


@app.get("/report-a-defect", response_class=HTMLResponse)
def report_page(request: Request):
    """Show the form where a tester reports a defect."""
    return pages.TemplateResponse(request, "report.html")


@app.get("/weekly-report", response_class=HTMLResponse)
def weekly_report_page(request: Request, day: date | None = None):
    """Show the weekly report, with links to the weeks around it."""
    report = get_report(day)
    after = report["week"] + timedelta(days=7)
    content = {
        "report": report,
        "before": report["week"] - timedelta(days=7),
        "after": after if after <= date.today() else None,
    }
    return pages.TemplateResponse(request, "report_week.html", content)


@app.get("/defects")
def list_defects(team: str | None = None):
    """Return the newest defects, with the questions still open for each."""
    defects = database.list_defects(team)
    for defect in defects:
        defect["questions"] = missing_questions(defect)
    return defects


@app.get("/defects/{defect_id}")
def get_defect(defect_id: int):
    """Return one defect with its suggestions and reasons."""
    defect = database.get_defect(defect_id) if 0 < defect_id < 2**31 else None
    if defect is None:
        raise HTTPException(404, "There is no defect with this ID.")
    defect["questions"] = missing_questions(defect)
    return defect


@app.post("/defects", status_code=201)
def report_defect(report: Report):
    """Save one defect from a tester, and return questions for missing details."""
    defect = report.cleaned()
    if not defect["title"]:
        raise HTTPException(400, "Please say what went wrong.")
    [defect_id] = save_and_check([defect])
    return {"id": defect_id, "questions": missing_questions(defect)}


@app.patch("/defects/{defect_id}")
def add_details(defect_id: int, details: Details):
    """Add the missing details, and return any questions that remain."""
    get_defect(defect_id)  # stops here if there is no such defect
    with database.connect() as db:
        database.add_details(db, defect_id, details.cleaned())
    return {"questions": get_defect(defect_id)["questions"]}


@app.post("/defects/import", status_code=201)
def import_defects(file: UploadFile):
    """Import a CSV file of defects and make suggestions for each one."""
    content = file.file.read(LARGEST_FILE + 1)
    if len(content) > LARGEST_FILE:
        raise HTTPException(413, "The file is larger than 5 MB.")
    try:
        defects = read_defects(content)
    except ImportProblem as problem:
        raise HTTPException(400, str(problem))

    save_and_check(defects)
    return {"imported": len(defects)}


@app.post("/suggestions/{suggestion_id}/decision")
def save_decision(suggestion_id: int, decision: Decision):
    """Save a person's decision about one suggestion."""
    with database.connect() as db:
        suggestion = database.get_suggestion(db, suggestion_id) if 0 < suggestion_id < 2**31 else None
        if suggestion is None:
            raise HTTPException(404, "There is no suggestion with this ID.")
        try:
            decide(db, suggestion, decision.action, decision.value, database.list_teams(db))
        except DecisionProblem as problem:
            raise HTTPException(409, str(problem))
    DECISIONS.labels(suggestion["type"], decision.action).inc()
    return {"decision": decision.action}


@app.get("/report")
def get_report(day: date | None = None):
    """Return the report for the week that contains a day. The default is this week."""
    day = day or date.today()
    if not date(2000, 1, 3) <= start_of_week(day) <= date.today():
        raise HTTPException(400, "Please choose a day that is not in the future.")
    with database.connect() as db:
        return make_report(db, day)


@app.post("/decisions/{decision_id}/review")
def review_correction(decision_id: int):
    """Mark a correction as checked, so the copilot may learn from it."""
    with database.connect() as db:
        if not (0 < decision_id < 2**31 and mark_reviewed(db, decision_id)):
            raise HTTPException(404, "There is no correction with this ID.")
    return {"reviewed": True}


@app.get("/health")
def health():
    """Tell the hosting service that the app is running, and which version it is.

    It does not call the database, so the free database can sleep when unused.
    """
    return {"status": "ok", "version": os.environ.get("RENDER_GIT_COMMIT", "local")[:7]}


@app.get("/metrics")
def metrics():
    """Counts and times since the app started, in the format Prometheus reads."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
