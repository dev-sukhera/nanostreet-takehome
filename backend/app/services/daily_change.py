"""The one place that defines "daily change".

Stocks: the latest price against the previous available daily close.
Crypto: the latest price against the price 24 hours earlier.
"""

from datetime import timedelta

from app.prices import PricePoint, Quote, finite_number
from app.repositories.coingecko import CoinSnapshot
from app.repositories.yahoo import DailyPrices

DAY = timedelta(hours=24)
# CoinGecko's chart has a point about every hour, so the closest one to "24 hours
# ago" should be well within this. If not, there is a hole and no fair comparison.
MAX_DISTANCE_FROM_24H = timedelta(hours=2)


def stock_quote(prices: DailyPrices) -> Quote | None:
    if not prices.points:
        return None
    # Days without a price are already gone, so `previous` may be more than one
    # session back. Its date tells the user so.
    previous = prices.points[-2] if len(prices.points) > 1 else None
    return _quote(prices.points[-1], previous, prices.currency)


def coin_quote(snapshot: CoinSnapshot) -> Quote:
    latest = _at(snapshot.price, snapshot.time)
    previous = None
    if snapshot.change_24h is not None and snapshot.price > snapshot.change_24h:
        previous = _at(snapshot.price - snapshot.change_24h, snapshot.time - DAY)
    return _quote(latest, previous, "USD")


def coin_quote_from_history(points: list[PricePoint]) -> Quote | None:
    if not points:
        return None
    latest = points[-1]
    day_ago = latest.time - DAY
    closest = min(points, key=lambda point: abs(point.time - day_ago))
    in_range = abs(closest.time - day_ago) <= MAX_DISTANCE_FROM_24H
    return _quote(latest, closest if in_range else None, "USD")


def _at(value: float, time) -> PricePoint:
    return PricePoint(value, time.date(), time)


def _quote(
    latest: PricePoint, previous: PricePoint | None, currency: str | None
) -> Quote:
    percent = None
    if previous is not None:
        # finite_number: dividing by an extremely small price can reach infinity.
        percent = finite_number((latest.value / previous.value - 1) * 100)
    return Quote(latest, previous, percent, currency)
