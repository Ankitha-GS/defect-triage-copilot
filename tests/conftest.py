"""Shared set-up: gives each API test an empty database of its own."""

import os

import numpy as np
import psycopg
import pytest

# The local database server from compose.yaml. Tests never touch the live database.
SERVER = "postgresql://triage:local-only@localhost:5432"
os.environ["DATABASE_URL"] = f"{SERVER}/triage_test"

from fastapi.testclient import TestClient  # noqa: E402

from app import database, main  # noqa: E402
from app.meaning_search import MeaningSearch  # noqa: E402


class StandInModel:
    """Replaces the language model, so tests are fast and need no download.

    It knows three topics. Texts on the same topic get the same numbers.
    """

    TOPICS = (("crash", "closes"), ("slow", "seconds"), ("font", "colour"))

    def embed(self, texts, batch_size):
        for text in texts:
            row = np.array([any(w in text.lower() for w in words) for words in self.TOPICS] + [0.01])
            yield row.astype(float)


@pytest.fixture(scope="session")
def test_database():
    """Create the test database the first time it is needed."""
    with psycopg.connect(f"{SERVER}/triage", autocommit=True) as db:
        if not db.execute("SELECT 1 FROM pg_database WHERE datname = 'triage_test'").fetchone():
            db.execute("CREATE DATABASE triage_test")


@pytest.fixture
def client(test_database, monkeypatch):
    monkeypatch.setattr(main, "get_meaning_search", lambda: MeaningSearch(StandInModel()))
    monkeypatch.setattr(main, "get_ready", lambda: None)  # tests load past defects themselves
    with TestClient(main.app) as test_client:
        with database.connect() as db:
            db.execute("TRUNCATE defects RESTART IDENTITY CASCADE")
        database.read_past.cache_clear()
        yield test_client
