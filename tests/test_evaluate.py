"""Tests for keyword search and for the way we measure accuracy."""

from app.duplicates import top_matches
from app.keyword_search import KeywordSearch
from scripts.evaluate import evaluate


def defect(defect_id, title, duplicate_of="", severity="normal"):
    return {
        "id": defect_id, "title": title, "description": "",
        "duplicate_of": duplicate_of, "severity": severity,
    }


OLDER = [
    defect("1", "crash on payment button"),
    defect("2", "toolbar icon missing"),
    defect("3", "slow search results"),
    defect("4", "font too small"),
]


def test_shared_words_score_highest():
    search = KeywordSearch(OLDER)
    scores = search.scores([defect("9", "payment crash")], OLDER)[0]
    assert top_matches(scores, 1) == [0]


def test_no_shared_words_scores_zero():
    search = KeywordSearch(OLDER)
    assert search.scores([defect("9", "zebra")], OLDER).max() == 0


def test_evaluate_counts_found_and_missed_duplicates():
    newer = [
        defect("5", "payment crash", duplicate_of="1"),
        defect("6", "zebra", duplicate_of="4", severity="critical"),
    ]
    result = evaluate(OLDER, newer, KeywordSearch(OLDER).scores)
    assert result["recall"] == 0.5
    assert result["precision"] == 1 / 6
    assert [d["id"] for d in result["missed_critical"]] == ["6"]


def test_a_defect_never_matches_itself_or_later_ones():
    newer = [defect("5", "zebra stripes"), defect("6", "zebra stripes", duplicate_of="5")]
    search = KeywordSearch(OLDER + newer)
    result = evaluate(OLDER, newer, search.scores)
    assert result["duplicates"] == 1
    assert result["recall"] == 1.0
    assert result["precision"] == 1 / 6


def test_a_high_cutoff_means_unsure():
    newer = [defect("5", "payment crash", duplicate_of="1")]
    result = evaluate(OLDER, newer, KeywordSearch(OLDER).scores, cutoff=0.99)
    assert result["unsure"] == 1.0
    assert result["recall"] == 0.0
    assert result["precision"] == 0.0
