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
