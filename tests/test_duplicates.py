"""API tests for duplicate suggestions, with the stand-in model from conftest.py."""

from app.duplicates import split_parts, top_matches


def send(client, *titles):
    text = "title,description\n" + "".join(f"{t}\n" for t in titles)
    assert client.post("/defects/import", files={"file": ("d.csv", text)}).status_code == 201


def suggestions(client, defect_id):
    found = client.get(f"/defects/{defect_id}").json()["suggestions"]
    return [s for s in found if s["type"] == "duplicate"]


def test_a_duplicate_in_different_words_is_found(client):
    send(client, "Crash on checkout button,", "App closes when I press pay,")
    found = suggestions(client, 2)
    assert [s["value"] for s in found] == ["1"]
    assert found[0]["reason"] == "Different words, but a similar meaning."
    assert found[0]["new_part"] == "App closes when I press pay"
    assert found[0]["past_part"] == "Crash on checkout button"


def test_the_reason_names_the_shared_words(client):
    send(client, "Crash on payment,", "Payment crash,")
    reason = suggestions(client, 2)[0]["reason"]
    assert reason.startswith("Shared words:")
    assert "payment" in reason and "crash" in reason


def test_weak_evidence_gives_unsure(client):
    send(client, "Crash on payment,", "Font is too small,")
    found = suggestions(client, 2)
    assert len(found) == 1
    assert found[0]["unsure"] is True
    assert found[0]["value"] is None
    assert "similar enough" in found[0]["reason"]


def test_the_first_defect_has_nothing_to_compare_with(client):
    send(client, "Crash,")
    assert suggestions(client, 1)[0]["unsure"] is True


def test_at_most_three_are_shown_and_never_itself(client):
    send(client, *["Crash on payment,"] * 6)
    values = [s["value"] for s in suggestions(client, 6)]
    assert len(values) == 3
    assert "6" not in values


def test_a_suggestion_does_not_change_the_defect(client):
    send(client, "Crash on payment,", "Payment crash,")
    defect = client.get("/defects/2").json()
    assert defect["duplicate_of"] is None
    assert defect["status"] == "new"


def test_earlier_imports_are_searched_but_not_checked_again(client):
    send(client, "Crash on payment,")
    send(client, "Payment crash,")
    assert [s["value"] for s in suggestions(client, 2)] == ["1"]
    assert len(suggestions(client, 1)) == 1


def test_a_defect_with_only_common_words_is_accepted(client):
    send(client, "It is not,")
    assert suggestions(client, 1)[0]["unsure"] is True


def test_the_page_shows_both_defects_and_the_matching_parts(client):
    send(client, "Slow,It fails. <b>The app closes</b> on pay.", "Checkout,The crash is on pay.")
    page = client.get("/review/2").text
    assert "<mark>The crash is on pay.</mark>" in page
    assert "<mark>&lt;b&gt;The app closes&lt;/b&gt; on pay.</mark>" in page


def test_an_unknown_defect_is_not_found(client):
    for address in ("/defects/99", "/review/99", "/defects/99999999999"):
        assert client.get(address).status_code == 404


def test_weak_scores_are_left_out():
    assert top_matches([0.2, 0.9, 0.5], cutoff=0.5) == [1, 2]


def test_parts_are_the_title_and_whole_sentences():
    defect = {"title": "Crash", "description": "I press pay. Ok. Then it closes; no message appears"}
    assert split_parts(defect) == ["Crash", "I press pay.", "Then it closes", "no message appears"]
