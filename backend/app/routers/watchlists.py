from fastapi import APIRouter, status

from app.models.errors import ErrorResponse
from app.models.watchlists import (
    CreateWatchlistRequest,
    WatchlistListResponse,
    WatchlistSummary,
)
from app.repositories.watchlist_repository import WatchlistRecord
from app.routers.dependencies import WatchlistServiceDep

router = APIRouter(prefix="/watchlists", tags=["watchlists"])


def _to_summary(record: WatchlistRecord) -> WatchlistSummary:
    return WatchlistSummary(
        id=record.id, name=record.name, created_at=record.created_at
    )


@router.get("", operation_id="listWatchlists")
def list_watchlists(service: WatchlistServiceDep) -> WatchlistListResponse:
    return WatchlistListResponse(
        watchlists=[_to_summary(record) for record in service.list_watchlists()]
    )


@router.post(
    "",
    operation_id="createWatchlist",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse}},
)
def create_watchlist(
    body: CreateWatchlistRequest, service: WatchlistServiceDep
) -> WatchlistSummary:
    return _to_summary(service.create_watchlist(body.name))


@router.delete(
    "/{watchlist_id}",
    operation_id="deleteWatchlist",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse}},
)
def delete_watchlist(watchlist_id: int, service: WatchlistServiceDep) -> None:
    service.delete_watchlist(watchlist_id)
