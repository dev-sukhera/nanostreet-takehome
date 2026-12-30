from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import Settings
from app.errors import AppError
from app.models.errors import ErrorResponse
from app.repositories.coingecko import CoinGeckoRepository
from app.repositories.database import Database
from app.repositories.upstream import Provider, UpstreamClient
from app.repositories.watchlist_repository import WatchlistRepository
from app.repositories.yahoo import YahooRepository
from app.routers import search, watchlists
from app.services.known_assets import KnownAssets
from app.services.quote_service import QuoteService
from app.services.search_service import SearchService
from app.services.watchlist_service import WatchlistService

# Yahoo answers 429 to clients that do not look like a browser.
UPSTREAM_HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}


async def handle_app_error(_: Request, error: AppError) -> JSONResponse:
    body = ErrorResponse(code=error.code, message=error.message)
    return JSONResponse(status_code=error.status_code, content=body.model_dump())


def create_app(
    settings: Settings | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    """Tests pass a `transport` that answers instead of the real providers."""
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Runs at startup, so exporting the schema never touches the database.
        database = Database(settings.database_path)
        database.create_schema()
        async with httpx.AsyncClient(
            headers=UPSTREAM_HEADERS, transport=transport
        ) as http:
            yahoo = YahooRepository(
                UpstreamClient(http, Provider.YAHOO, settings.yahoo_base_url)
            )
            coingecko = CoinGeckoRepository(
                UpstreamClient(http, Provider.COINGECKO, settings.coingecko_base_url)
            )
            known_assets = KnownAssets()
            app.state.watchlist_service = WatchlistService(
                WatchlistRepository(database), yahoo, coingecko, known_assets
            )
            app.state.search_service = SearchService(yahoo, coingecko, known_assets)
            app.state.quote_service = QuoteService(
                yahoo, coingecko, settings.quote_cache_seconds
            )
            yield

    app = FastAPI(title="NanoStreet watchlist API", version="0.1.0", lifespan=lifespan)
    app.add_exception_handler(AppError, handle_app_error)
    # The app also runs in a browser, on another port. Allowing every origin is safe
    # only because there is no login: add one and this must become a fixed list.
    app.add_middleware(
        CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
    )
    app.include_router(watchlists.router)
    app.include_router(search.router)
    return app


app = create_app()
