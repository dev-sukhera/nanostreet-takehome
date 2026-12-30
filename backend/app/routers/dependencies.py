from typing import Annotated

from fastapi import Depends, Request

from app.services.quote_service import QuoteService
from app.services.search_service import SearchService
from app.services.watchlist_service import WatchlistService


def get_watchlist_service(request: Request) -> WatchlistService:
    return request.app.state.watchlist_service


def get_search_service(request: Request) -> SearchService:
    return request.app.state.search_service


def get_quote_service(request: Request) -> QuoteService:
    return request.app.state.quote_service


QuoteServiceDep = Annotated[QuoteService, Depends(get_quote_service)]
WatchlistServiceDep = Annotated[WatchlistService, Depends(get_watchlist_service)]
SearchServiceDep = Annotated[SearchService, Depends(get_search_service)]
