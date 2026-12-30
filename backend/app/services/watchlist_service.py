import asyncio

from app.assets import Asset, AssetType
from app.errors import (
    DuplicateAsset,
    DuplicateWatchlistName,
    ItemNotFound,
    ProviderUnavailable,
    StaleOrder,
    UnknownAsset,
    WatchlistNotFound,
)
from app.repositories.coingecko import CoinGeckoRepository
from app.repositories.upstream import UpstreamError
from app.repositories.watchlist_repository import (
    AlreadyAdded,
    ItemRecord,
    NameTaken,
    OrderMismatch,
    WatchlistMissing,
    WatchlistRecord,
    WatchlistRepository,
)
from app.repositories.yahoo import YahooRepository
from app.services.known_assets import KnownAssets


class WatchlistService:
    def __init__(
        self,
        watchlists: WatchlistRepository,
        yahoo: YahooRepository,
        coingecko: CoinGeckoRepository,
        known_assets: KnownAssets,
    ):
        self._watchlists = watchlists
        self._known_assets = known_assets
        self._finders = {
            AssetType.STOCK: yahoo.find,
            AssetType.CRYPTO: coingecko.find,
        }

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
            raise _watchlist_not_found()

    def get_watchlist(
        self, watchlist_id: int
    ) -> tuple[WatchlistRecord, list[ItemRecord]]:
        try:
            return self._watchlists.get_with_items(watchlist_id)
        except WatchlistMissing as error:
            raise _watchlist_not_found() from error

    async def add_item(self, watchlist_id: int, asset_id: str) -> ItemRecord:
        """Saves the provider's own id and name, never what the client sent."""
        asset = self._known_assets.get(asset_id) or await self._look_up(asset_id)
        try:
            # In a thread, because waiting for SQLite's lock would block every request.
            return await asyncio.to_thread(
                self._watchlists.add_item, watchlist_id, asset
            )
        except WatchlistMissing as error:
            raise _watchlist_not_found() from error
        except AlreadyAdded as error:
            raise DuplicateAsset(
                f"{asset.symbol} ({asset.name}) is already in this watchlist."
            ) from error

    async def _look_up(self, asset_id: str) -> Asset:
        asset_type, _, provider_id = asset_id.partition(":")
        try:
            asset = await self._finders[AssetType(asset_type)](provider_id)
        except UpstreamError as error:
            raise ProviderUnavailable(
                f"We could not check this asset, so it was not added. {error.message}"
            ) from error
        if asset is None:
            raise UnknownAsset(f'We could not find "{provider_id}".')
        return asset

    def remove_item(self, watchlist_id: int, item_id: int) -> None:
        if not self._watchlists.remove_item(watchlist_id, item_id):
            raise ItemNotFound("This item was already removed.")

    def reorder(self, watchlist_id: int, item_ids: list[int]) -> None:
        try:
            self._watchlists.reorder(watchlist_id, item_ids)
        except WatchlistMissing as error:
            raise _watchlist_not_found() from error
        except OrderMismatch as error:
            raise StaleOrder(
                "This watchlist was changed somewhere else, so the new order was not "
                "saved. Reload it and try again."
            ) from error


def _watchlist_not_found() -> WatchlistNotFound:
    return WatchlistNotFound("This watchlist no longer exists.")
