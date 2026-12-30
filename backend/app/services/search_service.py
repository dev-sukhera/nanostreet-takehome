import asyncio
import re
from dataclasses import dataclass

from app.assets import Asset
from app.repositories.coingecko import CoinGeckoRepository
from app.repositories.upstream import UpstreamError
from app.repositories.yahoo import YahooRepository, to_yahoo_symbol
from app.services.known_assets import KnownAssets

MAX_RESULTS_PER_PROVIDER = 10

_TICKER = re.compile(r"^[A-Z0-9]{1,6}([.-][A-Z]{1,4})?$")


@dataclass(frozen=True)
class SearchOutcome:
    assets: list[Asset]
    failures: list[UpstreamError]


class SearchService:
    def __init__(
        self,
        yahoo: YahooRepository,
        coingecko: CoinGeckoRepository,
        known_assets: KnownAssets,
    ):
        self._yahoo = yahoo
        self._coingecko = coingecko
        self._known_assets = known_assets

    async def search(self, query: str) -> SearchOutcome:
        """One provider failing never hides the other's results."""
        stocks, coins = await asyncio.gather(
            self._search_stocks(query), self._search_coins(query)
        )
        ranked = [
            (not _is_exact(asset, query), position, asset)
            for outcome in (stocks, coins)
            for position, asset in enumerate(_best(outcome.assets, query))
        ]
        # Exact matches first, then alternate between stocks and coins. The sort
        # is stable and ignores the asset itself.
        ranked.sort(key=lambda entry: entry[:2])
        assets = [asset for *_, asset in ranked]
        self._known_assets.remember(assets)
        return SearchOutcome(
            assets=assets,
            failures=stocks.failures + coins.failures,
        )

    async def _search_stocks(self, query: str) -> SearchOutcome:
        try:
            assets = await self._yahoo.search(query)
        except UpstreamError as error:
            return SearchOutcome([], [error])

        # Yahoo's search for "ETH" lists the coin and futures but not the ETF whose
        # ticker is ETH, so ask for that exact ticker directly.
        ticker = to_yahoo_symbol(query).upper()
        if not _TICKER.match(ticker) or any(a.provider_id == ticker for a in assets):
            return SearchOutcome(assets, [])
        try:
            exact = await self._yahoo.find(ticker)
        except UpstreamError as error:
            return SearchOutcome(assets, [error])
        return SearchOutcome([exact, *assets] if exact else assets, [])

    async def _search_coins(self, query: str) -> SearchOutcome:
        try:
            return SearchOutcome(await self._coingecko.search(query), [])
        except UpstreamError as error:
            return SearchOutcome([], [error])


def _is_exact(asset: Asset, query: str) -> bool:
    return query.casefold() in (
        asset.symbol.casefold(),
        asset.provider_id.casefold(),
        asset.name.casefold(),
    )


def _best(assets: list[Asset], query: str) -> list[Asset]:
    """Drops duplicates, then keeps the top few with exact matches first."""
    unique = list({asset.asset_id: asset for asset in assets}.values())
    unique.sort(key=lambda asset: not _is_exact(asset, query))
    return unique[:MAX_RESULTS_PER_PROVIDER]
