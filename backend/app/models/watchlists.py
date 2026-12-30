from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, StringConstraints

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
