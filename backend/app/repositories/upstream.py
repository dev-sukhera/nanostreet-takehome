import asyncio
import time
from enum import StrEnum
from typing import Any

import httpx

REQUEST_TIMEOUT_SECONDS = 4.0
MAX_CONCURRENT_REQUESTS = 10  # per provider
MAX_PAUSE_SECONDS = 60.0


class Provider(StrEnum):
    YAHOO = "yahoo"
    COINGECKO = "coingecko"


class FailureReason(StrEnum):
    TIMEOUT = "timeout"
    RATE_LIMITED = "rate_limited"
    UNAVAILABLE = "unavailable"
    BAD_RESPONSE = "bad_response"
    NOT_FOUND = "not_found"
    NO_DATA = "no_data"


_NAMES = {Provider.YAHOO: "Yahoo Finance", Provider.COINGECKO: "CoinGecko"}
_EXPLANATIONS = {
    FailureReason.TIMEOUT: "took too long to respond",
    FailureReason.RATE_LIMITED: "is limiting our requests, try again in a minute",
    FailureReason.UNAVAILABLE: "is unavailable right now",
    FailureReason.BAD_RESPONSE: "sent data we could not read",
    FailureReason.NOT_FOUND: "could not find this",
    FailureReason.NO_DATA: "has no price for this",
}


class UpstreamError(Exception):
    """Every way a provider call can fail, reduced to one reason."""

    def __init__(self, provider: Provider, reason: FailureReason):
        super().__init__(f"{provider}: {reason}")
        self.provider = provider
        self.reason = reason

    @property
    def message(self) -> str:
        return f"{_NAMES[self.provider]} {_EXPLANATIONS[self.reason]}."


class UpstreamClient:
    def __init__(self, http: httpx.AsyncClient, provider: Provider, base_url: str):
        self._http = http
        self._provider = provider
        self._base_url = base_url
        self._slots = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
        self._paused_until = 0.0

    def error(self, reason: FailureReason) -> UpstreamError:
        return UpstreamError(self._provider, reason)

    async def get_json(self, path: str, params: dict[str, Any]) -> Any:
        async with self._slots:
            if time.monotonic() < self._paused_until:
                raise self.error(FailureReason.RATE_LIMITED)
            try:
                # httpx only limits each read, so a server that drips bytes could
                # hang us forever. asyncio.timeout limits the whole request.
                async with asyncio.timeout(REQUEST_TIMEOUT_SECONDS):
                    response = await self._http.get(
                        self._base_url + path, params=params
                    )
            except (TimeoutError, httpx.TimeoutException) as error:
                raise self.error(FailureReason.TIMEOUT) from error
            except httpx.HTTPError as error:
                raise self.error(FailureReason.UNAVAILABLE) from error

        if response.status_code == 404:
            raise self.error(FailureReason.NOT_FOUND)
        if response.status_code == 429:
            self._pause(response.headers.get("retry-after", ""))
            raise self.error(FailureReason.RATE_LIMITED)
        if response.status_code != 200:
            raise self.error(FailureReason.UNAVAILABLE)
        try:
            return response.json()
        except ValueError as error:  # e.g. an HTML error page sent with status 200
            raise self.error(FailureReason.BAD_RESPONSE) from error

    def _pause(self, retry_after: str) -> None:
        """Calling again before the provider's own deadline only extends the block."""
        if retry_after.isascii() and retry_after.isdigit():
            seconds = min(float(retry_after), MAX_PAUSE_SECONDS)
            self._paused_until = time.monotonic() + seconds


def clean_text(value: Any) -> str | None:
    """Providers send null, "" and occasionally the wrong type for text fields."""
    if not isinstance(value, str):
        return None
    return value.strip() or None
