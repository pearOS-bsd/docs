# The Cocoa Finder on macOS

The same source that is built for pearOS can run on the Mac test VM (macOS 26.7.2, `reims-ctl start mac`, ssh
port 2229, 1280x800, SIP off) as the Finder. The tools are in `apps/finder-cocoa/test/ref/`; its `README.md` has
the setup, the scene and the restore steps.

## Replacing the Finder without touching /System

The system volume is a sealed snapshot and is not modified.

* `fcmac.sh` builds `~/fc/Finder.app` with the SDK, bundle id `com.apple.finder`.
* The app is signed ad hoc with the real Finder's entitlements (AMFI is relaxed on the VM) and gets TCC rows for
  Desktop, Documents, Downloads, full disk access, accessibility and input events.
* `finder-switch.sh ours` boots out Apple's job `com.apple.Finder` and bootstraps a job with the same label that
  runs our binary. The menu bar, desktop, windows, Dock tile and Apple Events are then served by it.
* `finder-switch.sh real`, or a reboot, restores Apple's Finder (the job lives in `/tmp`).

## Scenarios

`mac-e2e.sh OUT ours|real` runs 15 end-to-end scenarios (the desktop and window scenarios s01 to s15 of
`FINDER-E2E.md`). Input is posted with CGEvent (`cgev`), results are read from `screencapture`, tesseract, the
file system and the accessibility tree.

* Ours: 15 of 15 scenarios, 77 of 77 checks (with the window layout of the time of the run; a later run is not
  verified).
* Real Finder: the desktop, rename, trash, menu and context menu scenarios pass. s03 fails two checks that
  belong to the harness (the real window opens at its own saved frame). The window scenarios (s06 to s09, s12)
  use the offsets of our window and are not ported.

## Behaviour that differs between macOS and pearOS

* The Mac window server hit-tests a transparent window by its pixels, so a click on alpha 0 goes to the window
  below. The desktop view fills its dirty rect with alpha 1/255.
* Making the rename field first responder replaces the window's field editor, and AppKit posts
  `controlTextDidEndEditing:` before the edit has begun. The notification is ignored while the edit starts.
* Edit menu items with an explicit target never reach the field editor, so the Finder forwards Cut, Copy, Paste
  and Select All while a text field is being edited.
* Kind strings come from `NSURLLocalizedTypeDescriptionKey` ("Plain Text Document", "CSV Document"), not from
  `UTTypeCopyDescription`.
* AppKit text fields ignore the Unicode string of a synthetic key event; `cgev` sends key codes.
* The real Finder opens a window in the last view mode used. On this VM it draws text and CSV desktop icons as
  blank white pages.

## Window, item by item

Measured on the real Finder (window 920 x 520 at 180,64, dark appearance; points).

| Item | Real Finder | `apps/finder-cocoa` |
|---|---|---|
| window | full-size content view, glass sidebar over the full height, traffic lights inside it, toolbar 52 high, sidebar inset 8, 192 wide (item 200) | `NSWindowStyleMaskFullSizeContentView` and `NSSplitViewController`; content under `contentLayoutRect` (`FCBrowser.m`) |
| sidebar rows | Recents, Shared; Favorites: Applications, Desktop, Documents, Downloads; Locations: iCloud Drive, home, disk, AirDrop, Trash; Tags; row pitch 32, group title 11 pt, icon at 20, title at 46 | `FCSidebar.m`, `NSOutlineView` source list. Symbols from CoreGlyphsPrivate fall back to public ones when the catalog is missing |
| sidebar settings | Finder Settings > Sidebar | `SidebarShow<Item>` keys in `com.apple.finder`. The real list is in `com.apple.LSSharedFileList.FavoriteItems.sfl3` and `com.apple.sidebarlists.plist` (compatibility not verified) |
| status and path bar | off until View > Show | keys `ShowStatusBar`, `ShowPathbar` |
| toolbar | back/forward group (36 pt), title, view modes (collapses to a popup), Group By, Share, Edit Tags, Action, Search (collapses) | `NSToolbarItemGroup`, `NSMenuToolbarItem`, `NSSearchToolbarItem`; `NSToolbarSpaceItemIdentifier` splits the glass capsules |
| list view | rows 20 high; columns 310, 181, 97, 131 in a 720 wide list; disclosure triangles; "Today at 04:03", "2 bytes", "Plain Text" | `FCListView.m` (`NSOutlineView`), `NSByteCountFormatter` file style |
| column view | whole path from the root, columns 221 wide plus 11 pt handle, preview column 240 wide: box 203 x 231 at 10 from the edge, name 14 pt, kind and size 13 pt, "Information", Created and Modified rows 11 pt, "More..." | `FCColumnView.m`, `FCPreviewPane.m` |
| gallery view | preview 32 from toolbar and sides, strip of 48 pt thumbnails 59 apart, 3 pt frame on the selected one, inspector 240 wide | `FCGalleryView.m`, `FCPreviewPane.m` |
| Get Info | 265 wide inspector; header; sections General, More Info, Name & Extension, Comments, Open with, Preview, Sharing & Permissions (20 pt headers, labels end at 67, values from 72) | `FCGetInfo.m`; open sections in `FXInfoPanesExpanded` (General, MetaData, Name, Comments, OpenWith, Preview, Privileges) |

## Reference pictures

The real Finder's screens are Apple's UI and stay out of the repositories. `capture-mac.sh` writes them to
`~/.pear/finder-reference/` on the test machine (`real-*`, `cocoa-*`, `cmp-*`); `real-06-menus.txt` is the
accessibility dump of the real menus.
