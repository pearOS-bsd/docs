# News (apps/news, branch feature/news)

`/System/Applications/News.app`, `com.apple.news` 11.5. Measured 2026-12-16 on the Mac VM (macOS 26.7.2, software graphics, signed out). Our program is in `apps/news` (see its README). Screenshots of the original (reference only) are in ~/.pear/tmp/apps2/res1 on the laptop of the run, not in a repository.

* Window 900 x 670 at (190,59), title Today; first-run page "Welcome to Apple News" (Continue).
* Menus: News, File, Edit, View, Window, Help.
* Needs: Apple News service (all content online). Only the shell can be built.

## Ours (2026-12-17)
`apps/news/src/main.m`: AppKit window with the original's frame, a floating sidebar panel, the first-run page, the menu titles read from the original, and the behaviour that needs no service (see the README). Pictures `~/.pear/pics/apps/news-firstrun*` and `news-window*` (Mac VM with the vGPU: translucency visible).

## Verified / not verified
Built, started and drawn on the Mac VM; compared by eye with the original's screenshot and frame, not pixel by pixel. Not compared: behaviour after sign-in, anything online, the original's preference keys, icons. The original's sidebar was hidden behind its welcome page, so our News sidebar entries are placeholders.

## Update 2026-12-17 (no fakes)
Sidebar rows are the original's, read after its first-run page: Search, Today, News+, Library: Saved Recipes, Saved Stories, History. The original's main area ("News December 16", stories) is an online service: not implemented.

## Measured past the first-run page (2026-12-17 night, Mac VM, vGPU)
Continue is the only button. Window 900 x 670 at (190,59), title Today; floating sidebar: Search, Today (red pill), News+; Library (collapsible): Saved Recipes, Saved Stories, History; Sections (collapsible): Entertainment, Politics, Business, Tech, Food, Health, Lifestyle, Science (the earlier note listed only the Library group: the Sections group was missed). Content: the News logo with "December 17" and a LOADING spinner (online). The accessibility tree of the original lists no rows (custom views): geometry from the screenshot. Menus: View > Check for New Stories, Hide Sidebar, Back, Previous / Next Story, zoom items; Edit > Spelling and Grammar starts with Show Spelling and Grammar; Window has News Viewer. Pictures `news-apple-today`, ours `news-today`.
Ours now: the Sections group (SF Symbols for the icons, not Apple's), rows of 32, Show Spelling and Grammar, Window items. Kept on purpose: File > "Open in Pafari" (our browser's name) instead of "Open in Safari"; "Apple" prefixes in Help. Not done: Library / Sections are not collapsible, the content.
