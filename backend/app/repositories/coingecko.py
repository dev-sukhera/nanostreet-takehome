from typing import Any
from urllib.parse import quote

from app.assets import Asset, AssetType
from app.repositories.upstream import (
    FailureReason,
    UpstreamClient,
    UpstreamError,
    clean_text,
)

# After these, the per-coin endpoint is worth trying. After a rate limit, outage or
# timeout it is not: more requests would only make things worse.
_TRY_OTHER_ENDPOINT = {FailureReason.NOT_FOUND, FailureReason.BAD_RESPONSE}


class CoinGeckoRepository:
    def __init__(self, client: UpstreamClient):
        self._client = client

    async def search(self, query: str) -> list[Asset]:
        body = await self._client.get_json("/search", {"query": query})
        coins = body.get("coins") if isinstance(body, dict) else None
        if not isinstance(coins, list):
            raise self._client.error(FailureReason.BAD_RESPONSE)
        return [asset for coin in coins if (asset := _to_asset(coin))]

    async def find(self, coin_id: str) -> Asset | None:
        """Looks up one exact id. None means CoinGecko has no such coin."""
        try:
            rows = await self._markets([coin_id])
        except UpstreamError as error:
            if error.reason not in _TRY_OTHER_ENDPOINT:
                raise
            rows = []
        for row in rows:
            asset = _to_asset(row)
            if asset and asset.provider_id == coin_id:
                return asset
        return await self._find_by_chart(coin_id)

    async def _markets(self, coin_ids: list[str]) -> list[Any]:
        """Many coins in one request. Unknown ids are left out, not reported."""
        body = await self._client.get_json(
            "/coins/markets",
            {"vs_currency": "usd", "ids": ",".join(coin_ids), "precision": "full"},
        )
        if not isinstance(body, list):
            raise self._client.error(FailureReason.BAD_RESPONSE)
        return body

    async def _find_by_chart(self, coin_id: str) -> Asset | None:
        """The chart proves that the coin exists but does not name it."""
        try:
            await self._client.get_json(
                f"/coins/{quote(coin_id, safe='')}/market_chart",
                {"vs_currency": "usd", "days": 2},
            )
        except UpstreamError as error:
            if error.reason is FailureReason.NOT_FOUND:
                return None
            raise
        try:
            matches = await self.search(coin_id)
        except UpstreamError:
            matches = []
        for asset in matches:
            if asset.provider_id == coin_id:
                return asset
        return Asset(AssetType.CRYPTO, coin_id, symbol=coin_id.upper(), name=coin_id)


def _to_asset(coin: Any) -> Asset | None:
    """None for anything unusable, so one bad row is skipped."""
    if not isinstance(coin, dict):
        return None
    provider_id = clean_text(coin.get("id"))
    symbol = clean_text(coin.get("symbol"))
    if provider_id is None or symbol is None:
        return None
    rank = coin.get("market_cap_rank")
    return Asset(
        asset_type=AssetType.CRYPTO,
        provider_id=provider_id,
        symbol=symbol.upper(),
        name=clean_text(coin.get("name")) or provider_id,
        market_cap_rank=rank if type(rank) is int else None,
    )
