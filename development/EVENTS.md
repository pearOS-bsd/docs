# Events in AppKit programs: render server requests and tracking loops

What makes controls look dead in Apple's AppKit on pearOS, and how to test it.

## Render server requests that must be answered

`d/darwin/carender-stub` stands in for CARenderServer. A request it does not answer freezes the program.

| Request | Who waits | Answer |
|---|---|---|
| CASSynchronize, 0x9d09: complex, size 0x44, one send-once port, NDR, five u32 at 0x30 (the third is the commit sequence waited for) | `CA::Context::synchronize`, before every redraw of a layer in a tracking loop (slider, segmented control, scroller, resize); 1 s per try, up to nine tries | simple message id `'sync'` (0x73796e63), size 0x24, three u32 (b, last applied, last painted); success when the third is not below the sequence. The stub answers (b, c, c) |
| fence port, 0x9d10 | `-[NSTextInputContext]` activation: `TextInputUIMacHelper` creates an `NSWindow`, `newFenceFromDefaultServer` | port descriptor. The stub keeps a ring of 512 fences; if a port cannot be allocated it answers an error and logs the port table size |

darwinator allows 1024 ports per task, so a growing port table in the stub's log means a leak.

## Text input hang

A click into a text field builds HIToolbox's input source cache (`TISCreateInputSourceList`,
`CCFFetchComponentData`). It has hung in `CFPasteboardCopyData` waiting for `com.apple.pasteboard.1`, and in
`SetCCFFileLock` while a hung process held the cache file lock, so one hang stops later programs too. The cause
is not found. The Finder's search field passes in e2e s09 on later images; whether the hang can still happen is
not verified.

A `SLSTransactionPostCommit` assertion (`MACH_PORT_VALID(txn->completionPort)`) killed a test program twice on a
long running VM and is not explained.

## Testing

`tests/events/EvtTest.m` (build with `tests/events/build-bsd.sh`): a titled window with toolbar, slider,
segmented control, button, text field and a menu. Actions, events and key state go to `$ET_LOG`;
`kill -USR1` writes the main thread's stack there; `ET_LEVEL` sets the window level. `run.sh` and
`repro-pasteboard-hang.sh` are the checks. `WindowServer/tools/wshit` shows which window gets each point.

In e2e tests, locate the Finder window by all three traffic light colours: the red today circle of the calendar
widget has the close button's colour.

To try a new stub on a running VM: copy `/usr/libexec/pearos` to `/tmp/lx`, replace the file,
`mount -t nullfs /tmp/lx /usr/libexec/pearos`, kill the launchd and stand-in daemons,
`service wsbsd_macstack restart` and log in again. `wswins | grep 2000` shows a left over loginwindow shield
that eats clicks. Reboot to undo.

## The login window takes the keyboard alone

While an on-screen window at level 2000 or higher that covers the screen belongs to a system (root) process, WindowServer keeps the key window on it, orders from other
programs do not move the focus, and event taps and the global key filter get nothing (`shield_update` in `src/server.c`, test `test/test_shield.c`). Before this the
lock screen did not take the password and a click behind it reached the Dock. The clock window of `loginwindow` is at level 1999, below its controls.
