import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

# AUTOINCREMENT stops SQLite reusing the id of a deleted watchlist, so a phone
# holding an old id gets "not found" instead of somebody else's list.
SCHEMA = """
CREATE TABLE IF NOT EXISTS watchlists (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    name_key   TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);
"""


class Database:
    """Opens one short-lived connection per unit of work."""

    def __init__(self, path: str):
        self._path = path

    def create_schema(self) -> None:
        with self.transaction() as connection:
            connection.executescript(SCHEMA)

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Commits if the block succeeds, rolls back if it raises."""
        connection = sqlite3.connect(self._path)
        connection.row_factory = sqlite3.Row
        # SQLite ignores foreign keys unless each connection asks for them.
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()
