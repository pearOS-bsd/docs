# The titled-window hang (NSWindow init) on pearOS

Status 2026-12-17: **solved on the ISO; the cause is a missing server, not a kernel bug.** Verified on a private ISO VM (dv14.iso, MACCACHE disk cache4.img, 8 GB, one VM, shut down afterwards).

## Symptom
Mach-O AppKit programs (ours built on the Mac, and Apple's own from the dyld cache) stop in `-[NSWindow initWithContentRect:styleMask:backing:defer:]`: the process lives, only 1x1 windows exist. Borderless windows (Stickies) work.

## Root cause
Every titled window runs `-[NSThemeFrame _updateButtons]` -> `-[NSPressGestureRecognizer init]` -> `+[NSEvent doubleClickInterval]` -> `NXClickTime` -> `IOHIDEventSystemClientCreateWithType` -> `io_hideventsystem_open`, a Mach message to the service `com.apple.iohideventsystem`. Our launchd creates that port at its start. If **nobody receives on it**, the message is queued and the main thread waits in `mach_msg` for ever (a dead port would return an error at once and no hang). The hand-made lab stacks did not start `hid-stub` (IOKit/hid-stub), the ISO does (`/etc/rc.d/wsbsd_macstack`, `/usr/libexec/pearos/hid-stub`). Not causes: the darwinator `mq_wake` lost wake-up (fixed in a8a2f15 anyway), the `ulock ... lost wakeup` lines in dmesg (they appear in healthy runs too), the death of Apple's coreservicesd (not in the stack).

## Evidence (2026-12-17, ISO VM, programs run directly as the user: `/Users/alex/Applications/X.app/Contents/MacOS/X`)
* hid-stub killed with SIGKILL: the port is dead, `mach_msg` fails at once, the window appears (no hang).
* hid-stub started and `kill -STOP`: Calculator runs, no 230 x 408 window after 20 s. `kill -CONT`: the window appears within seconds. Same A/B as on dv11.iso (2026-12-15).
* hid-stub running (as on the ISO): Calculator (230 x 408) 5 of 5 starts, Apple's Digital Color Meter (397 x 217) 5 of 5 starts, window listed by `wswins` after 5 to 9 s.
* Apple's Digital Color Meter with hid-stub running is NOT hung: dtrace on `fbt::darwin_mach_msg2:entry` of the main thread, symbolized with `darwinator/tools/a2s.py`, shows the idle run loop (`__CFRunLoopRun` -> `_SetReceiveNextEventDrainsRunLoop` -> `_AcquireNextEventInMode`).

## Fix
None needed in our layers: the ISO already ships and starts hid-stub. A lab stack must start it (`/usr/libexec/pearos/hid-stub`). The guard stays: keep hid-stub a service that always receives (a stopped one reproduces the hang). Tools added: `darwinator/tools/a2s.py` (stack addresses to names; there is no compiler and no python library on the ISO, so `ustack` cannot run there: use dtrace `ustack()` and a2s.py).

## Not solved (separate problem)
`apps/textedit-mac`: gets past `NSWindow init` but its document windows are never ordered in (see DEFAULT-APPS.md). Not tested again here.

## Test hints
Launch a Mach-O app as `su alex -c '...Contents/MacOS/X &'` from root ssh; `WS_SOCKET=/var/run/WindowServer.sock wswins | grep WxH`. Window sizes of Digital Color Meter are 397 x 217 here, not 409 x 217.
