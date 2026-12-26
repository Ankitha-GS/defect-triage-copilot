"""API tests: a person accepts or rejects a suggested duplicate."""

import pytest


@pytest.fixture
def two_matches(client):
    """Three reports of a crash. The third has two suggested duplicates."""
    text = "title\nCrash on checkout\nApp closes\nPayment crash\n"
    client.post("/defects/import", files={"file": ("d.csv", text)})
    return [s["id"] for s in get(client)["suggestions"] if s["type"] == "duplicate"]


def get(client, defect_id=3):
    return client.get(f"/defects/{defect_id}").json()


def decide(client, suggestion_id, action):
    return client.post(f"/suggestions/{suggestion_id}/decision", json={"action": action})


def test_nothing_changes_until_a_person_decides(client, two_matches):
    assert get(client)["duplicate_of"] is None
    assert get(client)["status"] == "new"
    assert all(s["decision"] is None for s in get(client)["suggestions"])


def test_accepting_marks_the_duplicate_and_saves_the_decision(client, two_matches):
    chosen = get(client)["suggestions"][0]
    assert decide(client, chosen["id"], "accepted").status_code == 200
    defect = get(client)
    assert defect["duplicate_of"] == int(chosen["value"])
    assert defect["status"] == "duplicate"
    assert defect["suggestions"][0]["decision"] == "accepted"
    assert defect["suggestions"][1]["decision"] is None


def test_accepting_does_not_change_the_other_defect(client, two_matches):
    before = get(client, 1), get(client, 2)
    decide(client, two_matches[0], "accepted")
    assert (get(client, 1), get(client, 2)) == before


def test_rejecting_saves_the_decision_but_not_a_duplicate(client, two_matches):
    decide(client, two_matches[0], "rejected")
    defect = get(client)
    assert defect["duplicate_of"] is None
    assert defect["status"] == "new"
    assert defect["suggestions"][0]["decision"] == "rejected"


def test_a_wrong_accept_can_be_undone(client, two_matches):
    decide(client, two_matches[0], "accepted")
    decide(client, two_matches[0], "rejected")
    assert get(client)["duplicate_of"] is None
    assert get(client)["status"] == "new"


def test_rejecting_one_keeps_the_other_accepted(client, two_matches):
    decide(client, two_matches[0], "accepted")
    accepted = get(client)["duplicate_of"]
    decide(client, two_matches[1], "rejected")
    assert get(client)["duplicate_of"] == accepted


def test_a_defect_can_only_be_a_duplicate_of_one(client, two_matches):
    decide(client, two_matches[0], "accepted")
    accepted = get(client)["duplicate_of"]
    response = decide(client, two_matches[1], "accepted")
    assert response.status_code == 409
    assert "Reject that one first" in response.json()["detail"]
    assert get(client)["duplicate_of"] == accepted
    assert get(client)["suggestions"][1]["decision"] is None


def test_an_unsure_answer_cannot_be_accepted(client, two_matches):
    unsure = get(client, 1)["suggestions"][0]
    assert unsure["unsure"] is True
    assert decide(client, unsure["id"], "accepted").status_code == 409


def test_wrong_requests_are_refused(client, two_matches):
    assert decide(client, two_matches[0], "maybe").status_code == 422
    assert decide(client, 999, "accepted").status_code == 404
