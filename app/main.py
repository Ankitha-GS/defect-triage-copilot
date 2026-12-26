"""Defect Triage Copilot: the web app starts here."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Body, FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from markupsafe import Markup

from app import database
from app.duplicates import suggest_duplicates
from app.importing import ImportProblem, read_defects
from app.meaning_search import get_meaning_search
from app.triage import DecisionProblem, decide_duplicate

LARGEST_FILE = 5 * 1024 * 1024  # 5 MB

pages = Jinja2Templates(Path(__file__).with_name("templates"))


def highlight(text, part):
    """Mark the matching part of a text. Everything else is shown as plain text."""
    if not part or part not in text:
        return text
    before, after = text.split(part, 1)
    return Markup("{}<mark>{}</mark>{}").format(before, part, after)


pages.env.filters["highlight"] = highlight


@asynccontextmanager
async def start(app):
    """Runs once when the app starts."""
    database.create_tables()
    yield


app = FastAPI(title="Defect Triage Copilot", lifespan=start)


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    """Show the import form and the list of defects."""
    return pages.TemplateResponse(request, "home.html", {"defects": database.list_defects()})


@app.get("/review/{defect_id}", response_class=HTMLResponse)
def review(request: Request, defect_id: int):
    """Show one defect beside its possible duplicates."""
    return pages.TemplateResponse(request, "review.html", {"defect": get_defect(defect_id)})


@app.get("/defects")
def list_defects():
    return database.list_defects()


@app.get("/defects/{defect_id}")
def get_defect(defect_id: int):
    """Return one defect with its suggestions and reasons."""
    defect = database.get_defect(defect_id) if 0 < defect_id < 2**31 else None
    if defect is None:
        raise HTTPException(404, "There is no defect with this ID.")
    return defect


@app.post("/defects/import", status_code=201)
def import_defects(file: UploadFile):
    """Import a CSV file of defects and suggest duplicates for each one."""
    content = file.file.read(LARGEST_FILE + 1)
    if len(content) > LARGEST_FILE:
        raise HTTPException(413, "The file is larger than 5 MB.")
    try:
        defects = read_defects(content)
    except ImportProblem as problem:
        raise HTTPException(400, str(problem))

    with database.connect() as db:
        database.add_defects(db, defects)
        everything = database.defects_to_compare(db)
        unchecked = [d for d in everything if d["numbers"] is None]
        meaning = get_meaning_search()
        for defect, numbers in zip(unchecked, meaning.numbers(unchecked)):
            defect["numbers"] = numbers
        suggestions = suggest_duplicates(unchecked, everything, meaning)
        database.save_suggestions(db, unchecked, suggestions)
    return {"imported": len(defects)}


@app.post("/suggestions/{suggestion_id}/decision")
def decide(
    suggestion_id: int,
    action: Annotated[Literal["accepted", "rejected"], Body(embed=True)],
):
    """Save a person's decision about one suggestion."""
    with database.connect() as db:
        suggestion = database.get_suggestion(db, suggestion_id) if 0 < suggestion_id < 2**31 else None
        if suggestion is None:
            raise HTTPException(404, "There is no suggestion with this ID.")
        try:
            decide_duplicate(db, suggestion, action)
        except DecisionProblem as problem:
            raise HTTPException(409, str(problem))
    return {"decision": action}


@app.get("/health")
def health():
    """Tell the hosting service that the app is running.

    It does not call the database, so the free database can sleep when unused.
    """
    return {"status": "ok"}
