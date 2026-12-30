import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    yahoo_base_url: str
    coingecko_base_url: str
    database_path: str
    quote_cache_seconds: float = 60.0

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            yahoo_base_url=os.getenv(
                "YAHOO_BASE_URL", "https://query1.finance.yahoo.com"
            ).rstrip("/"),
            coingecko_base_url=os.getenv(
                "COINGECKO_BASE_URL", "https://api.coingecko.com/api/v3"
            ).rstrip("/"),
            database_path=os.getenv("DATABASE_PATH", str(BACKEND_DIR / "watchlists.db")),
            quote_cache_seconds=float(os.getenv("QUOTE_CACHE_SECONDS", "60")),
        )
