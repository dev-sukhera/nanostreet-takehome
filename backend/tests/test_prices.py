import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from app.assets import Asset, AssetType
from app.repositories.database import Database
from app.repositories.watchlist_repository import WatchlistRepository
from tests.conftest import fixture

NOW = datetime(2026, 12, 30, 15, 0, tzinfo=UTC)


def chart(closes: list, currency: str = "USD", **meta) -> dict:
    """One daily bar per close, the last one today."""
    first = NOW - timedelta(days=len(closes) - 1)
    timestamps = [int((first + timedelta(days=i)).timestamp()) for i in range(len(closes))]
    result = {
        "meta": {"currency": currency, "exchangeTimezoneName": "America/New_York", **meta},
        "timestamp": timestamps,
        "indicators": {"quote": [{"close": closes}]},
    }
    return {"chart": {"result": [result], "error": None}}


def coin(coin_id: str, price, change) -> dict:
    return {
        "id": coin_id,
        "symbol": coin_id[:3],
        "name": coin_id,
        "current_price": price,
        "price_change_24h": change,
        "last_updated": "2026-12-30T15:00:00.000Z",
    }


@pytest.fixture
def open_list(client, settings):
    """Saves the given asset ids directly, then opens the list through the API."""

    def save_and_open(*asset_ids: str) -> dict[str, dict]:
        repository = WatchlistRepository(Database(settings.database_path))
        watchlist_id = repository.create(f"List of {len(asset_ids)}").id
        for asset_id in asset_ids:
            kind, _, provider_id = asset_id.partition(":")
            asset = Asset(AssetType(kind), provider_id, provider_id, f"{provider_id} name")
            repository.add_item(watchlist_id, asset)
        response = client.get(f"/watchlists/{watchlist_id}")
        assert response.status_code == 200
        items = response.json()["items"]
        assert [item["asset_id"] for item in items] == list(asset_ids)
        save_and_open.url = f"/watchlists/{watchlist_id}"
        return {item["asset_id"]: item for item in items}

    return save_and_open


def test_before_the_first_trade_the_last_two_real_closes_are_compared(
    upstream, open_list
):
    """Real BRK-A data: today's bar is null, and chartPreviousClose is 829,700."""
    upstream.charts["BRK-A"] = fixture("yahoo_chart_brk_a_null_last_bar.json")

    item = open_list("stock:BRK-A")["stock:BRK-A"]

    assert item["status"] == "ok"
    assert (item["latest"]["value"], item["latest"]["date"]) == (885075, "2026-12-29")
    assert (item["previous"]["value"], item["previous"]["date"]) == (
        884805,
        "2026-12-28",
    )
    assert item["change_percent"] == pytest.approx(0.0305, abs=0.0001)


def test_gaps_and_zeros_are_skipped_and_the_dates_show_it(upstream, open_list):
    upstream.charts["GAP"] = chart([100, None, 0, 110])

    item = open_list("stock:GAP")["stock:GAP"]

    assert item["change_percent"] == pytest.approx(10)
    assert item["previous"]["date"] == "2026-12-27"


@pytest.mark.parametrize(
    ("body", "status", "price"),
    [
        (chart([42]), "partial", 42),
        (chart([None, None]), "unavailable", None),
        ({"chart": {"result": [{"meta": {}}]}}, "unavailable", None),
    ],
)
def test_missing_prices_are_null_with_a_reason(
    upstream, open_list, body, status, price
):
    upstream.charts["NEW"] = body

    item = open_list("stock:NEW")["stock:NEW"]

    assert item["status"] == status
    assert (item["latest"] and item["latest"]["value"]) == price
    assert item["previous"] is None
    assert item["change_percent"] is None
    assert item["problem"]["reason"] == "no_data"


def test_coin_change_is_against_24_hours_earlier(upstream, open_list):
    upstream.coins = {
        "pepe": coin("pepe", 0.0000033, 0.0000003),
        "quiet": coin("quiet", 5, None),
    }
    items = open_list("crypto:pepe", "crypto:quiet")

    pepe = items["crypto:pepe"]
    assert pepe["change_percent"] == pytest.approx(10)
    assert pepe["previous"]["value"] == pytest.approx(0.000003)
    assert pepe["previous"]["time"] == "2026-12-29T15:00:00Z"
    assert items["crypto:quiet"]["status"] == "partial"
    assert items["crypto:quiet"]["change_percent"] is None


