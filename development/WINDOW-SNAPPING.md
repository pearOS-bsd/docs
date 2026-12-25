# Window tiling, minimize and full screen

How macOS 26.7.2 does it and what pearOS does. Owner of the code: `apps/windowmanager-cocoa`; the geometry is in
`WMTiling.c` (test `test/tiling_test.c`, CI `windowmanager.yml`). End to end: s36 of
`apps/finder-cocoa/test/e2e/scenarios.sh`.

## How Apple does it

* Tiling is done by **WindowManager.app**, not by AppKit. `-[NSWindow _zoomLeft:]` and the other `_zoom*:`
  methods end in `-[NSWMWindowCoordinator requestTilingForWindow:tilingPosition:]`, which sends a
  `_WMRequestTilingPositionActionInfo (windowID, tilingPosition)` in a `WMXPCWindowTransaction` to the BSXPC
  service `com.apple.windowmanager.server`.
* Positions: Top 1, Left 2, Bottom 3, Right 4, Center 5, Fill 6, Untile 7, TopLeft 8, TopRight 9, BottomLeft 10,
  BottomRight 11, LeftAndRight 12, RightAndLeft 13, TopAndBottom 14, BottomAndTop 15, Quarters 16, LeftThreeUp
  18, RightThreeUp 19, TopThreeUp 20, BottomThreeUp 21.
* The server calls back `performResizeWindowRequest:` with a `_WMClientResizeWindowRequest` (request id, window,
  target geometry, spring settings); AppKit resizes and answers `_WMClientResizeWindowResponseActionInfo`. The
  frame of a request is in CG coordinates (top left origin); frames that clients announce are AppKit's.
* A tiled window keeps a `_WMWindowTilingState (tilingPosition, untiledFrame, normalizedSize)`.
* The drag to the edge is WindowManager.app watching the drag (CoreDrag listener).
* Preferences, domain `com.apple.WindowManager`: `EnableTilingByEdgeDrag`, `EnableTopTilingByEdgeDrag`,
  `EnableTiledWindowMargins`, `EnableTilingOptionAccelerator`, `tilingHotzoneDelay`, `tilingSoftHotzoneDelay`,
  `tilingSoftHotzoneSize`, `adjustTilingHotzonesToAvoidDock`, `disableTilingAnimations`, `showTiledBorder`,
  `orderTilingUIAboveTarget`.
* Its agent serves `com.apple.windowmanager.external` (Dock), `.server` (AppKit) and `.dragserver`.

## Measured frames

Screen 1280 x 800, menu bar 30, visible frame (0, 30, 1280, 699), top left coordinates.

| Window > Move & Resize (and the green button popover) | Frame |
|---|---|
| Left / Right | 0, 30, 641, 699 / 639, 30, 641, 699 |
| Top / Bottom | 0, 30, 1280, 350 / 0, 378, 1280, 351 |
| Top quarters | 0, 30, 641, 350 / 639, 30, 641, 350 |
| Bottom quarters | 0, 378, 641, 351 / 639, 378, 641, 351 |
| Fill | 0, 30, 1280, 699 |
| Center | same size, centred |

| Drag, pointer at the edge pixel | Result and frame |
|---|---|
| x = 0 | left half -1, 30, 641, 699 |
| x = 1279 | right half 640, 30, 641, 699 |
| x = 0, y <= 45 or y >= 780 | top left -1, 30, 641, 350 or bottom left -1, 379, 641, 351 |
| y = 0 | Fill |
| any other pixel, bottom edge | nothing |

Only the edge pixel counts, 0.1 s is enough, and Option changes nothing in the default settings. The preview is a
rounded rectangle (radius about 26) with a 3 pt white outline and a light frosted fill, in the target frame,
under the dragged window.

Zoom, a double click on the toolbar and Option-click on the green button are the same AppKit action
(`-[NSWindow zoom:]`), without WindowManager. Full screen makes the window 1280 x 800 in its own Space, with the
toolbar in a separate window that slides down with the menu bar. A 1.5 s hover on the green button shows the
Move & Resize panel.

## The agent

