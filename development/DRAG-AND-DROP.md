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

## Root cause of "the drag starts and never ends" (2026-12-03, e2e s12)

The suspicion of the earlier round (the cursor / button bytes of the event scoreboard, the window server's event path) was wrong: they work.  Measured on the GPU VM:

* WindowServer (`WSD_TRACE=1 WSD_INPUT_LOG=1`, set at run time through `/var/run/wsbsd/wsd.env`) pushes every motion and the release to the Finder as datagrams, the Finder's
  event thread pulls each one at once (`GetPortStreamOutofline`), the scoreboard follows every motion (`scoreboard cursor x,y`) and the button byte goes 1 -> 0 at the release
  (`WSD_SB_LOG=1`).  A test client reads cursor and buttons right (`CGEventSourceButtonState(0, 0)`).
* After the 5th motion event the Finder sends the window server nothing more, and its main thread sits in `mach_msg`.  `kill -TRAP` on the stuck Finder makes its own crash
  handler (`main.m` `FCCrashHandler`) write the main thread's call stack (`/tmp/finder-crash.txt`):

      mach_msg -> -[CAContext createSlot] (QuartzCore) -> -[CDImageComponent dictionaryRepresentationInCAContext:] (HIToolbox)
      -> -[CDImageData createDictionaryRepresentationInCAContext:] -> __DragInfoPtrCreateDictionaryRepresentationForImageData
      -> BuildIPCPackage -> SendDragIPCMessage (HIServices) -> CoreDragStartDraggingAsync -> -[NSCoreDragManager _dragUntilMouseUp:initialEvent:async:] (AppKit)

  `CoreDragStartDraggingAsync` builds the IPC package of the drag image (the package that goes to the drag target) *before* its tracking loop starts; the image dictionary needs
  a CoreAnimation slot, and `-[CAContext createSlot]` sends request 0x9d13 (40211, `__XCreateSlot` on the server side) to the render server and waits for the answer (id
  0x9d77).  `carender-stub` (the CARenderServer of pearOS, `d/darwin/carender-stub`) did not know the request, never answered, and the main thread waited for ever: the loop that moves
  the badge and sees the button go up (`SampleMouseAndKeyboard`) never ran.  Everything else the drag does after that was never reached.

Fix: `carender-stub` answers 0x9d13 like `__XCreateSlot` + `CA::Render::Context::new_slot` of QuartzCore 26.7.2 (decompiled with `llvm-objdump` of the extracted image): header-only request to the
context's port, simple answer 0x9d77 of size 0x28 (return code at 0x20, the slot at 0x24); the slot is a random non-zero 32-bit number that is not in the process-wide slot table;
an unknown context port gives size 0x24 and the code 0x38.

### Also found on the way (window server / SkyLight, fixed, test in `WindowServer/test/test_props.c`)

* `CGEventSourceButtonState` / `FlagsState` / `KeyState` with a source other than 0 (the HID system state, id 1: AppKit's `[NSEvent pressedMouseButtons]`, `modifierFlags`) send
  `GetEventSourceState` (32039) through `CGSEventSourceCache::server_get_event_source_state_for_id`.  It got the recorded error reply, the client shut the event server port down and
  the next call deadlocked in `psynch_mutexwait` (a test tool hung for ever in `CGEventSourceButtonState(1, 0)`).  `SkyLight/server/sls_session.c` now answers like the real server:
  complex, id 32139, size 0x40, two MOVE_SEND port descriptors, NDR and an int; the memory (0x3c8 bytes from offset 0) has the layout of the first source's state: flags @0x188, the
  source id @0x18c, buttons @0x194, a valid byte @0x3c0; the HID state follows the hardware.  Source 0 keeps the error reply of the harvest.
* `WSD_TRACE` is read on every request (it was latched at the first one, so `wsd.env` could not turn it on), `WSD_SB_LOG=1` traces the scoreboard, the datagram wakes and the stream pulls are traced.
* How to look at a stuck AppKit program on pearOS: `procstat -kk` only shows the kernel side; a SIGTRAP to the Finder gives the user stack (thread-directed signals are not delivered to the
  right thread by this darwinator build, so a probe thread cannot dump the main thread); `truss` and `dtrace` do not see Mach-O system calls.

### State after the fixes (2026-12-03, GPU VM, `d` de9ad12 + darwinator e9d37be + SkyLight/WindowServer 2026-12-03)

* **The drag now ends**: the badge follows and goes away at the release, `drag: session ended` is logged, the Finder survives; a drag from a Finder window to the desktop moves the item (the
  log says `operation 16` and the window shows one icon less: a Folder2 / pic.png moved to `~/Desktop`).  Click and double click are unaffected: e2e s03 (double click) 6/6, s02 (selection) 6/7 (Cmd-A, flaky since before).
* **Sandbox extensions** (second thing the drag needed): reading a file URL from the drag pasteboard (`FCPathsOfDrag` -> `-[NSPasteboard readObjectsForClasses:]`) killed the Finder with SIGSEGV
  in `_platform_strcmp` <- `sandbox_extension_consume` <- `_CFPasteboardConsumeSandboxExtensionData`.  pboard asks the kernel for a token (`__sandbox_ms("Sandbox", 5, ...)`, libsystem_sandbox
  `sandbox_extension_issue_file`); darwinator's `__mac_syscall` said "success" and left the token buffer empty, so the data was empty, `CFDataGetBytePtr` gave NULL and consume (`strcmp(token,
  "invalid")`) crashed.  darwinator (`syscalls_compat.c`) now writes a token `pearos-ext;<class>;<path>` for call 5 and gives a handle for call 6 (consume).  Loading it into the GPU VM needs every Mach
  process stopped: `kldunload darwinator; kldload new.ko` as in `/root/cur/dzreload.sh` (the redeploy script of this work: stop macstack and macdesktop, kill the Mach daemons, reload, start; log in again by typing `pear` + Return).
  carender-stub on the ISO sits on a read-only file system: `mount -t nullfs /tmp/cs.new /usr/libexec/pearos/carender-stub` puts a new one in place.
* **Still open: the drop onto a folder icon inside a window** (s12 check 1 and 2).  The drop is performed (`performDragOperation`) but at the wrong place, because AppKit's `draggingLocation`
  is wrong: for the pointer at screen (780, 191) and a window whose frame is {{180, 268}, {920, 436}} (correct in AppKit and on the screen) it is {780, 245} = (screen x, window height - screen y),
  i.e. computed with the window's origin at the top left of the screen.  The Finder's view conversion, `window.frame` and `viewinwin` are right.  `GetDragTarget` asks the window server with
  `SLSFindWindowAndOwner` (30014): its reply now carries the point in the window (`windowPoint`, two ints at 0x24 / 0x28, decompiled; the value is the point minus the window's origin, not yet
  compared with a Mac) but the location did not change, so AppKit takes the window origin from somewhere else (candidates: the window bounds AppKit keeps from the server's `window moved`
  AppKit-defined event, `wsd.c` ~line 366, which the window server sends with `f.x, f.y` of the centred window; `SLSGetWindowBounds`).  Next step: decompile `NSCoreDragTrackingProc` / `-[NSDragDestination _draggingEntered]`
  (AppKit 0x7ff8070b613c) and see which call gives the origin.  The e2e check "dragging a file from the window to the desktop puts it on the desktop" passes vacuously: the fixture puts
  `Beta document.txt` on the Desktop already; look at the Finder log (`touch /tmp/finder-debug`, lines `drag: session ended, operation 16`) instead.

## Where AppKit's `draggingLocation` comes from (2026-12-03, decompiled AppKit 26.7.2, dyld cache 0x7ff8070b6d74)

`-[NSDragDestination draggingLocation]` (the object behind `NSDraggingInfo`):

1. `CoreDragGetMouseLocation(dragRef, &p, NULL)` (HIServices) returns the drag's `mouse` field (drag info + 0x28): the **global** pointer position, written by `SampleMouseAndKeyboard`
   from `CGSCurrentInputPointerPosition` (or the location of the CGEvent when the drag is fed by events).  Nothing converts it before.
2. `CGSGetCatenatedWindowTransform(connectionID, [NSApp ...], windowNumber, &t)` (SkyLight `SLSGetCatenatedWindowTransform`) gives six doubles `a b c d tx ty`;
   `x' = a*x + c*y + tx`, `y' = b*x + d*y + ty` (the code adds `0x20` / `0x28` of the matrix, the translation).
3. The result is `(x', windowFrame.height - y')`: the Cocoa window point (origin bottom left).

So the screen to window conversion of a drag lives entirely in that transform: **the transform of a window at (ox, oy) has to carry `tx = -ox`, `ty = -oy`**.
With the identity (what `SLS_MSG_GetWindowTransform` answered, "recorded on a macOS runner" for a window without a transform) the location is `(screen x, H - screen y)`,
exactly the wrong value measured in e2e s12 for a window at {{180,268},{920,436}}.  `SLSGetCatenatedWindowTransform` asks the server through `__CGSGetWindowTransform`
(message 30034, entry 0x7fffff00) when the window has no mapped shared state (`GetWindowShmemReference` fails on pearOS) and reads six floats from the window's shared state otherwise.
`-[NSEvent _initWithCGEvent:eventRef:]` uses the same call but keeps the event's own point when `a == d == 1`, which is why events (clicks) were never affected.

### Fixed (2026-12-03): the shared window state carries the translation (WindowServer, `wsd.c` `wsd_window_state_moved` / `wsd_window_state_sync`)

The Finder never asks the server for the window transform (no message 30034 in the trace): its windows are "mapped" (`GetWindowShmemReference`), so `SLSGetCatenatedWindowTransform` reads six floats at 0x14 of the
window's shared state, and the server had written the identity there (the layout read on the Mac VM for a window that is not on the screen).  The server now writes `tx = -x`, `ty = -y` (floats at 0x24 / 0x28) when it
places or moves a window and re-checks once per loop for windows the client moves itself.  Live (GPU VM, e2e fixture window at {{180,162},{920,436}}): the drag of `Alpha.txt` onto `Folder1` ends with
`drag: session ended, operation 16` and the file is in `Folder1` (before: operation 0, nothing moved).  Evidence for the sign: the decompiled `draggingLocation` above (global point -> `x' = ... + tx` -> window point);
nothing was compared with a Mac (the Mac VM was not started).  After a successful drop the Finder died once, two seconds later, in a malloc error while drawing glyph shadows (`finder-crash.txt`: `malloc_zone_error` <-
`tiny_malloc_from_free_list` <- `symmetric_convolve` <- `CABackingStoreUpdate_`): heap corruption somewhere before, not located (the file had moved).

## ISO 12 check and the heap corruption after a drop (2026-12-04)

**ISO 12 does carry the fix.**  `WindowServer` in the ISO (built 20:55 +0200, after commit 788d542 of 19:58) exports `wsd_window_state_sync` (`nm`), and on the GPU test VM booted from it the drop works:
three e2e `s12` runs in a row (fresh Finder, window at {{180,162},{920,436}}) gave `drag: session ended, operation 16` and `Alpha.txt` in `Folder1`.  The failed run of 21:40 (`out/20261203-214009`) came
after `reboot_vm` / "the Finder built no window" in the same run (windows of a Finder that had already drawn many windows, chrome wrong): the drag only selected `Alpha.txt` there.  Not reproduced on a
fresh Finder; if it comes back in a full run, look at the window state of the *twelfth* window (`wsd_window_state_shm` slot reuse, `ws_window_frame`) first.

**Sign of the translation (evidence).**  Decompiled `-[NSDragDestination draggingLocation]` (above): global point -> `x' = a x + c y + tx` -> `(x', H - y')`.  With `tx = -ox` the drop lands on the icon under the pointer
(live: operation 16, file in `Folder1`, window origin 180/162 so a wrong sign would be off by 360 px); with the identity (before 788d542) it landed at (screen x, H - screen y).

**Heap corruption after a successful drop (Finder dies 2-10 s after the drop; found with `MallocCheckHeapStart=20000 MallocCheckHeapEach=100 MallocErrorAbort=1 MallocDebugReport=stderr`, the malloc
message goes to the Finder log only with `MallocDebugReport=stderr`).**  The check reports `Incorrect checksum for freed object ...: probably modified after being freed` (a freed tiny block written after the free).
How to run the Finder under it on the ISO (the image is read-only but `/System/Library` is a writable nullfs): move `Finder.app/Contents/MacOS/Finder` to `Finder.real`, put an `sh` script `exec env Malloc... Finder.real "$@"` in its place,
`kill -TERM` the Finder (launchd restarts it).  Experiments (one drag of `Alpha.txt` onto `Folder1`, each on a fresh Finder):

| what the drop does | result |
|---|---|
| nothing (`performDragOperation` returns YES, no file touched) | no crash |
| `FCPerformDrop` without our `[self reload]` | crash |
| the move 2 s after the drop (dispatch_after), then reload | crash |
| `rename(2)` instead of NSFileManager | crash |
| `/bin/mv` spawned from the drop | crash |
| nothing in the drop, but the folder is touched from outside 3 s after the drag (vnode source -> reload -> menu validation) | crash |
| the same external moves/touches with no drag before (3 times) | no crash |
| NSFileManager move/copy/remove + NSURL resource values, 100 loops in a headless Mach-O (`malloc_zone_check` after each call) | no corruption |

So it is not the Finder's drop code and not NSFileManager: **after a drag session, the first change of the watched folder (vnode dispatch source event on the main queue) leads to a freed block being modified**.  The place where the heap check
notices it varies (CoreDrag `DoTrackingMessage` -> `SLSSetConnectionProperty` -> `CFPropertyListWrite`; `PullEventsFromWindowServerOnConnection`; `CFPasteboardGetChangeCount` -> `_Block_release`;
`SLS::TokenizedCoding::Decoder`), always in code that allocates after a Mach message was received or in the pasteboard/CoreDrag state.  Suspects, not yet separated: the drag state that HIServices leaves
behind (`CoreDragMessageHandler` is a CFMessagePort source still installed), darwinator's kevent/workqueue return path (`syscalls_workq.c` puts the kevent list below the thread's top of stack), the pasteboard
(`pboard`) replies.  Next step: with `MallocScribble=1` and `MallocCheckHeapEach=1` from the first drag on (slow), and a darwinator trace of `kevent_qos` returns after the drop.

