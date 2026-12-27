"""End-to-end test: the whole triage journey, in a real browser.

It needs the app running on this computer with the made-up past defects loaded.
"""

import os

import pytest
from playwright.sync_api import expect, sync_playwright

ADDRESS = os.environ.get("APP_ADDRESS", "http://localhost:8000")


@pytest.fixture
def page():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.set_default_timeout(60_000)
        yield page
        browser.close()


def test_from_report_to_weekly_report(page):
    # A tester reports a defect and is asked for the missing details.
    page.goto(ADDRESS)
    page.get_by_role("link", name="Report a defect").click()
    page.get_by_label("What went wrong?").fill("App closes when I press pay")
    page.get_by_role("button", name="Send").click()
    page.get_by_label("Which version of the app were you using?").fill("2.4.1")
    page.get_by_label("Which device were you using?").fill("Pixel 8")
    page.get_by_label("What steps repeat the problem?").fill("Add an item, then press pay")
    page.get_by_role("button", name="Save details").click()
    expect(page.locator("#step-details summary")).to_contain_text("Complete")
    review = page.url
    defect_id = review.rsplit("/", 1)[1]

    # Nothing is decided yet.
    page.goto(ADDRESS)
    row = page.get_by_role("row").filter(has=page.get_by_role("cell", name=defect_id, exact=True))
    expect(row).to_contain_text("New")
    expect(row.get_by_text("To decide")).to_have_count(2)

    # The triage lead follows the steps. Each one opens when the one before it is finished.
    page.goto(review)
    page.get_by_role("button", name="Same problem").first.click()
    expect(page.locator("#step-duplicates summary")).to_contain_text("Duplicate of")

    expect(page.locator("#step-severity summary").first).to_contain_text("Suggested: high")
    page.get_by_label("Severity").select_option("critical")
    page.get_by_role("button", name="Confirm severity").click()
    expect(page.locator("#step-severity summary").first).to_contain_text("critical")

    expect(page.locator("#step-team summary").first).to_contain_text("Suggested: Payments")
    page.get_by_role("button", name="Confirm team").click()
    expect(page.get_by_text("All decided.")).to_be_visible()

    # The Payments team can now see the defect.
    page.goto(f"{ADDRESS}/?team=Payments")
    expect(page.get_by_role("cell", name=defect_id, exact=True)).to_be_visible()

    # The weekly report lists the mistake on a critical defect.
    page.get_by_role("link", name="Weekly report").click()
    mistakes = page.get_by_role("row").filter(has_text=f"{defect_id}: App closes when I press pay")
    expect(mistakes).to_contain_text("high")
    expect(mistakes).to_contain_text("critical")


def test_importing_a_file(page):
    page.goto(ADDRESS)
    page.get_by_text("Import a file").click()
    page.get_by_label("Import defects from a CSV file").set_input_files("samples/defects.csv")
    with page.expect_navigation():
        page.get_by_role("button", name="Import", exact=True).click()
    expect(page.get_by_role("link", name="Crash on checkout button").first).to_be_visible()


def test_a_wrong_file_shows_the_reason(page):
    page.goto(ADDRESS)
    wrong = {"name": "wrong.csv", "mimeType": "text/csv", "buffer": b"name\nCrash\n"}
    page.get_by_text("Import a file").click()
    page.get_by_label("Import defects from a CSV file").set_input_files(wrong)
    page.get_by_role("button", name="Import", exact=True).click()
    expect(page.get_by_text("The file needs a column called 'title'.")).to_be_visible()
