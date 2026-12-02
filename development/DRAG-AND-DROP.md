# Drag and drop of the Mac's AppKit on pearOS (2026-12-02)

Why the Cocoa Finder died when an icon was dragged (`FINDER-E2E.md`, bug 1), what was found, what was fixed and where.
Everything here was found with the Finder (`apps/finder-cocoa`) in the GPU test VM; it holds for every Mac program that calls
`-[NSView beginDraggingSessionWithItems:event:source:]`.

## What a drag is on the Mac (decompiled, macOS 26.7.2)

`-[NSView beginDraggingSessionWithItems:...]` -> `-[NSCoreDragManager _dragUntilMouseUp:initialEvent:async:]` (AppKit)
-> `CoreDragStartDraggingAsync` (HIServices) -> `InitDragWindow` -> `InitLayerBackedDragWindow` (HIServices) ->
`__InitLayerBackedDragWindow` -> `__CoreDragSetupDragImageLayers` -> `SetupBadge` (HIToolbox, the red count badge of the dragged
items) -> `HIThemeGetCUIRenderer` -> `TTheme::GetCurrent` -> `TTheme::Open` -> `OpenThemeResFileMapped` (HIToolbox).

`CoreDragStartDraggingAsync` then runs the drag loop itself (HIServices): `GetDragTarget`, `DragInApplication`,
`PinMouse`, `FollowMouse`, `SampleMouseAndKeyboard` until the buttons are up.  `SampleMouseAndKeyboard` asks SkyLight
for `CGSCurrentInputPointerPosition` and `CGEventSourceButtonState(kCGEventSourceStateCombinedSessionState, 0|1|2)`;
the pasteboard is `CFPasteboardBeginDragAndDrop` / the drag pasteboard of CoreFoundation's `_CFDragPasteboardStore`,
served by the `com.apple.pasteboard.1` Mach service (Apple's `/usr/libexec/pboard`).

## Root cause of the crash (evidence)

* The Finder's own crash handler (`apps/finder-cocoa/main.m`, `/tmp/finder-crash.txt`) walks the frame pointers of the interrupted context:

      0 libsystem_c.dylib  __abort +b0              <- 0x7ff81c1aa813 (the address of the kernel log: ud2 at the end of abort())
      2 HIToolbox          OpenThemeResFileMapped +107
      3 HIToolbox          TTheme::Open +f
      4 HIToolbox          TTheme::GetCurrent +7d
      5 HIToolbox          _HIThemeGetCUIRenderer +c
      6 HIToolbox          SetupBadge(OpaqueCoreDrag*) +205
      7 HIToolbox          __CoreDragSetupDragImageLayers +a1a
      ...
     12 AppKit             -[NSCoreDragManager _dragUntilMouseUp:initialEvent:async:] +4f5

  (The address 0x7ff81c1aa813 is inside the dyld cache of the guest: cache base `0x7ff81940c000`, unslid `0x7ff802d9e813`,
  `libsystem_c.dylib` `__abort`.)
* HIToolbox's strings: `/System/Library/Frameworks/Carbon.framework/Versions/A/Frameworks/HIToolbox.framework/Resources/Extras2.rsrc`,
  `HIToolbox: could not open() theme file; errno was %d%s`, `HIToolbox is damaged with error %d and TTheme instance %p. Aborting...`.
  The image had `HIToolbox.framework/Versions/A/Resources` empty (no `Extras2.rsrc`), so the theme resource file could not be opened
  and HIToolbox aborts on purpose.
* **Second bug, in darwinator**: Apple's `abort()` ends with `pthread_kill(pthread_self(), SIGABRT)` = `__pthread_kill(mach_thread_self name, 6)`.
  darwinator took the port name for a thread id (`syscalls_posix.c`: `sys_thr_kill`), the call failed with ESRCH, `abort()` fell
  through to its `ud2` and every abort of a Mach program ended as "died of signal 4 (SIGILL)" instead of SIGABRT.  That is why
  the crash looked like an illegal instruction.  Fixed: `darwin_thread_port_tid()` (mach_ipc.c) turns the thread's port name into its id.
  (Compiled with the 14.5 headers of the build VM; not yet loaded into the GPU VM, which needs every Mach process to stop.)

## Fixes

| what | where | state |
|---|---|---|
| `Extras2.rsrc` and the other `HIToolbox.framework` resources (6 MB) come from the owner's Mac | `macdeps/framework-resources.sh` (written into `HIToolbox.framework/Versions/A/Resources` and a copy in `Resources`, FAT32 has no links) | the drag no longer crashes (tested: the Finder survives the start of a drag; files were copied into the cache disk with mtools) |
| button state and modifier flags of the event source 0 in the event scoreboard | `SkyLight/server/sls_session.c` `sls_scoreboard_set_input`, called from `WindowServer/src/wsd.c` | the scoreboard bytes SkyLight reads: `SLEventSourceButtonState(0, b)` = byte at region + 0x48 + 0x194 + b, `SLEventSourceFlagsState(0)` = 32 bits at region + 0x48 + 0x188 (both decompiled).  Without them CoreDrag's loop saw "no button down" at its first sample and ended the drag at once |
| a real pasteboard server | Apple's own `/usr/libexec/pboard` (29 KB, x86_64 slice) run as the launchd job `d/darwin/pboard/launchd/com.apple.pboard.plist` instead of `lsd-stub`'s one-answer stand-in; fetched by `macdeps/system-resources.sh`, installed as `/tmp/big/pboard` by `wsbsd_macdeps`, chosen by `wsbsd_macstack` | `pboard` starts and keeps the name; see "What still fails" |
| `__pthread_kill` with a thread port name | `darwinator/src/mach_ipc.c`, `syscalls_posix.c` | compiled |

## What still fails / not verified

See the end of `FINDER-E2E.md` ("Fix status 2026-12-02").
