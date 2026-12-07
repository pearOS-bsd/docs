# Finder function parity: the Cocoa Finder against the real Finder

Scope: the FUNCTIONS of `apps/finder-cocoa` (classic window, not the Liquid Glass look) against the real Finder of macOS 26.7.2, feature area by
feature area.  Evidence: the real Finder on the Mac VM (`reims-ctl start mac`, captures of 2026-12-07 kept in `~/.pear/glass/parity/mac/`, Apple's UI
stays out of the repositories), its `defaults read com.apple.finder` (keys below), and the accessibility dump of the menus
(`~/.pear/finder-reference/real-06-menus.txt`).  Tests: `apps/finder-cocoa/test/e2e/scenarios.sh` s22 to s27, all passing on the GPU VM (`FINDER-E2E.md`, section "Parity scenarios s22 to s27").
Status words: **done** (works and tested), **built** (implemented, run on the GPU VM, not covered by a scenario), **partial** (what is missing is named),
**missing**, **broken**.

## Evidence from the real Finder (Mac VM 26.7.2, 2026-12-07)

* **Show View Options** (Cmd-J): a floating utility panel titled with the folder name, 236 pt wide, that follows the window and its view.
  * Icon view: `Always open in icon view`, `Browse in icon view` (dimmed until the first is on), `Group By` popup, `Sort By` popup (None, Snap to Grid, Name, Kind, Date Last Opened, Date Added, Date Modified, Date Created, Size, Tags), `Icon size: 64×64` slider, `Grid spacing` slider, `Text size` popup (10 to 16), `Label position` Bottom / Right, `Show item info`, `Show icon preview`, `Background` Default / Color / Picture, `Use as Defaults`.
  * List view: Group By, Sort By, `Icon size` two radios (small, large), `Text size`, `Show Columns:` (iCloud Status, Last Modified By, Shared By dimmed; Date Modified, Date Created, Date Last Opened, Date Added, Size, Kind, Version, Comments, Tags), `Use relative dates`, `Calculate all sizes`, `Show icon preview`.
  * Column view: Group By, Sort By, `Text size`, `Show icons`, `Show icon preview`, `Show preview column`, `Resize columns to fit filenames`.
  * Gallery view: Sort By, `Thumbnail size` three radios, `Show preview column`, `Show icon preview`, `Show filename`.
  * Keys (`defaults read com.apple.finder`): `StandardViewSettings` / `FK_StandardViewSettings` with `IconViewSettings` (arrangeBy, backgroundColorRed/Green/Blue, backgroundType, gridOffsetX/Y, gridSpacing 54, iconSize 64, labelOnBottom, showIconPreview, showItemInfo, textSize 12, viewOptionsVersion), `ListViewSettings` (calculateAllSizes, columns{identifier: ascending, index, visible, width}, iconSize 16, showIconPreview, sortColumn, textSize 13, useRelativeDates), `ExtendedListViewSettingsV2` (the same with `columns` as an array), `GalleryViewSettings` (arrangeBy, iconSize 48, showIconPreview); `FXPreferredViewStyle` (`icnv`), `FXArrangeGroupViewBy`, `RecentsArrangeGroupViewBy` (`Date Last Opened`).
* **New Tab** (Cmd-T): a native AppKit tab strip under the toolbar (`ShowTabView`), the new tab shows Recents (the default of `New Finder windows show`).
* **Go to Folder** (Cmd-Shift-G): a 460 x 183 window with one field `Go to Folder` (`NSWindow Frame GoToSheet`) that lists the matching folders below.
* **Connect to Server** (Cmd-K): a 486 x 234 window (`FXConnectToBounds`), `Server Address:`, `Favorite Servers:`, the buttons +, -, an action popup, `?`, `Browse`, `Connect`; the last address is `FXConnectToLastURL`.  Go > Recent Folders is `FXRecentFolders` (array of `{ name, file-bookmark }`).
* **Finder Settings**: General has the desktop items, `New Finder windows show:` (popup: Recents, Desktop, Documents, iCloud Drive, home, Computer, Other) and `Open folders in tabs instead of new windows`; Advanced has `Show all filename extensions`, the three warnings, `Remove items from the Trash after 30 days`, `Keep folders on top` (in windows when sorting by name, on Desktop) and `When performing a search:` (Search This Mac, Search the Current Folder, Use the Previous Search Scope).

## The checklist

