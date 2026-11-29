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
- **Open:** the light appearance and non-uniform pictures are not measured.
