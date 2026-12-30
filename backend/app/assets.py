"""What an asset is. Shared by every layer, so it imports nothing from them."""

from dataclasses import dataclass
from enum import StrEnum


class AssetType(StrEnum):
    STOCK = "stock"
    CRYPTO = "crypto"


@dataclass(frozen=True)
class Asset:
    """Identified by type + the provider's own id, because tickers are not unique.

    ETH is both a coin and an ETF, and unrelated coins often share a ticker.
    """

    asset_type: AssetType
    provider_id: str  # Yahoo symbol ("BRK-B") or CoinGecko id ("ethereum")
    symbol: str  # what the user sees ("BRK.B", "ETH")
    name: str
    exchange: str | None = None  # stocks only
    market_cap_rank: int | None = None  # crypto only

    @property
    def asset_id(self) -> str:
        return f"{self.asset_type}:{self.provider_id}"
