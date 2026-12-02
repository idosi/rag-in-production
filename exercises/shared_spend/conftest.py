import os

import psycopg
import pytest

TEST_DB = os.environ.get("TEST_DATABASE_URL", "postgresql://rag:rag@localhost:5432/rag_test")
ADMIN_DB = os.environ.get("TEST_ADMIN_DATABASE_URL", "postgresql://rag:rag@localhost:5432/rag")


def _ensure_test_db():
    with psycopg.connect(ADMIN_DB, autocommit=True) as admin:
        if not admin.execute("SELECT 1 FROM pg_database WHERE datname = 'rag_test'").fetchone():
            admin.execute("CREATE DATABASE rag_test")


@pytest.fixture
def connect():
    """Returns a function that opens a NEW connection = one more "instance" of the API."""
    try:
        _ensure_test_db()
    except psycopg.OperationalError:
        pytest.skip("Postgres not available (run `make up`)")
    opened = []

    def _open():
        c = psycopg.connect(TEST_DB, autocommit=True)
        opened.append(c)
        return c

    first = _open()
    first.execute("DROP TABLE IF EXISTS daily_spend")
    yield _open
    first.execute("DROP TABLE IF EXISTS daily_spend")
    for c in opened:
        c.close()
