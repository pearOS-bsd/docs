# Podcasts (apps/podcasts, branch feature/podcasts)

`/System/Applications/Podcasts.app`, `com.apple.podcasts` 1.1.0 (4025.700.3). Measured 2026-12-16 on the Mac VM (macOS 26.7.2, software graphics, signed out). Our program is in `apps/podcasts` (see its README). Screenshots of the original (reference only) are in ~/.pear/tmp/apps2/res1 on the laptop of the run, not in a repository.

* Window 1024 x 698 at (128,31), title New; sidebar (Search, Home, New, Library: Recently Updated, Shows, Saved, Downloaded, Latest Episodes; Stations), content with show artwork, player bar at the bottom; first-run sheet "Welcome to Apple Podcasts".
* Menus: Podcasts, File, Edit, View, Controls, Account, Window, Help.
* Needs: Apple Podcasts directory (online); RSS feeds could be read without Apple. Playback needs AVFoundation.

## Ours (2026-12-17)
`apps/podcasts/src/main.m`: AppKit window with the original's frame, a floating sidebar panel, the first-run page, the menu titles read from the original, and the behaviour that needs no service (see the README). Pictures `~/.pear/pics/apps/podcasts-firstrun*` and `podcasts-window*` (Mac VM with the vGPU: translucency visible).

## Verified / not verified
Built, started and drawn on the Mac VM; compared by eye with the original's screenshot and frame, not pixel by pixel. Not compared: behaviour after sign-in, anything online, the original's preference keys, icons.

## Update 2026-12-17 (no fakes)
Sidebar rows are the original's. The main area (New, Top Shows, ...), the player and the directory: not implemented; the player bar is drawn disabled.

## Measured past the first-run page (2026-12-17 night, Mac VM, vGPU)
Continue is the only button. Window 1024 x 699 at (128,30), title New; sidebar Search, Home, New (purple pill), Library (Recently Updated, Shows, Saved, Downloaded, Latest Episodes), Stations; content "New" (30 point heading) with featured cards (NEW SHOW / FEATURED, artwork) and "Top Shows" shelves (online), mini player capsule over the bottom of the window (1x speed, 15 s back, play, 30 s forward, sleep, now playing, lyrics, queue, AirPlay, volume). Pictures `podcasts-apple-new`, ours `podcasts-new`.
Ours now: opens on New with the title New (it opened on Home before), rows of 32. Menus: same tree; the dump differs by AppKit-added Window items, the "Apple" prefix in two Help titles (kept without) and the window entry "New". Not done: content, the player capsule's controls.
