# Window snapping and tiling (macOS 15 / 26)

What the Mac does when a window is dragged to the edge of the screen, tiled from the green button, or tiled from the Window menu, what we measured on the Mac VM (macOS 26.7.2, 1280 x 800, one display), and what pearOS does.  Owner of the code: `apps/windowmanager-cocoa` (the tiling agent), the numbers live in its `WMTiling.c` (host test `test/tiling_test.c`).

## How Apple does it (evidence)

| fact | source |
|---|---|
| Tiling is done by **WindowManager.app** (`/System/Library/CoreServices/WindowManager.app`), not by AppKit. AppKit only asks. | `-[NSWindow _zoomLeft:]` ... `_zoomBottomThreeUp:` (AppKit 26) all end in `-[NSWMWindowCoordinator requestTilingForWindow:tilingPosition:]`, which builds a `_WMRequestTilingPositionActionInfo (windowID, tilingPosition)` and sends it in a `WMXPCWindowTransaction` to the BSXPC service `com.apple.windowmanager.server` (disassembly of the AppKit of the shared cache, `~/.pear/glass/AppKit.dis`). |
| Tiling positions (the number AppKit sends) | Top 1, Left 2, Bottom 3, Right 4, Center 5, Fill 6, Untile 7, TopLeft 8, TopRight 9, BottomLeft 10, BottomRight 11, LeftAndRight 12, RightAndLeft 13, TopAndBottom 14, BottomAndTop 15, Quarters 16, LeftThreeUp 18, RightThreeUp 19, TopThreeUp 20, BottomThreeUp 21 (immediates of the `_zoom*:` methods). |
| The server answers by calling the client back: `WMXPCClientInterface performResizeWindowRequest:` with a `_WMClientResizeWindowRequest (requestID, windowID, targetGeometry _WMResizeTargetGeometry (frame + contentsGravity, or only a size), springSettings, requiresResponse)`; AppKit carries it out with the spring and answers with a `_WMClientResizeWindowResponseActionInfo(requestID)` action in a later transaction. A tiled window keeps a `_WMWindowTilingState (tilingPosition, untiledFrame, normalizedSize)`; `_WMRestoreTilingStateActionInfo` puts it back when the app starts. | `WindowManagement.framework` (class dump `~/.pear/tmp/wmwp/WindowManagement.cd.h`), AppKit `-[NSWMWindowCoordinator clientWindowManager:performResizeWindowRequest:]`. |
| The drag to the edge is **WindowManager.app watching the drag**: it listens to CoreDrag (`CoreDragListener`, `coreDragIsDraggingWindow`, `GlobalDragEventMonitor`, `hotzones`, `TilingHotzoneDrag`, `TilingOverlayLayer`, `TilingHandleWindow`). | strings and symbols of `WindowManager.app/Contents/MacOS/WindowManager` (read from the Mac VM; the binary is not kept in a repository). |
| Preferences, domain `com.apple.WindowManager`: `EnableTilingByEdgeDrag`, `EnableTopTilingByEdgeDrag`, `EnableTiledWindowMargins`, `EnableTilingOptionAccelerator`, plus the fine print `tilingHotzoneDelay`, `tilingSoftHotzoneDelay`, `tilingSoftHotzoneSize`, `adjustTilingHotzonesToAvoidDock`, `disableTilingAnimations`, `showTiledBorder`, `orderTilingUIAboveTarget` | getters `WindowManager.Preferences.*` of `WindowManager.framework` (Swift); on the Mac VM none is set, so these are the defaults. |
| The WindowManager agent serves three Mach services: `com.apple.windowmanager.external` (the Dock), `.server` (AppKit: transactions, tiling), `.dragserver`. | `/System/Library/LaunchAgents/com.apple.WindowManager.plist`. |

## What the Mac does (measured)

Mac VM 26.7.2, screen 1280 x 800 (points), menu bar 30, Dock 71: `NSScreen.visibleFrame` = (0, 30, 1280, 699) in top-left coordinates.  Window frames are the `kCGWindowBounds` of the Finder window after the animation ended.

**Window > Move & Resize** (the same numbers for the popover of the green button):

