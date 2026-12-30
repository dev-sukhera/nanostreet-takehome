from app.errors import DuplicateWatchlistName, WatchlistNotFound
from app.repositories.watchlist_repository import (
    NameTaken,
    WatchlistRecord,
    WatchlistRepository,
)


class WatchlistService:
    def __init__(self, watchlists: WatchlistRepository):
        self._watchlists = watchlists

    def list_watchlists(self) -> list[WatchlistRecord]:
        return self._watchlists.list_all()

    def create_watchlist(self, name: str) -> WatchlistRecord:
        try:
            return self._watchlists.create(name)
        except NameTaken as error:
            raise DuplicateWatchlistName(
                f'You already have a watchlist called "{name}".'
            ) from error

    def delete_watchlist(self, watchlist_id: int) -> None:
        if not self._watchlists.delete(watchlist_id):
            raise WatchlistNotFound("This watchlist no longer exists.")
