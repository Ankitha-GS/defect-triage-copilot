"""Defect Triage Copilot: the web app starts here."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app import database
from app.importing import ImportProblem, read_defects

LARGEST_FILE = 5 * 1024 * 1024  # 5 MB

pages = Jinja2Templates(Path(__file__).with_name("templates"))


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


@app.get("/defects")
def list_defects():
    return database.list_defects()


@app.post("/defects/import", status_code=201)
def import_defects(file: UploadFile):
    """Import a CSV file of defects."""
    content = file.file.read(LARGEST_FILE + 1)
    if len(content) > LARGEST_FILE:
        raise HTTPException(413, "The file is larger than 5 MB.")
    try:
        defects = read_defects(content)
    except ImportProblem as problem:
        raise HTTPException(400, str(problem))
    database.add_defects(defects)
    return {"imported": len(defects)}


@app.get("/health")
def health():
    """Tell the hosting service that the app is running.

    It does not call the database, so the free database can sleep when unused.
    """
    return {"status": "ok"}