def test_real_coin_data_matches_coingeckos_own_percentage(upstream, open_list):
    """Also: an id CoinGecko leaves out of its answer still appears in the list."""
    rows = {row["id"]: row for row in fixture("coingecko_markets_missing_unknown_id.json")}
    upstream.coins = rows

    items = open_list(*(f"crypto:{coin_id}" for coin_id in rows), "crypto:zzzz-nope")

    for coin_id, row in rows.items():
        assert items[f"crypto:{coin_id}"]["change_percent"] == pytest.approx(
            row["price_change_percentage_24h"], abs=0.01
        )
    assert items["crypto:zzzz-nope"]["problem"]["reason"] == "not_found"


def timeout(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("too slow", request=request)


def test_yahoo_failing_keeps_the_whole_list_and_says_why(upstream, open_list):
    upstream.coins = {"ethereum": coin("ethereum", 1500, 15)}
    upstream.yahoo_failure = timeout

    items = open_list("stock:AAPL", "crypto:ethereum")

    assert items["crypto:ethereum"]["status"] == "ok"
    apple = items["stock:AAPL"]
    assert (apple["name"], apple["status"]) == ("AAPL name", "unavailable")
    assert (apple["latest"], apple["change_percent"]) == (None, None)
    assert apple["problem"] == {
        "reason": "timeout",
        "message": "Yahoo Finance took too long to respond.",
    }


def test_coingecko_failing_keeps_the_whole_list_and_is_not_asked_again(
    upstream, open_list
):
    upstream.charts["AAPL"] = chart([100, 101])
    upstream.coingecko_failure = lambda _: httpx.Response(429)

    items = open_list("stock:AAPL", "crypto:ethereum", "crypto:pepe")

    assert items["stock:AAPL"]["status"] == "ok"
    for coin_id in ("crypto:ethereum", "crypto:pepe"):
        assert items[coin_id]["problem"]["reason"] == "rate_limited"
    # No falling back to one request per coin while we are being rate limited.
    assert upstream.count("coingecko.invalid") == 1


def test_one_broken_stock_does_not_affect_the_others(upstream, open_list):
    upstream.charts["GOOD"] = chart([100, 101])
    upstream.charts["BROKEN"] = {"chart": {"result": "surprise"}}
    lengths_differ = chart([100, 101])
    lengths_differ["chart"]["result"][0]["timestamp"].pop()
    upstream.charts["UNEVEN"] = lengths_differ

    items = open_list("stock:BROKEN", "stock:UNEVEN", "stock:GOOD", "stock:GONE")

    assert items["stock:GOOD"]["change_percent"] == pytest.approx(1)
    assert [item["problem"] and item["problem"]["reason"] for item in items.values()] == [
        "bad_response",
        "bad_response",
        None,
        "not_found",
    ]


def test_coins_missing_from_the_batch_are_fetched_one_by_one(upstream, open_list):
    hours_ago = lambda hours: (NOW - timedelta(hours=hours)).timestamp() * 1000  # noqa: E731
    upstream.has_markets_endpoint = False
    upstream.coin_charts = {
        "ethereum": {"prices": [[hours_ago(48), 1], [hours_ago(24.5), 100], [hours_ago(0), 90]]},
        # Nothing near 24 hours ago, so there is nothing fair to compare with.
        "holey": {"prices": [[10**400, 1], [hours_ago(40), 100], [hours_ago(1), None], [hours_ago(0), 90]]},
    }

    items = open_list("crypto:ethereum", "crypto:holey")

    assert items["crypto:ethereum"]["change_percent"] == pytest.approx(-10)
    assert items["crypto:holey"]["status"] == "partial"


def test_20_stocks_and_10_coins_take_21_requests_then_none(
    client, upstream, open_list
):
    stocks = [f"S{i}" for i in range(20)]
    coins = [f"c{i}" for i in range(10)]
    upstream.charts = {symbol: chart([100, 101]) for symbol in stocks}
    upstream.coins = {coin_id: coin(coin_id, 10, 1) for coin_id in coins}

    items = open_list(*(f"stock:{s}" for s in stocks), *(f"crypto:{c}" for c in coins))
    assert {item["status"] for item in items.values()} == {"ok"}
    assert len(upstream.requests) == 21

    client.get(open_list.url)
    assert len(upstream.requests) == 21


def test_adding_a_search_result_does_not_ask_the_provider_again(client, upstream):
    row = coin("pepe", 1, 0)
    upstream.coin_searches["pepe"] = {"coins": [row]}
    client.get("/search", params={"q": "pepe"})
    client.post("/watchlists", json={"name": "Coins"})
    before = len(upstream.requests)

    added = client.post("/watchlists/1/items", json={"asset_id": "crypto:pepe"})

    assert added.status_code == 201
    assert len(upstream.requests) == before


def test_exported_schema_is_up_to_date(client, settings):
    from app.config import BACKEND_DIR

    exported = json.loads((BACKEND_DIR / "openapi.json").read_text())
    assert exported == client.app.openapi(), "run: uv run python -m scripts.export_openapi"
