import httpx
import pytest

from app.repositories.yahoo import to_display_symbol, to_yahoo_symbol
from tests.conftest import fixture


def search(client, query: str) -> dict:
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    return response.json()


def time_out(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("too slow", request=request)


@pytest.fixture
def eth(upstream):
    upstream.stock_searches["ETH"] = fixture("yahoo_search_eth.json")
    upstream.charts["ETH"] = fixture("yahoo_chart_eth.json")
    upstream.coin_searches["ETH"] = fixture("coingecko_search_eth.json")


@pytest.mark.parametrize("query", ["BRK.B", "brk.b", "BRK-B"])
def test_brk_b_is_found_and_shown_with_a_dot(client, upstream, query):
    # Searching Yahoo for the dotted form really does return only options and an ETF.
    upstream.stock_searches["BRK.B"] = fixture("yahoo_search_brk_dot_b.json")
    upstream.stock_searches["BRK-B"] = fixture("yahoo_search_brk_dash_b.json")
    upstream.charts["BRK-B"] = {"chart": {"result": [{"meta": {"symbol": "BRK-B"}}]}}

    first = search(client, query)["results"][0]

    assert (first["asset_id"], first["symbol"]) == ("stock:BRK-B", "BRK.B")


def test_exchange_suffixes_are_not_mistaken_for_share_classes():
    for symbol in ("VOD.L", "7203.T", "RY.TO", "RCI-B.TO", "BTC-USD"):
        assert to_yahoo_symbol(symbol) == symbol
        assert to_display_symbol(symbol) == symbol


def test_eth_returns_the_coin_and_the_stock_as_different_assets(client, eth):
    body = search(client, "ETH")

    found = {r["asset_id"]: r for r in body["results"]}
    assert found["stock:ETH"]["name"] == "Grayscale Ethereum Mini Trust ETF"
    assert found["stock:ETH"]["exchange"] == "NYSEArca"
    assert found["crypto:ethereum"]["market_cap_rank"] == 2
    # Yahoo's own ETH-USD would be a second, duplicate Ethereum.
    assert "stock:ETH-USD" not in found
    assert body["failures"] == []


def test_yahoo_failing_still_returns_coins_and_says_why(client, upstream, eth):
    upstream.yahoo_failure = time_out

    body = search(client, "ETH")

    assert {r["asset_type"] for r in body["results"]} == {"crypto"}
    [failure] = body["failures"]
    assert (failure["asset_type"], failure["reason"]) == ("stock", "timeout")


def test_coingecko_failing_still_returns_stocks_and_says_why(client, upstream, eth):
    upstream.coingecko_failure = lambda _: httpx.Response(
        429, json=fixture("coingecko_429.json")
    )

    body = search(client, "ETH")

    assert [r["asset_id"] for r in body["results"]] == ["stock:ETH"]
    [failure] = body["failures"]
    assert (failure["asset_type"], failure["reason"]) == ("crypto", "rate_limited")


@pytest.mark.parametrize(
    "bad_response",
    [
        httpx.Response(200, text="<html>Please try later</html>"),
        httpx.Response(200, json=[]),
        httpx.Response(200, json={"quotes": None, "coins": "oops"}),
    ],
)
def test_unreadable_responses_are_failures_not_empty_results(
    client, upstream, bad_response
):
    upstream.yahoo_failure = lambda _: bad_response
    upstream.coingecko_failure = lambda _: bad_response

    body = search(client, "apple")

    assert body["results"] == []
    assert [f["reason"] for f in body["failures"]] == ["bad_response", "bad_response"]


def test_one_malformed_row_does_not_hide_the_good_ones(client, upstream):
    upstream.stock_searches["acme corp"] = {
        "quotes": [
            None,
            {"quoteType": ["EQUITY"], "symbol": "ODD"},
            {"quoteType": "EQUITY", "symbol": None},
            {"quoteType": "EQUITY", "symbol": "ACME"},
        ]
    }
    [result] = search(client, "acme corp")["results"]
    assert (result["symbol"], result["name"], result["exchange"]) == (
        "ACME",
        "ACME",
        None,
    )
