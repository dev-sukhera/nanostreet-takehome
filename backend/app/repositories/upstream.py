import asyncio
from enum import StrEnum
from typing import Any

import httpx

REQUEST_TIMEOUT_SECONDS = 4.0


class Provider(StrEnum):
    YAHOO = "yahoo"
    COINGECKO = "coingecko"


class FailureReason(StrEnum):
    TIMEOUT = "timeout"
    RATE_LIMITED = "rate_limited"
    UNAVAILABLE = "unavailable"
    BAD_RESPONSE = "bad_response"
    NOT_FOUND = "not_found"


_NAMES = {Provider.YAHOO: "Yahoo Finance", Provider.COINGECKO: "CoinGecko"}
_EXPLANATIONS = {
    FailureReason.TIMEOUT: "took too long to respond",
    FailureReason.RATE_LIMITED: "is limiting our requests, try again in a minute",
    FailureReason.UNAVAILABLE: "is unavailable right now",
    FailureReason.BAD_RESPONSE: "sent data we could not read",
    FailureReason.NOT_FOUND: "could not find this",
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

    def error(self, reason: FailureReason) -> UpstreamError:
        return UpstreamError(self._provider, reason)

    async def get_json(self, path: str, params: dict[str, Any]) -> Any:
        try:
            # httpx only limits each read, so a server that drips bytes could hang
            # us forever. asyncio.timeout limits the whole request.
            async with asyncio.timeout(REQUEST_TIMEOUT_SECONDS):
                response = await self._http.get(self._base_url + path, params=params)
        except (TimeoutError, httpx.TimeoutException) as error:
            raise self.error(FailureReason.TIMEOUT) from error
        except httpx.HTTPError as error:
            raise self.error(FailureReason.UNAVAILABLE) from error

        if response.status_code == 404:
            raise self.error(FailureReason.NOT_FOUND)
        if response.status_code == 429:
            raise self.error(FailureReason.RATE_LIMITED)
        if response.status_code != 200:
            raise self.error(FailureReason.UNAVAILABLE)
        try:
            return response.json()
        except ValueError as error:  # e.g. an HTML error page sent with status 200
            raise self.error(FailureReason.BAD_RESPONSE) from error


def clean_text(value: Any) -> str | None:
    """Providers send null, "" and occasionally the wrong type for text fields."""
    if not isinstance(value, str):
        return None
    return value.strip() or None
