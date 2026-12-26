"""Everything that talks to the PostgreSQL database."""

import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import psycopg
from psycopg.rows import dict_row

SCHEMA = Path(__file__).with_name("schema.sql")

# Every column except the model's numbers, which people have no use for.
DEFECT = """id, title, description, app_version, device, steps,
            severity, team, duplicate_of, status, source, created_at"""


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


def list_defects(team=None):
    """Return the newest defects first, for one team or for all. Past defects are left out."""
    with connect() as db:
        return db.execute(
            f"""SELECT {DEFECT},
                  (SELECT count(*) FROM suggestions s WHERE s.defect_id = defects.id
                   AND s.type = 'duplicate' AND NOT s.unsure) AS possible_duplicates
                FROM defects
                WHERE status <> 'past' AND (%(team)s::text IS NULL OR team = %(team)s)
                ORDER BY id DESC LIMIT 200""",
            {"team": team},
        ).fetchall()


def get_defect(defect_id):
    """Return one defect with its suggestions, or None."""
    with connect() as db:
        defect = db.execute(f"SELECT {DEFECT} FROM defects WHERE id = %s", [defect_id]).fetchone()
        if defect:
            defect["suggestions"] = db.execute(
                """SELECT s.*, d.action AS decision FROM suggestions s
                   LEFT JOIN decisions d ON d.suggestion_id = s.id
                   WHERE s.defect_id = %s
                   ORDER BY s.type = 'duplicate' DESC, s.score DESC, s.id""",
                [defect_id],
            ).fetchall()
            for suggestion in defect["suggestions"]:
                if suggestion["type"] == "duplicate" and not suggestion["unsure"]:
                    suggestion["match"] = db.execute(
                        f"SELECT {DEFECT} FROM defects WHERE id = %s", [int(suggestion["value"])]
                    ).fetchone()
                suggestion["similar"] = db.execute(
                    f"SELECT {DEFECT} FROM defects WHERE id = ANY(%s) ORDER BY array_position(%s, id)",
                    [suggestion["evidence"], suggestion["evidence"]],
                ).fetchall()
        return defect


def list_teams(db):
    """Every team that has handled a defect."""
    rows = db.execute("SELECT DISTINCT team FROM defects WHERE team IS NOT NULL ORDER BY team")
    return [row["team"] for row in rows]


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
    """Return every defect in order of reporting, with its numbers if it has been checked.

    Severity and team are only included when the copilot may learn from them:
    for past defects, and for decisions that somebody has reviewed.
    """
    version = db.execute(
        "SELECT count(*) AS amount, max(id) AS newest FROM defects WHERE status = 'past'"
    ).fetchone()
    others = db.execute(
        """SELECT id, title, description, meaning,
             CASE WHEN 'severity' = ANY(learn) THEN severity END AS severity,
             CASE WHEN 'team' = ANY(learn) THEN team END AS team
           FROM (SELECT *, ARRAY(SELECT s.type FROM suggestions s
                                 JOIN decisions d ON d.suggestion_id = s.id
                                 WHERE s.defect_id = defects.id AND d.reviewed) AS learn
                 FROM defects WHERE status <> 'past') AS checked
           ORDER BY id"""
    ).fetchall()
    defects = past_defects(version["amount"], version["newest"]) + [with_numbers(d) for d in others]
    return sorted(defects, key=lambda d: d["id"])


@lru_cache(maxsize=1)
def past_defects(amount, newest):
    """Read the past defects once and keep them, because there are thousands.

    They are read again only if their amount or newest id changes.
    """
    with connect() as db:
        rows = db.execute(
            "SELECT id, title, description, meaning, severity, team FROM defects WHERE status = 'past'"
        )
        return [with_numbers(row) for row in rows]


def with_numbers(defect):
    """Turn the stored bytes back into the model's numbers."""
    meaning = defect.pop("meaning")
    defect["numbers"] = np.frombuffer(meaning, dtype=np.float32) if meaning else None
    return defect


def save_suggestions(db, checked_defects, suggestions):
    with db.cursor() as cursor:
        cursor.executemany(
            "UPDATE defects SET meaning = %s WHERE id = %s",
            [(d["numbers"].tobytes(), d["id"]) for d in checked_defects],
        )
        cursor.executemany(
            """INSERT INTO suggestions
                 (defect_id, type, value, score, unsure, reason, new_part, past_part, evidence)
               VALUES (%(defect_id)s, %(type)s, %(value)s, %(score)s, %(unsure)s,
                       %(reason)s, %(new_part)s, %(past_part)s, %(evidence)s)""",
            suggestions,
        )
