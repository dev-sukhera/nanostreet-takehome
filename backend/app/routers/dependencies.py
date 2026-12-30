from typing import Annotated

from fastapi import Depends, Request

from app.services.search_service import SearchService
from app.services.watchlist_service import WatchlistService


def get_watchlist_service(request: Request) -> WatchlistService:
    return request.app.state.watchlist_service


def get_search_service(request: Request) -> SearchService:
    return request.app.state.search_service


WatchlistServiceDep = Annotated[WatchlistService, Depends(get_watchlist_service)]
SearchServiceDep = Annotated[SearchService, Depends(get_search_service)]
