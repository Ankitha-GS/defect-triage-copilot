"""API tests for the weekly report, using the shop defects from test_similar.py."""

from datetime import date, timedelta

from app import database
from app.report import start_of_week
from tests.test_similar import decide, shop  # noqa: F401  (shop is a fixture)


def totals(client):
    return {t["type"]: t for t in client.get("/report").json()["totals"]}


def test_an_empty_week_has_no_share(client):
    assert totals(client)["team"]["share"] is None
    assert "No decisions yet" in client.get("/weekly-report").text


def test_the_share_accepted_is_counted_for_each_type(shop):  # noqa: F811
    shop.post("/defects", json={"title": "Crash again"})
    decide(shop, "severity", "accepted")
    decide(shop, "severity", "corrected", "critical", defect_id=6)
    decide(shop, "team", "accepted")
    assert totals(shop)["severity"]["share"] == 0.5
    assert totals(shop)["team"]["share"] == 1.0
    assert totals(shop)["duplicate"]["decided"] == 0


def test_unsure_is_counted_apart(shop):  # noqa: F811
    shop.post("/defects", json={"title": "Zebra"})
    decide(shop, "severity", "corrected", "low", defect_id=6)
    assert totals(shop)["severity"]["decided"] == 0
    assert totals(shop)["severity"]["unsure"] == 1


def test_mistakes_on_critical_defects_are_listed_one_by_one(shop):  # noqa: F811
    decide(shop, "team", "accepted")
    decide(shop, "severity", "corrected", "critical")
    mistakes = shop.get("/report").json()["critical_mistakes"]
    assert [(m["defect_id"], m["value"], m["final_value"]) for m in mistakes] == [(5, "high", "critical")]


def test_a_mistake_on_a_less_serious_defect_is_not_in_that_list(shop):  # noqa: F811
    decide(shop, "severity", "corrected", "low")
    assert shop.get("/report").json()["critical_mistakes"] == []


def test_the_copilot_learns_from_a_correction_after_it_is_checked(shop):  # noqa: F811
    decide(shop, "severity", "corrected", "critical")
    [waiting] = shop.get("/report").json()["to_review"]
    assert shop.post(f"/decisions/{waiting['id']}/review").status_code == 200
    assert shop.get("/report").json()["to_review"] == []
    with database.connect() as db:
        assert database.defects_to_compare(db)[-1]["severity"] == "critical"


def test_changing_a_checked_correction_needs_a_new_check(shop):  # noqa: F811
    decide(shop, "severity", "corrected", "critical")
    [waiting] = shop.get("/report").json()["to_review"]
    shop.post(f"/decisions/{waiting['id']}/review")
    decide(shop, "severity", "corrected", "low")
    assert len(shop.get("/report").json()["to_review"]) == 1


def test_only_corrections_can_be_checked(shop):  # noqa: F811
    decide(shop, "team", "accepted")
    assert shop.post("/decisions/1/review").status_code == 404
    assert shop.post("/decisions/99/review").status_code == 404


def test_each_week_has_its_own_report(shop):  # noqa: F811
    decide(shop, "team", "accepted")
    last_week = date.today() - timedelta(days=7)
    assert shop.get(f"/report?day={last_week}").json()["totals"][2]["decided"] == 0
    assert shop.get(f"/report?day={date.today() + timedelta(days=7)}").status_code == 400


def test_a_week_starts_on_monday():
    assert start_of_week(date(2026, 12, 27)) == date(2026, 12, 21)
    assert start_of_week(date(2026, 12, 21)) == date(2026, 12, 21)
