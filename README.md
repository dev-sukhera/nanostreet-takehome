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

### See what happens when a provider fails

Stop the backend and start it with one provider pointed at an address where nothing
answers, then refresh the watchlist in the app:

```sh
cd backend
YAHOO_BASE_URL=http://localhost:9 uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Use `COINGECKO_BASE_URL=http://localhost:9` for the other one.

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

## Mobile app

Requires Node.js 22 or newer. Start the backend first (see above), then in a second
terminal, from the repository root:

```sh
cd mobile
npm ci
npm run web
```

The app opens at http://localhost:8081. `npm run ios` and `npm run android` open a
simulator instead, if you have one.

The app looks for the backend at `http://localhost:8000`. A phone or an Android emulator
needs a different address:

```sh
# Android emulator
EXPO_PUBLIC_API_URL=http://10.0.2.2:8000 npm run android
# A real phone with Expo Go: use your computer's address on the same Wi-Fi
EXPO_PUBLIC_API_URL=http://192.168.1.20:8000 npm start
```

### Tests

```sh
cd mobile
npm test
npm run typecheck
```

### Regenerate the TypeScript types

After changing the backend's API, from the repository root:

```sh
(cd backend && uv run python -m scripts.export_openapi)
(cd mobile && npm run generate:api)
```
