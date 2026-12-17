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
