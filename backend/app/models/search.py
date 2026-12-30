from pydantic import BaseModel, Field

from app.assets import Asset, AssetType
from app.models.providers import ProviderFailure


class SearchResult(BaseModel):
    asset_id: str = Field(description="Send this back to add the asset.")
    asset_type: AssetType
    symbol: str
    name: str
    provider_id: str = Field(description="Tells coins with the same symbol apart.")
    exchange: str | None = Field(description="Stocks only.")
    market_cap_rank: int | None = Field(description="Crypto only.")

    @classmethod
    def from_asset(cls, asset: Asset) -> "SearchResult":
        return cls(
            asset_id=asset.asset_id,
            asset_type=asset.asset_type,
            symbol=asset.symbol,
            name=asset.name,
            provider_id=asset.provider_id,
            exchange=asset.exchange,
            market_cap_rank=asset.market_cap_rank,
        )


class SearchResponse(BaseModel):
    results: list[SearchResult]
    failures: list[ProviderFailure] = Field(
        description="Providers whose results may be missing. "
        "Only an empty list means that empty results are a real 'no matches'."
    )
