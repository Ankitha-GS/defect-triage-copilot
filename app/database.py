"""Everything that talks to the PostgreSQL database."""

import os
from pathlib import Path

import numpy as np
import psycopg
from psycopg.rows import dict_row

SCHEMA = Path(__file__).with_name("schema.sql")

# Every column except the model's numbers, which people have no use for.
DEFECT = """id, title, description, app_version, device, steps,
            severity, team, duplicate_of, status, created_at"""


def connect():
    """Open the database. Its address, with the password, stays in the environment.

    Used with "with": everything is saved at the end, or nothing if it fails.
    """
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def create_tables():
    """Create the tables if they do not exist yet."""
    with connect() as db:
        db.execute(SCHEMA.read_text())


def add_defects(db, defects):
    """Save new defects and return their ids."""
    return [
        db.execute(
            """INSERT INTO defects (title, description, app_version, device, steps)
               VALUES (%(title)s, %(description)s, %(app_version)s, %(device)s, %(steps)s)
               RETURNING id""",
            defect,
        ).fetchone()["id"]
        for defect in defects
    ]


def list_defects():
    """Return the newest defects first, with how many duplicates were suggested."""
    with connect() as db:
        return db.execute(
            f"""SELECT {DEFECT},
                  (SELECT count(*) FROM suggestions s WHERE s.defect_id = defects.id
                   AND s.type = 'duplicate' AND NOT s.unsure) AS possible_duplicates
                FROM defects ORDER BY id DESC LIMIT 200"""
        ).fetchall()


def get_defect(defect_id):
    """Return one defect with its suggestions, or None."""
    with connect() as db:
        defect = db.execute(f"SELECT {DEFECT} FROM defects WHERE id = %s", [defect_id]).fetchone()
        if defect:
            defect["suggestions"] = db.execute(
                """SELECT s.*, d.action AS decision FROM suggestions s
                   LEFT JOIN decisions d ON d.suggestion_id = s.id
                   WHERE s.defect_id = %s ORDER BY s.score DESC, s.id""",
                [defect_id],
            ).fetchall()
            for suggestion in defect["suggestions"]:
                if suggestion["type"] == "duplicate" and not suggestion["unsure"]:
                    suggestion["match"] = db.execute(
                        f"SELECT {DEFECT} FROM defects WHERE id = %s", [int(suggestion["value"])]
                    ).fetchone()
        return defect


def add_details(db, defect_id, details):
    """Save the details that were given. Details left empty are not changed."""
    db.execute(
        """UPDATE defects SET
             app_version = COALESCE(NULLIF(%(app_version)s, ''), app_version),
             device = COALESCE(NULLIF(%(device)s, ''), device),
             steps = COALESCE(NULLIF(%(steps)s, ''), steps)
           WHERE id = %(id)s""",
        {**details, "id": defect_id},
    )


def get_suggestion(db, suggestion_id):
    return db.execute("SELECT * FROM suggestions WHERE id = %s", [suggestion_id]).fetchone()


def defects_to_compare(db):
    """Return every defect in order, with its numbers if it has been checked."""
    defects = db.execute("SELECT id, title, description, meaning FROM defects ORDER BY id").fetchall()
    for defect in defects:
        meaning = defect.pop("meaning")
        defect["numbers"] = np.frombuffer(meaning, dtype=np.float32) if meaning else None
    return defects


def save_suggestions(db, checked_defects, suggestions):
    with db.cursor() as cursor:
        cursor.executemany(
            "UPDATE defects SET meaning = %s WHERE id = %s",
            [(d["numbers"].tobytes(), d["id"]) for d in checked_defects],
        )
        cursor.executemany(
            """INSERT INTO suggestions
                 (defect_id, type, value, score, unsure, reason, new_part, past_part)
               VALUES (%(defect_id)s, %(type)s, %(value)s, %(score)s, %(unsure)s,
                       %(reason)s, %(new_part)s, %(past_part)s)""",
            suggestions,
        )
