from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.assets import AssetType

WatchlistName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)
]


class CreateWatchlistRequest(BaseModel):
    name: WatchlistName


class WatchlistSummary(BaseModel):
    id: int
    name: str
    created_at: datetime


class WatchlistListResponse(BaseModel):
    watchlists: list[WatchlistSummary]


class AddItemRequest(BaseModel):
    asset_id: str = Field(
        pattern=r"^(stock|crypto):\S+$",
        max_length=200,
        description="The asset_id of a search result.",
        examples=["stock:BRK-B", "crypto:ethereum"],
    )


class ReorderRequest(BaseModel):
    item_ids: list[int] = Field(
        description="The id of every item in the watchlist, in the new order."
    )


class WatchlistItem(BaseModel):
    id: int
    asset_id: str
    asset_type: AssetType
    symbol: str
    name: str
    exchange: str | None = Field(description="Stocks only.")


class WatchlistDetail(BaseModel):
    id: int
    name: str
    items: list[WatchlistItem] = Field(description="In the saved order.")
