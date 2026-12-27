"""API tests: the home page, the health check and importing defects."""

from app.main import LARGEST_FILE


def send(client, text):
    return client.post("/defects/import", files={"file": ("defects.csv", text)})


def test_health_check_says_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "local"}


def test_imported_defects_appear(client):
    response = send(client, "title,description\nCrash on pay,It closes\nSlow search,Ten seconds\n")
    assert response.status_code == 201
    assert response.json() == {"imported": 2}
    assert {d["title"] for d in client.get("/defects").json()} == {"Crash on pay", "Slow search"}
    assert "Crash on pay" in client.get("/").text


def test_nothing_is_decided_by_importing(client):
    send(client, "title,severity,team\nCrash,critical,Payments\n")
    defect = client.get("/defects").json()[0]
    assert defect["severity"] is None
    assert defect["team"] is None
    assert defect["duplicate_of"] is None
    assert defect["status"] == "new"


def test_emails_are_removed_before_saving(client):
    send(client, "title,description\nCrash,Ask ann@example.com\n")
    assert client.get("/defects").json()[0]["description"] == "Ask [email]"


def test_a_missing_title_stops_the_whole_import(client):
    response = send(client, "title,description\nCrash,Yes\n,No title here\n")
    assert response.status_code == 400
    assert "Defect 2 has no title" in response.json()["detail"]
    assert client.get("/defects").json() == []


def test_wrong_files_are_refused(client):
    for content in ("", "name\nCrash\n", "title\n", b"\xff\xfe\x00bad", "title\nbad\x00\n"):
        assert send(client, content).status_code == 400, content


def test_a_file_that_is_too_large_is_refused(client):
    assert send(client, "title\n" + "x" * LARGEST_FILE).status_code == 413


def test_html_in_a_defect_is_shown_as_text(client):
    send(client, "title\n<script>alert(1)</script>\n")
    assert "<script>alert(1)" not in client.get("/").text


def test_every_page_finds_its_style_and_font(client):
    assert 'href="/static/style.css"' in client.get("/").text
    for file in ("style.css", "space-grotesk.woff2"):
        assert client.get(f"/static/{file}").status_code == 200
