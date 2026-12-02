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

## 6. Menus of the menu bar have no content (2026-12-02, work in progress)

**Finding 1 (checked live, GPU VM, `WSD_WINLOG=1`, `WSD_CA_DEBUG=1` through `/var/run/wsbsd/wsd.env`).** The menu window of the bar menu is not
missing a wire call.  Click on "File" of the Finder: transaction of context 8 (Finder's own context): ops 0x71, 0x42 (move to 102,31), 7, 0x46-0x4c,
0xa, 0x76, 0x48, 0x66, 0x6a, 0xb, 0x60 (SetMenuBars), 0x2 (order in), 0x6 (level 101): everything is decoded, window 228 is on screen at level 101, and
`SetWindowLayerContext window 228 context 103` arrives.  What fails is the render side: the scene of the Finder (`scene 3`, one scene per client) lists
16 roots, `context 9..17` (the five bar images) and `context 31..41` (menu windows opened earlier), and context 103 is the 17th.  `ca_scene.c` op 7
(`MAXROOTS 16`) and `sls_carender.c` (`CA_CTXS 16`) have no room for it: the context never becomes a root, nothing paints it, the window stays an empty
frame (the faint 319x698 outline).  Every menu opened by AppKit (bar menus, sub-menus, context menus) takes one more context, and the server never
frees one: AppKit orders the menu window out (`order mode 0`, `menu tracking 0`) and keeps it (the stale `level 101, alpha 0.00` windows 116-128 of
`wswins` are the frames of earlier menus; the pairs with an owner-0 partner are the render windows).  So the first ~10 menus of a Finder session work
(desktop context menu, sub-menus) and every menu after that is empty, whichever way it is opened: this is why a fresh process shows menus and the
long-running Finder does not, and why the previous run saw "frame but no content window".
