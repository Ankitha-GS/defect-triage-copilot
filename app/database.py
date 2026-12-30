"""Everything that talks to the PostgreSQL database."""

import os  # read settings kept outside the code, such as the database address
from functools import lru_cache  # remembers a function's answer, so it is not worked out again
from pathlib import Path  # work with file and folder paths

import numpy as np  # work with many numbers at once
import psycopg  # lets Python talk to PostgreSQL
from psycopg.rows import dict_row  # gives each row back with column names, such as row['title']

from app.suggestions import Past  # our code that keeps the past defects ready for comparing

SCHEMA = Path(__file__).with_name("schema.sql")  # the file with our tables, in the same folder as this file

# Every column except the model's numbers, which people have no use for.
DEFECT = """id, title, description, app_version, device, steps,
            severity, team, duplicate_of, status, source, created_at"""


# FUNCTION connect: opens the database. Everything that needs the database starts here.
def connect():
    """Open the database. Its address, with the password, stays in the environment.

    Used with "with": everything is saved at the end, or nothing if it fails.
    """
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)  # open it; each row comes back with column names


# FUNCTION create_tables: makes the tables when the app starts.
def create_tables():
    """Create the tables if they do not exist yet."""
    with connect() as db:  # open the database
        db.execute(SCHEMA.read_text())  # run every instruction in schema.sql


# FUNCTION add_defects: saves new defects and gives back their ids.
def add_defects(db, defects):
    """Save new defects and return their ids."""
    return [  # make a list of the new ids
        db.execute(  # run one instruction for each defect
            """INSERT INTO defects (title, description, app_version, device, steps)
               VALUES (%(title)s, %(description)s, %(app_version)s, %(device)s, %(steps)s)
               RETURNING id""",
            defect,  # the values that fill the %(...)s places safely
        ).fetchone()["id"]  # take the id that the database gave it
        for defect in defects  # do this for every defect in the list
    ]  # end of the list


# FUNCTION list_defects: gives the list shown on the home page.
def list_defects(team=None):
    """Return the newest defects first, for one team or for all. Past defects are left out."""
    with connect() as db:  # open the database
        # The query: take defects that are not 'past', for one team or all, newest first, at most 200.
        # It also counts how many sure duplicate suggestions each one has.
        return db.execute(
            f"""SELECT {DEFECT},
                  (SELECT count(*) FROM suggestions s WHERE s.defect_id = defects.id
                   AND s.type = 'duplicate' AND NOT s.unsure) AS possible_duplicates
                FROM defects
                WHERE status <> 'past' AND (%(team)s::text IS NULL OR team = %(team)s)
                ORDER BY id DESC LIMIT 200""",
            {"team": team},  # the team to show, or None for all
        ).fetchall()  # give back every row found


# FUNCTION get_defect: gives everything the review page needs about one defect.
def get_defect(defect_id):
    """Return one defect with its suggestions, or None."""
    with connect() as db:  # open the database
        defect = db.execute(f"SELECT {DEFECT} FROM defects WHERE id = %s", [defect_id]).fetchone()  # find the defect with this id
        if defect:  # only if it exists
            # The query: its suggestions with any decision already made.
            # Duplicates come first, then the highest score.
            defect["suggestions"] = db.execute(
                """SELECT s.*, d.action AS decision FROM suggestions s
                   LEFT JOIN decisions d ON d.suggestion_id = s.id
                   WHERE s.defect_id = %s
                   ORDER BY s.type = 'duplicate' DESC, s.score DESC, s.id""",
                [defect_id],  # the id that fills the %s place
            ).fetchall()  # give back every row found
            for suggestion in defect["suggestions"]:  # go through its suggestions one by one
                if suggestion["type"] == "duplicate" and not suggestion["unsure"]:  # is it a duplicate suggestion we are sure of?
                    suggestion["match"] = db.execute(
                        f"SELECT {DEFECT} FROM defects WHERE id = %s", [int(suggestion["value"])]  # look up the other defect, so both can be shown side by side
                    ).fetchone()  # there is only one
                # The query: the similar defects behind the suggestion, in the order they were saved.
                suggestion["similar"] = db.execute(
                    f"SELECT {DEFECT} FROM defects WHERE id = ANY(%s) ORDER BY array_position(%s, id)",
                    [suggestion["evidence"], suggestion["evidence"]],  # the ids of the similar defects, used twice in the query
                ).fetchall()  # give back every row found
        return defect  # give back the defect with everything added, or None


