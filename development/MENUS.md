# Menus and pop-ups of Mach-O AppKit programs

Status 2026-12-02.  What was wrong, what was found, how it is tested.  The programs under test: the Cocoa Finder
(`apps/finder-cocoa`), and `tests/menus/MenuTest.m`, a plain AppKit program (the Mac's AppKit from the shared cache) that has
a menu bar with every modifier combination, a window that pops a context menu on a right click, an `NSPopUpButton`, and writes
every `menuWillOpen`, action and `menuDidClose` to `/tmp/menutest.log`.

## 1. Pop-up menus were never placed, raised or shown (fixed)

**Symptom.** A context menu (`+popUpContextMenu:withEvent:forView:`, `-popUpMenuPositioningItem:atLocation:inView:`, a pop-up button)
opens (`menuWillOpen:` runs, the tracking loop runs) but nothing is on the screen; Escape, Return and clicks do nothing because the
program sits in the tracking loop of a menu that is not there ("the Finder ignores Escape until it is killed", bug 4 and 2 of
`FINDER-E2E.md`, and the Notification Center widgets that had to draw their own menu, `WIDGETS.md`).

**Evidence** (WindowServer log with `WSD_WINLOG=1` and `WSD_TRACE=1`, switched on at run time through `/var/run/wsbsd/wsd.env`):

```
WindowServer: winlog window 127 frame 556,310 168x141                      <- the server centres a window it never got a place for
WindowServer: window 127 (level 0, off screen) takes the size of its root layer: 168x141, centred
WindowServer: payload of context 49 (pid 9528): transaction of 1318 bytes, connection 10
WindowServer: transaction op 0x71 ...                                       <- SetWindowTags
WindowServer: transaction op 0x41 (1294 bytes left, pid 6501)               <- operation 65
WindowServer: transaction op 0x429 not decoded: 10 85 10 8f 10 64 10 ab 00 07 10 8f ...
```

Operation 65 of the table of the SkyLight of macOS 26.7.2 (`SkyLight/docs/skylight-26.7.2-opcodes.txt`) is
`SetWindowOriginRelativeToWindow`.  AppKit places every pop-up menu window with it: the window has no position of its own on the
wire, only an offset from the window the menu belongs to (here window 133, the offset is the pointer minus the window's origin: 100, 171).
The same stream then sets the level (101) and orders the window in.  The transaction decoder (`SkyLight/server/sls_transaction.c`)
stopped at the first operation it did not know (`return 1001`), so the level, the order-in and the offset were dropped.  The window stayed
at level 0, off screen, and the server's rule "a window that has no frame takes the size of its root layer and is centred" put it in the
middle of the screen, invisible.  (The menus of the menu bar did not hit this: the Finder's menu-bar menus are placed with operations
that were decoded.)

**Decompile** (SkyLight, `PKGTransactionSetWindowOriginRelativeToWindow` -> `PKGWindowSetOriginRelativeToWindow`): arguments: the base
window id, the window to move (packed ids), dx, dy (doubles), a flag byte.  The new origin is the bounding box origin of the base
window's region plus (dx, dy), set with `WSWindowMove`; with the flag the moved window also gets the base as its movement parent
(`PKGWindowSetMovementParent`).  Operations 83 to 89 (movement and ordering groups) have the layouts read the same way.

**Fix.** `SkyLight/server/sls_transaction.c`: cases 1065 (SetWindowOriginRelativeToWindow), 1083/1084 (AddWindowTo / RemoveWindowFrom
WindowMovementGroup), 1085 (ClearWindowMovementGroup), 1087/1088/1089 (ordering groups; the numbering of macOS 26.7.2, `WSD_OPSET=26`,
the numbering the ISO runs with).  The message `SetWindowOriginRelativeToWindow` (30186) and the operation share
`sls_set_origin_relative` (`sls_window.c`), which now also sets the movement parent when the flag is set (the message handler ignored it).
Test: `WindowServer/test/test_opset26.c` (`make check`), a stream of operations 65, 6 and 1 as AppKit sends them.

## 2. Debugging aids added to the window server

* `WSD_WINLOG=1`: every move, resize, level change and order of a window is written to the log, in the order it came.
* `/var/run/wsbsd/wsd.env` (or `$WSD_ENV_FILE`): once a second the server looks at this file; lines `NAME=value` set, `NAME=` or `NAME`
  remove an environment variable of the server.  The trace switches (`WSD_TRACE`, `WSD_WINLOG`, `WSD_CA_DEBUG` ...) are read where they are
  used, so a trace is switched on and off without restarting the server (a restart of the server means a restart of the whole desktop).

## 3. Key equivalents show boxes with "?" (font missing on the cache disk)

The glyph column of a menu item (command, shift, option, control and the key) was drawn as three boxes: that is the **LastResort** font
(a box with a small picture of the Unicode block, "?" for Basic Latin).  AppKit draws the key equivalent with
`CTFontCreateUIFontForLanguage(kCTFontUIFontMenuItemCmdKey)`; the Mac's font for it is `Keyboard.ttf` (and `Apple Symbols.ttf` as the
fallback of the arrows and technical signs).  There is no font daemon on pearOS: CoreText reads `/System/Library/Fonts`, which on the ISO
is filled from the cache disk (`/System/Volumes/Fonts/*`, rc script `wsbsd_macdeps`), and the cache disk had only `SFNS`, `SFNSItalic`,
`SFNSMono`, `Helvetica` and `LastResort` (copied by hand on 2026-11-20).  `macdeps/fonts.sh` now brings `Keyboard.ttf`, `Apple Symbols.ttf`
and the other fonts that programs name, from the owner's Mac, into the cache disk.  (Apple's files stay out of the repositories.)

## 4. Tests

* `WindowServer/test/test_opset26.c`: the pop-up stream (65, 6, 1), movement parent, groups, rights, truncated streams.
* `tests/menus/MenuTest.m`, `build-bsd.sh`, `run.sh`: the program above and an end-to-end check run in the guest (`wswins`, `wsclick`, `wskey`):
  a pop-up of a program that is not the active application is at the place asked for, level 101; a click on an item runs the action and
  closes the menu; a right click opens the context menu under the pointer; Escape closes it.

## 5. State after the fixes (2026-12-02, GPU VM on the new ISO, WindowServer with op 65 decoded, `Keyboard.ttf` copied in)

Works (checked by log, `wswins` and screenshots):

* **Desktop context menu of the Cocoa Finder** (right click on the desktop): the menu is drawn at the pointer with titles, disabled
  items greyed, separators, sub-menu arrows (New Folder, Get Info, Change Desktop Background..., Use Stacks, Sort By >, Clean Up, Clean Up By >,
  Show View Options).  Before the fix the menu was never placed (level 0, centred, invisible).
* **Pop-up of a program that is not the active application** (`MT_ACCESSORY=1`, `popUpMenuPositioningItem`): the window is at the
  asked place (500,395 for a request at 500,400), level 101, and a click on an item runs its action and closes the menu
  (`menuWillOpen`, `menuDidClose`, `action: Rename`, `popUp returned 1`).  The widget workaround `NCPopup.m` is no longer needed for the placement.
* The click path: `event 2` (button down) and `event 3` (up) reach the menu window's owner as CGEvent datagrams, window 136 -> owner 8.

Test artefact found: with the program as a regular application, a click that comes with no pointer motion before it
(`wsclick` at the place the pointer already is) closes the menu with no action (`popUp returned 0`): AppKit highlights an item on a mouse
move, and the server sends a move only when the position changes, as the Mac's HID system does.  `tests/menus/run.sh` now moves the pointer
over the item first.

Still failing (not fixed):

* **Menu bar menus of the Cocoa Finder (File, probably all): the menu window is placed and ordered in, but its content is not drawn.**
  Click on "File": window 183 `frame 102,31 314x698`, `level 101`, ordered in (WSD_WINLOG), the screen shows only a faint empty frame of that size.
  The File menu has about 30 items (314x698 is its real height), so this may be the layout that AppKit uses for a tall menu
  (a scroll view inside the menu window) reaching the compositor (`ca_scene.c`: masksToBounds, hidden layers, flipped layers), not a missing
  wire call: no undecoded operation is logged for this window.  Not investigated further (`ca_scene.c` is outside this task).  Next step:
  `CA_RAW=dir` of the menu window's commits and `tools/caoffline`, and the same with a short menu (Go, Window) to see whether height matters.
