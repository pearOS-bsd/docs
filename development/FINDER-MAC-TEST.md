# The Cocoa Finder on macOS: replacement of the real Finder and comparison with it

Date: 2026-12-02.  Machine: the Mac VM (macOS 26.7.2, `reims-ctl start mac`, ssh port 2229, display 1280x800, SIP off).  Tools and exact restore steps:
`apps/finder-cocoa/test/ref/README.md`.  The same source `apps/finder-cocoa` that is built for pearOS was compiled on the Mac with the real SDK
(`test/ref/fcmac.sh`: `clang -fobjc-arc ... -framework Cocoa -framework ImageIO`) into a bundle with `CFBundleIdentifier com.apple.finder`.

## How it replaced the real Finder (nothing under /System was modified)
The system volume is a sealed snapshot.  `test/ref/finder-switch.sh ours` boots out Apple's launchd job `com.apple.Finder` and bootstraps a job with the
same label, bundle id `com.apple.finder` and KeepAlive that runs `~/fc/Finder.app` (ad hoc signed with the real Finder's entitlements; AMFI is relaxed on the VM;
TCC rows with a NULL code requirement for `com.apple.finder`: Desktop / Documents / Downloads, full disk access, accessibility).  The result:
menu bar "Finder File Edit View Go Window Help", the desktop (icons, selection, rename, drag), Finder windows, the Dock's Finder tile (it reopens a window), and
Apple Events by the same identity, all served by our binary; `launchctl print gui/501/com.apple.Finder` shows our program.  `finder-switch.sh real` (or a reboot: the job lives in `/tmp`)
gives Apple's Finder back.  A qcow2 snapshot of the VM disk (`before-finder-replace-20261202`) was taken first.

## Results: the 15 end-to-end scenarios (`test/ref/mac-e2e.sh`, ported from `test/e2e/scenarios.sh`)
Input: CGEvent posted from ssh (`test/ref/cgev`), output: `screencapture`, tesseract, the Mac's file system, the accessibility tree (menus).  The Mac runs the Cocoa Finder as THE Finder.
Last run (laptop: `~/.pear/finder-e2e-mac/final-cocoa/`): **15 of 15 scenarios PASS, 77 of 77 checks**.

| # | scenario | result |
|---|---|---|
| 1 | desktop shows the files, menu bar titles, live update | PASS |
| 2 | click, click on empty desktop, rubber band, Cmd-click, Cmd-A | PASS |
| 3 | double click: folder opens a window, text file starts TextEdit, png starts Preview | PASS |
| 4 | New Folder (Cmd-Shift-N), rename by typing, Return renames | PASS |
| 5 | Cmd-D, Cmd-Delete, Empty Trash | PASS |
| 6 | the four view buttons | PASS |
| 7 | sidebar, Back / Forward, Cmd-Up | PASS |
| 8 | path bar, status bar, icon size slider | PASS |
| 9 | search field | PASS |
| 10 | Get Info (Cmd-I) | PASS |
| 11 | context menus (desktop, icon) | PASS |
| 12 | drag and drop (onto a folder, to the desktop) | PASS |
| 13 | Cmd-W, the Dock's Finder tile | PASS |
| 14 | stability (same process, no crash file, idle CPU 0 %, 77 MB resident) | PASS |
| 15 | menus (accessibility tree), File > New Finder Window | PASS |

Differences of the harness from the pearOS one: pointer and keys are posted with CGEvent (no VNC, no slowness, no `try` repeats); menus are read from the
accessibility tree instead of OCR; the toolbar offsets are those of the Mac window (first window at 180,64, 920x520); the fixture is made again before every scenario.
The first full runs failed 8 scenarios; every failure was either a harness slip (quoting of typed text, OCR crops, a too short settle time after the fixture, wrong expected rows)
or one of the Finder bugs below.

