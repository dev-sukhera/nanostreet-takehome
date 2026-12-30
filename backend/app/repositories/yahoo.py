import re
from dataclasses import dataclass
from datetime import UTC, date, timedelta, timezone, tzinfo
from typing import Any
from urllib.parse import quote
from zoneinfo import ZoneInfo

from app.assets import Asset, AssetType
from app.prices import PricePoint, finite_number, time_from_epoch, valid_price
from app.repositories.upstream import (
    FailureReason,
    UpstreamClient,
    UpstreamError,
    clean_text,
)

# Yahoo search also returns options, futures, indexes and its own crypto pairs.
# ETFs count as stocks: "ETH the stock" is one.
# A tuple, not a set: looking up a malformed value such as [] in a set would crash.
STOCK_TYPES = ("EQUITY", "ETF")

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


@dataclass(frozen=True)
class DailyPrices:
    currency: str | None  # as Yahoo writes it: "GBp" is pence, not pounds
    points: list[PricePoint]  # oldest first, at most one per day, no gaps filled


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
        if (meta.get("instrumentType") or "EQUITY") not in STOCK_TYPES:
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

    async def daily_prices(self, yahoo_symbol: str) -> DailyPrices:
        chart = await self._chart(yahoo_symbol)
        meta = chart["meta"]
        exchange_timezone = _timezone(meta)

        by_day: dict[date, PricePoint] = {}
        for timestamp, close in self._bars(chart):
            opened = time_from_epoch(timestamp, exchange_timezone)
            price = valid_price(close)
            if opened and price:
                by_day[opened.date()] = PricePoint(price, opened.date())

        # Before a stock's first trade of the day its last bar is null, while this
        # price still carries the time of the last real trade. We deliberately do not
        # use meta.chartPreviousClose: it is the close before the whole range.
        price = valid_price(meta.get("regularMarketPrice"))
        traded = time_from_epoch(meta.get("regularMarketTime"), exchange_timezone)
        if price and traded and traded.date() >= max(by_day, default=traded.date()):
            by_day[traded.date()] = PricePoint(price, traded.date(), traded)

        return DailyPrices(
            currency=clean_text(meta.get("currency")),
            points=[by_day[day] for day in sorted(by_day)],
        )

    def _bars(self, chart: dict[str, Any]) -> list[tuple[Any, Any]]:
        """(timestamp, close) pairs. Yahoo leaves both out when it has no bars."""
        timestamps = chart.get("timestamp") or []
        match chart.get("indicators"):
            case {"quote": [{"close": list() as closes}, *_]}:
                pass
            case _:
                closes = []
        # With different lengths we cannot tell which day a price belongs to.
        if not isinstance(timestamps, list) or len(timestamps) != len(closes):
            raise self._client.error(FailureReason.BAD_RESPONSE)
        return list(zip(timestamps, closes))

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


def _timezone(meta: dict[str, Any]) -> tzinfo:
    try:
        return ZoneInfo(meta["exchangeTimezoneName"])
    except (KeyError, TypeError, ValueError, OSError):  # missing or unknown name
        offset = finite_number(meta.get("gmtoffset"))
        if offset is not None and abs(offset) < 24 * 60 * 60:
            return timezone(timedelta(seconds=offset))
        return UTC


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
