from typing import Annotated

from fastapi import APIRouter, Path, status
from fastapi.concurrency import run_in_threadpool

from app.assets import AssetType
from app.models.errors import ErrorResponse
from app.models.watchlists import (
    AddItemRequest,
    ChangeBasis,
    CreateWatchlistRequest,
    Price,
    PricedWatchlistItem,
    QuoteProblem,
    QuoteStatus,
    ReorderRequest,
    WatchlistDetail,
    WatchlistItem,
    WatchlistListResponse,
    WatchlistSummary,
)
from app.repositories.upstream import FailureReason, UpstreamError
from app.repositories.watchlist_repository import ItemRecord, WatchlistRecord
from app.routers.dependencies import QuoteServiceDep, WatchlistServiceDep
from app.services.quote_service import QuoteOrError

router = APIRouter(prefix="/watchlists", tags=["watchlists"])

# SQLite integers are 64-bit. A larger id would crash the query.
RowId = Annotated[int, Path(ge=1, le=2**63 - 1)]


def _errors(*status_codes: int) -> dict[int | str, dict]:
    return {code: {"model": ErrorResponse} for code in status_codes}


def _to_summary(record: WatchlistRecord) -> WatchlistSummary:
    return WatchlistSummary(
        id=record.id, name=record.name, created_at=record.created_at
    )


def _to_item(record: ItemRecord) -> WatchlistItem:
    return WatchlistItem(
        id=record.id,
        asset_id=record.asset.asset_id,
        asset_type=record.asset.asset_type,
        symbol=record.asset.symbol,
        name=record.asset.name,
        exchange=record.asset.exchange,
    )


def _to_priced_item(record: ItemRecord, quote: QuoteOrError) -> PricedWatchlistItem:
    is_stock = record.asset.asset_type is AssetType.STOCK
    basis = ChangeBasis.PREVIOUS_CLOSE if is_stock else ChangeBasis.LAST_24_HOURS
    item = _to_item(record).model_dump()
    if isinstance(quote, UpstreamError):
        return PricedWatchlistItem(
            **item,
            status=QuoteStatus.UNAVAILABLE,
            latest=None,
            previous=None,
            change_percent=None,
            change_basis=basis,
            currency=None,
            problem=QuoteProblem(reason=quote.reason, message=quote.message),
        )
    problem = None
    if quote.change_percent is None:
        problem = QuoteProblem(
            reason=FailureReason.NO_DATA,
            message="There is no earlier price to compare with.",
        )
    return PricedWatchlistItem(
        **item,
        status=QuoteStatus.PARTIAL if problem else QuoteStatus.OK,
        latest=Price.from_point(quote.latest),
        previous=Price.from_point(quote.previous),
        change_percent=quote.change_percent,
        change_basis=basis,
        currency=quote.currency,
        problem=problem,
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
    responses=_errors(409),
)
def create_watchlist(
    body: CreateWatchlistRequest, service: WatchlistServiceDep
) -> WatchlistSummary:
    return _to_summary(service.create_watchlist(body.name))


@router.get(
    "/{watchlist_id}", operation_id="getWatchlist", responses=_errors(404)
)
async def get_watchlist(
    watchlist_id: RowId, service: WatchlistServiceDep, quote_service: QuoteServiceDep
) -> WatchlistDetail:
    watchlist, items = await run_in_threadpool(service.get_watchlist, watchlist_id)
    quotes = await quote_service.get_quotes([item.asset for item in items])
    return WatchlistDetail(
        id=watchlist.id,
        name=watchlist.name,
        items=[_to_priced_item(item, quotes[item.asset.asset_id]) for item in items],
    )


@router.delete(
    "/{watchlist_id}",
    operation_id="deleteWatchlist",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_errors(404),
)
def delete_watchlist(watchlist_id: RowId, service: WatchlistServiceDep) -> None:
    service.delete_watchlist(watchlist_id)


@router.post(
    "/{watchlist_id}/items",
    operation_id="addItem",
    status_code=status.HTTP_201_CREATED,
    responses=_errors(404, 409, 503),
)
async def add_item(
    watchlist_id: RowId, body: AddItemRequest, service: WatchlistServiceDep
) -> WatchlistItem:
    return _to_item(await service.add_item(watchlist_id, body.asset_id))


@router.delete(
    "/{watchlist_id}/items/{item_id}",
    operation_id="removeItem",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_errors(404),
)
def remove_item(
    watchlist_id: RowId, item_id: RowId, service: WatchlistServiceDep
) -> None:
    service.remove_item(watchlist_id, item_id)


@router.put(
    "/{watchlist_id}/order",
    operation_id="reorderItems",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_errors(404, 409),
)
def reorder_items(
    watchlist_id: RowId, body: ReorderRequest, service: WatchlistServiceDep
) -> None:
    service.reorder(watchlist_id, body.item_ids)
