"""Defect Triage Copilot: the web app starts here."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from markupsafe import Markup
from pydantic import BaseModel, Field

from app import database
from app.cleaning import clean_text
from app.details import missing_questions
from app.importing import ImportProblem, read_defects
from app.meaning_search import get_meaning_search
from app.similar import SEVERITIES
from app.suggestions import suggest_all
from app.triage import DecisionProblem, decide

LARGEST_FILE = 5 * 1024 * 1024  # 5 MB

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


def save_and_check(db, defects):
    """Save new defects, then make suggestions for all that are unchecked."""
    ids = database.add_defects(db, defects)
    everything = database.defects_to_compare(db)
    unchecked = [d for d in everything if d["numbers"] is None]
    meaning = get_meaning_search()
    for defect, numbers in zip(unchecked, meaning.numbers(unchecked)):
        defect["numbers"] = numbers
    suggestions = suggest_all(unchecked, everything, meaning)
    database.save_suggestions(db, unchecked, suggestions)
    return ids


@asynccontextmanager
async def start(app):
    """Runs once when the app starts."""
    database.create_tables()
    yield


app = FastAPI(title="Defect Triage Copilot", lifespan=start)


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
    with database.connect() as db:
        [defect_id] = save_and_check(db, [defect])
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

    with database.connect() as db:
        save_and_check(db, defects)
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
    return {"decision": decision.action}


@app.get("/health")
def health():
    """Tell the hosting service that the app is running.

    It does not call the database, so the free database can sleep when unused.
    """
    return {"status": "ok"}
