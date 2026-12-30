# Decisions

## What identifies an asset

A ticker is not unique. ETH is Ethereum the coin, but it is also the ticker of an ETF on the stock exchange, so Yahoo Finance has it too. Because of this I identify an asset by its type plus the provider's own ID, for example `stock:ETH` and `crypto:ethereum`. Yahoo writes BRK.B as `BRK-B`, so I save it that way and show it to the user as BRK.B.

## Daily change

The formula is `(latest - previous) / previous * 100`. It is calculated only in the backend, and the app just shows the number.

- **Stocks:** latest price against the previous available daily close, because that is what people expect for a stock.
- **Crypto:** latest price against the price 24 hours earlier, because crypto never closes.

Where this can mislead: if Yahoo has a missing day, the change covers more than one day. I show both dates so the user can see it. Stocks and coins are also sorted together even though they cover different periods, and prices can be up to 60 seconds old because of the cache.

## Missing data and failures

If one API is not working, the user still sees the whole watchlist. The affected items show "No price" with the reason, and a banner says how many items are affected. A missing value is never shown as 0. Items without a daily change go last when sorting.

## E1: Safe reorder

The app sends the IDs of all items in the new order. If they do not match what is saved, because another phone added or removed something, the backend rejects the reorder and changes nothing. The app then reloads and tells the user why.

## E2: Upstream requests

I measured 20 stocks and 10 coins on the real APIs. The **first open makes 21 requests** (20 to Yahoo, 1 to CoinGecko). An **immediate second open makes 0**, because prices are cached for 60 seconds.

All coins go in one request, because CoinGecko blocked us after 3 quick requests when asking coin by coin.

## What AI got wrong

I used AI for this project. Its code passed its own tests, but malformed data still crashed the server. Running the backend against randomly corrupted responses showed two crashes: a list where text was expected, and a timestamp that was too large. Both are fixed and have tests. The first version also made a CoinGecko request for every coin added, which used up the rate limit. Now a coin just found in search is not checked again.

## What I skipped

- Running on a phone or simulator. I only ran it in the browser.
- Showing the last known price during an outage. If there is no price, none is shown.
- Drag and drop. The order is changed with up and down arrows.
- Currency conversion. Prices stay in their original currency.

## What I would do next

1. Run it on real devices.
2. Get an official CoinGecko API key for higher limits.
3. Use an official stock data API with a key, since the Yahoo endpoints are unofficial and can change.
