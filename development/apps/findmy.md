# Find My / FindIt (apps/findmy, branch feature/findmy)

Original: `/System/Applications/FindMy.app`, `com.apple.findmy` 4.0 (442.26.4.19.1), AppKit. Name on pearOS: **FindIt**. Measured 2026-12-17 on the Mac VM. Daemons seen: `findmydeviced`, `findmybeaconingd`, `FindMyMacd`, `findmylocateagent`.

## Measured
* Window 1024 x 699 at (128,30). Signed out: a floating sidebar panel (about 292 wide) with the segmented tabs People / Devices / Items, a "Sign In" heading, one line of text and a System Settings button; on the right a map (Apple Maps tiles) with three controls (map type, location, 3D) top right, zoom +/- and a compass bottom right.
* Menus: Find My, File, Edit, View, Window, Help (tree in the measurement set).

## Ours
Window, panel, tabs, heading, text, System Settings button (opens the account pane URL) and the map controls at the measured places. The map area is a plain field and the controls are dimmed: the map and the location lists are Apple's services (account, maps) which we do not have; nothing is drawn or invented. Wording ours.

## Not done
Map, people, devices, items, notifications, the FindMyMac messenger.

## Verified
Built and run on the Mac VM (vGPU, 2026-12-17); screenshot compared. The text order of the panel was fixed after the first run; see the update below if retaken.
