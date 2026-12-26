"""API tests: a tester reports a defect and is asked for missing details."""


def report(client, **answers):
    return client.post("/defects", json={"title": "App closes when I press pay", **answers})


def test_the_tester_is_asked_for_version_device_and_steps(client):
    response = report(client)
    assert response.status_code == 201
    assert list(response.json()["questions"]) == ["app_version", "device", "steps"]


def test_only_missing_details_are_asked_for(client):
    response = report(client, app_version="2.4.1", steps="Press pay")
    assert list(response.json()["questions"]) == ["device"]


def test_a_complete_report_has_no_questions(client):
    response = report(client, app_version="2.4.1", device="Pixel 8", steps="Press pay")
    assert response.json()["questions"] == {}


def test_an_answer_of_only_spaces_is_still_missing(client):
    assert "device" in report(client, device="   ").json()["questions"]


def test_added_details_are_saved_and_earlier_ones_are_kept(client):
    defect_id = report(client, app_version="2.4.1").json()["id"]
    response = client.patch(f"/defects/{defect_id}", json={"device": "Pixel 8"})
    assert list(response.json()["questions"]) == ["steps"]
    defect = client.get(f"/defects/{defect_id}").json()
    assert defect["device"] == "Pixel 8"
    assert defect["app_version"] == "2.4.1"


def test_a_reported_defect_is_checked_for_duplicates(client):
    report(client, title="Crash on checkout button")
    defect_id = report(client).json()["id"]
    assert client.get(f"/defects/{defect_id}").json()["suggestions"][0]["value"] == "1"


def test_personal_details_are_removed_from_every_answer(client):
    defect_id = report(client, description="ann@example.com", steps="Ask bob@example.com").json()["id"]
    client.patch(f"/defects/{defect_id}", json={"device": "eve@example.com"})
    assert "@example.com" not in client.get(f"/defects/{defect_id}").text


def test_wrong_reports_are_refused(client):
    assert report(client, title="  ").status_code == 400
    assert report(client, title="x" * 301).status_code == 422
    assert client.patch("/defects/99", json={"device": "Pixel 8"}).status_code == 404
    assert client.get("/defects").json() == []


def test_the_pages_open_and_show_the_questions(client):
    assert client.get("/report-a-defect").status_code == 200
    report(client)
    assert "Which device were you using?" in client.get("/review/1").text
