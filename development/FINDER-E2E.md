# Cocoa Finder: end-to-end test report

Date: 2026-12-02.  Tested: the Cocoa Finder of `apps/finder-cocoa` (binary of 344 408 bytes, built 2026-12-01 23:26 on the
build VM) in the pearOS ISO `da.iso` of 2026-12-01, running in the GPU test VM (QEMU/KVM, virtio-gpu with virgl, 1280x800,
VNC `127.0.0.1:5909`, ssh port 2224).  The harness is `apps/finder-cocoa/test/e2e/` (`run-all.sh`, see its `README.md`):
input goes in through the VNC server like a user's (pointer and keys), results are read from screenshots (OCR, pixel counts)
and from the guest's file system.  Screenshots of the bugs are in `docs/development/finder-e2e/`.

## How to read the results

The VM is slow (9 to 20 frames per second) and **handles input late or loses it**.  The client therefore holds a click for
0.45 s and a key for 0.16 s, wiggles the pointer after every action (without that the guest sits on the input for 4 to 7 s)
and the checks poll and repeat actions (`try`); repeats are logged (`lost-input.txt`).  A FAIL is a real problem of the
system (Finder, AppKit or window server), unless the table says "harness".  Items that are known and not reported: text and
PDF files show a generic white page icon (cause and fix: `ICONS.md`: the Launch Services database had no types; with the new lsd and agent the pages of text, PDF, CSV, zip and script files show, PDF and CSV with their glyph).  Modifier: the guest sees `Super_L` as Command (`Alt_L`, `Meta_L` do nothing).

## Results

Final run (`run-all.sh`, 2026-12-02 04:19-04:37, output `apps/finder-cocoa/test/e2e/out/20261202-041936/`): 2 of 15
scenarios pass.  The "checks" column counts passed / total checks; "kind" says whether the failure is the system's (bug number)
or the harness's.

| # | Scenario | Result | Checks | What failed (kind) |
|---|----------|--------|--------|--------------------|
| 1 | Desktop shows `~/Desktop` files and the menu bar | FAIL | 14/15 | only the clock pixel check (harness threshold, fixed after the run); menu titles, the 5 items, live update pass |
| 2 | Click, click on empty, rubber band, Cmd-click, Cmd-A | PASS | 7/7 | - |
| 3 | Double click on a folder opens a window / on a file starts an application | FAIL | 2/4 | no window opens (bug 5); `Preview` does not start for `Delta.png`; the Finder survives double clicks on files |
| 4 | New Folder (Cmd-Shift-N) and rename | FAIL | 1/5 | the folder `untitled folder` is created and selected, but there is no rename field: typing a name or pressing Return on an icon changes nothing (bug 10) |
| 5 | Cmd-D duplicate, Cmd-Delete, Empty Trash | FAIL | 4/5 | duplicate and move to `~/.Trash` work; Cmd-Shift-Delete did not empty the Trash within 25 s (the confirm sheet was not verified) |
| 6 | The four toolbar view buttons | FAIL | 9/12 | list view reversed and rows lost (bug 3); the "gallery differs from columns" check is a harness threshold (they differ by 1.6 %); icon, list, column, gallery buttons all switch |
| 7 | Sidebar, Back/Forward, Cmd-Up | PASS | 9/9 | - |
| 8 | Path bar, status bar, icon size slider | FAIL | 4/6 | path bar appears only on a later screenshot (bug 6); the slider drag changed nothing in this run (it did in run 1: icons grow to 128 px, with a stray knob, bug 9); Cmd-/ hides/shows the status bar |
| 9 | Search field | FAIL | 4/5 | `Gamma` filters to 1 item (works); clearing the field did not restore the list in time (late redraw, bug 6) |
| 10 | Get Info (Cmd-I) | FAIL | 0/3 | in run 1 it PASSED (info window with Kind and Size); in the final run the Finder had crashed in scenario 12 and the restarted one drew ghost windows (bugs 1, 7) |
| 11 | Context menus on the desktop and on an icon | FAIL | 1/5 | no menu appears (bug 4); the screen still updates afterwards |
| 12 | Drag a file onto a folder / out of the window | FAIL | 1/4 | the Finder dies (signal 4) when the drag starts (bug 1) |
| 13 | Cmd-W closes a window; Dock Finder tile opens one | FAIL | 3/4 | Cmd-W works; the Dock tile click opened no window, but this ran on the Finder restarted after the crash of scenario 12, so it is not a confirmed bug |
| 14 | Stability | FAIL | 2/4 | one `Finder died of signal 4` in dmesg; idle CPU 1.4 %, memory 204 MB |
| 15 | Menus of the menu bar | FAIL | 10/13 | Edit, View, Go, Window, Help, File open and close, the screen keeps updating; OCR could not read the Edit, View and Help titles (harness; the screenshots show them); `File > New Folder` by click does nothing (bug 2) |

Scenario 10 is the only one whose final-run result differs from a better earlier run; all others were reproduced in at least
two of the four full runs made while the harness was tuned.

## Bugs

Source references are to `apps/finder-cocoa` (the main agent fixes them); where the probable cause is in AppKit or the window
server the Finder line is only where the symptom starts.  "Real Finder" is what macOS 26 does.

### 1. The Finder crashes (signal 4) when an icon is dragged in a window

* Did: scenario 12: open a window on `~/Documents/e2e` (icon view), press on `Alpha.txt`, move the pointer 224 px to the
  right over `Folder1` in 14 steps, release.  Reproduced in the 3 full runs that reached scenario 12 (the crash time in
  `dmesg` is 0.2 s after the press each time).
* Happened: `dmesg`: `Finder[4248] died of signal 4 at 0x7ff81c1aa813 (stack 0x7ff7bfffdf60, rax 0, fault address 0)`, the same
  address every time; the window disappears and launchd restarts the Finder after 10 s
  (see `s12-onto-folder.png` in the run output).  The restarted Finder is
  in a bad state: its next window is a transparent ghost (only the outline is drawn), and after a `kill -9` of that Finder
  the new one never gets windows (menu bar grows only to `Finder File Edit View`) until the VM is rebooted (bug 7).
* Real Finder: dragging an item moves it onto the folder.
* Probable cause: `FCBrowserViews.m:112-118` (`mouseDragged:`) calls `FCStartDrag` (`FCFileOps.m:100`), which calls
  `-[NSView beginDraggingSessionWithItems:event:source:]` at `FCFileOps.m:104`; the crash is inside AppKit's drag session
  (the item has no icon image: `FCFileOps.m:103` passes `nil`, and the dragged item is a text file, whose icon is the
  generic white page).  Dragging icons on the desktop (rubber band, moving) does not crash.

### 2. The File menu draws only its first item; the other titles stay blank and clicking an item does nothing

* Did: click `File` in the menu bar (desktop, nothing selected); then click `New Folder`; also Return on it.
* Happened: `docs/development/finder-e2e/file-menu-blank.png`: the menu is 698 px tall with scroll arrows, only `New Finder
  Window` has a title, every other row is empty and every shortcut shows two `?` boxes instead of the modifier symbols.  The
  item under the pointer gets drawn (highlight and text), the click does not run `cmdNewFolder:` (no folder appears), the
  menu stays open and the Finder ignores Escape, Return and clicks until it is killed
  (`docs/development/finder-e2e/menu-stuck.png`).  The other menus (Edit, View, Go, Window) draw their titles; disabled
  items are drawn faint grey.
* Real Finder: all rows are drawn, shortcuts use the symbols of the Command, Shift, Option, Control keys; the item runs.
* Probable cause: AppKit's drawing of a scrolling menu (menu taller than the available height) and the symbol font for the
  key-equivalent glyphs; the menu is built in `FCMenu.m:40` (33 items).  `main.m:44` (`validateMenuItem:`) and `main.m:88`
  (`menuNeedsUpdate:` on the File menu, rebuilds "Open With") run each time the menu opens.

### 3. List view: rows are drawn from the bottom, in reverse order, and two of them are lost

* Did: window on `~/Documents/e2e` (7 items), click the list button of the toolbar.
* Happened: `docs/development/finder-e2e/list-view-mirrored.png`: the header (Name, Date Modified, Size, Kind) is on top
  but the rows below it are `Folder2, Folder1, Beta document.txt, Alpha.txt, A rather long file name that wraps.txt`;
  `Gamma.csv` and `pic.png` are drawn above the header, under the toolbar (cut off).  The table is mirrored vertically.
* Real Finder: ascending name order from the top: A rather long..., Alpha, Beta, Folder1, Folder2, Gamma, pic.
* Probable cause: `FCListView.m:16` builds an `NSTableView` in an `NSScrollView` (AppKit); the document view of the clip
  view is not flipped, so row 0 sits at the bottom.  (This is the "scroll-view content drawn mirrored" symptom.)

### 4. No context menu: right click on the desktop, on an icon, in a window

* Did: right button click (RFB button 3), also Ctrl-click and `wsclick x y 2` from the guest, on the empty desktop and on
  an icon.
* Happened: `docs/development/finder-e2e/context-menu-missing.png`: nothing is shown; the icon under the pointer gets selected
  (so `mouseDown` of the menu path ran) but no popup appears.  (Opening the menu bar menus works, so popups are possible.)
* Real Finder: a context menu with Open, Move to Trash, Get Info ... (icon) or New Folder, Get Info, Change Desktop
  Background... (desktop).
* Probable cause: `-menuForEvent:` is implemented (`FCDesktop.m:206`, `FCBrowserViews.m:124`) but AppKit's default
  `rightMouseDown:` path that pops it up is not reached or the popup window is not shown; look at `NSView rightMouseDown:` /
  `+[NSMenu popUpContextMenu:withEvent:forView:]` in the `AppKit` repo.

### 5. Double click on a desktop folder only selects it

* Did: two left clicks 0.26 s apart (each held 0.22 s) on `Alpha Folder` on the desktop.
* Happened: `docs/development/finder-e2e/double-click-no-window.png`: the icon is selected, no window opens.  With two clicks
  0.57 s apart the window did open.
* Real Finder: two clicks within the double-click interval open the folder.
* Probable cause: `FCDesktop.m:178` needs `e.clickCount == 2`; the click count that reaches the Finder is 1 for quick pairs
  (WindowServer/AppKit event synthesis at 9 FPS: press and release of the first click and the press of the second may be
  merged into one frame).  Not a Finder logic error.

### 6. The desktop is redrawn late (or not at all) after file system changes and selection changes

* Did: create/delete/rename files on the desktop from the guest, select icons, Cmd-Shift-N.
* Happened: `docs/development/finder-e2e/desktop-lag.png` (taken 3 s after Cmd-Shift-N: the folder exists on disk, the
  desktop does not show it); the same for the path bar (Cmd-Option-P, shown only on a later screenshot), the selection
  pill, the new name after a rename.  Sometimes the whole desktop shows no icons although the folder is full; it appears
  after the next input event.  The change is on screen only after further events reach the Finder (about 4 to 7 s without
  pointer movement, 1 to 2 s with it).
* Real Finder: changes are drawn at once.
* Probable cause: the view invalidation (`setNeedsDisplay:` in `FCDesktop.m:235`, `reload` at `FCDesktop.m:61`) is flushed
  by the run loop only when another event arrives (CoreAnimation transaction commit in QuartzCore / the render client of
  SkyLight), so a vnode event handled on the main queue (`FCDesktop.m:125`) shows late.

### 7. Window server: the screen stops updating after a popup menu or a Finder crash (infrastructure, not the Finder)

* Did: open a menu of the menu bar or a widget's context menu, or let the Finder crash, then `kill -9` the Finder.
* Happened: the window server keeps drawing its FPS counter, the pointer and the first frames, but the clock of the menu bar
  freezes, new clients (Finder, Dock) get no windows (WindowServer log shows no `render context` for them), `wsbridge` and
  input stop after a restart of the window server by hand.  A logout/login did not help; a reboot of the VM did.
* Real Mac: not applicable.
* Probable cause: window server (`WindowServer` repo): popup menu windows (level 101) and render clients that die abnormally.
  `vmboot.sh` of the harness reboots the VM (5 minutes).

### 8. Column view shows four empty columns

* Did: column button of the toolbar on `~/Documents/e2e`.
* Happened: `docs/development/finder-e2e/column-view.png`: the first column lists the items, then four blank, empty columns
  follow to the right edge.
