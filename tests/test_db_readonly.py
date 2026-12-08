"""Least privilege at the database: the API can read the index but never change it.

Two walls, tested separately:
  1. code:     connect(read_only=True) runs every statement in a read-only transaction
  2. database: the SELECT-only user from scripts/db/create_api_reader.sql
"""

from pathlib import Path

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from rag.db import connect

SCRIPT = Path(__file__).parent.parent / "scripts" / "db" / "create_api_reader.sql"


def test_read_only_connection_can_search_but_not_delete(conn, test_database):
    with conn.cursor() as cur:
        cur.execute("INSERT INTO documents (id, title, url, content_hash) VALUES ('d','t','u','h')")

    reader = connect(test_database, read_only=True)
    try:
        assert reader.execute("SELECT count(*) FROM documents").fetchone()[0] == 1
        with pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
            reader.execute("DELETE FROM documents")
        with pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
            reader.execute("DROP TABLE chunks")
    finally:
        reader.close()
    assert conn.execute("SELECT count(*) FROM documents").fetchone()[0] == 1


@pytest.fixture
def reader_url(conn, test_database):
    """Run the real setup script (as the owner) and return the reader's URL."""
    sql = SCRIPT.read_text().replace(":'reader_password'", "'test-reader-pw'")
    if _role_exists(conn):  # left over from an interrupted run
        conn.execute("DROP OWNED BY rag_api_reader")
        conn.execute("DROP ROLE rag_api_reader")
    conn.execute(sql)
    yield make_conninfo(test_database, user="rag_api_reader", password="test-reader-pw")
    conn.execute("DROP OWNED BY rag_api_reader")
    conn.execute("DROP ROLE rag_api_reader")


def _role_exists(conn) -> bool:
    return conn.execute("SELECT 1 FROM pg_roles WHERE rolname = 'rag_api_reader'").fetchone()


def test_reader_user_can_select_but_not_write(conn, reader_url):
    conn.execute("INSERT INTO documents (id, title, url, content_hash) VALUES ('d','t','u','h')")
    with psycopg.connect(reader_url, autocommit=True) as reader:
        assert reader.execute("SELECT count(*) FROM documents").fetchone()[0] == 1
        for stmt in (
            "DELETE FROM documents",
            "INSERT INTO documents (id, title, url, content_hash) VALUES ('x','t','u','h')",
            "UPDATE chunks SET content = 'pwned'",
            "DROP TABLE chunks",
        ):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                reader.execute(stmt)
