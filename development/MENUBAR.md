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

- **Works on pearOS.** A real AppKit program gets its bar drawn by the window server:
  - Titles are at the same x as on the Mac.
  - The pear is in the logo cell.
  - The light ink is used over a dark picture.
- **Open:**
  - The titles are 2 px lower than on the Mac (the CA painter).
  - The ink is slightly dimmer (228 of 255).
  - "Help" is missing.
  - The inactive images, the highlight of an open menu and click routing to menu tracking are not done.
  - The light/dark threshold is not measured.
  - Our own AppKit (`AppKit/back-wsd`) still draws a level-20 bar of its own. It should hand its bar over the same way.
