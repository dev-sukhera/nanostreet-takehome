import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime

from app.repositories.database import Database


@dataclass(frozen=True)
class WatchlistRecord:
    id: int
    name: str
    created_at: datetime


class NameTaken(Exception):
    pass


def _to_record(row: sqlite3.Row) -> WatchlistRecord:
    return WatchlistRecord(
        id=row["id"],
        name=row["name"],
        created_at=datetime.fromisoformat(row["created_at"]),
    )


class WatchlistRepository:
    def __init__(self, database: Database):
        self._database = database

    def list_all(self) -> list[WatchlistRecord]:
        with self._database.transaction() as connection:
            rows = connection.execute(
                "SELECT id, name, created_at FROM watchlists ORDER BY id"
            ).fetchall()
        return [_to_record(row) for row in rows]

    def create(self, name: str) -> WatchlistRecord:
        created_at = datetime.now(UTC)
        try:
            with self._database.transaction() as connection:
                # casefold, not SQLite's NOCASE, which only handles ASCII letters.
                cursor = connection.execute(
                    "INSERT INTO watchlists (name, name_key, created_at) VALUES (?, ?, ?)",
                    (name, name.casefold(), created_at.isoformat()),
                )
        except sqlite3.IntegrityError as error:
            raise NameTaken(name) from error
        return WatchlistRecord(id=cursor.lastrowid, name=name, created_at=created_at)

    def delete(self, watchlist_id: int) -> bool:
        """Returns False if there was nothing to delete."""
        with self._database.transaction() as connection:
            cursor = connection.execute(
                "DELETE FROM watchlists WHERE id = ?", (watchlist_id,)
            )
        return cursor.rowcount > 0
