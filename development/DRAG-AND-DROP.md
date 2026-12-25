# Drag and drop of Apple's AppKit on pearOS

Applies to every Mac program that calls `-[NSView beginDraggingSessionWithItems:event:source:]`. Tested with the
Finder (`apps/finder-cocoa`).

## The path (macOS 26.7.2)

`-[NSView beginDraggingSessionWithItems:...]`, `-[NSCoreDragManager _dragUntilMouseUp:initialEvent:async:]`,
`CoreDragStartDraggingAsync` (HIServices), `InitDragWindow`, `InitLayerBackedDragWindow`,
`__CoreDragSetupDragImageLayers`, `SetupBadge` (HIToolbox, the count badge).

`CoreDragStartDraggingAsync` first builds the IPC package of the drag image, then runs the drag loop itself
(`GetDragTarget`, `DragInApplication`, `FollowMouse`, `SampleMouseAndKeyboard`) until the buttons are up. The
pointer and buttons come from SkyLight (`CGSCurrentInputPointerPosition`, `CGEventSourceButtonState`); the data
goes through the drag pasteboard, served by `com.apple.pasteboard.1` (Apple's `/usr/libexec/pboard`).

## What it needs from pearOS

| Need | Where | Without it |
|---|---|---|
| `HIToolbox.framework` resources (`Extras2.rsrc`) from the owner's Mac | `macdeps/framework-resources.sh` | HIToolbox aborts while drawing the badge |
| `pthread_kill` with a Mach thread port name | `darwinator` `darwin_thread_port_tid()` | every `abort()` looks like SIGILL |
| button and modifier state of event source 0 in the event scoreboard (`SLEventSourceButtonState`: byte at region + 0x48 + 0x194 + b; flags at + 0x188) | `SkyLight/server/sls_session.c` `sls_scoreboard_set_input` | the drag ends at once |
| `GetEventSourceState` (32039) for other sources: reply id 32139, size 0x40, two port descriptors, NDR, int; 0x3c8 bytes with flags at 0x188, source id 0x18c, buttons 0x194, valid byte 0x3c0 | `sls_session.c` | the client drops the event port and deadlocks |
| a real pasteboard server | Apple's `pboard` as the job `com.apple.pboard` (`d/darwin/pboard`) | no drag data |
| `CAContext createSlot`: request 40211 (0x9d13) answered with 0x9d77, size 0x28, return code at 0x20, a random non-zero slot at 0x24; unknown context: size 0x24, code 0x38 | `d/darwin/carender-stub` | the drag starts and never ends |
| sandbox extension tokens for file URLs | `darwinator/src/sandbox_ext.c` | SIGSEGV in `sandbox_extension_consume` |
| the window transform: `tx = -x`, `ty = -y` in the window's shared state (floats at 0x24 and 0x28) | `WindowServer` `wsd_window_state_moved` / `_sync` | the drop lands at (screen x, height - screen y) |
| `ReenableUpdateForConnectionSync` (30038): signal the client's semaphore | `wsbridge`, `WindowServer` `wsd_sema_signal` | the application stands still for 1 s |

### `draggingLocation`

`CoreDragGetMouseLocation` gives the global pointer; `SLSGetCatenatedWindowTransform` gives `a b c d tx ty`;
the result is `(a*x + c*y + tx, frameHeight - (b*x + d*y + ty))`. For a mapped window SLS reads six floats at
0x14 of the window's shared state; otherwise it sends message 30034. Events keep their own point when
`a == d == 1`, so clicks do not depend on it.

## Use after free at the end of a drag

`CoreDragEndDragging` queues LeaveApplication (message 2) and Completed (12) to CoreDrag's own port
(`com.apple.coredrag`, a per process local port) and then calls the completion, in which the session is released
and the drag info freed. The queued messages arrive after that, and `CoreDragMessageHandler` writes into the
freed block (the global current drag is only cleared at the end of those handlers). On a Mac the messages arrive
at once and nothing breaks. On pearOS 35 to 140 ms pass, the block is on a free list and the process dies in
libmalloc.

The Finder keeps the drag session for 3 s after `draggingSession:endedAtPoint:operation:`
(`FCBrowserViews.m`), so the handler frees it itself. Other Mac programs that drag from their own windows can
still hit this when their main thread is slow after a drop.

CoreDrag message numbers: 1 enter application, 2 leave application, 3 enter/leave handler, 4 enter window, 5
leave window, 6 within window, 7 drop, 8 set drop location, 9 drop ping, 10 flocking ping, 11 drop ended, 12
completed.

## Testing and debugging

* e2e s12 (`FINDER-E2E.md`). Run `. ./lib.sh; fixture` between two runs, because the fixture checks only the
  Desktop. The check "drag to the desktop" passes even when nothing moved; read the Finder log
  (`/tmp/finder-debug`, `drag: session ended, operation 16`). `vncctl.py adrag` and `cdrag` drag with Option and
  Command.
* Environment of the Finder: `FC_DRAGTRACE=1` logs CoreDrag messages to `/tmp/dragtrace.log`,
  `FC_DRAGSAMPLE=1` samples the main thread, `FC_NOHOLD=1` releases the session at once, `FC_KEEPSESSION=1`
  never releases it. `dbg/wrap-finder.sh "VARS"` sets variables for the Finder launchd starts.
* A stuck program: `kill -TRAP` makes the Finder write its main thread stack to `/tmp/finder-crash.txt`.
  `procstat -kk` shows only the kernel side; `truss` does not show Mach system calls.
* `WSD_TRACE=1`, `WSD_INPUT_LOG=1`, `WSD_SB_LOG=1` in `/var/run/wsbsd/wsd.env` trace events and the scoreboard.

## Not verified

The window point returned by `SLSFindWindowAndOwner` (30014) and the sign of the transform have not been
compared with a Mac.
