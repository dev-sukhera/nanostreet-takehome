class AppError(Exception):
    """An expected failure. `code` is stable for clients; `message` is for people."""

    status_code = 400
    code = "bad_request"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class WatchlistNotFound(AppError):
    status_code = 404
    code = "watchlist_not_found"


class DuplicateWatchlistName(AppError):
    status_code = 409
    code = "duplicate_watchlist_name"


class ItemNotFound(AppError):
    status_code = 404
    code = "item_not_found"


class UnknownAsset(AppError):
    status_code = 404
    code = "unknown_asset"


class DuplicateAsset(AppError):
    status_code = 409
    code = "duplicate_asset"


class StaleOrder(AppError):
    status_code = 409
    code = "stale_order"


class ProviderUnavailable(AppError):
    """We could not ask, which is not the same as the asset being unknown."""

    status_code = 503
    code = "provider_unavailable"
