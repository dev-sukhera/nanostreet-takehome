from pydantic import BaseModel

from app.assets import AssetType
from app.repositories.upstream import FailureReason, Provider, UpstreamError

_ASSET_TYPES = {
    Provider.YAHOO: AssetType.STOCK,
    Provider.COINGECKO: AssetType.CRYPTO,
}


class ProviderFailure(BaseModel):
    provider: Provider
    asset_type: AssetType  # which kind of asset is affected
    reason: FailureReason
    message: str

    @classmethod
    def from_error(cls, error: UpstreamError) -> "ProviderFailure":
        return cls(
            provider=error.provider,
            asset_type=_ASSET_TYPES[error.provider],
            reason=error.reason,
            message=error.message,
        )
