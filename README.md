# NanoStreet watchlist

A watchlist app for stocks and crypto: a FastAPI backend and an Expo mobile app.

## Backend

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/), which also
installs the right Python version. From the repository root:

```sh
cd backend
uv sync
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Interactive API docs: http://localhost:8000/docs

| Variable | Default |
| --- | --- |
| `YAHOO_BASE_URL` | `https://query1.finance.yahoo.com` |
| `COINGECKO_BASE_URL` | `https://api.coingecko.com/api/v3` |
| `DATABASE_PATH` | `backend/watchlists.db` |
| `QUOTE_CACHE_SECONDS` | `60` |

### Tests

```sh
cd backend
uv run pytest
```

### Export the OpenAPI schema

```sh
cd backend
uv run python -m scripts.export_openapi
```

### Measure upstream requests

Opens a list of 20 stocks and 10 coins twice, using the real providers:

```sh
cd backend
uv run python -m scripts.measure_upstream
```
