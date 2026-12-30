# Real upstream responses

Captured on 2026-12-30 and saved unedited. Response bodies only.

| File | Request | What it taught us |
| --- | --- | --- |
| `yahoo_search_brk_dot_b.json` | Yahoo search `q=BRK.B` | The share itself is missing: only options and an unrelated ETF. We must search for `BRK-B`. |
| `yahoo_search_brk_dash_b.json` | Yahoo search `q=BRK-B` | The share comes first. |
| `yahoo_search_eth.json` | Yahoo search `q=ETH` | The ETF whose ticker is ETH is missing, so an exact ticker needs its own lookup. |
| `yahoo_chart_eth.json` | Yahoo chart `ETH`, 10 days | ETH "the stock" is an ETF, so filtering to `EQUITY` would lose it. |
| `yahoo_chart_brk_a_null_last_bar.json` | Yahoo chart `BRK-A`, 10 days | Before the first trade of the day the last close is `null`. `chartPreviousClose` is the close before the 10 days, not yesterday's. |
| `coingecko_search_eth.json` | CoinGecko search `query=eth` | Many coins match, so symbol and name alone are not enough. |
| `coingecko_markets_missing_unknown_id.json` | CoinGecko markets for four coins and one unknown id | The unknown id is left out silently, with status 200. |
| `coingecko_429.json` | The 4th quick `market_chart` call in a row | The free limit is so low that prices cannot be fetched one coin at a time. |

To capture two of them again, from `backend/tests/fixtures/`:

```sh
curl -A "Mozilla/5.0" -o yahoo_search_brk_dot_b.json \
  "https://query1.finance.yahoo.com/v1/finance/search?q=BRK.B"
curl -o coingecko_markets_missing_unknown_id.json \
  "https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&precision=full&ids=bitcoin,ethereum,pepe,shiba-inu,zzzz-nope"
```