| item | frame (x, y, w, h) |
|---|---|
| Left | 0, 30, 641, 699 |
| Right | 639, 30, 641, 699 |
| Top | 0, 30, 1280, 350 |
| Bottom | 0, 378, 1280, 351 |
| Top Left / Top Right | 0, 30, 641, 350 / 639, 30, 641, 350 |
| Bottom Left / Bottom Right | 0, 378, 641, 351 / 639, 378, 641, 351 |
| Fill | 0, 30, 1280, 699 |
| Center | keeps its size (923 x 524 stayed), centred in the visible frame |

So the halves overlap by 2 points and stay inside the screen.  The submenu of Move & Resize has the sections Halves (Left, Right, Top, Bottom), Quarters (Top Left ... Bottom Right), Arrange (Left & Right, Left & Quarters, Right & Left, Right & Quarters, Top & Bottom, Top & Quarters, Bottom & Top, Bottom & Quarters, Quarters) and Return to Previous Size; the Window menu itself has Minimize, Zoom, Fill, Center, Move & Resize, Full Screen Tile, Remove Window from Set.

**Drag to the edge** (button held, pointer at the edge pixel; the frames differ by one point from the menu's: the halves touch and reach 1 point past the screen edge):

| pointer | result | frame |
|---|---|---|
| x = 0, y 50 ... 775 | Left half | -1, 30, 641, 699 |
| x = 1279 | Right half (in one of three runs the tile did not come: the injected drag may have missed the last pixel) | 640, 30, 641, 699 |
| x = 0 and y <= 45 | Top Left quarter | -1, 30, 641, 350 |
| x = 0 and y >= 780 | Bottom Left quarter | -1, 379, 641, 351 |
| y = 0, x 20 ... 640 | Fill | 0, 30, 1280, 699 |
| x = 1, 3, 6, 12, 30 (not the edge pixel) | nothing; the window just moves | - |
| y = 799 (bottom edge, x 640) | nothing (the Dock is there) | - |

Only the very edge pixel counts, there is no soft zone in the default configuration, and a hold of 0.1 s is already enough (no measurable delay).  Holding Option during the drag gave the same result as without (`EnableTilingOptionAccelerator` shortens a delay that the default configuration does not show).

**The preview** while the pointer is in a hot zone (screenshot with the button down, `~/.pear/glass/snap/mac/`): a rounded rectangle with the corner radius of a window (about 26 points), a 3 point white outline (about 90 % white) and a frosted, very light fill that lets the wallpaper and the other windows show blurred; its frame is the frame the window gets (drag frames above).  The dragged window stays on top of it, sharp.  The preview fades in and out and its frame glides from one zone to the next.

**Green button** hover (1.5 s on the green button): the panel "Move & Resize" (Left, Right, Top, Bottom glyphs) / "Fill & Arrange" (Fill, Left & Right, Left & Quarters, Quarters) / "Full Screen >" (a 270 x 190 panel, `AppKit`'s own; the layout is in `AppKit/back-wsd/WsdResize.m` for the GNUstep AppKit).

**Zoom, double-click, Option-click** (Finder window 920 x 520 at 180,64): a double click on an empty part of the toolbar (the title bar), Window > Zoom and an Option-click on the green button all do the same: zoom to the size of the content (678 x 313 for the 7 items of ftest) and back at the second one.  `AppleActionOnDoubleClick` is not set on the VM (the default is Zoom; Minimize is the other value).  All of it is AppKit (`-[NSWindow zoom:]`, `performZoom:`), no WindowManager.

**Full screen** (plain click on the green button, Control-Command-F): the window becomes 0, 0, 1280 x 800 (a Space of its own, no menu bar, no Dock); its toolbar lives in a separate 1280 x 52 window of the Finder that slides down with the menu bar when the pointer touches the top edge (screenshots `~/.pear/glass/snap/mac/fs1.png`, `fs2.png`).

## What pearOS does

### What was there before (GPU VM, ISO 22, 2026-12-07)

* AppKit looks up `com.apple.windowmanager.server` and finds nothing (launchd log "NOT FOUND"): no window of any application is known to a WindowManager, nothing tiles by dragging, and the menu items **Fill, Center, Top, Bottom, the quarters and the arrangements are disabled** in Window > Move & Resize.  Only **Left** and **Right** work (AppKit has its own fallback `-[NSWindow _zoomToScreenEdge:]` for them): the window goes to the left or right half of the area under the menu bar.
* Why the rest is disabled: `-[NSWindow _cgsWindowSaysSupportsTiling]` reads **bit 57 of the window's tags** (`SLSGetWindowTags`); on the Mac WindowManager sets it for the windows that can be tiled.  Nothing sets it on pearOS.
* A drag of a Finder window by the toolbar works (AppKit moves the window with SkyLight calls from its own tracking loop); the window server does not do the drag (`SLSPackagesDragWindowRelativeToMouse`, message 30183, is a stub that answers an error).  Nobody sees the drag but the application.
* The GNUstep AppKit of the old applications (`AppKit/back-wsd/WsdResize.m`) has its own copy of the edge tiling (halves, quarters, top = fill, a preview, "a tiled window dragged away gets its size back") and the popover of the green button; it is not touched here.

## The tiling agent (apps/windowmanager-cocoa)

A Cocoa program called `WindowManager` (the window server treats that executable name like Apple's: it may order and watch the windows of every connection), one launchd job `com.apple.WindowManager.tiling` (the console user, `MachServices com.apple.windowmanager.server`).  It is the server of the same BSXPC service as the Mac's WindowManager, with the same classes and selectors (`WMXPCInterface serviceInterface`, `WMXPCWindowTransaction`, `_WMRequestTilingPositionActionInfo`, `_WMClientResizeWindowRequest`; no protocol of our own):

1. **Tiling requests** (Window > Move & Resize, Fill, Center, the green button's popover, Return to Previous Size): `handleXPCWindowTransaction:` carries a `WMXPCWindowTransactionAction` whose `requestingTilingPositionActionInfo` is (window identifier, position); the agent computes the frame (`WMTiling.c`, the Mac's numbers) and calls the client back with `performResizeWindowRequest:`; AppKit resizes the window with the spring and answers with a `clientResizeWindowResponseActionInfo`.
2. **Tags**: a window whose style mask has the resizable bit gets tag bit 57 (`SLSSetWindowTags`), which enables the menu items.
3. **The drag to the edge**: every 30 ms the left button (`CGEventSourceButtonState`), the pointer and the windows of the window server are looked at; the window whose origin follows the pointer after a press in its top 60 points is the dragged one; in a hot zone (`wm_hotzone`) the translucent preview is shown (an `NSWindow` with a 3 point outline, a frosted fill, 26 point corners, ordered under the dragged window) and the button going up asks the window's client for the tile (the "drag" frames above).  A tiled window dragged away is asked for its old size (`_WMResizeTargetGeometry targetGeometryWithSize:`).
4. **Tiled windows that touch resize together**: when a tiled window announces a frame whose inner edge moved, the windows of the same column or row follow (`wm_divider_change`, `wm_follow_frame`).
5. Clients that started before the agent connect again when the agent posts the launch notification of the service (`+[WMXPCInterface machServiceLaunchNotificationName]`).

Things found on the GPU VM while doing it:

* **The completion handler of `handleXPCWindowTransaction:completionHandler:` must not be called.**  BoardServices encodes a block argument through the NSXPC listener `ClientCallsAuxiliary` ("an error occurred while attempting to obtain endpoint for listener 'ClientCallsAuxiliary': Connection invalid") and invoking it traps (signal 5 in BSXPC, same with `dispatch_async`: signal 11).  AppKit does not wait for it.  `retrieveStagesWithReply:` has the same problem (the first wm-stub already noted it).
* The agent's own AppKit is a client of the agent (its preview window): the first connection the agent sees is its own.

## Minimize, zoom, full screen (how AppKit does them, what pearOS has)

| | Apple | pearOS 2026-12-07 |
|---|---|---|
| **Zoom** (Window > Zoom, double click on the toolbar, Option-click on the green button) | AppKit only (`-[NSWindow zoom:]`, `windowWillUseStandardFrame:`).  The Mac's Finder zooms to the size of its content (920 x 520 -> 678 x 313 and back). | Works: the window takes the standard frame (the Finder has no `windowWillUseStandardFrame:` yet, so it fills the whole area under the menu bar instead of fitting its content). |
| **Minimize** (yellow button, Command-M) | `-[NSWindow miniaturize:]` sends `WMWindowTransactionAction actionForMiniaturizingWindows:` to WindowManager (`com.apple.windowmanager.server`); WindowManager does the genie transition with the Dock and answers the client with `windowMiniaturizationResponse:` (`windowDeminiaturizationResponse:` for the way back); the window becomes a tile in the Dock. | **Not done.**  No WindowManager answers (the service does not exist), so AppKit waits for a response that never comes.  Needs the server (WMServer.m, blocked by the BoardServices reply traps below), the genie transition in the window server and a minimized-window tile in the Dock. |
| **Full screen** (plain click on the green button, Control-Command-F) | `_NSFullScreenSpace`: a Space of its own (`SLSSpaceCreate`, `SLSShowSpaces`, `SLSManagedDisplaySetCurrentSpace`, the window assigned to it by WindowManager `assignWindow:toSpaces:`), the menu bar and the Dock hidden, the toolbar in a separate window that slides in with the menu bar. | **Not done.**  The spaces calls exist in `SkyLight/server/sls_space.c`, the transitions and the assignment need WindowManager. |

Why nothing that goes through WindowManager works yet: every message of `com.apple.windowmanager.server` that has a block argument (`handleXPCWindowTransaction:completionHandler:`, `retrieveStagesWithReply:`, `proposeKeyWindowWithInfo:reply:` ...) is encoded by BoardServices with a reply block; calling that block on pearOS makes BSXPC trap (signal 5 at the same address, found with the agent on the GPU VM), and not calling it leaves the sender waiting.  Until that is fixed (libxpc / the BoardServices path), the agent of `apps/windowmanager-cocoa` (WMServer.m) cannot be the server, and the in-process version does what it can inside the application.

## The window drag (found on the way): WindowServer

AppKit 26 does not move a window itself while the user drags it: `-[NSWindow _dragWindowRelativeToMouseDown:options:]` (title bar, toolbar) sends `SLSPackagesDragWindowRelativeToMouse` (message 30183: the window id, the pointer's point, options; no reply) and the window server moves the window with the pointer until the left button goes up (decompiled `__CGXPackagesDragWindowRelativeToMouse`: `_windowToDrag`, `_prepareToDragWindow`, `dragWindowMoveToProposedOrigin`, synthesized left-mouse-dragged events).  The window server of pearOS refused the message, **so no AppKit window could be dragged** (the Finder's toolbar drag did nothing).  `WindowServer` (branch `glass/snap-ws`) now handles it: the window follows the pointer while the button is down (its top never above the menu bar), and the application is told with the AppKit-defined "window moved" event after each move and at the end.

## Tests

`apps/finder-cocoa/test/e2e/scenarios.sh` s22 (drag to the edge with the preview, Option-drag, preference off, Window > Move & Resize, tiled window dragged away); host test `windowmanager-cocoa/test/tiling_test.c` (CI: `apps/.github/workflows/windowmanager.yml`).

## Verified and not verified (GPU VM, ISO 22, 2026-12-07)

| item | state |
|---|---|
| Mac measurements (tile frames, drag frames, hot zones, preview, zoom, full screen) | measured on the Mac VM, host test passes |
| `WMTiling.c` geometry | host test passes (CI `windowmanager.yml`) |
| AppKit hooks of the in-process version (`requestTilingForWindow:`, `_cgsWindowSaysSupportsTiling`, `_dragWindowRelativeToMouseDown:options:`) | installed in the Finder (log lines "hooked") |
| Window > Move & Resize > Left / Return to Previous Size, Window > Zoom | work (AppKit's own code) |
| Fill, Center, Top, Bottom, quarters in Window > Move & Resize | still disabled with the tag hook alone (what else the validation reads is not found) |
| server-side window drag in WindowServer (`glass/snap-ws`) and the drag-to-edge preview / tile | **not verified live**: the glass Finder aborted (SwiftUI AttributeGraph, signal 6, a crash that also happens without this work) within seconds of opening a window in the test session |
| the BSXPC agent (`WMServer.m`) | runs, receives AppKit's transactions, dies at the first reply block (BoardServices trap) |
| minimize to the Dock, full screen | not done |
| e2e s22 | written, not run to the end (needs the points above) |
