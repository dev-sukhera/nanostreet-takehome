import asyncio
import time
from collections.abc import Awaitable, Callable
from itertools import batched

from app.assets import Asset, AssetType
from app.prices import Quote
from app.repositories.coingecko import (
    MAX_COINS_PER_REQUEST,
    TRY_OTHER_ENDPOINT,
    CoinGeckoRepository,
)
from app.repositories.upstream import FailureReason, Provider, UpstreamError
from app.repositories.yahoo import YahooRepository
from app.services.daily_change import (
    coin_quote,
    coin_quote_from_history,
    stock_quote,
)

# Opening a list takes at most about this long, however many calls are hanging.
DEADLINE_SECONDS = 10.0
# Long enough for simultaneous opens to share one failure, short enough to retry.
FAILURE_CACHE_SECONDS = 5.0

QuoteOrError = Quote | UpstreamError


class QuoteService:
    """Gets prices for many assets. One failing asset never affects the others."""

    def __init__(
        self,
        yahoo: YahooRepository,
        coingecko: CoinGeckoRepository,
        cache_seconds: float,
    ):
        self._yahoo = yahoo
        self._coingecko = coingecko
        self._cache_seconds = cache_seconds
        self._cache: dict[str, tuple[float, QuoteOrError]] = {}  # expiry, outcome
        self._locks = {asset_type: asyncio.Lock() for asset_type in AssetType}

    async def get_quotes(self, assets: list[Asset]) -> dict[str, QuoteOrError]:
        """Every asset gets an entry: a quote, or the reason there is none."""
        by_type = {
            asset_type: [a for a in assets if a.asset_type is asset_type]
            for asset_type in AssetType
        }
        stocks, coins = await asyncio.gather(
            self._cached(by_type[AssetType.STOCK], Provider.YAHOO, self._fetch_stocks),
            self._cached(
                by_type[AssetType.CRYPTO], Provider.COINGECKO, self._fetch_coins
            ),
        )
        return stocks | coins

    async def _cached(
        self,
        assets: list[Asset],
        provider: Provider,
        fetch: Callable[[list[str], dict[str, QuoteOrError]], Awaitable[None]],
    ) -> dict[str, QuoteOrError]:
        if not assets:
            return {}
        # One fetch at a time per provider: a second open waits here, then finds
        # everything it needs in the cache.
        async with self._locks[assets[0].asset_type]:
            now = time.monotonic()
            self._cache = {k: v for k, v in self._cache.items() if v[0] > now}
            outcomes = {
                a.asset_id: self._cache[a.asset_id][1]
                for a in assets
                if a.asset_id in self._cache
            }
            missing = [a for a in assets if a.asset_id not in outcomes]
            if missing:
                fetched: dict[str, QuoteOrError] = {}
                try:
                    async with asyncio.timeout(DEADLINE_SECONDS):
                        await fetch([a.provider_id for a in missing], fetched)
                except TimeoutError:
                    pass  # `fetched` keeps whatever arrived in time
                for asset in missing:
                    outcome = fetched.get(
                        asset.provider_id,
                        UpstreamError(provider, FailureReason.TIMEOUT),
                    )
                    self._remember(asset.asset_id, outcome)
                    outcomes[asset.asset_id] = outcome
            return outcomes

    def _remember(self, asset_id: str, outcome: QuoteOrError) -> None:
        failed = isinstance(outcome, UpstreamError)
        seconds = FAILURE_CACHE_SECONDS if failed else self._cache_seconds
        self._cache[asset_id] = (time.monotonic() + seconds, outcome)

    async def _fetch_stocks(
        self, symbols: list[str], outcomes: dict[str, QuoteOrError]
    ) -> None:
        async def fetch_one(symbol: str) -> None:
            try:
                quote = stock_quote(await self._yahoo.daily_prices(symbol))
                outcomes[symbol] = quote or _no_data(Provider.YAHOO)
            except UpstreamError as error:
                outcomes[symbol] = error

        await asyncio.gather(*(fetch_one(symbol) for symbol in symbols))

    async def _fetch_coins(
        self, coin_ids: list[str], outcomes: dict[str, QuoteOrError]
    ) -> None:
        """All coins in one request, because CoinGecko allows only a few a minute."""
        for chunk in batched(coin_ids, MAX_COINS_PER_REQUEST):
            try:
                snapshots = await self._coingecko.snapshots(list(chunk))
            except UpstreamError as error:
                if error.reason not in TRY_OTHER_ENDPOINT:
                    outcomes.update(dict.fromkeys(chunk, error))
                    continue
                snapshots = {}
            for coin_id, snapshot in snapshots.items():
                outcomes[coin_id] = coin_quote(snapshot)

        async def fetch_one(coin_id: str) -> None:
            try:
                history = await self._coingecko.price_history(coin_id)
                quote = coin_quote_from_history(history)
                outcomes[coin_id] = quote or _no_data(Provider.COINGECKO)
            except UpstreamError as error:
                outcomes[coin_id] = error

        left_out = [coin_id for coin_id in coin_ids if coin_id not in outcomes]
        await asyncio.gather(*(fetch_one(coin_id) for coin_id in left_out))


def _no_data(provider: Provider) -> UpstreamError:
    return UpstreamError(provider, FailureReason.NO_DATA)
