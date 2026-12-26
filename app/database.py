"""Everything that talks to the PostgreSQL database."""

import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

SCHEMA = Path(__file__).with_name("schema.sql")


def connect():
    """Open the database. Its address, with the password, stays in the environment."""
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def create_tables():
    """Create the tables if they do not exist yet."""
    with connect() as db:
        db.execute(SCHEMA.read_text())


def add_defects(defects):
    """Save new defects. All are saved, or none if something fails."""
    with connect() as db, db.cursor() as cursor:
        cursor.executemany(
            """INSERT INTO defects (title, description, app_version, device, steps)
               VALUES (%(title)s, %(description)s, %(app_version)s, %(device)s, %(steps)s)""",
            defects,
        )


def list_defects():
    """Return the newest defects first."""
    with connect() as db:
        return db.execute("SELECT * FROM defects ORDER BY id DESC LIMIT 200").fetchall()
