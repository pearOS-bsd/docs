# Stocks

Source: `apps/stocks`. Original `com.apple.stocks` 8.5.

A 1024 x 698 window: welcome page, then a floating watchlist and a section per symbol with news.

## Data

Ours shows live quotes without a key:

| provider | used for |
|---|---|
| Yahoo Finance chart endpoint (unofficial) | stocks, default; business news |
| CoinGecko | crypto |
| Frankfurter (`api.frankfurter.dev/v1`) | currencies, daily points |
| Finnhub | optional, with your own key, quote only |

Choose with Stocks > Data Source (`DataSource`, `FinnhubKey`). Quotes refresh every 60 seconds. The watchlist is `WatchlistSymbols`, default as the original's.

```sh
Stocks --quote SYMBOL
```

The symbol page is our own design. Missing: fields the endpoint does not return, iCloud watchlists, Apple News.
