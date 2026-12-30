"""Shared set-up: gives each API test an empty database of its own."""

import os  # read and set settings of the computer

import numpy as np  # work with many numbers at once
import psycopg  # lets Python talk to PostgreSQL
import pytest  # the tool that runs our tests

# The local database server from compose.yaml. Tests never touch the live database.
SERVER = "postgresql://triage:local-only@localhost:5432"  # address of the practice database on our own computer
os.environ["DATABASE_URL"] = f"{SERVER}/triage_test"  # make the app use the test database, not the real one

# These come after the address is set, so the app can only ever see the test database.
# 'noqa: E402' tells code checkers that this order is on purpose.
from fastapi.testclient import TestClient  # noqa: E402

from app import database, main  # noqa: E402
from app.meaning_search import MeaningSearch  # noqa: E402


class StandInModel:
    """Replaces the language model, so tests are fast and need no download.

    It knows three topics. Texts on the same topic get the same numbers.
    """

    TOPICS = (("crash", "closes"), ("slow", "seconds"), ("font", "colour"))  # three topics, and the words that show each one

    # FUNCTION embed: turns each text into 4 numbers: one for each topic, and a small extra one.
    def embed(self, texts, batch_size):  # same name as in the real model, so the app cannot tell the difference
        for text in texts:  # go through the texts one by one
            row = np.array([any(w in text.lower() for w in words) for words in self.TOPICS] + [0.01])  # for each topic: does the text contain one of its words?
            yield row.astype(float)  # give back the numbers for this text


# FUNCTION test_database: makes sure a separate database for tests exists.
@pytest.fixture(scope="session")  # do this once for the whole test run
def test_database():
    """Create the test database the first time it is needed."""
    with psycopg.connect(f"{SERVER}/triage", autocommit=True) as db:  # open the practice database server
        if not db.execute("SELECT 1 FROM pg_database WHERE datname = 'triage_test'").fetchone():  # is the test database missing?
            db.execute("CREATE DATABASE triage_test")  # then make it


# FUNCTION client: gives a test its own clean copy of the app to send requests to.
@pytest.fixture  # do this again for every test that asks for it
def client(test_database, monkeypatch):
    monkeypatch.setattr(main, "get_meaning_search", lambda: MeaningSearch(StandInModel()))  # use the stand-in model instead of the real one
    monkeypatch.setattr(main, "get_ready", lambda: None)  # tests load past defects themselves
    with TestClient(main.app) as test_client:  # start the app in test mode
        with database.connect() as db:  # open the test database
            db.execute("TRUNCATE defects RESTART IDENTITY CASCADE")  # empty all tables, so each test starts clean
        database.read_past.cache_clear()  # forget the past defects kept in memory
        yield test_client  # hand the app over to the test