Other things tried and found: `ulock ... changed without a wake (lost wakeup)` lines in dmesg during window creation (darwinator `ulock_wait`, harmless so far).
Option-drag copies / Cmd-drag moves: `FCDropOperation` now takes Command as "move" besides Option as "copy" (apps `FCFileOps.m`); `vncctl.py adrag` (Option-drag) and `cdrag` (Cmd-drag) exist for the e2e.

## Heap corruption after a drop: what it is not (2026-12-04 night, drag worker 3; root cause NOT found)

**What is certain.**  On the ISO 13 VM the Finder dies after every drag-and-drop e2e run (3 of 3 plain runs, no malloc variables: `finder pid X -> Y DIED`), by libmalloc's own check: `abort()` from `malloc_zone_error` in
`tiny_malloc_from_free_list` (the head of a tiny free list has a bad checksum), seen at the next allocation: CoreGraphics `render_glyphs` / `ripl_CreateMask` (glyph + shadow drawing, main thread),
or `SLS::TokenizedCoding` / `SLSSetConnectionProperty` (event thread).  `/tmp/finder-crash.txt` has the stack.  The one-line bisect: a freed tiny block gets its first 16 bytes overwritten.

**Timing (heap check every 100 operations, `dbg/finder-malloc.sh`).**  Run of 05:51: `drag: entered` 08.988, two `icon grid` reloads (09.149, 09.521: the file moved, vnode events of the watched folder), `drag: session ended, operation 16` 10.829,
and the check fails in the same moment, in `NSEventThread` (`CGSDecodeEventRecord`).  So the write happens within the last ~100 mallocs before the end of the session / the first reload after the move, not at the drag start and not later.
`Corrupt value` differs from run to run (`0x50c9262750fc0a`, `0x10c82200000000`): no fixed constant, bytes like `22 c8 10 00` / `26 c9 50 00` (page-aligned looking), not a pointer of the heap.  With `MallocCheckHeapEach=10..20` or `1` the Finder is too slow to open its window (the idle Finder does ~10000 mallocs per second under the check); `MallocScribble=1` makes the Finder die at its start in `_dispatch_alloc_continuation_from_heap` (not understood, may be a second bug: libdispatch's continuation heap comes from `mach_vm_map` with an alignment mask, see `mach_anon` in `syscalls_sync.c`; its arithmetic was checked and is right).

**darwinator's kevent path was traced and is not the writer.**  A trace of every kevent change/event (not Mach ports, timers, users, workloops; `kern.darwinator.debug=1`, `dbg/kev-trace.py`) of a crashing run: the two vnode notes of the Finder (the Desktop folder, fd 0x31/0x32, and the window's folder, fd 0x43) are added once, every event
comes with the udata of the note that was added (no stale note), every event is followed by exactly one `EV_ENABLE` re-arm from the main thread, nothing is deleted before the crash (18 Desktop events and 1 folder event, the Finder lives through all
of them but dies 30 ms after the last one).  Events and re-arms need no copy-out into memory the program does not own: `kev event` goes into the thread's own kevent list, sizes 72/48/32 were checked against `darwin_kev_copyout`.
The data buffer of `kevent_qos` (Mach messages) is filled from its start while `top` of the thread stack is `data_buf + davail` (XNU's STACK_DATA fills from the end): a deep stack in a handler can overwrite a received message, not the heap; left as is, noted.
**Found and fixed on the way (darwinator 0a262ec): the changes of `WQOPS_THREAD_KEVENT_RETURN` were given to FreeBSD's `kqueue_kevent` with room for no event, so the first change that failed (ENOENT of a delete of a note that is gone, the deliberate ESTALE) ended the whole list:
the later changes (deferred EV_DELETE, EV_ENABLE of notes, thread requests) were never made.**  Now every change gets its turn (receipt mode, errors written over the changes that were read).  It did NOT cure the crash (3 of 3 runs on the module after the fix died the same), so it is not the cause; kept because XNU does not stop a list either.

**Other things checked and found not to be it:** `getattrlistbulk` / `attr_fill` write only inside the caller's buffer (`copy = MIN(len, bufsize)`); `recv_msg_sz` checks message + trailer against `rcv_size` (and `MACH_RCV_LARGE` writes only `msgh_size`); `user_alloc` is a plain `mmap(NULL)`; `ulock_wait/wake` cannot write
user memory; `vm_remap` is a copy into a fresh `mmap` (the Finder does it ~100 times per run: libobjc, source 0x20001b000 / 0x20002a000, 0xf000 bytes, prot 3, flags ANYWHERE: libobjc 26 does not use FIXED|OVERWRITE as the open source of objc4 does; the pages are
a COPY, not shared, so whatever libobjc writes through the other view would not show: possible but unproven cause of odd block IMP trampolines, not of a heap write).  `madvise` passes Darwin's numbers to FreeBSD (FREE_REUSABLE 7 = AUTOSYNC, FREE_REUSE 8 = NOCORE: harmless; MADV_FREE 5 is the same number) but `MADV_PAGEOUT` 10 = FreeBSD's `MADV_PROTECT`.

**Why the userland is the better suspect now.**  A free block whose first 16 bytes change is what an over-release of an object does (ObjC `release` of a dangling pointer: refcount / isa bits in the first word; a heap Block's flags word at offset 8): the earlier stack of the same crash
(`CFPasteboardGetChangeCount -> _Block_release`) points there too.  The same kind of bug was already found once in this code base: `DockIcons.m` says `[X alloc]` passed straight into `init` over-released the placeholder of a class cluster (ARC releases the alloc result once more).  The drag is a user of the
pasteboard/CoreDrag objects of Apple's HIServices; the reload after the move runs `FCEntry loadIconPixels:` (`DockLoadTypeIcon` -> IconServices `getCGImageForImageDescriptor:completion:`, ISImageDescriptor / ISTypeIcon through `objc_msgSend` casts), `CGImageSource` thumbnails on a utility queue and `NSURL` resource values.
**Next steps (not done):** (1) `NSZombieEnabled=YES` for the manual Finder of `dbg/finder-malloc.sh` (env of `finder-malloc.sh` is free text): the first message to a deallocated instance names the class and the selector, which finds an ObjC over-release at once; (2) the same run with `OBJC_DEBUG_MISSING_POOLS`/`CFZombie`; (3) bisect the Finder's own reload: build a Finder whose `loadIconPixels:` does nothing and one whose drop does not call `[self reload]` (the table above says the drop code is innocent, but the reload on the vnode event is not); (4) a `bp`-style hardware watchpoint (`PT_SETDBREGS`) on a freed block once its address is known: the Finder stays alive for 100 s after a malloc error when `MallocErrorAbort` is not set, long enough to attach `lldb21` (present on the ISO: `lldb21 -p PID -b -o 'memory read ...'`; `drag-once.sh` does it when the log names the block).
**Harness lessons:** the harness's `reset` (recover_ui) reboots the VM when the Finder was started by hand (a zombie of the old Finder fools `pgrep`, `launchd` stopped cannot reap it); a hand-started Finder dies at start with `MallocScribble`; `kill -STOP` of the session's `/usr/libexec/launchd` is the way to run a Finder with other variables (its plist cannot take a wrapper: `ProgramArguments` is `/usr/lib/dyld Finder`);
the VM reboots through `vmboot.sh` take 4 min and bring the ISO's darwinator back.  Scripts: `apps/finder-cocoa/test/e2e/dbg/`.

**Last experiments of that night (launchd Finder vs Finder started by hand).**  The Finder that launchd starts (`/usr/lib/dyld Finder`, all the environment of the session, `drag-once.sh` after a restart) died in 5 of 5 runs (with the ISO's module, with the kevent-return fix, with the kevent trace).  The same Finder started by hand
(`finder-malloc.sh`: `su alex`, `env -i` with the variables copied from `procstat -e`, session launchd stopped) survived 4 of 4 runs without a malloc check (2 controls with a dummy variable, 2 with `NSZombieEnabled=YES`: **no zombie message at all**, so no
message ever went to a deallocated Objective-C object in those runs) and died in 3 of 6 runs with `MallocCheckHeapEach=100`.  So the zombie run says nothing yet (the control survives too), and what makes the launchd Finder different is itself the clue: not the environment (copied),
maybe the resource limits of `su` (`ulimit -n`: darwinator's workloop kqueues are real file descriptors of the process, the Finder's vnode sources use fds 0x31/0x32/0x43), the process group / controlling terminal, the nice value of a launchd job (`ProcessType Interactive`), the time since the start, or a stopped launchd that cannot be talked to.
Next: make `finder-malloc.sh` start the Finder through the session launchd (set `EnvironmentVariables` in a copy of the plist and restart the session's `/usr/libexec/launchd` with the copy as its directory), then NSZombie / MallocCheckHeap on that one.

## Heap corruption after a drop, round 2 (2026-12-04 morning, drag worker 4)

**Tools** (apps `finder-cocoa/test/e2e/dbg/`, `FCHeapWatch.m`): `wrap-finder.sh "VARS"` puts the real Finder behind an `sh` wrapper (`Contents/Resources/real/Finder`) that sets malloc/other variables for the launchd-started Finder (the plist stays); `FC_HEAPWATCH=1`
makes the Finder start, at the first `performDragOperation`, a thread that runs `malloc_zone_check(NULL)` over and over (about 1 ms each, 10 ms apart) until 8 s after the session end, with phase markers (`heapwatch: phase ...`) from the drag and reload code, and a pump that
reads stderr through a pipe and dumps the memory around the block that libmalloc names; with `MallocCheckHeapStart=999999999` libmalloc sleeps 100 s after the report instead of aborting (the Finder stays for a look); `co.d` (DTrace, `kldload dtraceall` works on the VM)
logs every `copyout`/`suword`, syscall, `mmap`, `munmap` of the Finder with a monotonic time; `DRAGXY="205 89"` for drag-once.sh (winfind fails in the Dark appearance).  No debugger is installed on the VM (`lldb21` is a wrapper script without the binary).

**Facts (all from launchd-started Finders, e2e drag of Alpha.txt onto Folder1, drop performed = `operation 16`):**

* The corruption happens in every such run (8 of 8 with the heap watch; 5 of 5 plain runs died); a drag that does not end in a drop (`operation 0`) leaves the heap clean (966 checks, all passed).
* The check that finds it is 10-20 ms wide and falls **0.17 to 0.3 s after `drag: session ended`**, not inside `performDragOperation` or any `reload` (phases of the last passed and the failed check: `session ended -> session ended`).
  Kernel activity of the Finder in such a window (co.log): the main thread handling a burst of Mach messages (`mach_msg2` receive/send, ids 1106-1111, 1113, 1135, 1181), the heap-watch thread, workqueue threads returning (`workq_kernreturn`).
* The first qword of the freed tiny block is overwritten with `0x00000000_1010c822`, `0x00000000_1050c822`, `0x00000000_0010c822` (three runs; low half of the second dword `c822` each time) or `0` (two runs, one with an odd address).  Not a heap pointer.
* **No kernel write hits the block**: the DTrace log of two crashing runs (copyout, copyout_nofault, suword, subyte of the Finder's own system calls) has no write that overlaps the corrupted block (`dbg/co.d`, `match.py`-style check): the writer is user code of the Finder
  or a write that is not a `copyout` (a pinned-page `read(2)`, a mapping shared with another process).  darwinator's kevent, Mach receive, mmap/munmap and `getdirentries` paths are therefore not the writer in these runs.
* Not the cause either: the CPU number (see below), the sandbox-extension calls (3 per run), `vm_remap`.

**Found on the way (fixed): the CPU number of every Mach-O program was 4095.**  `_os_cpu_number()` of libplatform is `sidt; return limit & 0xfff` (XNU keeps the CPU number in the IDT limit); FreeBSD's limit is 0xfff on every CPU.  libdispatch's continuation allocator indexes
`heap[cpu]` (8 MB magazines, no modulo): `MallocScribble=1` (which makes libdispatch use its heap instead of malloc'd continuations: `_dispatch_main_heap` is 0 in a normal run) crashed every program at its first `dispatch_async` with SIGSEGV 32 GB past the heap
(`_dispatch_alloc_continuation_from_heap+0x38`, fault address = heap + 4095 * 8 MB).  libmalloc (`% num_magazines`) and the nano zone (masks) hide it.  darwinator now gives each CPU the IDT limit `0x1000 | cpu` at load (`darwin_cpu_number_init`, darwinator c6e15ff);
tested with a stand-alone module on the lab VM: MallocScribble programs run, `sidt` returns 0..7.  The drag corruption is unchanged with it (3 of 3 first runs on the GPU VM with the module loaded).

**What the corrupted block is (FCHeapWatch dump, run 2026-12-04 07:39).**  The memory around the block that libmalloc names (stderr is read through a pipe by a thread of the Finder, which dumps 0x180 bytes with `dladdr` names of the pointers):
the block's first 16 bytes are `0010c82200000000 0000000000000000` (corrupt), then at +0x28 the doubles 780.0 / 159.0 (the drop position: this is the field that `CoreDragGetMouseLocation` reads, "drag info + 0x28"), more copies of the pointer position,
and the FourCCs `'null'` at +0x74 and `'unkn'` at +0x84: **it is the CoreDrag drag-info object (the DragRef), freed at the end of the session, whose first 16 bytes are written again afterwards** (0.17 to 0.3 s after `session ended`).  Its neighbours are live CoreText glyph-run structures
(`OTL::Coverage` vtable).  So the heap is not overrun and no kernel call writes it: a **stale reference to the DragRef** (a late CoreDrag/AppKit callback: a message to the CFMessagePort `CoreDragMessageHandler` that is still installed, a timer) writes its state
after `DisposeDrag`.  The first qword looks like state/flags (`0` + `0x1010c822`, `0x1050c822`, `0x0010c822`: bits that differ per run, low half `c822` constant).
Next (tool written, not run yet): `FC_LEAKDRAG=1` replaces the `free` of every malloc zone with one that recognises the drag info (the two FourCCs), logs the call stack of whoever frees it and leaks it, and a thread watches its first 16 bytes and logs the call stacks of all
other threads (thread_get_state + frame pointers) when they change: the late writer.

**Who writes the freed drag info (FC_LEAKDRAG run 2026-12-04 08:08-08:19, three runs, same result).**  The free: `CoreDragMessageHandler+9fa -> CoreDragEndDragging -> -[NSCoreDragManager _dragSession:completed:] -> -[NSDraggingSession dealloc] -> CoreDragDispose -> DisposePtr`
(HIServices, decompiled with rea from the Mac's dyld cache copy: `_CoreDragMessageHandler` is the CFMessagePort callback, `param_2` is the message id 1..12: 1 Enter application, 2 Leave application, 3 EnterLeaveHandler, 4 Enter window, 5 Leave window,
6 Within window, 7 Drop, 8 SetDropLocation, 9 DropPing, 10 FlockingPing, 11 DropEnded, 12 Completed).  The write: the *same handler is called again on the main thread* and touches the drag info through the global current drag
(`DAT_..098`), which is not cleared by the 0xb (DropEnded) path (only the "Dispose drag reference" tail at the end of a handler call clears it, and only when `DAT_..0ad` is set by message 2 or 12): the watcher saw the first qword go from
`0050c82000000000` to `0050c82200000000` (a flag, byte +4 bit 1) with the main thread inside `CoreDragMessageHandler`, and with the drag info leaked (so that the memory stays valid) the Finder still dies a few ms later in `objc_msgSend` (rbx = the drag
info, the receiver is the freed `NSDraggingSession`: the tracking handler's refCon).  So after `CoreDragEndDragging` a further drag message (2..7: a tracking message, probably a late `LeaveApplication` or `WithinWindow`) is delivered; the drag is
within one process, so Apple's own flow sends the messages to the CFMessagePort of the same process (the callback runs inline from `CFMessagePortSendRequest` for a local port) and no message should be left once 0xb has freed the session.
What is still unknown: which message comes after 0xb and who sends it (a timer such as the flocking ping, a message that darwinator delivers twice or late, or a different order of the nested calls than on a Mac).  How to see it: `OS_ACTIVITY_DT_MODE=YES OS_ACTIVITY_MODE=debug`
in the wrapper makes HIServices log `Handle message: %s` per message to stderr if os_log works here (tried next), and the same on the Mac VM (`log stream`) gives Apple's order.

**Status at the end of round 2 (2026-12-04 ~08:50).**  Not fixed.  Ruled out with evidence: kernel writes (DTrace of copyout/suword/mmap/munmap: no hit on the block in two crashing runs), darwinator kevent and Mach receive paths, the CPU number (fixed separately, corruption unchanged), the
Finder's drop/reload code (heap clean when the drag ends without a drop), libmalloc/heap overrun (the block is a whole freed CoreDrag object with a clean neighbourhood).  Open hypotheses for the late message: (1) a flocking-ping or other CoreDrag timer that fires once more after
`_StopIPCFlockingPing` (a timer cancel race in darwinator's EVFILT_TIMER/libdispatch path), (2) a CFMessagePort message that is delivered twice or out of order (darwinator mach queue; the other agent's change 3fb07eb made full-queue sends wait instead of dropping, which can reorder or delay
messages: test the drag with that module), (3) a different order of the nested local-port calls than on a Mac.  Next steps: run the drag with darwinator >= 3fb07eb loaded; get the message order of `CoreDragMessageHandler` on the Mac VM (`log stream --predicate 'category == "DragAndDrop"'`
shows `Handle message: ...` per message) and on pearOS (os_log did not reach stderr with OS_ACTIVITY_DT_MODE); try `FC_KEEPSESSION=1` (never releases the session: if the Finder survives, the late message is harmless on a live session and the stale pointer is the only problem; the build in apps aaf0121,
the run did not complete because the VM had been rebooted and the wrapper was gone).

## Heap corruption after a drop, round 3: the late message is CoreDrag's own (2026-12-04 afternoon, ISO 15)

**Still happens on ISO 15** (darwinator 3fb07eb, launchd-started Finder, `drag-once.sh`): the Finder dies after the drop in every run (6 of 6; `Incorrect checksum for freed object` in `tiny_malloc_from_free_list`).  With the Finder kept from releasing its drag session it survives (`FC_KEEPSESSION=1`, 2 of 2).

**Tool: `FC_DRAGTRACE=1`** (`apps/finder-cocoa/FCHeapWatch.m`; `FC_DRAGSAMPLE=1` adds main-thread stack samples).  It patches the stubs of HIServices (`jmp *slot`; the dyld cache coalesces the GOTs, so the slot is found from the stub) for `CFMessagePortSendRequest`
and `CFMessagePortCreatePerProcessLocal` (CoreDrag's port `com.apple.coredrag` is a per-process local port; its callout is wrapped) and logs every send (with the call stack) and receive of CoreDrag messages to `/tmp/dragtrace.log`.  Use `wrap-finder.sh "FC_DRAGTRACE=1"`; do not `rm` the log while the Finder runs (it keeps the old inode).

**What arrives after DropEnded, and from where** (one run; times in s, all on the main thread):

    4596.446 SEND 7 Drop                      from DragInApplication (CoreDragStartDraggingAsync)
    4596.453 RECV 7                           (the handler runs the drop: Finder's performDragOperation)
    4596.574 SEND 11 DropEnded                from CoreDragMessageHandler (case 7: "Send async drag ended")
    4596.610 RECV 11  -> CoreDragEndDragging  frees nothing yet; it sends
    4596.720 SEND 5 LeaveWindow   (sync, reply handled in a nested run loop)   from EndDragInApplication
    4596.722 SEND 3 EnterLeaveHandler (sync)                                   from CoreDragEndDragging
    4596.849 SEND 2 LeaveApplication (async, send timeout .25, no reply)        from CoreDragEndDragging -> SendLeaveApplication
    4596.880 SEND 12 Completed (async)                                          from CoreDragEndDragging -> SendOneDragCompletedMessage
    ...  CoreDragEndDragging then calls the session's completion (AppKit -[NSCoreDragManager _dragSession:completed:]): the Finder's draggingSession:endedAtPoint:, then the manager drops the session, -[NSDraggingSession dealloc] -> CoreDragDispose -> DisposePtr: the drag info is FREED
    4597.973 RECV 11 done (1.1 s after the last send: the completion and the dispose are slow here)
    4598.113 RECV 2 LeaveApplication         <- the late message: its handler (CoreDragMessageHandler case 2) does `if (DAT_098 != 0)` and UnpackIPCPackage(data, DAT_098): it writes the freed drag info
    4598.113 RECV 12 Completed (nested in the handler of 2)

So the late message is **not duplicated, not reordered and not sent by a timer**: it is CoreDrag's own LeaveApplication (and Completed), queued to its own port by `CoreDragEndDragging` *before* it releases the session, and delivered when the handler of DropEnded has returned and the run
loop comes round again.  The global current drag (`DAT_098`) is only cleared by the tail of a handler call after 2 or 12 (`Dispose drag reference`), i.e. after the free: Apple's own handler writes the freed block.  On a Mac this is hidden by timing: the message follows within microseconds, when the freed
block is still the allocator's last free (not yet on a free list, no checksum to break; the write copies the same values into the block).  Here 35 to 140 ms pass between the end of the DropEnded handler and the next message (the run loop's observers: display of the windows, a CA commit through the
render-server stand-in), by then other frees have put the block on a free list and the write destroys its checksum.  (Ruled out as the cause of the *delay*: port set starvation.  darwinator served a port set in the order of the task's name table, not of the arrival of the messages, which can starve
a late port: fixed to arrival order, `tests/c/psetorder.c` fails on the old module and passes on the new one, but the gap stayed: with the new module 140 ms and 35 ms.)

**What makes the main thread slow here (stack samples of the main thread, `FC_DRAGSAMPLE=1`).**  Between RECV 11 and the end of its handler: ~70 ms in `SLSConnectionGetPID` (a window server round trip; every message of CoreDrag asks for the pid of the target connection, a round trip through
wsbridge costs 10-70 ms here), **~970 ms in `DisposeDragWindow` -> `SLSReenableUpdate` -> `CGSUpdateManager::enable_updates_common` -> `dispatch_semaphore_wait` (the one second time-out, "enable_updates_common timed out waiting for updates to reenable")**,
~120 ms in `SLSRemoveAllSurfaces`; after the handler ~190 ms more (a main-queue block of `WMClientWindowManager`, `SLSGetSessionUID` round trips, a CA commit) before the run loop reaches the late message.
The second item is a deviation from Apple that was ours: `ReenableUpdateForConnectionSync` (30038) carries a Mach semaphore of the client as its port descriptor and the real window server signals it when the displays were updated; our server ignored the descriptor (closed it),
so SkyLight always waited its full second.  Fixed: `wsbridge` makes the descriptor one end of a socketpair flagged as a semaphore channel, WindowServer writes a datagram to it when the reenable was done (`wsd_sema_signal`), the bridge calls `semaphore_signal` on the port
(d d5a02df, WindowServer cc0d607, SkyLight 872f558; `test_props` checks the datagram and the close).  The drag no longer stands the application still for a second.

**Fix for the use after free (Finder, apps):** `draggingSession:endedAtPoint:operation:` keeps the session alive for 3 s (a block that uses the session, held by `dispatch_after`), so that the two queued messages find a live drag info, and the drag info is freed by the *handler's own tail*
("Dispose drag reference", `CoreDragDisposeReceiver`, after message 12 was handled), which is the order Apple's handler is written for, instead of by the session's `dealloc` inside `CoreDragEndDragging`.  (The first version of this hold was a block that did not use the
variable: the compiler dropped the capture and nothing was held; the log lines `drag: session ... released` 3 s after `session ended` show that the hold works.)  `FC_NOHOLD=1` is the test switch that releases at once.  `FC_KEEPSESSION=1` never releases.
Not a darwinator / WindowServer matter beyond the semaphore: the write after the free is Apple's own HIServices code; other Mac programs that drag from their own windows can still hit it when their main thread is slow after a drop.

**Harness note.** `scenarios.sh` `fixture_check` only looks at the Desktop: when `s12` runs twice in a row the second run starts with the files of the first one (Folder1 and Beta document.txt on the Desktop) and fails its first check.  Run `. ./lib.sh; fixture` between two runs of s12.

**Result (GPU VM, ISO 15 + darwinator f588e62 + WindowServer cc0d607 + wsbridge d5a02df + Finder apps 11fc5b4, `fixture` before each run, `./one.sh s12`):** 3 of 3 clean in a row (the Finder stayed the same process), then 4 of 5 more clean; the one that failed was a run in which the window server was already in the
degraded state of MENUS.md 13 (blank Dock tiles, no desktop icons in the screenshot after the drag; the Finder died in the first drag there, in `CoreDragCreateInternal`'s malloc).  Before: 1 of 6 (ISO 15, the check "to the desktop" failed 5 of 6).
Contributions measured: semaphore fix + no hold (`FC_NOHOLD=1`): 1 clean, 1 dead Finder (the window is shorter, not closed); hold on the old window server: first drag survives (the late message finds a live drag info); both: clean.
`tests/c/psetorder.c` (darwinator f588e62) is the port set fairness fix of the investigation; it is correct (XNU serves a set in arrival order) but did not change the gap by itself.
