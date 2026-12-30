"""Counts real upstream requests for a list of 20 stocks and 10 coins.

Run from backend/: uv run python -m scripts.measure_upstream
"""

import tempfile
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from app.assets import Asset, AssetType
from app.config import Settings
from app.main import create_app
from app.repositories.database import Database
from app.repositories.watchlist_repository import WatchlistRepository

STOCKS = (
    "AAPL MSFT NVDA AMZN GOOG META TSLA BRK-B JPM V "
    "MA UNH HD PG XOM KO PEP COST WMT DIS"
).split()
COINS = (
    "bitcoin ethereum solana ripple dogecoin cardano tron litecoin pepe shiba-inu"
).split()


class CountingTransport(httpx.AsyncHTTPTransport):
    def __init__(self) -> None:
        super().__init__()
        self.hosts: Counter[str] = Counter()

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.hosts[request.url.host] += 1
        return await super().handle_async_request(request)


def main() -> None:
    transport = CountingTransport()
    with tempfile.TemporaryDirectory() as folder:
        path = str(Path(folder) / "measure.db")
        settings = replace(Settings.from_env(), database_path=path)
        with TestClient(create_app(settings, transport)) as client:
            repository = WatchlistRepository(Database(path))
            watchlist_id = repository.create("Measure").id
            for kind, ids in ((AssetType.STOCK, STOCKS), (AssetType.CRYPTO, COINS)):
                for asset_id in ids:
                    repository.add_item(
                        watchlist_id, Asset(kind, asset_id, asset_id, asset_id)
                    )
            for label in ("First open", "Second open"):
                transport.hosts.clear()
                started = time.perf_counter()
                items = client.get(f"/watchlists/{watchlist_id}").json()["items"]
                seconds = time.perf_counter() - started
                statuses = Counter(item["status"] for item in items)
                print(
                    f"{label}: {transport.hosts.total()} requests "
                    f"{dict(transport.hosts)}, {seconds:.2f}s, items {dict(statuses)}"
                )


if __name__ == "__main__":
    main()
