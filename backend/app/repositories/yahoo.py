import re
from typing import Any
from urllib.parse import quote

from app.assets import Asset, AssetType
from app.repositories.upstream import (
    FailureReason,
    UpstreamClient,
    UpstreamError,
    clean_text,
)

# Yahoo search also returns options, futures, indexes and its own crypto pairs.
# ETFs count as stocks: "ETH the stock" is one.
STOCK_TYPES = {"EQUITY", "ETF"}

# Yahoo writes share classes with a dash (BRK-B). Only A and B are translated,
# because a dot usually marks an exchange instead: VOD.L, 7203.T, RY.TO.
_CLASS_WITH_DOT = re.compile(r"^([A-Z]{1,5})\.([AB])$")
_CLASS_WITH_DASH = re.compile(r"^([A-Z]{1,5})-([AB])$")


def to_yahoo_symbol(text: str) -> str:
    """BRK.B -> BRK-B. Anything else is returned unchanged."""
    match = _CLASS_WITH_DOT.match(text.upper())
    return f"{match[1]}-{match[2]}" if match else text


def to_display_symbol(yahoo_symbol: str) -> str:
    """BRK-B -> BRK.B. Anything else is returned unchanged."""
    return _CLASS_WITH_DASH.sub(r"\1.\2", yahoo_symbol)


class YahooRepository:
    def __init__(self, client: UpstreamClient):
        self._client = client

    async def search(self, query: str) -> list[Asset]:
        body = await self._client.get_json(
            "/v1/finance/search",
            {"q": to_yahoo_symbol(query), "quotesCount": 20, "newsCount": 0},
        )
        quotes = body.get("quotes") if isinstance(body, dict) else None
        if not isinstance(quotes, list):
            raise self._client.error(FailureReason.BAD_RESPONSE)
        return [asset for quote_ in quotes if (asset := _search_result(quote_))]

    async def find(self, symbol: str) -> Asset | None:
        """Looks up one exact symbol. None means Yahoo has no such stock."""
        yahoo_symbol = to_yahoo_symbol(symbol).upper()
        try:
            meta = (await self._chart(yahoo_symbol))["meta"]
        except UpstreamError as error:
            if error.reason is FailureReason.NOT_FOUND:
                return None
            raise
        # BTC-USD and ^GSPC have charts too, but they are not stocks.
        if meta.get("instrumentType", "EQUITY") not in STOCK_TYPES:
            return None
        provider_id = clean_text(meta.get("symbol")) or yahoo_symbol
        symbol = to_display_symbol(provider_id)
        return Asset(
            asset_type=AssetType.STOCK,
            provider_id=provider_id,
            symbol=symbol,
            name=clean_text(meta.get("longName"))
            or clean_text(meta.get("shortName"))
            or symbol,
            exchange=clean_text(meta.get("fullExchangeName"))
            or clean_text(meta.get("exchangeName")),
        )

    async def _chart(self, yahoo_symbol: str) -> dict[str, Any]:
        """Returns chart.result[0], which always has a `meta` object."""
        body = await self._client.get_json(
            f"/v8/finance/chart/{quote(yahoo_symbol, safe='')}",
            {"range": "1mo", "interval": "1d"},
        )
        chart = body.get("chart") if isinstance(body, dict) else None
        if not isinstance(chart, dict):
            raise self._client.error(FailureReason.BAD_RESPONSE)
        error = chart.get("error")
        if isinstance(error, dict) and error.get("code") == "Not Found":
            raise self._client.error(FailureReason.NOT_FOUND)
        match chart.get("result"):
            case [{"meta": dict()} as result, *_]:
                return result
        raise self._client.error(FailureReason.BAD_RESPONSE)


def _search_result(quote_: Any) -> Asset | None:
    """None for anything that is not a usable stock, so one bad row is skipped."""
    if not isinstance(quote_, dict) or quote_.get("quoteType") not in STOCK_TYPES:
        return None
    provider_id = clean_text(quote_.get("symbol"))
    if provider_id is None:
        return None
    symbol = to_display_symbol(provider_id)
    return Asset(
        asset_type=AssetType.STOCK,
        provider_id=provider_id,
        symbol=symbol,
        name=clean_text(quote_.get("longname"))
        or clean_text(quote_.get("shortname"))
        or symbol,
        exchange=clean_text(quote_.get("exchDisp"))
        or clean_text(quote_.get("exchange")),
    )
