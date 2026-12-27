"""Tests for logs and metrics."""

import json

import pytest
from fastapi.testclient import TestClient

from app import database, main
from app.monitoring import log


@pytest.fixture
def lines(monkeypatch):
    """Collect the log lines instead of printing them."""
    collected = []
    monkeypatch.setattr(log, "info", lambda line: collected.append(json.loads(line)))
    return collected


def number(client, name):
    """Read one number from the metrics page. A missing one counts as 0."""
    for line in client.get("/metrics").text.splitlines():
        if line.startswith(name + " "):
            return float(line.split()[-1])
    return 0.0


def test_each_request_is_logged_with_its_result_and_time(client, lines):
    client.get("/defects/99")
    assert lines[-1]["route"] == "/defects/{defect_id}"
    assert lines[-1]["status"] == 404
    assert lines[-1]["seconds"] >= 0


def test_what_people_type_is_never_logged_or_in_the_metrics(client, lines):
    client.post("/defects", json={"title": "Secretword crash"})
    client.get("/?team=Secretword")
    client.get("/secretword")
    assert "secretword" not in json.dumps(lines).lower()
    assert "secretword" not in client.get("/metrics").text.lower()


def test_suggestions_and_decisions_are_counted(client):
    suggested = 'suggestions_total{type="duplicate",unsure="False"}'
    accepted = 'decisions_total{action="accepted",type="duplicate"}'
    before = number(client, suggested), number(client, accepted)
    client.post("/defects", json={"title": "Payment crash"})
    client.post("/defects", json={"title": "Crash on payment"})
    [found] = [s for s in client.get("/defects/2").json()["suggestions"] if s["type"] == "duplicate"]
    client.post(f"/suggestions/{found['id']}/decision", json={"action": "accepted"})
    assert (number(client, suggested), number(client, accepted)) == (before[0] + 1, before[1] + 1)


def test_a_crash_in_the_app_is_logged_and_counted_as_500(client, lines, monkeypatch):
    def broken(*_):
        raise RuntimeError("database is gone")

    monkeypatch.setattr(database, "list_defects", broken)
    quiet = TestClient(main.app, raise_server_exceptions=False)
    before = number(client, 'requests_total{route="/defects",status="500"}')
    assert quiet.get("/defects").status_code == 500
    assert lines[-1]["status"] == 500
    assert number(client, 'requests_total{route="/defects",status="500"}') == before + 1
