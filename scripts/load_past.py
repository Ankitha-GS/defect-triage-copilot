"""Load past defects with known answers, so the copilot has something to compare with.

It loads two kinds: public Eclipse defects from before 2010, leaving out any with
a possible person's name, and made-up shop defects for the demo.

Run it with:  python -m scripts.load_past
To load only the 30 made-up ones, which takes seconds, add:  --made-up-only
To delete every defect in the database first, add:  --start-fresh
"""

import csv
import sys
from pathlib import Path

import numpy as np

from app import database
from app.meaning_search import get_meaning_search
from scripts.evaluate import load, load_numbers
from scripts.find_names import possible_names

MADE_UP = Path("samples/made_up_past_defects.csv")


def eclipse_defects():
    """The older Eclipse defects without possible names, and their numbers."""
    older, newer = load("older"), load("newer")
    numbers = load_numbers(older + newer)
    for defect, row in zip(older, numbers):  # stops before the newer, test-only defects
        if not possible_names(f"{defect['title']}\n{defect['description']}"):
            yield {**defect, "source": f"Eclipse {defect['id']}"}, row


def made_up_defects():
    with MADE_UP.open(encoding="utf-8", newline="") as file:
        defects = list(csv.DictReader(file))
    for defect, row in zip(defects, get_meaning_search().numbers(defects)):
        yield {**defect, "source": "Made up", "app_version": "", "created_at": "2026-01-01"}, row


def save(db, defects):
    """Copy the defects into the database, and return how many there were."""
    columns = "title, description, app_version, severity, team, status, source, meaning, created_at"
    amount = 0
    with db.cursor() as cursor, cursor.copy(f"COPY defects ({columns}) FROM STDIN") as copy:
        for defect, numbers in defects:
            copy.write_row((
                defect["title"], defect["description"], defect["app_version"],
                defect["severity"], defect["team"], "past", defect["source"],
                np.asarray(numbers, dtype=np.float32).tobytes(), defect["created_at"],
            ))
            amount += 1
    return amount


def main():
    database.create_tables()
    with database.connect() as db:
        if "--start-fresh" in sys.argv:
            db.execute("TRUNCATE defects RESTART IDENTITY CASCADE")
        if db.execute("SELECT count(*) AS amount FROM defects").fetchone()["amount"]:
            sys.exit("The database already has defects. Add --start-fresh to delete them all first.")
        if "--made-up-only" not in sys.argv:
            print("Eclipse defects loaded:", save(db, eclipse_defects()))
        print("Made-up defects loaded:", save(db, made_up_defects()))


if __name__ == "__main__":
    main()
