"""Load past defects with known answers, so the copilot has something to compare with.

It loads two kinds: public Eclipse defects from before 2010, leaving out any with
a possible person's name, and made-up shop defects for the demo.

Run it with:  python -m scripts.load_past
To load only the 30 made-up ones, which takes seconds, add:  --made-up-only
To delete every defect in the database first, add:  --start-fresh
"""

import csv  # read CSV files (tables)
import sys  # read the words typed after the command, and stop the program
from pathlib import Path  # work with file and folder paths

import numpy as np  # work with many numbers at once

from app import database  # our code that talks to the database
from app.meaning_search import get_meaning_search  # our language model
from scripts.evaluate import load, load_numbers  # read the prepared defects and their numbers
from scripts.find_names import possible_names  # our check for people's names

MADE_UP = Path("samples/made_up_past_defects.csv")  # the 30 defects we made up for the demo


# FUNCTION eclipse_defects: gives the real past defects, one at a time, leaving out any with a possible name.
def eclipse_defects():
    """The older Eclipse defects without possible names, and their numbers."""
    older, newer = load("older"), load("newer")  # read both lists of prepared defects
    numbers = load_numbers(older + newer)  # the language model's numbers for every defect
    for defect, row in zip(older, numbers):  # stops before the newer, test-only defects
        if not possible_names(f"{defect['title']}\n{defect['description']}"):  # only if no possible name was found
            yield {**defect, "source": f"Eclipse {defect['id']}"}, row  # hand over the defect, marked as coming from Eclipse


# FUNCTION made_up_defects: gives the 30 made-up shop defects, one at a time.
def made_up_defects():
    with MADE_UP.open(encoding="utf-8", newline="") as file:  # open the file
        defects = list(csv.DictReader(file))  # read every row into a list
    for defect, row in zip(defects, get_meaning_search().numbers(defects)):  # get the model's numbers for each one
        yield {**defect, "source": "Made up", "app_version": "", "created_at": "2026-01-01"}, row  # hand over the defect, marked as made up


# FUNCTION save: puts the defects into the database.
def save(db, defects):
    """Copy the defects into the database, and return how many there were."""
    columns = "title, description, app_version, severity, team, status, source, meaning, created_at"  # the database columns we will fill
    amount = 0  # start counting at zero
    with db.cursor() as cursor, cursor.copy(f"COPY defects ({columns}) FROM STDIN") as copy:  # open a fast way to add many rows
        for defect, numbers in defects:  # go through the defects one by one
            copy.write_row((  # add one row
                defect["title"], defect["description"], defect["app_version"],  # what the defect is
                defect["severity"], defect["team"], "past", defect["source"],  # its known answers, and the mark 'past'
                np.asarray(numbers, dtype=np.float32).tobytes(), defect["created_at"],  # the numbers, stored as bytes, and the date
            ))  # end of the row
            amount += 1  # count it
    return amount  # give back how many were added


# FUNCTION main: prepares the database, then adds both kinds of past defects.
def main():
    database.create_tables()  # make the tables if they do not exist
    with database.connect() as db:  # open the database; all is saved at the end, or nothing
        if "--start-fresh" in sys.argv:  # did the user ask to start fresh?
            db.execute("TRUNCATE defects RESTART IDENTITY CASCADE")  # delete every defect and start numbering at 1
        if db.execute("SELECT count(*) AS amount FROM defects").fetchone()["amount"]:  # are there already defects in the database?
            sys.exit("The database already has defects. Add --start-fresh to delete them all first.")  # stop, so we never mix or delete by accident
        if "--made-up-only" not in sys.argv:  # unless only the made-up ones were asked for...
            print("Eclipse defects loaded:", save(db, eclipse_defects()))  # ...add the Eclipse defects and show how many
        print("Made-up defects loaded:", save(db, made_up_defects()))  # add the made-up defects and show how many


if __name__ == "__main__":  # when this file is run directly...
    main()  # ...start here
