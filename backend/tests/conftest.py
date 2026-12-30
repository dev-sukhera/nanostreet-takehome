import json
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

FIXTURES = Path(__file__).parent / "fixtures"

YAHOO_NOT_FOUND = {
    "chart": {"result": None, "error": {"code": "Not Found", "description": "No data"}}
}


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text())


def stock_chart(symbol: str, name: str, instrument_type: str = "EQUITY") -> Any:
    meta = {"symbol": symbol, "longName": name, "instrumentType": instrument_type}
    return {"chart": {"result": [{"meta": meta}], "error": None}}


class FakeUpstream:
    """Stands in for both providers. By default they work but know no assets."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.stock_searches: dict[str, Any] = {}
        self.coin_searches: dict[str, Any] = {}
        self.charts: dict[str, Any] = {}
        self.coins: dict[str, Any] = {}  # rows of /coins/markets, by id
        self.coin_charts: dict[str, Any] = {}
        self.has_markets_endpoint = True
        # Set to a function to make a whole provider misbehave.
        self.yahoo_failure: Callable[[httpx.Request], httpx.Response] | None = None
        self.coingecko_failure: Callable[[httpx.Request], httpx.Response] | None = None

    def count(self, host: str) -> int:
        return sum(request.url.host == host for request in self.requests)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.url.host == "yahoo.invalid":
            return (self.yahoo_failure or self._yahoo)(request)
        if request.url.host == "coingecko.invalid":
            return (self.coingecko_failure or self._coingecko)(request)
        raise AssertionError(f"Unexpected request to {request.url}")

    def _yahoo(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/finance/search":
            body = self.stock_searches.get(request.url.params["q"], {"quotes": []})
            return httpx.Response(200, json=body)
        symbol = request.url.path.removeprefix("/v8/finance/chart/")
        if symbol in self.charts:
            return httpx.Response(200, json=self.charts[symbol])
        return httpx.Response(404, json=YAHOO_NOT_FOUND)

    def _coingecko(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/search":
            body = self.coin_searches.get(request.url.params["query"], {"coins": []})
            return httpx.Response(200, json=body)
        if request.url.path == "/coins/markets" and self.has_markets_endpoint:
            ids = request.url.params["ids"].split(",")
            # Like the real one, it leaves unknown ids out without saying so.
            return httpx.Response(200, json=[self.coins[i] for i in ids if i in self.coins])
        coin_id = request.url.path.removeprefix("/coins/").removesuffix("/market_chart")
        if coin_id in self.coin_charts:
            return httpx.Response(200, json=self.coin_charts[coin_id])
        return httpx.Response(404, json={"error": "coin not found"})


@pytest.fixture
def upstream() -> FakeUpstream:
    return FakeUpstream()


@pytest.fixture
def settings(tmp_path) -> Settings:
    # .invalid never resolves, so even a mistake here cannot reach a real provider.
    return Settings(
        yahoo_base_url="http://yahoo.invalid",
        coingecko_base_url="http://coingecko.invalid",
        database_path=str(tmp_path / "test.db"),
    )


@pytest.fixture
def client(settings, upstream) -> Iterator[TestClient]:
    app = create_app(settings, transport=httpx.MockTransport(upstream))
    with TestClient(app) as test_client:
        yield test_client
