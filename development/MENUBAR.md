# The menu bar (macOS 26 model)

pearOS draws the menu bar the way macOS 26 does: the window server owns it, and applications do not draw it on the screen.

1. **The application side.** AppKit draws its menu titles into four hidden "replicant" windows: light ink and dark ink, each active and inactive. It sends them with `SLSTransactionSetMenuBars` (transaction operation 96). That transaction is fenced to a CoreAnimation commit: it travels in the `CAContext` payload. These pieces need no work from pearOS; the real AppKit and SkyLight do this.
2. **The window server side.** The window server keeps one record per application. It shows the bar of the active application in its own window, `Menubar` (owner Window Server, level 24).
   - It picks the light or dark image from the picture under the bar.
   - The status items of ControlCenter sit above it, at level 25.
   - Code: `SkyLight/server/sls_menubar.c`, `sls_transaction.c` (case 1096), `sls_carender.c` (`ca_payload`), `WindowServer/src/ca_scene.c` (command 8).
3. **What pearOS keeps of its own.** The logo cell, left of the first title break, shows the pear of pearOS instead of the Apple logo, in the logo's ink. The pear comes from `WindowServer/tools/pear-menubar.py` → `src/pear_menubar.inc`.

Evidence, tools, the wire layout and the list of fixes are in `research/menubar-wire/README.md`.

## Status (2026-11-29)

- **Works on pearOS.** A real AppKit program gets its bar drawn by the window server, and it matches the Mac:
  - titles at the same pixels;
  - ink equal to the Mac screen;
  - the pear in the logo cell.
- **Clicks work.** "Menubar" hands them to the application as window-0 events, and the cursor is in the event scoreboard. The menus open, and the highlight around the open title is drawn while `kSLMenuBarTrackingIsActive` is set.
- **Our own AppKit (`AppKit/back-wsd`, GNUstep).** It hands its bar over the same way. The main menu window stays off the screen and is the image. The back end sends SetMenuBars (`ws_tx_menu_bars`) after each flush, and clicks on the bar reach that window, where GNUstep tracks its menus. Tested with Sudoku.
- **The open layer (`AppKit/decompiled`).** It hands its bar over the same way (`OpenMenuBarHandOver`).
  - Since 2026-11-29 it runs on the lab VM: `mbapp-open` shows its window and its bar.
  - Its window creation used to fail because the FreeBSD build had a float `CGFloat` and nine CoreGraphics functions without a prototype.
  - Fixes: `open/build-appkit-bsd.sh`, `open/bsd-decls.h`.
- **Removed:**
  - the level-20 bars and their hiding in WindowServer (`menu_hidden`, `is_menubar`);
  - `WSD_OWN_MENUBAR`;
  - the TopBar's MenuMirror, together with its JSON protocol on `/tmp/wsmenu.sock`.
- **The order-in animation** no longer crashes AppKit (darwinator 72a0042: the workqueue keeps a parked thread; 3 of 3 runs of the test program with animations on, 2026-11-29).
- **Fixes this needed in lower layers:**
  - darwinator: 64 port descriptors per message;
  - carender-stub: the last port of a commit was skipped;
  - wsbridge: answers the transaction completion ports;
  - WindowServer: CA payload; bounds origin in the painter; a window state memory for Mac clients; the space mask 0x20000.
- **Done 2026-11-29:**
  - the ink threshold and the shade of the bar, measured on the Mac;
  - the inactive images (`SLSResignActiveAppearanceWhileActive`, MIG 30549);
  - the highlight capsule as measured.
  Details: `research/menubar-wire/README.md`.
- **Ink rule and shadow, measured in Light AND Dark on the Mac VM (2026-12-05).**  One rule for the whole bar, the application's menus on the left and the status items of ControlCenter on the right:
  - **Ink.** White text while the average luma of the 30 rows under the bar is below 194, black from 194 up. The appearance plays no part: the same bars were captured in Light and in Dark over uniform greys (40, 100, 150, 180, 190, 193, 195, 200, 220, 250), left and right alike (real `ControlCenter`; the earlier Mac captures were wrong on the right because our own ControlCenter, which follows the appearance, had replaced the real one on that VM: `launchctl bootout gui/501/com.pearos.controlcenter`, `launchctl enable gui/501/com.apple.controlcenter`, `bootstrap` the system plist).  Status items are white at alpha 0.9 (240 over a bar of 100), the application's titles white at 1.0.
  - **Shadow.** Light ink only: a black shadow of the glyphs, 1 px down, sigma about 1 px, 0.085 of the bar's colour (the pixel row under a glyph is 6 levels darker than a bar of 100, the pixels beside it 1 to 2). Fit by least squares to the pixels outside the glyphs (error 2.8 -> 0.9, mean square in levels). No shadow under dark ink and none on the status items. Same in Light and Dark. Code: `SkyLight/server/sls_menubar.c text_shadow`.
  - **Bar colour.** Light ink: the picture is darkened (the scrim), rows 0 to 6 by `min(0.64 * (luma - 0.392), 0.2235)`, fading to nothing at row 60 (`WindowServer/src/shadow.c`); the numbers: picture 150 shows 118 / 119 / 120 / 124 / 129 at rows 0 / 7 / 14 / 21 / 28, 190 shows 134 / 135 / 138 / 143 / 153. Dark ink: the bar is LIGHTER than the picture (195 -> 209 .. 204, 220 -> 225, 250 -> 250) and nothing darkens the picture below it: the scrim is switched off while the ink is dark (`ws_menubar_scrim_enable`).
  - **pearOS before 2026-12-05:** the ink was chosen from the window's own pixels, which are all zero for a picture drawn by the Dock's layers (luma 0): white text over EVERY picture on the left; the right side followed the appearance (no `grid.plist` was ever written, see FINDER-PIXEL-DIFF.md); no shadow; the scrim also darkened bright pictures.
  - **Where the rule lives:** `sls_menubar.c wants_light_ink` (window server, from the rendered picture); `apps/dock-cocoa/DockWallpaper.m` writes the same average as `barluma` into `~/Library/Caches/com.wsbsd.wallpaper/grid.plist` and `apps/controlcenter-cocoa/CCStatusBar.m` reads it (a Mach-O program cannot call the window server's rule). Not found: how the real ControlCenter is told (no `SLSGetMenuBarAppearance`-like call in its startup trace); the rule above is what it does.
- **Open:** pictures that are not uniform are checked only through the cloud wallpaper (average luma 108: white text, as on the Mac); the status items drawn by SystemUIServer (Spotlight magnifier, Siri) are not on pearOS' bar.

- **Popup menus that did not open (2026-12-05):** root cause was not the menu bar, the window server or the theme: CoreUI raised an exception (`Incompatible glyph "printer" ... Point counts`) inside AppKit's menu tracking because our own `CoreGlyphs.car` had symbols with different point counts per weight (glyphs b357d7f).  `MENUS.md` section 14; regression check s21 (`FINDER-E2E.md`).  Launch Services now learns the front application from the window server (SkyLight 20f6147 -> launchservicesd c58b6ff), which `GetFrontProcess` / `_NXIsActiveApp` read.