### Bugs of the Finder that showed up on the Mac (fixed in `apps/finder-cocoa`)
1. **The empty desktop got no click** (no deselect, no context menu, no rubber band): the Mac's window server hit-tests a transparent window by its pixels, a click on alpha 0 goes to the window below (pearOS' server hits the whole window).  Fix: the desktop view fills its dirty rect with alpha 1/255 (`FCDesktop.m`).
2. **Rename on the desktop ended at once**: making the rename field first responder replaces the window's field editor and AppKit posts `controlTextDidEndEditing:` for it before the edit has begun, which ended the rename.  Fix: ignore the notification while the edit starts (`FCDesktop.m`).
3. **Cmd-A in the search field selected every icon**: the Edit menu items have the controller as explicit target, so the field editor never saw Select All / Cut / Copy / Paste.  Fix: hand them to the field editor while a text field is being edited (`main.m`).
4. **Kind strings**: `UTTypeCopyDescription` says "text" / "comma-separated values", the real Finder shows "Plain Text Document" (Get Info) / "CSV Document" (Launch Services' localized description).  Fix: `NSURLLocalizedTypeDescriptionKey` first (`FCFileOps.m`; verified on the Mac: "Plain Text Document", "CSV Document", "Folder"; the Kind column is too narrow for the long names, the real list shows "Plain Text" for .txt).
(`cgev`, our event poster, needed key codes: AppKit text fields ignore the unicode string of a key event.)

## Differences from the real Finder
Reference pictures (the real Finder's UI is Apple's: they are NOT in a repository, the `docs` repository is public): `~/.pear/finder-reference/` on the laptop, `real-NN-*.png` (real Finder),
`cocoa-NN-*.png` (ours), `cmp-NN-*.png` (real | ours | difference); made by `apps/finder-cocoa/test/ref/capture-mac.sh`; scene: dark-mode.jpg wallpaper, widgets hidden, the e2e fixture on the Desktop,
`~/Documents/ftest`, window frame 920x520 at (180,64), "Beta document.txt" selected, sidebar 200 wide.  Share of pixels that differ by more than 24 levels (`compare.py`):
desktop 0.6 %, icon view 5.2 %, list 7.0 %, columns 5.6 %, gallery 13.6 %, menus 14 to 16 %, desktop context menu 2.5 %, Get Info 56.8 %.

* **Desktop (0.6 %)**: same wallpaper, grid, labels, selection pill.  Text and CSV files: the real Finder draws blank white pages on this VM, ours draws IconServices' document icons (page with text, "CSV" tag); labels differ by about 1 px in weight/position.
* **Finder window**: the real window has the Tahoe sidebar over the full height (Recents, Shared, Favorites, Locations with iCloud Drive / alex / disk / AirDrop / Trash, Tags), the toolbar in the title row (view switcher collapsed to a popup at this width, share, tags, action, search icon), no status bar by default (ours shows one with the size slider), a preview pane in gallery view (ours has none).  Ours: sidebar below the toolbar without Recents / Shared / iCloud / AirDrop / Trash / Tags, a visible "Search" field.
* **List view**: real columns Name / Date Modified / Size / Kind ("Plain Text", "CSV Document"); folder rows have a disclosure triangle (ours not); ours showed "text" in Kind until bug 4 (re-measure).
* **Column view**: real has a preview column (icon, name, kind, size, dates); ours has only folder columns.
* **Menus** (`real-06-menus.txt` vs `cocoa-06-menus.txt`, the accessibility trees; `diff` shows about 60 lines): the real menus have items ours lacks (Empty Trash in the Finder menu, Open in New Tab, Always Open With, Get Summary Info, Compress, Duplicate Exactly, Slideshow, Manage Shared File, Eject, Find by Name, Copy "x" as Pathname, Copy as Link, Paste / Move Item Here / Paste Exactly, Enclosing Folder, Show Progress Window, Tips for Your Mac) and ours has some the real does not (New Burn Folder enabled, Group By in another place, Show All Tabs, Minimize All, an item per Info window).  The Help menu of ours only has a disabled "Mac User Guide" (the real one has the Search field).  `FCMenu.m` belongs to another agent: not touched.
* **Get Info**: the real window is a narrow inspector (General, More Info, Name and Extension, Comments, Open with, Preview, Sharing and Permissions as disclosure sections); ours is a flat list in a wider window at another position.
* **Context menu of the desktop**: real: New Folder, Get Info, Change Wallpaper..., Edit Widgets..., Use Stacks, Sort By, Clean Up, Clean Up By, Show View Options (with icons); ours has no "Edit Widgets...", reads "Change Desktop Background...", has no icons.
* **Dock**: the Dock is the Mac's own (its tile list is not pearOS' list: Safari, Numbers...); it is the same in the real-Finder and Cocoa-Finder pictures.


