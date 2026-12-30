from typing import Any

from app.assets import Asset, AssetType
from app.repositories.upstream import FailureReason, UpstreamClient, clean_text


class CoinGeckoRepository:
    def __init__(self, client: UpstreamClient):
        self._client = client

    async def search(self, query: str) -> list[Asset]:
        body = await self._client.get_json("/search", {"query": query})
        coins = body.get("coins") if isinstance(body, dict) else None
        if not isinstance(coins, list):
            raise self._client.error(FailureReason.BAD_RESPONSE)
        return [asset for coin in coins if (asset := _search_result(coin))]


def _search_result(coin: Any) -> Asset | None:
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
