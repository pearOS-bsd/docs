# Maps (apps/maps, branch feature/maps)

`/System/Applications/Maps.app`, `com.apple.Maps` 3.0. Measured 2026-12-16 on the Mac VM (macOS 26.7.2, software graphics, signed out). Our program is in `apps/maps` (see its README). Screenshots of the original (reference only) are in ~/.pear/tmp/apps2/res1 on the laptop of the run, not in a repository.

* Window 1024 x 698 at (128,31), title is the map region; sidebar (search "Apple Maps" field, Places: Pinned / Saved Places / Guides / Routes), map area with controls on the right, first-run sheet "Get Notified when Friends Share Their ETAs" (Not Now, Enable Notifications).
* Menus: Maps, File, Edit, View, Window, Help.
* Needs: Apple's map tiles and geo services (GeoServices, online), location. Out of scope here.

## Ours (2026-12-17)
`apps/maps/src/main.m`: AppKit window with the original's frame, a floating sidebar panel, the first-run page, the menu titles read from the original, and the behaviour that needs no service (see the README). Pictures `~/.pear/pics/apps/maps-firstrun*` and `maps-window*` (Mac VM with the vGPU: translucency visible).

## Verified / not verified
Built, started and drawn on the Mac VM; compared by eye with the original's screenshot and frame, not pixel by pixel. Not compared: behaviour after sign-in, anything online, the original's preference keys, icons.

## Update 2026-12-17 (no fakes)
Sidebar rows (Places: Pinned, Saved Places, Guides, Routes) are the original's. The map area, search and the controls column are NOT implemented (Apple's map service): the controls are drawn disabled and the area says so.
