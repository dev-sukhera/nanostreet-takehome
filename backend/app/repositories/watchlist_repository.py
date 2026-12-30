import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime

from app.assets import Asset, AssetType
from app.repositories.database import Database


@dataclass(frozen=True)
class WatchlistRecord:
    id: int
    name: str
    created_at: datetime


@dataclass(frozen=True)
class ItemRecord:
    id: int
    asset: Asset


class NameTaken(Exception):
    pass


class WatchlistMissing(Exception):
    pass


class AlreadyAdded(Exception):
    pass


class OrderMismatch(Exception):
    """The new order does not list exactly the items that are saved now."""


def _to_record(row: sqlite3.Row) -> WatchlistRecord:
    return WatchlistRecord(
        id=row["id"],
        name=row["name"],
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def _to_item(row: sqlite3.Row) -> ItemRecord:
    return ItemRecord(
        id=row["id"],
        asset=Asset(
            asset_type=AssetType(row["asset_type"]),
            provider_id=row["provider_id"],
            symbol=row["symbol"],
            name=row["name"],
            exchange=row["exchange"],
        ),
    )


def _require_watchlist(connection: sqlite3.Connection, watchlist_id: int) -> sqlite3.Row:
    row = connection.execute(
        "SELECT id, name, created_at FROM watchlists WHERE id = ?", (watchlist_id,)
    ).fetchone()
    if row is None:
        raise WatchlistMissing(watchlist_id)
    return row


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

    def get_with_items(
        self, watchlist_id: int
    ) -> tuple[WatchlistRecord, list[ItemRecord]]:
        """Items come back in the saved order."""
        with self._database.transaction() as connection:
            watchlist = _require_watchlist(connection, watchlist_id)
            rows = connection.execute(
                "SELECT * FROM items WHERE watchlist_id = ? ORDER BY position, id",
                (watchlist_id,),
            ).fetchall()
        return _to_record(watchlist), [_to_item(row) for row in rows]

    def add_item(self, watchlist_id: int, asset: Asset) -> ItemRecord:
        """Adds to the end of the list."""
        with self._database.transaction() as connection:
            # Lock first: the checks below must still be true when we write.
            connection.execute("BEGIN IMMEDIATE")
            _require_watchlist(connection, watchlist_id)
            (position,) = connection.execute(
                "SELECT COALESCE(MAX(position) + 1, 0) FROM items WHERE watchlist_id = ?",
                (watchlist_id,),
            ).fetchone()
            try:
                cursor = connection.execute(
                    "INSERT INTO items (watchlist_id, asset_type, provider_id, symbol,"
                    " name, exchange, position) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        watchlist_id,
                        asset.asset_type,
                        asset.provider_id,
                        asset.symbol,
                        asset.name,
                        asset.exchange,
                        position,
                    ),
                )
            except sqlite3.IntegrityError as error:
                raise AlreadyAdded(asset.asset_id) from error
        return ItemRecord(id=cursor.lastrowid, asset=asset)

    def remove_item(self, watchlist_id: int, item_id: int) -> bool:
        """Returns False if there was nothing to remove."""
        with self._database.transaction() as connection:
            cursor = connection.execute(
                "DELETE FROM items WHERE id = ? AND watchlist_id = ?",
                (item_id, watchlist_id),
            )
        return cursor.rowcount > 0

    def reorder(self, watchlist_id: int, item_ids: list[int]) -> None:
        with self._database.transaction() as connection:
            # Lock first, so another phone cannot add or remove an item between
            # the comparison and the update.
            connection.execute("BEGIN IMMEDIATE")
            _require_watchlist(connection, watchlist_id)
            saved_ids = [
                row["id"]
                for row in connection.execute(
                    "SELECT id FROM items WHERE watchlist_id = ?", (watchlist_id,)
                )
            ]
            # Comparing sorted lists, not sets, also catches a repeated id.
            if sorted(item_ids) != sorted(saved_ids):
                raise OrderMismatch(watchlist_id)
            connection.executemany(
                "UPDATE items SET position = ? WHERE id = ?",
                enumerate(item_ids),
            )