## The window, item by item (2026-12-02, window work on `apps/finder-cocoa`)
Reference: `~/.pear/finder-reference/real-02-window-*.png` (real Finder, window 920 x 520 at 180,64, dark appearance), `real-05-getinfo.png`; pearOS side: the GPU test VM (VNC captures, `test/e2e/vncctl.py`).
Everything below was measured on the real pictures (screen pixels = points at 1280 x 800) and built with the real AppKit calls the real Finder uses; it runs on pearOS and compiles on the Mac.

| item | real Finder (measured) | in `apps/finder-cocoa` |
|---|---|---|
| window | full-size content view: sidebar glass over the full height, traffic lights inside it, toolbar in the title row 52 high, floating glass sidebar inset 8 pt, 192 wide (item 200) | `NSWindowStyleMaskFullSizeContentView` + `NSSplitViewController` (`NSSplitViewItem sidebarWithViewController:`); AppKit draws the glass; content laid out under `contentLayoutRect` (`FCBrowser.m`) |
| sidebar rows | Recents, Shared (no title); Favorites: Applications, Desktop, Documents, Downloads; Locations: iCloud Drive, home (alex), disk, AirDrop, Trash; Tags: Red .. Gray; row pitch 32, group title 11 pt, icon at 20, title at 46 from the panel edge | `FCSidebar.m`: `NSOutlineView` source list, group rows for the titles; symbols clock, folder.badge.person.crop, appstore*, menubar.dock.rectangle, doc, arrow.down.circle, icloud, house, internaldrive, airdrop*, trash, circle.fill (* CoreGlyphsPrivate; where that catalog is not on the system a public look-alike is drawn) |
| sidebar settings | Finder Settings > Sidebar | Settings window with a toolbar of four panes (General, Tags, Sidebar, Advanced); `SidebarShow<Item>` keys in `com.apple.finder` (the real Finder keeps the list in `com.apple.LSSharedFileList.FavoriteItems.sfl3` and `com.apple.sidebarlists.plist`: NOT verified, see below) |
| status bar, path bar | off until View > Show Status Bar / Show Path Bar; the keys are the well-known `ShowStatusBar`, `ShowPathbar` of `com.apple.finder` | both off by default, the toggles write the two keys |
| toolbar | back/forward (group, 36 pt buttons), title, view modes (group: four icons, collapsed to a popup with the arrows when narrow), Group By (icon `square.grid.3x1.below.line.grid.1x2` + chevron), Share (`square.and.arrow.up`), Edit Tags (`tag`), Action (`ellipsis`), Search (collapses to the magnifier) | `NSToolbarItemGroup` (momentary / select one), `NSMenuToolbarItem`, `NSSearchToolbarItem`; adjacent items share one glass capsule through `NSToolbarSpaceItemIdentifier` |
| list view | rows 20 high; columns 310 / 181 / 97 / 131 in a 720 wide list; folders have disclosure triangles; "Today at 04:03", "2 bytes", Kind "Plain Text" (Get Info says "Plain Text Document") | `FCListView.m` (`NSOutlineView`), `FCEntry.m` (`FCListDateString`, `FCByteString` = `NSByteCountFormatter` file style: "Zero bytes", "2 bytes", "4 KB"; `FCListKindString`) |
| column view | the whole path from the root, columns 221 wide + 11 pt handle (pitch 232), preview column 240 wide at the right; box 203 x 231 at 10 from the pane's edge, name 14 pt, "Kind - size" 13 pt grey, "Information" 13 pt bold, rows Created / Modified (11 pt, values bold, right aligned, separators), a line, "More..." with an ellipsis circle at the bottom | `FCColumnView.m` (root `/`, selection path to the window's folder, whole columns visible), `FCPreviewPane.m` |
| gallery view | preview box 32 from the toolbar and the sides, strip of 48 pt thumbnails 59 apart with a 3 pt grey frame on the selected one, inspector 240 wide at the right (icon, name, "Kind - size", Information, Tags, More...) | `FCGalleryView.m`, `FCPreviewPane.m` (gallery style) |
| Get Info | 265 wide inspector, header (icon, name, "Modified: Today, 04:03", size at the right, tags field), disclosure sections General, More Info, Name & Extension, Comments, Open with, Preview, Sharing & Permissions (20 pt headers, labels right aligned ending at 67, values from 72, 11 pt) | `FCGetInfo.m`; the open sections are kept in `FXInfoPanesExpanded` (keys General, MetaData, Name, Comments, OpenWith, Preview, Privileges: the real Finder's) |

Test aids of the window: `/tmp/finder-open` (path and view mode), `/tmp/finder-do` (`select NAME`, `info NAME`, `settings`, `statusbar`, `pathbar`, `sidebar`, `mode N`, `size N`, `frame X Y W H`, `dark`), `/tmp/finder-nosplit` (the same window without the split view controller).

## Not verified / left
* The scenario suite was run on the real Finder only for the desktop-side scenarios (see "Real Finder runs"); the window scenarios (6 to 9, 12) use the toolbar and sidebar offsets of our window and the real toolbar has another layout, so they were not ported.
* No pixel parity yet (percentages above); the pearOS side of the comparison needs the same scene (`test/ref/capture-mac.sh --fixture` makes the files; window frame 920x520 at 180,64).
* Not done in the Finder: widgets, Tags, Spotlight search, AirDrop / iCloud sidebar items, burn folders, Share, tabs, full screen (see `FINDER-REPLACEMENT.md`).

## Real Finder runs (the same harness against the real Finder, `mac-e2e.sh OUT real ...`)
Run: `~/.pear/finder-e2e-mac/final-real/` (the first two lines come from an earlier run of the same harness).
PASS: s01 (menu titles, the five files, live update), s02 (selection, rubber band, Cmd-A), s04 (New Folder, rename by typing), s05 (duplicate, trash, Empty Trash), s11 (context menus), s13 (Cmd-W, Dock tile), s14 (stability), s15 (menus, File > New Finder Window).  s03 failed two checks that are about the harness, not the Finder: the window did open and listed inside.txt, but the real window opens at its own saved frame (title at another place than the OCR crop for our window) and TextEdit did not start within 10 s (Preview did).  So the scenarios describe the real Finder's behaviour: the same checks pass on both for the desktop, rename, trash, menus and context menus.
Observed on the real Finder while doing so: its window opens in the last view mode used (here gallery), at (180,96) with the full-height sidebar; Cmd-N keys work as ours; the desktop icons of text and CSV files are blank white pages on this VM.

## Host problem met on the way
The Mac VM froze for 20 minutes: the host disk (`/`) was full (100 MB free; the qcow2 of the VM and other jobs grow), QEMU paused the VM with `io-error` (`query-status` over `~/.local/share/reims-ctl/vms/mac/qmp.sock`; `cont` after freeing space resumes it, no corruption).  Freed 2.9 GB (npm and apt caches).  The disk is still at 100 %: whoever starts the next big build should free space first.

## Pixel diff of pearOS against the real Finder (2026-12-04)
See `FINDER-PIXEL-DIFF.md`: the pearOS side of the same scenes (`test/ref/capture-pear.sh`), the per-scene percentages (`test/ref/compare.py` with masks, regions, heat maps), what was fixed and what is left with its measured cause.
