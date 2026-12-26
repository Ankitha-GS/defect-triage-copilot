"""Tests for the first version of the app."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home_page_opens():
    response = client.get("/")
    assert response.status_code == 200
    assert "Defect Triage Copilot" in response.text


def test_health_check_says_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
