# The menu bar

pearOS draws the menu bar as macOS 26 does: the window server owns it and applications do not draw it on screen.

1. AppKit draws its menu titles into four hidden replicant windows (light and dark ink, active and inactive) and
   sends them with `SLSTransactionSetMenuBars` (transaction operation 96), fenced to a CoreAnimation commit in
   the `CAContext` payload. Apple's AppKit and SkyLight do this unchanged.
2. The window server keeps one record per application and shows the active one in its own window `Menubar`
   (owner Window Server, level 24), choosing light or dark ink from the picture under the bar. ControlCenter's
   status items are above it at level 25. Code: `SkyLight/server/sls_menubar.c`, `sls_transaction.c` (case
   1096), `sls_carender.c` (`ca_payload`), `WindowServer/src/ca_scene.c` (command 8).
3. The logo cell shows the pearOS pear in the logo's ink (`WindowServer/tools/pear-menubar.py` to
   `src/pear_menubar.inc`).

Wire layout and tools: `research/menubar-wire/README.md`. Clicks on the bar arrive as window 0 events. The
highlight around an open title is drawn while `kSLMenuBarTrackingIsActive` is set. Inactive images follow
`SLSResignActiveAppearanceWhileActive` (MIG 30549).

Our own AppKits hand their bar over the same way: the GNUstep back end (`AppKit/back-wsd`, `ws_tx_menu_bars`)
and the open AppKit (`AppKit/decompiled`, `OpenMenuBarHandOver`).

## Ink, shadow and bar colour

Measured on macOS 26.7.2 in Light and Dark over uniform greys. The appearance plays no part.

* **Ink.** White while the average luma of the 30 rows under the bar is below 194, black from 194. The same rule
  for application menus and status items. Status items are white at alpha 0.9, titles at 1.0.
* **Shadow.** Light ink only: black, 1 px down, sigma about 1 px, 0.085 of the bar's colour. None under dark ink
  or on status items (`sls_menubar.c text_shadow`).
* **Bar colour.** With light ink the picture is darkened: rows 0 to 6 by
  `min(0.64 * (luma - 0.392), 0.2235)`, fading to nothing at row 60 (`WindowServer/src/shadow.c`). With dark ink
  the bar is lighter than the picture (195 gives 204 to 209, 220 gives 225) and nothing darkens below it.

Where the rule lives: `sls_menubar.c wants_light_ink`. ControlCenter cannot call it, so the Dock writes the same
average as `barluma` into `~/Library/Caches/com.wsbsd.wallpaper/grid.plist` and
`apps/controlcenter-cocoa/CCStatusBar.m` reads it. How Apple's ControlCenter learns the ink is not known.

Mean difference from the Mac on uniform greys is 0.2 to 1.8 levels in the left strip.

## Missing

* Pictures that are not uniform are checked only with the default wallpaper.
* The Spotlight magnifier and Siri items of the Mac's bar are not on ours.

Menus that stop opening are covered in `MENUS.md`.