# FUNCTION list_teams: gives the team names to choose from.
def list_teams(db):
    """Every team that has handled a defect."""
    rows = db.execute("SELECT DISTINCT team FROM defects WHERE team IS NOT NULL ORDER BY team")  # each team name once, in alphabetical order
    return [row["team"] for row in rows]  # keep only the names


# FUNCTION add_details: fills in missing details later, such as the app version.
def add_details(db, defect_id, details):
    """Save the details that were given. Details left empty are not changed."""
    db.execute(  # run one instruction
        # The query: use the new value if one was given; if it is empty, keep the old one.
        """UPDATE defects SET
             app_version = COALESCE(NULLIF(%(app_version)s, ''), app_version),
             device = COALESCE(NULLIF(%(device)s, ''), device),
             steps = COALESCE(NULLIF(%(steps)s, ''), steps)
           WHERE id = %(id)s""",
        {**details, "id": defect_id},  # the details, plus the id of the defect
    )


# FUNCTION get_suggestion: gives one suggestion, or None.
def get_suggestion(db, suggestion_id):
    return db.execute("SELECT * FROM suggestions WHERE id = %s", [suggestion_id]).fetchone()  # find it by its id, or give None


# FUNCTION defects_to_compare: gives the newer reports, so a new one can be compared with them too.
def defects_to_compare(db):
    """Return every defect that is not a past one, in order of reporting.

    Severity and team are only included when the copilot may learn from them:
    after somebody has reviewed the decision.
    """
    # The query: 'learn' lists the types (severity, team) whose decision was reviewed.
    # The severity or team is given only if it is in that list; otherwise it stays empty.
    rows = db.execute(
        """SELECT id, title, description, meaning,
             CASE WHEN 'severity' = ANY(learn) THEN severity END AS severity,
             CASE WHEN 'team' = ANY(learn) THEN team END AS team
           FROM (SELECT *, ARRAY(SELECT s.type FROM suggestions s
                                 JOIN decisions d ON d.suggestion_id = s.id
                                 WHERE s.defect_id = defects.id AND d.reviewed) AS learn
                 FROM defects WHERE status <> 'past') AS checked
           ORDER BY id"""
    ).fetchall()  # give back every row found
    return [with_numbers(row) for row in rows]  # turn each row's bytes into numbers


# FUNCTION get_past: gives the past defects, reading them again only when they changed.
def get_past(db):
    """Return the past defects. They are read again only if they have changed."""
    version = db.execute(  # ask two quick questions: how many, and what is the highest id
        "SELECT count(*) AS amount, max(id) AS newest FROM defects WHERE status = 'past'"
    ).fetchone()  # there is only one row
    return read_past(version["amount"], version["newest"])  # same answers as last time? then the kept copy is used


# FUNCTION read_past: does the slow reading for get_past.
@lru_cache(maxsize=1)  # keep only the latest result in memory
def read_past(amount, newest):
    """Read and prepare the past defects, then keep them, because there are thousands."""
    with connect() as db:  # open the database
        rows = db.execute(  # read the past defects
            """SELECT id, title, description, meaning, severity, team
               FROM defects WHERE status = 'past' ORDER BY id"""
        )
        return Past([with_numbers(row) for row in rows])  # prepare them for comparing, and keep them


# FUNCTION with_numbers: makes the stored numbers usable again.
def with_numbers(defect):
    """Turn the stored bytes back into the model's numbers."""
    meaning = defect.pop("meaning")  # take the bytes out of the row
    defect["numbers"] = np.frombuffer(meaning, dtype=np.float32) if meaning else None  # bytes become 384 numbers; None if not worked out yet
    return defect  # give the row back with its numbers


# FUNCTION save_suggestions: saves the model's numbers and all suggestions.
def save_suggestions(db, checked_defects, suggestions):
    with db.cursor() as cursor:  # open a tool for running instructions
        cursor.executemany(  # run the same instruction for many rows
            "UPDATE defects SET meaning = %s WHERE id = %s",  # store the model's numbers with the defect
            [(d["numbers"].tobytes(), d["id"]) for d in checked_defects],  # numbers become bytes, for each checked defect
        )  # end of the first instruction
        cursor.executemany(  # run the same instruction for many rows
            """INSERT INTO suggestions
                 (defect_id, type, value, score, unsure, reason, new_part, past_part, evidence)
               VALUES (%(defect_id)s, %(type)s, %(value)s, %(score)s, %(unsure)s,
                       %(reason)s, %(new_part)s, %(past_part)s, %(evidence)s)""",
            suggestions,  # one row for each suggestion
        )  # end of the second instruction
