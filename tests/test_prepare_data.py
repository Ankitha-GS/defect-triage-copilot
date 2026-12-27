"""Tests for the data preparation step."""

from app.cleaning import clean_text
from scripts.prepare_data import LEVELS, build_defects, clean_team, split_by_date


def row(defect_id, created="2008-05-01", original="", component="SWT"):
    return {
        "Issue_id": defect_id, "Title": "Crash", "Description": "It crashed",
        "Version": "3.4", "Component": component,
        "Duplicated_issue": original, "Created_time": created + " 10:00:00",
    }


def severity(*values):
    return [{"what": value} for value in values]


def test_emails_and_names_are_removed():
    text = clean_text("Mail ann.lee@example.com, see /home/annlee/log and C:\\Users\\annlee\\x\n@author Ann Lee")
    assert "ann" not in text.lower()
    assert "[email]" in text and "/home/[user]/log" in text


def test_ordinary_text_is_not_changed():
    text = "Crash at Editor.java:42 when I press @Override"
    assert clean_text(text) == text


def test_team_name_has_no_notes():
    assert clean_team("Update  (deprecated - use RT>Equinox>p2)") == "Update"


def test_the_final_severity_is_used():
    defects = build_defects([row("1")], {"1": severity("normal", "critical")})
    assert defects[0]["severity"] == "critical"


def test_feature_requests_and_very_old_defects_are_left_out():
    rows = [row("1"), row("2", created="2003-01-01"), row("3")]
    values = {"1": severity("enhancement"), "2": severity("major"), "3": severity("major")}
    assert [d["id"] for d in build_defects(rows, values)] == ["3"]


def test_duplicates_point_to_the_earliest_report():
    rows = [
        row("1", "2008-01-01", original="2"),  # older report closed in favour of a newer one
        row("2", "2008-02-01"),
        row("3", "2008-03-01", original="2"),
        row("4", "2008-04-01"),
    ]
    defects = build_defects(rows, {i: severity("major") for i in "1234"})
    assert [d["duplicate_of"] for d in defects] == ["", "1", "1", ""]


def test_split_keeps_newer_defects_apart():
    older, newer = split_by_date([{"created_at": "2009-12-31"}, {"created_at": "2010-01-01"}])
    assert older == [{"created_at": "2009-12-31"}]
    assert newer == [{"created_at": "2010-01-01"}]


def test_six_levels_become_four():
    assert LEVELS == {
        "blocker": "critical", "critical": "critical", "major": "high",
        "normal": "medium", "minor": "low", "trivial": "low",
    }
