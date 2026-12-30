from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import StringConstraints

from app.models.providers import ProviderFailure
from app.models.search import SearchResponse, SearchResult
from app.routers.dependencies import SearchServiceDep

router = APIRouter(tags=["search"])

SearchQuery = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
    Query(description="A symbol or a name."),
]


@router.get("/search", operation_id="searchAssets")
async def search_assets(q: SearchQuery, service: SearchServiceDep) -> SearchResponse:
    outcome = await service.search(q)
    return SearchResponse(
        results=[SearchResult.from_asset(asset) for asset in outcome.assets],
        failures=[ProviderFailure.from_error(error) for error in outcome.failures],
    )
