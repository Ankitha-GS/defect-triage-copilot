"""Tests for severity and team suggestions, and for confirming them."""

import numpy as np
import pytest

from app import database
from app.meaning_search import MeaningSearch
from app.similar import severity_weights, suggest_label, vote
from scripts.load_past import save
from tests.conftest import StandInModel


def past(title, severity, team):
    return {
        "title": title, "description": "", "app_version": "", "severity": severity,
        "team": team, "source": "Made up", "created_at": "2026-01-01",
    }


@pytest.fixture
def shop(client):
    """Past defects with known answers, then one new crash report."""
    defects = [
        past("Crash when paying", "high", "Payments"),
        past("App closes at checkout", "high", "Payments"),
        past("Slow search", "medium", "Search"),
        past("Font too small", "low", "Orders"),
    ]
    with database.connect() as db:
        save(db, zip(defects, MeaningSearch(StandInModel()).numbers(defects)))
    client.post("/defects", json={"title": "App closes when I press pay"})
    return client


def get(client, defect_id=5):
    return client.get(f"/defects/{defect_id}").json()


def suggestion(client, kind, defect_id=5):
    return next(s for s in get(client, defect_id)["suggestions"] if s["type"] == kind)


def decide(client, kind, action, value=None, defect_id=5):
    address = f"/suggestions/{suggestion(client, kind, defect_id)['id']}/decision"
    return client.post(address, json={"action": action, "value": value})


def test_severity_and_team_come_from_similar_defects(shop):
    severity, team = suggestion(shop, "severity"), suggestion(shop, "team")
    assert severity["value"] == "high"
    assert team["value"] == "Payments"
    assert "2 of 2 similar earlier defects" in team["reason"]
    assert {d["title"] for d in team["similar"]} == {"Crash when paying", "App closes at checkout"}


def test_the_page_asks_for_severity_before_team(shop):
    with database.connect() as db:  # even when the team suggestion has the higher score
        db.execute("UPDATE suggestions SET score = 0.5 WHERE type = 'severity'")
        db.execute("UPDATE suggestions SET score = 0.9 WHERE type = 'team'")
    page = shop.get("/review/5").text
    assert page.index('id="step-severity"') < page.index('id="step-team"')


def test_suggesting_does_not_change_the_defect(shop):
    assert get(shop)["severity"] is None
    assert get(shop)["team"] is None
    assert get(shop)["status"] == "new"
    assert shop.get("/defects?team=Payments").json() == []


def test_the_team_gets_the_defect_only_after_a_person_confirms(shop):
    assert decide(shop, "team", "accepted").status_code == 200
    assert get(shop)["status"] == "sent to team"
    assert [d["id"] for d in shop.get("/defects?team=Payments").json()] == [5]
    assert shop.get("/defects?team=Search").json() == []


def test_the_lead_can_raise_severity_to_critical(shop):
    assert decide(shop, "severity", "corrected", "critical").status_code == 200
    assert get(shop)["severity"] == "critical"
    saved = suggestion(shop, "severity")
    assert saved["value"] == "high"  # what the copilot said is kept for the report
    assert saved["decision"] == "corrected"


def test_wrong_decisions_are_refused(shop):
    assert decide(shop, "severity", "corrected", "enormous").status_code == 409
    assert decide(shop, "severity", "corrected").status_code == 409
    assert decide(shop, "team", "corrected", "Nobody").status_code == 409
    assert decide(shop, "team", "rejected").status_code == 409
    assert get(shop)["severity"] is None
    assert get(shop)["team"] is None


def test_no_similar_defect_gives_unsure_and_can_still_be_decided(shop):
    shop.post("/defects", json={"title": "Zebra"})
    assert suggestion(shop, "severity", 6)["unsure"] is True
    assert decide(shop, "severity", "accepted", defect_id=6).status_code == 409
    assert decide(shop, "severity", "corrected", "low", defect_id=6).status_code == 200
    assert get(shop, 6)["severity"] == "low"


def test_a_correction_teaches_nothing_until_it_is_reviewed(shop):
    decide(shop, "severity", "corrected", "critical")
    with database.connect() as db:
        assert database.defects_to_compare(db)[-1]["severity"] is None
        db.execute("UPDATE decisions SET reviewed = TRUE")
        assert database.defects_to_compare(db)[-1]["severity"] == "critical"


def test_past_defects_are_not_in_the_list_but_can_be_opened(shop):
    assert [d["id"] for d in shop.get("/defects").json()] == [5]
    assert "Source: Made up" in shop.get("/review/1").text


def test_defects_that_disagree_give_unsure():
    earlier = [{"id": i, "team": team} for i, team in enumerate(["A", "B", "C"])]
    result = suggest_label({"id": 9}, "team", earlier, np.array([0.8, 0.8, 0.8]))
    assert result["unsure"] is True
    assert "do not agree" in result["reason"]


def test_weak_matches_have_no_vote():
    assert vote(np.array([0.39]), ["A"]) == (None, 0.0, [])


def test_rare_critical_defects_count_extra():
    scores, labels = np.array([0.7, 0.7, 0.7]), ["medium", "medium", "critical"]
    assert vote(scores, labels)[0] == "medium"
    assert vote(scores, labels, {"medium": 1, "critical": 3})[0] == "critical"


def test_severity_is_unsure_when_similar_defects_disagree():
    earlier = [{"id": i, "severity": s} for i, s in enumerate(["high", "medium", "low"])]
    result = suggest_label({"id": 9}, "severity", earlier, np.array([0.8, 0.8, 0.8]))
    assert result["unsure"] is True


def test_the_rarer_a_severity_the_more_it_counts():
    past_defects = [{"severity": "medium"}] * 9 + [{"severity": "critical"}, {"severity": None}]
    weights = severity_weights(past_defects)
    assert weights["critical"] == pytest.approx(3 * weights["medium"])