| Area | State | Notes |
|---|---|---|
| Show View Options, icon / list / column / gallery | built | `FCViewOptions.m`.  The panel follows the front window and its view; every control is applied at once (icon size, grid spacing, text size, label position, item info, list columns incl. order and widths, relative dates, calculate all sizes, preview column, thumbnail size, filename) and saved: the folder's `.DS_Store` (`icvp`, `lsvp` + `lsvP`, `clvp`, `glvp`), `Use as Defaults` writes `StandardViewSettings`.  Not applied: icon-view background Picture, column view text size / show icons / resize to fit (kept in the record, the NSBrowser does not use them yet), `Always open in` / `Browse in` have no effect beyond the stored flag.  Desktop: Show View Options of the desktop is missing (the desktop has fixed 64 px icons). |
| Sort By / Group By | partial | Sort By (None, Snap to Grid, Name, Kind, Date Last Opened, Date Added, Date Modified, Date Created, Size, Tags) in icon, list and gallery; Group By makes sections with headers in the list view (name letters, kinds, date buckets, size buckets, tags).  Group By in the icon, column and gallery views is stored, not drawn. |
| Show Path Bar / Status Bar / Tab Bar / Preview | done | path bar and status bar existed (`s08`); the tab bar is AppKit's (Show Tab Bar, Show All Tabs in the Window menu); the preview column of the column and gallery views follows `Show preview column`. |
| Tabs (Cmd-T, drag a tab) | built | AppKit window tabbing (`tabbingMode`, `tabbingIdentifier`): Cmd-T, Open in New Tab, Cmd-Shift-] / [ , Move Tab to New Window, Merge All Windows are the system's.  New tab = `New Finder windows show`. |
| Go to Folder (Cmd-Shift-G) | built | own non-modal panel with completion (NSAlert.runModal gives no answer on pearOS); Tab completes, Return goes, Esc closes, an unknown folder says "The folder can't be found." |
| Connect to Server (Cmd-K) | partial | window, last address kept in `FXConnectToLastURL`; smb / nfs run `mount_smbfs` / `mount_nfs` onto `/Volumes/<share>`, other schemes go to Launch Services.  Favorite Servers list and the + / - buttons are missing; Browse opens the (empty) Network window. |
| Recents / Applications / Utilities / Shared / AirDrop / Network shortcuts | partial | Recents = files used in the last 30 days (a scan of Desktop, Documents, Downloads, Pictures, Movies, Music), grouped by Date Last Opened; Shared, AirDrop and Network are empty windows (no service behind them); iCloud Drive opens only when its folder exists. |
| Recent Folders | built | `FXRecentFolders` kept on every navigation, shown in Go > Recent Folders, Clear Menu. |
| Get Info (Cmd-I, Opt-Cmd-I inspector) | partial | read-only before.  Now written back: name, Hide extension, Comments (`com.apple.metadata:kMDItemFinderComment`), tags, Locked (`UF_IMMUTABLE`), permissions of owner / group / everyone (Read & Write, Read only, Write only, No Access = chmod).  Missing: changing the owner and group, Stationery pad, Open with changing the application, the lock button, multiple selection summary. |
| Quick Look | done | `QUICKLOOK.md`, s20. |
| Rename, Tags, colour labels | partial | Rename existed in icon and list views (Return, menu); the column and gallery views have no rename.  Tags… panel (colours and free tags), the File menu colour row, Get Info tags field and the toolbar Edit Tags button write the files' user tags; the Tags column of the list shows them.  Colour label dots on icons are not drawn. |
| New Folder with Selection | done | existed; tested in s25. |
| Make Alias, Compress, Duplicate | done | existing; opening a zip now expands it (Archive Utility's behaviour). |
| Move to Trash, Put Back, Empty Trash | built | Put Back reads `ptbL` / `ptbN` of the Trash's `.DS_Store` which Move to Trash now writes; the File menu and the context menu show Put Back for items in the Trash. |
| Eject | done | existed. |
| Drag and drop between windows, modifiers, spring-loaded folders | partial | drag between windows and onto folders existed (s12); spring-loaded folders now open the folder under a resting drag (`com.apple.springing.enabled` / `delay`).  Option copies; Option-Command alias is missing. |
| Type to select, keyboard navigation | built | type-ahead in the icon grid (and the list's NSOutlineView); arrows, Cmd-Up, Cmd-Down, Return rename existed. |
| Finder Settings | partial | (the window draws scrambled on the GPU VM, old General pane too: a window server repaint problem) General (New Finder windows show with `NewWindowTarget`, Open folders in tabs `FinderSpawnTab`) and Advanced (search scope `FXDefaultSearchScope`, Keep folders on top applied to sorting by name) now as the real windows; Tags pane cannot edit; Show all filename extensions only stored. |
| Search | partial | the toolbar field searches names below `This Mac` (home and /Applications) or the folder the search started in, scope bar under the toolbar, default scope from `FXDefaultSearchScope`.  No search tokens (Kind, Last opened), no saved searches, no Spotlight index. |
| Services menu | missing | the menu exists (AppKit fills it from the services of other programs; there are none on pearOS yet). |
| Share menu | built | File > Share…, the toolbar button and the context menu open Apple's `NSSharingServicePicker`; the sharing services behind it are not in the image, so the list can be empty. |
| AirDrop row | partial | opens the AirDrop window (empty). |
| Desktop: stacks, clean up, sort | partial | clean up and sort existed; Use Stacks is inert. |
| Dock Finder menu, Cmd-Tab, Cmd-` | partial | Cmd-` (Cycle Through Windows) existed; the Dock's menu is the Dock's. |

## Findings that are not features

* **`NSPropertyListSerialization dataWithPropertyList:format:options:error:` returns nil on pearOS** (binary and XML, no error), so the Finder never wrote a `bwsp` (window bounds, sidebar / status / path bar state) or any other plist record into a `.DS_Store` before this work: `FCDSStore.m` now uses `CFPropertyListCreateData` / `CFPropertyListCreateWithData` (`FCPlistData`, `FCPlistFromData`).  Found by the first View Options test (the icvp record was missing), proved by the Finder log lines `ds setPlist ./bwsp: 0 bytes, error (null)`.  Root cause in Foundation / CF of pearOS not investigated.
* **A view that is hidden when it is first committed stays blank when it is shown later** (known, `FCBrowser.m toggleStatusBar`): the Go to Folder completion rows are therefore added when needed, the View Options panel is rebuilt, and a panel whose size changes is made anew (a resized panel left the old picture on the screen).
* **NSAlert.runModal gives no answer** (`FCConfirmPanel`): Go to Folder, Connect to Server, Tags and Rename are panels of their own.
* The e2e harness reboots the shared GPU VM when `probe_window` calls the window server degraded (`lib.sh reboot_vm`); scripts that share the VM should override `reboot_vm` and `wait_boot_reports`.

## What is left

See the table: Desktop view options and Use Stacks, Group By drawing in the icon / column / gallery views, rename in the column and gallery views, owner / group editing in Get Info, Favorite Servers, search tokens and saved searches, Tags pane editing, Services, Option-Command alias drag.
