from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import Settings
from app.errors import AppError
from app.models.errors import ErrorResponse
from app.repositories.database import Database
from app.repositories.watchlist_repository import WatchlistRepository
from app.routers import watchlists
from app.services.watchlist_service import WatchlistService


async def handle_app_error(_: Request, error: AppError) -> JSONResponse:
    body = ErrorResponse(code=error.code, message=error.message)
    return JSONResponse(status_code=error.status_code, content=body.model_dump())


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Runs at startup, so exporting the schema never touches the database.
        database = Database(settings.database_path)
        database.create_schema()
        app.state.watchlist_service = WatchlistService(WatchlistRepository(database))
        yield

    app = FastAPI(title="NanoStreet watchlist API", version="0.1.0", lifespan=lifespan)
    app.add_exception_handler(AppError, handle_app_error)
    app.include_router(watchlists.router)
    return app


app = create_app()