* Edit/View/Go/Window/Help were not reached: the guest session was logged out (login window) by something else on the shared VM while testing, and the
  login by VNC did not succeed a second time.
* `FCFileOps` "File > New Folder crashes the Finder" was not looked at (other agent's area).

Infrastructure findings of this work (shared GPU VM): orphan Mach daemons spin in the kernel (`darwin_wq_kevent` -> `kq_for`) and cannot be
killed after the stack's launchd is replaced; the hid-stub "receive error 10004002" spam fills `/var` (512M tmpfs) through
`/var/log/launchd-stack.log`; repeated `macdesktop onestart` pile up supervisors; `/tmp` is only 20M; the login window needs a click at (640,738)
before typing.

Integration for the ISO: `macdeps/fonts.sh DEST IMAGE` must be run so the cache disk has `Keyboard.ttf`, `Apple Symbols.ttf` and the other fonts
(the cache disk had 5 fonts); the ISO build must take SkyLight (97fbb97) and WindowServer from main.

## 6. Menus of the menu bar have no content (2026-12-02)

*(The limits of 16 and 96 named here are gone: see section 9, nothing in the render scene has a fixed size and a released context is freed.)*

**Root cause: the render scene of the Finder has room for 16 contexts, and AppKit keeps one for every menu it ever opened.**

Evidence (GPU VM on `de.iso`, `WSD_WINLOG=1` and `WSD_CA_DEBUG=1` switched on through `/var/run/wsbsd/wsd.env`, no restart):

* Click on "File" of the Finder: the transaction of the Finder's context 8 holds ops 0x71, 0x71, 0x42 (move to 102,31), 0x07, 0x46-0x4c, 0x0a, 0x76,
  0x48, 0x66, 0x6a, 0x0b, 0x60 (SetMenuBars), 0x02, 0x02, 0x06 (level 101).  Every one is decoded (no "not decoded" line), window 228 is ordered in at level 101,
  `SetWindowLayerContext window 228 context 103` arrives, and the events of the bar go to the right owner (the Finder, owner 5; `window 0` events as on the Mac).
  So no wire call is missing and AppKit does create the menu window with a layer context: the bar menu goes the same way as a context menu.
* The server paints a client's contexts from the *roots* of its scene.  `scene 3 (client 3811)` listed exactly 16 roots: contexts 9..17 (the bar images and
  the desktop) and 31..41 (windows of menus opened earlier).  Context 103 was the 17th.  `ca_scene.c` (op 7, `MAXROOTS 16`) dropped it and
  `sls_carender.c` (`CA_CTXS 16`) had no render window slot for it: the window stayed an empty frame (the faint 319x698 outline).  Nothing in the log said so.
* AppKit orders a closed menu out (`order mode 0`, `menu tracking 0`) and keeps its window and context (the `level 101, alpha 0.00` windows of `wswins`
  that stay for ever), and a rebuilt menu (the Finder rebuilds File when the selection changes) takes a new one.  So the first ten menus of a Finder session work
  (desktop context menu, its sub-menus, the first bar menus) and every menu after that is empty, whichever way it is opened.  That is why a fresh process
  shows its menus and the long-running Finder does not, and why a context menu "worked" earlier on the same VM.
* Reproduced on the build VM (headless stack, Cocoa Finder, `/tmp/agent-bar/bar.sh`): with a window server whose limit is 6 roots, "File" (2nd context of the
  menu bar) draws and the next menu, "View", is the bar highlight with an empty frame (window 15, no render window); with 96 roots the same click draws the menu.

**Fix** (WindowServer 1c5fa3b + 4 after it, SkyLight 9cb3a2a):

* `ca_scene.c`: `MAXROOTS` 96, a per-root changed flag (`rootdirty`, set by the commit of that root's context, `ca_scene_root_take_dirty`, `ca_scene_dirty_all`
  for image queue frames and hosted scenes), and a log line when a context still has no room.
* `sls_carender.c`: `CA_CTXS` 96; `ca_show` repaints a bound context only when it changed, its render window is new, or its window moved or was resized.
  Without that every commit of the Finder repainted all its menus (a hundred 300x700 buffers per frame).  The order of the render window still follows
  its client window on every call.
* Test: `WindowServer/test/test_roots.c` (`make check`): 90 contexts of one client get 90 roots, the 17th is the 17th root, only the committing root is
  marked changed, the table stops at `MAXROOTS`.

**Checked on the GPU VM** (2026-12-02 18:12, `de.iso` with the new WindowServer swapped in and the desktop restarted by `service macstack/macdesktop onestop; onestart`,
login by VNC, Cocoa Finder): the bar menus draw with their content: File (30 items, tall), Edit, View, Window (screenshot montage `~/.pear/tmp/dt1.png`:
3 rounds of Finder/File/Edit/View/Go/Window/Help held clicks, 0.6 s).  The Finder's scene grew from 7 to 9 contexts during that run; the 16-root limit was *not*
reached on this fresh session (the 17th-context case itself was reproduced only on the build VM with a smaller limit, see above), so "no more empty menus after
a long session" is argued from the old log (16 roots, context 103 unrooted) and the build VM test, not yet seen on a Finder that has opened 20+ menus.
Not every held click opened a menu in that run (the Finder, Go and Help titles and the first Edit showed nothing, not even a frame): not understood yet, probably
the click that closes the previous menu (the tracking is sticky) and the 1 s wait after Escape.  A targeted run on Go and Help (log of the ops, screenshots) was queued
behind the other worker's hold of the VM lock for 40 minutes and cancelled: it is the next thing to look at (`WSD_WINLOG=1`, `WSD_CA_DEBUG=1`, one menu per run after a click on the desktop).

**What the main agent must integrate:** WindowServer (1c5fa3b and the commits after it) and SkyLight 9cb3a2a from main into the next ISO; `make check` in WindowServer
now runs `test_roots`.  Nothing in apps/finder-cocoa was touched.  To deploy a test WindowServer on the GPU VM without a reboot: copy it over
`/System/Library/PrivateFrameworks/SkyLight.framework/Versions/A/Resources/WindowServer`, `service wsbsd_macstack onestop; service macdesktop onestop`, `pkill -9` the stub daemons,
`service macdesktop onestart; service wsbsd_macstack onestart` (run it with nohup; ~1 minute, then log in by VNC).  The headless build-VM harness is `/tmp/agent-bar/bar.sh` (copy of `/root/cur/appml.sh`).

**Not done / open**

* Contexts of windows that AppKit released are not reclaimed (the server is not told: there is no release message in the streams seen).  96 is enough for
  a Finder session of the e2e tests; a client that opens more than ~90 distinct menus or windows would hit the limit again (the new log line says so).
* A click on another bar title while a menu is open switches menus on the Mac; on the build VM's headless stack `wsclick` (press + release 100 ms apart) closes
  the menu instead.  Use `vncctl.py` (hold 0.45 s) on the GPU VM.
* Something else can steal the bar: with another application's window key (`EvtTest` of a parallel worker) the clicks on the bar go to that application
  (`ws_active_owner` = owner of the key window), as designed.

## 7. The Cocoa Finder's own menus (2026-12-02, `apps/finder-cocoa/FCMenu.m`, `main.m`)

Work of the Finder side, after the empty-bar-menu cause (section 6) was found in the render side.  How the real macOS opens an app's bar menu, as far as it matters
here: the bar is the window server's (it draws the titles, `SLSSetMenuBars` gives it the images the app made); a click on it is posted to the application that owns the bar,
AppKit sets the connection property `kSLMenuBarTrackingIsActive`, creates the menu's frame window and its content window (a CA context of its own), places it with
`SetWindowOriginRelativeToWindow`, orders it in at level 101 and tracks in its own run loop.  Our stack did all of that already (sections 1 and 6); nothing
in the Finder had to change for the bar menu to open.

**Menus of the bar now are the real ones** (`~/.pear/finder-reference/real-06-menus.txt`, the accessibility dump of the real Finder on macOS 26.7.2, and the pictures
`real-03-menu-*.png`): every title, key equivalent, enabled state, separator and submenu row of Finder, File, Edit, View, Go, Window and Help.  The modifier numbers of
that dump are the accessibility API's bits (1 Shift, 2 Option, 4 Control, 8 no Command, 16 Fn), and the table in `FCMenu.m` uses them as they are.  Details found on the way:

