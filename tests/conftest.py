"""Shared set-up: gives each API test an empty database of its own."""

import os

import psycopg
import pytest

# The local database server from compose.yaml. Tests never touch the live database.
SERVER = "postgresql://triage:local-only@localhost:5432"
os.environ["DATABASE_URL"] = f"{SERVER}/triage_test"

from fastapi.testclient import TestClient  # noqa: E402

from app import database  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def test_database():
    """Create the test database the first time it is needed."""
    with psycopg.connect(f"{SERVER}/triage", autocommit=True) as db:
        if not db.execute("SELECT 1 FROM pg_database WHERE datname = 'triage_test'").fetchone():
            db.execute("CREATE DATABASE triage_test")


@pytest.fixture
def client(test_database):
    with TestClient(app) as test_client:
        with database.connect() as db:
            db.execute("TRUNCATE defects RESTART IDENTITY CASCADE")
        yield test_client
