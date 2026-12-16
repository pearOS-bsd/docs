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