* The dump lists the **alternate items** (shown while their modifiers are held): Empty Trash, Open in New Tab / Open and Close Window / Always Open With, Close All, Show
  Inspector, Get Summary Info, Duplicate Exactly, Slideshow, Add to Dock, Delete Immediately, the two extra Ejects, Find by Name, Copy as Pathname / Copy as Link,
  Move Item Here / Paste Exactly, Deselect All, Clean Up Selection, Minimize All, Zoom All, Arrange in Front, the Enclosing Folder variants.  AppKit hides an alternate
  only when it has the key equivalent of the item above it; "Library" of the Go menu (no key) is hidden by the Finder itself until Option is held.
* AppKit adds the AutoFill / Start Dictation / Emoji & Symbols rows of Edit and the Fill / Center / Move & Resize / Full Screen Tile / Remove Window from Set rows of
  Window itself: rows of ours with the same titles but no action showed up twice (seen on the VM), so the Finder leaves them to AppKit.
* Fn shortcuts (Start Dictation, Emoji, Enter Full Screen, Fill, Center) are `NSEventModifierFlagFunction`.
* Titles that name the selection are set in `menuNeedsUpdate:` (every menu of the bar has the controller as delegate): New Folder with "x" / N Items, Copy "x",
  Copy "folder" as Pathname, Paste / Paste Item / Paste N Items, Move Item(s) Here, Use Stacks (desktop) / Use Groups (window).  Empty Trash is disabled while the
  Trash is empty (as the dump).
* The row of tag colours of the File menu is a view item (`FCTagsRow`); a click sets or clears the colour's tag (`NSURLTagNamesKey`, Apple's own extended attribute).
  Colours and metrics from the picture, not measured.
* The glyphs of the items are SF Symbols read by `FCSymbol` (CoreGlyphs); the name-to-title table is by eye from the pictures (a name the catalog lacks gives no icon).
* The Help menu has "Mac User Guide" and "Tips for Your Mac" (they open Apple's support pages; there is no Help Viewer or Tips on pearOS).  The real menu starts with a search
  field row; AppKit does not add it (no Help Book), and a search field built by the Finder while it builds the main menu made the Finder run without ever drawing
  (see the findings below), so it is not there yet.

**Context menus** (`FCBuildContextMenu`): the desktop's is the real one (`real-04-desktop-contextmenu.png`: New Folder, Get Info, Change Wallpaper…, Edit Widgets…, Use
Stacks, Sort By, Clean Up, Clean Up By, Show View Options, with the icons).  The menus of an icon and of a window's background are what macOS 26's Finder shows as far as the
author knows them, **not captured on the real Finder** (the Mac VM was stopped): unverified.  Capture them with `test/ref/capture-mac.sh` when the Mac VM is up.

**Not done:** New Smart Folder, Print, Share…, Slideshow, Fill/Center and the rest of the rows without a command stay disabled (the real ones are enabled): the commands do
not exist in this Finder.  New Tab opens a window (no tabs).  Show View Options has no panel.  The glyphs of the key equivalents are boxes until `Keyboard.ttf` is on the
cache disk (`macdeps/fonts.sh`; the cache disk of the GPU VM has 5 fonts: it needs the Mac VM, which was not started).

