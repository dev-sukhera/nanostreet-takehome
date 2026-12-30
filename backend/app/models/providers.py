from pydantic import BaseModel

from app.assets import AssetType
from app.repositories.upstream import FailureReason, Provider, UpstreamError

_PROVIDERS = {
    Provider.YAHOO: ("Yahoo Finance", AssetType.STOCK),
    Provider.COINGECKO: ("CoinGecko", AssetType.CRYPTO),
}
_EXPLANATIONS = {
    FailureReason.TIMEOUT: "took too long to respond",
    FailureReason.RATE_LIMITED: "is limiting our requests, try again in a minute",
    FailureReason.UNAVAILABLE: "is unavailable right now",
    FailureReason.BAD_RESPONSE: "sent data we could not read",
    FailureReason.NOT_FOUND: "could not find this",
}


class ProviderFailure(BaseModel):
    provider: Provider
    asset_type: AssetType  # which kind of asset is affected
    reason: FailureReason
    message: str

    @classmethod
    def from_error(cls, error: UpstreamError) -> "ProviderFailure":
        name, asset_type = _PROVIDERS[error.provider]
        return cls(
            provider=error.provider,
            asset_type=asset_type,
            reason=error.reason,
            message=f"{name} {_EXPLANATIONS[error.reason]}.",
        )
