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

* **The reply blocks must be called with the arguments of their type.**  The first tests of the agent died of signal 5 (BSXPC) at the first `completionHandler`, and calling it from `dispatch_async` gave signal 11, so the agent went without replying.  It was not libxpc, darwinator or BoardServices: the agent called `h()`.  BoardServices builds the reply block from the protocol (`+[BSXPCServiceConnectionProxy invokeMethod:onTarget:withMessage:forConnection:completion:]`, a stack block with the reply message, the block's argument descriptors, the connection, the method and the completion) and its body encodes the arguments the block is called with into the reply (`+encodeArguments:inArgs:toMessage:forConnection:`: an object argument is checked with `isKindOfClass:` against the class of the protocol's type, "Expected %@, but received %@"; a nil of a non-null parameter raises "Parameter %ld expected nonnull %@"; any exception is caught in the block, written to os_log as "Error encoding reply block for ..." and answered with `__bs_set_crash_log_message`, which aborts).  The block of `handleXPCWindowTransaction:completionHandler:` has the type `@?<v@?@\"NSError\">`, so it takes **one NSError \*** (`proposeKeyWindowWithInfo:reply:`: an NSString and an NSError, `retrieveStagesWithReply:`: an NSDictionary and an NSError).  Called with no argument, the encoder took whatever was in the second register for an NSError (the receiver of the crash was 0x103, 0x2460, 0x3960 ... from run to run: a different garbage every time, and a use-after-free look in the asynchronous variant).  Evidence: the block dump and the protocol probe of `windowmanager-cocoa/WMDebug.m` (`WM_PROBE=1`: `handleXPCWindowTransaction:completionHandler: encoding Vv32@0:8@\"WMXPCWindowTransaction\"16@?<v@?@\"NSError\">24`; the reply block at the call: isa NSStackBlock, flags 0xc2000000, fields = BSXPCServiceConnectionMessageReply, the array of the block's arguments, BSXPCServiceConnection, BSObjCMethod, BSXPCServiceConnectionProxy), the crash at BoardServices+0x70e07 (the trap after `block_invoke_2`, the error handler) and +0x1b045 (the call of `encodeArguments` in the reply block), decompiled with REA/Ghidra.  With `h(nil)` every reply of the service goes out and the agent stays up (`WM_CALL_REPLY` of the first version is gone).
* The agent's own AppKit is a client of the agent (its preview window): the first connection the agent sees is its own.

## Minimize, zoom, full screen (how AppKit does them, what pearOS has)

| | Apple | pearOS 2026-12-07 |
|---|---|---|
| **Zoom** (Window > Zoom, double click on the toolbar, Option-click on the green button) | AppKit only (`-[NSWindow zoom:]`, `windowWillUseStandardFrame:`).  The Mac's Finder zooms to the size of its content (920 x 520 -> 678 x 313 and back). | Works: the window takes the standard frame (the Finder has no `windowWillUseStandardFrame:` yet, so it fills the whole area under the menu bar instead of fitting its content). |
| **Minimize** (yellow button, Command-M) | `-[NSWindow miniaturize:]` sends `WMWindowTransactionAction actionForMiniaturizingWindows:` to WindowManager (`com.apple.windowmanager.server`); WindowManager does the genie transition with the Dock and answers the client with `windowMiniaturizationResponse:` (`windowDeminiaturizationResponse:` for the way back); the window becomes a tile in the Dock. | **Not done.**  No WindowManager answers (the service does not exist), so AppKit waits for a response that never comes.  Needs the server (WMServer.m, blocked by the BoardServices reply traps below), the genie transition in the window server and a minimized-window tile in the Dock. |
| **Full screen** (plain click on the green button, Control-Command-F) | `_NSFullScreenSpace`: a Space of its own (`SLSSpaceCreate`, `SLSShowSpaces`, `SLSManagedDisplaySetCurrentSpace`, the window assigned to it by WindowManager `assignWindow:toSpaces:`), the menu bar and the Dock hidden, the toolbar in a separate window that slides in with the menu bar. | **Not done.**  The spaces calls exist in `SkyLight/server/sls_space.c`, the transitions and the assignment need WindowManager. |

The reply blocks of the service work (see the bullet above); minimize needs the agent to answer `windowMiniaturizationResponse:` (done: AppKit then runs `_minimizeToDockBypassingWindowManager`, the old path to the Dock), and full screen is AppKit's own with the Spaces calls of the window server (`SkyLight/server/sls_space.c`); the agent only receives `willEnterFullscreen` ... `didExitFullscreen`.

## Spaces: the mode that enables Window > Move & Resize, and the menu bar display (found on the way)

Fill, Center, Top, Bottom and the quarters stayed **disabled** even with the window tag and a working agent.  `-[NSWindow validateUserInterfaceItem:]` sends them through `+[NSScreen _spacePerDisplay]` (Left and Right do not: they only need `_validateMove`), and that is `SLSGetSpaceManagementMode(main connection) == 1`, "displays have separate Spaces", the default of every Mac since macOS 10.9.  The client SkyLight reads it, with the bridged window management operations switched off (the feature flag `WindowManagerBridgeOperations` is off; it would be the WindowManager's `performSynchronousBridgedWindowManagementOperation:`), from the first 8 bytes of the 64-byte shared page that the window server hands every connection (`SLSNewConnection`: `vm_map` of the second port of the reply, `conn+0x60`; on pearOS the page is made by `d/darwin/wsbridge`).  The page was all zeros but the seed and the active Space: mode 0.  Layout so far (all decompiled in SkyLight 26.7.2): +0 the space management mode, +8 the seed of the state of the Spaces, +0x10 the active Space, **+0x18 the display (u32) of the active menu bar** (`SLSCopyActiveMenuBarDisplayIdentifier`: its UUID string, and the literal "Main" when it is 0).

With mode 1 and +0x18 = 0 **no menu opened any more**: `_spacePerDisplay` is also asked by the whole menu bar code (`NSMenuBarPresentationInstance`, `NSMenuBarWindowManager`, `NSPopupMenuWindow`, `NSMenuUtils`); `+[NSMenuUtils activeDisplay]` turned "Main" into a display with `CFUUIDCreateFromString` (NULL) and `SLSGetDisplayForUUID` (0), the menu bar window of display 0 does not exist and the tracking ended at the first mouse up ("Menu mouse down ... Submenu was already dismissed").  With +0x18 = the main display (1) the active menu bar display is the display's UUID and the menus open, with Fill, Center, Left, Right, Top, Bottom and the four quarters enabled and Full Screen Tile available (`~/.pear/glass/wmserver/t14/sub.png`).  The Arrange items (Left & Right ...) stay disabled: `_validateMoveAndUserSpace` asks the window's client state for `bestUserSpaceContainingWindow`, which the Mac's WindowManager fills (a space model in the client, from `applyAgentPropertySnapshots:` and the stages); not done.

## The window drag (found on the way): WindowServer

AppKit 26 does not move a window itself while the user drags it: `-[NSWindow _dragWindowRelativeToMouseDown:options:]` (title bar, toolbar) sends `SLSPackagesDragWindowRelativeToMouse` (message 30183: the window id, the pointer's point, options; no reply) and the window server moves the window with the pointer until the left button goes up (decompiled `__CGXPackagesDragWindowRelativeToMouse`: `_windowToDrag`, `_prepareToDragWindow`, `dragWindowMoveToProposedOrigin`, synthesized left-mouse-dragged events).  The window server of pearOS refused the message, **so no AppKit window could be dragged** (the Finder's toolbar drag did nothing).  `WindowServer` (branch `glass/snap-ws`) now handles it: the window follows the pointer while the button is down (its top never above the menu bar), and the application is told with the AppKit-defined "window moved" event after each move and at the end.

Found with the Finder (2026-12-07, GPU VM): **after the first title bar click or drag of a window the Finder's menus, test aids and frame changes were dead** (the window moved, the process stayed alive and idle).  The cause was not AppKit and not the tiling agent (killed: same), it was `wsbridge`, the front of the Mac programs: for a request **without a reply port** it reads the window server's answer and drops it (`forward()`: "WindowServer answers every request anyway"), blocking in `recvmsg` until the answer comes.  Message 30183 has no reply port, and the window server did not answer it; so `wsbridge` stood still: the wake message of the event channel (id 0x4e5) of the Finder was never delivered, no other request of the Finder was forwarded (WindowServer log: "no wake for conn N (a wake is pending)", no more `GetPortStreamOutofline` pulls).  Evidence: `dtrace` on `darwin_mach_msg` of the Finder (the event thread received the last wake, then nothing), the window server trace, and a fresh Finder where a plain title bar click (AppKit sends 30183 after the mouse up of a click too: "drag refused (button not down)") already killed the menus (`~/.pear/glass/wmserver/t34/`).  Fix: the window server answers 30183 like every other request (`9b35e1a`).  Every handler of a message without a reply port must answer, or `wsbridge` must learn which ids have no reply.  Menus, Window > Move & Resize and the window drag work after a drag now (`t34/grid.png`).

The point of the message is where the pointer went down **in the window** (top left origin: 419,29 for a click at 600,94 on a window at 180,64); the window keeps that point under the pointer.  It was read as a screen point and always rejected, so the window took the point where the pointer was when the message arrived and trailed it by the distance AppKit waits for before it starts the drag (7 pixels).

**The frame of a tiling request is in CG coordinates** (top left origin): `-[NSWindow _resizeFromWindowManagerWithTargetGeometry:springSettings:completion:]` converts it with `convertRectFromCGCoordinates:` (decompiled); the frames that the clients send in their transactions are AppKit's (bottom left).  The agent sent AppKit frames and Top and Bottom swapped places (a tile past the bottom is pushed up by AppKit to sit above the Dock, which gave the 36 and 384 of the first s36 run).

## Tests

`apps/finder-cocoa/test/e2e/scenarios.sh` s36 (drag to the edge with the preview, Option-drag, preference off, Window > Move & Resize, tiled window dragged away); host test `windowmanager-cocoa/test/tiling_test.c` (CI: `apps/.github/workflows/windowmanager.yml`).

## Verified and not verified (GPU VM, ISO 22, 2026-12-07, agent wmserver)

| item | state |
|---|---|
| Mac measurements (tile frames, drag frames, hot zones, preview, zoom, full screen) | measured on the Mac VM, host test passes |
| `WMTiling.c` geometry | host test passes (CI `windowmanager.yml`; also run on the laptop) |
| BSXPC replies of `com.apple.windowmanager.server` | **verified live**: with `h(nil)` the agent answers `handleXPCWindowTransaction:completionHandler:` and stays up (it died at the first reply before); block dump and protocol probe in `~/.pear/glass/wmserver/t3.out` |
| `+[NSScreen _spacePerDisplay]` / `SLSGetSpaceManagementMode` | **verified live**: 0 before, 1 with the wsbridge page (agent log `_spacePerDisplay = 1`) |
| menus with mode 1 | **verified live**: they did not open with +0x18 = 0, they open with the active menu bar display (screenshot `t14/sub.png`): Fill, Center, Left, Right, Top, Bottom, the four quarters enabled, Full Screen Tile available; Arrange items and (before any tile) Return to Previous Size disabled |
| window drag in WindowServer (message 30183) | **verified live** with the Finder: a title bar drag of (600,94) -> (700,300) moved the window from 180,64 to 273,256 and the picture followed (the render window bound to it now moves too: `5d5db15`); the classic Finder's menus did not open on that VM state (a separate problem of the SDK 14 build, not examined), so the tests used the SDK 26 build |
| tiling through the menu items with the agent | **not verified live**: the one session with a living agent and the menu (t14) had the agent killed by my own debug probe; the sessions after that (wm11: tiling state push, s22) were cancelled when the merger agent kept the VM |
| drag to the edge with the agent (preview and tile) | not verified live with the real service (the first agent version tiled this way under ISO 20; the in-process fallback stays in `iso/build.sh` until it is) |
| minimize | the agent answers `windowMiniaturizationResponse:`; AppKit's old path then calls `CoreDockMinimizeItemsWithTitle` (found in `_minimizeItems`), which talks to `com.apple.dock.server`: **not verified live** (the Dock tile, the genie and the restore on click depend on the real Dock on pearOS) |
| full screen | not done: AppKit's own `_NSFullScreenSpace` with the Spaces calls of the window server; the agent receives `willEnterFullscreen` ... (types 17 - 20) and does nothing with them |
| Arrange items | not done: `_validateMoveAndUserSpace` -> `SLSWindowGetBestSpace`, which reads the window's space bindings from the shared window map (`CGSWindowGetMappedImpl`), not a message |
| e2e s36 | rewritten (`scenarios.sh`: Window menu items with the Mac's frames, window drag, edge drag with preview, minimize); **not run**: needs the VM.  `E2E_NO_REBOOT=1` stops the harness from rebooting the shared VM |

## Status 2026-12-08 (agent wmserver, GPU VM, s36 run t39)

* **Fixed**: menus / frame changes dead after the first title bar click or drag (window server answers message 30183, `9b35e1a`); the drag grab point (`7bd89a3`); the frame of a resize request is in CG coordinates (apps `6d3cb42`).  s36 after the fixes: 13 of 23 checks pass: title bar drag (280 270), Window > Fill, Return to Previous Size, Left, Right, Top, Bottom and the four quarters (within 1 point of the Mac's frames).  The other 10 were test bugs (Center expectation, size checks that passed two numbers to a four number check: fixed in scenarios.sh, not re-run) and the three open items below.
* **Open**: (1) the edge drag watch of the agent never recognises the dragged window (agent log: button state seen, 2 candidate windows, no "drag of window"): `WMEdgeDrag.m` now logs "drag probe" lines with the pointer and window deltas; not run yet (session t40, `~/.pear/glass/wmserver/t40.sh`).  (2) Minimize: Command-M reaches the agent (type 5, answered), then AppKit waits for the Dock in the run loop mode "dockmsg-mode" (`CoreDockMinimizeItemsWithTitle`, message 96508 to com.apple.dock.server) and the window stays; the Finder main thread is stuck in that wait (Finder.log "dockmsg-mode"); the Dock's reply is what is missing.  (3) Full screen: not tried live.
* Tools: `dtrace` works on the VM (`fbt::darwin_mach_msg:entry/pid == P/`, `ustack()` gives raw addresses; the cache is not slid but libsystem frames did not symbolise); `procstat -kk`; FCStackProbe's sampler printed nothing in this build.