`apps/windowmanager-cocoa` is a Cocoa program named `WindowManager` (the window server lets a program of that
name order and watch any window), job `com.apple.WindowManager.tiling`, server of
`com.apple.windowmanager.server` with Apple's classes and selectors.

* Tiling requests, Fill, Center, Return to Previous Size.
* Sets window tag bit 57 on resizable windows; `-[NSWindow _cgsWindowSaysSupportsTiling]` reads it.
* Edge drag (`WMEdgeDrag.m`): polls button, pointer and windows every 30 ms; the dragged window is the one whose
  announced frame moves while its size stays.
* Tiled windows that touch resize together.
* Answers a minimize request with NO, so AppKit minimizes through the Dock. (YES means WindowManager did it.)
* Posts `+[WMXPCInterface machServiceLaunchNotificationName]` so running clients reconnect.

Start order matters: Dock, agent, then applications. `WM_LOG=1` logs, `/tmp/wm-debug` logs the drag.
`apps/windowmanager-cocoa/inproc` is an in-process fallback linked into the Finder when the agent does not build.

### Reply blocks

The reply blocks of the service must be called with the arguments of their declared type. BoardServices encodes
them into the reply; a missing argument is read from a register as an object and the process traps.
`handleXPCWindowTransaction:completionHandler:` takes one `NSError *` (call `h(nil)`).

## Spaces mode, needed for the menu items

`-[NSWindow validateUserInterfaceItem:]` enables Fill, Center, Top, Bottom and the quarters only when
`SLSGetSpaceManagementMode` is 1 (displays have separate Spaces). The client reads it from the 64 byte page the
window server gives each connection (made by `d/darwin/wsbridge`): +0 mode, +8 Spaces seed, +0x10 active Space,
+0x18 display of the active menu bar. +0x18 must name the main display, or no menu opens.

## The window drag

AppKit does not move a window itself: it sends `SLSPackagesDragWindowRelativeToMouse` (30183: window, point in
the window from the top left, options; no reply port) and the window server moves the window until the button is
up, sending "window moved" events. Every message without a reply port must still be answered by the server:
`wsbridge` waits for the answer and stops forwarding otherwise.

## Minimize

`-[NSWindow miniaturize:]` calls `CoreDockMinimizeItemsWithTitle`: message 96508 to `com.apple.dock.server`,
then it runs the loop in mode `dockmsg-mode` (8 s) until one TransactionComplete (97003) per item arrives on the
port registered with 96519. See `DOCK-SERVER.md`.

* A minimize is answered with result 1. Result 0 makes HIServices report "back from the Dock" and the window
  returns.
* A click on the tile sends 97000 (SelectWindow); the restore request 96509 is answered with result 0 and removes
  the tile.
* The SDK's `<servers/bootstrap.h>` must declare the real `bootstrap_check_in`; the Dock build fails without it.

Works on pearOS: the window leaves the screen, the tile appears, a click brings it back. No genie and no window
thumbnail.

## Full screen

`-[NSWindow toggleFullScreen:]` talks XPC to `com.apple.dock.fullscreen` (dictionary, `message` and all numbers
XPC uint64). `DockFullScreen.m` serves it: create makes a space (`SLSSpaceCreate` type 4), enter moves the
windows there and makes it current, exit moves them back. The reply must give the full screen space as
`subspid` too, or `+[NSCGSSpace spaceWithSpaceID:]` asserts. The window server shows only that space's windows,
keeps an empty new space for 8 s and sends notification 1401 (space changed), which AppKit's transition waits
for. The render window of a client window follows its space.

The real Dock's handlers are read (1 enter, 2 exit, 5 create, 7 remove) but not the SkyLight calls behind create.

State on pearOS: entering shows the Finder window full screen on a dark background. Open: the window's layers are
drawn in wrong places, the menu bar does not appear at the top edge, so leaving through the menu was not tried.

## Zoom

Works (AppKit's code). The Finder has no `windowWillUseStandardFrame:`, so it fills the screen instead of fitting
its content.

## Missing

The Arrange items (they need `bestUserSpaceContainingWindow` from the WindowManager space model), full screen as
above, the genie. The GNUstep AppKit has its own tiling and popover (`AppKit/back-wsd/WsdResize.m`).
