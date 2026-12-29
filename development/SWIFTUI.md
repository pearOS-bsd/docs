# SwiftUI on pearOS

The goal is that macOS Swift and SwiftUI apps run unchanged. There are two paths.

## Apple's SwiftUI from the user's Mac

pearOS runs the real AppKit, SwiftUI, RenderBox and QuartzCore of the dyld cache of the user's Mac (never in a
repository) and replaces what is around them. Evidence, pass by pass: `SwiftUI/docs/EVIDENCE.md`; Metal is in
`pearOS-bsd/Metal`.

A real AppKit window needs:

1. The window server protocol (SkyLight): windows, spaces, transactions, events (`SkyLight/server`, `WindowServer`).
   The transaction decoder needs `WSD_OPSET=26` for the 26.7.2 cache.
2. The CoreAnimation render server (`com.apple.CARenderServer`): the app's QuartzCore sends the layer tree to it as
   command streams. Stand-in `d/darwin/carender-stub`: CASRegisterClient (40202), alignment (40254), max IOSurface size
   (40273), fence port (40208), and after the register the notifications 0x9dd0..0x9dd2; then the app's commits (0x9c42)
   arrive.
3. Metal (`Metal`): RenderBox renders into IOSurface-backed textures.
4. Services around the app: cfprefsd, LaunchServices, appleevents, HID, uiintelligencesupport, fonts.

What works (`SwiftUI/tests/hello`, an `@main App` with a `WindowGroup`): Text, Button, Toggle, shapes, window frame and
traffic lights, dark scheme through `.preferredColorScheme`, a click changes `@State` and redraws, key events reach
AppKit. `Canvas`, `drawingGroup` and gradients are drawn by Apple's RenderBox on our Metal.

Needed from the Mac (lab copies; the ISO manifest lists them): `CoreUI.framework/Resources/DesignLibrary-macOS.bundle`
(system colours; without it every `Color.red` is clear), `SwiftUI.framework/Resources/*`,
`AppKit.framework/Resources/Assets.car`.

Open:

* `NSScrollView` and SwiftUI `ScrollView`: AppKit's scroll-pocket code traps on the design token
  `MPPocketFadeMinimumPocketAlpha`.
* Text fields: focus starts the AutoFill remote view through ViewBridge services that do not exist, and the failed
  handshake keeps the main thread busy.
* `Toggle` check mark, titlebar backdrop layers, appearance from `AppleInterfaceStyle`, window frame position (the Mac's
  centring rule is emulated in `SkyLight/server/sls_carender.c`), scroll and drag events.

Not re-run on the current system.

## An open SwiftUI of our own

`pearOS-bsd/SwiftUI` holds an imported open implementation (`upstream/SwiftUI`, MIT, module name `SwiftUI` with Apple's
ABI module name) and our additions. It does not replace Apple's: no application uses it, and no unmodified Mac program
has run on it. It runs with the Compute graph backend (`SWIFTUI_OPENATTRIBUTESHIMS_COMPUTE=1`).

* A test window (`tests/window`: Text, Button, rows) draws through `NSHostingView` on macOS 26.7.2 and on pearOS, and a
  click updates its state. On pearOS the frameworks below it are still Apple's.
* `tests/probe` against Apple's SwiftUI on macOS: layout traces and view sizes equal; all 7 scenes give the same pixels within 1/255 (debug build), with
  Metal and with CoreGraphics. OpenRenderBox draws with Metal, or with CoreGraphics without a device
  (`SwiftUI/docs/RENDERBOX.md`); filters, shadows, images and text are not implemented there.
* `ScrollView`, `List`, `Form`: 31 of 32 layout scenes equal to Apple's (rows are not created lazily). No
  `ScrollViewReader`. Scrolling, clicks and selection are not tested.
* Grids, `NavigationStack`, `NavigationSplitView`, `TabView`, `Table`: written; `TabView` and the navigation back button
  differ from macOS 26, which puts them in the window toolbar. No materials (glass).
* Not tested on arm64. The pixel and container comparisons have not been run on pearOS.

The share of Apple's API it declares was 54 % before these additions and has not been measured since; method and
limits: `research/docs/openswiftui-coverage.md`. Our Swift runtime is in [CACHE-LIBRARIES.md](CACHE-LIBRARIES.md).

## Ours as the system's SwiftUI (2026-12-29)

pearOS' dyld gives a program ours, without any `DYLD_*` variable, when ours defines every name the program imports from
SwiftUI; other programs keep the cache's.  Ours is in `/usr/local/lib/pear-swiftui` (release `swiftui-framework` of
`pearOS-bsd/SwiftUI`, installed by `iso/tools/swiftui.sh`; `wsbsd_swiftui="mac"` turns it off).  The rule and its limits:
`dyld/docs/SYSTEM-SWIFTUI.md`; what was checked: `SwiftUI/docs/UNMODIFIED.md`.

## Testing

* Test beds: `SwiftUI/tests/hello` (Mac: `swiftc -parse-as-library -target x86_64-apple-macosx14.0`; options
  `-dark YES -focus YES -scroll YES -box YES -poke YES`), `tests/hosting`, `tests/appkit-hello` (`AKH_SCROLL=1`,
  `AKH_TOOLBAR=1`). Clicks with `WindowServer/tools/wsclick` and `wskey`. Event records:
  `SwiftUI/tools/evparse.py`, `WindowServer/test/test_evrec.c`.
* The lab VM needs the `darwinator.ko` of the repository (`ulock_wait` must return the number of other waiters) and
  10 GB of RAM (each Mach-O process costs about 300 MB). Start the first program after a stack restart twice.
* Tools: `darwinator/tools/bp.c` (breakpoints through ptrace; addresses = cache address + 0x1940c000), `lldb` on the Mac
  VM, `SwiftUI/tools/msgtrace.c` (every Mach message and render server message of a Mac program),
  `pearos-stack.sh`, `provision-vm.sh`; `CARENDER_TRACE=1` before launchd makes `carender-stub` print every message.
