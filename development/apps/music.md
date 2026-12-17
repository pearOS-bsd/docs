# Music (apps/music, branch feature/music)

`/System/Applications/Music.app`, `com.apple.Music`. Measured 2026-12-16 on the Mac VM (macOS 26.7.2, software graphics, signed out). Our program is in `apps/music` (see its README). Screenshots of the original (reference only) are in ~/.pear/tmp/apps2/res1 on the laptop of the run, not in a repository.

* The window did not appear in the accessibility tree at 12 s (first-run sheet "Welcome to Apple Music", Start Listening); sidebar: Search, Home, Library: Recently Added, Artists, Albums, Songs; Store: iTunes Store; player bar with transport and volume at the top / bottom.
* Menus: Music, File, Song, View, Controls, Account, Window, Help.
* Needs: Apple Music (online, DRM), the local library (iTunes Library files) is possible.

## Ours (2026-12-17)
`apps/music/src/main.m`: AppKit window with the original's frame, a floating sidebar panel, the first-run page, the menu titles read from the original, and the behaviour that needs no service (see the README). Pictures `~/.pear/pics/apps/music-firstrun*` and `music-window*` (Mac VM with the vGPU: translucency visible).

## Verified / not verified
Built, started and drawn on the Mac VM; compared by eye with the original's screenshot and frame, not pixel by pixel. Not compared: behaviour after sign-in, anything online, the original's preference keys, icons. The original's accessibility tree for the Music window was empty at 12 s, so its menu items are those of the TV program with Music names.

## Update 2026-12-17 (no fakes)
Window frame (150,60 980x600), sidebar rows (Search, Home, Radio; Library; Store: iTunes Store; Playlists: All Playlists) and the full menu tree are now the original's (read with the accessibility API after its first-run dialog). Songs lists real files of ~/Music and opens them with the default application; there is no in-app player and no library database: not implemented. The first-run dialog is followed in the original by a notifications prompt (not reproduced).

## Measured past the first-run page (2026-12-17 night, Mac VM, vGPU)
Start Listening is the only button of the page; after it the original shows the system prompt ""Music" Notifications" and the window: 980 x 600 at (150,60), window title "Music" (it does not follow the selected row), Home chosen (light pill, red text and icon), sidebar rows of 32 points with section headers of 19 (32 with spacing above), footer row "Apple Account / Sign In" at the bottom of the sidebar, content "Home" (30 point heading) with an Apple Music subscription banner (an online service), player bar 700 x 54 at the bottom (shuffle, previous, play, next, repeat, the now-playing area with the logo, lyrics, playing next, volume). Menus: the Window menu has Music, Equalizer, MiniPlayer, Activity, Visualizer, Visualizer Settings, Switch to MiniPlayer, Now Playing; item strings "Show in Apple Music" / "Show in iTunes Store", "Create iPod or iPhone Version", "Create iPad or Apple TV Version". Pictures `music-apple-home`, ours `music-home`.
Ours now: window title fixed to "Music", the footer row, rows of 32, the menu strings and the Window items above (a diff of the two menu dumps shows only the AppKit-added Window items and the "Apple" prefix in two Help titles, "Apple Service and Support": kept without the prefix on purpose, pearOS brand). Not equal: the Home banner and any content (service), the player bar is drawn but cannot play (no AVFoundation), icons of the sidebar are SF Symbols close to, not identical with, Apple's, the notifications prompt, the exact vertical placement of headers (7 points offset by eye, not measured against a pixel grid).
