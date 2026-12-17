# Stocks (apps/stocks, branch feature/stocks)

Original: `/System/Applications/Stocks.app`, `com.apple.stocks` 8.5 (1969), Mac Catalyst (UIKit; StocksCore, StocksUI, NewsCore, TeaUI). Measured 2026-12-16 (welcome page and main window, screenshots plus accessibility tree).

## Measured
* Window 1024 x 698 at (128,31). First run: "Welcome to Stocks" page (heading 350 x 131 at (465,98), three feature rows, privacy text 440 x 52, Continue 360 x 35 at (460,654)); the Continue button is not reachable by AXPress, a mouse click works.
* Main: floating watchlist panel (330 x 682 at (136,39)) with search field ("Stocks"), an ellipsis menu, the Business News row, one 61 point row per symbol (symbol, name, sparkline, price, coloured change pill, yahoo!finance footer); right: "Stocks <date>" heading and a section per symbol (name, price, change, "At Close", two columns of articles, "MORE <symbol>").
* Menus: Stocks (About, Provide Stocks Feedback, Clear Recommendations Data, Reset Identifier…), File (New Window, New Tab, New Watchlist, Manage Watchlists, Share…, Add to Watchlist, Report a Concern ...), Edit, View (Show Tab Bar, Refresh, Hide Sidebar, Back, Previous/Next Story, watchlist navigation, Sort Watchlist By, Watchlist Shows, zoom, toolbar), Window (+ Stocks Viewer), Help.

## Ours
Welcome page and main window with the same frames and menu titles (apps/stocks). Watchlist in our key `WatchlistSymbols`; first-run flag `WelcomeShown`.

## Needs a service we do not have
Quotes, charts and news (Apple Stocks / News services, Yahoo Finance data), iCloud watchlists (the original's key and store are not decoded), recommendations. The symbol detail page (chart, range selector, key figures) is not built: not measured either (needs data to open).

## Differences
Price text clipped in the rows, no sparklines or change colours, light scroll band at the top, our watchlist names are our wording.

## Verified
Built and run on the Mac VM; welcome page and main window compared by screenshot; software graphics VM.

## Update 2026-12-17
Price text no longer clipped in the watchlist rows. Pictures retaken with the vGPU (translucent sidebar panel).

## Update 2026-12-17 (live data, no fakes)
Quotes are live and need no key: Yahoo Finance chart endpoint by default (unofficial: it can change or be blocked, and a plain request from the Mac VM answered HTTP 429 once, so the window shows the source and says so), CoinGecko for crypto (BTC-USD), ECB reference rates via Frankfurter (`api.frankfurter.dev/v1`, the old `.app` host redirects) for currencies (EURUSD=X), Finnhub with the user's own key as an alternative (Stocks > Data Source…, preferences `DataSource`, `FinnhubKey`). Business news come from Yahoo's search endpoint. The default watchlist is the original's (^DJI, ^GSPC, AAPL, BA, BRK-B, DIS, GE, HD, NKE). Verified on the Mac VM on 2026-12-16: prices and changes equal the original's (Dow 47,916.42 +202.91, S&P 6,974.08 +80.62, AAPL 326.57 -1.11, BA +0.35, BRK-B +3.92, DIS -2.48, GE -8.95), sparklines, pills, news and the symbol page draw; CLI check `Stocks --quote SYMBOL` for the four providers (Finnhub not run: no key).
Not implemented: the original's own symbol page layout was not measured (ours is our design), market-cap and other fields the endpoint does not return show `-`, Finnhub gives a quote only (no chart), currencies have daily points only (ECB), intraday refresh is every 60 seconds, iCloud watchlists, Apple's news. The chart colour fix of the last commit (1D chart coloured by the day's change) was not re-run on the VM.
