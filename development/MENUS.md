# Menus and pop-ups

How menus of Apple's AppKit work on pearOS, what they need from the lower layers, what is open and how to test.

## How a menu opens

The window server draws the bar titles from the images the application gives it (`SLSSetMenuBars`). A click is
posted to the application that owns the bar. AppKit creates a window and a new `CAContext` for the menu, places
it with `SetWindowOriginRelativeToWindow`, orders it in at level 101 and tracks in its own run loop. An item is
highlighted on a pointer move. While a menu is open, moving over another title switches menus, so a click on
that title then closes it.

## What the lower layers must do

| Requirement | Detail |
|---|---|
| `SetWindowOriginRelativeToWindow` (message 30186, transaction operation 65) | new origin = origin of the base window's region + (dx, dy); with the flag the base also becomes the movement parent. `SkyLight/server/sls_transaction.c`, `sls_window.c`. The decoder stops at an unknown operation and drops the rest |
| Movement and ordering groups | operations 83 to 89 |
| Tablet input | buttons of a report are delivered after its motion (`WindowServer/src/input.c`): FreeBSD's tablet driver puts the button before the position |
| Layer ids | the same layer id in two contexts is normal (a layer id is the CALayer's address). A new context starts with default state; only `CALayerHost` moves between contexts (`ca_scene.c`) |
| End of a context | one-way message 0x9d0b (`CASDeleteClient`) on the context's port; `carender-stub` sends it on and the server frees layers, images, queues and render windows. Releasing a window does not end its context. AppKit keeps the contexts of closed menus, so no table may have a fixed size |
| Images | an image no layer shows is freed |
| Out-of-line message data | dropped once the commit naming it is decoded |
| Mach port names | no 1024 limit per task (darwinator); the render server holds one name per context, fence and shared image |
| Full port queue | the sender waits (darwinator); a dropped CoreAnimation commit leaves layers without position |
| Dead clients | a zombie process counts as gone (`wsd_pid_gone`), so its windows are removed |
| Front application | SetFrontProcess is reported to `launchservicesd` over `/var/run/pearos-lsd-front.sock`, else `_NXIsActiveApp` is false |
| Symbol catalogue | every weight and size of a symbol needs the same path commands. CoreUI interpolates and raises on a mismatch, which ends AppKit's menu tracking before the menu shows (`glyphs/tests/test_catalog.py`) |
| Key equivalent glyphs | `Keyboard.ttf` and `Apple Symbols.ttf` in `/System/Library/Fonts`; without them they are boxes with "?" |

## Appearance

A menu takes the system appearance of the window server (`SLSSetAppearanceThemeLegacy`: 1 dark material with
white text, 0 light blur with black text), not the application's `NSApp.appearance`. The server defaults to
light; `WSD_APPEARANCE=dark` changes it. Item icons are baked images on pearOS (template tint is not applied),
so a program that bakes glyphs must ask `SLSGetAppearanceThemeLegacy`, as the Finder does in
`menuNeedsUpdate:`.

## The Finder's menus

`apps/finder-cocoa/FCMenu.m` follows the accessibility dump of the macOS 26.7.2 Finder: titles, key
equivalents (the dump's bits are 1 Shift, 2 Option, 4 Control, 8 no Command, 16 Fn), alternate items,
enabled state and the tag color row. AppKit adds the AutoFill, Start Dictation and Emoji & Symbols rows of
Edit and the Move & Resize rows of Window itself. The desktop context menu matches the real one. The item and
window background menus work in all four views; their rows were not captured from a real Finder.

The Help menu has no search field row. A text field built during `applicationDidFinishLaunching` kept the
Finder from drawing, and one added later took no typing and stopped Escape from closing the menu. Not tried
again since the event fixes in [EVENTS.md](EVENTS.md). Feature status is in
[FINDER-PARITY.md](FINDER-PARITY.md).

## Open

* In bar menus the hovered row turns its text white but has no highlight pill (context menus have it). Last
  seen 2026-12-03.
* AppKit does not release the windows and contexts of closed Finder windows (about 4 windows and 2 contexts per
  open and close), so the window server grows by about 7 MB per cycle.
* `carender-stub` `send_gflr` allocates a receive right per fence reply and does not destroy it.
* Moving Notification Center widgets with `SetWindowTransform` sometimes leaves the render window behind.
* `ca_scene.c` uses context numbers to reject late commits of older contexts; keying layers by context and id
  would be exact.

## Test and debug

| Tool | What |
|---|---|
| `tests/menus/MenuTest.m`, `build-bsd.sh`, `run.sh` | pop-up placement, item click, context menu, Escape. Move the pointer over an item before clicking it |
| `WindowServer/test/test_opset26.c`, `test_input.c`, `test_roots.c`, `test_ctxfree.c`, `test_cadelete.c` | `make check` |
| `darwinator/tests/c/portnames.c`, `mqfull.c` | port name table, full queue |
| e2e s15, s16, s21 (`apps/finder-cocoa/test/e2e`) | bar menus, repeated openings, Light and Dark. Dimmed rows are not readable by OCR |
| `apps/finder-cocoa/test/e2e/dbg/FCStackProbe.m` | main thread stacks and the program's `os_log` lines; AppKit reports `Exception raised in menu tracking` only there (build with `FC_EXTRA_SRC`) |

Window server switches can be set at run time in `/var/run/wsbsd/wsd.env` (`NAME=value`, `NAME=` removes):
`WSD_WINLOG=1` (window moves, levels, ordering), `WSD_TRACE=1`, `WSD_CA_DEBUG=1`, `WSD_INPUT_LOG=1`,
`CA_HOST_DEBUG`. `CARENDER_TRACE=1` traces the stub. `touch /var/run/pearos-lsd-log` logs
`launchservicesd` requests to `/var/log/launchservicesd.log`.