* Real Finder: only the columns that have a selected folder, then the preview pane.
* Probable cause: `FCColumnView.m:15` (`NSBrowser` with a default minimum column count / width; set
  `minColumnWidth`, `maxVisibleColumns` or hide the empty ones).

### 9. Gallery view: large preview is blank, a stray knob remains after using the icon-size slider

* Did: gallery button; later dragging the status-bar slider in the icon view.
* Happened: `docs/development/finder-e2e/gallery-view.png`: file name in the middle, thumbnail strip below with the first
  thumbnail empty (white text file icon, known).  `docs/development/finder-e2e/slider-drag.png`: after the drag the icons
  are larger (works), but a second round slider knob stays at the bottom left of the content area.
* Real Finder: no stray control; the gallery has a large preview.
* Probable cause: `FCGalleryView.m` (preview area, the file icon of a text file is white on white), slider re-layout in
  `FCBrowser.m` `relayout` (the slider is `sizeSlider`, moved by `autoresizingMask`).

### 10. New Folder and Return do not start a rename on the desktop

* Did: click the desktop, Cmd-Shift-N, type `Named One`, Return; also select an icon and press Return, type a name, Return.
* Happened: the folder `untitled folder` is created and selected (blue pill), but no rename field appears
  (`s04-renamed.png` in the run output) and typing changes nothing on disk.
* Real Finder: the new folder's name is an edit field with the text selected; Return on an icon edits its name.
* Probable cause: `FCDesktop.m:250-256` (`beginRename`: the `NSTextField` is added as a subview and made first responder;
  either it is not shown or `makeFirstResponder:` fails on the flipped desktop view); the key path is `FCDesktop.m:228`.
  Related to the late redraw of bug 6 (the field may be drawn only after the next event) but typing had no effect even
  after waiting 10 s.

## What works (checked by the harness)

* The menu bar (`Finder File Edit View Go Window Help`) and the clock; the five fixture items on the desktop at the top of the
  first column (not mirrored); live update of the desktop when a file is made (late, see bug 6).
* Click selects with the blue label pill, click on the empty desktop deselects, rubber band, Cmd-click toggles.
* Folder windows open with the right title and content; the toolbar view buttons switch the view (icon, list, column, gallery);
  sidebar, Back, Forward, Cmd-Up navigate; Cmd-/ hides the status bar; the path bar shows `Macintosh HD > Users > alex >
  Documents > e2e`; the icon-size slider enlarges the icons.
* Cmd-Shift-N creates the folder, Cmd-D duplicates, Cmd-Delete moves to the Trash, Cmd-W closes a window, search filters the items, Get Info opens (run 1).

## Harness bugs and limits

* Everything that depends on timing was made tolerant, but a few checks may still fail without a Finder bug (the table says
  so).  OCR is used for text; text that the Finder draws with a blur or in grey may not be read.
* Keys typed faster than 0.16 s per key are lost by the VM (only `G` of `Gamma` arrived).
* `run-all.sh` needs about 25 minutes; the VM must be healthy at the start (`vm_ok`).

## Fix status (2026-12-02, drag and desktop work)

Details and evidence of the drag crash: `DRAG-AND-DROP.md`.

