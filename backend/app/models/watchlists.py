import datetime as dt
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.assets import AssetType
from app.prices import PricePoint
from app.repositories.upstream import FailureReason

WatchlistName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)
]


class CreateWatchlistRequest(BaseModel):
    name: WatchlistName


class WatchlistSummary(BaseModel):
    id: int
    name: str
    created_at: dt.datetime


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


class Price(BaseModel):
    value: float
    date: dt.date = Field(
        description="The exchange's trading day for stocks, the UTC day for crypto."
    )
    time: dt.datetime | None = Field(
        description="Null when only the day is known, as for a past daily close."
    )

    @classmethod
    def from_point(cls, point: PricePoint | None) -> "Price | None":
        return point and cls(value=point.value, date=point.date, time=point.time)


class ChangeBasis(StrEnum):
    PREVIOUS_CLOSE = "previous_close"
    LAST_24_HOURS = "24h"


class QuoteStatus(StrEnum):
    OK = "ok"
    PARTIAL = "partial"  # there is a price, but no daily change
    UNAVAILABLE = "unavailable"  # there is no price


class QuoteProblem(BaseModel):
    reason: FailureReason
    message: str


class PricedWatchlistItem(WatchlistItem):
    status: QuoteStatus
    latest: Price | None
    previous: Price | None = Field(description="What change_percent compares with.")
    change_percent: float | None = Field(
        description="From previous to latest, e.g. 1.5 for +1.5%. "
        "Null when unknown, never 0."
    )
    change_basis: ChangeBasis = Field(
        description="previous_close: the previous available daily close (stocks). "
        "24h: the price 24 hours before the latest one (crypto)."
    )
    currency: str | None = Field(
        description="As the provider writes it: GBp is pence, GBP is pounds."
    )
    problem: QuoteProblem | None = Field(
        description="Why data is missing. Null when status is ok."
    )


class WatchlistDetail(BaseModel):
    id: int
    name: str
    items: list[PricedWatchlistItem] = Field(description="In the saved order.")
