"""Defect Triage Copilot: the web app starts here."""

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI(title="Defect Triage Copilot")


@app.get("/", response_class=HTMLResponse)
def home():
    """Show a simple home page."""
    return "<h1>Defect Triage Copilot</h1><p>Hello world. The app is running.</p>"


@app.get("/health")
def health():
    """Tell the hosting service that the app is running."""
    return {"status": "ok"}