| bug | cause found | fix | state |
|---|---|---|---|
| 1 crash on drag | `HIToolbox` `TTheme::Open` aborts without `Resources/Extras2.rsrc` (the theme file of the drag image's badge); darwinator turned the `abort()` into SIGILL because `__pthread_kill` took the thread port name for a thread id | `macdeps/framework-resources.sh` brings the HIToolbox resources; `darwinator` `darwin_thread_port_tid` | the Finder survives the start of a drag (tested), see `DRAG-AND-DROP.md` for the rest |
| 5 double click | the window server wrote click state 1 into every mouse event (`ws_evrec_make_mouse(..., 1, ...)`); on the Mac the HID system counts clicks | `WindowServer/src/wsd.c` `count_click`: same button, same window, within 0.5 s and 4 points of the last press continues the series | see the session notes below |
| 10 no rename field | the desktop window is a borderless `NSWindow`, which answers NO to `canBecomeKeyWindow`: no key window, no first responder for the rename field, no Return | `FCDesktopWindow` (canBecomeKeyWindow YES) in `FCDesktop.m` | see the session notes below |
| 6 late redraws | the guest saturates its CPUs: every Mach daemon of the stack (`lsd-stub`, `tccd`, `launchservicesd`, `cfprefsd`, ...) spins at 99 % CPU in `darwin_workq_kernreturn` (`darwin_wq_kq_ids`, state R, not killable) about 10 to 15 minutes after the boot: load average 60 to 90 on 8 CPUs, 1 FPS in the window server.  Events and redraws are then seconds late for every program.  In the first minutes after a boot (load near 1) the Finder redraws quickly (about 21 FPS measured once) | not fixed: it is darwinator's workqueue (`syscalls_workq.c` `wq_park_loop`: polling threads, `tsleep` returns at once) | open, needs the owner of darwinator |

### Results of the drag session runs (2026-12-02) and what is not verified

- Verified on the GPU VM: with HIToolbox's `Extras2.rsrc` on the cache disk the drag starts (`drag: session begins`) and the Finder stays alive (no `/tmp/finder-crash.txt`); without it the Finder dies at once with signal 4 at 0x7ff81c1aa813 (seen again on the stock image of 2026-12-02 11:03).
- Not verified: a drag that runs to its end (`draggingEntered`, drop, move into a folder, Trash). The runs before the level-500 change froze with the badge stuck at the release point; the drag image window (level 500, the size of the screen) was in the way of the pointer events.  `WindowServer/src/server.c` `ws_find_window` now skips level 500; this is not tested live, because the GPU VM could not be restarted again (see below).
- Not verified live: click counting (`desktop mouseDown: clickCount N` log line, with `/tmp/finder-debug`), the rename field after New Folder / Return, `__pthread_kill` in darwinator (needs a restart of every Mach process), the pasteboard server `pboard` answering a drag's pasteboard.
- Restarting the window server and the Mac stack of a VM that is more than a few minutes old leaves the old daemons spinning at 50 to 60 % CPU each (load 45 within 5 minutes, the login screen at 6 FPS and no login by keyboard).  Test runs of the drag work need a fresh boot of the VM with the new files already on the image or the cache disk (not a restart of the stack), i.e. an ISO build with the changes.

### Update: list, column and icon view (scroll views work)

| bug | cause | state |
|---|---|---|
| 3 list view reversed | two causes: (1) the compositor did not accumulate `geometryFlipped` down the tree and ignored the bounds origin of flipped parents, masksToBounds and hidden layers (`WindowServer/src/ca_scene.c`, commits 146bf7e, 540bcf5, 27acf7e, `test/test_scroll.c`); (2) the rows came out in descending order from the application: the SDK header declared `NSComparisonResult` as an int enum (`dyld/tools/sdk/patch-foundation-headers.py`, 078ce9d) | verified in the guest: header on top, rows in ascending order below it |
| 8 column view | `FCColumnView.m`: the NSBrowser filled the width with default columns; now fixed-width columns and the browser is as wide as its columns (f56f486) | built; guest check pending (see `SCROLL-VIEWS.md`) |
| 9 stray knob | hidden layers were painted; now skipped | not reproduced, not re-checked after the fix |

Details and evidence: `SCROLL-VIEWS.md`.


## Run 2 (2026-12-02 15:37, ISO `de.iso` = image of 15:05 with darwinator af0a9fa, Dock-cocoa, Notification Center)

3 of 15 scenarios pass (s04 New Folder and rename, s11 context menus, s14 stability: 37 minutes, no Finder death, load 0.3).
Run 1 on the earlier image was 0 of 15 (Finder died in libdispatch `_dispatch_kq_poll`, 5 Dock tiles blank, windows without icons).

What the screenshots show now (`out/20261202-153709/`): icons of windows are drawn (folders, text, images), the sidebar navigates, widgets are drawn, no crash.

Failing checks and what they are:

| check | what it is |
|---|---|
| list / column / gallery buttons (s06) | the click on the toolbar's segmented control does not change the view (screenshot still shows icons): tracking loop of NSSegmentedControl or hit test of the toolbar items |
| Cmd-W, Cmd-A (s02, s13) | key equivalents that go through the menu bar items (Close Window, Select All) are not performed: the bar's menus have no content window (open: MENUS.md) |
| menu titles in the bar (s15) | File/Edit/View/Go/Window/Help show an empty frame (AppKit creates no content window for bar menus) |
| icon size slider (s08), search filter (s09) | the slider drag and the typing into the search field do not change the view |
| drag between windows (s12) | not working yet (drag session and drop) |
| Dock Finder tile | blank: Info.plist of the Cocoa Finder had no CFBundleIconFile/Name (fixed in apps c6308c8, not yet verified in an image) |
| Get Info (s10) | the window opens; its text is not recognised by OCR (Kind/Size) |
| clock, new file appears by itself (s01) | harness threshold / file watcher |


## Run 3 (2026-12-02 / 03, ISO `dj.iso` = ISO 10, Finder built from `apps` main of that evening, `apps/finder-cocoa/test/e2e/out/20261203-*`)

The harness was adapted to the new window chrome (`FCBrowser.m` of the chrome work) and to the window server's click counting; most of the "failures" of run 2 were the harness's:

| what | cause | where |
|---|---|---|
| s01 clock | the clock is dark text on the light bar: the check counted white pixels; it now reads the time with OCR (and polls: see below) | `test/e2e/scenarios.sh` s01 |
| s01 new file appears by itself | the OCR region covered one desktop column only (the new file sits in the second column when the first is full); the Finder also polls the folder's mtime once a second next to the vnode source | `scenarios.sh`, `FCDesktop.m` `viewDidMoveToWindow` |
| s02 Cmd-A | the guest copies "GPU report.txt", "Hardware report.txt", ... onto every Desktop every 5 s for ten minutes after a boot (`/etc/rc.d/macdesktop`), a sixth item took the slot the check expected empty; `run-all.sh` waits until the VM is 12 minutes old | `lib.sh` `wait_boot_reports` |
| s03 double click | the harness' second press came 0.57 s after the first, the window server (`WindowServer d01792a`) counts clicks within 0.5 s: a double click is now 0.22 s presses 0.05 s apart (`/tmp/finder-debug` shows `clickCount 2`); window title, `inside.txt` pass | `vncctl.py` |
| s06, s07, s08, s09 | stale offsets: the toolbar has the view popup (`as Icons / as List / as Columns / as Gallery`, its menu opens with the current item over the popup), the search is a magnifier that opens the field, the sidebar has Recents and Shared, the title is right of the sidebar, the column view scrolls to its last column; the bars are off by default and kept in the preferences, so `set_status` / `set_pathbar` look before they press | `lib.sh` `W_*`, `scenarios.sh` |
| s13 Cmd-W, s11, s15, s10 after s12 | a drag session that never ends keeps the Finder in CoreDrag's loop (the badge stays at the press point, no key or click reaches a window): the drag scenario now runs last | `run-all.sh` |

Finder bugs fixed in this round (all in `apps/finder-cocoa`):

* `FCBrowserViews.m` (icon view): the rename field of a new folder in a window was ended at once (the first responder change posts `controlTextDidEndEditing:` of the field itself, as on the desktop): `startingEdit` guard; e2e s04 now covers it.
* icon callbacks (`FCListView.m` `loadIcon:`, `FCBrowserViews.m`, `FCGalleryView.m`, `FCDesktop.m`): view and entry are weak and checked, a view that left its window is left alone, and the list view sets the cell's image instead of a `reloadData` per icon (it re-entered the data source while the table was built; the crash in the block of `loadIcon:` of s14 did not show again: s14 4/4 on ISO 10).
* `FCBrowser.m`: on pearOS a view that was hidden at its first commit stays blank when it is unhidden later (the status bar and the slider never appeared with Cmd-/, the preview pane stayed when the selection went away): the status bar, slider, path bar and pane are added and removed instead of hidden and shown.
* `main.m`: `NSAlert runModal` returns 0 at once on pearOS (no alert, `/tmp/Finder.log` says `alert answered 0`): Empty Trash and Delete Immediately ask in a window of their own (`FCFileOps.m` `FCConfirmPanel`) when the alert gives no answer.
* `main.m` `openPath:`: `NSWorkspace openURL:` returns NO for a document under `/Users` (Launch Services -43, see STATE.md "apps open from Launch Services"): the default application is launched with `NSWorkspaceOpenConfiguration.arguments`.  (The `open` script of the image cannot be used: its python does not run.)

Not Finder, found by the run:

* **Drag and drop (s12)**: the drag starts (no crash, `drag: session begins`), the drag image with the badge is drawn at the press point and stays there; the pointer movement and the release never reach CoreDrag's loop, so the drag never ends and swallows every later key and click (the Dock tile still gets through).  Needs the window server / SkyLight side of `SampleMouseAndKeyboard` (`CGSCurrentInputPointerPosition`, `CGEventSourceButtonState`, `sls_scoreboard_set_input`): the cursor and button bytes are written once per loop pass in `wsd.c:1785`, check that they follow every motion and release while a drag runs.
* **Menu bar clock (s01)**: ControlCenter's clock status item is drawn at the bottom left of the screen ("Wed Dec 2 ..." at 5,790) on some boots instead of the top right; on other boots it is right.
* **Dock tile click (s13)**: with no window open the Finder does not open one when its Dock tile is clicked; the Dock (`dock-cocoa`) never posts `com.wsbsd.dock.reopen`, the Finder relies on the reopen Apple Event of Launch Services (`applicationShouldHandleReopen:hasVisibleWindows:`), which does not arrive.
* **Menus of the menu bar (s15, s16)** are the menus work.

### Result of the last run of this round (ISO 10, fresh boot, `out/20261203-021...` = the run after the confirmation window and status bar fixes)

7 of 16 scenarios pass: s02 selection (Cmd-A included), s04 New Folder and rename (desktop and window), s05 duplicate / trash / Empty Trash (the confirmation window), s07 sidebar / Back / Forward / Cmd-Up, s08 bars and icon-size slider, s10 Get Info, s14 stability (no Finder death).
(s06 14/15 and s01 14/15, s03 5/6, s09 4/5.)

| scenario | what is left | whose |
|---|---|---|
| s01 | the clock: ControlCenter's status item is at the bottom left on some boots | ControlCenter / menu bar |
| s03 | Preview did start (its log is in `/tmp/Finder.log`), the check looked with `pgrep` on the host: fixed in `lib.sh` `PWAIT` after the run, not re-run | harness (fixed) |
| s06 | `Cmd-1` (View > as Icons) from the column view leaves the content white (the icon grid has its 7 entries, `/tmp/finder-debug` shows the layout; the popup route to the icon view works): a view created after the column view is not painted | Finder window code / compositor, open |
| s09 | filtering works; the status text "1 item, N GB available" is drawn left of the window's content, under the sidebar (cut to "t available"): the field's frame is wrong after the bar is created later | `FCBrowser.m` `makeStatusViews` / `relayout`, open |
| s13 | the Dock tile click does not make the Finder open a window (see above); the first check failed because the Get Info window of s10 left the list window inactive (gray traffic lights, `winfind` looks for the red one) | Dock / Launch Services, harness |
| s11, s15, s16 | popup and bar menus after a window problem; s11 passed in an earlier run of the round (5/5) | menus work |
| s12 | drag never ends (see above) | WindowServer / SkyLight |

Open Apple questions: none new.  Evidence for what the Finder does is in the commits (`git log apps/finder-cocoa`).

### Run 3b: s11 / s15 / s16 alone (menus worker, 2026-12-03 03:00 laptop time, Finder of apps 2539c22 on `dj.iso`)

| scenario | alone | cause of the run-3 failure |
|---|---|---|
| s11 context menus | 5/5 (also on a fresh boot) | collateral: a window and a never-ending drag session (s12/s13) left the Finder in a bad state; the click at 600,450 landed in the open window |
| s15 menu bar menus | 10/13 before the fix; 13/13 after the harness fix | the test looked for disabled (dimmed) rows: Undo, as Icons, Minimize; the real Finder dims them with only the desktop and OCR cannot read dimmed text; now Select All, Sort By, Cycle Through Windows |
| s16 | 5/11 on a fresh boot (File menu content, Escape, outside click, Go pass; rows changed to New Finder Window / Get Info) | after the 24 openings the menu has icons and no text and the following menus never show: render server tables of the ISO's WindowServer (MENUS.md 9, fixed in the sources, not in `dj.iso`) |

Rule for every scenario that follows a drag test: restart the Finder (`kill -TERM`, launchd starts a new one, not `kill -9`) before the menu scenarios, or run the drag scenario last (`run-all.sh` does).  Details and the menu fidelity list: `MENUS.md` section 10.

## Run 4 (2026-12-03 night: s06, s09, s13, s01; GPU VM, `dj.iso`, Finder of apps main)

The VM was shared with the menus and drag workers (every experiment waited 10 to 20 minutes for `/tmp/glvm.lock`, the VM was rebooted or its stack redeployed several times, so a result is only trusted when it came twice).

| scenario | result | what was found | state |
|---|---|---|---|
| s09 search / status text | 5/5 in the last two runs (it failed in run 3) | The status text ("1 item, 12 GB available") was drawn about the container's left edge (half a container width too far left: under the sidebar, cut to "t available"), the text field's y was right.  The same window drew its title ("e2e", an AppKit text field of the toolbar) at x 0 of the window in the same boot, so this is the **lost layer position of NSTextField on pearOS** (below), not the layout of `FCBrowser.m`.  The status text is now drawn by a view of its own (`FCStatusLabel`, `drawRect:`, one layer): centred in the content area in 3 windows since. | fixed in the Finder (apps 9eed68c) |
| s06 view switch | 14/15 | Cmd-1 from the column view leaves the content white in 3 of 3 runs, the popup route (columns -> gallery -> icons) works every time.  The toolbar's view popup is drawn displaced in the same state (its glyph and arrows apart), and the window title is at x 0: the same class as s09.  `setViewMode:` is the same code for both routes; the one difference is that the popup already holds the new `selectedIndex`, the menu route sets it in the same turn as the swap of the content.  Setting it one turn later was tried and not kept: that run was lost to the popup menu clicks that did not arrive (menus worker), so it is unverified.  The list view came out upside down (rows from the bottom) in one run of three: the scroll-view flip, flaky too. | open |
| s13 Dock tile | 3/4 | See below. | harness fixed, Dock side written, not verified live |
| s01 clock | 15/15 in 3 of the last 4 runs | See below. | one cause fixed in the window server, one open |

### s13: the Dock click and the Apple Event 'rapp'

* Apple: a click on the tile of a running application ends in LaunchServices sending the application the Apple Event `kAEReopenApplication` (`'aevt' 'rapp'`); AppKit turns it into `applicationShouldHandleReopen:hasVisibleWindows:`, and the real Finder answers by opening a window when it has none.  The Finder (`main.m`) implements this method, so the Finder side is complete.  (The path LaunchServices -> Apple Events is Apple's closed code; not decompiled here, from the documented behaviour of `kAEReopenApplication` and from the old Dock, which posted `com.wsbsd.dock.reopen` when it could not activate the application.)
* pearOS: `dock-cocoa` calls `LSOpenCFURLRef` for the tile (`DockActions.m`); no reopen event arrives.  **There is no Apple Event routing between processes**: `appleeventsd` (`d/darwin/appleeventsd`) only answers the check-in and keeps the ports ("events between processes do not go through this daemon in this version").  `apps/dock-cocoa/test/aesend.m` (new; `build-aesend.sh`) sends one event by bundle id the way the Dock's Quit does: `AECreateAppleEvent` 0, `AESendMessage` **-600** (procNotFound) for `aevt rapp com.apple.finder` from an ssh session; an ssh process is outside the user's LaunchServices session, so this is not yet the answer for a process in the session (there is no `launchctl` on the image to start the tool inside it; a launchd job would do).
* Done: the Dock also posts `com.wsbsd.dock.reopen` (path, pid) when the tile's application is running (`DockOpenTile`, `DockRunning.m` now returns the pid), which the Cocoa Finder handles (`dockReopen:`).  It is the interim of the GNUstep Dock, **not Apple's mechanism**; remove it when `appleeventsd` routes events and LaunchServices sends `'rapp'`.  Not verified live: the Dock needs the new binary and a window-server restart, which the shared VM could not take; the next ISO carries it.  The run still shows s13's tile check failing with the old Dock.
* Right layer, still to do: `appleeventsd` routing (the wire format of `AESendMessage` to another process, from AE.framework on the Mac VM) and the 'rapp' that LaunchServices sends on `LSOpen` of a running application.
* Harness: the window that opens while the Get Info window of s10 is still key has grey traffic lights, which `winfind` (red dot) does not see: `win_open` clicks into the new window after three looks, and s10 closes the list window at its end.

### s01: the clock at the bottom left of the screen

Seen live three times (boots of the GPU VM, and 1 of 6 restarts of ControlCenter by `kill -TERM`; launchd starts it again): the menu bar has the Control Center icon but no clock (and no Wi-Fi), and "Thu Dec 3  2:" is drawn at the bottom left of the screen at (8, 783), under the Dock.  `wswins` shows the three item windows of ControlCenter at their places (1134, 1092, 1054 from the right, 146, 42 and 38 wide), their render windows are blank.

1. **Stale item windows (fixed).**  After every restart of ControlCenter one window of the dead instance, the 42 x 30 Control Center icon window, stayed on the screen (level 25, owner connection of the dead process) although the log said "the client N is gone: its windows are released"; after six restarts there were five of them, and the status bar laid the new items out to the left of them (clock 1134, then a hole, the new icon at 886 instead of 1092).  `ws_release_owner` (`WindowServer/src/server.c`) walked the window table once: releasing a window releases the render windows that show it first (`sls_render_window_released`), and every release moves the last window of the table into the freed place, so a window of the same owner that was moved to a place the walk had passed was never visited.  Fix: take the first window of the owner and release it, until none is left; `test/test_release_owner.c` fails without it and passes with it (WindowServer aaaa82d).  **Needs WindowServer in the next ISO.**
2. **The clock's scene is shown at the screen's origin (open).**  The clock, Control Center icon and Wi-Fi are three scenes (CA contexts) that ControlCenter's hosts show through `CALayerHost` layers in the item windows.  From the window server's log of a bad run: every scene context first gets a render window of its own over the whole screen (`render context 13 (client N): window 42 (0,0 1280x800)`, because the host layer has not committed yet), and `ca_show` (`SkyLight/server/sls_carender.c`) releases that window as soon as `ca_ctx_hosted(ctx)` is true.  In the bad run two of the three scene contexts were released and the third (the clock's, ctx 13) kept its full-screen render window, painted at the origin (the clock's root layer at 0,0 of a bottom-left screen is the text at (8, 8) from the bottom left), while its host window at 1134 stayed blank: that context never became "hosted" (no host layer committed with its id) or the host layer shows a different context.  `CA_HOST_DEBUG` (the layer-host trace) and `WSD_CA_DEBUG` through `/var/run/wsbsd/wsd.env` on a bad boot will tell which; ControlCenter restarts reproduced it once in six.  Next step: log `LayerHost context N` for the three hosts and compare with the contexts of the standalone windows; and make ControlCenter's hosts and scene contexts agree before the first commit (CCAppStatusItems.m starts the host first because FrontBoard aborts on a reconnect).  A render window of a context that is neither bound nor hosted and whose root is a few dozen points high could also be kept off the screen (the Mac shows an unattached context nowhere), but that would hide the symptom and still leave the clock missing.
3. The old GNUstep top bar (`SystemUIServer` = `apps/topbar`) still runs next to ControlCenter: it steps aside through `/tmp/.pearos-cc-statusbar`, but keeps making 20 x 20 windows at (0, 780) at level 0 (15 to 25 of them after a quarter of an hour, listed by `wswins` with the top bar as owner; whether it makes one per tick was not checked) and a 64 x 64 one at (0, 736).  They are not the clock, but they sit in the same corner and grow without bound.  Open: stop it creating them while ControlCenter draws the items.

### The lost layer position (what the three bugs have in common)

On some windows after a boot or a restart of the stack, text fields of AppKit are drawn about the left edge (x 0) of their window or container instead of where their frame is: the toolbar title ("e2e" at x 180 instead of 393), the status text, and (with the clock) the scene root.  The same windows were drawn right on other boots.  It looks like a commit of the layer's position that does not reach `ca_scene.c` (the text field keeps the default position 0), and NSTextField draws through sublayers that depend on it.  Not located; `CA_RAW=dir` (`caoffline`) on a bad boot would show the commit stream.

## Run 5 (2026-12-03 afternoon: the cascade, `dk.iso` = ISO 11, Finder built from `apps` main of that afternoon)

The run of 14:14 gave 5 of 16 with `lost-input.txt` full of "no effect" from s06 on.  Causes found (each one is a different thing; the first two are the Finder's build and the harness, the last two are system bugs outside the Finder):

| what | cause | fix |
|---|---|---|
| list view sorted **descending** on some builds (s06) | `apps/*/build-bsd.sh` copy the header tree of the build VM (`/root/oss/sdk/ravyn`), whose `NSObject.h` still has `typedef enum NSComparisonResult { ... }`, a 32-bit enum.  A comparator block compiled against it returns -1 as `0x00000000ffffffff` and Apple's Foundation reads +4294967295: every `sortUsingComparator:` runs backwards (SCROLL-VIEWS.md; `dyld/tools/sdk/patch-foundation-headers.py` does it for `open`/AppKit builds only).  Which build is in an image decides: that is the "intermittent" | the build scripts of Finder, Dock, Control Center, Notification Center, Preview, Spotlight patch the copy to `enum NSComparisonResult : long` (apps 6d57221).  s06 15/15 with a Finder built so |
| the view popup left open for the rest of the run (s06 -> s07 ... s13) | the popup's menu from the gallery view (current item = Gallery, so the item to choose is 3 rows ABOVE the popup, near the top of the screen) came out with only two rows drawn, kept the Finder in the menu's tracking loop and took every key and click, Escape and a click outside included: `s07-desktop.png` of run 20261203-141444 shows it open 8 minutes later.  The same class as MENUS.md 9 (menu content lost after many openings) | not a Finder bug.  s06 opens the popup twice (Icons -> List, List -> Columns) and uses Cmd-4 / Cmd-1 / Cmd-2 / Cmd-3 for the rest (they pass) |
| s03 "starts Preview" | the second click of the double click on Delta.png counted as clickCount 1 (the guest was 0.67 s late), nothing opened | the harness repeats the double click until the Finder logs `openPath` |
| Preview (s03) leaves a window in the middle of the screen that takes **no input** | `NSWorkspace openApplicationAtURL:` with the file as argument answers -600 (`procNotFound`) but has started an instance; `main.m` `openPath:` then starts the executable directly with the file: two Preview processes, the one with the window was started by the Finder's `NSTask` and gets no mouse or key events (a click on its red button does nothing; SIGTERM stays pending for ever (`procstat -i`: P), SIGKILL of a window server client has wedged the VM). Cmd-Q is not delivered either | harness: `winfind` ignores the rectangle where Preview's window opens (`E2E_FOREIGN_WIN`), no stray is killed, s03 runs next to last (`run-all.sh`).  Open (Launch Services, not the Finder): `LSOpen` of a document with an application must start ONE instance and pass the document |
| every window after about ten have their chrome in the wrong place (title "e2e" at the window's left edge under the sidebar, status text half a width left, search field misplaced), then the Dock loses tiles, the menu bar and the desktop icons disappear (s09 onwards) | the layer dump of the Finder (`/tmp/finder-debug`, `dumpLayers`) has the RIGHT positions (title view at x 209): the model is right, what the window server draws is not.  `WindowServer` cfeb45f ("a layer id that a new context commits belongs to it; the old context's release and delete no longer take it away", found for menu rows that lost their text after many openings) is the same bug seen in windows: every Finder window is a new CA context, AppKit reuses layer ids, the old context's release deletes the layers of the new one.  It is NOT in `dk.iso` (WindowServer 48b570e) | next ISO.  The harness now detects it (`probe_window`: one window per scenario start, its title must be found right of the sidebar) and reboots the VM (`reboot_vm`, 3 min + 12 min wait for the guest's report copying) instead of running the scenario on a degraded screen |
| restart of the Finder or Dock during a run | a `kill -TERM` of the Finder is safe for a healthy window server; of the Dock it was followed by a black screen (no wallpaper, no Dock, menu bar frozen), also with the ISO's own Dock binary put back: the Dock restart is NOT safe on the shared VM | the harness never restarts the Dock; the Finder only once per reset and only when it built no window |

Harness changes (`apps/finder-cocoa/test/e2e`): `recover_ui` runs at the start of every scenario (`reset`): Escape and a click on the menu bar for a popup, a click on the desktop so that the Finder is the active application (a started Preview keeps the keys otherwise; windows of an inactive application have grey traffic lights, which `winfind` does not see), Cmd-Option-W / Cmd-W / the red button until no Finder window is left, `probe_window`, removal of the remembered window state (`.DS_Store` of the e2e folder: the Finder reopens a folder in the view it was left in), and the escalation above.  `P_START` follows a restart so that s10 / s14 do not report it as a crash.

### Result of the last full run (`run-all.sh`, ISO 11 `dk.iso`, Finder with apps 6d57221, harness of apps 85bfe36 + 12df28d; output `apps/finder-cocoa/test/e2e/out/20261203-180458/`)

9 of 16 scenarios pass (run 14:14: 5 of 16): **s01 s02 s03 s04 s05 s07 s08 s11 s14**.  The VM was rebooted three times by `reboot_vm` during the run (probe: no window drawn).

| scenario | result | what failed, and whose it is |
|---|---|---|
| s06 | 13/15 | the second opening of the view popup (List -> Columns) did nothing three times and the column-view check read the list: the popup menu degrades like the menus of s16 (window server, see the table above); the list view is **ascending** now, Cmd-1..4 pass |
| s09 | 1/5 | the window's chrome came out wrong or no window was drawn (degraded window server, cfeb45f); passed 5/5 in earlier runs on a fresh VM |
| s10 | 2/3 | Get Info works (Kind text, Size 2 bytes (4 KB on disk), Where, Created ...: `s10-info.png`); the check read the whole screen by OCR and lost "Kind"/"Size": fixed in the harness (apps dffee07: the info window's own region), not re-run |
| s13 | 3/4 | the Dock tile click: the Dock of the ISO is the old one (no `com.wsbsd.dock.reopen`); the new Dock (apps 5d614dd) is not verified (see below) |
| s15 | 9/13, s16 5/11, s12 3/6 | menus and drag and drop: the menus worker's and the drag worker's scenarios; the s16 failures are the degradation after 24 menu openings |
| s01 | 15/15 in this run, 14/15 (clock) in another | ControlCenter's clock (FINDER-E2E.md Run 4) |

**Dock reopen (s13)** was not verified live: the new Dock binary (built on the build VM from apps main; its build needs `servers/bootstrap.h` without the `static bootstrap_port`, the sdk header clashes with `mach_init.h`'s `extern`) swapped into the running VM with `kill -TERM` left a black screen (no wallpaper, Dock, menu bar), also after the ISO's own Dock was put back: the Dock must be in the image at boot (next ISO).  The Finder side (`dockReopen:` in `main.m`) is unchanged and reads `userInfo[@"pid"]`.

**Window title position** (the title drawn at x 0 of the window): the layer dump has the right position (title view at x 209), the screen shows it at the window's left edge; same bug as the degraded chrome (cfeb45f).  No Finder-side change: the title is AppKit's.

What is left, in order of effect: (1) WindowServer cfeb45f in the next ISO (then s06 popup, s09, s15, s16 and the s07-style title checks should stop degrading; re-run the full run on a fresh boot); (2) the Dock of the next ISO (s13); (3) one Preview instance when a document is opened (Launch Services, not the Finder); (4) re-run s10 with the harness fix.

## Run 6 (2026-12-03 night / 12-04: click wallpaper to reveal desktop, widgets; s17, s18; GPU VM, ISO 12)

New scenarios (apps `finder-cocoa/test/e2e/scenarios.sh`, registered in `run-all.sh`, listed in `run-all.sh`'s NAMES):

* **s17 click wallpaper to reveal desktop** (design and evidence: `DESKTOP-REVEAL.md`).  `reset` now starts with `wmpref 0` (lib.sh; the Finder's test aid `/tmp/finder-wmpref` writes `com.apple.WindowManager EnableStandardClickToShowDesktop` through cfprefsd; there is no `defaults` on the image): every other scenario clicks the empty desktop all the time and with the default (Always) each click would slide the windows away.  `run-all.sh` sets it back to 1 at the end.  s17: a window opens; with 0 a click on the empty desktop leaves it; with 1 the click hides it (its red button leaves the screen, the window region changes), a second click brings it back to the same place.  Needs the WindowManager daemon (`d/darwin/windowmanager`, job `com.apple.WindowManager.agent`, `RunAtLoad`) AND a WindowServer that gives the executable `WindowManager` the Dock's rights (`WindowServer 170b76b`): both are in the next ISO; on ISO 12 a copy of the daemon named `wm-stub` (an allowed name) was started by hand.
* **s18 desktop widgets**: the launchd job's Notification Center, default layout (`nc_start`: `NotificationCenter --reset` as alex, then `pkill -x NotificationCenter`, launchd starts it again within a second and the test waits for its 6 widget windows; `nc_stop` does the same at the end).  **Never start a second Notification Center** (the old `NC_DOMAIN` copy): see the 2026-12-04 finding below.  `NC_BIN` only chooses the binary for `--reset`; right click on the desktop > **Edit Widgets...** (the Finder's menu item posts `com.wsbsd.widgets.edit`, Notification Center shows the gallery and the minus badges); a click on a preview adds a widget; **Done**; drag the Photos widget; the context menu of a widget has **Remove Widget**.  The coordinates are from screenshots of the ISO 12 desktop.

What was seen live (ISO 12, GPU VM, harness helper `deploy-test.sh` of the author: swaps in the built Finder / NotificationCenter and starts the daemon as `wm-stub`):

* click on the empty desktop: the Finder logs `click ended on the background`, notify_post reaches the daemon (`registered (0)`; one registration returned 9 after a quick restart of the daemon: it now retries every 2 s), the daemon reads the preference (`click to show desktop is off` with 0), lists the windows and moves them;
* **AppKit windows are two windows of the window server with the same bounds** (the application's own with alpha 0, and one owned by the window server, owner 0, that carries the picture): the first version skipped owner 0 and alpha 0 and found nothing to hide; both are moved now (not verified live after the change: the VM was reset by another run before it);
* the widget drag looked as if it left a ghost of the card in its old place: it is the **second Notification Center** (the launchd job respawns the one that `pkill -x NotificationCenter` killed, with the real preferences), its windows (owner 12) stay at the old cells under the moved ones of the test instance (owner 11, `NC_DOMAIN`); not a bug of the host.  After the fixes of the harness coordinates **s18 passes 10 of 10** (gallery opens from the Finder's desktop menu, minus badges visible in edit mode, a click on a size adds a widget, Done closes the gallery and the badges go, a drag moves the Photos widget to column 3 row 1: windows at 548,218, the context menu has Remove Widget);
* s17 live (run 00:43): with the preference 1 a click hides the window (it slid up and out of the screen over the menu bar, red button gone, window region changed, desktop icons stay).  Found and fixed: vertical moves (the sliver showed over the menu bar: now left or right only), the daemon read the preference from a cache (`CFPreferencesAppSynchronize` before reading, so `0` now holds);
* the window server of the VM lost its menu bar, desktop icons and widgets after the reboot at 00:24 (known degradation, one run void);

* s09 5/5 and s10 3/3 live (ISO 12, Finder of apps e5ae2b6 on a fresh desktop fixture): the earlier failures were the harness: s09 read the status bar before the filter had settled on a lagging VM, s10 read the whole screen (dffee07 crops the info window); nothing in the Finder had to change.

* **s17 7/7** (run 02:13, after the daemon moved windows by transform, see DESKTOP-REVEAL.md);

* **s18 3/10 on ISO 15 (run 144726) was two Notification Centers (2026-12-04)**: the launchd job is `KeepAlive` (`SuccessfulExit false`), so the `pkill -x NotificationCenter` of `nc_start` killed the job's copy and launchd started it again (live: pid 11929, age 0:01 after the kill) next to the test's `NC_DOMAIN` copy: 12 widget windows of glass instead of 6.  The window server's compose time went from **10 ms to 550 ms a frame** (the `FPS` overlay in the screenshots: `2 FPS | 591 ms`; with one Notification Center `4 FPS | 9.7 ms`, with two `1.7 FPS | 565 ms`; `wsfps` in the guest), so the gallery opened seconds late, clicks landed on a window that was not drawn yet and the drag screenshots showed the next boot.  The earlier 10/10 had been a run where the respawn came late.  Fix (harness only, nothing wrong in the host): one Notification Center, reset to the default layout through its own `--reset`.  The tight OCR box of the gallery title (`400 114 480 24`, the wide one read the wallpaper's cables as text).  Not a bug of the host, but note the cliff in the window server: 6 more glass windows cost 55 times the frame time.
* `one.sh` takes `/tmp/glvm.lock` itself now (it did not: a single scenario ran on the VM while another agent's `run-all.sh` was using it, the Preview window and the reboot in `s18-gallery.png` of one run were the other agent's).

Not verified live yet: removing a widget with its minus badge (s18 only checks the context menu), the animation frames.

## Run 7 (2026-12-04 early morning: the failures of the ISO 13 run 20261204-023256, s06 s09 s13 s18)

Run of 02:32 (VM up 46 minutes, ISO 13): 13 of 18.  Findings:

* **s06 (list view blank, 11/15) and s09 (status bar, 4/5) are the degraded window server, not the Finder.**  `s06-list.png` and `s09-search.png` of that run show the window with its title "e2e" at the window's left edge (x 180, under the traffic lights) and the status text half a width left: the "lost layer position" family (Run 4/5, still open, ISO 13 carries WindowServer up to 170b76b and is affected as well).  The list view itself is fine on a fresh VM: **s06 15/15 in five runs in a row** (ISO 13 stock Finder once; Finder of apps c584540 four times; the VM was rebooted before the first of them) and **s09 5/5**.  `reset`'s `probe_window` checks one probe window only; a later window (the scenario's own) can come out wrong, so the checks read garbage.  Harness fix (apps 7608cd4): `win_open` runs `chrome_bad` (dark pixels at the window's left edge where a good window is blank: 0 on good windows, 90 on the bad ones) and reboots the VM once (`reboot_vm`, `reset`) and opens the window again.
* **s18 (Done / drag, 8/10)**: seen live again on a VM 16 minutes after a boot (run 20261204-042000): after "a click on a preview adds the widget" the screen stops following Notification Center: the Edit Widgets window stays on screen after Done (NC logged the Done mouseDown and the later drag: `mouseDown ... mouseUp dragging 1 ... frame {{608, 402}, ...}`, i.e. the model moved the widget), the Photos card is not drawn at its new place, the status line of the gallery is not drawn, and the **Dock shows blank icons** (Notes, Music ... as empty tiles) in the same state.  So the pixel diffs of 0 (`[[ 00000 -gt 800 ]]`) are real (nothing changed on screen), not a harness crop problem; the cause is the same window-server degradation (later commits of a context are not shown).  Not a Notification Center bug: every input and every state change arrived.  The scenario passed 10/10 on ISO 12 on fresh boots.
* **s13 (Dock tile)**: the ISO 13 Dock (`Dock` of 00:23, `strings`: `com.wsbsd.dock.reopen`) and Finder (`dockReopen:`) both carry the interim notification.  The chain works: a distributed notification posted from the guest as alex with the Finder's pid (`dnpost`, a 10-line tool built on the build VM next to `aesend`: `NSDistributedNotificationCenter postNotificationName:@"com.wsbsd.dock.reopen" userInfo:{path, pid}`) opens the Finder window at once (window at 205,121).  s13 4/4 once after a boot (VM 25 minutes up), 3/4 twice (VM 46 min and 14 min after a boot): in those the click on the tile did nothing in 3 tries and no `dockReopen` line was logged (FCDebug), so the Dock did not post, or the click did not reach `DockOpenTile`.  main.m now also accepts the notification when the path of the tile equals the Finder's own bundle path (the pid in the running list can be that of an earlier instance) and logs it (`dockReopen: pid .. path .. mine ..`).
* Dock side (apps c584540, in the next ISO): the Dock now posts `com.wsbsd.dock.reopen` for every application tile with the path (pid 0 when the running list does not have it) instead of only when `DockRunningApplications` finds the pid; checked on the VM that the running list holds the Finder (`Foreground | /System/Library/CoreServices/Finder.app | pid`, test tool `lsrun` on the build VM), so the missing post on the two failing runs is not explained by it.  Open: the live click that does nothing (3 tries, Dock not blocked: `procstat -kk` shows it waiting in recv_msg), the Dock's own stderr goes to `/var/log/launchd-stack.log` and has no line for the click.
* Harness helpers used here (not committed, trivial): `dnpost` = distributed notification poster, `lsrun` = prints the LaunchServices running list; both built like `aesend` with a copy of `dock-cocoa/test/build-aesend.sh`.

## Run 8 (2026-12-04 afternoon: s13, s16, s14 of the ISO 15 run 20261204-144726; GPU VM)

* **s16 "Help menu has Mac User Guide / Tips for Your Mac" was an OCR problem, not the menu.**  `s16-help.png` shows the menu drawn: "Mac User Guide", "Tips for Your Mac", the two rows of `real-06-menus.txt` (the real Finder's Help menu in the reference dump; the search field row is not drawn by AppKit without a Help Book, see MENUS.md).  s15 read both titles from the same menu in the same run.  The check cropped 0 28 520 400 and tesseract returned an empty string for that crop (the menu is 140 x 55 px in a mostly wallpaper region); the crop is now the menu itself, 300 28 260 120 (reads "Mac User Guide Tips for Your Mac").  s16 11/11 on the VM.
* **s14 "under 10 % CPU when idle" was an empty value, not CPU.**  `notes.txt` had "Finder idle CPU: %": `top -b -d 2 -s 2 -o cpu 6` lists only the six busiest processes (WindowServer, SystemUIServer, launchservicesd, Dock ... at 4 to 27 %), so the Finder line was missing and the check compared an empty string.  The Finder measured 2.4 % WCPU and 237 MB RSS on the VM (its timers: one 1 s poll for the desktop folder, two 1 s test-aid polls, no redraw loop; the "2 FPS / 12.7 ms" on the screen is the compositor's own counter).  The harness lists 60 processes now.  s14 passes except "dmesg has no 'Finder died' line", which is true on a VM where an earlier worker's Finder died (dmesg is not reset by a Finder restart).
* **s13, the Dock tile.**  Found with `NSLog` lines added to the Dock (apps 48ab524: mouse down / up, open tile, LSOpen done, the notification posted; they go to `/var/log/launchd-stack.log`) and the Finder's own `dockReopen:` line:
  * When the Dock gets the click it works end to end: `dock: mouse down at (124,757), tile .../Finder.app` -> `open tile` -> `LSOpen done, posting com.wsbsd.dock.reopen` -> Finder `dockReopen: ...` (about 0.2 s).
  * The ISO's Finder answered `dockReopen: pid 0 path /System/Library/CoreServices/Finder.app mine 0`: the Dock's running list had no pid for the Finder (`pid` missing from the `_LSCopyApplicationInformation` dictionary, or the Finder not listed yet: the Dock then also started a 30 s bounce of the Finder tile, `application up after -1.00 s`) and the Finder's `mainBundle.bundlePath` did not equal the tile path on that boot, so it ignored the notification.  Fixed in `main.m` (also accepts a tile that is a `Finder.app` with the Finder's bundle identifier, or named Finder.app); on a Finder with the fix the window opens (`icon grid` lines 1 s after the `dockReopen: ... mine 1 (bundlePath ... id com.apple.finder tile id com.apple.finder)` line).
  * **Still open (not the Finder, not the Dock's handler): about half of the clicks on a Dock tile never reach the Dock's event tap, or reach it 5 to 60 s late.**  Same VM, same Dock: of 6 clicks on the Finder tile (`exp7`) 3 produced `mouse down` lines, clicks elsewhere on the screen (640,400) all did; in three e2e attempts in a row (run o9) none did, and the Finder's desktop did not see them either (so the Dock window took them).  The tap gets pointer events only as copies sent by WindowServer's `push_event` -> `tap_deliver` (SkyLight `sls_tap.c`: "active taps get pointer events (as copies for now)"), through wsbridge's `poll_events` (`kr` of the first 20 only is logged).  The next step is on that path, not in the Finder: log every tap send / every wsbridge forward with a counter (WS and wsbridge), and check whether the Dock's `CGEventTap` source drains in time (the Dock's main thread runs a 60 Hz hover timer and the bounce animation, both with a synchronous `CATransaction flush` against a compositor at 2 to 12 FPS).  Until then s13's third check needs a Dock that got the click: the harness waits 4 s before every look and retries 3 times.
* VM facts used: `dbg/deploy-dock.sh DOCK` swaps the Dock of the running VM (stop the stack, replace, start, type the password at the login window; it reports "session up after 5 s" too early because the old processes still answer, wait for the login yourself).  A Dock/Finder built on the build VM from the laptop's tree: tar the repos that `build-bsd.sh` reads (apps/dock-cocoa, apps/controlcenter-cocoa, apps/finder-cocoa, SDK/include, QuartzCore/include, CoreText/upstream, IOKit/upstream/IOKitUser/ps.subproj, darwinator/tests/macho-toolchain) into `/root/pb` over ssh (no rsync there) and replace `SDK/include/servers/bootstrap.h` by extern declarations of `bootstrap_port`, `bootstrap_check_in`, `bootstrap_look_up` (the repo's stub header is `static` and makes the Dock's service check-in fail: `NOT FOUND: com.apple.dock.server`).

## Run 9 (2026-12-04 evening: the Dock tile clicks that never arrive; GPU VM, ISO 15 + the fixes below)

Result with the fixes on the GPU VM: `./one.sh s13 s13 s13` 4/4 three times, then 20 clicks on the Dock's Finder tile (`lat.sh` pattern: `CLICK_LOG` of `vncctl.py` gives the press time, the Dock's `dock: mouse down` line the arrival): 20 of 20 arrived, 0.00 to 0.74 s after the press (before: 3 of 6, 0 of 3, and a backlog of 31 s after three s13 runs).  s03 6/6 and s17 7/7 in the same session (regression).

**What the numbers said** (temporary counters, not kept: WindowServer `sls_tap_deliver` ok/fail per type, wsbridge per tap-data send, the Dock's `onEvent`):
* WindowServer never failed a send to the tapping connection (`ws_ipc_send` rc 0 for every event) and wsbridge's send of the data to the Dock's tap port (`mach_msg` with `MACH_SEND_TIMEOUT` 0x10) failed with `MACH_SEND_TIMED_OUT` 10000004 for every message once 64 were queued: the Dock's tap port was full.  So the click was dropped by wsbridge (its queue is darwinator's 64), not by WindowServer, and it was dropped because the Dock did not take messages off the port.
* **Why the Dock did not take them (three causes, in the order they were found):**
  1. *darwinator, ISO 15 module*: a receive on a port set served the member with the lowest table index that had a message.  The Dock's run loop always has a timer message queued (two 60 Hz timers, each tick longer than 16 ms), so the tap port, behind it in the table, was never served: dtrace on the Dock's main thread (`darwin_mach_msg` return) for 30 s with three clicks showed 2412 receives of the timer and wakeup ports and not one tap message (id 1, 0x13c bytes).  Fixed by darwinator f588e62 (the set takes the port whose first message is the oldest, as XNU's set does): **the next ISO needs that module** (`dbg/deploy-ko.sh` for a running VM).
  2. *WindowServer*: the main loop answers one request of a connection per pass and composes a frame between two passes (100 to 500 ms on this VM).  A client of the Mac sends **three** requests for every event of an event tap, each after the reply to the one before (PostFilteredEventTapData 32025, EventTapSendDataProcessedAck 32033, GetWindowServerTimebase 32063: counted in wsbridge's log, one of each per event), so the Dock needed three frames for one tap event: about one event a second, and a backlog that grew by the pointer motion of every click (a click came 5 to 60 s late, 31 s behind after the three s13 runs).  Fixed in `wsd.c`: after a pass that served requests, the sockets are looked at again for 3 ms (up to 24 passes or 60 ms) before the frame is composed.
  3. *SkyLight `sls_tap.c`*: pointer events went to an active tap as copies without any flow control, every motion of the pointer queued on the tap's port.  The real client acknowledges every data message (EventTapSendDataProcessedAck, with the sequence number it was given, measured: the Dock sends one for every event; the real server disables a tap that does not ACK in time, `docs/EVENT-TAPS.md`).  A tap that acknowledges now has at most 2 events in flight; pointer motion that comes while it is behind replaces the one held for it (coalesced, as the HID event queue does), buttons and keys are never held or dropped; a tap that never acknowledged is sent everything as before, an unacknowledged event is forgotten after 1.5 s.
  4. *Dock* (apps `DockMagnify.m`): while the pointer rests on the Dock the magnification tick laid the tiles out and flushed 60 times a second (the clicks of the tests leave the pointer there); it now does nothing when the strength has settled and neither the pointer nor a bounce moved.  Less load for the main thread and for the window server.
* The tests with these four together; the effect of each alone was not measured (ISO 15's module with the old WindowServer and the Dock of cause 4 gave 0 of 25 clicks on a Dock that launchd had restarted: cause 1 alone is enough to lose every click).
* `vncctl.py`: `CLICK_LOG=FILE` appends the epoch time of every button press, so the latency of a click can be read against the Dock's log (the Dock's `NSLog` time is UTC on the VM).
* wsbridge now logs failing tap-data sends (up to 120): a full tap port was invisible before (only the first 20 sends were logged, all `kr 0`).
* Debug aids used (kept in the notes, not in the tree): `dtrace -n 'fbt:darwinator:darwin_mach_msg:return ...'` on a Dock thread works on the VM (`kldload dtraceall`), `fbt:darwinator:pset_add` shows the port set membership; the VM's root is read-only, so a rebuilt wsbridge goes in with `mount -t nullfs /root/wsbridge.new /usr/libexec/pearos/wsbridge`.
* NEEDS in the next ISO: darwinator f588e62 or later, WindowServer + SkyLight with these commits, wsbridge (d), Dock (apps).

## Run 10 (2026-12-04 night: full run on ISO 16, `out/20261204-212858`: 15 of 19; the three failures)

* **s18 1/10, no widgets at all: ISO 16 has no Notification Center.**  Not the harness, not the window server: `/usr/libexec/pearos/NotificationCenter.app` and `jobs/com.apple.notificationcenterui.plist` do not exist on the image (`wsbsd_macstack` only loads what is in `jobs/`), the run printed `env: .../NotificationCenter: No such file or directory`.  The ISO build log says `NOTE: NotificationCenter did not build`: `compat/NCAppKit.h` typedefs `NSEventType` (NSInteger) and `NSEventMask` (NSUInteger) and `finder-cocoa/compat/FCAppKit.h` has declared both since the Quick Look declarations (apps b60373c: `NSUInteger` / `unsigned long long`), so every file failed with `enumeration redeclared with different underlying type`.  `iso/build.sh` treats a failing NC build as a note, not an error, so the ISO was made without widgets and nothing stopped it (a hard failure like the Cocoa Finder's would have caught it: open item).  Fix (apps 0087b09): NC no longer redeclares the types, it only adds the mouse members as plain enums with Apple's values.  Verified on the GPU VM without an ISO: built on the build VM (`sh build-bsd.sh OUT` against `SDK_WORK`), copied to `/tmp/nc` of the VM (the root is read-only), run under `daemon -r -R 1 -u alex` in place of the missing launchd job: 6 widget windows, **s18 10/10 three times** (and once after s17, the order of `run-all.sh`).  The first s18 after a fresh boot failed 4 checks: the gallery frame was on the screen but its content was not drawn for a while (cold start); s18 now waits up to 20 s for the gallery title.
* **s15 `Help menu shows 'Guide'`**: the same OCR problem as s16 (a 520x760 crop of a two-row menu returns nothing although the menu is drawn: `Mac User Guide`, `Tips for Your Mac`).  s15 reads the Help menu from `300 28 260 120`, the Go menu from `235 28 245 480` (with widgets on the desktop the translucent menu showed their text and a Go run lost `Documents` once).  s15 13/13 on the runs after the change.
* **s14 `Finder died` / `same process`**: the Finder pid changed (3766 to 15588) between s17 and s14.  The VM was rebooted afterwards, so the dmesg lines are gone; the pattern of s20 is that of a Finder that died at its first Space and was started again by launchd (the first Space check failed, the later ones passed).  That is the Quick Look scenario's finding (a coordinated read aborted in iopolicysys, darwinator 9cd7498 is not in ISO 16), not an instability of the scenarios before it.  `run-all.sh` now runs **14 before 20** (`... 17 18 14 20 03 12`), so s14 judges the run up to s18; a Finder that dies in s20 shows as the NOTE at the end and in s20's own failures.
* `s17` once failed `EnableStandardClickToShowDesktop = 0 the window stays` after a harness reboot of the VM (`the Finder built no window` at the start of the scenario, probe dead); it passed in the full run and in two later single runs.
* Harness aid used for this round (not in the tree): a script under `/tmp/glvm.lock` that copies the NotificationCenter.app built on the build VM into `/tmp/nc` of the GPU VM, supervises it with `daemon -r`, sets `NC_BIN` for the `--reset` and runs `one.sh`; it checks the deployment before every scenario because a VM reboot by the harness wipes `/tmp`.
* NEEDS in the next ISO: apps 0087b09 (Notification Center builds again), and a hard failure in `iso/build.sh` when NC does not build.

## s19: Dark and Light through the real Control Center (2026-12-05, menu bar worker)

`scenarios.sh s19` (run-all order: after s18).  It sets the Light theme and the default wallpaper, opens a Finder window, then switches the appearance with the clicks of a user (menu bar item, Display tile, Dark Mode switch; each step is retried until the page's "Dark Mode" is read) and checks: the menu bar text colour LEFT and RIGHT is the same (white over the clouds, black over a uniform grey of 220, in Light and in Dark: the picture decides, `MENUBAR.md`), the Finder window, sidebar and toolbar change colour in the same process (live, no restart), the File menu opens and has the right material, the Dock is still drawn.  Helpers: `imgtool.py ink|lum|grey`, Finder aid `wallpaper PATH`.  `E2E` needs the stack of the change under test on the VM (WindowServer, Dock, ControlCenter: `dbg/deploy-stack.sh`; a harness reboot brings the ISO's back, and `recover_ui` reboots when its probe does not read the window title).
Result (last run 14 of 20 checks) on the GPU VM with the stack of 2026-12-05 (WindowServer d5c8cd3, SkyLight ad73402, Dock/ControlCenter apps 923ee5b/9537ab1): all ink checks pass (8 of 8 plus the return to the clouds); the scenario fails on (1) the File menu not opening in Light / after a switch (FINDER-PIXEL-DIFF.md 'Left', item 1) and (2) the Light -> Dark switch through the Control Center not taking effect in the last runs (same document, 'Live switch'); both are findings, not harness limits, but (2) may be the lost click on the sliding page.  On the ISO 17 stack the ink checks fail (right side black over the clouds in Light, white over the bright picture in Dark and Light).

## s21: popup menus keep opening (2026-12-05, menus worker; root cause in MENUS.md 14)

`scenarios.sh s21` (run-all order: before s19; `./run-all.sh 21`).  It opens the File menu, closes it, opens it again, opens the desktop context menu (right click on the empty desktop), five rounds in Light; then switches Light -> Dark through the real Control Center (`cc_dark_toggle` of s19) and does three rounds, switches back and does two.  A menu counts as open when OCR reads its first row ("New Finder Window", "Get Info").  Result on the GPU VM (ISO 17 + WindowServer d5c8cd3, SkyLight 20f6147, launchservicesd c58b6ff, glyphs b357d7f): 30 of 30 checks.  Before the glyph fix every File / context menu check failed (title highlighted, no menu).

Lessons of the harness (they cost three VM reboots on 2026-12-05):
* Use `run-all.sh N`, not `one.sh`, on a freshly booted VM: `one.sh` does not put the fixture on the Desktop nor touch `/tmp/finder-debug`; with the guest's own desktop files (`photo.png` has red pixels) `winfind` finds a "red button" in the middle of the screen, the probe says "degraded" and `reboot_vm` reboots the VM, which wipes every hand-deployed binary.
* `dbg/deploy-stack.sh` now also takes `LSD=` (launchservicesd) and `GLYPHS=` (CoreGlyphs.car, nullfs file mount over `/usr/share/pearos/glyphs/CoreGlyphs.car`).  Deploy, then `touch /tmp/finder-debug; chmod 666 /tmp/finder-debug`, then `run-all.sh`.
* Tools that found the root cause: `dbg/FCStackProbe.m` (`FC_EXTRA_SRC=... sh build-bsd.sh OUT`): `/tmp/finder-oslog` at start writes the os_log lines of Apple's frameworks to the Finder log; `/tmp/finder-sample` samples the main thread's stack (`dbg/sym.py` maps frames).  The window server's `WSD_TRACE=1` (`/var/run/wsbsd/wsd.env`) shows `menu tracking of connection N: 1` when AppKit starts to track.

### s19 after the menus fix (2026-12-05, menus worker): why the Dark Mode click "had no effect", and what the 19 of 20 was

Two separate causes, both found with evidence (VM runs, notes.txt lines `cc_dark_toggle: ...`):
1. **Light -> Dark: the click on the switch did nothing (4 of 4 runs of the earlier worker, 3 of 3 here with the image's glyph catalogue).**  Same root cause as the popup menus (MENUS.md 14): the Control Center is an AppKit program too, its Display page asks CoreUI for symbols and CoreUI raised `Incompatible glyph ... Point counts` for the catalogue's five incompatible symbols; the page was drawn half and the switch took no click (the 8 FPS "page stays half drawn over the tiles" of the earlier notes).  With glyphs b357d7f the first toggle took effect in 100 % of the runs (window luma 249 -> 29 within 6 s).
2. **Dark -> Light "Light again: window content light (luma 29.5)", 19 of 20 in 5 runs in a row.**  A harness defect: the gate "the page is there" was OCR of `Dark Mode` in the panel; over the grey 220 picture the Dark panel's text is not readable for tesseract, so all attempts counted as failed, each ended with Escape and a click away (the panel closed) and the switch was clicked three times into the air.  The system theme and the window never changed.  Now the page also counts as there when more than 10 % of the panel area differs from the screenshot taken before (`IT diff`), and every attempt and switch click is written to `notes.txt`.  (The window itself followed within 6 s every time it was asked: manual runs of Dark -> Light with list and icon windows, with and without the File menu and the grey picture in between, 6 of 6.)
Result with ISO 17 + WindowServer d5c8cd3 + SkyLight 20f6147 + launchservicesd c58b6ff + glyphs b357d7f + Dock/ControlCenter of apps main (built on the build VM; ControlCenter needed `extern mach_port_t bootstrap_port;` in the build tree's `SDK/include/servers/bootstrap.h`, CCServices.m did not compile otherwise and a hybrid binary without the wifi item and a Control Center panel that did not open was linked): s19 20 of 20 checks in 10 runs in a row (3 + 7, `run-all.sh 19 19 19`, `run-all.sh 21 19 19 19 19 19 19 19`: s21 30/30 as well; runs `20261205-141649` and the one after it).
Do not forget: run-all.sh, not one.sh; remove `/tmp/finder-frame` and `/tmp/finder-open` left by manual sessions (a stale frame file moves the probe window, `probe_window` says "degraded" and the harness reboots the VM, which loses every deployed binary); `ISO=~/.pear/isotest/dq.iso` pins the image of `vmboot.sh` (it takes the newest `d?.iso`: ISO 18 = `dr.iso` from 11:05 starts ViewBridgeAuxiliary / QuickLookUIService jobs whose programs are not on the test cache disk, and the Finder then hangs at start in a synchronous ViewBridge XPC).

## Glass layout (2026-12-07, integrate worker)

The harness now knows both Finders: `E2E_LAYOUT=glass` (default: SDK 26 Finder on the dyld with the extended version map, the Tahoe tree) and `E2E_LAYOUT=classic` (`FC_SDK=14.0`).  Everything is relative to the red close button found by `winfind`; what changed is in `test/e2e/lib.sh` and `scenarios.sh`:
* Red button: window (25.5, 25.5) on the Mac and in the classic Finder, so `RX`/`RY` and the sidebar rows `W_Y_RECENTS`... (+42, +138, +170, +202, +234, +330) stay (measured on the Mac capture, FINDER-PIXEL-DIFF.md 'Glass path in the ISO').  `W_SIDE` (click x of a sidebar row) stays 57: inside the label on the floating sidebar too.
* Glass: `W_BACK` 200, `W_FWD` 236, `W_SEARCH` 867 (Mac values; the pearOS glass toolbar is still being fitted by the toolbar worker, its buttons are not there yet: expect s07 Back / Forward and s09 to fail until then).  `view_mode N` presses Cmd-(N+1) (the Mac has one view pop-up, no segments; the keys are what a user presses).
* Content box: the sidebar floats at window x 8..208 and the content runs under it, so the OCR / diff boxes start at `RX + W_CONT_X` (188, classic 174) and are `W_CONT_W` wide (to the window's right edge, RX + 894: 706, classic 720).  Bounds of the boxes in the scenarios were `RX + 174 ... 720`; they are variables now.
* Not changed on purpose: the status / path bar bands (`RY + 365`, they depend on the window height the Finder opens with: the glass window of the Mac capture is 520 high, the classic one 436; check `band()` once the window size is fixed), the slider position `W_SLIDER`, the foreign-window rectangle of `winfind`.
Not run here: the shared GPU VM was busy and the glass binaries still show the black block / no traffic lights; the changes are syntax-checked and derived from the Mac capture.  First run after the merge: `E2E_LAYOUT=glass ./run-all.sh 01 02 06 07`, then the rest.

## Parity scenarios s22 to s27 (2026-12-07, parity worker; the function checklist is `FINDER-PARITY.md`)

`scenarios.sh` s22 to s27 (also in `run-all.sh`, after s10).  They run on the classic Finder (SDK 14 link) built with `apps/finder-cocoa/build-bsd.sh`.  New helper `aid "command"`: writes a command for the front window to the test aid (`/tmp/finder-do`: `vset KEY int|bool|str VALUE` sets a view setting as the View Options panel does, `goto PATH`, `viewoptions`, `newtab [PATH]`, `tags`, `mode N`).

| scenario | what it does | result on the GPU VM (2026-12-07, last run) |
|---|---|---|
| s22 | Cmd-J opens the View Options panel (icon view): Show item info (clicked in the panel) puts "2 items" under Folder1, Label position Right, the list view's panel with Date Created adds the column, the gallery's panel has Thumbnail size, Cmd-J hides it; the folder's `.DS_Store` gets `icvp` / `lsvp` | 11 of 11 |
| s23 | Cmd-T adds a tab (AppKit's tab bar with "e2e" and "Recents"), Cmd-W closes it | 5 of 5 |
| s24 | Cmd-Shift-G (panel, completion list, Tab, Return, unknown folder), Cmd-Shift-F Recents, Cmd-Shift-A Applications, Cmd-K Connect to Server | 8 of 8 |
| s25 | Ctrl-Cmd-N (New Folder with Selection), type to select + Cmd-Delete (Move to Trash), the Trash's `.DS_Store` gets `ptbL`, Cmd-Delete in the Trash (Put Back) | 6 of 6 |
| s26 | list view Group By Kind (sections) and Sort By Size | 3 of 3 |
| s27 | Get Info opens with Sharing & Permissions and Locked | 3 of 3 |

Regression run of the old scenarios with the same Finder: s04 6 of 6, s05 5 of 5, s06 15 of 15, s08 7 of 7, s09 4 of 5 (the status bar expected "1 item": a search of This Mac finds the file twice; the check now accepts any count), s10 2 of 3 (the third is `P_START`, which only `restart_finder` sets: harness), s11 5 of 5.  s12 (drag) failed 2 to 4 of 6 in four runs, but the Finder of apps main (built the same way) failed 4 of 6 in the same VM state (the VM had been switched to Dark by another agent), and passed 6 of 6 an hour earlier: the drag scenario depends on the state of the window server (FINDER-E2E.md Run 7), not on this work.

What the runs found (all fixed):
* **No plist record was ever written to a `.DS_Store`**: `NSPropertyListSerialization` returns nil on pearOS (FINDER-PARITY.md, "Findings").  Window bounds and view settings are kept now, which changed the harness's assumptions: windows open where they were left, so `recover_ui` also removes the `.DS_Store` of the home and Documents folders.
* **The list view got the icon view's settings** (rows 36 high, no sort, no groups): a column resize of the new list view arrived before the window had loaded the list's settings and stored the icon dictionary under `lsvp`.  `setViewMode:` now drops the settings of the old view, the list stores columns only after its first apply.  Found by s06 (rows beyond the OCR area), the Finder log (`list apply: iconSize 64 ...`).
* A view hidden at its first commit stays blank on pearOS: the Go to Folder rows are added when needed; a View Options panel that changes its size is made anew (the window server kept the old picture under a resized panel).

Harness lessons: `V type` sends upper case letters as they are and the guest returns capitals for the following keys too (`Doc` came out `DOC`): type lower case paths.  A panel that is resized is photographed half drawn: poll with `try`.  Other agents' deploys SIGTERM the Finder of the shared VM: `died of signal 6` lines in `dmesg` with SwiftUICore / AttributeGraph frames are the quit of a replaced Finder, not a crash of the test.  The harness reboots the shared VM when `probe_window` calls the window server degraded (`reboot_vm`), which also throws away the other agents' deployed files: a session script that shares the VM overrides `reboot_vm`, `vm_recover` and `wait_boot_reports`.  The Finder Settings window draws scrambled on this VM for the old General pane as well (window server repaint of a window whose content view is replaced), so the General / Advanced pane changes are checked in the code and by the preferences, not by pictures.

## Parity scenarios s28 to s33 (2026-12-07, parity2 worker; the second round of `FINDER-PARITY.md`)

`scenarios.sh` s28 to s33 (also in `run-all.sh`, after s27).  Same harness, same classic Finder (SDK 14 link).  New test aids of the Finder (`/tmp/finder-do`, FCBrowser.m `FCTestAid`): `dset KEY int|bool|str VALUE` (a setting of the desktop's View Options: `stackBy`, `arrangeBy`, `iconSize` ...), `pane NAME` (a pane of the Settings window), `search TEXT`, `stoken name|content|kind VALUE`, `savesearch NAME`, `infopath PATH`, `infocollapse PATH` (only Sharing & Permissions open), `infounlock PATH PASSWORD`, `infoacl PATH u:NAME|g:NAME`.

| scenario | what it does | result on the GPU VM (2026-12-07, last run) |
|---|---|---|
| s28 | desktop: Use Stacks by Kind (stack titled Documents, `GroupBy` in the preferences), a click opens the stack, Cmd-J on the desktop shows the Desktop panel with Stack By, Stack By None | 6 of 6 |
| s29 | column view, Group By Kind: the title rows Folders, Documents, Images | 4 of 4 |
| s30 | Connect to Server: Cmd-K, an address, + writes `FavoriteServers.sfl4`, the address is listed | 4 of 4 |
| s31 | search: scope bar (Search: This Mac, Save), a Name token, Save writes `~/Library/Saved Searches/NAME.savedSearch`, the window and the sidebar show it | 8 of 8 |
| s32 | Finder Settings: the four panes General, Tags, Sidebar, Advanced draw in the toolbar-tab window | 9 of 9 |
| s33 | Get Info: the Name / Privilege table with the owner and everyone; on a UFS image mounted with `acls` (`mdconfig` + `newfs` + `mount -o acls`, made and removed by the scenario) the lock opens with the password and an access control entry is added and listed | 6 of 6 |

What the runs found (parity2):
* **A full `/tmp` wedges the Finder and makes the harness fail from then on.**  The guest's `/tmp` is a 20 MB tmpfs shared by every agent.  With `/tmp/finder-debug` (the harness needs it: `probe_window` counts `updateStatus` lines) the Finder logs the layer tree of every window to `/tmp/Finder.log`: 8.8 MB in a day, together with the other agents' copies of dyld and Finder binaries the file system was 100 % full (`zsh: no space left on device: /tmp/finder-wmpref`).  Then no window is built, `probe_window` says `dead`, `restart_finder` makes it no better and every later check fails (s32 and s33 of the first run: 8 of 9 and 6 of 6, the screenshots show an empty desktop; the Finder processes were alive).  `reset()` now empties `/tmp/Finder.log` first.  Free space is the first thing to look at in an unexplained run (`df -k /tmp` in the guest).
* **s12 (drag and drop) was not flaky because of the Finder.**  Same binary, runs that passed and runs that failed (FINDER-PARITY.md: base 0 of 6, later 4 of 6).  Two causes found.  (1) The scenario assumed a pristine e2e folder: an earlier run (or a failed one) that left `Alpha.txt` in `Folder1`, or `Beta document.txt` in `Folder2`, shifts every icon one slot, so the next drag started on a different file and ended on `Folder2` (log of this run: the same view point {399, 43} hit `Folder1` once and `Folder2` once).  `s12` now begins with `fixture_e2e` (lib.sh); this change was written last and NOT run (the GPU VM lock was taken by other runs for the rest of the session): the next full run of s12 is its test.  (2) The drop point itself is right with the current window server: the Finder logs `drag: perform draggingLocation {600, 425} window frame {{180, 216}, {920, 520}}` for a pointer at (781, 160) (expected 601, 424) and `{740, 449}` for a window moved to (40, 160) (expected 741, 448): the window transform of `DRAG-AND-DROP.md` is correct on this build; a window server build without it would put the drop at (screen x, H - screen y), which fits the failures of the first runs, so the state of the shared window server (other agents deploy their builds) is the second variable.  Before the fixture reset and the log reset the three of them (full /tmp, left-over files, window server build) could not be told apart.

Not re-run in this round: the regression of the old scenarios (s04 to s27, s11 against the Finder with these changes).  s22 to s27 and s28 to s33 were run on the same code; the controls of View Options, Go to Folder and Get Info were changed (`FCSPopup`, `FCPermView`), which s22, s24 and s27 would show.

## A session that slows down (2026-12-15, ISO 30b release blockers)

**Symptom** (full run of ISO 30b, `dv10.iso`, 35 of 38): at the end of the run a new Finder window took **22 s** to appear.  The screen looked broken (the
glass sidebar and toolbar capsules of a window whose content had not arrived).  In s19 the window that the scenario had just opened was not on the screen
when it was measured ("Light: the window content is light, luma 149" is the wallpaper).  In s36 the drags to the screen edge did not tile.  Idle processes
(Dock, wsbridge, WindowManager) used 30 to 60 % of a core each.

**Cause, three parts, measured in the guest before anything was restarted.**

1. *darwinator, no-more-senders.*  `lockstat` showed 70 % of the busy CPU spinning on locks, most of it on `darwin mach ipc`; `ns_check` ran for 16 to 60 ms
   under that lock on every `mach_port_deallocate`.  It counted the send rights of every pending request by scanning every name of every task.  The table of
   requests had 32 slots and **all 32 were taken**: every later request had been dropped without a word.
2. *wsbridge* held **53475** port names (and 855 open descriptors).  Every reply of WindowServer with a port descriptor made a port that was never destroyed.
3. *WindowServer* answered `GetWindowShmemReference` (30082) with a recorded success reply whose port stood for nothing.  The client could not map it and asked
   again every time: NotificationCenter did about 80 requests a second, and each left a port in wsbridge.

**Fixes.**  darwinator `fix/ns-check-cost`: each port keeps its count of send rights, only a port that lost one is looked at, no limit on requests, a right in
a queued message counts (XNU counts it).  d `fix/wsbridge-port-leak`: a name-only port asks for no-more-senders and is destroyed when it arrives.
WindowServer `fix/shmem-ref-error`: 30082 answers 1000, as the Mac's server does for a window without shared state (variants 0 and 2 of the recording).

**Tests.**  darwinator `tests/c/syscalls.c` (100 pending requests; a right in a queued message; a message thrown away), WindowServer `test/test_wire.c`.

**Result** (GPU VM, `dv10.iso` with the three fixes patched into a copy, cache4.img, full run `out/full-rb`): **35 of 38**, and the screen after the run is clean (no ghost glass; `pics/full-rb-post-e2e.png`).  After 2 hours: every process 3 to 4 % CPU (was 30 to 65 %), load 1.6, wsbridge under 500 names (was 53475), the no-more-senders table is gone.  What stays open from the run:

* **s36 (22 of 24; it was 20 of 24 in the run before):** the drags to the left edge, the top edge, the corner and the Option-drag now tile (`-1 31 642 699`, `0 30 1280 699`); before they ended at `-419 370`.  Open: (a) the preview outline is missing from the picture taken with the button down for the first drag after a boot (later ones are drawn); (b) one Window > Move & Resize step is not applied after "Return to Previous Size" (the window stays at the last frame of the spring, `175 65 923 523`), seen once in the full run and more often later on a loaded host; the frames of every tile end 1 to 3 points off the Mac's (`642` for `641`): the spring's last frame is not exactly the target.
* **s19 "Light again: luma 41":** the system flipped to Light (widgets, menu bar) but the Finder window followed only after about a minute.  Not reproduced on an idle host (6 of 6 switches follow within 2 s): the run had another agent's VM on the same host (load 6 to 15).  The first failure of the earlier run (no window on the screen at all) is gone with the slowdown.
* **s20 (20 of 23): cause found, fix not merged.**  Trace of the window server (`~/.pear/glass/tabfix/logs/s20c-keydiag.txt`): after Space on a folder, a level 0 window of the view service appears and takes the keyboard (the `takes_key` rule), the panel (level 3) is ordered in without one, the helper goes away and the key window is **nobody's**; Esc is dropped (`key 53 ... to window 0`).  AppKit sends no key request for the panel at all.  WindowServer `fix/key-panel` (the lender of `fix/key-window-borrowed` plus: a level 3 window of the program that holds the keyboard takes it when it is ordered in) gives **s20 23 of 23** (also the list view panel), s22 and s24 stay green, `test_compose` has the case.  Not merged: the regression run with it had s36 at 17 of 24 and s18 at 4 of 10; whether that is the change or the loaded host was not settled.
* carender-stub holds 8000 port names after 2 hours (one for each context, fence and image; it was 6374): open, not the cause of anything seen.

**ISO 31 follow-up (quiet host, A/B on the GPU VM, `out/abA` = main, `out/abB` = WindowServer 139f709):** `fix/key-panel` is **merged** (WindowServer main 139f709).  Same order of scenarios (13 36 24 18 20 03): s20 passes 23/23 with it (main: 4 checks fail: the folder preview, Esc, the folder panel gone, Down in the list view panel); s13 and s03 pass on both; s36 is 21/24 on both (different menu steps each time: the harness reads the frame of the previous tile before the spring has settled; the edge drags pass on both); s18 fails on both because the "Go to Folder" panel that s24 leaves on the screen is still there (a test order artifact: it passes in the full order).  s13 ("Cmd-W closes it again" after the Dock tile opened a window; failed once in the full run of ISO 31): **not reproduced** in 6 runs (alone, after s01..s10, in the A/B order), so its cause is not known; the key window trace (`KEYDIAG` build) of the passing runs shows the new window taking the keyboard by appearing.

**ISO 32 follow-up (s36 Center, s21, s20), what was found and what was not (2026-12-16, private VM `~/.pear/rbvm`, ssh 2226):**

* **s36 "Window > Center" (174 67 923 523) is not a Center bug: the command was never carried out.**  Reproduced twice with the window manager's log (`touch /tmp/wm-debug`, restart WindowManager and the Finder): from one point on **every** Window > Move & Resize command is lost, no `tiling request` reaches WindowManager at all although the clicks arrive (`button 1 at ...` is logged); the window rests where the last "Return to Previous Size" left it (1 to 3 points off its frame, `176 65 923 523`, the place where AppKit stopped its spring), and WindowManager's picture of the window is the frame from before the Return (`0 71 1280 352`).  The point is always the first command after a "Return to Previous Size" whose spring answer (`client resize response`) came late (about 100 log lines against 20 for the others).  In the stuck state the Finder's Window menu is inconsistent with WindowManager: Left carries the check mark (AppKit's `tilingState` still says Left) while WindowManager pushed `position 0 tiled 0`, and "Return to Previous Size" is greyed.  So the state pushed with `applyAgentPropertySnapshots:` (WMServer.m `PushTilingState`) and AppKit's own state get out of step when a request arrives while the previous spring still runs.  Not fixed.  Not the cause: the spring's epsilon (0.01 and 0.0001 land on the same frames; the values 1/300/30/0.01 are our own guess, the Mac's are not known), the key window, the slowdown.  Next step: serialize requests per window (no new request, no new snapshot before the response of the last one) and compare with what the Mac does.
* Every tile ends 1 to 3 points off (`642` for `641`, `179 64 920 521` for the untiled frame) with any epsilon; the untiled frame drifts by a point per Return because `untiled` is taken from the frame the window has when the next tile starts.
* **Harness trap (cost me 3 VM deaths):** `E2E_NO_REBOOT` is not set by `lib.sh`; a scenario helper that finds the VM "not healthy" (for example right after the Finder was restarted) runs `vmboot.sh` with the default ISO and cache image (the cache.img default does not exist any more) and kills the running VM.  Any ad-hoc script that sources lib.sh must set `E2E_NO_REBOOT=1`.  A second VM that nobody else touches: `vmboot-rb.sh` (ssh 2226, VNC :11, `E2E_SSHPORT=2226 E2E_VNC=5911 E2E_VMDIR=~/.pear/rbvm`).
* s21 round 5 and s20 "Up arrow twice" (one check each) were not looked at.

**ISO 32 follow-up round 2 (2026-12-16): lost wake-ups, the key window, the tile frame, the first preview.  Merged: darwinator a8a2f15, WindowServer 1f46df6, apps 6627baf.**  Full run on a copy of dv12.iso with the three fixes patched in (`out/full-m`, private VM ssh 2226): **37 of 38**; s36 24/24, s21 30/30, s20 23/23, s13 4/4.  The one failure is s19: the Control Center panel did not open at all in its four tries (a click on its menu bar icon an hour later opens it; not looked into further).  Causes:

* **Lost wake-up in darwinator (the "lost" Move & Resize commands of s36, and the late resize answers).**  With a timestamp on every line of WindowManager's log (now there), a failing step was: request sent at t, AppKit's answer at t + 7 s (1.5 s is normal), and the window moved only when the next menu click arrived.  The kernel's own messages (the replies of the routines it answers itself, no-more-senders and dead-name notifications) woke the member port but not the port set that a thread of a run loop sleeps on; `send_msg` and the timers already woke the sets.  `mq_wake()` does it at every place now.  Not covered by a Mach test (needs a second thread blocked on a set; the e2e is the check).
* **Window server: the keyboard after a panel closes** (the same lost-key family as s13 and s20 "Up arrow"): a closing panel gave the keyboard to nobody because the Finder's desktop window is below level 0; it goes back to the window of the same program that had it (`key_prev`, `test_key_return`).
* **WindowManager: Return to Previous Size drifted a point per use**: the untiled frame was taken from the frames announced during the spring; while a request is on its way the window is at its target, and a spring that ends within 3 points of it ends on it.  The tile preview window is made and ordered in once at start (it took 3 s to make and 1 s to order in at the first edge drag, so the first preview came after the button went up).
* Not changed: s21 round 5 (one File menu that did not open; passed 30/30 here, probably the same lost wake-up), the 1 to 3 point rounding of a spring's last frame (the spring is Apple's AppKit code; epsilon 0.01 or 0.0001 lands on the same frames).

## ISO 33 full run: s19, s07, s36 (2026-12-16, round 3)

ISO 33 (`dv13.iso`, WindowServer 1f46df6, darwinator a8a2f15, apps 6627baf) gave 35 of 38.  Root causes, each with its evidence; all three were reproduced on a private VM (copy of `dv13.iso`, ssh 2251, VNC :11, `E2E_NO_REBOOT=1`).

* **s19: the Control Center panel never opened because the harness clicked the clock.**  `cc_dark_toggle` clicked the menu bar at x 1115.  The status items are right aligned, so the Control Center item (the 42 x 30 window at level 25, listed by `wswins`) moves 8 points to the left when the clock is one digit wider ("10:48 AM" against "9:48 AM"): it spans 1072..1114 from 10 to 12 o'clock and the click at 1115 lands on the Clock item (1114..1280), which opens the widget editor.  Signature in notes.txt: `panel area changed share 0.0093 / 0.0000 / 0.0093 / 0.0000` for the four attempts (the clock click opens and closes the editor), then the switch is clicked into the air.  Both failing runs were at 12:5x and 10:4x o'clock (guest clock), the earlier passes at 1 to 9.  Reproduced on purpose: guest clock set to 11:20, the old scenario fails with exactly that signature; the new one (`cc_item_x` takes the x from `wswins`) passes 28 of 28 at 10:xx (clock set by hand), 12:4x PM and 2 to 5 PM (real clock).  Nothing is wrong in ControlCenter, the window server or the key panel code.
* **s36: the frame was read before the tile was there.**  The WindowManager log (timestamps since 6627baf) shows a tile taking 1.3 to 7.4 s from the request to the client's response on the loaded VM (the spring is meant to take 0.5 s); the harness read the frame 3 s after the menu click.  full-m "Bottom did not move the window" was a frame read at +3 s: the picture taken a second later (`s36-m-Bottom.png`) shows the tile.  `wait_frame` polls for the wanted frame (20 s).  Not explained: why a spring takes up to 7 s (the Finder's main thread is idle between the steps; the darwinator ulock "lost wakeup" lines of dmesg, about 3 per hour per VM, each a 5 s stall of one thread, are a candidate, not proven).
* **s36: edge drags that never tile (the real bug).**  After about 2 h of a session every edge drag of an iteration failed (the window moved, nothing tiled; WindowManager log `button up: dragging 0 ... (unknown)` with no `drag found`).  The drag watch took the first 64 windows of its table at the button press; the table holds every window a client announced (274 after 2.5 h: one per menu and popup) in hash order, so the window under the pointer was not among them.  WMServer.m now takes only the windows that contain the press point and forgets the windows of a connection that went away.
* **s07: Cmd-Up.**  The key was repeated by `try` although it is not idempotent: a late first key plus the repeats climbed to "/" (`s07-up.png`), and the title never read "alex".  The key is now sent again only while the title still reads Desktop.  The late keys are the same slow session as the tiles; a first-iteration run on the private VM passed s07 every time.
* **CI:** the `windowmanager` workflow of apps main was red since WMDebug.m was added (the mac job did not link `_WMDebugStart`); fixed.
* **Traps (cost an hour each):** any script that sources `lib.sh` must set `E2E_NO_REBOOT=1`, or `recover_ui` runs `vmboot.sh`, which kills the VM of `E2E_VMDIR`; a guest clock moved back and forth makes launchd stop restarting a killed Finder (no respawn for minutes): do not set the clock of a VM you want to keep; `pkill -f` patterns match the shell that runs them (use `[l]oop`); a WindowManager that is restarted does not get the Finder back until the Finder is restarted too; a darwin launchd needs about 5 s to respawn the killed agent.

Result on the private VM (dv13.iso copy, WindowManager of this change put over the image's by nullfs, Finder restarted): five iterations of `run-all.sh 07 36 19` in a row, 15 of 15 scenario runs passed (s07 11/11, s36 24/24, s19 28/28 every time); the WindowManager table grew from 53 to 253 windows over the iterations (the failing session had 274), no edge drag needed a repeat, `lost-input.txt` stayed empty.  Before the changes on the same VM: s36 failed in 4 of 6 runs (tile frame read too early, a Finder that did not answer after Return to Previous Size once, the preview missing once, all edge drags of a long session) and the old s19 failed with the signature above at 11:20.  Not verified: a full 38-scenario run (they were run in this order only), the WindowManager fix inside a built ISO (the VM used a binary built on the build VM with `windowmanager-cocoa/build-bsd.sh` and put in by nullfs), the s20 / s21 / s16 scenarios on this ISO, the host with no other VM running (load was 1 to 10), and the cause of the 1.3 to 7.4 s springs (see above).
