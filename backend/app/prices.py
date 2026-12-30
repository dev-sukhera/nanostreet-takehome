"""Price types, and the checks that decide whether a provider's value is usable."""

import math
from dataclasses import dataclass
from datetime import UTC, date, datetime, tzinfo
from typing import Any


@dataclass(frozen=True)
class PricePoint:
    value: float
    date: date  # in the exchange's timezone for stocks, UTC for crypto
    time: datetime | None = None  # None when only the day is known


@dataclass(frozen=True)
class Quote:
    latest: PricePoint
    previous: PricePoint | None
    change_percent: float | None
    currency: str | None


def finite_number(value: Any) -> float | None:
    """None for null, text, booleans, NaN and infinity."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def valid_price(value: Any) -> float | None:
    """Zero and negative prices mean "no data", so they count as missing too."""
    number = finite_number(value)
    return number if number is not None and number > 0 else None


def time_from_epoch(seconds: Any, timezone: tzinfo = UTC) -> datetime | None:
    """0 is a placeholder for "unknown", not a price from 1970."""
    number = finite_number(seconds)
    if number is None or number <= 0:
        return None
    try:
        return datetime.fromtimestamp(number, timezone)
    except (OverflowError, OSError, ValueError):
        return None