**Checked on the GPU VM** (`dg.iso`, WindowServer of the ISO with 16 roots; 2026-12-02, runs at 18:48 and 21:21 (Finder of apps 1197e3a on top of the window agent's work), screenshots under
`~/.pear/tmp/me2/`, not kept):

* File, Edit, View, Go, Window and Help open with their content, the new rows, glyph icons (SF Symbols), the tag colour row, disabled items dimmed.  Library of Go is hidden.
* **Escape closes** the File menu, **a click outside closes** the Go menu (both seen in the 21:21 run; the earlier "outside click does nothing" was a session whose
  menus had run out of render contexts, section 6).  A held click on an item runs it: **File > New Folder by click creates `untitled folder` and the Finder stays up
  (pid unchanged, no `/tmp/finder-crash.txt`)**: the crash of "File > New Folder" could not be reproduced with this Finder; the earlier "crash" was most likely the
  drag crash of scenario 12 (signal 4) or the Finder restart after a menu-less session.  If it comes back, `/tmp/finder-crash.txt` has the call stack.
* The desktop context menu is drawn as the real one (picture compared by eye with `real-04-desktop-contextmenu.png`: New Folder, Get Info, Change Wallpaper…, Edit Widgets…,
  Use Stacks, Sort By >, Clean Up, Clean Up By >, Show View Options, icons, separators; the dimmed rows are the ones without a command here).
* The icon context menu (Open, Open With >, Move to Trash, Get Info, Rename, Compress "x", Duplicate, Make Alias, Quick Look "x", Copy "x", Share…, tag colours, Tags…) is drawn.
* Not verified live: the Window/Edit rows after the "let AppKit add them" change, hover highlight, the window-background menu (a right click in a Finder window's empty
  area showed no menu in one try: the click may have missed the icon view; not investigated), Cmd-key equivalents of the new masks, the glyph font.

Findings of the attempts that are not about menus (8 slots on the shared VM were lost to reboots, logouts, redeploys and `kill -9` of the Finder by other workers):

* A Finder with a text field built during `applicationDidFinishLaunching` (a Help search field) ran (pid alive, no crash file) but never drew its menu bar or desktop;
  without the field the same code drew.  Tied to the text-field hang in `EVENTS.md`.  The field is not in the Help menu for now.
* Menu text drawn light on the light blur: in one session after 17:00 UTC (the stack's day/night switch) a Finder menu showed icons and key glyph boxes but no item text,
  and the list view lost the text of most rows.  Not analysed (QuartzCore / appearance); may have been the hung Finder above.
* The login window did not take typed keys after a redeploy of the window server (`service macdesktop onestart` while a user session is up): a reboot is the only way back.
* `launchd-stack.log` (`/var`, 512 MB tmpfs) fills in seconds when orphan `hid-stub` processes of an older stack spin ("receive error 10004002"): truncate it and
  `kill -9` the orphans, else the window server cannot write its log and the VM wedges.
* Deploying a Finder with `kill -9` while the session runs often leaves the new Finder with no windows ("bug 7"); the e2e `vm_recover` then reboots the VM under the lock of
  whoever is testing, and several workers deploy their own Finder into the same VM, so a test result is only trustworthy when `ls -la` of the Finder binary is checked
  right before the run.  `flock` is only a convention: nothing keeps a worker from rebooting the VM without it.

## 8. Menus that do not open on every click (2026-12-02, work in progress)

Report of the worker that looked at "File / Edit / View / Help and the desktop context menu often show no menu at all" (e2e run `20261202-204502`, scenarios s11, s15, s16, ISO `dh`).

**Found 1 (confirmed live on the GPU VM, fixed in WindowServer 0e23cc3): a button that arrives in the same input report as a pointer move is pressed at the OLD place.**
`WindowServer/src/input.c`, `ws_input_feed`: absolute positions (ABS_X, ABS_Y of a tablet, VNC, a touch screen) are applied at `EV_SYN`, but the button
(`EV_KEY BTN_LEFT`) was handled the moment it came, with the position of the previous report.  `WSD_INPUT_LOG=1` on the GPU VM shows the order FreeBSD's tablet driver uses
inside one report: **BTN (type 1, code 272), ABS_X, ABS_Y, SYN**, button first (`~/.pear/tmp/mnu/s2.log`).  So the press went to the window under the place the pointer
had *left*.  Trace (`WSD_TRACE=1`, `vncctl.py down 126 14` after a click on the desktop, WindowServer 4412b8c-before):

```
event 2 (down) for window 154 (the Finder's desktop window)   <- the press, pointer still at 640,500 for the server
event 11 (track exit) / event 1 (move) for window 154          <- SYN applies the new position now
event 3 (up) for window 154                                    <- the grab of the press
event 1 for window 0 ...                                       <- only now the pointer is on the bar
```

So a click on "File" that comes together with the pointer's move reached the desktop (it took the key window and selected nothing) and AppKit never saw a click on the bar: no
menu, no frame.  A click that is preceded by a separate report with the move (vncctl's `click` moves, waits 0.4 s, presses) did not hit this, which is why some menus opened and others did
not; when the guest is slow the move and the press can also end up in one report.  Real tablets and touch screens hit it on every first tap.
My first fix (flush the motion when the button comes) did not help because the button is BEFORE the position in the report (a live run showed the same trace again);
the working fix collects the buttons of the report and tells the server at `EV_SYN`, after the motion (`btn_next`, `btn_dirty` in `ws_input`).
Test: `WindowServer/test/test_input.c` (button first and button after the position, press and release with a move; fails without the fix).

**Found 2 (live, GPU VM, `dh.iso` WindowServer, trace in `~/.pear/tmp/mnu/a.log`): a held click on another bar title while a menu is open ends in a closed menu.**
Sequence File, Edit, View, Go, Escape, Help with a held click (0.45 s) on each title, 1.2 s apart: File opens, Edit shows nothing, View opens, Go shows nothing, Help opens
(`~/.pear/tmp/mnu/amont.png`): open / closed alternate, which looks like "menus do not open on every click".  The wire shows why: with File open, the press on Edit (`event 2 for
window 0`) makes AppKit reuse the File window (window 118 moves to 144,31 and takes the Edit menu's size 221x283, ordered out and in), then the release (`event 3`,
`menu tracking of connection 9: 0`) ends the tracking and the window is ordered out.  AppKit gets no hover switch before the press: only one move event arrives for the jump from the File
title to the Edit title (vncctl jumps the pointer).  Whether a real Mac closes the menu too (click on the title of a menu that the press itself switched to) was not observed (Mac VM not
started); a person moving the pointer over the titles switches menus by hover on a Mac, so the test should press Escape between two menus, as s15 does.  Not a window server fault as far as the
event stream shows (the press and the release both reach AppKit, window 0, in order, 0.45 s apart).

## 9. The render contexts of released windows were never freed (2026-12-02, WindowServer 0fec8df..040dad0, SkyLight b1270f6..aa2530d, d e88b8ee)

**Problem.** Section 6 raised the tables from 16 to 96 contexts per client, which only moved the failure: nothing ever freed a context, so after about 90 distinct menus, pop-ups and panels
the next window of a long-running Finder was an empty frame again.  Root cause, by file: `WindowServer/src/ca_scene.c` (`MAXROOTS`, `MAXL` 4096 layers, `MAXSCENES` 16, `Q[32]` image queues;
nothing in it removed a root, a layer or an image of a context that was gone; a deleted layer kept its shape, gradient and glass tables), `SkyLight/server/sls_carender.c` (`CA_WINS` 16 scenes,
`CA_CTXS` 96 slots, `was_bound[256]`: render window, level and order slots that were never given back), `SkyLight/server/sls_window.c` (`layer_ctx[256]`, `shapes[256]`, `cprof[256]` ...: window state
that was freed only when the whole connection closed) and `WindowServer/src/glass_gpu.c` (`seen[64]`: no luma reports after 64 distinct backdrops).

**What ends a context on the Mac (evidence, QuartzCore of macOS 26.7.2, `~/.pear/extracted/QuartzCore`, llvm-objdump with symbols):**

* `-[CAContext invalidate]` is a jump to `CA::Context::invalidate()`: in a transaction it calls `CA::Layer::set_visible(0)` on the context's layer, releases it and sets the invalidated flag (`+0x13a |= 0x20`).  It sends nothing to the render server.
* `CA::Context::destroy()` (called by `CA::Context::unref` when the last reference goes) removes the context from `all_contexts()` and, when the context is connected (`+4 != 0`) and has its server
  port (`+0xd8`, the out parameter of `_CASRegisterClient` in `connect_remote`), calls **`_CASDeleteClient(port)`**: a one-way simple message, header only (size 0x18, bits 0x13, **id 0x9d0b = 40203**,
  the id of `CASRegisterClient` 0x9d0a plus one), to the port that `CASRegisterClient` gave this context.  Then it destroys the `ClientIPC`, deallocates the port and calls `CA::Render::Context::destroy`.
* So the render server learns about a context from message 0x9d0b on the context's own port (the stub made that port in its answer to 0x9d0a), and about a dead client from the death of its ports.
  A window that is released (`SLSReleaseWindow`) does NOT end its context: AppKit may bind the same context to another window; the Mac's WindowServer only stops showing it.

**What the window server does now (each point is the Mac's behaviour above):**

1. `carender-stub` (`d/darwin/carender-stub`) remembers the port and id of every `CASRegisterClient` and, on 0x9d0b, sends record **4** (`u32 pid of the sender, u32 context id`) to WindowServer and gives the port up.
2. `ca_scene_context_release` (`ca_scene.c`) frees the context's root, layers (with shape, gradient and glass tables), images (not an image that a layer of another context shows), image queues;
   the root slot is free for the next context; the tables shrink.  Nothing has a fixed size any more: scenes, roots, layers (chunks of 256 that never move) and images grow.
3. `ca_context_gone` (`sls_carender.c`) releases the render window of that slot; the per-scene, per-slot state (render window, bound window, size, glass slots) is in tables that grow.
4. `ws_release_window` calls `sls_render_window_released`: the render windows that show a released client window go with it (they were owned by nobody and stayed on the screen), and
   `sls_window_state_released` frees the window's properties, shape, colour profile, transform, constraints, filter and context binding at once.
5. `layer_ctx` (window to context) grows; the luma table of `glass_gpu.c` drops the backdrop seen longest ago when full.

**Killed clients (the "ghost windows" after `kill -9` in the e2e tests).**  Two things kept them: the render scene of a client was dropped only when `kill(pid, 0)` said ESRCH, and `wsbridge`
closes the client's SkyLight socket (which makes WindowServer release the client's windows) on the same test.  A process killed with SIGKILL that nobody has waited for is a **zombie** and still passes
`kill(pid, 0)`: its windows and render windows stayed for as long as its parent did not wait (the e2e shells never do).  Now `wsd_pid_gone` (`sysctl kern.proc.pid`, `ki_stat == SZOMB`) is used by
`wsd_ca_reap` (render scenes, once a second), by `reap_dead_conns` in `wsd.c` (the connections of Mach clients whose process is gone or a zombie are closed through `drop_conn`, the same path as a closed
socket: buffers, surfaces, windows, cursors, render scene) and when a connection closes (`wsd_ca_client_closed`).  wsbridge itself is unchanged (it still sees only ESRCH).

**Tests** (all in `WindowServer`, `make check`, CI runs it on FreeBSD; run on the build VM, `make check` rc 0):

* `test/test_ctxfree.c`: a context goes with its layers, shapes, images, root, and the others stay; slot reuse; an image shown by another context stays; **500 windows opened and closed one after the other
  (20 open at a time) leave the scene as small as it was** (slots, layers, images, process size do not grow); 500 open together; everything closed gives the chunks back.
* `test/test_cadelete.c` (`run_cadelete.sh`): a running `WindowServer -t` fed with carender-stub's records: a context makes a window and record 4 removes it; deletes of nothing are harmless; 500 contexts,
  20 open: 20 windows, the server's resident size does not grow; 200 open together; 30 windows of a client killed with SIGKILL **and left as a zombie** go within 4 seconds.
  The same test against the WindowServer of the ISO (before the change) fails: the windows never go.
* `test_roots`, `test_scroll`, `test_boxpx` updated for the dynamic tables.

**Not verified (no Mac VM, no GPU VM, no headless stack was started):**

* that the real Cocoa Finder sends 0x9d0b when AppKit releases a menu window (the stub prints `carender-stub: client N deleted by pid P` when it does) and how often AppKit really releases them: if it
  keeps the contexts of closed menus for ever (section 6 said so), they are live on the Mac too and only the removal of the limits helps (a context costs its layers and one render window).
* the new `carender-stub` was built (`d/darwin/carender-stub/build.sh`, llvm21, ld64.lld, on the build VM) but not run under darwinator.
* `sls_render_window_released` with a client window bound to a context (needs the SkyLight Mach path): only the code was exercised by the unit test of the unbound case.
* the stub keeps the ports of a client that was killed (no 0x9d0b comes) until its 1024-entry table recycles them; `wsbridge` still has `clients[64]` and `pmap[256]`.

**Checked on the GPU VM** (2026-12-02 22:47 laptop time, ISO `dh` rebooted by another worker, WindowServer = main at 95cc3dc/0e23cc3 swapped in with `redeploy`, `WSD_INPUT_LOG=1 WSD_TRACE=1`;
screenshots `~/.pear/tmp/mnu/s5mont.png` (montage), `s5_A_*.png`, `s5_B_hover.png`, log `s5.log`):

* A held click (`vncctl down X 14, 0.45 s, up`) on File, Edit, View and Go, each made with NO earlier move of the pointer (the case that failed in the first trace), opens the menu with its
  content every time (Escape and a click on the desktop between them).  The wire order is now: `input BTN down` -> `event 11` (track exit of the desktop) -> `event 1 for window 0` ->
  `event 2 for window 0` -> `menu tracking 1` (before: `event 2 for window 90`, the desktop).
* Hover while a menu is open: pointer moved from File to Edit with no click, 3 s later the Edit menu is shown (`s5_B_hover.png`): AppKit switches menus on hover, so a click on the
  title that hover has just opened closes it (finding 2) is what AppKit does with this stream; a test that wants a menu open presses Escape or clicks the desktop first, as s15 does.
* Not verified: the full e2e run s11/s15/s16 on the new WindowServer (not run: the lock was busy and each slot cost a login), the desktop right click (same input path, not
  repeated), a slow guest where move and press share one report (reasoned from the code and the unit test only).
* Login after a redeploy: the typed `pear` + Return worked WITHOUT a click first (variant 1 of `slot5.sh`).  Earlier slots (clicking at 640,738 first, then typing) left the login
  window with an empty password field three times in a row; with the old window server the same click had landed on a different place (this very bug), so what worked "needs a
  click at (640,738)" in older notes was relying on it.  Use type-then-Return, and a click on the field only if it has no focus.

**Not understood / open** (could not be reached): the e2e run `20261202-204502` in which *every* input of the Finder was lost (Cmd-A, double clicks, menu titles not even highlighted): the
state is gone (VM rebooted).  The input bug above explains clicks that came with a move, not a Finder that ignores all input; if it comes back, `WSD_TRACE=1` shows whether the datagrams reach
it ("pushed" lines) and `procstat -kk` of the Finder's main thread shows where it sits.  A wake-up that is not repeated is a candidate (`wsd_datagram_push` sends the wake message only while
`dg_wake` is 0 and `do_get_stream` clears it; a wake that the client never answers stops all further wakes), not seen.

**What the main agent must integrate:** WindowServer 0e23cc3 (and 4412b8c before it, superseded) into the next ISO; `make check` runs `test_input` (new cases).  Nothing in apps/finder-cocoa or test/ref was touched.
Do not redeploy the window server on the shared VM with a session up unless you can log in by typing without a click (the e2e `vmboot.sh` login uses monitor keys and is fine).

## 10. Menus after the e2e run 3 (2026-12-03, apps 2539c22 and later)

**s11 / s15 / s16 re-run alone** (`test/e2e/one.sh s11 s15`, fresh Finder, one slot each):

* **s11 passes 5/5 alone.**  Its failure in run 3 was collateral: the window of s13/s12 was still open (the click at 600,450 landed in it) and a drag session of s12 that never ends keeps the Finder in CoreDrag's
  loop (no key or click reaches a window).  Fresh `kill -TERM` of the Finder (launchd starts a new one) clears it; every probe of this section restarts the Finder first.
* **s15 failed 3 of 13 for a harness reason**: the menus open and draw (screenshots `out/mnu-025615/s15-*.png`), but the rows the test looked for ("Undo", "as Icons", "Minimize") are DISABLED with only the desktop,
  exactly as in the real Finder (`real-06-menus.txt`), and OCR does not read dimmed text on the light blur.  The test now looks for an enabled row of each menu (Select All, Sort By, Cycle Through Windows).
* **s16** looked for "New Folder with Selection" and "Open With" in the File menu: dimmed / submenu rows; it now looks for "New Finder Window" and "Get Info" (enabled in the real dump with no selection).

**Key glyphs ("?" boxes) fixed: `Keyboard.ttf` was missing from the cache disk.**  The Mac VM cannot start next to the other VMs (24 of 31 GB used), so the fonts of `macdeps/fonts.sh` were read OFFLINE from the stopped Mac VM's disk:
`sudo modprobe nbd; sudo qemu-nbd -r -c /dev/nbd3 ~/.local/share/reims-ctl/vms/mac/disk.qcow2; sudo chmod a+r /dev/nbd3p2; apfs-fuse -v 3 /dev/nbd3p2 /mnt/mac` (volume 3 is the System volume; `apfs-fuse` is in `~/.local/bin`),
files from `/mnt/mac/root/System/Library/Fonts`, kept in `~/.pear/macdeps-fonts/` (Apple's files, outside every repository).  `macdeps/fonts.sh` takes `FONTS_FROM=<that directory>` (2a8626e) and `e2e/vmboot.sh` copies
`~/.pear/macdeps-fonts/*` into `cache.img` while the VM is down (`FONTS=none` skips).  Checked live on the GPU VM (Keyboard.ttf and Apple Symbols.ttf copied into the guest's `/System/Library/Fonts`, Finder restarted):
the Edit menu draws `⌘ Z`, `⇧⌘ Z`, `⌘ X ...`, `fn D`, `fn E` and the submenu arrow of AutoFill instead of boxes with "?".  The cache disk itself was NOT written while a VM was using it: the next `vmboot.sh` does it.

**Window-background context menu (and the item menu) in the list, column and gallery views** (`FCMenu.m` `FCFillContextMenu`, the three view classes set `menu` with their delegate's `menuNeedsUpdate:`; before, only the icon view and the
desktop had one, so a right click in a list window showed nothing).  A right click on an item selects it unless it is selected, on nothing deselects and shows the background menu.  Checked live in all four views
(`~/.pear/tmp/mnu2/t2/bg-*.png`, `item-*.png`): icons, list and columns show New Folder / Paste / Get Info / Use Groups / Sort By / Clean Up / Clean Up By / Show View Options; item menus show Open (Open in New Tab / Open in New Window for
a folder), Move to Trash, Get Info, Rename, ..., the tag colours row.  Gallery: the strip's selected item always has the item menu (the preview box is not our view, a right click there shows nothing).
**The rows of the background menu are NOT from the real Finder** (the Mac VM was not available; the rows of the icon view come from what macOS shows to the author): capture `real-07-window-contextmenu` when the Mac VM runs.

**Edit / Window / View rows**: AppKit's own AutoFill, Start Dictation..., Emoji & Symbols rows (Edit) and Move & Resize, Full Screen Tile, Remove Window from Set (Window) show in the right place (`s15-Edit.png`, `s15-Window.png`);
the rows were compared one by one with `real-06-menus.txt` (titles, order, key bits, alternates): equal.  Differences that are on purpose: with no window `Hide Sidebar` / `Hide Toolbar` are shown (they read `Show Sidebar` /
`Show Toolbar` before: AppKit's `toggleToolbarShown:` validates against the desktop window, now `cmdToggleToolbar:`); Go > Recents, AirDrop, Network, iCloud Drive, Shared and Connect to Server... are disabled because the Finder has no
destination for them yet (the real ones are enabled), Help > the two guides open a web page.

**Help search field: NOT in the menu.**  Tried in `menuNeedsUpdate:` of the Help menu (a text field made at launch kept the Finder from drawing, section 7): the row draws with its magnifier and "Search" placeholder
and takes the focus ring on a click, the Finder does not hang, but typed characters do not appear in it and **Escape and a click outside no longer close the Help menu** (every later e2e step failed: the menu stayed open, the
menu bar did not answer).  Taken out again (apps 4641325).  The real row is AppKit's own `helpMenu` search item on a Mac; it needs the text-field input fix of `EVENTS.md` first.

**Hover highlight**: in the popup (context) menus the row under the pointer gets the accent-coloured pill with white text (`~/.pear/tmp/mnu2/t2/bg-0.png`, `bg-2.png`: New Folder).  In the menu bar's menus the hovered row
turns its text white but NO pill is drawn behind it (`~/.pear/tmp/mnu2/e01.png`, Edit > Select All, fresh Finder, 3 s after the pointer arrived; the pixel difference to the unhovered picture is the text only).  AppKit tracks the
state (the text colour follows it), so the missing piece is the fill that HIToolbox / CoreUI draws for a bar menu's selected row: open, not a Finder problem (layer 3: HIToolbox, CoreUI, Solarium).

**Result of the final run** (fresh boot of the GPU VM with the Finder of apps 4641325, `out/mnu-final2`): **s11 5/5, s15 13/13, s16 5/11.**  The six s16 failures are one cause: after the 24 openings of File and Go
(the loop of the scenario) the File menu draws its icons but NO text (`out/mnu-final2/s16-file-again.png`), and the Help menu, the desktop context menu and File > New Folder after it are never shown (the old File menu stays on the
screen).  This is the exhaustion of the render server's tables that section 9 fixed in the sources (WindowServer 0fec8df..040dad0, SkyLight b1270f6..aa2530d, carender-stub e88b8ee: ca_scene images/queues, 96 contexts per client, contexts never freed): **the ISO's
WindowServer of `dj.iso` has none of it**, so s16 stays red until an ISO with those commits is booted (not built here: no full ISO was allowed).  The "menu text drawn light on the light blur after 17:00 UTC" of section 7 is the
same thing (icons and key glyphs drawn, no text), not a day/night effect: it showed after many menu openings, not at a time of day.

## 11. Menu rows without text after the 4th opening (2026-12-03, WindowServer cfeb45f..HEAD, SkyLight "carender: out-of-line data")

**Symptom (e2e s16, `out/20261203-144653`, `-170829`).**  The File menu is right for the first four openings; from the fifth on the rows below "New Tab" have their icons and no text, one row shows a diagonal stripe of noise
where a label should be, the colour dots come in the wrong order and, later, the Help menu and the desktop context menu are not shown.  Stable after that (30 openings: the same picture), so it is a state that goes wrong once, not a leak that grows.
Measured with a loop that opens File and Go alternately and counts dark pixels of the menu (`loop.sh` pattern: crop 100,30 280x640 after every opening): 4 openings equal, then a step.

**What the wire log shows (`WSD_CA_DEBUG=1 CA_DEBUG=1` through `/var/run/wsbsd/wsd.env`).**  AppKit makes a NEW window and a NEW CAContext for every opening of a menu (File: contexts 30, 32, 34, 36, 38; Go: 31, 33, ...) and
releases them late or never.  The layers of the 5th File menu have the SAME ids as the layers of the 1st (the id is the address of the CALayer, the heap gives the freed addresses again: 29 of 773 layer ids appeared in two to five
contexts).  The commit streams of context 36 and 38 are identical in structure (107 images, the same sizes), so the data arrive right; the render server mangles them.  Three things in the server fitted that and were fixed, each with a
test in `WindowServer/test/test_ctxfree.c`:

1. `ca_scene.c` `get()`: a layer id that another context had was taken over with all its OLD state (images, sub-layer order, positions): a layer must start with its defaults when a different context commits it
   (the Mac's render server keeps the objects of every context apart), except a `CALayerHost` (ControlCenter's status items move a live host layer to a newer context, which only sends what changed).  A late commit of an OLDER
   context (the teardown of a closed menu: hide, unhook) must not take a layer back from a newer one; it goes to a scratch layer.  Contexts are numbered in the order the client made them.
2. `ca_scene.c`: the table of image queues (`Q[32]`, the backing stores of text and symbols) was fixed and global: it grows now (`queue_register`).
3. `SkyLight/server/sls_carender.c`: the out-of-line data of a message stayed in a 512 entry table until it was evicted; a commit takes only what it decodes, so the leftovers filled the table after about five openings and the newest
   messages' images came out of recycled slots.  The data of a message is dropped once the commit that names it is decoded (`ool_drop`) and the table has 8192 slots.

Where this stands is in the "Result" paragraph below (the last live run); the order of events in `get()` is the one thing to remember: **the same layer id in two contexts is normal for AppKit**.

**Result (live, GPU VM, 21:20 laptop time).**  The loop (File and Go alternately, a crop of the File menu after every opening) before this section's fixes: 4 good openings, then rows without text or noise.  Each fix moved the first bad
opening: layer reset / ghost + image queues + out-of-line data: 5 good, then noise; `carender-stub` giving up the memory entries' port names (d 9266b5e): 9 good (screenshot `m11-*`); `vm_deallocate` of its out-of-line memory (d, last commit): 8 good, the
colour dots in the wrong order from the 8th and a missing menu from the 9th.  The cause of the final failure is NOT found.  What the last logs show: in the bad openings the window server receives only 10 of the 59 shared-memory images a commit
names (`wscarender: out-of-line data 449/0, /2 ... /8, /40, /55` pushed, 59 asked) because `carender-stub` `map_entry` (`mach_vm_map` of the memory entry's port) fails for the others: something in the stub's (or darwinator's) Mach port / mapping
resources runs out after about 10 menu openings.  Next step: run the stub with `CARENDER_TRACE=1` (it prints `port descriptor N name .. is not a memory entry` for a failed mapping) over the 9th opening and look at `procstat -v` / the kernel's port table
of the stub (120 mappings at the end of the run).  The window server's resident size reached 900 MB after the 26 openings (contexts are never released: the Finder keeps them), worth a look too.

## 12. ROOT CAUSE of the menus without text after ~9 openings: darwinator's table of port names had 1024 entries (2026-12-03, darwinator 9ef41bf)

**Cause.**  `darwinator/src/mach_ipc.c` kept the port names of a task in a fixed table, `struct kent e[KE_N]` with `KE_N = 1024`.  When the table is full, `right_in` (the receive of a right) gets no entry
and hands the receiver `MACH_PORT_DEAD` (0xffffffff) instead of a name, and `mach_port_allocate` fails.  XNU has no such limit.  `carender-stub` (the render server stand-in) holds one name per CAContext
(its port), per fence (512 kept), per remembered client port (64) and receives one name for every shared-memory image of every commit (59 for one opening of the File menu, plus ~110 other descriptors:
colour dots, symbols).  With the contexts of the Finder, Dock, Control Center and the menu openings (AppKit makes a new window and CAContext per opening) the table was full after about nine openings:
from then on the descriptors of a commit named `MACH_PORT_DEAD`, `map_entry` failed for them (`mach_vm_map` of a dead name) and the window server got 10 of 59 images (the rows without text, the stripe of
noise where a label was never delivered, the colour dots in the wrong order from the 8th opening, a missing menu from the 9th).  Everything the earlier sections found (layer ids reused across contexts, `ool_drop`,
giving up the memory-entry names, `vm_deallocate` of the stub's out-of-line copies) was real and moved the first bad opening from the 4th to the 9th; it each time only freed a few names.  The `ca_scene`
and render-server tables of section 9 had no part in it.  Evidence: `tests/c/portnames.c` on the build VM with the old module: `allocation stopped at 1012` (1024 minus the task's own names), `mach_port_names lists 1024`.

**Fix (layer 0, darwinator 9ef41bf).**  The names of a task are in chunks of 1024 entries that are made when the names run out and never move (`ch[]`, `KENT(t, i)`, `KE_CNT(t)`; up to 256 chunks);
the chunks go back when the task dies.  `tests/c/portnames.c` (a Mach-O: 5000 receive rights, `mach_port_names` lists them, a send right for each): `ok` 4 of 4 with the new module.  Build line in the file's comment.

**Result on the GPU VM** (ISO 12, darwinator 9ef41bf loaded by hand, see below; `mloop.sh`: File and Go alternately, OCR of the File menu after every opening): **30 openings, 29 with the text** (the 29th: the
click did not open a menu at all, the screenshot shows the desktop; the 28 before and the 30th after are right), where the same loop on the ISO's module failed from the 9th.  Help menu: "Mac User Guide", "Tips for Your Mac".
Desktop context menu: New Folder, Get Info, Change Wallpaper, Edit Widgets (dimmed: `cmdEditWidgets:` has no editor yet, the OCR of the whole menu skips dimmed rows, s16 now also reads a crop of that row).

**Deploying a kernel module on the shared GPU VM without a reboot** (the ISO's root is read-only, so `cp` over `/boot/modules` and `/usr/libexec/pearos` fails): stop the session, kill every Mach process
(`service macdesktop onestop; service wsbsd_macstack onestop`, then `pkill -9 -f` the paths `/sbin/launchd`, `/usr/libexec/`, `/System/`, `/tmp/big/`, `/usr/sbin/notifyd`, WindowServer, `/tmp/wm-stub`;
`kldunload darwinator` says "Device busy" while one lives), `kldload /root/darwinator.ko.new` (built on the 2222 build VM against `/tmp/isowork/src/usr/src/sys`: `dzreload.sh` builds it), then
`mount -t nullfs /root/carender-stub.new /usr/libexec/pearos/carender-stub` for a new stub, `service macdesktop onestart; service wsbsd_macstack onestart`, and type `pear` + Return at the login window with the monitor's
`sendkey`.  A reboot (also the harness's `reboot_vm` when `probe_window` says degraded) brings the ISO's module back.

**Other notes.**  `carender-stub` logs a memory entry that fails to map for a reason other than "not a memory entry" (kr 4) or a dead name (d e36770f).  The window server's resident size after many openings (900 MB, section 11) was
not looked at.  **For the next ISO: darwinator 9ef41bf** (and d e36770f, c86aeb2 / 9266b5e for the stub's own hygiene).

**s16 on the new module (2026-12-04 01:10, GPU VM, the Finder of another worker with the wallpaper-reveal / widgets work, `wmpref 0`)**: Help menu (Mac User Guide, Tips for Your Mac), desktop context menu (Change Wallpaper, Edit Widgets row read from a crop)
and **File > New Folder by menu click now pass** (7 of 11; 5 of 11 on the ISO's module).  The 4 failures are all "the File menu does not open on the click at 126,15" in that run (Help at 373 opens): a Finder-build / widget-layout matter
(the widgets had been moved on the desktop by earlier tests), not the render path: the same click opened the File menu 29 times of 30 in the `mloop` run before (Finder of apps 4641325).  Re-run s16 with that Finder in the next ISO.
The harness reboots the VM when `probe_window` says degraded, which brings the ISO's module back: deploy the module again after such a run.

## 13. ROOT CAUSES of the degraded window server (2026-12-04, darwinator 3fb07eb, WindowServer 837da07, d cca8a58)

**Symptom** (FINDER-E2E.md Run 4, Run 7; s06 / s09 / s13 / s18 fail only in this state): after ten windows or a quarter of an hour the chrome of new Finder windows is drawn in the wrong place (the title of the window at x 180 / 0,
the status text half a width to the left: the **position of a layer is lost** and the layer is drawn with its anchor point at 0), later windows stop following (the Edit Widgets gallery stays after Done, a dragged
widget moves only in the model), the Dock shows blank tiles, in the end the Dock and the menu bar are gone.  Same family as the rows without text of section 11 / 12 (the Finder's drag that "starts and never ends" of
DRAG-AND-DROP.md, a main thread waiting in `mach_msg` inside `-[CAContext createSlot]`, is another face of it).

**Reproduction.**  A private copy of the GPU VM on the laptop (`~/.pear/wsvm2`: the ISO 13 started with `run-vm.sh`, ssh 2225, VNC :11; no lock needed, 6 GB of RAM are enough), the e2e harness with
`E2E_SSHPORT=2225 E2E_VNC=5911 E2E_VMDIR=...` and its own `reboot_vm`/`reset` (the harness' `reboot_vm` would reboot the shared VM).  A loop of "open a Finder window, open the File menu, close" (60 cycles, resource counts after
every one) stays healthy even at 250 windows; the e2e scenarios s18 (Edit Widgets) and the others after them reproduce the state within minutes (s18: `Done` diff 0, drag diff 0, 8 of 10 checks, exactly Run 7).

**Cause 1 (layer 0, `darwinator/src/mach_ipc.c`): a send to a port with a full queue dropped the message.**  The queue of a port held 64 messages and `send_msg` returned `MACH_SEND_NO_BUFFER` for the 65th, which
no caller handles (MIG stubs, CoreAnimation, SkyLight).  XNU's `ipc_mqueue_send` makes the sender wait (up to the timeout with `MACH_SEND_TIMEOUT`; `MACH_SEND_TIMED_OUT` for timeout 0), and a message whose destination
is a send-once right (a reply) always goes in.  Evidence (a kernel that prints the drops, `dmesg` of the private VM after one e2e run: **5376 messages dropped**): `Finder` and `NotificationCenter` id **0x9c42** (CoreAnimation commit)
to the port of carender-stub, `NotificationCenter` id **0x76dd** (`SLS_MSG_TransactionCommitAsync`) and 0x7767 (HMDEnabled, polled) to the port of wsbridge, `wsbridge` id 0x1 (events) to a client port.  A commit that is
dropped never arrives: the layers it created have no position, a layer's later commits carry only what changed, so the position is never repaired; an order-out or move transaction that is dropped leaves the window
where it was.  The queue is full when the receiver is slow: carender-stub is one thread that writes the images of every commit to the window server's socket (it sits in `sbwait`), wsbridge answers one request at a time,
and both wait for a window server that needs 30 to 40 ms per frame on the virgl GPU (14 FPS) and more with every window; the more windows, the more drops.  `procstat -kk` of the stub and wsbridge: `soreceive`/`sbwait`.
Fix: the send waits for room (`sx_sleep` on the port's queue, woken by the receive and by the death of the port; at most 10 s so that a daemon of ours that stopped reading cannot freeze its senders for good: XNU has no cap),
`MACH_SEND_TIMEOUT` (0x10) is honoured, the drops that still happen (timeout 0, or after the cap) and the messages the kernel cannot take (`MACH_SEND_INVALID_DATA`: more than 64 port descriptors, 32 out-of-line areas) are
logged.  `carender-stub` and `wsbridge` passed 0x80 as "MACH_SEND_TIMEOUT" (it is MACH_SEND_OVERRIDE; the timeout bit is 0x10, as `notifyd` has it): they now send with a real timeout of 0 so that a client that does not read
costs them nothing.  Test: `darwinator/tests/c/mqfull.c` (a Mach-O; build line in the file; `ok` 7 of 7 on the new module): 64 messages queue, a send with `MACH_SEND_TIMEOUT` returns `MACH_SEND_TIMED_OUT` at once and after 100 ms,
the queued messages arrive in order, a plain send blocks until the receiver takes messages (80 messages from a thread, all in order).

**Cause 2 (layer 3, `WindowServer/src/ca_scene.c`): the images of a scene were never freed.**  A layer that gets a new backing store for every update brings a new image id; the old image stayed in the table until its
context was deleted (`CASDeleteClient`, which AppKit's windows never send: 0 of 408 contexts of the private VM were ever deleted).  The window server of the GPU VM grew by **2.7 MB a second while the desktop was idle**
(`dtrace -p`: `malloc(4100096)` in `wsd_ca_read` 8 times in 12 s: a 1280 x 800 image per commit; one 435 000 page mapping growing), 1 GB after ten minutes and 2.7 GB after twelve minutes of scenarios, and `getimg` walks
the whole table for every layer that is painted, so every frame took longer: the slowdown of cause 1 grew with it.  Fix: after every commit the images that no layer of the scene shows any more are freed (a binary search over
the sorted image ids of the layers; run when 32 MB of images came since the last time or the table doubled), which is what the Mac's render server does (an image lives while an object holds it).  Test:
`test_ctxfree` ("700 updates of one layer": 700 images before, a few after; the shown one keeps its pixels).  Result on the private VM: **idle growth 28 KB in 30 s** (was 2.7 MB a second), the same three scenarios that took
the window server from 1.0 to 2.65 GB leave it at 230 to 240 MB.

**Seen and not fixed (other layers, other owners).**  (1) AppKit never sends `CASDeleteClient`: the Finder keeps the NSWindows and CAContexts of closed windows (4 windows and 2 contexts per open/close cycle, 65 kqueue
descriptors, 1 MB of window backing each); every window the server ever saw is composited again and again.  The window server cannot know; whoever owns the Finder / AppKit side should find out why `NSWindow`s are
not released (isReleasedWhenClosed, retained by the Finder's controller).  (2) `carender-stub` leaks one receive right per `gflr` (`send_gflr` allocates `fp` and never destroys it): 3 names per fence, 2600 names after 650 fences.
(3) Commands 0x21 (early in the first commits of the Dock / menu bar contexts) and 0x26 (last 10 bytes of a commit) of the commit stream are not decoded and end the commit (`unknown command` lines, 200 in ten minutes now logged);
the 1:1 effect is not known.  (4) `get()` in `ca_scene.c` decides by the *order of context numbers* whether a commit of an older context touches a layer of a newer one (ghost layer): AppKit creates a window's context
before its layers, so an older context can legitimately commit a layer whose id a newer context's freed layer had; the Mac keys objects by (context, id).  Not seen to happen (`CA_HOST_DEBUG` now logs it); if it does, key the
layer table by (context, id) instead of the heuristics.  (5) The e2e probe (`probe_window`) calls windows degraded that are drawn right when a window cascades (225,141 instead of 206,122): on the private VM `reset` left a
Finder window open in front of the desktop and s18 clicked into it.


## 8. Menus and the appearance (2026-12-04)
A menu (bar menu, popup, context menu) is drawn with the **system** appearance of the window server: `SLSSetAppearanceThemeLegacy(1)` gives the dark material with white text, 0 the light blur with black text, no matter what the application's `NSApp.appearance` / `NSMenu.appearance` say (measured with the Finder: `FCBrowser.m` test aids `dark` = application, `theme dark|light` = system).  So the "menus are drawn light in a Dark application" of the earlier notes was an application-appearance versus system-appearance mismatch of the test scene, not a missing material: the real Mac reference is Dark system-wide.  Pictures: `real-03-menu-*.png` against `pear-03-menu-*.png` with the system theme Dark: 33.6 / 20.0 / 25.1 / 23.5 % -> 10.0 / 10.8 / 11.0 / 10.5 % differing pixels (menu + the window behind it; `FINDER-PIXEL-DIFF.md`).  Glyphs of the item icons are baked images on pearOS (a template image's tint is not applied): the Finder bakes them with the ink of the system theme and refreshes them in `menuNeedsUpdate:` (`FCRefreshMenuIcons`).  Other applications' menus follow the theme by themselves (AppKit text colours); only code that bakes its own glyphs has to ask `SLSGetAppearanceThemeLegacy`.  Light was not compared with a real Mac picture (none exists); the image's WindowServer defaults to Light unless started with `WSD_APPEARANCE=dark`.

**Result and what is still open.**  60 cycles of `stress-windows.sh` (apps `test/e2e`, 33 s each) on the private VM with all four fixes: 60 screenshots identical (diff 0), 0 dropped messages (the kernel log is empty), 256 windows and 540 render contexts
at the end, window server 240 MB at cycle 1 and 570 MB at cycle 60 (7 MB a cycle: the backing of the 4 windows and 2 contexts that the Finder leaves behind, see above; it was 60 MB a cycle and 1.9 GB at cycle 48), carender-stub 29 MB.
The e2e scenarios on the same VM: s06 15/15, s02 6/7, s04 5/6; **s18 still fails 2 of 10 checks in some runs** (Done / drag: the NC windows are moved with `SetWindowTransform`, WS logs 125 of them, the render windows
do not follow; wswins keeps the old bounds) with **0 drops** and also with the window server before the image fix, other runs of the same scenario pass 10/10 or fail other checks (the gallery did not open): the private VM
shares the laptop with the GPU VM that other workers load (14 to 8 FPS, 40 ms a frame), so input and screen lag decide these runs.  Not explained; the next step is `WSD_TRACE=1` through `/var/run/wsbsd/wsd.env` on a failing run and a look
at whether the render window of the widget's context is linked to the client window that gets the transform (the `SetWindowLayerContext` lines: 5 in a run that makes 4 windows).  Deploying into a private VM: `/root/redo4.sh` pattern
(stop `macdesktop` and `wsbsd_macstack`, pkill the Mach processes, `kldunload -i <id>`, `kldload`, copy WindowServer over `/System/Library/PrivateFrameworks/SkyLight.framework/Versions/A/Resources/WindowServer`
(build with `gmake full`: the ISO's server has KMS and GL; `gmake` alone gives a server without KMS and the VM falls back to `wsd-fb`), `mount -t nullfs` for carender-stub and wsbridge, start, `pear` + Return with the monitor's `sendkey`).


## 14. ROOT CAUSE of the popup menus that did not open: an exception of CoreUI inside AppKit's menu tracking (2026-12-05)

**Symptom** (FINDER-PIXEL-DIFF.md "Left" 1): File and the desktop context menu: the title highlights (the window server draws that), no menu window is ever ordered in (a 1x1 level 0 window of the Finder is left behind per try), the Finder logs only `validate Quick Look`; Escape ends the tracking.  Not a window server, event, theme or Finder-state problem: a Finder restart did not help any more, and the first menu after a boot failed too.

**How it was found** (nothing of this is a guess; the tools are in `apps/finder-cocoa/test/e2e/dbg/FCStackProbe.m`, build with `FC_EXTRA_SRC`):
1. The window server trace (`WSD_TRACE=1` through `/var/run/wsbsd/wsd.env`) showed `menu tracking of connection N: 1` and a new window, then nothing: AppKit was in its tracking loop.
2. A stack sampler (SIGUSR2 to the main thread, frames mapped with `sym.py` and `ipsw dyld a2s`) put the main thread in `-[NSMenuBarTrackingSession _mouseDownEventHandler:]` -> `-[NSMenuTrackingSession startRunningMenuEventLoop:]` (idle in HIToolbox's event wait), and in a synchronous XPC to Launch Services from `_NXIsBackgroundOnly`.  That led to a real, separate defect (below) but not to the missing menu.
3. AppKit logs the reason with `os_log` (`NSMenu: Exception raised in menu tracking nextEvent: %{public}@`), and there is no logd on pearOS.  The probe patches `os_log_type_enabled` / `_os_log_impl` inline (an anonymous private copy of the cache page) and writes every format with its `%@` objects to the Finder log.  Result: `CoreUI: Incompatible points when attempting to interpolate: Ultralight=133, Regular=120, Black=120` / `Incompatible glyph "printer" in bundle "com.apple.CoreGlyphs"`.

**Root cause.**  The File menu has a Print item with the symbol `printer`.  AppKit asks CoreUI for it at a weight that is not one of the three masters of our `CoreGlyphs.car`, CoreUI interpolates between the masters, and raises when their point counts differ.  The generator of `pearOS-bsd/glyphs` dropped the hole of a stroked rounded rectangle or circle once the stroke of the heavier weights filled it: 5 symbols (`printer`, `network`, `doc.on.clipboard`, `menubar.dock.rectangle`, `square.grid.3x3`) had fewer points in Regular / Black.  The exception ends the menu tracking before the menu is shown.  The Control Center draws with the same catalogue (see s19 below).

**Fix** (layer: the data of the glyph repository): `glyphs` b357d7f `draw.py` always writes the hole (a speck when the stroke fills it) with rounded corners, so every symbol has the same path commands at every weight and size; `tests/test_catalog.py::test_same_points_at_every_weight` checks all 205 symbols (CI of the repository).  `iso/build.sh` generates the catalogue from the repository, so the next image has it.  Checked live on the GPU VM: File, View, Edit, Go and the desktop context menu open.

**Second defect found on the way: nobody told Launch Services which application is in front.**  `GetFrontProcess` answered procNotFound (-600) for every program, so `_NXIsActiveApp` was false.  The real window server calls launchservicesd (command 910 `_LSSetFrontApplication`, only root / `_windowserver` may) on every change of the front application.  pearOS' window server is not a Mach program: SkyLight 20f6147 `sls_session.c front_notify`, LaunchServices c58b6ff: writes the PSN of SetFrontProcess / SetFrontProcessWithInfo / the next-to-front cycle into a root datagram socket `/var/run/pearos-lsd-front.sock`, and `LaunchServices/launchservicesd` (`front_socket_start`) makes that application the front one (front seed, menu bar owner, order, the Mac's notifications).  `touch /var/run/pearos-lsd-log` logs every request and reply of the daemon to `/var/log/launchservicesd.log`.  It is not what stopped the menus (they stayed shut with it, until the glyph fix), but a missing piece that AppKit reads.

**Regression check:** scenario s21 (`test/e2e/scenarios.sh`): File, Escape, File, Escape, desktop context menu, five rounds in Light, then Light -> Dark through the Control Center, three rounds, and back, two rounds; each menu counts as open when OCR reads its first row.
