import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import stock_chart


@pytest.fixture(autouse=True)
def assets(upstream):
    upstream.charts = {
        "AAPL": stock_chart("AAPL", "Apple Inc."),
        "BRK-B": stock_chart("BRK-B", "Berkshire Hathaway Inc."),
        "ETH": stock_chart("ETH", "Grayscale Ethereum Mini Trust ETF", "ETF"),
        "BTC-USD": stock_chart("BTC-USD", "Bitcoin USD", "CRYPTOCURRENCY"),
    }
    upstream.coins = {
        "ethereum": {"id": "ethereum", "symbol": "eth", "name": "Ethereum"},
    }


@pytest.fixture
def watchlist(client) -> str:
    """The URL of a new, empty watchlist."""
    return f"/watchlists/{client.post('/watchlists', json={'name': 'Main'}).json()['id']}"


def add(client, watchlist: str, asset_id: str) -> httpx.Response:
    return client.post(f"{watchlist}/items", json={"asset_id": asset_id})


def saved(client, watchlist: str) -> list[str]:
    return [item["asset_id"] for item in client.get(watchlist).json()["items"]]


def failure(response: httpx.Response) -> tuple[int, str]:
    return response.status_code, response.json()["code"]


def test_eth_the_coin_and_eth_the_stock_can_both_be_added_but_only_once(
    client, watchlist
):
    assert add(client, watchlist, "stock:ETH").status_code == 201
    assert add(client, watchlist, "crypto:ethereum").status_code == 201
    assert failure(add(client, watchlist, "crypto:ethereum")) == (409, "duplicate_asset")
    assert saved(client, watchlist) == ["stock:ETH", "crypto:ethereum"]


def test_other_spellings_of_a_symbol_are_the_same_asset(client, watchlist):
    assert add(client, watchlist, "stock:BRK.B").json()["symbol"] == "BRK.B"
    assert failure(add(client, watchlist, "stock:brk-b")) == (409, "duplicate_asset")
    assert saved(client, watchlist) == ["stock:BRK-B"]


@pytest.mark.parametrize("asset_id", ["stock:NOPE", "crypto:nope", "stock:BTC-USD"])
def test_unknown_asset_is_an_error(client, watchlist, asset_id):
    assert failure(add(client, watchlist, asset_id)) == (404, "unknown_asset")
    assert saved(client, watchlist) == []


def test_provider_outage_is_not_reported_as_an_unknown_asset(
    client, upstream, watchlist
):
    upstream.yahoo_failure = lambda _: httpx.Response(500)
    upstream.coingecko_failure = lambda _: httpx.Response(429)

    for asset_id in ("stock:AAPL", "crypto:ethereum"):
        assert failure(add(client, watchlist, asset_id)) == (503, "provider_unavailable")


def test_coin_can_be_added_when_the_batch_endpoint_does_not_exist(
    client, upstream, watchlist
):
    upstream.has_markets_endpoint = False
    upstream.coin_charts["ethereum"] = {"prices": []}
    upstream.coin_searches["ethereum"] = {"coins": [upstream.coins["ethereum"]]}

    assert add(client, watchlist, "crypto:ethereum").json()["name"] == "Ethereum"
    assert failure(add(client, watchlist, "crypto:nope")) == (404, "unknown_asset")


@pytest.fixture
def ids(client, watchlist) -> list[int]:
    """Three saved items: Apple, Berkshire, Ethereum."""
    return [
        add(client, watchlist, asset_id).json()["id"]
        for asset_id in ("stock:AAPL", "stock:BRK-B", "crypto:ethereum")
    ]


def reorder(client, watchlist: str, item_ids: list[int]) -> httpx.Response:
    return client.put(f"{watchlist}/order", json={"item_ids": item_ids})


def test_new_order_survives_a_restart(client, settings, watchlist, ids):
    apple, berkshire, ethereum = ids
    assert reorder(client, watchlist, [ethereum, apple, berkshire]).status_code == 204
    with TestClient(create_app(settings)) as restarted:
        assert saved(restarted, watchlist) == [
            "crypto:ethereum",
            "stock:AAPL",
            "stock:BRK-B",
        ]


def test_stale_reorder_does_not_drop_an_item_added_by_another_phone(
    client, watchlist, ids
):
    add(client, watchlist, "stock:ETH")
    before = saved(client, watchlist)

    assert failure(reorder(client, watchlist, ids[::-1])) == (409, "stale_order")
    assert saved(client, watchlist) == before


def test_stale_reorder_does_not_bring_back_a_removed_item(client, watchlist, ids):
    client.delete(f"{watchlist}/items/{ids[0]}")

    assert failure(reorder(client, watchlist, ids[::-1])) == (409, "stale_order")
    assert saved(client, watchlist) == ["stock:BRK-B", "crypto:ethereum"]


def test_repeating_one_item_in_place_of_another_is_rejected(client, watchlist, ids):
    response = reorder(client, watchlist, [ids[0], ids[0], ids[1]])
    assert failure(response) == (409, "stale_order")


def test_an_item_can_only_be_removed_through_its_own_watchlist(client, watchlist, ids):
    other = client.post("/watchlists", json={"name": "Other"}).json()["id"]
    response = client.delete(f"/watchlists/{other}/items/{ids[0]}")
    assert failure(response) == (404, "item_not_found")
    assert len(saved(client, watchlist)) == 3
