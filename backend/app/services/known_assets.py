from app.assets import Asset

MAX_ASSETS = 5_000


class KnownAssets:
    """Assets a provider has just shown us in a search.

    Adding one of them needs no second check. That matters for CoinGecko, whose free
    limit would otherwise be used up by adding a few coins in a row.
    """

    def __init__(self) -> None:
        self._assets: dict[str, Asset] = {}

    def remember(self, assets: list[Asset]) -> None:
        if len(self._assets) + len(assets) > MAX_ASSETS:
            self._assets.clear()
        self._assets.update({asset.asset_id: asset for asset in assets})

    def get(self, asset_id: str) -> Asset | None:
        return self._assets.get(asset_id)
