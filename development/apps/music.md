# Music (apps/music, branch feature/music)

`/System/Applications/Music.app`, `com.apple.Music`. Measured 2026-12-16 on the Mac VM (macOS 26.7.2, software graphics, signed out). Our program is in `apps/music` (see its README). Screenshots of the original (reference only) are in ~/.pear/tmp/apps2/res1 on the laptop of the run, not in a repository.

* The window did not appear in the accessibility tree at 12 s (first-run sheet "Welcome to Apple Music", Start Listening); sidebar: Search, Home, Library: Recently Added, Artists, Albums, Songs; Store: iTunes Store; player bar with transport and volume at the top / bottom.
* Menus: Music, File, Song, View, Controls, Account, Window, Help.
* Needs: Apple Music (online, DRM), the local library (iTunes Library files) is possible.

## Ours (2026-12-17)
`apps/music/src/main.m`: AppKit window with the original's frame, a floating sidebar panel, the first-run page, the menu titles read from the original, and the behaviour that needs no service (see the README). Pictures `~/.pear/pics/apps/music-firstrun*` and `music-window*` (Mac VM with the vGPU: translucency visible).

## Verified / not verified
Built, started and drawn on the Mac VM; compared by eye with the original's screenshot and frame, not pixel by pixel. Not compared: behaviour after sign-in, anything online, the original's preference keys, icons. The original's accessibility tree for the Music window was empty at 12 s, so its menu items are those of the TV program with Music names.
